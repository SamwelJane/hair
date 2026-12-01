import { useState } from "react";
import { CountryFlagSvg } from "./CountryFlagSvg";
import { useLocale } from "../lib/i18n/useLocale";
import type { SupportedLocale } from "../lib/i18n/localeStore";

const LANG_OPTIONS: Array<{ code: SupportedLocale; flagCode: string; label: string }> = [
  { code: "en", flagCode: "EN", label: "EN" },
  { code: "fr", flagCode: "FR", label: "FR" },
  { code: "vi", flagCode: "VI", label: "VI" },
];

export function CorridorToolbar({ compact = false }: { compact?: boolean }) {
  const { locale, setLocale, countries, activeCountry, setCountryCode, dict, fmt } = useLocale();
  const [open, setOpen] = useState(false);

  if (compact) {
    return (
      <div className="corridor-compact">
        <div className="corridor-compact__row" aria-label={dict.corridor.languageLabel}>
          {LANG_OPTIONS.map((lang) => (
            <button
              key={lang.code}
              type="button"
              className={`corridor-lang-btn ${locale === lang.code ? "corridor-lang-btn--active" : ""}`}
              onClick={() => void setLocale(lang.code)}
            >
              <CountryFlagSvg code={lang.flagCode} width={16} height={11} />
              <span>{lang.label}</span>
            </button>
          ))}
        </div>

        <label className="corridor-compact__country">
          <CountryFlagSvg code={activeCountry.flag_code} width={18} height={12} />
          <select
            aria-label={dict.corridor.deliverTo}
            value={activeCountry.country_code}
            onChange={(e) => void setCountryCode(e.target.value)}
          >
            {countries.map((c) => (
              <option key={c.country_code} value={c.country_code}>
                {c.country_name} ({c.currency_code})
              </option>
            ))}
          </select>
        </label>
      </div>
    );
  }

  return (
    <div className="sf-corridor-bar">
      <div className="sf-corridor-bar__inner">
        <div className="sf-corridor-bar__left">
          <span className="sf-corridor-origin">
            <CountryFlagSvg code="VN" width={20} height={14} />
            <span>{dict.corridor.originLabel}</span>
          </span>
          <span className="sf-corridor-arrow" aria-hidden="true">
            →
          </span>

          <div className="sf-country-picker">
            <button
              type="button"
              className="sf-country-picker__trigger"
              onClick={() => setOpen((o) => !o)}
              aria-expanded={open}
              aria-label={dict.corridor.deliverTo}
            >
              <CountryFlagSvg code={activeCountry.flag_code} width={22} height={15} />
              <span>
                {dict.corridor.deliverTo}: <strong>{activeCountry.country_name}</strong> ({activeCountry.currency_code})
              </span>
              <span aria-hidden="true">▾</span>
            </button>

            {open && (
              <div className="sf-country-picker__menu" role="listbox" aria-label={dict.corridor.deliverTo}>
                {countries.map((c) => {
                  const selected = c.country_code === activeCountry.country_code;
                  return (
                    <button
                      key={c.country_code}
                      type="button"
                      role="option"
                      aria-selected={selected}
                      className={`sf-country-picker__option ${selected ? "sf-country-picker__option--active" : ""}`}
                      onClick={() => {
                        void setCountryCode(c.country_code);
                        setOpen(false);
                      }}
                    >
                      <CountryFlagSvg code={c.flag_code} width={22} height={15} />
                      <span className="sf-country-picker__name">{c.country_name}</span>
                      <span className="sf-country-picker__currency">{c.currency_code}</span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          <span className="sf-corridor-eta">
            {fmt(dict.corridor.shippingEstimate, {
              min: activeCountry.estimated_days_min,
              max: activeCountry.estimated_days_max,
            })}
          </span>
        </div>

        <div className="sf-corridor-bar__langs" role="group" aria-label={dict.corridor.languageLabel}>
          {LANG_OPTIONS.map((lang) => (
            <button
              key={lang.code}
              type="button"
              className={`corridor-lang-btn ${locale === lang.code ? "corridor-lang-btn--active" : ""}`}
              onClick={() => void setLocale(lang.code)}
            >
              <CountryFlagSvg code={lang.flagCode} width={16} height={11} />
              <span>{lang.label}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
