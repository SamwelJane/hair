import { useState } from "react";
import { Link } from "react-router";
import { CountryFlagSvg } from "../../components/CountryFlagSvg";
import { useConsolidations } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

const STATUSES = ["OPEN", "READY_FOR_EXPORT", "DEPARTED", "IN_TRANSIT", "ARRIVED", "CLOSED"];

export function ConsolidationsListPage() {
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const { data, isLoading } = useConsolidations({ status: status || undefined, page });

  return (
    <div className="page">
      <h1><LocalizedText>{"Consolidations"}</LocalizedText></h1>
      <div className="filter-bar">
        <select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
          <option value=""><LocalizedText>{"All statuses"}</LocalizedText></option>
          {STATUSES.map((s) => <option key={s} value={s}>{s.replaceAll("_", " ")}</option>)}
        </select>
      </div>

      {isLoading ? <p><LocalizedText>{"Loading..."}</LocalizedText></p> : (
        <div className="table-scroll">
          <table className="page-table">
            <thead><tr><th>Corridor</th><th><LocalizedText>{"Code"}</LocalizedText></th><th><LocalizedText>{"Status"}</LocalizedText></th><th><LocalizedText>{"Packages"}</LocalizedText></th><th><LocalizedText>{"Weight"}</LocalizedText></th><th><LocalizedText>{"Volume"}</LocalizedText></th></tr></thead>
            <tbody>
              {data?.consolidations.map((c) => (
                <tr key={c.id}>
                  <td>
                    <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
                      <CountryFlagSvg code={c.origin_country_code} width={18} height={12} />
                      <span>{c.origin_country_code} → {c.destination_country_code}</span>
                    </span>
                  </td>
                  <td><Link to={`/warehouse/consolidations/${c.id}`}>{c.consolidation_code}</Link></td>
                  <td><span className="badge">{c.status.replaceAll("_", " ")}</span></td>
                  <td>{c.package_count}</td>
                  <td>{c.total_weight_grams} g</td>
                  <td>{c.total_volume_cbm} m³</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data?.consolidations.length === 0 && <p>No consolidations found.</p>}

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
