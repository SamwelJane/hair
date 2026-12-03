import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CountryFlagSvg } from "../../../components/CountryFlagSvg";
import { apiClient } from "../../../lib/apiClient";
import { LocalizedText } from "../../../lib/i18n/LocalizedText";

type ShippingRule = NonNullable<Awaited<ReturnType<typeof loadShippingRules>>>[number];

async function loadShippingRules() {
  const { data, error } = await apiClient.GET("/admin/settings/shipping-rules", {});
  if (error) throw error;
  return data;
}

export function AdminShippingRulesPage() {
  const queryClient = useQueryClient();
  const [selectedCountry, setSelectedCountry] = useState("");
  const [isEditing, setIsEditing] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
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
  const [isActive, setIsActive] = useState(true);
  const [hubName, setHubName] = useState("");
  const [hubAddress, setHubAddress] = useState("");
  const [supportContact, setSupportContact] = useState("");
  const [paymentMethodsJson, setPaymentMethodsJson] = useState('[{"code":"BANK_TRANSFER","label":"Bank transfer","instructions":""}]');
  const [verificationReference, setVerificationReference] = useState("");
  const [tariffCountry, setTariffCountry] = useState("KE");
  const [hsCode, setHsCode] = useState("");
  const [dutyRate, setDutyRate] = useState("0");
  const [vatRate, setVatRate] = useState("0");
  const [levyRate, setLevyRate] = useState("0");
  const [tariffSource, setTariffSource] = useState("");
  const [validFrom, setValidFrom] = useState(new Date().toISOString().slice(0, 10));
  const [validUntil, setValidUntil] = useState("");

  const { data: rules, isLoading } = useQuery({ queryKey: ["shipping-rules"], queryFn: loadShippingRules });
  const { data: tariffs, isLoading: tariffsLoading } = useQuery({
    queryKey: ["tariff-rules", tariffCountry],
    queryFn: async () => {
      const { data, error } = await apiClient.GET("/admin/settings/tariff-rules", {
        query: tariffCountry ? { country_code: tariffCountry } : {},
      });
      if (error) throw error;
      return data;
    },
  });

  const refreshMarketData = () => {
    void queryClient.invalidateQueries({ queryKey: ["shipping-rules"] });
    void queryClient.invalidateQueries({ queryKey: ["tariff-rules"] });
    void queryClient.invalidateQueries({ queryKey: ["countries"] });
  };

  const upsert = useMutation({
    mutationFn: async () => {
      let paymentMethods: unknown;
      try {
        paymentMethods = JSON.parse(paymentMethodsJson);
      } catch {
        throw new Error("Payment methods must be valid JSON.");
      }
      if (!Array.isArray(paymentMethods)) throw new Error("Payment methods must be a JSON array.");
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
          is_active: isActive,
          local_hub_name: hubName,
          local_hub_address: hubAddress,
          local_support_whatsapp: supportContact,
          payment_methods: paymentMethods as { [key: string]: unknown }[],
        },
      });
      if (error) throw new Error("Could not save the country rule.");
    },
    onSuccess: () => {
      setErrorMessage("");
      refreshMarketData();
      setSelectedCountry(""); setCountryCode(""); setCountryName(""); setBaseFee(""); setPerKgFee("");
      setIsEditing(false);
      setCustomsRate("0"); setHubName(""); setHubAddress(""); setSupportContact("");
      setPaymentMethodsJson('[{"code":"BANK_TRANSFER","label":"Bank transfer","instructions":""}]');
    },
    onError: (error) => setErrorMessage(error.message),
  });

  const readiness = useMutation({
    mutationFn: async ({ code, ready }: { code: string; ready: boolean }) => {
      const { error } = await apiClient.PUT("/admin/settings/shipping-rules/{country_code}/readiness", {
        params: { path: { country_code: code } },
        body: { ready, verification_reference: ready ? verificationReference : null },
      });
      if (error) throw new Error("Market review failed. Check that all required product tariffs and corridor details are configured.");
    },
    onSuccess: () => { setErrorMessage(""); setVerificationReference(""); refreshMarketData(); },
    onError: (error) => setErrorMessage(error.message),
  });

  const saveTariff = useMutation({
    mutationFn: async () => {
      const { error } = await apiClient.PUT("/admin/settings/tariff-rules", {
        body: {
          country_code: tariffCountry,
          hs_code: hsCode,
          duty_rate_pct: dutyRate,
          import_vat_rate_pct: vatRate,
          other_levy_rate_pct: levyRate,
          source_reference: tariffSource,
          valid_from: validFrom,
          valid_until: validUntil || null,
        },
      });
      if (error) throw new Error("Could not save tariff. Check the country, HS code, rates, and source reference.");
    },
    onSuccess: () => {
      setErrorMessage(""); setHsCode(""); setTariffSource(""); setLevyRate("0");
      void queryClient.invalidateQueries({ queryKey: ["tariff-rules", tariffCountry] });
      void queryClient.invalidateQueries({ queryKey: ["shipping-rules"] });
    },
    onError: (error) => setErrorMessage(error.message),
  });

  const remove = useMutation({
    mutationFn: async (code: string) => {
      const { error } = await apiClient.DELETE("/admin/settings/shipping-rules/{country_code}", { params: { path: { country_code: code } } });
      if (error) throw new Error("Could not delete the country rule.");
    },
    onSuccess: refreshMarketData,
    onError: (error) => setErrorMessage(error.message),
  });

  const editRule = (rule: ShippingRule) => {
    setIsEditing(true);
    setCountryCode(rule.country_code); setCountryName(rule.country_name); setCurrencyCode(rule.currency_code);
    setCurrencySymbol(rule.currency_symbol); setDecimalPlaces(rule.decimal_places);
    setDefaultLocale(rule.default_locale === "fr" || rule.default_locale === "vi" ? rule.default_locale : "en");
    setFxSpreadPct(String(rule.fx_spread_pct)); setBaseFee(String(rule.base_fee_usd)); setPerKgFee(String(rule.per_kg_fee_usd));
    setCustomsRate(String(rule.customs_rate_pct)); setMinDays(rule.estimated_days_min); setMaxDays(rule.estimated_days_max);
    setIsActive(rule.is_active); setHubName(rule.local_hub_name ?? ""); setHubAddress(rule.local_hub_address ?? "");
    setSupportContact(rule.local_support_whatsapp ?? ""); setPaymentMethodsJson(JSON.stringify(rule.payment_methods, null, 2));
    setTariffCountry(rule.country_code); setErrorMessage("");
  };

  if (isLoading) return <div className="page"><LocalizedText>{"Loading..."}</LocalizedText></div>;

  return (
    <div className="page">
      <h1>Shipping &amp; Country Corridor Rules</h1>
      {errorMessage && <p role="alert" className="form-error">{errorMessage}</p>}
      <p>Only destinations marked ready are offered at checkout. Saving corridor or tariff data resets the approval until it is reviewed again.</p>
      <div className="table-scroll">
        <table className="page-table">
          <thead><tr><th>Country</th><th>Currency</th><th>Base fee</th><th>Per kg</th><th>Days</th><th>Market gate</th><th>Actions</th></tr></thead>
          <tbody>{rules?.map((r) => (
            <tr key={r.country_code}>
              <td><span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}><CountryFlagSvg code={r.country_code} width={18} height={12} />{r.country_name} ({r.country_code})</span></td>
              <td>{r.currency_code} ({r.currency_symbol})</td><td>${r.base_fee_usd}</td><td>${r.per_kg_fee_usd}</td>
              <td>{r.estimated_days_min}-{r.estimated_days_max}</td>
              <td>{r.is_market_ready ? `Ready · ${r.market_verification_reference ?? ""}` : "Not approved"}</td>
              <td style={{ display: "flex", gap: ".5rem", flexWrap: "wrap" }}>
                <button type="button" onClick={() => editRule(r)}>Edit</button>
                {r.is_market_ready
                  ? <button type="button" className="danger" onClick={() => readiness.mutate({ code: r.country_code, ready: false })}>Revoke</button>
                  : <button type="button" onClick={() => { setTariffCountry(r.country_code); setSelectedCountry(r.country_code); }}>Review</button>}
                <button type="button" className="danger" onClick={() => remove.mutate(r.country_code)}>Delete</button>
              </td>
            </tr>
          ))}</tbody>
        </table>
      </div>

      <h2>{countryCode ? `Edit ${countryCode} corridor` : "Add country corridor"}</h2>
      <form onSubmit={(e) => { e.preventDefault(); upsert.mutate(); }} className="auth-form">
        <label>Country code<input required maxLength={2} disabled={isEditing} value={countryCode} onChange={(e) => setCountryCode(e.target.value.toUpperCase())} /></label>
        <label>Country name<input required value={countryName} onChange={(e) => setCountryName(e.target.value)} /></label>
        <label>Currency code<input required maxLength={3} value={currencyCode} onChange={(e) => setCurrencyCode(e.target.value.toUpperCase())} /></label>
        <label>Currency symbol<input required maxLength={12} value={currencySymbol} onChange={(e) => setCurrencySymbol(e.target.value)} /></label>
        <label>Decimals<input type="number" min={0} max={2} value={decimalPlaces} onChange={(e) => setDecimalPlaces(Number(e.target.value))} /></label>
        <label>Default language<select value={defaultLocale} onChange={(e) => setDefaultLocale(e.target.value as "en" | "fr" | "vi")}><option value="en">EN</option><option value="fr">FR</option><option value="vi">VI</option></select></label>
        <label>FX spread %<input type="number" step="0.01" value={fxSpreadPct} onChange={(e) => setFxSpreadPct(e.target.value)} /></label>
        <label>Base fee (USD)<input required type="number" step="0.01" value={baseFee} onChange={(e) => setBaseFee(e.target.value)} /></label>
        <label>Per kg fee (USD)<input required type="number" step="0.01" value={perKgFee} onChange={(e) => setPerKgFee(e.target.value)} /></label>
        <label>Fallback customs rate %<input type="number" step="0.01" value={customsRate} onChange={(e) => setCustomsRate(e.target.value)} /></label>
        <label>Estimated min days<input type="number" min={1} value={minDays} onChange={(e) => setMinDays(Number(e.target.value))} /></label>
        <label>Estimated max days<input type="number" min={minDays} value={maxDays} onChange={(e) => setMaxDays(Number(e.target.value))} /></label>
        <label><input type="checkbox" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} /> Corridor enabled</label>
        <label>Local hub name<input required value={hubName} onChange={(e) => setHubName(e.target.value)} /></label>
        <label>Local hub address<input value={hubAddress} onChange={(e) => setHubAddress(e.target.value)} /></label>
        <label>Local support WhatsApp<input value={supportContact} onChange={(e) => setSupportContact(e.target.value)} /></label>
        <label>Payment methods JSON (each method needs customer instructions)<textarea rows={7} value={paymentMethodsJson} onChange={(e) => setPaymentMethodsJson(e.target.value)} /></label>
        <button type="submit" disabled={upsert.isPending}>Save corridor (resets approval)</button>
        {countryCode && <button type="button" onClick={() => { setIsEditing(false); setCountryCode(""); setCountryName(""); setBaseFee(""); setPerKgFee(""); setHubName(""); setHubAddress(""); setSupportContact(""); }}>Clear form</button>}
      </form>

      <h2>Customs tariff rules</h2>
      <label>Destination<select value={tariffCountry} onChange={(e) => setTariffCountry(e.target.value)}>{rules?.map((r) => <option key={r.country_code} value={r.country_code}>{r.country_name} ({r.country_code})</option>)}</select></label>
      <p>Use a broker or official customs source. Rates are estimates until verified for the specific product classification.</p>
      {tariffsLoading ? <p>Loading tariffs...</p> : <div className="table-scroll"><table className="page-table"><thead><tr><th>HS code</th><th>Duty</th><th>Import VAT</th><th>Other levy</th><th>Validity</th><th>Source</th></tr></thead><tbody>
        {tariffs?.map((t) => <tr key={t.id}><td>{t.hs_code}</td><td>{t.duty_rate_pct}%</td><td>{t.import_vat_rate_pct}%</td><td>{t.other_levy_rate_pct}%</td><td>{t.valid_from} – {t.valid_until ?? "open"}</td><td>{t.source_reference}</td></tr>)}
      </tbody></table></div>}
      <form onSubmit={(e) => { e.preventDefault(); saveTariff.mutate(); }} className="auth-form">
        <label>HS code<input required minLength={4} maxLength={24} value={hsCode} onChange={(e) => setHsCode(e.target.value)} /></label>
        <label>Duty %<input required type="number" min={0} max={100} step="0.01" value={dutyRate} onChange={(e) => setDutyRate(e.target.value)} /></label>
        <label>Import VAT %<input required type="number" min={0} max={100} step="0.01" value={vatRate} onChange={(e) => setVatRate(e.target.value)} /></label>
        <label>Other levy %<input required type="number" min={0} max={100} step="0.01" value={levyRate} onChange={(e) => setLevyRate(e.target.value)} /></label>
        <label>Source reference<input required minLength={6} value={tariffSource} onChange={(e) => setTariffSource(e.target.value)} /></label>
        <label>Valid from<input required type="date" value={validFrom} onChange={(e) => setValidFrom(e.target.value)} /></label>
        <label>Valid until<input type="date" value={validUntil} onChange={(e) => setValidUntil(e.target.value)} /></label>
        <button type="submit" disabled={saveTariff.isPending}>Save sourced tariff (resets approval)</button>
      </form>

      <h2>Market approval</h2>
      <label>Selected country<select value={selectedCountry} onChange={(e) => setSelectedCountry(e.target.value)}><option value="">Choose a country</option>{rules?.map((r) => <option key={r.country_code} value={r.country_code}>{r.country_name} ({r.country_code})</option>)}</select></label>
      <label>Evidence / approval reference<input value={verificationReference} onChange={(e) => setVerificationReference(e.target.value)} placeholder="Link, ticket, or review reference" /></label>
      <button type="button" disabled={!selectedCountry || verificationReference.trim().length < 6 || readiness.isPending} onClick={() => readiness.mutate({ code: selectedCountry, ready: true })}>Approve market for checkout</button>
    </div>
  );
}
