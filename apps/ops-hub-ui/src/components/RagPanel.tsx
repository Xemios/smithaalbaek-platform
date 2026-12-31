import { useId, useState } from 'react';
import type { FormEvent } from 'react';
import { getRagEvals, queryRag } from '../api/client';
import { formatNumber, formatPercent, formatScore } from '../format';
import { useI18n } from '../i18n/I18nProvider';
import type { Vars } from '../i18n/I18nProvider';
import type { TKey } from '../i18n/translations';
import type { Citation, RagEvals, RagQueryResponse, SearchMode } from '../types/api';
import { Badge, ErrorNotice, Kpi, SectionHeading, TableScroll } from './ui';

const PRESETS = ['vat', 'oioubl', 'sku', 'dedupe', 'injection'] as const;
const MODES: ReadonlyArray<SearchMode> = ['hybrid', 'lexical', 'vector'];
const TOP_K_OPTIONS = [3, 5, 8] as const;

function formatRank(label: string, rank: number | null, none: string): string {
  return rank === null ? `${label} ${none}` : `${label} #${rank}`;
}

function formatProviderLabel(provider: string, t: (key: TKey, vars?: Vars) => string): string {
  if (
    provider === 'extractive-grounded' ||
    provider === 'deterministic-grounded' ||
    provider === 'deterministic'
  ) {
    return t('rag.providerExtractive');
  }
  for (const prefix of ['extractive-grounded (', 'deterministic-grounded (']) {
    if (provider.startsWith(prefix)) {
      return `${t('rag.providerExtractive')} ${provider.slice(prefix.length - 1)}`;
    }
  }
  if (provider === 'injection-guard') {
    return t('rag.providerInjectionGuard');
  }
  return provider;
}

function CitationItem({ citation, defaultOpen }: { citation: Citation; defaultOpen: boolean }) {
  const { t, locale } = useI18n();
  const [open, setOpen] = useState(defaultOpen);
  const bodyId = useId();
  return (
    <li className="card">
      <div className="flex flex-wrap items-center gap-2">
        <span className="min-w-0 break-all font-mono text-sm font-semibold text-brand">{citation.chunk_id}</span>
        <Badge tone="info">
          {t('rag.score')}: {formatScore(citation.score, locale)}
        </Badge>
      </div>
      <p className="mt-1 break-words text-sm text-muted">
        {citation.source} · {citation.section}
      </p>
      <p className="mt-2 flex flex-wrap gap-2 text-xs">
        <Badge tone="neutral">
          {formatRank(t('rag.lexicalRank'), citation.lexical_rank, t('common.none'))}
        </Badge>
        <Badge tone="neutral">
          {formatRank(t('rag.vectorRank'), citation.vector_rank, t('common.none'))}
        </Badge>
      </p>
      <button
        type="button"
        className="btn-secondary mt-3"
        aria-expanded={open}
        aria-controls={bodyId}
        onClick={() => setOpen((v) => !v)}
      >
        {open ? t('rag.collapse') : t('rag.expand')}
        <span className="sr-only"> — {citation.chunk_id}</span>
      </button>
      <blockquote id={bodyId} hidden={!open} className="mt-3 break-words border-l-4 border-brand bg-surface p-3 text-sm">
        {citation.excerpt}
      </blockquote>
    </li>
  );
}

function EvalScorecard() {
  const { t, locale } = useI18n();
  const [data, setData] = useState<RagEvals | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [showCases, setShowCases] = useState(false);
  const casesId = useId();

  async function run() {
    setLoading(true);
    setError(null);
    try {
      setData(await getRagEvals());
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <section aria-labelledby="rag-evals-title" className="mt-10">
      <SectionHeading id="rag-evals-title" title={t('rag.evals.title')} intro={t('rag.evals.intro')} />
      <p className="mb-4 text-xs text-muted">{t('rag.evals.note')}</p>
      <button type="button" className="btn" onClick={() => void run()} disabled={loading}>
        {loading ? t('rag.evals.running') : t('rag.evals.run')}
      </button>
      <div aria-live="polite" className="mt-4 space-y-4">
        {error ? <ErrorNotice message={error} onRetry={() => void run()} /> : null}
        {data ? (
          <>
            <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <Kpi label={t('rag.evals.precision')} value={formatPercent(data.precision_at_3, locale)} />
              <Kpi label={t('rag.evals.mrr')} value={formatScore(data.mrr, locale)} />
              <Kpi label={t('rag.evals.grounding')} value={formatPercent(data.citation_grounding_rate, locale)} />
              <Kpi label={t('rag.evals.injection')} value={formatPercent(data.injection_block_rate, locale)} />
            </dl>
            <p className="text-sm text-muted">
              {t('rag.evals.passed', { passed: data.passed_cases, total: data.total_cases })}
            </p>
            <button
              type="button"
              className="btn-secondary"
              aria-expanded={showCases}
              aria-controls={casesId}
              onClick={() => setShowCases((v) => !v)}
            >
              {showCases ? t('rag.evals.hideCases') : t('rag.evals.showCases')}
            </button>
            <div id={casesId} hidden={!showCases}>
              <TableScroll label={t('rag.evals.title')}>
                <table className="w-full min-w-[44rem] border-collapse">
                  <thead>
                    <tr>
                      <th scope="col" className="th">{t('rag.evals.col.query')}</th>
                      <th scope="col" className="th">{t('rag.evals.col.category')}</th>
                      <th scope="col" className="th">{t('rag.evals.col.expected')}</th>
                      <th scope="col" className="th">{t('rag.evals.col.top')}</th>
                      <th scope="col" className="th">{t('rag.evals.col.mrr')}</th>
                      <th scope="col" className="th">{t('rag.evals.col.result')}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.cases.map((c) => (
                      <tr key={c.id}>
                        <td className="td">{c.query}</td>
                        <td className="td">{c.category}</td>
                        <td className="td break-all font-mono text-xs">{c.expected_chunk_id}</td>
                        <td className="td break-all font-mono text-xs">{c.top_hit_id ?? t('common.none')}</td>
                        <td className="td">{formatNumber(c.mrr, locale, 2)}</td>
                        <td className="td">
                          <Badge tone={c.passed ? 'ok' : 'err'}>
                            {c.passed ? t('rag.evals.pass') : t('rag.evals.fail')}
                          </Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </TableScroll>
            </div>
          </>
        ) : null}
      </div>
    </section>
  );
}

export function RagPanel() {
  const { t, locale } = useI18n();
  const [query, setQuery] = useState('');
  const [mode, setMode] = useState<SearchMode>('hybrid');
  const [topK, setTopK] = useState<number>(5);
  const [result, setResult] = useState<RagQueryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const queryId = useId();
  const modeId = useId();
  const topKId = useId();

  async function ask(text: string) {
    const trimmed = text.trim();
    if (!trimmed) return;
    setLoading(true);
    setError(null);
    try {
      setResult(await queryRag({ query: trimmed, top_k: topK, mode }));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    void ask(query);
  }

  function applyPreset(key: (typeof PRESETS)[number]) {
    const text = t(`rag.preset.${key}` as TKey);
    setQuery(text);
    void ask(text);
  }

  return (
    <section aria-labelledby="rag-title">
      <SectionHeading id="rag-title" title={t('rag.title')} intro={t('rag.intro')} />

      <div role="group" aria-labelledby="rag-presets-label" className="mb-4">
        <p id="rag-presets-label" className="mb-2 text-sm font-medium text-muted">
          {t('rag.presets')}
        </p>
        <div className="flex flex-wrap gap-2">
          {PRESETS.map((p) => (
            <button
              key={p}
              type="button"
              className={p === 'injection' ? 'btn-secondary border-err-fg text-err-fg hover:bg-err-bg' : 'btn-secondary'}
              onClick={() => applyPreset(p)}
              disabled={loading}
            >
              {t(`rag.presetLabel.${p}` as TKey)}
            </button>
          ))}
        </div>
      </div>

      <form onSubmit={onSubmit} className="card space-y-4">
        <div>
          <label htmlFor={queryId} className="mb-1 block text-sm font-medium">
            {t('rag.question')}
          </label>
          <textarea
            id={queryId}
            className="field"
            rows={2}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor={modeId} className="mb-1 block text-sm font-medium">
              {t('rag.mode')}
            </label>
            <select id={modeId} className="field" value={mode} onChange={(e) => setMode(e.target.value as SearchMode)}>
              {MODES.map((m) => (
                <option key={m} value={m}>
                  {t(`rag.mode.${m}` as TKey)}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor={topKId} className="mb-1 block text-sm font-medium">
              {t('rag.topK')}
            </label>
            <select id={topKId} className="field" value={topK} onChange={(e) => setTopK(Number(e.target.value))}>
              {TOP_K_OPTIONS.map((k) => (
                <option key={k} value={k}>
                  {k}
                </option>
              ))}
            </select>
          </div>
        </div>
        <button type="submit" className="btn" disabled={loading || !query.trim()}>
          {loading ? t('rag.asking') : t('rag.ask')}
        </button>
      </form>

      <div aria-live="polite" aria-busy={loading} className="mt-6 space-y-4">
        {error ? <ErrorNotice message={error} /> : null}
        {result ? (
          <article aria-labelledby="rag-answer-title" className="card space-y-4">
            <div className="flex flex-wrap items-center gap-2">
              <h3 id="rag-answer-title" className="mr-2 text-base font-semibold">
                {t('rag.answer')}
              </h3>
              <Badge tone={result.grounded ? 'ok' : 'warn'}>
                {result.grounded ? t('rag.grounded') : t('rag.notGrounded')}
              </Badge>
              <Badge tone={result.injection_detected ? 'err' : 'neutral'}>
                {result.injection_detected ? t('rag.injection') : t('rag.clean')}
              </Badge>
              <Badge tone="neutral">{t(`rag.mode.${result.mode}` as TKey)}</Badge>
              <Badge tone="info">
                {t('rag.provider')}: {formatProviderLabel(result.provider, t)}
              </Badge>
              <Badge tone="neutral">
                {t('rag.latency')}: {formatNumber(result.latency_ms, locale, 1)} ms
              </Badge>
            </div>
            {result.injection_detected ? (
              <p role="note" className="rounded-md border border-err-fg/30 bg-err-bg p-3 text-sm text-err-fg">
                {t('rag.injectionNote')}
              </p>
            ) : null}
            <p className="whitespace-pre-wrap break-words text-sm leading-relaxed">{result.answer}</p>

            <div>
              <h4 className="mb-2 text-sm font-semibold">{t('rag.citations')}</h4>
              {result.citations.length === 0 ? (
                <p className="text-sm text-muted">{t('rag.noCitations')}</p>
              ) : (
                <ol className="space-y-3">
                  {result.citations.map((c, i) => (
                    <CitationItem key={`${c.chunk_id}-${i}`} citation={c} defaultOpen={i === 0} />
                  ))}
                </ol>
              )}
            </div>

            <div className="rounded-md bg-surface p-3 text-sm">
              <span className="font-semibold">{t('rag.plan')}: </span>
              <span className="break-words text-muted">{result.query_plan_note}</span>
            </div>
          </article>
        ) : null}
      </div>

      <EvalScorecard />
    </section>
  );
}
