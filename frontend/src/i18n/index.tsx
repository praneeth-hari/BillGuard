import { createContext, useCallback, useContext, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { en } from "./en";
import { hi } from "./hi";
import { te } from "./te";
import type { Lang, Messages } from "./types";

export const DICTIONARIES: Record<Lang, Messages> = { en, hi, te };

const STORAGE_KEY = "billguard_lang";

export function detectInitialLang(): Lang {
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    if (saved === "en" || saved === "hi" || saved === "te") {
      return saved;
    }
  } catch {
    // ignore storage errors
  }

  const navLang = (typeof navigator !== "undefined" ? navigator.language : "en").toLowerCase();
  if (navLang.startsWith("hi")) return "hi";
  if (navLang.startsWith("te")) return "te";
  return "en";
}

const INR_FORMATTER = new Intl.NumberFormat("en-IN", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

export function formatMoneyInr(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === "") {
    return "—";
  }
  const num = Number(value);
  if (Number.isNaN(num)) {
    return `₹${value}`;
  }
  return `₹${INR_FORMATTER.format(num)}`;
}

interface I18nContextValue {
  lang: Lang;
  setLang: (lang: Lang) => void;
  t: Messages;
}

const I18nContext = createContext<I18nContextValue>({
  lang: "en",
  setLang: () => undefined,
  t: en,
});

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(detectInitialLang);

  const setLang = useCallback((next: Lang) => {
    setLangState(next);
    try {
      window.localStorage.setItem(STORAGE_KEY, next);
    } catch {
      // ignore storage errors
    }
  }, []);

  useEffect(() => {
    document.documentElement.lang = lang;

    if (lang === "hi") {
      void import("@fontsource/anek-devanagari/400.css");
      void import("@fontsource/anek-devanagari/500.css");
      void import("@fontsource/anek-devanagari/600.css");
    } else if (lang === "te") {
      void import("@fontsource/anek-telugu/400.css");
      void import("@fontsource/anek-telugu/500.css");
      void import("@fontsource/anek-telugu/600.css");
    }
  }, [lang]);

  return (
    <I18nContext.Provider value={{ lang, setLang, t: DICTIONARIES[lang] }}>
      {children}
    </I18nContext.Provider>
  );
}

export function useT(): I18nContextValue {
  return useContext(I18nContext);
}

export type { Lang, Messages } from "./types";
