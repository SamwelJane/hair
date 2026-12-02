import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "../../../lib/apiClient";
import { LocalizedText } from "../../../lib/i18n/LocalizedText";

export function AdminPricingSettingsPage() {
  const queryClient = useQueryClient();
  const { data, isLoading } = useQuery({
    queryKey: ["pricing-settings"],
    queryFn: async () => {
      const { data, error } = await apiClient.GET("/admin/settings/pricing", {});
      if (error) throw error;
      return data;
    },
  });

  const [commissionOverride, setCommissionOverride] = useState<string | null>(null);
  const [shippingOverride, setShippingOverride] = useState<string | null>(null);
  const [packagingOverride, setPackagingOverride] = useState<string | null>(null);
  const [kesAdjustmentOverride, setKesAdjustmentOverride] = useState<string | null>(null);

  const commission = commissionOverride ?? data?.commission_pct ?? "";
  const shippingPerKg = shippingOverride ?? data?.shipping_per_kg_usd ?? "";
  const packaging = packagingOverride ?? data?.packaging_fee_usd ?? "";
  const kesAdjustment = kesAdjustmentOverride ?? data?.kes_adjustment ?? "";

  const update = useMutation({
    mutationFn: async () => {
      const { error } = await apiClient.PUT("/admin/settings/pricing", {
        body: {
          commission_pct: commission,
          shipping_per_kg_usd: shippingPerKg,
          packaging_fee_usd: packaging,
          kes_adjustment: kesAdjustment,
        },
      });
      if (error) throw error;
    },
    onSuccess: () => {
      setCommissionOverride(null);
      setShippingOverride(null);
      setPackagingOverride(null);
      setKesAdjustmentOverride(null);
      void queryClient.invalidateQueries({ queryKey: ["pricing-settings"] });
    },
  });

  if (isLoading) return <div className="page"><LocalizedText>{"Loading..."}</LocalizedText></div>;

  return (
    <div className="page narrow">
      <h1>Pricing Settings</h1>
      <p className="muted">
        Global default commission, protective packaging fee, KES spread buffer, and fallback air-freight rate when a country shipping rule leaves per-kg fee at 0.
      </p>
      <form onSubmit={(e) => { e.preventDefault(); update.mutate(); }} className="auth-form">
        <label>Default Platform Commission %
          <input required type="number" step="0.01" value={commission} onChange={(e) => setCommissionOverride(e.target.value)} />
        </label>
        <label>Default Shipping per kg (USD, used when country rule per-kg is 0)
          <input required type="number" step="0.01" value={shippingPerKg} onChange={(e) => setShippingOverride(e.target.value)} />
        </label>
        <label>Packaging Fee per Order (USD)
          <input required type="number" step="0.01" value={packaging} onChange={(e) => setPackagingOverride(e.target.value)} />
        </label>
        <label>Live FX Spread Buffer (KES added to open FX rate)
          <input required type="number" step="0.01" value={kesAdjustment} onChange={(e) => setKesAdjustmentOverride(e.target.value)} />
        </label>
        {update.isSuccess && <p className="success">Pricing settings updated.</p>}
        <button type="submit" disabled={update.isPending}><LocalizedText>{"Save"}</LocalizedText></button>
      </form>
    </div>
  );
}
