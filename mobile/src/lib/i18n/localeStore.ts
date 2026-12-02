import * as SecureStore from "expo-secure-store";
import type { SupportedLocale } from "@hiar-business/i18n";

const LOCALE_KEY = "hiar_locale";

let locale: SupportedLocale = "en";
const listeners = new Set<() => void>();

function notify() {
  for (const listener of listeners) listener();
}

function isSupportedLocale(value: string | null | undefined): value is SupportedLocale {
  return value === "en" || value === "fr" || value === "vi";
}

export const localeStore = {
  subscribe(listener: () => void) {
    listeners.add(listener);
    return () => listeners.delete(listener);
  },
  getSnapshot: () => locale,
  async initialize(): Promise<void> {
    const saved = await SecureStore.getItemAsync(LOCALE_KEY).catch(() => null);
    if (isSupportedLocale(saved) && saved !== locale) {
      locale = saved;
      notify();
    }
  },
  setLocale(next: SupportedLocale): void {
    if (next === locale) return;
    locale = next;
    notify();
    void SecureStore.setItemAsync(LOCALE_KEY, next).catch(() => undefined);
  },
};

export type { SupportedLocale };
