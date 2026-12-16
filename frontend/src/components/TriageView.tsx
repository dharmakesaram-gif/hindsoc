import { useEffect, useRef } from 'react';
import {
  AlertTriangle,
  Brain,
  CheckCircle2,
  Inbox,
  ShieldAlert,
  Sparkles,
} from 'lucide-react';
import { MemoryImpactBar } from './MemoryImpactBar';
import { VerdictBadge } from './VerdictBadge';
import type { EmailAlert, TriageResult, VerdictType } from '../types';

function AuthChip({ label, val }: { label: string; val: string }) {
  const ok = val === 'PASS';
  return (
    <span
      className={`rounded border px-2 py-0.5 font-mono text-[11px] ${
        ok
          ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'
          : 'border-rose-500/40 bg-rose-500/10 text-rose-300'
      }`}
    >
      {label}: {val}
    </span>
  );
}

export function TriageView({
  day,
  alerts,
  filteredAlerts,
  selectedAlert,
  filterVerdict,
  triageOff,
  triageOn,
  triaging,
  alertsLoading,
  alertsError,
  reasonInput,
  analystName,
  verdictFeedbackMsg,
  memoriesCount,
  onDayChange,
  onFilterChange,
  onSelectAlert,
  onReasonChange,
  onAnalystChange,
  onSubmitVerdict,
  onRetryLoad,
  onStartGuidedDemo,
}: {
  day: number;
  alerts: EmailAlert[];
  filteredAlerts: EmailAlert[];
  selectedAlert: EmailAlert | null;
  filterVerdict: string;
  triageOff: TriageResult | null;
  triageOn: TriageResult | null;
  triaging: boolean;
  alertsLoading: boolean;
  alertsError: string | null;
  reasonInput: string;
  analystName: string;
  verdictFeedbackMsg: string;
  memoriesCount: number;
  onDayChange: (nextDay: number) => void;
  onFilterChange: (verdict: string) => void;
  onSelectAlert: (alert: EmailAlert) => void;
  onReasonChange: (val: string) => void;
  onAnalystChange: (val: string) => void;
  onSubmitVerdict: (verdict: VerdictType) => void;
  onRetryLoad: () => void;
  onStartGuidedDemo: () => void;
}) {
  const itemRefs = useRef<Record<string, HTMLButtonElement | null>>({});

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const tag = target?.tagName?.toLowerCase();
      if (tag === 'input' || tag === 'textarea' || tag === 'select' || target?.isContentEditable) {
        return;
      }
      if (filteredAlerts.length === 0) return;

      if (e.key === 'ArrowDown' || e.key === 'j') {
        e.preventDefault();
        const idx = selectedAlert
          ? filteredAlerts.findIndex((a) => a.id === selectedAlert.id)
          : -1;
        const nextIdx = Math.min(filteredAlerts.length - 1, idx + 1);
        const nextAlert = filteredAlerts[nextIdx];
        if (nextAlert) {
          onSelectAlert(nextAlert);
          itemRefs.current[nextAlert.id]?.scrollIntoView({ block: 'nearest' });
        }
      } else if (e.key === 'ArrowUp' || e.key === 'k') {
        e.preventDefault();
        const idx = selectedAlert
          ? filteredAlerts.findIndex((a) => a.id === selectedAlert.id)
          : 0;
        const prevIdx = Math.max(0, idx - 1);
        const prevAlert = filteredAlerts[prevIdx];
        if (prevAlert) {
          onSelectAlert(prevAlert);
          itemRefs.current[prevAlert.id]?.scrollIntoView({ block: 'nearest' });
        }
      }
    };

    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [filteredAlerts, selectedAlert, onSelectAlert]);

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
      {/* Left Column: Day Selector & Alert Queue */}
      <div className="min-w-0 space-y-3 lg:col-span-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-3">
          <div className="flex items-center justify-between gap-2">
            <span className="font-mono text-xs font-semibold text-slate-300">
              ALERT QUEUE — DAY {day}/21
            </span>
            <div className="flex gap-1">
              {[1, 7, 14, 21].map((d) => (
                <button
                  type="button"
                  key={d}
                  onClick={() => onDayChange(d)}
                  className={`rounded px-2 py-0.5 font-mono text-[11px] font-semibold focus-visible:outline-2 focus-visible:outline-cyan-400 ${
                    day === d
                      ? 'bg-cyan-500 text-slate-950'
                      : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
                  }`}
                >
                  D{d}
                </button>
              ))}
            </div>
          </div>

          <input
            type="range"
            min={1}
            max={21}
            value={day}
            aria-label="Select simulation day"
            onChange={(e) => onDayChange(Number(e.target.value))}
            className="mt-2.5 w-full accent-cyan-400"
          />

          <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap gap-1">
              {['ALL', 'MALICIOUS', 'SUSPICIOUS', 'SAFE'].map((fv) => (
                <button
                  type="button"
                  key={fv}
                  onClick={() => onFilterChange(fv)}
                  className={`rounded px-2 py-0.5 font-mono text-[10px] focus-visible:outline-2 focus-visible:outline-cyan-400 ${
                    filterVerdict === fv
                      ? 'bg-slate-700 text-white'
                      : 'bg-slate-950 text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {fv}
                </button>
              ))}
            </div>
            <span className="font-mono text-[10px] text-slate-500" title="Use ↑/↓ or j/k keys">
              {filteredAlerts.length}/{alerts.length} · ↑↓ nav
            </span>
          </div>
        </div>

        <div
          role="listbox"
          aria-label="Phishing alert queue"
          className="max-h-[700px] space-y-2 overflow-y-auto pr-1"
        >
          {alertsError ? (
            <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-5 text-center text-xs text-rose-200">
              <p className="font-semibold">Backend Connection Error</p>
              <p className="mt-1 break-words text-rose-300/80">{alertsError}</p>
              <button
                type="button"
                onClick={onRetryLoad}
                className="mt-3 rounded-lg border border-rose-400/40 bg-rose-500/20 px-3 py-1.5 font-mono text-[11px] font-semibold text-rose-100 hover:bg-rose-500/30"
              >
                Retry Loading Alerts
              </button>
            </div>
          ) : alertsLoading ? (
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 text-center text-xs text-slate-400">
              Loading Day {day} alerts...
            </div>
          ) : filteredAlerts.length === 0 ? (
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 text-center text-xs text-slate-400">
              <Inbox className="mx-auto mb-2 h-6 w-6 text-slate-500" />
              <p>
                {alerts.length === 0
                  ? `No alerts found for Day ${day}.`
                  : `No ${filterVerdict} alerts on Day ${day}.`}
              </p>
              {filterVerdict !== 'ALL' && (
                <button
                  type="button"
                  onClick={() => onFilterChange('ALL')}
                  className="mt-2.5 rounded border border-slate-700 bg-slate-800 px-2.5 py-1 font-mono text-[11px] text-slate-200 hover:bg-slate-700"
                >
                  Show all alerts
                </button>
              )}
            </div>
          ) : (
            filteredAlerts.map((a) => {
              const isSel = selectedAlert?.id === a.id;
              const effVerdict = a.analyst_verdict || a.triaged_verdict || a.ground_truth;
              return (
                <button
                  type="button"
                  key={a.id}
                  ref={(el) => {
                    itemRefs.current[a.id] = el;
                  }}
                  role="option"
                  aria-selected={isSel}
                  onClick={() => onSelectAlert(a)}
                  className={`w-full rounded-xl border p-3 text-left transition focus-visible:outline-2 focus-visible:outline-cyan-400 ${
                    isSel
                      ? 'border-cyan-500/70 bg-slate-900 shadow-lg shadow-cyan-500/5'
                      : 'border-slate-800/90 bg-slate-900/50 hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate font-mono text-[11px] text-slate-400">
                      {a.id} · {a.recipient_dept}
                    </span>
                    <div className="flex shrink-0 items-center gap-1.5">
                      {a.auto_closed && (
                        <span className="rounded bg-emerald-500/20 px-1.5 py-0.5 font-mono text-[9px] text-emerald-300">
                          AUTO-CLOSED
                        </span>
                      )}
                      <VerdictBadge verdict={effVerdict} size="xs" />
                    </div>
                  </div>
                  <div className="mt-1 truncate text-xs font-semibold text-slate-100">
                    {a.subject}
                  </div>
                  <div className="mt-1 flex items-center justify-between gap-2 text-[11px] text-slate-400">
                    <span className="min-w-0 truncate font-mono">{a.sender_email}</span>
                    {a.campaign_id && (
                      <span className="shrink-0 rounded bg-rose-500/15 px-1.5 py-0.5 font-mono text-[9px] text-rose-300">
                        {a.campaign_id}
                      </span>
                    )}
                  </div>
                </button>
              );
            })
          )}
        </div>
      </div>

      {/* Right Column: Detail + Memory OFF/ON Side-by-Side + Analyst Feedback */}
      <div className="min-w-0 space-y-4 lg:col-span-8">
        {!selectedAlert ? (
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-10 text-center">
            <ShieldAlert className="mx-auto mb-3 h-8 w-8 text-cyan-400/70" />
            <h2 className="text-sm font-semibold text-slate-200">
              Select an alert from the queue to compare Memory OFF vs Memory ON
            </h2>
            <p className="mx-auto mt-1.5 max-w-md text-xs text-slate-400">
              Start with Day 1 to see a stateless false positive, or run the 3-step Guided Demo to watch Hindsight memory compound across 21 days.
            </p>
            <button
              type="button"
              onClick={onStartGuidedDemo}
              className="mt-4 rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400"
            >
              Launch Guided Demo (D1 → D7 → D21)
            </button>
          </div>
        ) : (
          <>
            {/* Email Forensics Card */}
            <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs text-cyan-400">{selectedAlert.id}</span>
                    <span className="text-xs text-slate-500">·</span>
                    <span className="text-xs text-slate-400">
                      Scenario: <code className="text-slate-300">{selectedAlert.scenario_tag}</code>
                    </span>
                    {selectedAlert.analyst_verdict && (
                      <span className="rounded border border-emerald-500/40 bg-emerald-500/10 px-2 py-0.5 text-[10px] text-emerald-300">
                        Analyst Verified: {selectedAlert.analyst_verdict}
                      </span>
                    )}
                  </div>
                  <h2 className="mt-1 break-words text-base font-semibold text-white">
                    {selectedAlert.subject}
                  </h2>
                </div>
                <div className="flex shrink-0 flex-wrap gap-1.5">
                  <AuthChip label="SPF" val={selectedAlert.spf} />
                  <AuthChip label="DKIM" val={selectedAlert.dkim} />
                  <AuthChip label="DMARC" val={selectedAlert.dmarc} />
                </div>
              </div>

              <div className="mt-3 grid grid-cols-1 gap-2 rounded-lg border border-slate-800 bg-slate-950/70 p-3 font-mono text-[11px] sm:grid-cols-2">
                <div className="min-w-0 break-words">
                  <span className="text-slate-500">From: </span>
                  <span className="text-slate-200">
                    {selectedAlert.sender_name} &lt;{selectedAlert.sender_email}&gt;
                  </span>
                </div>
                <div className="min-w-0 break-words">
                  <span className="text-slate-500">To: </span>
                  <span className="text-slate-200">
                    {selectedAlert.recipient_name} ({selectedAlert.recipient_dept})
                  </span>
                </div>
                <div className="min-w-0 break-words">
                  <span className="text-slate-500">Domain Age / ASN: </span>
                  <span className="text-slate-200">
                    {selectedAlert.domain_age_days}d · {selectedAlert.sender_asn}
                  </span>
                </div>
                <div className="min-w-0 break-words">
                  <span className="text-slate-500">Reply-To: </span>
                  <span className={selectedAlert.reply_to ? 'text-amber-300' : 'text-slate-400'}>
                    {selectedAlert.reply_to || 'Same as From'}
                  </span>
                </div>
              </div>

              <pre className="mt-3 whitespace-pre-wrap break-words rounded-lg border border-slate-800 bg-slate-950 p-3 text-xs leading-relaxed text-slate-300">
                {selectedAlert.body}
              </pre>

              {(selectedAlert.urls.length > 0 || selectedAlert.attachments.length > 0) && (
                <div className="mt-2.5 flex flex-wrap gap-2 font-mono text-[11px]">
                  {selectedAlert.urls.map((u) => (
                    <span
                      key={u}
                      className="max-w-full break-all rounded border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-amber-200"
                    >
                      URL: {u}
                    </span>
                  ))}
                  {selectedAlert.attachments.map((att) => (
                    <span
                      key={att}
                      className="max-w-full break-all rounded border border-rose-500/30 bg-rose-500/10 px-2 py-0.5 text-rose-200"
                    >
                      ATT: {att}
                    </span>
                  ))}
                </div>
              )}

              {triageOn?.forensics.risk_signals && triageOn.forensics.risk_signals.length > 0 && (
                <div className="mt-3 flex flex-wrap items-center gap-1.5">
                  <span className="text-[11px] font-semibold text-slate-400">
                    Forensic Signals:
                  </span>
                  {triageOn.forensics.risk_signals.map((sig) => (
                    <span
                      key={sig}
                      className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300"
                    >
                      {sig}
                    </span>
                  ))}
                </div>
              )}
            </div>

            {/* Memory OFF vs Memory ON Side-by-Side Comparison */}
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {/* MEMORY OFF */}
              <div className="min-w-0 rounded-xl border border-rose-500/30 bg-slate-900/80 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400" />
                    <span className="font-mono text-xs font-bold text-rose-300">
                      MEMORY OFF (Stateless AI)
                    </span>
                  </div>
                  {triageOff && <VerdictBadge verdict={triageOff.verdict} size="md" />}
                </div>

                {triaging || !triageOff ? (
                  <div className="mt-4 text-xs text-slate-400">Analyzing statelessly...</div>
                ) : (
                  <div className="mt-3 space-y-2.5 text-xs">
                    <div className="flex items-center justify-between text-slate-400">
                      <span>Confidence: {(triageOff.confidence * 100).toFixed(0)}%</span>
                      <span className="font-mono text-rose-300">0 memories recalled</span>
                    </div>
                    <p className="break-words rounded-lg border border-slate-800 bg-slate-950/70 p-2.5 leading-relaxed text-slate-300">
                      {triageOff.reasoning}
                    </p>
                    <div className="break-words text-[11px] text-slate-400">
                      <span className="font-semibold text-slate-300">Action: </span>
                      {triageOff.recommended_action}
                    </div>
                  </div>
                )}
              </div>

              {/* MEMORY ON */}
              <div
                className={`min-w-0 rounded-xl border bg-slate-900/90 p-4 shadow-lg ${
                  triageOn?.memory_conflict
                    ? 'border-amber-500/60 shadow-amber-500/10'
                    : 'border-emerald-500/40 shadow-emerald-500/5'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Sparkles className="h-4 w-4 shrink-0 text-emerald-400" />
                    <span className="font-mono text-xs font-bold text-emerald-300">
                      MEMORY ON (Hindsight Agent)
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {triageOn?.memory_conflict && (
                      <span className="inline-flex items-center gap-1 rounded border border-amber-400/60 bg-amber-500/20 px-2 py-0.5 font-mono text-[10px] font-bold text-amber-200">
                        <AlertTriangle className="h-3 w-3" /> MEMORY CONFLICT
                      </span>
                    )}
                    {triageOn?.auto_close && (
                      <span className="inline-flex items-center gap-1 rounded border border-emerald-400/50 bg-emerald-500/20 px-2 py-0.5 font-mono text-[10px] font-bold text-emerald-200">
                        <CheckCircle2 className="h-3 w-3" /> AUTO-CLOSED
                      </span>
                    )}
                    {triageOn && <VerdictBadge verdict={triageOn.verdict} size="md" />}
                  </div>
                </div>

                {triaging || !triageOn ? (
                  <div className="mt-4 text-xs text-slate-400">Recalling Hindsight memories...</div>
                ) : (
                  <div className="mt-3 space-y-2.5 text-xs">
                    {triageOn.memory_conflict && (
                      <div
                        role="alert"
                        className="rounded-lg border border-amber-500/60 bg-amber-500/15 p-3 text-xs text-amber-100"
                      >
                        <div className="flex items-center gap-1.5 font-mono text-[11px] font-bold uppercase tracking-wide text-amber-300">
                          <AlertTriangle className="h-4 w-4 shrink-0" />
                          MEMORY CONFLICT — POISONING DEFENSE TRIGGERED
                        </div>
                        <p className="mt-1 break-words leading-relaxed text-amber-100/90">
                          {triageOn.conflict_reason ||
                            'Prior SAFE memory conflicted with anomalous auth fingerprint, ASN mismatch, or malicious payload. Auto-close blocked.'}
                        </p>
                      </div>
                    )}

                    <div className="flex flex-wrap items-center justify-between gap-2 text-slate-400">
                      <span>Confidence: {(triageOn.confidence * 100).toFixed(0)}%</span>
                      {triageOn.campaign_link && (
                        <span className="rounded border border-rose-500/40 bg-rose-500/15 px-2 py-0.5 font-mono text-[11px] text-rose-200">
                          Linked Campaign: {triageOn.campaign_link}
                        </span>
                      )}
                    </div>

                    {triageOn.memory_impact && (
                      <MemoryImpactBar impact={triageOn.memory_impact} />
                    )}

                    <p className="break-words rounded-lg border border-slate-800 bg-slate-950/70 p-2.5 leading-relaxed text-slate-200">
                      {triageOn.reasoning}
                    </p>
                    <div className="break-words text-[11px] text-slate-400">
                      <span className="font-semibold text-slate-300">Action: </span>
                      {triageOn.recommended_action}
                    </div>

                    {/* Memories Recalled Panel */}
                    <div className="pt-1">
                      <div className="mb-1.5 flex items-center justify-between text-[11px] font-semibold text-cyan-300">
                        <span className="inline-flex items-center gap-1.5">
                          <Brain className="h-3.5 w-3.5" />
                          Memories Recalled ({triageOn.memories_used.length})
                        </span>
                        <span className="font-mono text-[10px] text-slate-400">
                          {triageOn.cited_memory_ids.length} cited in verdict
                        </span>
                      </div>
                      <div className="max-h-44 space-y-1.5 overflow-y-auto pr-1">
                        {triageOn.memories_used.length === 0 ? (
                          <div className="rounded border border-slate-800 bg-slate-950/60 p-2.5 text-[11px] text-slate-400">
                            {memoriesCount === 0
                              ? 'Fresh Day 0 memory bank (0 memories). Submit an analyst verdict below or click Guided Demo to teach HindSOC.'
                              : 'No matching memories recalled for this sender/lure yet. Submit an analyst verdict below to teach HindSOC!'}
                          </div>
                        ) : (
                          triageOn.memories_used.map((m) => {
                            const isCited = triageOn.cited_memory_ids.includes(m.id);
                            return (
                              <div
                                key={m.id}
                                className={`rounded border p-2 text-[11px] ${
                                  isCited
                                    ? 'border-emerald-500/50 bg-emerald-500/10 text-emerald-100'
                                    : 'border-slate-800 bg-slate-950/60 text-slate-400'
                                }`}
                              >
                                <div className="flex items-center justify-between gap-2 font-mono text-[10px]">
                                  <span className="truncate">
                                    [{m.bank}] {m.id} {isCited ? '★ CITED' : ''}
                                  </span>
                                  <span className="shrink-0">{(m.score * 100).toFixed(0)}%</span>
                                </div>
                                <div className="mt-1 break-words leading-snug">{m.text}</div>
                              </div>
                            );
                          })
                        )}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Analyst Verdict Feedback (Retain into Hindsight) */}
            <div className="rounded-xl border border-cyan-500/30 bg-slate-900/80 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-cyan-300">
                    Teach HindSOC — Submit Analyst Verdict (Hindsight Retain)
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    Your verdict and technical rationale are stored in Hindsight so future alerts learn automatically.
                  </p>
                </div>
                <input
                  type="text"
                  value={analystName}
                  aria-label="Analyst name"
                  onChange={(e) => onAnalystChange(e.target.value)}
                  className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs text-slate-200 focus:border-cyan-500 focus:outline-none"
                  placeholder="Analyst name"
                />
              </div>

              <div className="mt-3 flex flex-col gap-2.5 sm:flex-row">
                <input
                  type="text"
                  value={reasonInput}
                  aria-label="Technical verdict rationale"
                  onChange={(e) => onReasonChange(e.target.value)}
                  className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
                  placeholder="Why is this SAFE or MALICIOUS? (e.g. Approved vendor tallybilling.in always has DKIM FAIL)"
                />
                <div className="flex shrink-0 flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => onSubmitVerdict('SAFE')}
                    className="rounded-lg border border-emerald-500/50 bg-emerald-500/20 px-3 py-2 text-xs font-semibold text-emerald-200 hover:bg-emerald-500/30 focus-visible:outline-2 focus-visible:outline-emerald-400"
                  >
                    Mark SAFE
                  </button>
                  <button
                    type="button"
                    onClick={() => onSubmitVerdict('SUSPICIOUS')}
                    className="rounded-lg border border-amber-500/50 bg-amber-500/20 px-3 py-2 text-xs font-semibold text-amber-200 hover:bg-amber-500/30 focus-visible:outline-2 focus-visible:outline-amber-400"
                  >
                    SUSPICIOUS
                  </button>
                  <button
                    type="button"
                    onClick={() => onSubmitVerdict('MALICIOUS')}
                    className="rounded-lg border border-rose-500/50 bg-rose-500/20 px-3 py-2 text-xs font-semibold text-rose-200 hover:bg-rose-500/30 focus-visible:outline-2 focus-visible:outline-rose-400"
                  >
                    MALICIOUS
                  </button>
                </div>
              </div>

              {verdictFeedbackMsg && (
                <div className="mt-2.5 text-xs font-medium text-emerald-300">
                  {verdictFeedbackMsg}
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
