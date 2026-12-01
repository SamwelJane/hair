export type SupportedLocale = "en" | "fr" | "vi";

const LOCALE_KEY = "hiar_locale";
const COUNTRY_KEY = "hiar_country_code";

export interface LocaleSnapshot {
  locale: SupportedLocale;
  countryCode: string;
}

function readInitialLocale(): SupportedLocale {
  try {
    const saved = localStorage.getItem(LOCALE_KEY);
    if (saved === "en" || saved === "fr" || saved === "vi") return saved;
  } catch {
    // SSR / storage disabled
  }
  return "en";
}

function readInitialCountryCode(): string {
  try {
    const saved = localStorage.getItem(COUNTRY_KEY);
    if (saved && saved.length === 2) return saved.toUpperCase();
  } catch {
    // SSR / storage disabled
  }
  return "KE";
}

let snapshot: LocaleSnapshot = {
  locale: readInitialLocale(),
  countryCode: readInitialCountryCode(),
};

const listeners = new Set<() => void>();

function notify() {
  for (const listener of listeners) listener();
}

export const localeStore = {
  subscribe(listener: () => void): () => void {
    listeners.add(listener);
    return () => listeners.delete(listener);
  },
  getSnapshot(): LocaleSnapshot {
    return snapshot;
  },
  getLocale(): SupportedLocale {
    return snapshot.locale;
  },
  setLocale(next: SupportedLocale): void {
    snapshot = { ...snapshot, locale: next };
    try {
      localStorage.setItem(LOCALE_KEY, next);
    } catch {
      // ignore
    }
    notify();
  },
  getCountryCode(): string {
    return snapshot.countryCode;
  },
  setCountryCode(next: string): void {
    const normalized = next.trim().toUpperCase();
    snapshot = { ...snapshot, countryCode: normalized };
    try {
      localStorage.setItem(COUNTRY_KEY, normalized);
    } catch {
      // ignore
    }
    notify();
  },
};
