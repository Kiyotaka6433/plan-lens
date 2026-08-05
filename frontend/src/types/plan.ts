export interface DagNode {
  id: string;
  node_type: string;
  relation_name: string;
  plan_cost: {
    startup_cost: number;
    total_cost: number;
  };
  execution_metrics: {
    plan_rows: number;
    actual_rows: number;
    actual_loops: number;
    actual_total_time_ms: number;
  };
  io_buffers: {
    shared_hit_blocks: number;
    shared_read_blocks: number;
  };
  skew_ratio: number;
  is_skewed: boolean;
  rows_removed_by_filter: number;
  filter_clause: string;
  missing_index_candidate: boolean;
  suggested_index_sql: string;
}

export interface DagEdge {
  source: string;
  target: string;
}

export interface IndexRecommendation {
  table: string;
  filter_clause: string;
  rows_removed: number;
  suggested_sql: string;
}

export interface ExplainAnalysisResult {
  fingerprint: {
    hash: string;
    normalized_sql: string;
  };
  summary: {
    total_execution_time_ms: number;
    planning_time_ms: number;
    total_nodes: number;
    skewed_node_count: number;
    missing_index_alerts: number;
  };
  nodes: DagNode[];
  edges: DagEdge[];
  missing_index_recommendations: IndexRecommendation[];
}
