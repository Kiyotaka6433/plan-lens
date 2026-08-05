import React from 'react';
import { Database, Cpu } from 'lucide-react';

export const Header: React.FC = () => {
  return (
    <header className="border-b border-slate-800 bg-slate-900 px-6 py-4 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <div className="bg-slate-800 border border-slate-700 p-2 rounded-lg text-slate-200">
          <Database size={20} />
        </div>
        <div>
          <h1 className="text-lg font-bold text-slate-100 flex items-center gap-2 tracking-tight">
            PlanLens <span className="text-xs bg-slate-800 text-slate-300 border border-slate-700 px-2 py-0.5 rounded font-mono">PostgreSQL EXPLAIN Engine</span>
          </h1>
          <p className="text-xs text-slate-400">Execution Plan Visualizer & Automated Index Recommendation Engine</p>
        </div>
      </div>

      <div className="flex items-center gap-3 text-xs font-mono text-slate-400 border border-slate-800 bg-slate-950 px-3 py-1.5 rounded-md">
        <Cpu size={13} className="text-slate-400" /> EXPLAIN (ANALYZE, BUFFERS) Parser
      </div>
    </header>
  );
};
