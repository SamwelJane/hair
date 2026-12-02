import { createContext, useContext } from "react";
import { en, type TranslationDict } from "./en";
import { FALLBACK_COUNTRIES, formatLocalFromUsd, type CountryFXConfig } from "./currency";
import type { SupportedLocale } from "./localeStore";

export interface LocaleContextValue {
  locale: SupportedLocale;
  dict: TranslationDict;
  countries: CountryFXConfig[];
  countryCode: string;
  activeCountry: CountryFXConfig;
  setLocale: (next: SupportedLocale) => Promise<void>;
  setCountryCode: (nextCode: string) => Promise<void>;
  formatLocal: (amountUsd: string | number, overrideLocalAmount?: string | number | null) => string;
  fmt: (template: string, vars?: Record<string, string | number>) => string;
  t: (text: string, vars?: Record<string, string | number>) => string;
  statusLabel: (status: string) => string;
  formatDate: (value: string | number | Date) => string;
  formatDateTime: (value: string | number | Date) => string;
  formatNumber: (value: number, options?: Intl.NumberFormatOptions) => string;
}

export function interpolate(template: string, vars?: Record<string, string | number>): string {
  if (!vars) return template;
  return template.replace(/\{(\w+)\}/g, (_match, key: string) =>
    vars[key] !== undefined ? String(vars[key]) : `{${key}}`,
  );
}

const DEFAULT_COUNTRY = FALLBACK_COUNTRIES[0];

const DEFAULT_CONTEXT_VALUE: LocaleContextValue = {
  locale: "en",
  dict: en,
  countries: FALLBACK_COUNTRIES,
  countryCode: DEFAULT_COUNTRY.country_code,
  activeCountry: DEFAULT_COUNTRY,
  async setLocale() {},
  async setCountryCode() {},
  formatLocal: (usd, overrideLocal) => formatLocalFromUsd(usd, DEFAULT_COUNTRY, overrideLocal),
  fmt: interpolate,
  t: (text) => text,
  statusLabel: (status) => status.replaceAll("_", " "),
  formatDate: (value) => String(value),
  formatDateTime: (value) => String(value),
  formatNumber: (value) => String(value),
};

export const LocaleContext = createContext<LocaleContextValue>(DEFAULT_CONTEXT_VALUE);

export function useLocale(): LocaleContextValue {
  return useContext(LocaleContext);
}
