import {
  downloadAnalyticsExport,
  useCustomsSummary,
  useFinanceSummary,
  useLogisticsSummary,
  useOperationsSummary,
  useRevenueSummary,
  useSupplierPerformanceSummary,
} from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function AdminAnalyticsPage() {
  const revenue = useRevenueSummary();
  const operations = useOperationsSummary();
  const finance = useFinanceSummary();
  const logistics = useLogisticsSummary();
  const customs = useCustomsSummary();
  const supplierPerformance = useSupplierPerformanceSummary();

  return (
    <div className="page">
      <h1><LocalizedText>{"Analytics"}</LocalizedText></h1>

      <div className="callout">
        <div className="link-row" style={{ justifyContent: "space-between" }}>
          <h2><LocalizedText>{"Revenue"}</LocalizedText></h2>
          <div className="link-row">
            <button type="button" onClick={() => void downloadAnalyticsExport("revenue")}><LocalizedText>{"Export by country"}</LocalizedText></button>
            <button type="button" onClick={() => void downloadAnalyticsExport("products")}><LocalizedText>{"Export by product"}</LocalizedText></button>
          </div>
        </div>
        {revenue.data && (
          <>
            <p><LocalizedText>{"Total revenue: $"}</LocalizedText>{revenue.data.total_revenue_usd} <LocalizedText>{"· Gross margin: $"}</LocalizedText>{revenue.data.gross_margin_usd} <LocalizedText>{"· Net margin: $"}</LocalizedText>{revenue.data.net_margin_usd}</p>
            <h3><LocalizedText>{"By country"}</LocalizedText></h3>
            <ul className="order-item-list">
              {revenue.data.revenue_by_country.map((r) => <li key={r.country}><span>{r.country}</span><span>${r.revenue_usd}</span></li>)}
            </ul>
            <h3><LocalizedText>{"By product"}</LocalizedText></h3>
            <ul className="order-item-list">
              {revenue.data.revenue_by_product.map((r) => <li key={r.product_name}><span>{r.product_name}</span><span>${r.revenue_usd}</span></li>)}
            </ul>
          </>
        )}
      </div>

      <div className="callout">
        <div className="link-row" style={{ justifyContent: "space-between" }}>
          <h2><LocalizedText>{"Operations"}</LocalizedText></h2>
          <button type="button" onClick={() => void downloadAnalyticsExport("operations")}><LocalizedText>{"Export order volume"}</LocalizedText></button>
        </div>
        {operations.data && (
          <>
            <p><LocalizedText>{"Repeat customer rate:"}</LocalizedText> {operations.data.repeat_customer_rate_pct}<LocalizedText>{"% · Avg supplier processing:"}</LocalizedText> {operations.data.avg_supplier_processing_days ?? "-"} <LocalizedText>{"days · Shipments in transit:"}</LocalizedText> {operations.data.shipments_in_transit}</p>
            <h3><LocalizedText>{"Best sellers"}</LocalizedText></h3>
            <ul className="order-item-list">
              {operations.data.best_selling_products.map((p) => <li key={p.product_name}><span>{p.product_name}</span><span>{p.units_sold} <LocalizedText>{"units"}</LocalizedText></span></li>)}
            </ul>
          </>
        )}
      </div>

      <div className="callout">
        <div className="link-row" style={{ justifyContent: "space-between" }}>
          <h2><LocalizedText>{"Finance"}</LocalizedText></h2>
          <button type="button" onClick={() => void downloadAnalyticsExport("finance")}><LocalizedText>{"Export summary"}</LocalizedText></button>
        </div>
        {finance.data && (
          <p>
            <LocalizedText>{"Total shipments:"}</LocalizedText> {finance.data.total_shipments} <LocalizedText>{"· Avg profit/shipment: $"}</LocalizedText>{finance.data.avg_profit_per_shipment_usd ?? "-"} ·
            Estimated outstanding supplier payments: ${finance.data.estimated_outstanding_supplier_payments_usd}
          </p>
        )}
      </div>

      <div className="callout">
        <div className="link-row" style={{ justifyContent: "space-between" }}>
          <h2><LocalizedText>{"Logistics"}</LocalizedText></h2>
          <button type="button" onClick={() => void downloadAnalyticsExport("logistics")}><LocalizedText>{"Export package status"}</LocalizedText></button>
        </div>
        {logistics.data && (
          <>
            <p>
              <LocalizedText>{"Avg warehouse-to-delivery-ready:"}</LocalizedText> {logistics.data.avg_warehouse_to_delivery_ready_days ?? "-"} days ·
              Avg transit time: {logistics.data.avg_transit_days ?? "-"} days ·
              Open exceptions: {logistics.data.open_exceptions_count}
            </p>
            <h3><LocalizedText>{"Packages by status"}</LocalizedText></h3>
            <ul className="order-item-list">
              {logistics.data.packages_by_status.map((s) => (
                <li key={s.status}><span>{s.status.replaceAll("_", " ")}</span><span>{s.count}</span></li>
              ))}
            </ul>
            <h3><LocalizedText>{"Consolidations by status"}</LocalizedText></h3>
            <ul className="order-item-list">
              {logistics.data.consolidations_by_status.map((s) => (
                <li key={s.status}><span>{s.status.replaceAll("_", " ")}</span><span>{s.count}</span></li>
              ))}
            </ul>
          </>
        )}
      </div>

      <div className="callout">
        <div className="link-row" style={{ justifyContent: "space-between" }}>
          <h2><LocalizedText>{"Customs"}</LocalizedText></h2>
          <button type="button" onClick={() => void downloadAnalyticsExport("customs")}><LocalizedText>{"Export summary"}</LocalizedText></button>
        </div>
        {customs.data && (
          <>
            <p>
              <LocalizedText>{"Total duty collected: $"}</LocalizedText>{customs.data.total_duty_usd} <LocalizedText>{"· Total VAT collected: $"}</LocalizedText>{customs.data.total_vat_usd} ·
              Queries raised: {customs.data.queries_raised_count} ({customs.data.query_rate_pct}% of declarations)
            </p>
            <ul className="order-item-list">
              {customs.data.declarations_by_status.map((s) => (
                <li key={s.status}><span>{s.status.replaceAll("_", " ")}</span><span>{s.count}</span></li>
              ))}
            </ul>
          </>
        )}
      </div>

      <div className="callout">
        <div className="link-row" style={{ justifyContent: "space-between" }}>
          <h2><LocalizedText>{"Supplier Performance"}</LocalizedText></h2>
          <button type="button" onClick={() => void downloadAnalyticsExport("suppliers")}><LocalizedText>{"Export summary"}</LocalizedText></button>
        </div>
        {supplierPerformance.data && (
          <ul className="order-item-list">
            {supplierPerformance.data.suppliers.map((s) => (
              <li key={s.supplier_name}>
                <span>{s.supplier_name}</span>
                <span>{s.total_orders} orders · avg {s.avg_processing_days ?? "-"} <LocalizedText>{"days"}</LocalizedText></span>
              </li>
            ))}
          </ul>
        )}
      </div>

      <p className="muted">
        <button type="button" className="link-button" onClick={() => void downloadAnalyticsExport("monthly")}><LocalizedText>{"Download this month's order report"}</LocalizedText></button>
      </p>
    </div>
  );
}
