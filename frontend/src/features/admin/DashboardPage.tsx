import { Link } from "react-router";
import { useDashboardKpis } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function AdminDashboardPage() {
  const { data: kpis, isLoading } = useDashboardKpis();

  if (isLoading) return <div className="page"><LocalizedText>{"Loading..."}</LocalizedText></div>;

  return (
    <div className="page">
      <h1><LocalizedText>{"Admin Operations Dashboard"}</LocalizedText></h1>
      <div className="product-grid">
        <Link to="/admin/orders" className="product-card" style={{ textDecoration: "none", color: "inherit" }}>
          <div style={{ padding: "1rem" }}>
            <p className="muted"><LocalizedText>{"Pending / Active Orders"}</LocalizedText></p>
            <p className="total">{kpis?.pending_orders ?? 0}</p>
          </div>
        </Link>
        <Link to="/admin/analytics" className="product-card" style={{ textDecoration: "none", color: "inherit" }}>
          <div style={{ padding: "1rem" }}>
            <p className="muted"><LocalizedText>{"Revenue Today (USD)"}</LocalizedText></p>
            <p className="total">${kpis?.revenue_today_usd ?? "0.00"}</p>
          </div>
        </Link>
        <Link to="/admin/payments" className="product-card" style={{ textDecoration: "none", color: "inherit" }}>
          <div style={{ padding: "1rem" }}>
            <p className="muted"><LocalizedText>{"Pending Bank Transfers"}</LocalizedText></p>
            <p className="total">{kpis?.pending_bank_transfer_payments ?? 0}</p>
          </div>
        </Link>
        <Link to="/admin/products" className="product-card" style={{ textDecoration: "none", color: "inherit" }}>
          <div style={{ padding: "1rem" }}>
            <p className="muted"><LocalizedText>{"Low Stock Variants"}</LocalizedText></p>
            <p className="total">{kpis?.low_stock_variants ?? 0}</p>
          </div>
        </Link>
      </div>

      <div className="link-row" style={{ marginTop: "1.5rem", flexWrap: "wrap" }}>
        <Link className="button-link" to="/admin/payments"><LocalizedText>{"Verify Bank Transfers →"}</LocalizedText></Link>
        <Link to="/admin/exceptions"><LocalizedText>{"Resolve Exceptions Queue →"}</LocalizedText></Link>
        <Link to="/admin/promotions"><LocalizedText>{"Review Promotions →"}</LocalizedText></Link>
        <Link to="/admin/reviews"><LocalizedText>{"Moderate Reviews →"}</LocalizedText></Link>
        <Link to="/admin/returns"><LocalizedText>{"Process Returns →"}</LocalizedText></Link>
        <Link to="/admin/analytics"><LocalizedText>{"Full Revenue & Margin Analytics →"}</LocalizedText></Link>
      </div>
    </div>
  );
}
