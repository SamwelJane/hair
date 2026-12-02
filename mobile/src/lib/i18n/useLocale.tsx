import { createContext, useContext, type ReactNode } from "react";
import type { TranslationDict, SupportedLocale } from "@hiar-business/i18n";

export interface MobileLocaleValue {
  locale: SupportedLocale;
  dict: TranslationDict;
  setLocale: (locale: SupportedLocale) => void;
  t: (text: string, vars?: Record<string, string | number>) => string;
  statusLabel: (status: string) => string;
  formatDate: (value: string | number | Date) => string;
  formatDateTime: (value: string | number | Date) => string;
  formatNumber: (value: number, options?: Intl.NumberFormatOptions) => string;
}

const LocaleContext = createContext<MobileLocaleValue>({
  locale: "en",
  dict: {} as TranslationDict,
  setLocale() {},
  t: (text) => text,
  statusLabel: (status) => status.replaceAll("_", " "),
  formatDate: (value) => String(value),
  formatDateTime: (value) => String(value),
  formatNumber: (value) => String(value),
});

export function LocaleContextProvider({ children, value }: { children: ReactNode; value: MobileLocaleValue }) {
  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}

export function useLocale(): MobileLocaleValue {
  return useContext(LocaleContext);
}
