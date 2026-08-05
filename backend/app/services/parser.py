from __future__ import annotations
import re
from typing import Dict, List, Any, Optional, Tuple
from app.models import (
    ExplainAnalysisResult,
    FingerprintInfo,
    SummaryInfo,
    DagNode,
    DagEdge,
    NodeCost,
    ExecutionMetrics,
    IOBuffers,
    IndexRecommendation,
)
from app.services.fingerprint import normalize_sql_fingerprint
from app.config import settings

class ExplainParserService:

    def parse(self, explain_json: Any, raw_sql: str = "") -> ExplainAnalysisResult:
        if isinstance(explain_json, str):
            import json
            explain_json = json.loads(explain_json)

        if isinstance(explain_json, list) and len(explain_json) > 0:
            root_entry = explain_json[0]
        elif isinstance(explain_json, dict):
            root_entry = explain_json
        else:
            raise ValueError("Invalid EXPLAIN JSON format")

        plan_root = root_entry.get("Plan", root_entry)
        
        normalized_sql, sql_hash = normalize_sql_fingerprint(raw_sql)
        
        nodes: List[DagNode] = []
        edges: List[DagEdge] = []
        
        self._counter = 0
        self._traverse(plan_root, parent_id=None, nodes=nodes, edges=edges)

        total_time = root_entry.get("Execution Time", plan_root.get("Actual Total Time", 0.0))
        planning_time = root_entry.get("Planning Time", 0.0)

        skewed_count = sum(1 for n in nodes if n.is_skewed)
        missing_index_recs = [
            IndexRecommendation(
                table=n.relation_name,
                filter_clause=n.filter_clause,
                rows_removed=n.rows_removed_by_filter,
                suggested_sql=n.suggested_index_sql
            )
            for n in nodes if n.missing_index_candidate
        ]

        return ExplainAnalysisResult(
            fingerprint=FingerprintInfo(hash=sql_hash, normalized_sql=normalized_sql),
            summary=SummaryInfo(
                total_execution_time_ms=total_time,
                planning_time_ms=planning_time,
                total_nodes=len(nodes),
                skewed_node_count=skewed_count,
                missing_index_alerts=len(missing_index_recs)
            ),
            nodes=nodes,
            edges=edges,
            missing_index_recommendations=missing_index_recs
        )

    def _traverse(self, node_dict: Dict[str, Any], parent_id: Optional[str], nodes: List[DagNode], edges: List[DagEdge]) -> str:
        self._counter += 1
        node_id = f"node_{self._counter}"

        node_type = node_dict.get("Node Type", "Unknown")
        relation = node_dict.get("Relation Name", "")
        plan_rows = node_dict.get("Plan Rows", 1)
        actual_rows = node_dict.get("Actual Rows", 0)
        actual_loops = node_dict.get("Actual Loops", 1)
        
        total_actual = actual_rows * actual_loops
        skew_ratio = round(total_actual / max(plan_rows, 1), 2) if plan_rows > 0 else 1.0
        is_skewed = skew_ratio >= settings.ROW_SKEW_THRESHOLD or (skew_ratio <= (1.0 / settings.ROW_SKEW_THRESHOLD) and skew_ratio > 0)

        rows_removed = node_dict.get("Rows Removed by Filter", 0)
        filter_clause = node_dict.get("Filter", "")

        is_missing_index = (
            node_type == "Seq Scan"
            and rows_removed >= settings.MIN_ROWS_REMOVED_FOR_INDEX
            and bool(relation)
        )

        suggested_sql = ""
        if is_missing_index:
            clean_filter = re.sub(r'\(|\)|::[a-zA-Z0-9_]+', '', filter_clause)
            cols = [c.strip().split('=')[0].strip() for c in clean_filter.split('AND') if '=' in c]
            col_str = ", ".join(cols) if cols else "column_name"
            suggested_sql = f"CREATE INDEX idx_{relation}_auto ON {relation} ({col_str});"

        dag_node = DagNode(
            id=node_id,
            node_type=node_type,
            relation_name=relation,
            plan_cost=NodeCost(
                startup_cost=node_dict.get("Startup Cost", 0.0),
                total_cost=node_dict.get("Total Cost", 0.0)
            ),
            execution_metrics=ExecutionMetrics(
                plan_rows=plan_rows,
                actual_rows=total_actual,
                actual_loops=actual_loops,
                actual_total_time_ms=node_dict.get("Actual Total Time", 0.0)
            ),
            io_buffers=IOBuffers(
                shared_hit_blocks=node_dict.get("Shared Hit Blocks", 0),
                shared_read_blocks=node_dict.get("Shared Read Blocks", 0)
            ),
            skew_ratio=skew_ratio,
            is_skewed=is_skewed,
            rows_removed_by_filter=rows_removed,
            filter_clause=filter_clause,
            missing_index_candidate=is_missing_index,
            suggested_index_sql=suggested_sql
        )

        nodes.append(dag_node)

        if parent_id:
            edges.append(DagEdge(source=parent_id, target=node_id))

        for child in node_dict.get("Plans", []):
            self._traverse(child, parent_id=node_id, nodes=nodes, edges=edges)

        return node_id
