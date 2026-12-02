import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CountryFlagSvg } from "../../../components/CountryFlagSvg";
import { apiClient } from "../../../lib/apiClient";
import { LocalizedText } from "../../../lib/i18n/LocalizedText";

export function AdminShippingRulesPage() {
  const queryClient = useQueryClient();
  const { data: rules, isLoading } = useQuery({
    queryKey: ["shipping-rules"],
    queryFn: async () => {
      const { data, error } = await apiClient.GET("/admin/settings/shipping-rules", {});
      if (error) throw error;
      return data;
    },
  });

  const [countryCode, setCountryCode] = useState("");
  const [countryName, setCountryName] = useState("");
  const [currencyCode, setCurrencyCode] = useState("KES");
  const [currencySymbol, setCurrencySymbol] = useState("KES");
  const [decimalPlaces, setDecimalPlaces] = useState(0);
  const [defaultLocale, setDefaultLocale] = useState<"en" | "fr" | "vi">("en");
  const [fxSpreadPct, setFxSpreadPct] = useState("3.00");
  const [baseFee, setBaseFee] = useState("");
  const [perKgFee, setPerKgFee] = useState("");
  const [customsRate, setCustomsRate] = useState("0");
  const [minDays, setMinDays] = useState(5);
  const [maxDays, setMaxDays] = useState(9);

  const upsert = useMutation({
    mutationFn: async () => {
      const { error } = await apiClient.PUT("/admin/settings/shipping-rules", {
        body: {
          country_code: countryCode,
          country_name: countryName,
          base_fee_usd: baseFee,
          per_kg_fee_usd: perKgFee,
          customs_rate_pct: customsRate,
          estimated_days_min: minDays,
          estimated_days_max: maxDays,
          currency_code: currencyCode,
          currency_symbol: currencySymbol,
          decimal_places: decimalPlaces,
          default_locale: defaultLocale,
          fx_spread_pct: fxSpreadPct,
          is_active: true,
        },
      });
      if (error) throw error;
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["shipping-rules"] });
      void queryClient.invalidateQueries({ queryKey: ["countries"] });
      setCountryCode(""); setCountryName(""); setBaseFee(""); setPerKgFee(""); setCustomsRate("0");
    },
  });

  const remove = useMutation({
    mutationFn: async (code: string) => {
      const { error } = await apiClient.DELETE("/admin/settings/shipping-rules/{country_code}", { params: { path: { country_code: code } } });
      if (error) throw error;
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["shipping-rules"] });
      void queryClient.invalidateQueries({ queryKey: ["countries"] });
    },
  });

  if (isLoading) return <div className="page"><LocalizedText>{"Loading..."}</LocalizedText></div>;

  return (
    <div className="page">
      <h1>Shipping &amp; Country Corridor Rules</h1>
      <div className="table-scroll">
        <table className="page-table">
          <thead><tr><th><LocalizedText>{"Country"}</LocalizedText></th><th>Currency</th><th>Base Fee</th><th>Per kg</th><th>Customs %</th><th>FX Spread</th><th>Est. Days</th><th /></tr></thead>
          <tbody>
            {rules?.map((r) => (
              <tr key={r.country_code}>
                <td>
                  <span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
                    <CountryFlagSvg code={r.country_code} width={18} height={12} />
                    <span>{r.country_name} ({r.country_code})</span>
                  </span>
                </td>
                <td>{r.currency_code} ({r.currency_symbol})</td>
                <td>${r.base_fee_usd}</td>
                <td>${r.per_kg_fee_usd}</td>
                <td>{r.customs_rate_pct}%</td>
                <td>{r.fx_spread_pct}%</td>
                <td>{r.estimated_days_min}-{r.estimated_days_max}</td>
                <td><button type="button" className="danger" onClick={() => remove.mutate(r.country_code)}><LocalizedText>{"Delete"}</LocalizedText></button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2>Add / Update Country Rule</h2>
      <form onSubmit={(e) => { e.preventDefault(); upsert.mutate(); }} className="auth-form">
        <label><LocalizedText>{"Country code"}</LocalizedText><input required maxLength={2} value={countryCode} onChange={(e) => setCountryCode(e.target.value.toUpperCase())} /></label>
        <label>Country name<input required value={countryName} onChange={(e) => setCountryName(e.target.value)} /></label>
        <label>Currency code<input required maxLength={3} value={currencyCode} onChange={(e) => setCurrencyCode(e.target.value.toUpperCase())} /></label>
        <label>Currency symbol<input required maxLength={12} value={currencySymbol} onChange={(e) => setCurrencySymbol(e.target.value)} /></label>
        <label>Decimals<input type="number" min={0} max={2} value={decimalPlaces} onChange={(e) => setDecimalPlaces(Number(e.target.value))} /></label>
        <label>Default language
          <select value={defaultLocale} onChange={(e) => setDefaultLocale(e.target.value as "en" | "fr" | "vi")}>
            <option value="en">EN</option>
            <option value="fr">FR</option>
            <option value="vi">VI</option>
          </select>
        </label>
        <label>FX spread %<input type="number" step="0.01" value={fxSpreadPct} onChange={(e) => setFxSpreadPct(e.target.value)} /></label>
        <label>Base fee (USD)<input required type="number" step="0.01" value={baseFee} onChange={(e) => setBaseFee(e.target.value)} /></label>
        <label>Per kg fee (USD)<input required type="number" step="0.01" value={perKgFee} onChange={(e) => setPerKgFee(e.target.value)} /></label>
        <label>Customs rate %<input type="number" step="0.01" value={customsRate} onChange={(e) => setCustomsRate(e.target.value)} /></label>
        <label>Estimated min days<input type="number" value={minDays} onChange={(e) => setMinDays(Number(e.target.value))} /></label>
        <label>Estimated max days<input type="number" value={maxDays} onChange={(e) => setMaxDays(Number(e.target.value))} /></label>
        <button type="submit" disabled={upsert.isPending}>Save Rule</button>
      </form>
    </div>
  );
}
