import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CountryFlagSvg } from "../../components/CountryFlagSvg";
import { apiClient } from "../../lib/apiClient";
import { useLocale } from "../../lib/i18n/useLocale";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function CountryPaymentsPage() {
  const { dict } = useLocale();
  const queryClient = useQueryClient();

  const { data: payments, isLoading } = useQuery({
    queryKey: ["warehouse-payments"],
    queryFn: async () => {
      const { data, error } = await apiClient.GET("/warehouse/payments", {});
      if (error) throw error;
      return data;
    },
  });

  const confirmMutation = useMutation({
    mutationFn: async (paymentId: string) => {
      const { error } = await apiClient.POST("/warehouse/payments/{payment_id}/confirm", {
        params: { path: { payment_id: paymentId } },
      });
      if (error) throw error;
    },
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["warehouse-payments"] }),
  });

  const rejectMutation = useMutation({
    mutationFn: async (paymentId: string) => {
      const { error } = await apiClient.POST("/warehouse/payments/{payment_id}/reject", {
        params: { path: { payment_id: paymentId } },
      });
      if (error) throw error;
    },
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["warehouse-payments"] }),
  });

  if (isLoading) return <div className="page"><LocalizedText>{"Loading..."}</LocalizedText></div>;

  return (
    <div className="page">
      <h1>{dict.portal.countryPayments}</h1>
      <p className="muted">Verify mobile money and bank transfer receipts submitted for your country corridor.</p>

      {!payments || payments.length === 0 ? (
        <div className="callout">No pending manual payments right now.</div>
      ) : (
        <div className="table-scroll">
          <table className="page-table">
            <thead>
              <tr>
                <th><LocalizedText>{"Country"}</LocalizedText></th>
                <th><LocalizedText>{"Order"}</LocalizedText></th>
                <th><LocalizedText>{"Customer"}</LocalizedText></th>
                <th>Provider</th>
                <th><LocalizedText>{"Amount"}</LocalizedText></th>
                <th>Reference / Proof</th>
                <th><LocalizedText>{"Actions"}</LocalizedText></th>
              </tr>
            </thead>
            <tbody>
              {payments.map((p) => (
                <tr key={p.id}>
                  <td>
                    <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
                      <CountryFlagSvg code={p.shipping_country} width={18} height={12} />
                      <span>{p.shipping_country}</span>
                    </span>
                  </td>
                  <td><strong>{p.order_number}</strong></td>
                  <td>{p.customer_email}</td>
                  <td><span className="badge">{p.provider.replaceAll("_", " ")}</span></td>
                  <td>
                    {p.amount_local ? `${p.amount_local} ${p.currency_code}` : `KES ${p.amount_kes}`}
                  </td>
                  <td>
                    {p.provider_ref ?? "—"}
                    {p.proof_of_payment_url && (
                      <> · <a href={p.proof_of_payment_url} target="_blank" rel="noreferrer">Receipt ↗</a></>
                    )}
                  </td>
                  <td style={{ display: "flex", gap: "0.4rem" }}>
                    <button
                      type="button"
                      disabled={confirmMutation.isPending}
                      onClick={() => confirmMutation.mutate(p.id)}
                    >
                      <LocalizedText>{"Confirm"}</LocalizedText></button>
                    <button
                      type="button"
                      className="danger"
                      disabled={rejectMutation.isPending}
                      onClick={() => rejectMutation.mutate(p.id)}
                    >
                      <LocalizedText>{"Reject"}</LocalizedText></button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
