import React, { useState } from 'react';
import { Terminal, Play } from 'lucide-react';

interface QueryInputProps {
  onAnalyze: (sql: string, explainJsonStr: string) => void;
  loading: boolean;
}

export const QueryInput: React.FC<QueryInputProps> = ({ onAnalyze, loading }) => {
  const [sql, setSql] = useState<string>(
    "SELECT o.id, o.total_amount, u.email FROM orders o JOIN users u ON o.user_id = u.id WHERE o.status = 'PENDING' AND o.total_amount > 250"
  );
  
  const [explainStr, setExplainStr] = useState<string>(
    JSON.stringify([
      {
        "Plan": {
          "Node Type": "Nested Loop",
          "Startup Cost": 0.42,
          "Total Cost": 1845.20,
          "Plan Rows": 10,
          "Actual Rows": 45000,
          "Actual Loops": 1,
          "Plans": [
            {
              "Node Type": "Seq Scan",
              "Relation Name": "orders",
              "Plan Rows": 10,
              "Actual Rows": 45000,
              "Filter": "(status = 'PENDING'::text AND total_amount > 250)",
              "Rows Removed by Filter": 12500,
              "Shared Hit Blocks": 4100,
              "Shared Read Blocks": 320
            },
            {
              "Node Type": "Index Scan",
              "Relation Name": "users",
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
    ], null, 2)
  );

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onAnalyze(sql, explainStr);
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
      <div className="flex items-center justify-between border-b border-slate-800 pb-3">
        <h2 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
          <Terminal size={16} className="text-slate-400" /> EXPLAIN Plan Input
        </h2>
        <span className="text-xs font-mono text-slate-400">FORMAT JSON</span>
      </div>

      <form onSubmit={handleSubmit} className="space-y-3.5 text-xs">
        <div>
          <label className="text-slate-400 font-medium">Raw SQL Query</label>
          <textarea
            rows={2}
            value={sql}
            onChange={e => setSql(e.target.value)}
            className="w-full mt-1 bg-slate-950 border border-slate-800 rounded px-3 py-2 text-slate-100 font-mono focus:border-slate-600 focus:outline-none"
          />
        </div>

        <div>
          <label className="text-slate-400 font-medium">EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) Payload</label>
          <textarea
            rows={8}
            value={explainStr}
            onChange={e => setExplainStr(e.target.value)}
            className="w-full mt-1 bg-slate-950 border border-slate-800 rounded px-3 py-2 text-slate-100 font-mono text-[0.7rem] focus:border-slate-600 focus:outline-none"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full bg-slate-100 hover:bg-white text-slate-900 font-semibold py-2.5 rounded transition-all shadow-sm flex items-center justify-center gap-2"
        >
          <Play size={14} /> {loading ? 'Analyzing Plan Tree...' : 'Run PlanLens Analysis'}
        </button>
      </form>
    </div>
  );
};
