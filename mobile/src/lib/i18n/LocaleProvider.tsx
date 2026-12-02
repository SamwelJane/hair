import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { en, fr, vi, formatDate, formatDateTime, formatNumber, translateStatus, translateUi } from "@hiar-business/i18n";
import { apiClient } from "../apiClient";
import { useAuth } from "../auth/AuthContext";
import { LocaleContextProvider } from "./useLocale";
import { localeStore, type SupportedLocale } from "./localeStore";

const DICTS = { en, fr, vi };

export function LocaleProvider({ children }: { children: ReactNode }) {
  const { user, isAuthenticated, initializing } = useAuth();
  const queryClient = useQueryClient();
  const locale = useSyncExternalStore(localeStore.subscribe, localeStore.getSnapshot, localeStore.getSnapshot);
  const [storedLocaleReady, setStoredLocaleReady] = useState(false);
  const syncedUserRef = useRef<string | null>(null);

  useEffect(() => {
    void localeStore.initialize().finally(() => setStoredLocaleReady(true));
  }, []);

  useEffect(() => {
    if (!storedLocaleReady || initializing || !user || syncedUserRef.current === user.id) return;
    syncedUserRef.current = user.id;
    const preferred = user.preferred_locale;
    if (preferred === "en" || preferred === "fr" || preferred === "vi") localeStore.setLocale(preferred);
  }, [initializing, storedLocaleReady, user]);

  const setLocale = useCallback(async (next: SupportedLocale) => {
    localeStore.setLocale(next);
    if (isAuthenticated) {
      await apiClient.PATCH("/auth/preferences", { body: { preferred_locale: next } }).catch(() => undefined);
    }
    await queryClient.invalidateQueries({
      predicate: (query) => ["products", "categories"].includes(String(query.queryKey[0] ?? "")),
    });
  }, [isAuthenticated, queryClient]);

  const dict = DICTS[locale];
  const value = useMemo(() => ({
    locale,
    dict,
    setLocale,
    t: (text: string, vars?: Record<string, string | number>) => translateUi(dict, text, vars),
    statusLabel: (status: string) => translateStatus(dict, status),
    formatDate: (value: string | number | Date) => formatDate(locale, value),
    formatDateTime: (value: string | number | Date) => formatDateTime(locale, value),
    formatNumber: (value: number, options?: Intl.NumberFormatOptions) => formatNumber(locale, value, options),
  }), [dict, locale, setLocale]);

  return <LocaleContextProvider value={value}>{children}</LocaleContextProvider>;
}
