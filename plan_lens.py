"""
PlanLens — PostgreSQL EXPLAIN (ANALYZE, BUFFERS) Parser & Diagnostic Engine Prototype

Implements Phase 2 (Streaming & I/O Metrics), Phase 3 (DFS Aggregation & Structural Fingerprinting),
and Phase 5 (Row Estimation Skew & Missing Index Engine) of the PlanLens Specification.
"""

from __future__ import annotations
import json
import re
import hashlib
from typing import Dict, List, Any, Optional, Tuple

def normalize_sql_fingerprint(sql: str) -> Tuple[str, str]:
    """
    Strips constant parameters from raw SQL and generates a structural fingerprint hash.
    Example:
        'SELECT * FROM users WHERE age > 25 AND country = \'US\''
        -> ('SELECT * FROM users WHERE age > ? AND country = ?', 'a8f19b...')
    """
    # Replace numeric literals
    normalized = re.sub(r'\b\d+\b', '?', sql)
    # Replace string literals
    normalized = re.sub(r"'[^']*'", '?', normalized)
    # Collapse multiple whitespaces
    normalized = re.sub(r'\s+', ' ', normalized).strip()
    
    fingerprint_hash = hashlib.sha256(normalized.encode('utf-8')).hexdigest()[:16]
    return normalized, fingerprint_hash


class PlanLensParser:
    """Core diagnostic parser converting raw EXPLAIN JSON into normalized DAGs and performance alerts."""

    def __init__(self, skew_threshold: float = 10.0, min_rows_removed: int = 1000):
        self.skew_threshold = skew_threshold
        self.min_rows_removed = min_rows_removed
        self.node_counter = 0

    def parse_explain_payload(self, raw_payload: List[Dict[str, Any]], raw_sql: str = "") -> Dict[str, Any]:
        if not raw_payload or not isinstance(raw_payload, list):
            raise ValueError("Invalid EXPLAIN payload: expected list containing plan dictionary.")
            
        root_entry = raw_payload[0]
        plan_root = root_entry.get("Plan", {})
        triggers = root_entry.get("Triggers", [])
        jit_info = root_entry.get("JIT", {})
        
        normalized_sql, sql_hash = normalize_sql_fingerprint(raw_sql) if raw_sql else ("UNKNOWN", "00000000")
        
        nodes: List[Dict[str, Any]] = []
        edges: List[Dict[str, str]] = []
        
        self.node_counter = 0
        self._traverse_plan_node(plan_root, parent_id=None, nodes=nodes, edges=edges)
        
        # Calculate global aggregate metrics
        total_time_ms = root_entry.get("Execution Time", plan_root.get("Actual Total Time", 0.0))
        planning_time_ms = root_entry.get("Planning Time", 0.0)
        
        missing_index_candidates = [n for n in nodes if n.get("missing_index_candidate")]
        skewed_nodes = [n for n in nodes if n.get("is_skewed")]
        
        return {
            "fingerprint": {
                "hash": sql_hash,
                "normalized_sql": normalized_sql,
            },
            "summary": {
                "total_execution_time_ms": total_time_ms,
                "planning_time_ms": planning_time_ms,
                "total_nodes": len(nodes),
                "skewed_node_count": len(skewed_nodes),
                "missing_index_alerts": len(missing_index_candidates),
                "triggers_count": len(triggers),
                "jit_enabled": bool(jit_info),
            },
            "graph": {
                "nodes": nodes,
                "edges": edges,
            },
            "missing_index_recommendations": [
                {
                    "table": n["relation_name"],
                    "filter_clause": n["filter_clause"],
                    "rows_removed": n["rows_removed_by_filter"],
                    "suggested_sql": n["suggested_index_sql"]
                }
                for n in missing_index_candidates
            ]
        }

    def _traverse_plan_node(
        self,
        node_dict: Dict[str, Any],
        parent_id: Optional[str],
        nodes: List[Dict[str, Any]],
        edges: List[Dict[str, str]]
    ) -> str:
        self.node_counter += 1
        node_id = f"node_{self.node_counter}"
        
        node_type = node_dict.get("Node Type", "Unknown")
        relation_name = node_dict.get("Relation Name", "")
        plan_rows = node_dict.get("Plan Rows", 1)
        actual_rows = node_dict.get("Actual Rows", 0)
        actual_loops = node_dict.get("Actual Loops", 1)
        
        total_actual_rows = actual_rows * actual_loops
        
        # Calculate Row Estimation Skew Ratio
        skew_ratio = round(total_actual_rows / max(plan_rows, 1), 2) if plan_rows > 0 else 1.0
        is_skewed = skew_ratio >= self.skew_threshold or (skew_ratio <= (1.0 / self.skew_threshold) and skew_ratio > 0)
        
        # Shared Buffer I/O metrics
        shared_hit_blocks = node_dict.get("Shared Hit Blocks", 0)
        shared_read_blocks = node_dict.get("Shared Read Blocks", 0)
        
        # Missing Index Detection Logic (Seq Scan with high Filter Removal)
        rows_removed = node_dict.get("Rows Removed by Filter", 0)
        filter_clause = node_dict.get("Filter", "")
        
        is_missing_index_candidate = (
            node_type == "Seq Scan" 
            and rows_removed >= self.min_rows_removed
            and bool(relation_name)
        )
        
        suggested_index_sql = ""
        if is_missing_index_candidate:
            clean_filter = re.sub(r'\(|\)|::[a-zA-Z0-9_]+', '', filter_clause)
            cols = [c.strip().split('=')[0].strip() for c in clean_filter.split('AND') if '=' in c]
            col_list = ", ".join(cols) if cols else "column_name"
            suggested_index_sql = f"CREATE INDEX idx_{relation_name}_auto ON {relation_name} ({col_list});"

        normalized_node = {
            "id": node_id,
            "node_type": node_type,
            "relation_name": relation_name,
            "plan_cost": {
                "startup_cost": node_dict.get("Startup Cost", 0.0),
                "total_cost": node_dict.get("Total Cost", 0.0),
            },
            "execution_metrics": {
                "plan_rows": plan_rows,
                "actual_rows": total_actual_rows,
                "actual_loops": actual_loops,
                "actual_total_time_ms": node_dict.get("Actual Total Time", 0.0),
            },
            "io_buffers": {
                "shared_hit_blocks": shared_hit_blocks,
                "shared_read_blocks": shared_read_blocks,
            },
            "skew_ratio": skew_ratio,
            "is_skewed": is_skewed,
            "rows_removed_by_filter": rows_removed,
            "filter_clause": filter_clause,
            "missing_index_candidate": is_missing_index_candidate,
            "suggested_index_sql": suggested_index_sql,
        }
        
        nodes.append(normalized_node)
        
        if parent_id:
            edges.append({"source": parent_id, "target": node_id})
            
        # Recursive DFS on child plans
        for child_dict in node_dict.get("Plans", []):
            self._traverse_plan_node(child_dict, parent_id=node_id, nodes=nodes, edges=edges)
            
        return node_id


# Synthetic PostgreSQL EXPLAIN ANALYZE Test Fixture
SYNTHETIC_EXPLAIN_OUTPUT = [
    {
        "Plan": {
            "Node Type": "Nested Loop",
            "Parallel Aware": False,
            "Startup Cost": 0.42,
            "Total Cost": 1845.20,
            "Plan Rows": 10,
            "Actual Rows": 45000,
            "Actual Loops": 1,
            "Plans": [
                {
                    "Node Type": "Seq Scan",
                    "Parent Relationship": "Outer",
                    "Parallel Aware": False,
                    "Relation Name": "orders",
                    "Alias": "o",
                    "Startup Cost": 0.00,
                    "Total Cost": 1250.00,
                    "Plan Rows": 10,
                    "Actual Rows": 45000,
                    "Actual Loops": 1,
                    "Filter": "(status = 'PENDING'::text AND total_amount > 250)",
                    "Rows Removed by Filter": 12500,
                    "Shared Hit Blocks": 4100,
                    "Shared Read Blocks": 320
                },
                {
                    "Node Type": "Index Scan",
                    "Parent Relationship": "Inner",
                    "Parallel Aware": False,
                    "Relation Name": "users",
                    "Alias": "u",
                    "Startup Cost": 0.42,
                    "Total Cost": 8.44,
                    "Plan Rows": 1,
                    "Actual Rows": 1,
                    "Actual Loops": 45000,
                    "Index Name": "users_pkey",
                    "Shared Hit Blocks": 135000,
                    "Shared Read Blocks": 0
                }
            ]
        },
        "Planning Time": 0.35,
        "Execution Time": 48.20
    }
]

RAW_QUERY_SQL = "SELECT o.id, o.total_amount, u.email FROM orders o JOIN users u ON o.user_id = u.id WHERE o.status = 'PENDING' AND o.total_amount > 250"


if __name__ == "__main__":
    print("=========================================================")
    print(" PlanLens — PostgreSQL Execution Plan Diagnostic Engine")
    print("=========================================================\n")
    
    parser = PlanLensParser(skew_threshold=10.0, min_rows_removed=1000)
    result = parser.parse_explain_payload(SYNTHETIC_EXPLAIN_OUTPUT, raw_sql=RAW_QUERY_SQL)
    
    print(f"[*] Query Fingerprint Hash: {result['fingerprint']['hash']}")
    print(f"[*] Normalized SQL Skeleton: {result['fingerprint']['normalized_sql']}")
    print(f"[*] Total Execution Time : {result['summary']['total_execution_time_ms']} ms")
    print(f"[*] Nodes Processed       : {result['summary']['total_nodes']}")
    print(f"[*] Skewed Nodes Detected  : {result['summary']['skewed_node_count']}")
    print(f"[*] Missing Index Alerts   : {result['summary']['missing_index_alerts']}\n")
    
    if result["missing_index_recommendations"]:
        print("---------------------------------------------------------")
        print(" High-Priority Index Recommendations:")
        print("---------------------------------------------------------")
        for rec in result["missing_index_recommendations"]:
            print(f" [!] Table      : {rec['table']}")
            print(f"     Rows Filtered: {rec['rows_removed']:,}")
            print(f"     Recommendation: {rec['suggested_sql']}\n")
            
    print("---------------------------------------------------------")
    print(" Generated DAG Payload Summary (Nodes & Edges):")
    print("---------------------------------------------------------")
    print(json.dumps(result["graph"], indent=2))
