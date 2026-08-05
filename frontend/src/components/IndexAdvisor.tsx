import React from 'react';
import { IndexRecommendation } from '../types/plan';
import { Lightbulb, Copy, Check } from 'lucide-react';

interface IndexAdvisorProps {
  recommendations: IndexRecommendation[];
}

export const IndexAdvisor: React.FC<IndexAdvisorProps> = ({ recommendations }) => {
  const [copiedIndex, setCopiedIndex] = React.useState<number | null>(null);

  const handleCopy = (sql: string, index: number) => {
    navigator.clipboard.writeText(sql);
    setCopiedIndex(index);
    setTimeout(() => setCopiedIndex(null), 2000);
  };

  if (!recommendations || recommendations.length === 0) {
    return (
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 text-xs text-slate-400">
        No missing index bottlenecks detected in the current query plan.
      </div>
    );
  }

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3">
      <h2 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
        <Lightbulb size={16} className="text-amber-400" /> Automated Index Recommendations (Seq Scan Filter Heuristics)
      </h2>

      <div className="space-y-3">
        {recommendations.map((rec, i) => (
          <div key={i} className="bg-slate-950 border border-slate-800 rounded-lg p-3 space-y-2 text-xs">
            <div className="flex items-center justify-between text-slate-400">
              <span>Target Table: <strong className="text-slate-200">{rec.table}</strong></span>
              <span className="font-mono text-red-400">{rec.rows_removed.toLocaleString()} rows filtered out</span>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded p-2 font-mono text-[0.72rem] text-emerald-400 flex items-center justify-between">
              <code>{rec.suggested_sql}</code>
              <button
                onClick={() => handleCopy(rec.suggested_sql, i)}
                className="text-slate-400 hover:text-slate-200 transition-colors p-1"
                title="Copy DDL"
              >
                {copiedIndex === i ? <Check size={14} className="text-emerald-400" /> : <Copy size={14} />}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
