import type { VerdictType } from '../types';

export function VerdictBadge({
  verdict,
  size = 'sm',
}: {
  verdict: VerdictType | string;
  size?: 'xs' | 'sm' | 'md';
}) {
  const v = verdict.toUpperCase();
  const palette =
    v === 'MALICIOUS'
      ? 'bg-rose-500/15 text-rose-300 border-rose-500/40'
      : v === 'SUSPICIOUS'
        ? 'bg-amber-500/15 text-amber-300 border-amber-500/40'
        : 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40';

  const sizing =
    size === 'xs'
      ? 'px-1.5 py-0.5 text-[10px]'
      : size === 'md'
        ? 'px-3 py-1 text-xs'
        : 'px-2 py-0.5 text-[11px]';

  return (
    <span
      className={`inline-flex items-center rounded border font-mono font-semibold tracking-wider ${palette} ${sizing}`}
    >
      {v}
    </span>
  );
}
