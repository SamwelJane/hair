import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useLocation, useParams } from "react-router";
import { apiClient } from "../../lib/apiClient";
import { tokenStore } from "../../lib/auth/tokenStore";
import { useLocale } from "../../lib/i18n/useLocale";
import { useOrder } from "../orders/hooks";
import { EquityBankPaymentCard } from "./EquityBankPaymentCard";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

interface ConfirmationState {
  paymentInstructions?: Record<string, unknown>;
  guestAccessToken?: string | null;
}

export function ConfirmationPage() {
  const { orderNumber } = useParams<{ orderNumber: string }>();
  const location = useLocation();
  const queryClient = useQueryClient();
  const { dict, countries, activeCountry, formatLocal, fmt } = useLocale();
  const state = (location.state ?? {}) as ConfirmationState;
  const guestToken = state.guestAccessToken ?? undefined;
  const { data: order } = useOrder(orderNumber, guestToken);

  const orderCountry =
    countries.find((c) => c.country_code === order?.shipping_country) ?? activeCountry;

  const [reference, setReference] = useState("");
  const [proofFile, setProofFile] = useState<File | null>(null);
  const [proofFeedback, setProofFeedback] = useState<string | null>(null);

  const { data: paymentStatus } = useQuery({
    queryKey: ["payment-status", orderNumber, guestToken],
    enabled: !!orderNumber,
    queryFn: async () => {
      const { data, error } = await apiClient.GET("/orders/{order_number}/payment-status", {
        params: {
          path: { order_number: orderNumber! },
          query: guestToken ? { guest_token: guestToken } : undefined,
        },
      });
      if (error) throw error;
      return data;
    },
    refetchInterval: (query) => {
      const ps = query.state.data?.payment_status;
      return ps === "PENDING" || ps === "INITIATED" ? 5000 : false;
    },
  });

  const proofMutation = useMutation({
    mutationFn: async () => {
      const formData = new FormData();
      if (reference.trim()) formData.append("reference", reference.trim());
      if (proofFile) formData.append("file", proofFile);
      const token = tokenStore.getState().accessToken;
      const qs = guestToken ? `?guest_token=${encodeURIComponent(guestToken)}` : "";
      const res = await fetch(`${tokenStore.apiBaseUrl}/orders/${orderNumber}/payment-proof${qs}`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: formData,
      });
      if (!res.ok) {
        const body = await res.json().catch(() => null);
        throw new Error(body?.detail ?? "Could not upload payment proof.");
      }
      return res.json();
    },
    onSuccess: () => {
      setReference("");
      setProofFile(null);
      setProofFeedback("Payment proof submitted! Our finance team will confirm shortly.");
      void queryClient.invalidateQueries({ queryKey: ["payment-status", orderNumber, guestToken] });
      void queryClient.invalidateQueries({ queryKey: ["order", orderNumber, guestToken] });
    },
  });

  const isManualPayment =
    state.paymentInstructions?.bankDetails != null ||
    state.paymentInstructions?.mobileMoneyRails != null ||
    paymentStatus?.provider === "BANK_TRANSFER" ||
    paymentStatus?.provider === "MOBILE_MONEY";
  const isBankTransfer =
    state.paymentInstructions?.bankDetails != null || paymentStatus?.provider === "BANK_TRANSFER";
  const amountKes =
    (state.paymentInstructions?.amountKes as number | string | undefined) ??
    paymentStatus?.amount_kes ??
    order?.total_amount_kes ??
    undefined;

  const livePayStatus = paymentStatus?.payment_status;

  return (
    <div className="page confirmation-page">
      <div className="confirmation-page__hero">
        <span className="confirmation-page__tick" aria-hidden="true" style={{ display: "inline-flex", justifyContent: "center", alignItems: "center", width: "48px", height: "48px", borderRadius: "50%", background: "#e8f5e9", color: "#2e7d32", margin: "0 auto 1rem" }}>
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>
        </span>
        <h1>{dict.confirmation.title}</h1>
        <p className="confirmation-page__sub">
          {dict.confirmation.orderNumber}: <strong>{orderNumber}</strong>
          {order?.tracking_number && (
            <> · {dict.confirmation.trackingNumber}: <Link to={`/track/${order.tracking_number}`}>{order.tracking_number}</Link></>
          )}
        </p>
      </div>

      {/* Live Payment Status Banner */}
      {paymentStatus && (
        <div className="callout" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem" }}>
          <div>
            <strong>Live Payment Status: </strong>
            <span className="badge">{livePayStatus ?? "PENDING"}</span>
            {paymentStatus.provider && <span className="muted"> ({paymentStatus.provider.replaceAll("_", " ")})</span>}
            {paymentStatus.provider_ref && <p className="muted" style={{ margin: "0.25rem 0 0" }}>Reference: {paymentStatus.provider_ref}</p>}
          </div>
          {livePayStatus === "SUCCESS" && (
            <span className="spec-badge spec-badge--rts">Confirmed &amp; Dispatched to Supplier</span>
          )}
          {(livePayStatus === "PENDING" || livePayStatus === "INITIATED") && (
            <span className="muted" style={{ fontSize: "0.85rem" }}>Checking automatically every 5s…</span>
          )}
        </div>
      )}

      {/* Bank transfer or Mobile Money instructions + reference/proof upload */}
      {isManualPayment && orderNumber && (
        <section className="confirmation-page__payment">
          {isBankTransfer && amountKes != null && (
            <EquityBankPaymentCard
              orderNumber={orderNumber}
              amountKes={amountKes}
              amountUsd={order?.total_amount_usd}
            />
          )}
          {!isBankTransfer && (
            <div className="callout">
              <h3>Mobile Money Payment ({orderCountry.country_name})</h3>
              <p>
                Pay <strong>{order?.total_amount_usd ? formatLocal(order.total_amount_usd, order.total_amount_local) : `${state.paymentInstructions?.amountLocal ?? ""} ${orderCountry.currency_code}`}</strong>
                {state.paymentInstructions?.providerRef ? ` · Reference: ${String(state.paymentInstructions.providerRef)}` : ""}
              </p>
            </div>
          )}
          {livePayStatus !== "SUCCESS" && (
            <div className="callout" style={{ marginTop: "1rem" }}>
              <h3>{dict.confirmation.uploadProofTitle}</h3>
              <p className="muted">{fmt(dict.confirmation.uploadProofHint, { country: orderCountry.country_name })}</p>
              <form
                className="checkout-form"
                onSubmit={(e) => {
                  e.preventDefault();
                  setProofFeedback(null);
                  proofMutation.mutate();
                }}
              >
                <label>
                  Transaction / Reference Number (e.g. SLK84GH92X)
                  <input
                    placeholder="Enter M-Pesa / Bank reference"
                    value={reference}
                    onChange={(e) => setReference(e.target.value)}
                  />
                </label>
                <label>
                  Receipt Screenshot (Optional)
                  <input type="file" accept="image/*" onChange={(e) => setProofFile(e.target.files?.[0] ?? null)} />
                </label>
                <button type="submit" disabled={proofMutation.isPending || (!reference.trim() && !proofFile)}>
                  {proofMutation.isPending ? "Submitting..." : "Submit Payment Proof"}
                </button>
              </form>
              {proofMutation.isError && (
                <p className="error">{proofMutation.error instanceof Error ? proofMutation.error.message : "Upload failed."}</p>
              )}
              {proofFeedback && <p className="success">{proofFeedback}</p>}
              {paymentStatus?.proof_of_payment_url && (
                <p style={{ marginTop: "0.5rem" }}>
                  <a href={paymentStatus.proof_of_payment_url} target="_blank" rel="noreferrer">View uploaded receipt ↗</a>
                </p>
              )}
            </div>
          )}
        </section>
      )}

      {/* M-Pesa STK push message */}
      {typeof state.paymentInstructions?.message === "string" && !isBankTransfer && (
        <div className="callout callout--info">
          <p>{state.paymentInstructions.message}</p>
        </div>
      )}

      {/* Payment error */}
      {typeof state.paymentInstructions?.error === "string" && (
        <div className="callout callout--error">
          <p>{state.paymentInstructions.error}</p>
        </div>
      )}

      {/* Order summary */}
      {order && (
        <div className="confirmation-page__summary card">
          <h2><LocalizedText>{"Order Summary"}</LocalizedText></h2>
          <div className="summary-row"><span><LocalizedText>{"Order Status"}</LocalizedText></span><strong>{order.status.replace(/_/g, " ")}</strong></div>
          <div className="summary-row"><span><LocalizedText>{"Subtotal"}</LocalizedText></span><span>${order.subtotal_usd}</span></div>
          <div className="summary-row"><span><LocalizedText>{"Packaging"}</LocalizedText></span><span>${order.packaging_fee_usd}</span></div>
          <div className="summary-row"><span><LocalizedText>{"Shipping"}</LocalizedText></span><span>${order.shipping_fee_usd}</span></div>
          <div className="summary-row"><span><LocalizedText>{"Handling"}</LocalizedText></span><span>${order.handling_fee_usd}</span></div>
          <div className="summary-row"><span><LocalizedText>{"Customs Est."}</LocalizedText></span><span>${order.customs_estimate_usd}</span></div>
          <div className="summary-row summary-row--total">
            <span><LocalizedText>{"Total"}</LocalizedText></span>
            <span>
              <strong>${order.total_amount_usd}</strong>
              <span className="summary-kes">
                {" "}
                / {formatLocal(order.total_amount_usd, order.total_amount_local)}
              </span>
            </span>
          </div>
        </div>
      )}

      {guestToken && (
        <div className="callout callout--info">
          <p>
            A confirmation email has been sent. Create an account with your email to manage
            all your orders, or bookmark this page and your tracking number.
          </p>
        </div>
      )}

      <div className="confirmation-page__next-steps card">
        <h2><LocalizedText>{"What happens next?"}</LocalizedText></h2>
        <ol>
          <li>We verify payment for your {orderCountry.country_name} corridor</li>
          <li>Your order is dispatched to our Vietnam factory for quality sourcing</li>
          <li>Inspected, weighed, and sealed at Cherubim Express Vietnam hub</li>
          <li>Air-freighted and cleared through {orderCountry.country_name} customs with live updates</li>
          <li>Ready for collection or delivery via {orderCountry.local_hub_name}</li>
        </ol>
        <p>Reply to our WhatsApp messages with <strong>{orderNumber}</strong> for instant updates.</p>
      </div>

      <div className="confirmation-page__actions">
        {order?.tracking_number && (
          <Link to={`/track/${order.tracking_number}`} className="btn btn--primary">{dict.confirmation.trackBtn}</Link>
        )}
        <Link to="/account/orders" className="btn btn--outline"><LocalizedText>{"View My Orders"}</LocalizedText></Link>
        <Link to="/products" className="btn btn--outline"><LocalizedText>{"Continue Shopping"}</LocalizedText></Link>
      </div>
    </div>
  );
}
