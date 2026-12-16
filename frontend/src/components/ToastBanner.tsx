import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react';

export interface ToastMessage {
  id: number;
  kind: 'error' | 'info' | 'success';
  text: string;
}

export function ToastBanner({
  toasts,
  onDismiss,
  onRetry,
}: {
  toasts: ToastMessage[];
  onDismiss: (id: number) => void;
  onRetry?: () => void;
}) {
  if (toasts.length === 0) return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed bottom-4 right-4 z-50 flex max-w-md flex-col gap-2"
    >
      {toasts.map((t) => {
        const isErr = t.kind === 'error';
        const isOk = t.kind === 'success';
        const palette = isErr
          ? 'border-rose-500/60 bg-slate-950/95 text-rose-200 shadow-rose-500/10'
          : isOk
            ? 'border-emerald-500/50 bg-slate-950/95 text-emerald-200 shadow-emerald-500/10'
            : 'border-cyan-500/50 bg-slate-950/95 text-cyan-200 shadow-cyan-500/10';

        return (
          <div
            key={t.id}
            className={`flex items-start gap-2.5 rounded-xl border px-3.5 py-2.5 text-xs shadow-xl backdrop-blur ${palette}`}
          >
            {isErr ? (
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
            ) : isOk ? (
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
            ) : (
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-cyan-400" />
            )}
            <div className="min-w-0 flex-1 leading-relaxed">
              <div className="break-words">{t.text}</div>
              {isErr && onRetry && (
                <button
                  type="button"
                  onClick={onRetry}
                  className="mt-1.5 rounded border border-rose-400/40 bg-rose-500/15 px-2 py-0.5 font-mono text-[10px] font-semibold text-rose-100 hover:bg-rose-500/25 focus-visible:outline-2 focus-visible:outline-rose-400"
                >
                  Retry connection
                </button>
              )}
            </div>
            <button
              type="button"
              onClick={() => onDismiss(t.id)}
              aria-label="Dismiss notification"
              className="shrink-0 rounded p-0.5 text-slate-400 hover:bg-slate-800 hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-cyan-400"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
