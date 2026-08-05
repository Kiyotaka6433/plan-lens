import React from 'react';
import { ExplainAnalysisResult } from '../types/plan';
import { Network, AlertCircle, HardDrive } from 'lucide-react';

interface PlanDagCanvasProps {
  analysis: ExplainAnalysisResult | null;
}

export const PlanDagCanvas: React.FC<PlanDagCanvasProps> = ({ analysis }) => {
  if (!analysis) {
    return (
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 flex items-center justify-center text-slate-500 text-xs min-h-[300px]">
        Submit an EXPLAIN JSON payload to render the execution plan DAG.
      </div>
    );
  }

  const { fingerprint, summary, nodes, edges } = analysis;

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
      <div className="flex items-center justify-between border-b border-slate-800 pb-3">
        <h2 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
          <Network size={16} className="text-slate-400" /> Normalized DAG Tree Architecture
        </h2>
        <span className="text-xs font-mono text-slate-400">Hash: {fingerprint.hash}</span>
      </div>

      {/* Overview Metric Row */}
      <div className="grid grid-cols-4 gap-3 text-xs">
        <div className="bg-slate-950 border border-slate-800 p-3 rounded text-center">
          <div className="text-slate-400 text-[0.68rem] uppercase">Total Execution</div>
          <div className="text-base font-bold text-slate-100 mt-0.5">{summary.total_execution_time_ms} ms</div>
        </div>

        <div className="bg-slate-950 border border-slate-800 p-3 rounded text-center">
          <div className="text-slate-400 text-[0.68rem] uppercase">Nodes Processed</div>
          <div className="text-base font-bold text-slate-100 mt-0.5">{summary.total_nodes}</div>
        </div>

        <div className="bg-slate-950 border border-slate-800 p-3 rounded text-center">
          <div className="text-slate-400 text-[0.68rem] uppercase">Row Skew Alerts</div>
          <div className={`text-base font-bold mt-0.5 ${summary.skewed_node_count > 0 ? 'text-amber-400' : 'text-slate-100'}`}>
            {summary.skewed_node_count}
          </div>
        </div>

        <div className="bg-slate-950 border border-slate-800 p-3 rounded text-center">
          <div className="text-slate-400 text-[0.68rem] uppercase">Missing Index Alerts</div>
          <div className={`text-base font-bold mt-0.5 ${summary.missing_index_alerts > 0 ? 'text-red-400' : 'text-slate-100'}`}>
            {summary.missing_index_alerts}
          </div>
        </div>
      </div>

      {/* DAG Nodes Container */}
      <div className="space-y-3 pt-2">
        {nodes.map(node => (
          <div key={node.id} className="bg-slate-950 border border-slate-800 rounded-lg p-3 space-y-2 text-xs">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="font-mono font-bold text-slate-200">{node.id}</span>
                <span className="px-2 py-0.5 rounded text-[0.68rem] font-semibold bg-slate-800 text-slate-300 border border-slate-700">
                  {node.node_type} {node.relation_name && `on ${node.relation_name}`}
                </span>
              </div>
              {node.is_skewed && (
                <span className="text-[0.65rem] font-mono text-amber-400 border border-amber-800/40 bg-amber-950/40 px-2 py-0.5 rounded flex items-center gap-1">
                  <AlertCircle size={10} /> Skew {node.skew_ratio}x
                </span>
              )}
            </div>

            <div className="grid grid-cols-3 gap-2 font-mono text-[0.7rem] text-slate-400">
              <div>Plan Rows: <span className="text-slate-200">{node.execution_metrics.plan_rows}</span></div>
              <div>Actual Rows: <span className="text-slate-200">{node.execution_metrics.actual_rows}</span></div>
              <div>Total Cost: <span className="text-slate-200">{node.plan_cost.total_cost}</span></div>
            </div>

            {(node.io_buffers.shared_hit_blocks > 0 || node.io_buffers.shared_read_blocks > 0) && (
              <div className="text-[0.68rem] text-slate-400 flex items-center gap-2 pt-1 border-t border-slate-850">
                <HardDrive size={11} className="text-slate-500" />
                Shared Hit: {node.io_buffers.shared_hit_blocks} blocks | Shared Read: {node.io_buffers.shared_read_blocks} blocks
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
