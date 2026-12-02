import { useState } from "react";
import { Link } from "react-router";
import { usePackages } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

const STATUSES = [
  "EXPECTED",
  "RECEIVED",
  "READY_FOR_CONSOLIDATION",
  "CONSOLIDATED",
  "IN_TRANSIT",
  "AT_TRANSIT_HUB",
  "AWAITING_CUSTOMS",
  "AT_CUSTOMS_KENYA",
  "READY_FOR_DELIVERY",
  "DELIVERED",
  "EXCEPTION",
];

export function PackageRegistryPage() {
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const { data, isLoading } = usePackages({ q: q || undefined, status: status || undefined, page });

  return (
    <div className="page">
      <h1><LocalizedText>{"Package Registry"}</LocalizedText></h1>
      <div className="filter-bar">
        <input
          placeholder="Search by package code or tracking #"
          value={q}
          onChange={(e) => { setQ(e.target.value); setPage(1); }}
        />
        <select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
          <option value=""><LocalizedText>{"All statuses"}</LocalizedText></option>
          {STATUSES.map((s) => <option key={s} value={s}>{s.replaceAll("_", " ")}</option>)}
        </select>
      </div>

      {isLoading ? <p><LocalizedText>{"Loading..."}</LocalizedText></p> : (
        <div className="table-scroll">
          <table className="page-table">
            <thead>
              <tr><th><LocalizedText>{"Package"}</LocalizedText></th><th><LocalizedText>{"Tracking #"}</LocalizedText></th><th><LocalizedText>{"Status"}</LocalizedText></th><th>QC</th><th><LocalizedText>{"Weight"}</LocalizedText></th><th><LocalizedText>{"Volume"}</LocalizedText></th></tr>
            </thead>
            <tbody>
              {data?.packages.map((p) => (
                <tr key={p.id}>
                  <td><Link to={`/warehouse/packages/${p.id}`}>{p.package_code}</Link></td>
                  <td><code>{p.tracking_number}</code></td>
                  <td><span className="badge">{p.status.replaceAll("_", " ")}</span></td>
                  <td>{p.qc_status}</td>
                  <td>{p.weight_grams != null ? `${p.weight_grams} g` : "-"}</td>
                  <td>{p.volume_cbm != null ? `${p.volume_cbm} m³` : "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data?.packages.length === 0 && <p>No packages found.</p>}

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
