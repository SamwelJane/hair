import { Link } from "react-router";
import { useSupplierDashboard } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function SupplierDashboardPage() {
  const { data, isLoading } = useSupplierDashboard();

  if (isLoading) return <div className="page"><LocalizedText>{"Loading supplier dashboard..."}</LocalizedText></div>;
  if (!data) return <div className="page">Supplier profile unavailable.</div>;

  return (
    <div className="page">
      <h1>Supplier Dashboard</h1>

      <div className="callout" style={{ marginBottom: "1.5rem" }}>
        <strong style={{ display: "block" }}>Warehouse Drop-off Hub: {data.warehouse_dropoff_name}</strong>
        <p className="muted" style={{ margin: "0.25rem 0 0" }}>
          Address: {data.warehouse_dropoff_address}
        </p>
        <p className="muted" style={{ margin: "0.25rem 0 0", fontSize: "0.85rem" }}>
          Always mark every sealed parcel with its <strong>VNKE tracking code</strong> before dropping off at Cherubim Express.
        </p>
      </div>

      <h2>Production Pipeline</h2>
      <div className="product-grid">
        <KpiCard label="New / Awaiting Ack" value={data.pending_orders} />
        <KpiCard label="In Production" value={data.in_production_orders} />
        <KpiCard label="Ready for Drop-off" value={data.ready_orders} />
        <KpiCard label="Declined Orders" value={data.declined_orders} />
      </div>

      <h2 style={{ marginTop: "1.5rem" }}>Performance &amp; Payouts</h2>
      <div className="product-grid">
        <KpiCard label="Total Payout Earned" value={`$${data.total_payout_usd}`} />
        <KpiCard
          label="On-Time Fulfillment"
          value={data.on_time_rate_pct != null ? `${data.on_time_rate_pct.toFixed(1)}%` : "N/A"}
        />
        <KpiCard
          label="Avg Processing Lead Time"
          value={data.avg_processing_days != null ? `${data.avg_processing_days.toFixed(1)}d` : "N/A"}
        />
        <KpiCard label="Active Promotions" value={data.active_promotions} />
      </div>

      <div className="link-row" style={{ marginTop: "1.5rem" }}>
        <Link className="button-link" to="/supplier/orders">Manage Orders →</Link>
        <Link to="/supplier/products/new">Add New Hair Listing →</Link>
        <Link to="/supplier/promotions">Request Placement →</Link>
      </div>
    </div>
  );
}

function KpiCard({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="product-card">
      <div style={{ padding: "1rem" }}>
        <p className="muted">{label}</p>
        <p className="total">{value}</p>
      </div>
    </div>
  );
}
