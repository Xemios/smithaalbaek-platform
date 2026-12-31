import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { translations } from './translations';
import type { Lang, TKey } from './translations';

export type Vars = Record<string, string | number>;

export interface I18n {
  lang: Lang;
  setLang: (lang: Lang) => void;
  t: (key: TKey, vars?: Vars) => string;
  /** Translates a raw API status (e.g. "dlq") when known, otherwise returns it unchanged. */
  ts: (status: string) => string;
  locale: string;
}

const STORAGE_KEY = 'ops-hub-lang';
const I18nContext = createContext<I18n | null>(null);

function initialLang(): Lang {
  try {
    const param = new URLSearchParams(window.location.search).get('lang')?.toLowerCase();
    if (param === 'da' || param === 'en') return param;
  } catch {
    /* location unavailable */
  }
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    if (saved === 'da' || saved === 'en') return saved;
  } catch {
    /* storage unavailable */
  }
  if (typeof navigator !== 'undefined' && navigator.language?.toLowerCase().startsWith('en')) {
    return 'en';
  }
  return 'da';
}

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(initialLang);

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  const setLang = useCallback((next: Lang) => {
    setLangState(next);
    try {
      window.localStorage.setItem(STORAGE_KEY, next);
    } catch {
      /* storage unavailable */
    }
  }, []);

  const value = useMemo<I18n>(() => {
    const dict = translations[lang];
    const t = (key: TKey, vars?: Vars): string => {
      let text: string = dict[key];
      if (vars) {
        for (const [name, v] of Object.entries(vars)) text = text.replaceAll(`{${name}}`, String(v));
      }
      return text;
    };
    const ts = (status: string): string => {
      const key = `status.${status}`;
      return key in dict ? dict[key as TKey] : status;
    };
    return { lang, setLang, t, ts, locale: lang === 'da' ? 'da-DK' : 'en-GB' };
  }, [lang, setLang]);

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18n {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error('useI18n must be used inside <I18nProvider>');
  return ctx;
}
