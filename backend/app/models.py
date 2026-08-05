from __future__ import annotations
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class ExplainRequest(BaseModel):
    sql_query: Optional[str] = Field(default="", description="Raw SQL query string")
    explain_json: Any = Field(..., description="PostgreSQL EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) output")

class NodeCost(BaseModel):
    startup_cost: float
    total_cost: float

class ExecutionMetrics(BaseModel):
    plan_rows: int
    actual_rows: int
    actual_loops: int
    actual_total_time_ms: float

class IOBuffers(BaseModel):
    shared_hit_blocks: int
    shared_read_blocks: int

class DagNode(BaseModel):
    id: str
    node_type: str
    relation_name: str
    plan_cost: NodeCost
    execution_metrics: ExecutionMetrics
    io_buffers: IOBuffers
    skew_ratio: float
    is_skewed: bool
    rows_removed_by_filter: int
    filter_clause: str
    missing_index_candidate: bool
    suggested_index_sql: str

class DagEdge(BaseModel):
    source: str
    target: str

class IndexRecommendation(BaseModel):
    table: str
    filter_clause: str
    rows_removed: int
    suggested_sql: str

class FingerprintInfo(BaseModel):
    hash: str
    normalized_sql: str

class SummaryInfo(BaseModel):
    total_execution_time_ms: float
    planning_time_ms: float
    total_nodes: int
    skewed_node_count: int
    missing_index_alerts: int

class ExplainAnalysisResult(BaseModel):
    fingerprint: FingerprintInfo
    summary: SummaryInfo
    nodes: List[DagNode]
    edges: List[DagEdge]
    missing_index_recommendations: List[IndexRecommendation]
