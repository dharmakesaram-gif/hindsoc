import { Link2, Network, RefreshCw, ShieldAlert, Users } from 'lucide-react';
import type { CampaignTimeline } from '../types';

export function CampaignsView({
  campaigns,
  loading,
  error,
  onRefresh,
}: {
  campaigns: CampaignTimeline[];
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
}) {
  const totalWaves = campaigns.reduce((acc, c) => acc + c.waves.length, 0);
  const totalTargets = campaigns.reduce(
    (acc, c) => acc + (c.total_alerts ?? c.waves.reduce((wAcc, w) => wAcc + w.targets_count, 0)),
    0
  );
  const totalLinkedAlerts = campaigns.reduce(
    (acc, c) => acc + (c.linked_alerts ?? 0),
    0
  );
  const linkedWaves = campaigns.reduce(
    (acc, c) => acc + c.waves.filter((w) => w.linked).length,
    0
  );
  const linkedPct =
    totalTargets > 0
      ? Math.round((totalLinkedAlerts / totalTargets) * 100)
      : totalWaves > 0
        ? Math.round((linkedWaves / totalWaves) * 100)
        : 0;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-100">
            Campaign Threat Timeline (Rotating Domains &amp; Shared ASNs)
          </h2>
          <p className="text-xs text-slate-400">
            Tracks multi-day phishing waves across rotating sender domains and links them via Hindsight campaign memory.
          </p>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3.5 py-2 text-xs font-semibold text-cyan-200 transition hover:bg-cyan-500/25 disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-cyan-400"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh Campaigns
        </button>
      </div>

      {/* Summary KPI Strip */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-3.5">
          <div className="text-[11px] text-slate-400">Active Campaigns</div>
          <div className="mt-1 font-mono text-2xl font-bold text-rose-300">
            {campaigns.length}
          </div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-3.5">
          <div className="text-[11px] text-slate-400">Observed Waves</div>
          <div className="mt-1 font-mono text-2xl font-bold text-cyan-300">{totalWaves}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-3.5">
          <div className="text-[11px] text-slate-400">Targeted Employees</div>
          <div className="mt-1 font-mono text-2xl font-bold text-amber-300">{totalTargets}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-3.5">
          <div className="text-[11px] text-slate-400">Alerts Linked by Memory</div>
          <div className="mt-1 font-mono text-2xl font-bold text-emerald-300">
            {totalLinkedAlerts}/{totalTargets}{' '}
            <span className="text-xs font-normal text-slate-400">({linkedPct}%)</span>
          </div>
        </div>
      </div>

      {error ? (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-6 text-center text-xs text-rose-200">
          <p className="font-semibold">Unable to load campaign timeline</p>
          <p className="mt-1 text-rose-300/80">{error}</p>
          <button
            type="button"
            onClick={onRefresh}
            className="mt-3 rounded-lg border border-rose-400/40 bg-rose-500/20 px-3 py-1.5 font-mono text-[11px] font-semibold text-rose-100 hover:bg-rose-500/30"
          >
            Retry
          </button>
        </div>
      ) : loading && campaigns.length === 0 ? (
        <div className="flex h-48 items-center justify-center rounded-xl border border-slate-800 bg-slate-900/60 text-xs text-slate-400">
          Loading campaign intelligence...
        </div>
      ) : campaigns.length === 0 ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-8 text-center text-xs text-slate-400">
          No multi-wave campaigns detected yet in the current dataset.
        </div>
      ) : (
        <div className="space-y-4">
          {campaigns.map((camp) => {
            const campLinked = camp.waves.filter((w) => w.linked).length;
            const campTargets =
              camp.total_alerts ?? camp.waves.reduce((s, w) => s + w.targets_count, 0);

            return (
              <section
                key={camp.campaign_id}
                className="rounded-xl border border-slate-800 bg-slate-900/80 p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-3">
                  <div className="flex min-w-0 items-center gap-2.5">
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-rose-500/40 bg-rose-500/15 text-rose-300">
                      <ShieldAlert className="h-4 w-4" />
                    </div>
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-bold text-rose-300">
                          {camp.campaign_id}
                        </span>
                        <h3 className="truncate text-sm font-semibold text-white">
                          {camp.name}
                        </h3>
                      </div>
                      <p className="text-[11px] text-slate-400">
                        {camp.waves.length} wave(s) · {campTargets} total targeted alerts ({camp.linked_alerts} linked)
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 font-mono text-[11px]">
                    <span
                      className={`rounded border px-2 py-0.5 ${
                        campLinked > 0
                          ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                          : 'border-slate-700 bg-slate-800 text-slate-400'
                      }`}
                    >
                      {campLinked}/{camp.waves.length} waves linked
                    </span>
                  </div>
                </div>

                {/* Vertical SOC Wave Timeline */}
                <div className="mt-4 space-y-3 border-l-2 border-slate-800 pl-4">
                  {camp.waves.map((wave, idx) => (
                    <div
                      key={`${camp.campaign_id}-${wave.day}-${wave.sender_domain}-${idx}`}
                      className="relative rounded-lg border border-slate-800 bg-slate-950/80 p-3 transition hover:border-slate-700"
                    >
                      <span
                        className={`absolute -left-[22px] top-4 h-2.5 w-2.5 rounded-full ring-4 ring-slate-900 ${
                          wave.linked ? 'bg-emerald-400' : 'bg-rose-400'
                        }`}
                      />
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="rounded bg-cyan-500/15 px-2 py-0.5 font-mono text-[11px] font-bold text-cyan-300">
                            DAY {wave.day}
                          </span>
                          <span className="break-all font-mono text-xs font-semibold text-slate-100">
                            {wave.sender_domain}
                          </span>
                        </div>
                        <span
                          className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 font-mono text-[10px] font-semibold ${
                            wave.linked
                              ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                              : 'border-amber-500/40 bg-amber-500/15 text-amber-300'
                          }`}
                        >
                          <Link2 className="h-3 w-3" />
                          {wave.linked ? 'LINKED VIA MEMORY' : 'UNLINKED / INITIAL'}
                        </span>
                      </div>

                      <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-[11px] text-slate-400">
                        <span className="inline-flex items-center gap-1 font-mono">
                          <Network className="h-3.5 w-3.5 text-slate-500" />
                          ASN: <span className="text-slate-200">{wave.sender_asn}</span>
                        </span>
                        <span className="inline-flex items-center gap-1 font-mono">
                          <Users className="h-3.5 w-3.5 text-slate-500" />
                          Targets: <span className="text-slate-200">{wave.targets_count}</span>
                        </span>
                        <div className="flex flex-wrap items-center gap-1">
                          <span className="text-slate-500">Depts:</span>
                          {wave.departments.map((dept) => (
                            <span
                              key={dept}
                              className="rounded border border-slate-700 bg-slate-900 px-1.5 py-0.5 font-mono text-[10px] text-slate-300"
                            >
                              {dept}
                            </span>
                          ))}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            );
          })}
        </div>
      )}
    </div>
  );
}
