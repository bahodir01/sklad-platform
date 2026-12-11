import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { installZodRu } from "@/shared/lib/zod-ru";
import { installZodUz } from "./zod-uz";
import { dictionaries, type TranslationKey } from "./translations";
import type { Language } from "@/shared/api/model-types";
import { useMe } from "@/entities/session/api/use-me";
import { useSessionStore } from "@/entities/session/model/session-store";

const STORAGE_KEY = "sklad.language";

/** Экспортируется для немодульных мест (напр. apply-api-error.ts), где нельзя
 * вызвать useT() — это не React-компонент/хук, а обработчик onError мутации. */
export function readCachedLanguage(): Language {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw === "uz" ? "uz" : "ru";
  } catch {
    return "ru";
  }
}

function writeCachedLanguage(lang: Language): void {
  try {
    localStorage.setItem(STORAGE_KEY, lang);
  } catch {
    // приватный режим/квота — язык просто не переживёт перезагрузку, не критично
  }
}

interface I18nValue {
  lang: Language;
  /** Мгновенно меняет язык интерфейса локально — сохранение на сервере
   * (PATCH /auth/me) делает вызывающий код (см. LanguageSwitcher). */
  setLang: (lang: Language) => void;
  t: (key: TranslationKey, params?: Record<string, string | number>) => string;
}

const I18nContext = createContext<I18nValue | null>(null);

/**
 * Провайдер языка интерфейса (вне спека15, ru|uz). Источник истины —
 * users.language (``useMe()``), но до авторизации (логин, начальная
 * загрузка) сервер ещё не знает пользователя — тогда язык берётся из
 * localStorage (последний выбор в ЭТОМ браузере) с дефолтом 'ru'. Как
 * только ``/auth/me`` возвращает язык — он побеждает и кэшируется.
 */
export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Language>(readCachedLanguage);
  const status = useSessionStore((s) => s.status);
  const me = useMe();

  useEffect(() => {
    if (status === "authenticated" && me.data?.language && me.data.language !== lang) {
      setLangState(me.data.language);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, me.data?.language]);

  useEffect(() => {
    writeCachedLanguage(lang);
    if (lang === "uz") installZodUz();
    else installZodRu();
  }, [lang]);

  const setLang = useCallback((next: Language) => setLangState(next), []);

  const t = useCallback(
    (key: TranslationKey, params?: Record<string, string | number>) => {
      const dict = dictionaries[lang];
      let str: string = dict[key] ?? dictionaries.ru[key] ?? key;
      if (params) {
        for (const [k, v] of Object.entries(params)) {
          str = str.replaceAll(`{${k}}`, String(v));
        }
      }
      return str;
    },
    [lang],
  );

  const value = useMemo<I18nValue>(() => ({ lang, setLang, t }), [lang, setLang, t]);

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useT(): I18nValue {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useT() должен вызываться внутри <I18nProvider>");
  return ctx;
}
