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

const API_BASE = '/api';

export class ApiError extends Error {
  status: number;
  constructor(message: string, status = 0) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...init,
    });
  } catch (err) {
    const detail = err instanceof Error ? err.message : 'Network error';
    throw new ApiError(
      `Backend API unreachable (${detail}). Ensure uvicorn is running on port 8000.`,
      0
    );
  }

  if (!res.ok) {
    const text = await res.text();
    let detail = text;
    try {
      const parsed = JSON.parse(text) as { detail?: string; message?: string };
      detail = parsed.detail || parsed.message || text;
    } catch {
      // keep raw text
    }
    throw new ApiError(`API ${res.status}: ${detail || res.statusText}`, res.status);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthInfo>('/health'),
  getAlerts: (day?: number) =>
    request<EmailAlert[]>(day ? `/alerts?day=${day}` : '/alerts'),
  triage: (alertId: string, useMemory: boolean) =>
    request<TriageResult>(`/triage/${encodeURIComponent(alertId)}?use_memory=${useMemory}`, {
      method: 'POST',
    }),
  submitVerdict: (
    alertId: string,
    verdict: VerdictType,
    reason: string,
    analyst = 'Priya Sharma'
  ) =>
    request<{ status: string; memories_created: MemoryRecord[] }>(
      `/verdict/${encodeURIComponent(alertId)}`,
      {
        method: 'POST',
        body: JSON.stringify({ verdict, reason, analyst }),
      }
    ),
  getMemories: (q = '', bank = 'all') =>
    request<MemoryRecord[]>(
      `/memory?q=${encodeURIComponent(q)}&bank=${encodeURIComponent(bank)}&limit=150`
    ),
  deleteMemory: (memoryId: string) =>
    request<{ status: string; memory_id: string; hindsight_synced: boolean }>(
      `/memory/${encodeURIComponent(memoryId)}`,
      { method: 'DELETE' }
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
  getCampaigns: () => request<CampaignTimeline[]>('/campaigns'),
  getReportBrief: () => request<SocBriefReport>('/report/brief'),
};
