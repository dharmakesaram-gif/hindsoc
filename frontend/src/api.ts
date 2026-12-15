import type {
  EmailAlert,
  HealthInfo,
  MemoryRecord,
  SimulationSummary,
  TriageResult,
  VerdictType,
} from './types';

const API_BASE = '/api';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthInfo>('/health'),
  getAlerts: (day?: number) =>
    request<EmailAlert[]>(day ? `/alerts?day=${day}` : '/alerts'),
  triage: (alertId: string, useMemory: boolean) =>
    request<TriageResult>(`/triage/${alertId}?use_memory=${useMemory}`, {
      method: 'POST',
    }),
  submitVerdict: (
    alertId: string,
    verdict: VerdictType,
    reason: string,
    analyst = 'Priya Sharma'
  ) =>
    request<{ status: string; memories_created: MemoryRecord[] }>(
      `/verdict/${alertId}`,
      {
        method: 'POST',
        body: JSON.stringify({ verdict, reason, analyst }),
      }
    ),
  getMemories: (q = '', bank = 'all') =>
    request<MemoryRecord[]>(
      `/memory?q=${encodeURIComponent(q)}&bank=${encodeURIComponent(bank)}&limit=150`
    ),
  reflect: (query: string, bank = 'all') =>
    request<{ query: string; bank: string; reflection: string }>(
      '/memory/reflect',
      {
        method: 'POST',
        body: JSON.stringify({ query, bank }),
      }
    ),
  resetMemory: () =>
    request<{ status: string }>('/memory/reset', { method: 'POST' }),
  seedDemo: (daysToLearn = 5) =>
    request<{ status: string; total_memories: number }>(
      `/demo/seed?days_to_learn=${daysToLearn}`,
      { method: 'POST' }
    ),
  getMetrics: () => request<SimulationSummary>('/metrics'),
  runSimulation: (days = 21) =>
    request<SimulationSummary>('/simulate', {
      method: 'POST',
      body: JSON.stringify({ days, mode: 'local' }),
    }),
};
