import { useEffect } from 'react';
import { getTelemetrySummary } from '../api/client';
import { formatDate, formatNumber } from '../format';
import { useI18n } from '../i18n/I18nProvider';
import type { TKey } from '../i18n/translations';
import { useLoader } from '../hooks/useLoader';
import type { TelemetryMetrics } from '../types/api';
import { Badge, ErrorNotice, Kpi, Loading, SectionHeading, StatusBadge, TableScroll } from './ui';

const METRIC_KEYS: ReadonlyArray<keyof TelemetryMetrics> = [
  'total_requests',
  'rag_queries_total',
  'webhooks_processed_total',
  'webhooks_deduplicated_total',
  'dlq_pending_count',
  'dlq_replayed_total',
  'avg_rag_latency_ms',
];

const TABLE_KEYS = ['knowledge_chunks', 'webhook_deliveries', 'automation_runs'] as const;
const REFRESH_MS = 30_000;

export function OverviewPanel() {
  const { t, locale } = useI18n();
  const { data, error, loading, reload } = useLoader(getTelemetrySummary);

  useEffect(() => {
    const timer = window.setInterval(() => {
      if (document.visibilityState === 'visible') void reload();
    }, REFRESH_MS);
    return () => window.clearInterval(timer);
  }, [reload]);

  return (
    <section aria-labelledby="overview-title">
      <SectionHeading id="overview-title" title={t('overview.title')} intro={t('overview.intro')} />
      <div className="mb-4 flex flex-wrap items-center gap-3">
        <button type="button" className="btn" onClick={() => void reload()} disabled={loading}>
          {t('common.refresh')}
        </button>
        {data ? (
          <p className="text-xs text-muted">
            {t('overview.updated')}: {formatDate(data.generated_at, locale)}
          </p>
        ) : null}
      </div>

      <div aria-live="polite" className="space-y-6">
        {loading && !data ? <Loading /> : null}
        {error ? <ErrorNotice message={error} onRetry={() => void reload()} /> : null}

        {data ? (
          <>
            <section aria-labelledby="ov-services">
              <h3 id="ov-services" className="mb-2 text-base font-semibold">
                {t('overview.services')}
              </h3>
              <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {data.services.map((s) => (
                  <li key={s.name} className="card" data-testid={`service-${s.name}`}>
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h4 className="min-w-0 break-words font-mono text-sm font-semibold">{s.name}</h4>
                      <StatusBadge status={s.status} />
                    </div>
                    <p className="mt-2 break-all text-xs text-muted">{s.url}</p>
                    <p className="mt-2 text-sm">
                      <span className="text-muted">{t('overview.latency')}: </span>
                      <span className="font-semibold">
                        {s.latency_ms === null ? t('common.none') : `${formatNumber(s.latency_ms, locale, 1)} ms`}
                      </span>
                    </p>
                  </li>
                ))}
              </ul>
            </section>

            <section aria-labelledby="ov-db">
              <h3 id="ov-db" className="mb-2 text-base font-semibold">
                {t('overview.database')}
              </h3>
              <div className="card">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone="info">
                    {data.database.engine} {data.database.version}
                  </Badge>
                  <Badge tone={data.database.pgvector_enabled ? 'ok' : 'warn'}>
                    {data.database.pgvector_enabled ? t('overview.pgvectorOn') : t('overview.pgvectorOff')}
                  </Badge>
                  <Badge tone="neutral">
                    {t('overview.revision')}: {data.database.schema_revision}
                  </Badge>
                </div>
                <h4 className="mt-4 text-sm font-medium text-muted">{t('overview.rows')}</h4>
                <dl className="mt-2 grid gap-3 sm:grid-cols-3">
                  {TABLE_KEYS.map((k) => (
                    <div key={k} className="min-w-0 rounded-md bg-surface p-3">
                      <dt className="break-words font-mono text-xs text-muted">{t(`overview.table.${k}` as TKey)}</dt>
                      <dd className="text-xl font-semibold text-brand">
                        {formatNumber(data.database.tables[k], locale)}
                      </dd>
                    </div>
                  ))}
                </dl>
              </div>
            </section>

            <section aria-labelledby="ov-metrics">
              <h3 id="ov-metrics" className="mb-2 text-base font-semibold">
                {t('overview.metrics')}
              </h3>
              <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {METRIC_KEYS.map((k) => (
                  <Kpi
                    key={k}
                    label={t(`overview.metric.${k}` as TKey)}
                    value={formatNumber(data.metrics[k], locale, k === 'avg_rag_latency_ms' ? 1 : 0)}
                  />
                ))}
              </dl>
            </section>

            <section aria-labelledby="ov-runs">
              <h3 id="ov-runs" className="mb-2 text-base font-semibold">
                {t('overview.runs')}
              </h3>
              {data.recent_runs.length === 0 ? (
                <p className="text-sm text-muted">{t('overview.noRuns')}</p>
              ) : (
                <TableScroll label={t('overview.runs')}>
                  <table className="w-full min-w-[40rem] border-collapse">
                    <thead>
                      <tr>
                        <th scope="col" className="th">{t('overview.col.workflow')}</th>
                        <th scope="col" className="th">{t('overview.col.status')}</th>
                        <th scope="col" className="th">{t('overview.col.duration')}</th>
                        <th scope="col" className="th">{t('overview.col.summary')}</th>
                        <th scope="col" className="th">{t('overview.col.time')}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.recent_runs.map((r) => (
                        <tr key={r.id}>
                          <td className="td font-mono text-xs">{r.workflow}</td>
                          <td className="td"><StatusBadge status={r.status} /></td>
                          <td className="td whitespace-nowrap">{formatNumber(r.duration_ms, locale)} ms</td>
                          <td className="td">{r.summary}</td>
                          <td className="td whitespace-nowrap text-xs text-muted">{formatDate(r.created_at, locale)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </TableScroll>
              )}
            </section>
          </>
        ) : null}
      </div>
    </section>
  );
}
