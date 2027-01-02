import { useRef, useState } from 'react';
import type { KeyboardEvent } from 'react';
import { BlueprintsPanel } from './components/BlueprintsPanel';
import { OverviewPanel } from './components/OverviewPanel';
import { RagPanel } from './components/RagPanel';
import { WebhooksPanel } from './components/WebhooksPanel';
import { useI18n } from './i18n/I18nProvider';
import type { Lang, TKey } from './i18n/translations';

const TABS = ['overview', 'rag', 'webhooks', 'blueprints'] as const;
type TabId = (typeof TABS)[number];

const PANELS: Record<TabId, () => React.JSX.Element> = {
  overview: OverviewPanel,
  rag: RagPanel,
  webhooks: WebhooksPanel,
  blueprints: BlueprintsPanel,
};

const LANGS: ReadonlyArray<{ code: Lang; label: TKey; short: string }> = [
  { code: 'da', label: 'app.langDa', short: 'DA' },
  { code: 'en', label: 'app.langEn', short: 'EN' },
];

const GUIDED_ACTIONS: ReadonlyArray<{ tab: TabId; label: TKey }> = [
  { tab: 'rag', label: 'guide.rag' },
  { tab: 'webhooks', label: 'guide.webhooks' },
  { tab: 'blueprints', label: 'guide.blueprints' },
];

const linkClass =
  'inline-flex min-h-[44px] items-center rounded-md px-2 text-sm font-medium text-brand underline-offset-4 hover:bg-brand-soft hover:underline';

export default function App() {
  const { t, lang, setLang } = useI18n();
  const [active, setActive] = useState<TabId>('overview');
  const [visited, setVisited] = useState<ReadonlySet<TabId>>(new Set<TabId>(['overview']));
  const tabRefs = useRef<Partial<Record<TabId, HTMLButtonElement | null>>>({});

  function activate(id: TabId, focus = false) {
    setActive(id);
    setVisited((v) => (v.has(id) ? v : new Set([...v, id])));
    if (focus) tabRefs.current[id]?.focus();
  }

  function onKeyDown(e: KeyboardEvent<HTMLButtonElement>, index: number) {
    let next: number | null = null;
    if (e.key === 'ArrowRight') next = (index + 1) % TABS.length;
    else if (e.key === 'ArrowLeft') next = (index - 1 + TABS.length) % TABS.length;
    else if (e.key === 'Home') next = 0;
    else if (e.key === 'End') next = TABS.length - 1;
    if (next === null) return;
    e.preventDefault();
    const id = TABS[next];
    if (id) activate(id, true);
  }

  return (
    <div className="min-h-screen bg-white">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-md focus:bg-brand focus:px-4 focus:py-3 focus:text-white"
      >
        {t('app.skip')}
      </a>

      <header className="border-b border-line">
        <div className="bg-brand-soft px-4 py-2 text-center text-xs font-medium text-brand sm:text-sm">
          <p>{t('app.banner')}</p>
        </div>
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-6 gap-y-2 px-4 py-3">
          <a
            href={lang === 'en' ? 'https://smithaalbaek.dk/en/' : 'https://smithaalbaek.dk'}
            aria-label={t('app.home')}
            className="flex min-h-[44px] min-w-0 flex-col justify-center rounded-md"
          >
            <span className="text-base font-bold text-brand">{t('app.brand')}</span>
            <span className="text-xs text-muted">{t('app.title')}</span>
          </a>
          <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
            <nav aria-label={t('app.quickLinks')} className="flex flex-wrap items-center gap-x-1 gap-y-0.5">
              <a
                href={lang === 'en' ? 'https://faktura.smithaalbaek.dk/?lang=en' : 'https://faktura.smithaalbaek.dk'}
                className={linkClass}
              >
                {t('app.linkFaktura')}
              </a>
              <a
                href={lang === 'en' ? 'https://ordre.smithaalbaek.dk/?lang=en' : 'https://ordre.smithaalbaek.dk'}
                className={linkClass}
              >
                {t('app.linkOrdre')}
              </a>
              <a href="/api/docs" className={linkClass}>
                {t('app.linkOpenApi')}
              </a>
              <a
                href="https://github.com/Xemios/smithaalbaek-platform"
                rel="noopener noreferrer"
                className={linkClass}
              >
                {t('app.linkGitHub')}
              </a>
            </nav>
            <div role="group" aria-label={t('app.langLabel')} className="flex overflow-hidden rounded-md border border-line">
              {LANGS.map((l) => (
                <button
                  key={l.code}
                  type="button"
                  lang={l.code}
                  aria-pressed={lang === l.code}
                  aria-label={t(l.label)}
                  onClick={() => setLang(l.code)}
                  className={`min-h-[44px] min-w-[44px] px-3 text-sm font-semibold ${
                    lang === l.code ? 'bg-brand text-white' : 'bg-white text-brand hover:bg-brand-soft'
                  }`}
                >
                  {l.short}
                </button>
              ))}
            </div>
          </div>
        </div>
        <nav aria-label={t('app.sections')} className="mx-auto max-w-6xl px-4">
          <div role="tablist" aria-label={t('app.sections')} className="flex flex-wrap gap-1">
            {TABS.map((id, i) => {
              const selected = id === active;
              return (
                <button
                  key={id}
                  ref={(el) => {
                    tabRefs.current[id] = el;
                  }}
                  type="button"
                  role="tab"
                  id={`tab-${id}`}
                  aria-selected={selected}
                  aria-controls={`panel-${id}`}
                  tabIndex={selected ? 0 : -1}
                  onClick={() => activate(id)}
                  onKeyDown={(e) => onKeyDown(e, i)}
                  className={`min-h-[44px] rounded-t-md border-b-4 px-4 text-sm font-semibold ${
                    selected
                      ? 'border-brand text-brand'
                      : 'border-transparent text-muted hover:bg-surface hover:text-ink'
                  }`}
                >
                  {t(`tab.${id}` as TKey)}
                </button>
              );
            })}
          </div>
        </nav>
      </header>

      <main id="main" tabIndex={-1} className="mx-auto max-w-6xl px-4 py-6 sm:py-8">
        <section
          aria-labelledby="guided-bar-title"
          className="mb-6 flex flex-wrap items-center gap-2 rounded-lg border border-line bg-brand-soft/60 p-3"
        >
          <p id="guided-bar-title" className="mr-1 text-xs font-bold uppercase tracking-wide text-brand">
            {t('guide.title')}
          </p>
          <div className="flex min-w-0 flex-wrap gap-2">
            {GUIDED_ACTIONS.map(({ tab, label }) => {
              const isCurrent = active === tab;
              return (
                <button
                  key={tab}
                  type="button"
                  onClick={() => activate(tab)}
                  aria-pressed={isCurrent}
                  className={
                    isCurrent
                      ? 'btn min-w-0 max-w-full whitespace-normal text-left'
                      : 'btn-secondary min-w-0 max-w-full whitespace-normal text-left'
                  }
                >
                  {t(label)}
                </button>
              );
            })}
          </div>
        </section>

        {TABS.map((id) => {
          const Panel = PANELS[id];
          return (
            <div
              key={id}
              role="tabpanel"
              id={`panel-${id}`}
              aria-labelledby={`tab-${id}`}
              hidden={id !== active}
              tabIndex={0}
            >
              {visited.has(id) ? <Panel /> : null}
            </div>
          );
        })}
      </main>

      <footer className="border-t border-line bg-surface px-4 py-4 text-center text-xs text-muted">
        {t('app.footer')}
      </footer>
    </div>
  );
}
