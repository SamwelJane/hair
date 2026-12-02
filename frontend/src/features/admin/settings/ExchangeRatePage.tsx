import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "../../../lib/apiClient";
import { LocalizedText } from "../../../lib/i18n/LocalizedText";

const CURRENCIES = ["KES", "XAF", "XOF", "GHS", "GNF", "ZAR", "CDF", "USD"] as const;

export function AdminExchangeRatePage() {
  const queryClient = useQueryClient();
  const [targetCurrency, setTargetCurrency] = useState<string>("KES");
  const { data, isLoading } = useQuery({
    queryKey: ["exchange-rate", targetCurrency],
    queryFn: async () => {
      const { data, error } = await apiClient.GET("/admin/settings/exchange-rate", {
        params: { query: { target_currency: targetCurrency } },
      });
      if (error) throw error;
      return data;
    },
  });
  const { data: allRates } = useQuery({
    queryKey: ["exchange-rates"],
    queryFn: async () => {
      const { data: listData, error } = await apiClient.GET("/admin/settings/exchange-rates", {});
      if (error) throw error;
      return listData;
    },
  });

  const [rateOverride, setRateOverride] = useState<string | null>(null);
  const rate = rateOverride ?? data?.rate ?? "";

  const update = useMutation({
    mutationFn: async () => {
      const { error } = await apiClient.PUT("/admin/settings/exchange-rate", {
        body: { rate, target_currency: targetCurrency },
      });
      if (error) throw error;
    },
    onSuccess: () => {
      setRateOverride(null);
      void queryClient.invalidateQueries({ queryKey: ["exchange-rate", targetCurrency] });
      void queryClient.invalidateQueries({ queryKey: ["exchange-rates"] });
      void queryClient.invalidateQueries({ queryKey: ["countries"] });
    },
  });

  if (isLoading) return <div className="page"><LocalizedText>{"Loading..."}</LocalizedText></div>;

  return (
    <div className="page narrow">
      <h1>Exchange Rates</h1>
      {allRates && allRates.length > 0 && (
        <div className="table-scroll" style={{ marginBottom: "1rem" }}>
          <table className="page-table">
            <thead><tr><th>Pair</th><th>Anchor Rate</th><th>Updated By</th></tr></thead>
            <tbody>
              {allRates.map((r) => (
                <tr key={r.target_currency}>
                  <td><strong><LocalizedText>{"USD →"}</LocalizedText> {r.target_currency}</strong></td>
                  <td>{r.rate}</td>
                  <td>{r.updated_by_name}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {data && <p className="muted">Last updated by {data.updated_by_name} on {new Date(data.updated_at).toLocaleString()}</p>}
      <form onSubmit={(e) => { e.preventDefault(); update.mutate(); }} className="auth-form">
        <label>
          Target Currency
          <select
            value={targetCurrency}
            onChange={(e) => {
              setTargetCurrency(e.target.value);
              setRateOverride(null);
            }}
          >
            {CURRENCIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </label>
        <label>
          <LocalizedText>{"USD →"}</LocalizedText> {targetCurrency} fallback / anchor rate
          <input required type="number" step="0.0001" value={rate} onChange={(e) => setRateOverride(e.target.value)} />
        </label>
        {update.isSuccess && <p className="success">Exchange rate saved.</p>}
        <button type="submit" disabled={update.isPending}><LocalizedText>{"Save"}</LocalizedText></button>
      </form>
    </div>
  );
}
