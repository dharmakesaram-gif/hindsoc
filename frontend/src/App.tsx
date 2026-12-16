import { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity,
  Brain,
  Database,
  Play,
  Radar,
  RotateCcw,
  Shield,
  ShieldAlert,
  Zap,
} from 'lucide-react';
import { api } from './api';
import { CampaignsView } from './components/CampaignsView';
import { MemoryBankView } from './components/MemoryBankView';
import { ToastBanner, type ToastMessage } from './components/ToastBanner';
import { TriageView } from './components/TriageView';
import type {
  CampaignTimeline,
  EmailAlert,
  HealthInfo,
  MemoryRecord,
  SimulationSummary,
  SocBriefReport,
  TriageResult,
  VerdictType,
} from './types';

const LearningCurveView = lazy(() => import('./components/LearningCurveView'));

type Tab = 'triage' | 'campaigns' | 'curve' | 'memory';

export function App() {
  const [tab, setTab] = useState<Tab>('triage');
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [day, setDay] = useState<number>(1);
  const [alerts, setAlerts] = useState<EmailAlert[]>([]);
  const [alertsLoading, setAlertsLoading] = useState<boolean>(true);
  const [alertsError, setAlertsError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string>('');
  const [filterVerdict, setFilterVerdict] = useState<string>('ALL');

  const [triageOff, setTriageOff] = useState<TriageResult | null>(null);
  const [triageOn, setTriageOn] = useState<TriageResult | null>(null);
  const [triaging, setTriaging] = useState<boolean>(false);

  const [reasonInput, setReasonInput] = useState<string>('');
  const [analystName, setAnalystName] = useState<string>('Priya Sharma');
  const [verdictFeedbackMsg, setVerdictFeedbackMsg] = useState<string>('');

  const [campaigns, setCampaigns] = useState<CampaignTimeline[]>([]);
  const [campaignsLoading, setCampaignsLoading] = useState<boolean>(false);
  const [campaignsError, setCampaignsError] = useState<string | null>(null);

  const [simulation, setSimulation] = useState<SimulationSummary | null>(null);
  const [simLoading, setSimLoading] = useState<boolean>(false);
  const [brief, setBrief] = useState<SocBriefReport | null>(null);
  const [briefLoading, setBriefLoading] = useState<boolean>(false);

  const [memories, setMemories] = useState<MemoryRecord[]>([]);
  const [memBank, setMemBank] = useState<string>('all');
  const [memQuery, setMemQuery] = useState<string>('');
  const [reflection, setReflection] = useState<string>('');
  const [reflecting, setReflecting] = useState<boolean>(false);
  const [deletingMemId, setDeletingMemId] = useState<string | null>(null);

  const [demoStep, setDemoStep] = useState<number | null>(null);
  const [statusToast, setStatusToast] = useState<string>('');
  const [toasts, setToasts] = useState<ToastMessage[]>([]);
  const toastIdRef = useRef(1);

  const pushToast = useCallback((kind: ToastMessage['kind'], text: string) => {
    const id = toastIdRef.current++;
    setToasts((prev) => [...prev.slice(-3), { id, kind, text }]);
    if (kind !== 'error') {
      setTimeout(() => {
        setToasts((prev) => prev.filter((t) => t.id !== id));
      }, 4500);
    }
  }, []);

  const dismissToast = useCallback((id: number) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const selectedAlert = useMemo(
    () => alerts.find((a) => a.id === selectedId) ?? alerts[0] ?? null,
    [alerts, selectedId]
  );

  const filteredAlerts = useMemo(() => {
    if (filterVerdict === 'ALL') return alerts;
    return alerts.filter((a) => {
      const eff = a.analyst_verdict || a.triaged_verdict || a.ground_truth;
      return eff === filterVerdict;
    });
  }, [alerts, filterVerdict]);

  const loadHealth = useCallback(async () => {
    try {
      const h = await api.health();
      setHealth(h);
    } catch {
      // surfaced by primary requests
    }
  }, []);

  const compareTriage = useCallback(
    async (alertId: string) => {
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
      } catch (err) {
        pushToast('error', err instanceof Error ? err.message : 'Failed to triage alert.');
      } finally {
        setTriaging(false);
      }
    },
    [loadHealth, pushToast]
  );

  const loadDayAlerts = useCallback(
    async (targetDay: number, preferTag?: string, keepSelectedId?: string): Promise<EmailAlert | null> => {
      setAlertsLoading(true);
      setAlertsError(null);
      try {
        const data = await api.getAlerts(targetDay);
        setAlerts(data);
        if (data.length > 0) {
          const preferred = keepSelectedId
            ? data.find((a) => a.id === keepSelectedId) ?? data[0]
            : preferTag
              ? data.find((a) => a.scenario_tag.includes(preferTag)) ?? data[0]
              : data[0];
          setSelectedId(preferred.id);
          setReasonInput(preferred.analyst_reason || preferred.ground_truth_reason);
          setVerdictFeedbackMsg('');
          return preferred;
        }
        setSelectedId('');
        setTriageOff(null);
        setTriageOn(null);
        return null;
      } catch (err) {
        const msg = err instanceof Error ? err.message : 'Failed to load alerts.';
        setAlertsError(msg);
        pushToast('error', msg);
        return null;
      } finally {
        setAlertsLoading(false);
      }
    },
    [pushToast]
  );

  const loadMemories = useCallback(
    async (q = memQuery, bank = memBank) => {
      try {
        const list = await api.getMemories(q, bank);
        setMemories(list);
      } catch (err) {
        pushToast('error', err instanceof Error ? err.message : 'Failed to load memories.');
      }
    },
    [memBank, memQuery, pushToast]
  );

  const loadCampaigns = useCallback(async () => {
    setCampaignsLoading(true);
    setCampaignsError(null);
    try {
      const data = await api.getCampaigns();
      setCampaigns(data);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Failed to load campaigns.';
      setCampaignsError(msg);
      pushToast('error', msg);
    } finally {
      setCampaignsLoading(false);
    }
  }, [pushToast]);

  const loadMetrics = useCallback(async () => {
    try {
      const data = await api.getMetrics();
      setSimulation(data);
    } catch (err) {
      pushToast('error', err instanceof Error ? err.message : 'Failed to load simulation metrics.');
    }
  }, [pushToast]);

  // Initial bootstrap (async inside effect so no synchronous setState warning)
  useEffect(() => {
    let active = true;
    void (async () => {
      try {
        const [h, dayAlerts] = await Promise.all([api.health(), api.getAlerts(1)]);
        if (!active) return;
        setHealth(h);
        setAlerts(dayAlerts);
        setAlertsLoading(false);
        if (dayAlerts.length > 0) {
          const preferred =
            dayAlerts.find((a) => a.scenario_tag.includes('tallybilling')) ?? dayAlerts[0];
          setSelectedId(preferred.id);
          setReasonInput(preferred.analyst_reason || preferred.ground_truth_reason);
          setTriaging(true);
          const [offRes, onRes] = await Promise.all([
            api.triage(preferred.id, false),
            api.triage(preferred.id, true),
          ]);
          if (!active) return;
          setTriageOff(offRes);
          setTriageOn(onRes);
          setTriaging(false);
        }
      } catch (err) {
        if (!active) return;
        const msg = err instanceof Error ? err.message : 'Backend connection error.';
        setAlertsLoading(false);
        setAlertsError(msg);
        pushToast('error', msg);
      }

      try {
        const metrics = await api.getMetrics();
        if (active) setSimulation(metrics);
      } catch {
        // non-fatal during initial boot
      }
    })();

    return () => {
      active = false;
    };
  }, [pushToast]);

  // Tab data synchronization
  useEffect(() => {
    let active = true;
    if (tab === 'memory') {
      void (async () => {
        try {
          const list = await api.getMemories(memQuery, memBank);
          if (active) setMemories(list);
        } catch (err) {
          if (active) {
            pushToast('error', err instanceof Error ? err.message : 'Failed to load memories.');
          }
        }
      })();
    } else if (tab === 'campaigns') {
      void (async () => {
        try {
          const list = await api.getCampaigns();
          if (active) {
            setCampaigns(list);
            setCampaignsError(null);
          }
        } catch (err) {
          if (active) {
            const msg = err instanceof Error ? err.message : 'Failed to load campaigns.';
            setCampaignsError(msg);
            pushToast('error', msg);
          }
        }
      })();
    }
    return () => {
      active = false;
    };
  }, [tab, memBank, memQuery, pushToast]);

  const handleSelectAlert = useCallback(
    async (alert: EmailAlert) => {
      setSelectedId(alert.id);
      setReasonInput(alert.analyst_reason || alert.ground_truth_reason);
      setVerdictFeedbackMsg('');
      await compareTriage(alert.id);
    },
    [compareTriage]
  );

  const handleDayChange = useCallback(
    async (nextDay: number, preferTag?: string): Promise<EmailAlert | null> => {
      setDay(nextDay);
      const chosen = await loadDayAlerts(nextDay, preferTag);
      if (chosen) {
        await compareTriage(chosen.id);
      }
      return chosen;
    },
    [compareTriage, loadDayAlerts]
  );

  const handleVerdictSubmit = async (verdict: VerdictType) => {
    if (!selectedAlert) return;
    const reason = reasonInput.trim() || selectedAlert.ground_truth_reason;
    try {
      const res = await api.submitVerdict(selectedAlert.id, verdict, reason, analystName);
      setVerdictFeedbackMsg(
        `Retained ${res.memories_created.length} memory unit(s) into Hindsight! Re-running Memory ON vs OFF...`
      );
      await loadDayAlerts(day, undefined, selectedAlert.id);
      await compareTriage(selectedAlert.id);
      pushToast('success', `Saved analyst verdict (${verdict}) for ${selectedAlert.id}.`);
    } catch (err) {
      pushToast('error', err instanceof Error ? err.message : 'Failed to submit verdict.');
    }
  };

  const handleSeedDemo = async () => {
    try {
      const res = await api.seedDemo(5);
      setStatusToast(
        `Seeded 5 days of analyst verdicts (${res.total_memories} Hindsight memories active).`
      );
      await loadHealth();
      const chosen = await loadDayAlerts(day, undefined, selectedAlert?.id);
      if (chosen) await compareTriage(chosen.id);
      if (tab === 'memory') await loadMemories();
      setTimeout(() => setStatusToast(''), 4000);
    } catch (err) {
      pushToast('error', err instanceof Error ? err.message : 'Failed to seed demo memories.');
    }
  };

  const handleReset = async () => {
    try {
      await api.resetMemory();
      setDemoStep(null);
      setStatusToast('Memory bank reset to Day 0 blank slate.');
      await loadHealth();
      const chosen = await loadDayAlerts(day);
      if (chosen) await compareTriage(chosen.id);
      if (tab === 'memory') await loadMemories();
      setTimeout(() => setStatusToast(''), 4000);
    } catch (err) {
      pushToast('error', err instanceof Error ? err.message : 'Failed to reset memory.');
    }
  };

  const runGuidedStep = async (step: number) => {
    setTab('triage');
    setDemoStep(step);
    try {
      if (step === 1) {
        await api.resetMemory();
        await api.seedDemo(0);
        await handleDayChange(1, 'tallybilling');
        setStatusToast(
          'Step 1 (Day 1): Memory is fresh — Tally invoice triggers false positive on BOTH sides.'
        );
      } else if (step === 2) {
        await api.seedDemo(5);
        await handleDayChange(7, 'tallybilling');
        setStatusToast(
          'Step 2 (Day 7): Memory ON auto-closes Tally invoice with exact analyst citation!'
        );
      } else if (step === 3) {
        await api.seedDemo(14);
        await handleDayChange(21, 'campaign_gst');
        setStatusToast(
          'Step 3 (Day 21): Attacker rotated GST domain — Memory ON links it to CAMP-GST-NOTICE!'
        );
      }
      await loadHealth();
    } catch (err) {
      pushToast('error', err instanceof Error ? err.message : 'Guided demo step failed.');
    }
  };

  const handleRerunSim = async () => {
    setSimLoading(true);
    try {
      const next = await api.runSimulation(21);
      setSimulation(next);
      pushToast('success', '21-day simulation benchmark completed.');
    } catch (err) {
      pushToast('error', err instanceof Error ? err.message : 'Simulation failed.');
    } finally {
      setSimLoading(false);
    }
  };

  const handleGenerateBrief = async () => {
    setBriefLoading(true);
    try {
      const report = await api.getReportBrief();
      setBrief(report);
      pushToast('success', 'Generated weekly executive SOC brief.');
    } catch (err) {
      pushToast('error', err instanceof Error ? err.message : 'Failed to generate SOC brief.');
    } finally {
      setBriefLoading(false);
    }
  };

  const handleReflect = async (q: string) => {
    setReflecting(true);
    try {
      const res = await api.reflect(q, memBank);
      setReflection(res.reflection);
    } catch (err) {
      pushToast('error', err instanceof Error ? err.message : 'Hindsight Reflect failed.');
    } finally {
      setReflecting(false);
    }
  };

  const handleForgetMemory = async (memoryId: string) => {
    setDeletingMemId(memoryId);
    try {
      await api.deleteMemory(memoryId);
      setMemories((prev) => prev.filter((m) => m.id !== memoryId));
      await loadHealth();
      pushToast('info', `Forgot memory ${memoryId}.`);
    } catch (err) {
      pushToast('error', err instanceof Error ? err.message : 'Failed to forget memory.');
    } finally {
      setDeletingMemId(null);
    }
  };

  const handleRetryConnection = async () => {
    await loadHealth();
    const chosen = await loadDayAlerts(day);
    if (chosen) await compareTriage(chosen.id);
    await loadMetrics();
    if (tab === 'campaigns') await loadCampaigns();
    if (tab === 'memory') await loadMemories();
  };

  return (
    <div className="min-h-screen overflow-x-hidden bg-slate-950 text-slate-100">
      {/* Top SOC Header */}
      <header className="border-b border-slate-800 bg-slate-900/90 backdrop-blur">
        <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div className="flex min-w-0 items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-cyan-500/40 bg-cyan-500/15 text-cyan-300">
              <Shield className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="font-mono text-base font-bold tracking-tight text-white">
                  HINDSOC <span className="text-cyan-400">//</span> MEMORY-POWERED SOC
                </h1>
                <span className="rounded border border-slate-700 bg-slate-800 px-2 py-0.5 text-[10px] font-medium text-slate-300">
                  Northwind Finserv Pvt Ltd
                </span>
              </div>
              <p className="truncate text-[11px] text-slate-400">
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
              type="button"
              onClick={() => runGuidedStep(demoStep === 1 ? 2 : demoStep === 2 ? 3 : 1)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-gradient-to-r from-cyan-500 to-emerald-500 px-3 py-1.5 text-xs font-semibold text-slate-950 shadow-sm transition hover:brightness-110 focus-visible:outline-2 focus-visible:outline-cyan-300"
            >
              <Play className="h-3.5 w-3.5" />
              {demoStep ? `Guided Demo: Step ${demoStep}/3 (Next)` : 'Guided Demo (D1 → D7 → D21)'}
            </button>

            <button
              type="button"
              onClick={handleSeedDemo}
              className="inline-flex items-center gap-1 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-2.5 py-1.5 text-xs font-medium text-emerald-200 hover:bg-emerald-500/25 focus-visible:outline-2 focus-visible:outline-emerald-400"
            >
              <Zap className="h-3.5 w-3.5" />
              Seed 5 Days
            </button>

            <button
              type="button"
              onClick={handleReset}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs font-medium text-slate-300 hover:bg-slate-700 focus-visible:outline-2 focus-visible:outline-cyan-400"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Reset
            </button>
          </div>
        </div>

        {/* Nav Tabs */}
        <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-3 border-t border-slate-800/80 px-4">
          <nav
            role="tablist"
            aria-label="HindSOC views"
            onKeyDown={(e) => {
              const order: Tab[] = ['triage', 'campaigns', 'curve', 'memory'];
              const idx = order.indexOf(tab);
              if (e.key === 'ArrowRight') {
                e.preventDefault();
                setTab(order[(idx + 1) % order.length]);
              } else if (e.key === 'ArrowLeft') {
                e.preventDefault();
                setTab(order[(idx - 1 + order.length) % order.length]);
              }
            }}
            className="flex flex-wrap gap-1"
          >
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'triage'}
              onClick={() => setTab('triage')}
              className={`inline-flex items-center gap-2 border-b-2 px-3.5 py-2.5 text-xs font-semibold transition focus-visible:outline-2 focus-visible:outline-cyan-400 ${
                tab === 'triage'
                  ? 'border-cyan-400 text-cyan-300'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              <ShieldAlert className="h-4 w-4" />
              SOC Triage Queue &amp; Compare
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'campaigns'}
              onClick={() => setTab('campaigns')}
              className={`inline-flex items-center gap-2 border-b-2 px-3.5 py-2.5 text-xs font-semibold transition focus-visible:outline-2 focus-visible:outline-cyan-400 ${
                tab === 'campaigns'
                  ? 'border-cyan-400 text-cyan-300'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              <Radar className="h-4 w-4" />
              Campaigns
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'curve'}
              onClick={() => setTab('curve')}
              className={`inline-flex items-center gap-2 border-b-2 px-3.5 py-2.5 text-xs font-semibold transition focus-visible:outline-2 focus-visible:outline-cyan-400 ${
                tab === 'curve'
                  ? 'border-cyan-400 text-cyan-300'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              <Activity className="h-4 w-4" />
              Learning Curve (21 Days)
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'memory'}
              onClick={() => setTab('memory')}
              className={`inline-flex items-center gap-2 border-b-2 px-3.5 py-2.5 text-xs font-semibold transition focus-visible:outline-2 focus-visible:outline-cyan-400 ${
                tab === 'memory'
                  ? 'border-cyan-400 text-cyan-300'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              <Brain className="h-4 w-4" />
              Memory Bank &amp; Reflect
            </button>
          </nav>

          {statusToast && (
            <div className="rounded bg-cyan-500/15 px-3 py-1 text-[11px] font-medium text-cyan-200">
              {statusToast}
            </div>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-[1600px] p-4">
        {tab === 'triage' && (
          <TriageView
            day={day}
            alerts={alerts}
            filteredAlerts={filteredAlerts}
            selectedAlert={selectedAlert}
            filterVerdict={filterVerdict}
            triageOff={triageOff}
            triageOn={triageOn}
            triaging={triaging}
            alertsLoading={alertsLoading}
            alertsError={alertsError}
            reasonInput={reasonInput}
            analystName={analystName}
            verdictFeedbackMsg={verdictFeedbackMsg}
            memoriesCount={health?.memories_count ?? 0}
            onDayChange={handleDayChange}
            onFilterChange={setFilterVerdict}
            onSelectAlert={handleSelectAlert}
            onReasonChange={setReasonInput}
            onAnalystChange={setAnalystName}
            onSubmitVerdict={handleVerdictSubmit}
            onRetryLoad={handleRetryConnection}
            onStartGuidedDemo={() => runGuidedStep(1)}
          />
        )}

        {tab === 'campaigns' && (
          <CampaignsView
            campaigns={campaigns}
            loading={campaignsLoading}
            error={campaignsError}
            onRefresh={loadCampaigns}
          />
        )}

        {tab === 'curve' && (
          <Suspense
            fallback={
              <div className="flex h-64 items-center justify-center rounded-xl border border-slate-800 bg-slate-900/60 text-xs text-slate-400">
                Loading Learning Curve visualization module...
              </div>
            }
          >
            <LearningCurveView
              summary={simulation}
              loading={simLoading}
              brief={brief}
              briefLoading={briefLoading}
              onRerun={handleRerunSim}
              onGenerateBrief={handleGenerateBrief}
              onCloseBrief={() => setBrief(null)}
            />
          </Suspense>
        )}

        {tab === 'memory' && (
          <MemoryBankView
            memories={memories}
            activeBank={memBank}
            searchQuery={memQuery}
            reflection={reflection}
            reflecting={reflecting}
            deletingId={deletingMemId}
            onBankChange={setMemBank}
            onSearchChange={setMemQuery}
            onReflect={handleReflect}
            onForget={handleForgetMemory}
          />
        )}
      </main>

      <ToastBanner
        toasts={toasts}
        onDismiss={dismissToast}
        onRetry={handleRetryConnection}
      />
    </div>
  );
}

export default App;
