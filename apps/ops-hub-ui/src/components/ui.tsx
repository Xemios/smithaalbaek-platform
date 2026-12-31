import type { ReactNode } from 'react';
import { useI18n } from '../i18n/I18nProvider';

export type Tone = 'ok' | 'warn' | 'err' | 'info' | 'neutral';

const TONE_CLASS: Record<Tone, string> = {
  ok: 'border-ok-fg/30 bg-ok-bg text-ok-fg',
  warn: 'border-warn-fg/30 bg-warn-bg text-warn-fg',
  err: 'border-err-fg/30 bg-err-bg text-err-fg',
  info: 'border-brand/30 bg-brand-soft text-brand',
  neutral: 'border-line bg-surface text-muted',
};

const TONE_ICON: Record<Tone, string> = { ok: '✓', warn: '!', err: '✕', info: 'i', neutral: '•' };

export function toneFor(status: string): Tone {
  switch (status.toLowerCase()) {
    case 'healthy':
    case 'ok':
    case 'up':
    case 'success':
    case 'succeeded':
    case 'completed':
    case 'processed':
    case 'passed':
      return 'ok';
    case 'degraded':
    case 'pending':
    case 'flagged':
    case 'dlq':
      return 'warn';
    case 'down':
    case 'unhealthy':
    case 'error':
    case 'failed':
    case 'rejected':
    case 'unreachable':
      return 'err';
    case 'replayed':
    case 'deduplicated':
    case 'running':
      return 'info';
    default:
      return 'neutral';
  }
}

export function Badge({ tone, children }: { tone: Tone; children: ReactNode }) {
  return (
    <span
      className={`inline-flex max-w-full items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${TONE_CLASS[tone]}`}
    >
      <span aria-hidden="true">{TONE_ICON[tone]}</span>
      <span className="min-w-0 break-words">{children}</span>
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const { ts } = useI18n();
  return <Badge tone={toneFor(status)}>{ts(status)}</Badge>;
}

export function Kpi({ label, value, hint }: { label: string; value: ReactNode; hint?: ReactNode }) {
  return (
    <div className="card">
      <dt className="text-xs font-medium uppercase tracking-wide text-muted [overflow-wrap:anywhere]">{label}</dt>
      <dd className="mt-1 text-2xl font-semibold text-brand [overflow-wrap:anywhere]">{value}</dd>
      {hint ? <dd className="mt-1 text-xs text-muted">{hint}</dd> : null}
    </div>
  );
}

export function SectionHeading({ id, title, intro }: { id: string; title: string; intro?: string }) {
  return (
    <div className="mb-4">
      <h2 id={id} className="text-xl font-semibold text-ink sm:text-2xl">
        {title}
      </h2>
      {intro ? <p className="mt-1 max-w-3xl text-sm text-muted">{intro}</p> : null}
    </div>
  );
}

export function ErrorNotice({ message, onRetry }: { message: string; onRetry?: () => void }) {
  const { t } = useI18n();
  return (
    <div role="alert" className="flex flex-wrap items-center gap-3 rounded-md border border-err-fg/30 bg-err-bg p-3 text-sm text-err-fg">
      <span className="min-w-0 break-words">
        {t('common.error')}: {message}
      </span>
      {onRetry ? (
        <button type="button" className="btn-secondary" onClick={onRetry}>
          {t('common.retry')}
        </button>
      ) : null}
    </div>
  );
}

export function Loading() {
  const { t } = useI18n();
  return (
    <p role="status" className="text-sm text-muted">
      {t('common.loading')}
    </p>
  );
}

export function TableScroll({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div
      role="region"
      aria-label={label}
      tabIndex={0}
      className="relative max-w-full overflow-x-auto rounded-md border border-line"
    >
      {children}
    </div>
  );
}
