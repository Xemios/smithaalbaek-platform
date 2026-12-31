import { useEffect, useId, useState } from 'react';
import { getBlueprint } from '../api/client';
import { prettyJson } from '../format';
import { useI18n } from '../i18n/I18nProvider';
import type { TKey } from '../i18n/translations';
import type { Blueprint, Platform } from '../types/api';
import { ErrorNotice, Loading, SectionHeading } from './ui';

const PLATFORMS: ReadonlyArray<Platform> = ['power-automate', 'make', 'n8n'];

export function BlueprintsPanel() {
  const { t } = useI18n();
  const [platform, setPlatform] = useState<Platform>('power-automate');
  const [cache, setCache] = useState<Partial<Record<Platform, Blueprint>>>({});
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const groupId = useId();
  const current = cache[platform];

  useEffect(() => {
    if (cache[platform]) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    getBlueprint(platform)
      .then((bp) => {
        if (!cancelled) setCache((c) => ({ ...c, [platform]: bp }));
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : String(err));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [platform, cache]);

  const json = current ? prettyJson(current.blueprint) : '';

  async function copy() {
    try {
      await navigator.clipboard.writeText(json);
      setNotice(t('common.copied'));
    } catch {
      setNotice(t('common.copyFailed'));
    }
  }

  function download() {
    if (!current) return;
    const blob = new Blob([json], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = current.filename || `${platform}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    setNotice(t('common.downloaded'));
  }

  function select(p: Platform) {
    setPlatform(p);
    setNotice(null);
  }

  return (
    <section aria-labelledby="bp-title">
      <SectionHeading id="bp-title" title={t('bp.title')} intro={t('bp.intro')} />

      <div role="group" aria-labelledby={groupId} className="mb-4">
        <p id={groupId} className="mb-2 text-sm font-medium text-muted">
          {t('bp.platform')}
        </p>
        <div className="flex flex-wrap gap-2">
          {PLATFORMS.map((p) => (
            <button
              key={p}
              type="button"
              aria-pressed={platform === p}
              onClick={() => select(p)}
              className={
                platform === p
                  ? 'btn'
                  : 'btn-secondary'
              }
            >
              {t(`bp.${p}` as TKey)}
            </button>
          ))}
        </div>
      </div>

      <div aria-live="polite" className="space-y-4">
        {loading && !current ? <Loading /> : null}
        {error && !current ? <ErrorNotice message={error} onRetry={() => setCache((c) => ({ ...c }))} /> : null}
        {current ? (
          <div className="card space-y-4">
            <div>
              <p className="text-sm">{current.description}</p>
              <p className="mt-1 text-xs text-muted">
                {t('bp.filename')}: <span className="break-all font-mono">{current.filename}</span>
              </p>
            </div>
            <div>
              <h3 className="mb-2 text-base font-semibold">{t('bp.steps')}</h3>
              <ol className="list-decimal space-y-1 pl-5 text-sm">
                {current.setup_steps.map((s, i) => (
                  <li key={`${i}-${s}`}>{s}</li>
                ))}
              </ol>
            </div>
            <div>
              <div className="mb-2 flex flex-wrap items-center gap-2">
                <h3 className="mr-auto text-base font-semibold">{t('bp.json')}</h3>
                <button type="button" className="btn-secondary" onClick={() => void copy()}>
                  {t('common.copy')}
                </button>
                <button type="button" className="btn" onClick={download}>
                  {t('common.download')}
                </button>
              </div>
              <pre
                tabIndex={0}
                aria-label={t('bp.json')}
                className="max-h-96 max-w-full overflow-auto rounded-md border border-line bg-surface p-3 font-mono text-xs"
              >
                <code>{json}</code>
              </pre>
            </div>
          </div>
        ) : null}
        <p role="status" className="min-h-[1.25rem] text-sm text-muted">
          {notice}
        </p>
      </div>
    </section>
  );
}
