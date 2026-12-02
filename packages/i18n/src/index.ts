export { en } from "./en";
export { fr } from "./fr";
export { vi } from "./vi";
export type { TranslationDict } from "./en";

export type SupportedLocale = "en" | "fr" | "vi";

import type { TranslationDict } from "./en";

export function interpolate(template: string, vars?: Record<string, string | number>): string {
  if (!vars) return template;
  return template.replace(/\{(\w+)\}/g, (_match, key: string) =>
    vars[key] !== undefined ? String(vars[key]) : `{${key}}`,
  );
}

export function translateUi(dict: TranslationDict, text: string, vars?: Record<string, string | number>): string {
  return interpolate(dict.ui[text] ?? text, vars);
}

export function translateStatus(dict: TranslationDict, status: string): string {
  const label = status.toLowerCase().split("_").map((part) => part.charAt(0).toUpperCase() + part.slice(1)).join(" ");
  const translated = dict.ui[label] ?? Object.entries(dict.ui).find(([key]) => key.toLowerCase() === label.toLowerCase())?.[1];
  return translated ?? label;
}

export function formatDate(locale: SupportedLocale, value: string | number | Date): string {
  const date = value instanceof Date ? value : new Date(value);
  return Number.isNaN(date.getTime()) ? String(value) : new Intl.DateTimeFormat(locale).format(date);
}

export function formatDateTime(locale: SupportedLocale, value: string | number | Date): string {
  const date = value instanceof Date ? value : new Date(value);
  return Number.isNaN(date.getTime())
    ? String(value)
    : new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeStyle: "short" }).format(date);
}

export function formatNumber(locale: SupportedLocale, value: number, options?: Intl.NumberFormatOptions): string {
  return new Intl.NumberFormat(locale, options).format(value);
}
