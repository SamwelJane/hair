import { useState } from "react";
import { useSupplierOrders, useUpdateSupplierOrderStatus } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

const NEXT_STATUS: Record<string, string[]> = {
  SENT: ["ACKNOWLEDGED", "DECLINED"],
  ACKNOWLEDGED: ["IN_PRODUCTION", "DECLINED"],
  IN_PRODUCTION: ["READY"],
  READY: [],
  DECLINED: [],
};

const TABS = ["ALL", "SENT", "ACKNOWLEDGED", "IN_PRODUCTION", "READY", "DECLINED"] as const;

export function SupplierOrdersPage() {
  const { data: orders, isLoading } = useSupplierOrders();
  const updateStatus = useUpdateSupplierOrderStatus();
  const [statusFilter, setStatusFilter] = useState<string>("ALL");
  const [etaDays, setEtaDays] = useState<Record<string, string>>({});
  const [declineReasons, setDeclineReasons] = useState<Record<string, string>>({});

  if (isLoading) return <div className="page"><LocalizedText>{"Loading..."}</LocalizedText></div>;

  const filteredOrders =
    statusFilter === "ALL" ? (orders ?? []) : (orders ?? []).filter((o) => o.status === statusFilter);

  const errMsg =
    updateStatus.isError && typeof updateStatus.error === "object" && updateStatus.error && "detail" in updateStatus.error
      ? String((updateStatus.error as { detail: unknown }).detail)
      : updateStatus.isError
        ? "Could not update order status."
        : null;

  return (
    <div className="page">
      <h1>Production &amp; Drop-off Orders</h1>

      <div className="tab-row">
        {TABS.map((tab) => {
          const count = tab === "ALL" ? (orders?.length ?? 0) : (orders ?? []).filter((o) => o.status === tab).length;
          return (
            <button
              key={tab}
              type="button"
              className={`pill-option${statusFilter === tab ? " pill-option--active" : ""}`}
              onClick={() => setStatusFilter(tab)}
            >
              {tab.replaceAll("_", " ")} ({count})
            </button>
          );
        })}
      </div>

      {errMsg && <p className="error">{errMsg}</p>}

      <div className="address-list">
        {filteredOrders.map((so) => {
          const next = NEXT_STATUS[so.status] ?? [];
          return (
            <div key={so.id} className="address-card">
              <div className="link-row" style={{ justifyContent: "space-between", flexWrap: "wrap" }}>
                <div>
                  <strong>{so.sub_order_number ?? so.order_number}</strong>
                  <span className="muted" style={{ marginLeft: "0.5rem" }}><LocalizedText>{"Order"}</LocalizedText> {so.order_number} · Buyer: {so.customer_name}</span>
                </div>
                <span className="badge">{so.status.replaceAll("_", " ")}</span>
              </div>

              {so.tracking_number && (
                <div className="callout" style={{ margin: "0.65rem 0", padding: "0.65rem 0.85rem" }}>
                  <strong>Drop-off Slip Tracking:</strong> <code>{so.tracking_number}</code>
                  {so.warehouse_dropoff_address && (
                    <p className="muted" style={{ margin: "0.2rem 0 0", fontSize: "0.84rem" }}>
                      Deliver sealed parcel to: {so.warehouse_dropoff_address}
                    </p>
                  )}
                </div>
              )}

              <ul className="order-item-list" style={{ margin: "0.5rem 0" }}>
                {so.items.map((item, idx) => {
                  const specs = [
                    item.length,
                    item.color,
                    item.texture,
                    item.density,
                    item.drawn_type?.replaceAll("_", " "),
                    item.wig_construction?.replaceAll("_", " "),
                    item.lace_type?.replaceAll("_", " "),
                    item.lace_size?.replaceAll("_", " "),
                    item.cap_size?.replaceAll("_", " "),
                  ].filter(Boolean);
                  return (
                    <li key={idx} style={{ alignItems: "flex-start" }}>
                      <div>
                        <strong>{item.quantity}× {item.product_name}</strong>
                        {item.variant_sku && <span className="muted"> · SKU <code>{item.variant_sku}</code></span>}
                        {specs.length > 0 && (
                          <div className="muted" style={{ fontSize: "0.84rem" }}>{specs.join(" · ")}</div>
                        )}
                        {item.wig_features && item.wig_features.length > 0 && (
                          <div className="spec-badges" style={{ margin: "0.25rem 0 0" }}>
                            {item.wig_features.map((f) => <span key={f} className="spec-badge">{f}</span>)}
                          </div>
                        )}
                      </div>
                      <span>
                        {item.unit_payout_usd != null ? `$${item.unit_payout_usd}/unit` : ""}
                      </span>
                    </li>
                  );
                })}
              </ul>

              {so.eta_days != null && <p className="muted">ETA given: {so.eta_days} day(s)</p>}
              {so.decline_reason && <p className="error">Declined: {so.decline_reason}</p>}

              <div className="link-row" style={{ flexWrap: "wrap", marginTop: "0.5rem" }}>
                {next.includes("ACKNOWLEDGED") && (
                  <>
                    <input
                      type="number"
                      min={1}
                      placeholder="ETA (days)"
                      value={etaDays[so.id] ?? ""}
                      onChange={(e) => setEtaDays((prev) => ({ ...prev, [so.id]: e.target.value }))}
                      style={{ width: "7rem" }}
                    />
                    <button
                      type="button"
                      disabled={updateStatus.isPending}
                      onClick={() =>
                        updateStatus.mutate({
                          supplierOrderId: so.id,
                          toStatus: "ACKNOWLEDGED",
                          etaDays: Number(etaDays[so.id]) || undefined,
                        })
                      }
                    >
                      Acknowledge Order
                    </button>
                  </>
                )}
                {next.includes("IN_PRODUCTION") && (
                  <button
                    type="button"
                    disabled={updateStatus.isPending}
                    onClick={() => updateStatus.mutate({ supplierOrderId: so.id, toStatus: "IN_PRODUCTION" })}
                  >
                    Start Production
                  </button>
                )}
                {next.includes("READY") && (
                  <button
                    type="button"
                    disabled={updateStatus.isPending}
                    onClick={() => updateStatus.mutate({ supplierOrderId: so.id, toStatus: "READY" })}
                  >
                    Mark Ready for Warehouse Drop-off
                  </button>
                )}
                {next.includes("DECLINED") && (
                  <>
                    <input
                      placeholder="Reason for declining"
                      value={declineReasons[so.id] ?? ""}
                      onChange={(e) => setDeclineReasons((prev) => ({ ...prev, [so.id]: e.target.value }))}
                    />
                    <button
                      type="button"
                      className="danger"
                      disabled={!declineReasons[so.id] || updateStatus.isPending}
                      onClick={() =>
                        updateStatus.mutate({
                          supplierOrderId: so.id,
                          toStatus: "DECLINED",
                          declineReason: declineReasons[so.id],
                        })
                      }
                    >
                      Decline
                    </button>
                  </>
                )}
              </div>
            </div>
          );
        })}
        {filteredOrders.length === 0 && <p className="muted">No orders match this status filter.</p>}
      </div>
    </div>
  );
}
