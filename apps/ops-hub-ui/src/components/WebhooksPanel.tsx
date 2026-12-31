import { useId, useState } from 'react';
import type { FormEvent } from 'react';
import { getDeliveries, ingestWebhook, replayDelivery, signDemo } from '../api/client';
import { formatDate, formatNumber } from '../format';
import { useI18n } from '../i18n/I18nProvider';
import type { TKey } from '../i18n/translations';
import { useLoader } from '../hooks/useLoader';
import type { Id, IngestOutcome, SignDemoResponse } from '../types/api';
import { Badge, ErrorNotice, Kpi, Loading, SectionHeading, StatusBadge, TableScroll } from './ui';

interface EventPreset {
  eventType: string;
  sourceSystem: string;
  payload: Record<string, unknown>;
}

export const EVENT_PRESETS: ReadonlyArray<EventPreset> = [
  {
    eventType: 'economic.invoice.audited',
    sourceSystem: 'e-conomic',
    payload: { invoice_id: 'INV-2026-0042', customer: 'Nordlys Byg ApS', amount_dkk: 12500, vat_dkk: 3125, audit_result: 'approved' },
  },
  {
    eventType: 'shopify.order.created',
    sourceSystem: 'shopify',
    payload: { order_id: 1001, sku: 'NB-1001', quantity: 2, total_dkk: 799, currency: 'DKK' },
  },
  {
    eventType: 'b2b.order.parsed',
    sourceSystem: 'ordre-parser',
    payload: { order_ref: 'PO-7781', lines: [{ sku: 'HV-200', qty: 10 }], confidence: 0.97 },
  },
];

export function generateKey(): string {
  return `demo-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}

/** Changes the body after it was signed so the HMAC no longer matches. */
export function tamperBody(body: string): string {
  const end = body.lastIndexOf('}');
  return end === -1 ? `${body} ` : `${body.slice(0, end)},"tampered":true${body.slice(end)}`;
}

interface SendResult {
  outcome: IngestOutcome;
  signed: SignDemoResponse;
  sentBody: string;
  key: string;
  tampered: boolean;
}

function parsePayload(text: string): Record<string, unknown> | null {
  try {
    const parsed: unknown = JSON.parse(text);
    return parsed && typeof parsed === 'object' && !Array.isArray(parsed) ? (parsed as Record<string, unknown>) : null;
  } catch {
    return null;
  }
}

export function WebhooksPanel() {
  const { t, locale } = useI18n();
  const deliveries = useLoader(getDeliveries);
  const [presetIdx, setPresetIdx] = useState(0);
  const preset = EVENT_PRESETS[presetIdx] ?? EVENT_PRESETS[0]!;
  const [key, setKey] = useState<string>(generateKey);
  const [payloadText, setPayloadText] = useState(() => JSON.stringify(EVENT_PRESETS[0]!.payload, null, 2));
  const [simulate, setSimulate] = useState(false);
  const [tamper, setTamper] = useState(false);
  const [sending, setSending] = useState(false);
  const [lastKey, setLastKey] = useState<string | null>(null);
  const [result, setResult] = useState<SendResult | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [replayingId, setReplayingId] = useState<Id | null>(null);
  const [replayMsg, setReplayMsg] = useState<string | null>(null);
  const [replayError, setReplayError] = useState<string | null>(null);
  const eventId = useId();
  const keyId = useId();
  const payloadId = useId();
  const payloadErrId = useId();

  function onPresetChange(idx: number) {
    setPresetIdx(idx);
    const next = EVENT_PRESETS[idx];
    if (next) setPayloadText(JSON.stringify(next.payload, null, 2));
  }

  async function send(idempotencyKey: string, opts: { tamper: boolean; simulate: boolean }) {
    const payload = parsePayload(payloadText);
    if (!payload) {
      setFormError(t('wh.payloadInvalid'));
      return;
    }
    setFormError(null);
    setSending(true);
    try {
      const signed = await signDemo({
        event_type: preset.eventType,
        idempotency_key: idempotencyKey,
        source_system: preset.sourceSystem,
        payload,
      });
      const sentBody = opts.tamper ? tamperBody(signed.canonical_body) : signed.canonical_body;
      const headers: Record<string, string> = {
        ...signed.headers,
        'Content-Type': 'application/json',
        'X-Idempotency-Key': idempotencyKey,
        'X-Simulate-Downstream-Failure': opts.simulate ? 'true' : 'false',
      };
      if (!headers['X-Hub-Signature-256']) headers['X-Hub-Signature-256'] = signed.signature_header;
      const outcome = await ingestWebhook(sentBody, headers);
      setResult({ outcome, signed, sentBody, key: idempotencyKey, tampered: opts.tamper });
      setLastKey(idempotencyKey);
      await deliveries.reload();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : String(err));
    } finally {
      setSending(false);
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    void send(key.trim() || generateKey(), { tamper, simulate });
  }

  async function replay(id: Id) {
    setReplayingId(id);
    setReplayMsg(null);
    setReplayError(null);
    try {
      await replayDelivery(id);
      setReplayMsg(t('wh.replayed', { id: String(id) }));
      await deliveries.reload();
    } catch (err) {
      setReplayError(err instanceof Error ? err.message : String(err));
    } finally {
      setReplayingId(null);
    }
  }

  const summary = deliveries.data?.summary;
  const rows = deliveries.data?.deliveries ?? [];
  const resultTone = result
    ? { processed: 'ok', deduplicated: 'info', dlq: 'warn', rejected: 'err', error: 'err' }[result.outcome.kind]
    : 'neutral';
  const resultBox = {
    ok: 'border-ok-fg/30 bg-ok-bg text-ok-fg',
    info: 'border-brand/30 bg-brand-soft text-brand',
    warn: 'border-warn-fg/30 bg-warn-bg text-warn-fg',
    err: 'border-err-fg/30 bg-err-bg text-err-fg',
    neutral: 'border-line bg-surface text-muted',
  }[resultTone];

  return (
    <section aria-labelledby="wh-title">
      <SectionHeading id="wh-title" title={t('wh.title')} intro={t('wh.intro')} />

      <form onSubmit={onSubmit} className="card space-y-4" aria-labelledby="wh-form-title">
        <h3 id="wh-form-title" className="text-base font-semibold">
          {t('wh.form')}
        </h3>
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label htmlFor={eventId} className="mb-1 block text-sm font-medium">
              {t('wh.event')}
            </label>
            <select
              id={eventId}
              className="field font-mono"
              value={presetIdx}
              onChange={(e) => onPresetChange(Number(e.target.value))}
            >
              {EVENT_PRESETS.map((p, i) => (
                <option key={p.eventType} value={i}>
                  {p.eventType}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor={keyId} className="mb-1 block text-sm font-medium">
              {t('wh.key')}
            </label>
            <div className="flex flex-wrap gap-2">
              <input
                id={keyId}
                className="field min-w-0 flex-1 font-mono"
                value={key}
                onChange={(e) => setKey(e.target.value)}
                autoComplete="off"
                spellCheck={false}
              />
              <button type="button" className="btn-secondary" onClick={() => setKey(generateKey())}>
                {t('wh.generate')}
              </button>
            </div>
          </div>
        </div>

        <div>
          <label htmlFor={payloadId} className="mb-1 block text-sm font-medium">
            {t('wh.payload')}
          </label>
          <textarea
            id={payloadId}
            className="field font-mono"
            rows={6}
            value={payloadText}
            onChange={(e) => setPayloadText(e.target.value)}
            spellCheck={false}
            aria-describedby={formError ? payloadErrId : undefined}
          />
          {formError ? (
            <p id={payloadErrId} role="alert" className="mt-1 text-sm text-err-fg">
              {formError}
            </p>
          ) : null}
        </div>

        <div className="space-y-2">
          <label className="flex min-h-[44px] items-start gap-3 text-sm">
            <input
              type="checkbox"
              role="switch"
              className="mt-1 h-5 w-5 shrink-0 accent-brand"
              checked={simulate}
              onChange={(e) => setSimulate(e.target.checked)}
            />
            <span>{t('wh.simulate')}</span>
          </label>
          <label className="flex min-h-[44px] items-start gap-3 text-sm">
            <input
              type="checkbox"
              role="switch"
              className="mt-1 h-5 w-5 shrink-0 accent-brand"
              checked={tamper}
              onChange={(e) => setTamper(e.target.checked)}
            />
            <span>{t('wh.tamper')}</span>
          </label>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button type="submit" className="btn" disabled={sending}>
            {sending ? t('wh.sending') : t('wh.send')}
          </button>
          <button
            type="button"
            className="btn-secondary"
            disabled={sending || !lastKey}
            onClick={() => lastKey && void send(lastKey, { tamper: false, simulate: false })}
          >
            {t('wh.duplicate')}
          </button>
          <span className="text-xs text-muted">{t('wh.duplicateHint')}</span>
        </div>
      </form>

      <div aria-live="polite" className="mt-4">
        {result ? (
          <div className={`rounded-md border p-4 ${resultBox}`}>
            <p className="text-sm font-semibold">
              {t('wh.result')}: {t(`wh.result.${result.outcome.kind}` as TKey)}
            </p>
            <p className="mt-1 break-all text-xs">
              {t('wh.key')}: <span className="font-mono">{result.key}</span>
              {result.tampered ? ` · ${t('wh.tampered')}` : ''}
            </p>
            <details className="mt-3 text-ink">
              <summary className="cursor-pointer text-sm font-medium">{t('wh.details')}</summary>
              <dl className="mt-2 space-y-2 text-xs">
                <div>
                  <dt className="font-semibold">{t('wh.canonical')}</dt>
                  <dd><pre className="max-w-full overflow-x-auto whitespace-pre-wrap break-all rounded bg-white p-2 font-mono">{result.sentBody}</pre></dd>
                </div>
                <div>
                  <dt className="font-semibold">{t('wh.signature')}</dt>
                  <dd className="break-all font-mono">{result.signed.signature_header}</dd>
                </div>
                <div>
                  <dt className="font-semibold">{t('wh.secret')}</dt>
                  <dd className="break-all font-mono">{result.signed.secret_hint}</dd>
                </div>
              </dl>
            </details>
          </div>
        ) : null}
      </div>

      <section aria-labelledby="wh-log-title" className="mt-10">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <h3 id="wh-log-title" className="text-base font-semibold">
            {t('wh.log')}
          </h3>
          <button type="button" className="btn-secondary" onClick={() => void deliveries.reload()} disabled={deliveries.loading}>
            {t('common.refresh')}
          </button>
        </div>

        {summary ? (
          <dl className="mb-4 grid grid-cols-2 gap-3 md:grid-cols-5">
            <Kpi label={t('wh.summary.total')} value={formatNumber(summary.total, locale)} />
            <Kpi label={t('wh.summary.processed')} value={formatNumber(summary.processed, locale)} />
            <Kpi label={t('wh.summary.deduplicated')} value={formatNumber(summary.deduplicated, locale)} />
            <Kpi label={t('wh.summary.dlq')} value={formatNumber(summary.dlq, locale)} />
            <Kpi label={t('wh.summary.replayed')} value={formatNumber(summary.replayed, locale)} />
          </dl>
        ) : null}

        <div aria-live="polite" className="space-y-3">
          {deliveries.loading && !deliveries.data ? <Loading /> : null}
          {deliveries.error ? <ErrorNotice message={deliveries.error} onRetry={() => void deliveries.reload()} /> : null}
          {replayError ? <ErrorNotice message={replayError} /> : null}
          {replayMsg ? (
            <p role="status" className="rounded-md border border-ok-fg/30 bg-ok-bg p-3 text-sm text-ok-fg">
              {replayMsg}
            </p>
          ) : null}
          {deliveries.data && rows.length === 0 ? <p className="text-sm text-muted">{t('wh.noDeliveries')}</p> : null}
        </div>

        {rows.length > 0 ? (
          <TableScroll label={t('wh.scroll')}>
            <table className="w-full min-w-[60rem] border-collapse">
              <thead>
                <tr>
                  <th scope="col" className="th">{t('wh.col.id')}</th>
                  <th scope="col" className="th">{t('wh.col.event')}</th>
                  <th scope="col" className="th">{t('wh.col.key')}</th>
                  <th scope="col" className="th">{t('wh.col.status')}</th>
                  <th scope="col" className="th">{t('wh.col.hmac')}</th>
                  <th scope="col" className="th">{t('wh.col.attempts')}</th>
                  <th scope="col" className="th">{t('wh.col.error')}</th>
                  <th scope="col" className="th">{t('wh.col.time')}</th>
                  <th scope="col" className="th">{t('wh.col.action')}</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((d) => (
                  <tr key={d.id}>
                    <td className="td font-mono text-xs">{String(d.id)}</td>
                    <td className="td">
                      <span className="font-mono text-xs">{d.event_type}</span>
                      <span className="block text-xs text-muted">{d.source_system}</span>
                    </td>
                    <td className="td break-all font-mono text-xs">{d.idempotency_key}</td>
                    <td className="td"><StatusBadge status={d.status} /></td>
                    <td className="td">
                      <Badge tone={d.signature_valid ? 'ok' : 'err'}>
                        {d.signature_valid ? t('wh.hmacValid') : t('wh.hmacInvalid')}
                      </Badge>
                    </td>
                    <td className="td">{d.attempt_count}</td>
                    <td className="td text-xs">{d.last_error ?? t('common.none')}</td>
                    <td className="td whitespace-nowrap text-xs text-muted">{formatDate(d.created_at, locale)}</td>
                    <td className="td">
                      {d.status === 'dlq' ? (
                        <button
                          type="button"
                          className="btn"
                          disabled={replayingId !== null}
                          onClick={() => void replay(d.id)}
                        >
                          {replayingId === d.id ? t('wh.replaying') : t('wh.replay')}
                          <span className="sr-only"> {String(d.id)}</span>
                        </button>
                      ) : (
                        t('common.none')
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </TableScroll>
        ) : null}
      </section>
    </section>
  );
}
