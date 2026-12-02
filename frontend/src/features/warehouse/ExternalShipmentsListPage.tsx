import { useState } from "react";
import { Link } from "react-router";
import { useExternalShipments } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function ExternalShipmentsListPage() {
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const { data, isLoading } = useExternalShipments({ q: q || undefined, page });

  return (
    <div className="page">
      <h1><LocalizedText>{"External Shipments"}</LocalizedText></h1>
      <div className="filter-bar">
        <input
          placeholder="Search by tracking number or phone"
          value={q}
          onChange={(e) => { setQ(e.target.value); setPage(1); }}
        />
        <Link to="/warehouse/external-shipments/new"><button type="button"><LocalizedText>{"New External Shipment"}</LocalizedText></button></Link>
      </div>

      {isLoading ? <p><LocalizedText>{"Loading..."}</LocalizedText></p> : (
        <div className="table-scroll">
          <table className="page-table">
            <thead><tr><th><LocalizedText>{"Tracking #"}</LocalizedText></th><th><LocalizedText>{"Customer"}</LocalizedText></th><th><LocalizedText>{"Phone"}</LocalizedText></th><th><LocalizedText>{"Status"}</LocalizedText></th></tr></thead>
            <tbody>
              {data?.external_shipments.map((s) => (
                <tr key={s.id}>
                  <td><Link to={`/warehouse/external-shipments/${s.id}`}>{s.tracking_number}</Link></td>
                  <td>{s.customer_name}</td>
                  <td>{s.customer_phone}</td>
                  <td><span className="badge">{s.status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data?.external_shipments.length === 0 && <p>No external shipments found.</p>}

      {data && data.total > data.page_size && (
        <div className="pagination">
          <button type="button" disabled={page === 1} onClick={() => setPage((p) => p - 1)}><LocalizedText>{"Previous"}</LocalizedText></button>
          <span><LocalizedText>{"Page"}</LocalizedText> {page}</span>
          <button type="button" disabled={page * data.page_size >= data.total} onClick={() => setPage((p) => p + 1)}><LocalizedText>{"Next"}</LocalizedText></button>
        </div>
      )}
    </div>
  );
}
