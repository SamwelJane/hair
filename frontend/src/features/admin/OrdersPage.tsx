import { useState } from "react";
import { Link } from "react-router";
import { useAdminOrders } from "./hooks";
import { useLocale } from "../../lib/i18n/useLocale";

export function AdminOrdersPage() {
  const { t, statusLabel } = useLocale();
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const { data, isLoading } = useAdminOrders({ q: q || undefined, status: status || undefined, page });

  return (
    <div className="page">
      <h1>{t("Orders")}</h1>
      <div className="filter-bar">
        <input placeholder={t("Search by order # or email")} value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
        <select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
          <option value="">{t("All statuses")}</option>
          {["PENDING_PAYMENT", "PAID", "SENT_TO_SUPPLIER", "SUPPLIER_PROCESSING", "READY_FOR_PICKUP", "RECEIVED_AT_OFFICE", "SHIPPED_INTERNATIONALLY", "IN_TRANSIT", "DELIVERED", "CANCELLED"].map((s) => (
            <option key={s} value={s}>{statusLabel(s)}</option>
          ))}
        </select>
      </div>

      {isLoading ? <p>{t("Loading...")}</p> : (
        <div className="table-scroll">
          <table className="page-table">
            <thead><tr><th>{t("Order #")}</th><th>{t("Customer")}</th><th>{t("Supplier(s)")}</th><th>{t("Status")}</th><th>{t("Total")}</th></tr></thead>
            <tbody>
              {data?.orders.map((o) => (
                <tr key={o.id}>
                  <td><Link to={`/admin/orders/${o.id}`}>{o.order_number}</Link></td>
                  <td>{o.customer_email}</td>
                  <td>{o.supplier_names.join(", ")}</td>
                  <td><span className="badge">{statusLabel(o.status)}</span></td>
                  <td>${o.total_amount_usd}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {data && data.total > data.page_size && (
        <div className="pagination">
          <button type="button" disabled={page === 1} onClick={() => setPage((p) => p - 1)}>{t("Previous")}</button>
          <span>{t("Page")} {page}</span>
          <button type="button" disabled={page * data.page_size >= data.total} onClick={() => setPage((p) => p + 1)}>{t("Next")}</button>
        </div>
      )}
    </div>
  );
}
