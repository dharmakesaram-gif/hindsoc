import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  Brain,
  CheckCircle2,
  Database,
  Play,
  RotateCcw,
  Shield,
  ShieldAlert,
  Sparkles,
  Zap,
} from 'lucide-react';
import { api } from './api';
import { LearningCurveView } from './components/LearningCurveView';
import { MemoryBankView } from './components/MemoryBankView';
import { VerdictBadge } from './components/VerdictBadge';
import type {
  EmailAlert,
  HealthInfo,
  MemoryRecord,
  SimulationSummary,
  TriageResult,
  VerdictType,
} from './types';

type Tab = 'triage' | 'curve' | 'memory';

export function App() {
  const [tab, setTab] = useState<Tab>('triage');
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [day, setDay] = useState<number>(1);
  const [alerts, setAlerts] = useState<EmailAlert[]>([]);
  const [selectedId, setSelectedId] = useState<string>('');
  const [filterVerdict, setFilterVerdict] = useState<string>('ALL');

  const [triageOff, setTriageOff] = useState<TriageResult | null>(null);
  const [triageOn, setTriageOn] = useState<TriageResult | null>(null);
  const [triaging, setTriaging] = useState<boolean>(false);

  const [reasonInput, setReasonInput] = useState<string>('');
  const [analystName, setAnalystName] = useState<string>('Priya Sharma');
  const [verdictFeedbackMsg, setVerdictFeedbackMsg] = useState<string>('');

  const [simulation, setSimulation] = useState<SimulationSummary | null>(null);
  const [simLoading, setSimLoading] = useState<boolean>(false);

  const [memories, setMemories] = useState<MemoryRecord[]>([]);
  const [memBank, setMemBank] = useState<string>('all');
  const [memQuery, setMemQuery] = useState<string>('');
  const [reflection, setReflection] = useState<string>('');
  const [reflecting, setReflecting] = useState<boolean>(false);

  const [demoStep, setDemoStep] = useState<number | null>(null);
  const [statusToast, setStatusToast] = useState<string>('');

  const selectedAlert = useMemo(
    () => alerts.find((a) => a.id === selectedId) ?? alerts[0] ?? null,
    [alerts, selectedId]
  );

  const loadHealth = useCallback(async () => {
    try {
      const h = await api.health();
      setHealth(h);
    } catch {
      // ignore initial boot race
    }
  }, []);

  const loadDayAlerts = useCallback(async (targetDay: number, preferTag?: string): Promise<string> => {
    const data = await api.getAlerts(targetDay);
    setAlerts(data);
    if (data.length > 0) {
      const preferred = preferTag
        ? data.find((a) => a.scenario_tag.includes(preferTag)) ?? data[0]
        : data[0];
      setSelectedId(preferred.id);
      setReasonInput(preferred.analyst_reason || preferred.ground_truth_reason);
      return preferred.id;
    }
    return '';
  }, []);

  const loadMemories = useCallback(async (q = memQuery, bank = memBank) => {
    const list = await api.getMemories(q, bank);
    setMemories(list);
  }, [memBank, memQuery]);

  const compareTriage = useCallback(async (alertId: string) => {
    if (!alertId) return;
    setTriaging(true);
    try {
      const [offRes, onRes] = await Promise.all([
        api.triage(alertId, false),
        api.triage(alertId, true),
      ]);
      setTriageOff(offRes);
      setTriageOn(onRes);
      await loadHealth();
    } finally {
      setTriaging(false);
    }
  }, [loadHealth]);

  useEffect(() => {
    loadHealth();
    loadDayAlerts(1, 'tallybilling');
    api.getMetrics().then(setSimulation).catch(() => {});
  }, [loadDayAlerts, loadHealth]);

  useEffect(() => {
    if (selectedAlert) {
      setReasonInput(selectedAlert.analyst_reason || selectedAlert.ground_truth_reason);
      setVerdictFeedbackMsg('');
      compareTriage(selectedAlert.id);
    }
  }, [selectedAlert?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (tab === 'memory') {
      loadMemories(memQuery, memBank);
    }
  }, [tab, memBank, memQuery, loadMemories]);

  const handleDayChange = async (nextDay: number, preferTag?: string): Promise<string> => {
    setDay(nextDay);
    return loadDayAlerts(nextDay, preferTag);
  };

  const handleVerdictSubmit = async (verdict: VerdictType) => {
    if (!selectedAlert) return;
    const reason = reasonInput.trim() || selectedAlert.ground_truth_reason;
    const res = await api.submitVerdict(selectedAlert.id, verdict, reason, analystName);
    setVerdictFeedbackMsg(
      `Retained ${res.memories_created.length} memory unit(s) into Hindsight! Re-running Memory ON vs OFF...`
    );
    await loadDayAlerts(day);
    setSelectedId(selectedAlert.id);
    await compareTriage(selectedAlert.id);
  };

  const handleSeedDemo = async () => {
    const res = await api.seedDemo(5);
    setStatusToast(`Seeded 5 days of analyst verdicts (${res.total_memories} Hindsight memories active).`);
    await loadHealth();
    await loadDayAlerts(day);
    if (selectedAlert) await compareTriage(selectedAlert.id);
    setTimeout(() => setStatusToast(''), 4000);
  };

  const handleReset = async () => {
    await api.resetMemory();
    setDemoStep(null);
    setStatusToast('Memory bank reset to Day 0 blank slate.');
    await loadHealth();
    const chosenId = await loadDayAlerts(day);
    if (chosenId) await compareTriage(chosenId);
    setTimeout(() => setStatusToast(''), 4000);
  };

  const runGuidedStep = async (step: number) => {
    setTab('triage');
    setDemoStep(step);
    let chosenId = '';
    if (step === 1) {
      await api.resetMemory();
      await api.seedDemo(0);
      chosenId = await handleDayChange(1, 'tallybilling');
      setStatusToast('Step 1 (Day 1): Memory is fresh — Tally invoice triggers false positive on BOTH sides.');
    } else if (step === 2) {
      await api.seedDemo(5);
      chosenId = await handleDayChange(7, 'tallybilling');
      setStatusToast('Step 2 (Day 7): Memory ON auto-closes Tally invoice with exact analyst citation!');
    } else if (step === 3) {
      await api.seedDemo(14);
      chosenId = await handleDayChange(21, 'campaign_gst');
      setStatusToast('Step 3 (Day 21): Attacker rotated GST domain — Memory ON links it to CAMP-GST-NOTICE!');
    }
    if (chosenId) {
      await compareTriage(chosenId);
    } else {
      await loadHealth();
    }
  };

  const handleRerunSim = async () => {
    setSimLoading(true);
    try {
      const next = await api.runSimulation(21);
      setSimulation(next);
    } finally {
      setSimLoading(false);
    }
  };

  const handleReflect = async (q: string) => {
    setReflecting(true);
    try {
      const res = await api.reflect(q, memBank);
      setReflection(res.reflection);
    } finally {
      setReflecting(false);
    }
  };

  const filteredAlerts = useMemo(() => {
    if (filterVerdict === 'ALL') return alerts;
    return alerts.filter((a) => {
      const eff = a.analyst_verdict || a.triaged_verdict || a.ground_truth;
      return eff === filterVerdict;
    });
  }, [alerts, filterVerdict]);

  const authChip = (label: string, val: string) => {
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
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* Top SOC Header */}
      <header className="border-b border-slate-800 bg-slate-900/90 backdrop-blur">
        <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-cyan-500/40 bg-cyan-500/15 text-cyan-300">
              <Shield className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="font-mono text-base font-bold tracking-tight text-white">
                  HINDSOC <span className="text-cyan-400">//</span> MEMORY-POWERED SOC
                </h1>
                <span className="rounded border border-slate-700 bg-slate-800 px-2 py-0.5 text-[10px] font-medium text-slate-300">
                  Northwind Finserv Pvt Ltd
                </span>
              </div>
              <p className="text-[11px] text-slate-400">
                Phishing Triage Agent that learns from analyst verdicts via Vectorize Hindsight
              </p>
            </div>
          </div>

          {/* Backend + LLM Status & Controls */}
          <div className="flex flex-wrap items-center gap-2">
            {health && (
              <div className="flex items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-950 px-2.5 py-1.5 font-mono text-[11px]">
                <Database className="h-3.5 w-3.5 text-cyan-400" />
                <span className="text-slate-400">MEM:</span>
                <span
                  className={
                    health.memory_backend === 'hindsight' ? 'text-emerald-300' : 'text-amber-300'
                  }
                >
                  {health.memory_backend.toUpperCase()}
                </span>
                <span className="text-slate-600">|</span>
                <span className="text-slate-400">LLM:</span>
                <span className={health.llm_backend === 'groq' ? 'text-emerald-300' : 'text-cyan-300'}>
                  {health.llm_backend.toUpperCase()}
                </span>
                <span className="text-slate-600">|</span>
                <span className="text-cyan-300">{health.memories_count} memories</span>
              </div>
            )}

            <button
              onClick={() => runGuidedStep(demoStep === 1 ? 2 : demoStep === 2 ? 3 : 1)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-gradient-to-r from-cyan-500 to-emerald-500 px-3 py-1.5 text-xs font-semibold text-slate-950 shadow-sm transition hover:brightness-110"
            >
              <Play className="h-3.5 w-3.5" />
              {demoStep ? `Guided Demo: Step ${demoStep}/3 (Next)` : 'Guided Demo (D1 → D7 → D21)'}
            </button>

            <button
              onClick={handleSeedDemo}
              className="inline-flex items-center gap-1 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-2.5 py-1.5 text-xs font-medium text-emerald-200 hover:bg-emerald-500/25"
            >
              <Zap className="h-3.5 w-3.5" />
              Seed 5 Days
            </button>

            <button
              onClick={handleReset}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs font-medium text-slate-300 hover:bg-slate-700"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Reset
            </button>
          </div>
        </div>

        {/* Nav Tabs */}
        <div className="mx-auto flex max-w-[1600px] items-center justify-between gap-3 border-t border-slate-800/80 px-4">
          <div className="flex gap-1">
            <button
              onClick={() => setTab('triage')}
              className={`inline-flex items-center gap-2 border-b-2 px-4 py-2.5 text-xs font-semibold transition ${
                tab === 'triage'
                  ? 'border-cyan-400 text-cyan-300'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              <ShieldAlert className="h-4 w-4" />
              SOC Triage Queue & Compare
            </button>
            <button
              onClick={() => setTab('curve')}
              className={`inline-flex items-center gap-2 border-b-2 px-4 py-2.5 text-xs font-semibold transition ${
                tab === 'curve'
                  ? 'border-cyan-400 text-cyan-300'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              <Activity className="h-4 w-4" />
              Learning Curve (21 Days)
            </button>
            <button
              onClick={() => setTab('memory')}
              className={`inline-flex items-center gap-2 border-b-2 px-4 py-2.5 text-xs font-semibold transition ${
                tab === 'memory'
                  ? 'border-cyan-400 text-cyan-300'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              <Brain className="h-4 w-4" />
              Memory Bank & Reflect
            </button>
          </div>

          {statusToast && (
            <div className="rounded bg-cyan-500/15 px-3 py-1 text-[11px] font-medium text-cyan-200">
              {statusToast}
            </div>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-[1600px] p-4">
        {tab === 'curve' && (
          <LearningCurveView
            summary={simulation}
            loading={simLoading}
            onRerun={handleRerunSim}
          />
        )}

        {tab === 'memory' && (
          <MemoryBankView
            memories={memories}
            activeBank={memBank}
            searchQuery={memQuery}
            reflection={reflection}
            reflecting={reflecting}
            onBankChange={setMemBank}
            onSearchChange={setMemQuery}
            onReflect={handleReflect}
          />
        )}

        {tab === 'triage' && (
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
            {/* Left Column: Day Selector & Alert Queue */}
            <div className="space-y-3 lg:col-span-4">
              <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-3">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-semibold text-slate-300">
                    ALERT QUEUE — DAY {day}/21
                  </span>
                  <div className="flex gap-1">
                    {[1, 7, 14, 21].map((d) => (
                      <button
                        key={d}
                        onClick={() => handleDayChange(d)}
                        className={`rounded px-2 py-0.5 font-mono text-[11px] font-semibold ${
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
                  onChange={(e) => handleDayChange(Number(e.target.value))}
                  className="mt-2.5 w-full accent-cyan-400"
                />

                <div className="mt-2.5 flex flex-wrap gap-1">
                  {['ALL', 'MALICIOUS', 'SUSPICIOUS', 'SAFE'].map((fv) => (
                    <button
                      key={fv}
                      onClick={() => setFilterVerdict(fv)}
                      className={`rounded px-2 py-0.5 font-mono text-[10px] ${
                        filterVerdict === fv
                          ? 'bg-slate-700 text-white'
                          : 'bg-slate-950 text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      {fv}
                    </button>
                  ))}
                </div>
              </div>

              <div className="max-h-[700px] space-y-2 overflow-y-auto pr-1">
                {filteredAlerts.map((a) => {
                  const isSel = selectedAlert?.id === a.id;
                  const effVerdict = a.analyst_verdict || a.triaged_verdict || a.ground_truth;
                  return (
                    <button
                      key={a.id}
                      onClick={() => setSelectedId(a.id)}
                      className={`w-full rounded-xl border p-3 text-left transition ${
                        isSel
                          ? 'border-cyan-500/70 bg-slate-900 shadow-lg shadow-cyan-500/5'
                          : 'border-slate-800/90 bg-slate-900/50 hover:border-slate-700'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-[11px] text-slate-400">
                          {a.id} · {a.recipient_dept}
                        </span>
                        <div className="flex items-center gap-1.5">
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
                      <div className="mt-1 flex items-center justify-between text-[11px] text-slate-400">
                        <span className="truncate font-mono">{a.sender_email}</span>
                        {a.campaign_id && (
                          <span className="ml-2 shrink-0 rounded bg-rose-500/15 px-1.5 py-0.5 font-mono text-[9px] text-rose-300">
                            {a.campaign_id}
                          </span>
                        )}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Right Column: Detail + Memory OFF/ON Side-by-Side + Analyst Feedback */}
            <div className="space-y-4 lg:col-span-8">
              {selectedAlert && (
                <>
                  {/* Email Forensics Card */}
                  <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <div className="flex items-center gap-2">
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
                        <h2 className="mt-1 text-base font-semibold text-white">
                          {selectedAlert.subject}
                        </h2>
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {authChip('SPF', selectedAlert.spf)}
                        {authChip('DKIM', selectedAlert.dkim)}
                        {authChip('DMARC', selectedAlert.dmarc)}
                      </div>
                    </div>

                    <div className="mt-3 grid grid-cols-1 gap-2 rounded-lg border border-slate-800 bg-slate-950/70 p-3 font-mono text-[11px] sm:grid-cols-2">
                      <div>
                        <span className="text-slate-500">From: </span>
                        <span className="text-slate-200">
                          {selectedAlert.sender_name} &lt;{selectedAlert.sender_email}&gt;
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-500">To: </span>
                        <span className="text-slate-200">
                          {selectedAlert.recipient_name} ({selectedAlert.recipient_dept})
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-500">Domain Age / ASN: </span>
                        <span className="text-slate-200">
                          {selectedAlert.domain_age_days}d · {selectedAlert.sender_asn}
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-500">Reply-To: </span>
                        <span
                          className={
                            selectedAlert.reply_to ? 'text-amber-300' : 'text-slate-400'
                          }
                        >
                          {selectedAlert.reply_to || 'Same as From'}
                        </span>
                      </div>
                    </div>

                    <pre className="mt-3 whitespace-pre-wrap rounded-lg border border-slate-800 bg-slate-950 p-3 text-xs leading-relaxed text-slate-300">
                      {selectedAlert.body}
                    </pre>

                    {(selectedAlert.urls.length > 0 || selectedAlert.attachments.length > 0) && (
                      <div className="mt-2.5 flex flex-wrap gap-2 font-mono text-[11px]">
                        {selectedAlert.urls.map((u) => (
                          <span
                            key={u}
                            className="rounded border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-amber-200"
                          >
                            URL: {u}
                          </span>
                        ))}
                        {selectedAlert.attachments.map((att) => (
                          <span
                            key={att}
                            className="rounded border border-rose-500/30 bg-rose-500/10 px-2 py-0.5 text-rose-200"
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
                    <div className="rounded-xl border border-rose-500/30 bg-slate-900/80 p-4">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <AlertTriangle className="h-4 w-4 text-rose-400" />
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
                          <p className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5 leading-relaxed text-slate-300">
                            {triageOff.reasoning}
                          </p>
                          <div className="text-[11px] text-slate-400">
                            <span className="font-semibold text-slate-300">Action: </span>
                            {triageOff.recommended_action}
                          </div>
                        </div>
                      )}
                    </div>

                    {/* MEMORY ON */}
                    <div className="rounded-xl border border-emerald-500/40 bg-slate-900/90 p-4 shadow-lg shadow-emerald-500/5">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <Sparkles className="h-4 w-4 text-emerald-400" />
                          <span className="font-mono text-xs font-bold text-emerald-300">
                            MEMORY ON (Hindsight Agent)
                          </span>
                        </div>
                        <div className="flex items-center gap-1.5">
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
                          <div className="flex flex-wrap items-center justify-between gap-2 text-slate-400">
                            <span>Confidence: {(triageOn.confidence * 100).toFixed(0)}%</span>
                            {triageOn.campaign_link && (
                              <span className="rounded border border-rose-500/40 bg-rose-500/15 px-2 py-0.5 font-mono text-[11px] text-rose-200">
                                Linked Campaign: {triageOn.campaign_link}
                              </span>
                            )}
                          </div>
                          <p className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5 leading-relaxed text-slate-200">
                            {triageOn.reasoning}
                          </p>
                          <div className="text-[11px] text-slate-400">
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
                                <div className="rounded border border-slate-800 bg-slate-950/60 p-2 text-[11px] text-slate-500">
                                  No prior memories recalled yet. Submit an analyst verdict below to teach HindSOC!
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
                                      <div className="flex items-center justify-between font-mono text-[10px]">
                                        <span>
                                          [{m.bank}] {m.id} {isCited ? '★ CITED' : ''}
                                        </span>
                                        <span>{(m.score * 100).toFixed(0)}%</span>
                                      </div>
                                      <div className="mt-1 leading-snug">{m.text}</div>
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
                        onChange={(e) => setAnalystName(e.target.value)}
                        className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs text-slate-200"
                        placeholder="Analyst name"
                      />
                    </div>

                    <div className="mt-3 flex flex-col gap-2.5 sm:flex-row">
                      <input
                        type="text"
                        value={reasonInput}
                        onChange={(e) => setReasonInput(e.target.value)}
                        className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
                        placeholder="Why is this SAFE or MALICIOUS? (e.g. Approved vendor tallybilling.in always has DKIM FAIL)"
                      />
                      <div className="flex shrink-0 gap-2">
                        <button
                          onClick={() => handleVerdictSubmit('SAFE')}
                          className="rounded-lg border border-emerald-500/50 bg-emerald-500/20 px-3 py-2 text-xs font-semibold text-emerald-200 hover:bg-emerald-500/30"
                        >
                          Mark SAFE
                        </button>
                        <button
                          onClick={() => handleVerdictSubmit('SUSPICIOUS')}
                          className="rounded-lg border border-amber-500/50 bg-amber-500/20 px-3 py-2 text-xs font-semibold text-amber-200 hover:bg-amber-500/30"
                        >
                          SUSPICIOUS
                        </button>
                        <button
                          onClick={() => handleVerdictSubmit('MALICIOUS')}
                          className="rounded-lg border border-rose-500/50 bg-rose-500/20 px-3 py-2 text-xs font-semibold text-rose-200 hover:bg-rose-500/30"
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
        )}
      </main>
    </div>
  );
}

export default App;
