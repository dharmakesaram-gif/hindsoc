import { ArrowRight, GitCommitHorizontal } from 'lucide-react';
import type { MemoryImpact } from '../types';

function clampPct(score: number): number {
  const normalized = score <= 1 && score >= 0 ? score * 100 : score;
  return Math.max(0, Math.min(100, normalized));
}

function formatScore(score: number): string {
  return score.toFixed(2);
}

function formatDelta(delta: number): string {
  const sign = delta > 0 ? '+' : '';
  return `${sign}${delta.toFixed(2)}`;
}

export function MemoryImpactBar({ impact }: { impact: MemoryImpact }) {
  const basePct = clampPct(impact.baseline_score);
  const finalPct = clampPct(impact.final_score);
  const netDelta = impact.final_score - impact.baseline_score;
  const reduced = netDelta < -0.005;
  const increased = netDelta > 0.005;

  const spanLeft = Math.min(basePct, finalPct);
  const spanWidth = Math.max(2, Math.abs(finalPct - basePct));

  return (
    <div className="rounded-lg border border-slate-800 bg-slate-950/80 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="inline-flex items-center gap-1.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-300">
          <GitCommitHorizontal className="h-3.5 w-3.5 text-cyan-400" />
          Memory Impact
        </span>
        <div className="flex items-center gap-1.5 font-mono text-xs">
          <span className="text-slate-400">{formatScore(impact.baseline_score)}</span>
          <ArrowRight className="h-3 w-3 text-slate-500" />
          <span
            className={
              reduced
                ? 'font-bold text-emerald-300'
                : increased
                  ? 'font-bold text-rose-300'
                  : 'font-bold text-slate-200'
            }
          >
            {formatScore(impact.final_score)}
          </span>
          <span
            className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
              reduced
                ? 'bg-emerald-500/20 text-emerald-300'
                : increased
                  ? 'bg-rose-500/20 text-rose-300'
                  : 'bg-slate-800 text-slate-400'
            }`}
          >
            {formatDelta(netDelta)}
          </span>
        </div>
      </div>

      {/* Risk Scale Bar (0.0 -> 1.0) */}
      <div className="mt-2.5">
        <div className="relative h-2.5 w-full overflow-hidden rounded-full bg-slate-900 ring-1 ring-slate-800">
          {/* Baseline ghost fill */}
          <div
            className="absolute inset-y-0 left-0 bg-slate-700/60 transition-all duration-300"
            style={{ width: `${basePct}%` }}
          />
          {/* Final score fill */}
          <div
            className={`absolute inset-y-0 left-0 transition-all duration-300 ${
              finalPct >= 62
                ? 'bg-rose-500/80'
                : finalPct >= 28
                  ? 'bg-amber-400/80'
                  : 'bg-emerald-400/80'
            }`}
            style={{ width: `${finalPct}%` }}
          />
          {/* Delta highlight */}
          {Math.abs(netDelta) > 0.01 && (
            <div
              className={`absolute inset-y-0 transition-all duration-300 ${
                reduced ? 'bg-emerald-400/40' : 'bg-rose-400/45'
              }`}
              style={{ left: `${spanLeft}%`, width: `${spanWidth}%` }}
            />
          )}
          {/* Baseline marker */}
          <div
            title={`Baseline: ${formatScore(impact.baseline_score)}`}
            className="absolute inset-y-0 w-0.5 bg-slate-200/80"
            style={{ left: `${Math.min(99, basePct)}%` }}
          />
        </div>
        <div className="mt-1 flex justify-between font-mono text-[9px] text-slate-500">
          <span>0.00 SAFE</span>
          <span>0.28 SUSPICIOUS</span>
          <span>0.62 MALICIOUS</span>
          <span>1.00</span>
        </div>
      </div>

      {/* Per-Memory Delta Contributions */}
      {impact.contributions.length > 0 && (
        <div className="mt-2.5 space-y-1.5 border-t border-slate-800/80 pt-2">
          {impact.contributions.map((c, idx) => {
            const isNeg = c.delta < 0;
            const isPos = c.delta > 0;
            return (
              <div
                key={`${c.memory_id}-${idx}`}
                className="flex items-start justify-between gap-2 rounded border border-slate-800/80 bg-slate-900/60 px-2 py-1.5 text-[11px]"
              >
                <div className="min-w-0 flex-1">
                  <span className="mr-1.5 font-mono text-[10px] text-cyan-400">
                    {c.memory_id}
                  </span>
                  <span className="break-words text-slate-300">{c.reason}</span>
                </div>
                <span
                  className={`shrink-0 rounded border px-1.5 py-0.5 font-mono text-[10px] font-bold ${
                    isNeg
                      ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                      : isPos
                        ? 'border-rose-500/40 bg-rose-500/15 text-rose-300'
                        : 'border-slate-700 bg-slate-800 text-slate-300'
                  }`}
                >
                  {formatDelta(c.delta)}
                </span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
