import { Link } from "react-router";
import { useDashboardKpis } from "./hooks";

export function AdminDashboardPage() {
  const { data: kpis, isLoading } = useDashboardKpis();

  if (isLoading) return <div className="page">Loading...</div>;

  return (
    <div className="page">
      <h1>Admin Operations Dashboard</h1>
      <div className="product-grid">
        <Link to="/admin/orders" className="product-card" style={{ textDecoration: "none", color: "inherit" }}>
          <div style={{ padding: "1rem" }}>
            <p className="muted">Pending / Active Orders</p>
            <p className="total">{kpis?.pending_orders ?? 0}</p>
          </div>
        </Link>
        <Link to="/admin/analytics" className="product-card" style={{ textDecoration: "none", color: "inherit" }}>
          <div style={{ padding: "1rem" }}>
            <p className="muted">Revenue Today (USD)</p>
            <p className="total">${kpis?.revenue_today_usd ?? "0.00"}</p>
          </div>
        </Link>
        <Link to="/admin/payments" className="product-card" style={{ textDecoration: "none", color: "inherit" }}>
          <div style={{ padding: "1rem" }}>
            <p className="muted">Pending Bank Transfers</p>
            <p className="total">{kpis?.pending_bank_transfer_payments ?? 0}</p>
          </div>
        </Link>
        <Link to="/admin/products" className="product-card" style={{ textDecoration: "none", color: "inherit" }}>
          <div style={{ padding: "1rem" }}>
            <p className="muted">Low Stock Variants</p>
            <p className="total">{kpis?.low_stock_variants ?? 0}</p>
          </div>
        </Link>
      </div>

      <div className="link-row" style={{ marginTop: "1.5rem", flexWrap: "wrap" }}>
        <Link className="button-link" to="/admin/payments">Verify Bank Transfers →</Link>
        <Link to="/admin/exceptions">Resolve Exceptions Queue →</Link>
        <Link to="/admin/promotions">Review Promotions →</Link>
        <Link to="/admin/reviews">Moderate Reviews →</Link>
        <Link to="/admin/returns">Process Returns →</Link>
        <Link to="/admin/analytics">Full Revenue &amp; Margin Analytics →</Link>
      </div>
    </div>
  );
}
