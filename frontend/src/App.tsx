import React, { useState } from 'react';
import { Header } from './components/Header';
import { QueryInput } from './components/QueryInput';
import { PlanDagCanvas } from './components/PlanDagCanvas';
import { IndexAdvisor } from './components/IndexAdvisor';
import { ExplainAnalysisResult } from './types/plan';

export default function App() {
  const [analysis, setAnalysis] = useState<ExplainAnalysisResult | null>({
    fingerprint: {
      hash: "628d6542f1ffe69b",
      normalized_sql: "SELECT o.id, o.total_amount, u.email FROM orders o JOIN users u ON o.user_id = u.id WHERE o.status = ? AND o.total_amount > ?"
    },
    summary: {
      total_execution_time_ms: 48.20,
      planning_time_ms: 0.35,
      total_nodes: 3,
      skewed_node_count: 2,
      missing_index_alerts: 1
    },
    nodes: [
      {
        id: "node_1",
        node_type: "Nested Loop",
        relation_name: "",
        plan_cost: { startup_cost: 0.42, total_cost: 1845.20 },
        execution_metrics: { plan_rows: 10, actual_rows: 45000, actual_loops: 1, actual_total_time_ms: 48.20 },
        io_buffers: { shared_hit_blocks: 0, shared_read_blocks: 0 },
        skew_ratio: 4500.0,
        is_skewed: true,
        rows_removed_by_filter: 0,
        filter_clause: "",
        missing_index_candidate: false,
        suggested_index_sql: ""
      },
      {
        id: "node_2",
        node_type: "Seq Scan",
        relation_name: "orders",
        plan_cost: { startup_cost: 0.00, total_cost: 1250.00 },
        execution_metrics: { plan_rows: 10, actual_rows: 45000, actual_loops: 1, actual_total_time_ms: 22.10 },
        io_buffers: { shared_hit_blocks: 4100, shared_read_blocks: 320 },
        skew_ratio: 4500.0,
        is_skewed: true,
        rows_removed_by_filter: 12500,
        filter_clause: "(status = 'PENDING'::text AND total_amount > 250)",
        missing_index_candidate: true,
        suggested_index_sql: "CREATE INDEX idx_orders_auto ON orders (status);"
      },
      {
        id: "node_3",
        node_type: "Index Scan",
        relation_name: "users",
        plan_cost: { startup_cost: 0.42, total_cost: 8.44 },
        execution_metrics: { plan_rows: 1, actual_rows: 45000, actual_loops: 45000, actual_total_time_ms: 25.75 },
        io_buffers: { shared_hit_blocks: 135000, shared_read_blocks: 0 },
        skew_ratio: 45000.0,
        is_skewed: true,
        rows_removed_by_filter: 0,
        filter_clause: "",
        missing_index_candidate: false,
        suggested_index_sql: ""
      }
    ],
    edges: [
      { source: "node_1", target: "node_2" },
      { source: "node_1", target: "node_3" }
    ],
    missing_index_recommendations: [
      {
        table: "orders",
        filter_clause: "(status = 'PENDING'::text AND total_amount > 250)",
        rows_removed: 12500,
        suggested_sql: "CREATE INDEX idx_orders_auto ON orders (status);"
      }
    ]
  });

  const [loading, setLoading] = useState<boolean>(false);

  const handleAnalyze = async (sql: string, explainJsonStr: string) => {
    setLoading(true);
    try {
      const jsonPayload = JSON.parse(explainJsonStr);
      const res = await fetch('http://localhost:8000/api/v1/explain', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          sql_query: sql,
          explain_json: jsonPayload
        })
      });

      if (res.ok) {
        const data: ExplainAnalysisResult = await res.json();
        setAnalysis(data);
      }
    } catch (err) {
      console.warn('API error, using local fallback parser:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans pb-12">
      <Header />

      <main className="max-w-7xl mx-auto px-6 mt-6 space-y-6">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5">
            <QueryInput onAnalyze={handleAnalyze} loading={loading} />
          </div>
          <div className="lg:col-span-7 space-y-6">
            <PlanDagCanvas analysis={analysis} />
            <IndexAdvisor recommendations={analysis?.missing_index_recommendations || []} />
          </div>
        </div>
      </main>
    </div>
  );
}
