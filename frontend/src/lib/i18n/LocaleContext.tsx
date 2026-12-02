import { useCallback, useEffect, useMemo, useRef, useSyncExternalStore, type ReactNode } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "../apiClient";
import { useAuth } from "../auth/useAuth";
import { en } from "./en";
import { fr } from "./fr";
import { vi } from "./vi";
import { FALLBACK_COUNTRIES, formatLocalFromUsd, type CountryFXConfig } from "./currency";
import { localeStore, type SupportedLocale } from "./localeStore";
import { interpolate, LocaleContext, type LocaleContextValue } from "./useLocale";
import { formatDate as formatLocalizedDate, formatDateTime, formatNumber, translateStatus, translateUi } from "@hiar-business/i18n";

const DICTS = { en, fr, vi } as const;

export function LocaleProvider({ children }: { children: ReactNode }) {
  const { user, isAuthenticated } = useAuth();
  const queryClient = useQueryClient();
  const snap = useSyncExternalStore(localeStore.subscribe, localeStore.getSnapshot, localeStore.getSnapshot);
  const hydratedUserIdRef = useRef<string | null>(null);

  const { data: serverCountries } = useQuery({
    queryKey: ["countries"],
    queryFn: async () => {
      const { data, error } = await apiClient.GET("/countries");
      if (error) throw new Error("Failed to load countries");
      return data as CountryFXConfig[];
    },
    staleTime: 5 * 60_000,
  });

  const countries = useMemo(
    () => (serverCountries && serverCountries.length > 0 ? serverCountries : FALLBACK_COUNTRIES),
    [serverCountries],
  );

  const activeCountry = useMemo(
    () =>
      countries.find((c) => c.country_code.toUpperCase() === snap.countryCode.toUpperCase()) ??
      countries.find((c) => c.country_code === "KE") ??
      countries[0],
    [countries, snap.countryCode],
  );

  useEffect(() => {
    document.documentElement.lang = snap.locale;
  }, [snap.locale]);

  useEffect(() => {
    if (!user || hydratedUserIdRef.current === user.id) return;
    hydratedUserIdRef.current = user.id;
    const savedLoc = user.preferred_locale;
    if (savedLoc === "en" || savedLoc === "fr" || savedLoc === "vi") {
      localeStore.setLocale(savedLoc);
    }
    const targetCc = (user.assigned_country_code || user.preferred_country_code || "").toUpperCase();
    if (targetCc && targetCc.length === 2) {
      localeStore.setCountryCode(targetCc);
    }
  }, [user]);

  const setLocale = useCallback(
    async (next: SupportedLocale) => {
      localeStore.setLocale(next);
      if (isAuthenticated) {
        await apiClient.PATCH("/auth/preferences", { body: { preferred_locale: next } }).catch(() => undefined);
      }
      await queryClient.invalidateQueries({
        predicate: (q) => {
          const key = String(q.queryKey[0] ?? "");
          return key === "homepage" || key === "products" || key === "product" || key === "categories" ||
            key === "product-taxonomy" || key === "product-facets" || key.startsWith("chat");
        },
      });
    },
    [isAuthenticated, queryClient],
  );

  const setCountryCode = useCallback(
    async (nextCode: string) => {
      const normalized = nextCode.trim().toUpperCase();
      localeStore.setCountryCode(normalized);
      if (isAuthenticated) {
        await apiClient
          .PATCH("/auth/preferences", { body: { preferred_country_code: normalized } })
          .catch(() => undefined);
      }
      await queryClient.invalidateQueries({
        predicate: (q) => {
          const key = String(q.queryKey[0] ?? "");
          return key === "pricing" || key === "checkout-summary" || key === "countries";
        },
      });
    },
    [isAuthenticated, queryClient],
  );

  const dict = DICTS[snap.locale] ?? en;

  const value: LocaleContextValue = {
    locale: snap.locale,
    dict,
    countries,
    countryCode: activeCountry.country_code,
    activeCountry,
    setLocale,
    setCountryCode,
    formatLocal: (usd, overrideLocal) => formatLocalFromUsd(usd, activeCountry, overrideLocal, snap.locale),
    fmt: interpolate,
    t: (text, vars) => translateUi(dict, text, vars),
    statusLabel: (status) => translateStatus(dict, status),
    formatDate: (value) => formatLocalizedDate(snap.locale, value),
    formatDateTime: (value) => formatDateTime(snap.locale, value),
    formatNumber: (value, options) => formatNumber(snap.locale, value, options),
  };

  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}
