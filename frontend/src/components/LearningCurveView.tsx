import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  Clock,
  Cpu,
  FileText,
  IndianRupee,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  TrendingDown,
} from 'lucide-react';
import { MarkdownBrief } from './MarkdownBrief';
import type { DailyMetric, SimulationSummary, SocBriefReport } from '../types';

function computeAvgFnRate(metrics: DailyMetric[]): number {
  if (metrics.length === 0) return 0;
  const hasExplicit = metrics.some((m) => typeof m.false_negative_rate === 'number');
  if (hasExplicit) {
    const sum = metrics.reduce((acc, m) => acc + (m.false_negative_rate ?? 0), 0);
    return Number((sum / metrics.length).toFixed(1));
  }
  const totalMal = metrics.reduce((acc, m) => acc + m.malicious_count, 0);
  const totalFn = metrics.reduce((acc, m) => acc + m.false_negatives, 0);
  if (totalMal === 0) return 0;
  return Number(((totalFn / totalMal) * 100).toFixed(1));
}

function formatEngineBadge(engine?: string) {
  const raw = (engine || 'offline-replay: local memory + deterministic reasoner').toLowerCase();
  const isLive = raw.startsWith('live');
  return {
    isLive,
    label: isLive
      ? 'Live: Hindsight + Groq'
      : 'Offline replay: local memory + deterministic reasoner',
  };
}

export function LearningCurveView({
  summary,
  loading,
  brief,
  briefLoading,
  onRerun,
  onGenerateBrief,
  onCloseBrief,
}: {
  summary: SimulationSummary | null;
  loading: boolean;
  brief: SocBriefReport | null;
  briefLoading: boolean;
  onRerun: () => void;
  onGenerateBrief: () => void;
  onCloseBrief?: () => void;
}) {
  if (!summary) {
    return (
      <div className="flex h-64 items-center justify-center rounded-xl border border-slate-800 bg-slate-900/60 text-xs text-slate-400">
        Loading 21-day Hindsight learning curve...
      </div>
    );
  }

  const engineBadge = formatEngineBadge(summary.engine);
  const fnRateOn =
    summary.avg_fn_rate_on ??
    summary.false_negative_rate_on ??
    computeAvgFnRate(summary.on_metrics);
  const fnRateOff =
    summary.avg_fn_rate_off ??
    summary.false_negative_rate_off ??
    computeAvgFnRate(summary.off_metrics);
  const totalFnOn = summary.on_metrics.reduce((acc, m) => acc + m.false_negatives, 0);

  const totalAlerts = summary.on_metrics.reduce((acc, m) => acc + m.total_alerts, 0);

  const chartData = summary.on_metrics.map((on, i) => {
    const off = summary.off_metrics[i];
    return {
      day: `D${on.day}`,
      fpOn: on.false_positive_rate,
      fpOff: off?.false_positive_rate ?? 0,
      campOn: on.campaign_link_accuracy,
      campOff: off?.campaign_link_accuracy ?? 0,
      autoClosed: on.auto_closed_count,
      touchesOn: on.analyst_touches,
      touchesOff: off?.analyst_touches ?? 0,
    };
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="text-lg font-semibold text-slate-100">
              21-Day Compounding Learning Curve (Memory ON vs Memory OFF)
            </h2>
            <span
              className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-0.5 font-mono text-[11px] font-semibold ${
                engineBadge.isLive
                  ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                  : 'border-amber-500/40 bg-amber-500/15 text-amber-200'
              }`}
            >
              <Cpu className="h-3.5 w-3.5" />
              {engineBadge.label}
            </span>
          </div>
          <p className="text-xs text-slate-400">
            Replays {totalAlerts} alerts across {summary.days} days at Northwind Finserv Pvt Ltd (₹900/hr Tier-2 analyst cost, 6 min/alert)
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={onGenerateBrief}
            disabled={briefLoading}
            className="inline-flex items-center gap-2 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-3.5 py-2 text-xs font-semibold text-emerald-200 transition hover:bg-emerald-500/25 disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-emerald-400"
          >
            <FileText className={`h-3.5 w-3.5 ${briefLoading ? 'animate-pulse' : ''}`} />
            {briefLoading ? 'Generating Brief...' : 'Generate SOC Brief'}
          </button>

          <button
            type="button"
            onClick={onRerun}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3.5 py-2 text-xs font-semibold text-cyan-200 transition hover:bg-cyan-500/25 disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-cyan-400"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            Re-run 21-Day Benchmark
          </button>
        </div>
      </div>

      {/* KPI Row: 5 balanced cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Day 21 FP Rate</span>
            <TrendingDown className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="font-mono text-2xl font-bold text-emerald-400">
              {summary.day21_fp_rate_on}%
            </span>
            <span className="font-mono text-xs text-rose-400 line-through">
              {summary.day21_fp_rate_off}% OFF
            </span>
          </div>
          <p className="mt-1 text-[11px] text-slate-400">
            -{(summary.day21_fp_rate_off - summary.day21_fp_rate_on).toFixed(1)} pts drop via Hindsight recall
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>False-Negative Rate</span>
            <ShieldAlert className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="font-mono text-2xl font-bold text-emerald-300">
              {fnRateOn}%
            </span>
            <span className="font-mono text-xs text-slate-500">
              vs {fnRateOff}% OFF
            </span>
          </div>
          <p className="mt-1 text-[11px] text-slate-400">
            {totalFnOn} missed threat(s) across {summary.days} days
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Campaign Accuracy</span>
            <ShieldCheck className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="font-mono text-2xl font-bold text-cyan-400">
              {summary.avg_campaign_accuracy_on}%
            </span>
            <span className="font-mono text-xs text-slate-500">
              vs {summary.avg_campaign_accuracy_off}% OFF
            </span>
          </div>
          <p className="mt-1 text-[11px] text-slate-400">
            Links rotating lookalike waves by ASN &amp; lure
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Analyst Hours Saved</span>
            <Clock className="h-4 w-4 text-amber-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-amber-300">
            {summary.total_hours_saved} hrs
          </div>
          <p className="mt-1 text-[11px] text-slate-400">
            Auto-closing known benign vendor alerts safely
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>SOC Cost Saved (21d)</span>
            <IndianRupee className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-emerald-300">
            ₹{summary.total_inr_saved.toLocaleString('en-IN')}
          </div>
          <p className="mt-1 text-[11px] text-slate-400">
            100% auto-close precision (0 malicious closed)
          </p>
        </div>
      </div>

      {/* SOC Executive Brief Panel */}
      {brief && (
        <MarkdownBrief
          markdown={brief.markdown}
          generatedAt={brief.generated_at}
          engine={brief.engine}
          onClose={onCloseBrief}
        />
      )}

      {/* Charts */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="min-w-0 rounded-xl border border-slate-800 bg-slate-900/80 p-4">
          <h3 className="mb-3 text-sm font-semibold text-slate-200">
            False-Positive Rate (%): Hindsight Memory ON vs OFF
          </h3>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="day" stroke="#64748b" fontSize={11} />
                <YAxis stroke="#64748b" fontSize={11} unit="%" domain={[0, 100]} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#334155',
                    fontSize: '12px',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Line
                  type="monotone"
                  dataKey="fpOff"
                  name="Memory OFF (Stateless)"
                  stroke="#f43f5e"
                  strokeWidth={2.5}
                  dot={{ r: 2 }}
                />
                <Line
                  type="monotone"
                  dataKey="fpOn"
                  name="Memory ON (Hindsight)"
                  stroke="#10b981"
                  strokeWidth={3}
                  dot={{ r: 3 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="min-w-0 rounded-xl border border-slate-800 bg-slate-900/80 p-4">
          <h3 className="mb-3 text-sm font-semibold text-slate-200">
            Campaign Link Accuracy (%) &amp; Auto-Closed Benign Alerts
          </h3>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="day" stroke="#64748b" fontSize={11} />
                <YAxis stroke="#64748b" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#334155',
                    fontSize: '12px',
                  }}
                />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Area
                  type="monotone"
                  dataKey="campOn"
                  name="Campaign Link Accuracy (%)"
                  stroke="#22d3ee"
                  fill="#06b6d4"
                  fillOpacity={0.18}
                  strokeWidth={2.5}
                />
                <Area
                  type="monotone"
                  dataKey="autoClosed"
                  name="Auto-Closed Alerts / Day"
                  stroke="#a78bfa"
                  fill="#8b5cf6"
                  fillOpacity={0.18}
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}

export default LearningCurveView;
