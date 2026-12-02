import { useState } from "react";
import { Link } from "react-router";
import { useMyOrders } from "../orders/hooks";
import { useLocale } from "../../lib/i18n/useLocale";

export function OrdersPage() {
  const { t, statusLabel } = useLocale();
  const [page, setPage] = useState(1);
  const { data, isLoading } = useMyOrders(page);

  if (isLoading) return <div className="page">{t("Loading...")}</div>;

  return (
    <div className="page narrow">
      <h1>{t("Order History")}</h1>
      <ul className="order-list">
        {data?.orders.map((o) => (
          <li key={o.order_number}>
            <Link to={`/account/orders/${o.order_number}`}>
              <span>{o.order_number}</span>
              <span className="badge">{statusLabel(o.status)}</span>
              <span>${o.total_amount_usd}</span>
            </Link>
          </li>
        ))}
        {data?.orders.length === 0 && <p>{t("No orders found.")}</p>}
      </ul>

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
