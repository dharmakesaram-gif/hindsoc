import { useState } from 'react';
import { Brain, Search, Sparkles, Trash2 } from 'lucide-react';
import type { MemoryRecord } from '../types';

const SUGGESTED_QUERIES = [
  'Which legitimate vendors have DKIM or SPF quirks and can be auto-closed?',
  'Summarize all recurring phishing campaigns targeting Finance and HR.',
  'Which Northwind employees have elevated phishing click risk?',
  'What is Northwind Finserv CEO wire-transfer approval policy?',
];

const BANKS = ['all', 'verdicts', 'campaigns', 'users', 'org-context'] as const;

export function MemoryBankView({
  memories,
  activeBank,
  searchQuery,
  reflection,
  reflecting,
  deletingId,
  onBankChange,
  onSearchChange,
  onReflect,
  onForget,
}: {
  memories: MemoryRecord[];
  activeBank: string;
  searchQuery: string;
  reflection: string;
  reflecting: boolean;
  deletingId: string | null;
  onBankChange: (bank: string) => void;
  onSearchChange: (q: string) => void;
  onReflect: (query: string) => void;
  onForget: (memoryId: string) => void;
}) {
  const [reflectInput, setReflectInput] = useState(SUGGESTED_QUERIES[0]);

  const bankBadge = (bank: string) => {
    switch (bank) {
      case 'verdicts':
        return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30';
      case 'campaigns':
        return 'bg-rose-500/15 text-rose-300 border-rose-500/30';
      case 'users':
        return 'bg-amber-500/15 text-amber-300 border-amber-500/30';
      default:
        return 'bg-cyan-500/15 text-cyan-300 border-cyan-500/30';
    }
  };

  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
      {/* Left: Ask Hindsight Reflect */}
      <div className="space-y-4 lg:col-span-5">
        <div className="rounded-xl border border-cyan-500/30 bg-slate-900/80 p-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-cyan-300">
            <Sparkles className="h-4 w-4" />
            Ask SOC Memory (Hindsight Reflect)
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Synthesizes longitudinal patterns across analyst verdicts, campaign ASNs, and user risk.
          </p>

          <div className="mt-3 space-y-2">
            <textarea
              rows={3}
              value={reflectInput}
              onChange={(e) => setReflectInput(e.target.value)}
              aria-label="Hindsight Reflect query"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 p-2.5 text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
              placeholder="Ask anything about past SOC decisions or campaigns..."
            />
            <button
              type="button"
              onClick={() => onReflect(reflectInput)}
              disabled={reflecting || !reflectInput.trim()}
              className="w-full rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-cyan-300"
            >
              {reflecting ? 'Reflecting across Hindsight...' : 'Run Hindsight Reflect'}
            </button>
          </div>

          <div className="mt-3 space-y-1.5">
            <div className="text-[11px] font-medium text-slate-400">Quick Queries:</div>
            {SUGGESTED_QUERIES.map((q) => (
              <button
                type="button"
                key={q}
                onClick={() => {
                  setReflectInput(q);
                  onReflect(q);
                }}
                className="block w-full rounded border border-slate-800 bg-slate-950/70 px-2.5 py-1.5 text-left text-[11px] text-slate-300 transition hover:border-cyan-500/40 hover:text-cyan-200 focus-visible:outline-2 focus-visible:outline-cyan-400"
              >
                {q}
              </button>
            ))}
          </div>

          {reflection && (
            <div className="mt-4 rounded-lg border border-slate-700 bg-slate-950 p-3 text-xs leading-relaxed whitespace-pre-wrap text-slate-200">
              {reflection}
            </div>
          )}
        </div>
      </div>

      {/* Right: Memory Explorer */}
      <div className="space-y-3 lg:col-span-7">
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-900/80 p-3">
          <div className="flex flex-wrap items-center gap-1.5">
            {BANKS.map((b) => (
              <button
                type="button"
                key={b}
                onClick={() => onBankChange(b)}
                className={`rounded-md px-2.5 py-1 font-mono text-[11px] font-medium transition focus-visible:outline-2 focus-visible:outline-cyan-400 ${
                  activeBank === b
                    ? 'bg-cyan-500 text-slate-950'
                    : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
                }`}
              >
                {b}
              </button>
            ))}
          </div>
          <div className="relative min-w-[200px] flex-1">
            <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-500" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => onSearchChange(e.target.value)}
              aria-label="Search recalled memories"
              placeholder="Recall / search memories (e.g. tallybilling, CAMP-GST)..."
              className="w-full rounded-md border border-slate-700 bg-slate-950 py-1.5 pl-8 pr-3 text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
            />
          </div>
        </div>

        <div className="max-h-[620px] space-y-2.5 overflow-y-auto pr-1">
          {memories.length === 0 ? (
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-8 text-center text-xs text-slate-400">
              {searchQuery || activeBank !== 'all'
                ? 'No memories match this bank/query filter.'
                : 'No memories retained yet. Submit analyst verdicts or click “Seed 5 Days” in the header!'}
            </div>
          ) : (
            memories.map((mem) => {
              const isDeleting = deletingId === mem.id;
              return (
                <div
                  key={mem.id}
                  className="rounded-lg border border-slate-800 bg-slate-900/80 p-3 transition hover:border-slate-700"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex min-w-0 items-center gap-2">
                      <Brain className="h-3.5 w-3.5 shrink-0 text-cyan-400" />
                      <span
                        className={`shrink-0 rounded border px-1.5 py-0.5 font-mono text-[10px] uppercase ${bankBadge(mem.bank)}`}
                      >
                        {mem.bank}
                      </span>
                      <span className="truncate font-mono text-[10px] text-slate-500">
                        {mem.id}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      {mem.score > 0 && searchQuery && (
                        <span className="font-mono text-[10px] text-cyan-300">
                          score {(mem.score * 100).toFixed(0)}%
                        </span>
                      )}
                      <button
                        type="button"
                        onClick={() => onForget(mem.id)}
                        disabled={isDeleting}
                        title="Forget this memory (DELETE /api/memory/{id})"
                        className="inline-flex items-center gap-1 rounded border border-rose-500/35 bg-rose-500/10 px-2 py-0.5 font-mono text-[10px] font-semibold text-rose-300 transition hover:border-rose-400/60 hover:bg-rose-500/20 disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-rose-400"
                      >
                        <Trash2 className="h-3 w-3" />
                        {isDeleting ? 'Forgetting...' : 'Forget'}
                      </button>
                    </div>
                  </div>
                  <p className="mt-2 break-words text-xs leading-relaxed text-slate-200">
                    {mem.text}
                  </p>
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}
