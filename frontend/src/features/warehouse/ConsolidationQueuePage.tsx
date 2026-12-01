import { useState } from "react";
import { Link } from "react-router";
import { CountryFlagSvg } from "../../components/CountryFlagSvg";
import { useLocale } from "../../lib/i18n/useLocale";
import {
  getErrorDetail,
  useAddPackageToConsolidation,
  useConsolidations,
  useCreateConsolidation,
  usePackages,
} from "./hooks";

export function ConsolidationQueuePage() {
  const { countries, activeCountry } = useLocale();
  const { data: packagesPage, isLoading } = usePackages({ status: "READY_FOR_CONSOLIDATION", page: 1 });
  const { data: openConsolidations } = useConsolidations({ status: "OPEN", page: 1 });
  const createConsolidation = useCreateConsolidation();

  const [selectedOverride, setSelectedOverride] = useState("");
  const [newCorridor, setNewCorridor] = useState(activeCountry.country_code);
  const [scanCode, setScanCode] = useState("");
  const [scanError, setScanError] = useState<string | null>(null);

  const selectedConsolidationId =
    selectedOverride ||
    createConsolidation.data?.id ||
    openConsolidations?.consolidations[0]?.id ||
    "";

  const addPackage = useAddPackageToConsolidation(selectedConsolidationId);

  function handleBarcodeScan(e: React.FormEvent) {
    e.preventDefault();
    setScanError(null);
    const cleaned = scanCode.trim().toLowerCase();
    if (!cleaned || !selectedConsolidationId) return;
    const match = packagesPage?.packages.find(
      (p) => p.tracking_number.toLowerCase() === cleaned || p.package_code.toLowerCase() === cleaned,
    );
    if (!match) {
      setScanError(`No READY FOR CONSOLIDATION package matches "${scanCode.trim()}".`);
      return;
    }
    addPackage.mutate(match.id, { onSuccess: () => setScanCode("") });
  }

  return (
    <div className="page">
      <h1>Consolidation Queue</h1>
      <p className="muted">Packages that have passed QC and are ready to be grouped by destination country corridor.</p>

      <div className="filter-bar">
        <select value={selectedConsolidationId} onChange={(e) => setSelectedOverride(e.target.value)}>
          <option value="">Select a consolidation...</option>
          {openConsolidations?.consolidations.map((c) => (
            <option key={c.id} value={c.id}>
              {c.consolidation_code} [{c.destination_country_code}] ({c.package_count} packages)
            </option>
          ))}
        </select>
        <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
          <CountryFlagSvg code={newCorridor} width={18} height={12} />
          <select aria-label="New batch corridor" value={newCorridor} onChange={(e) => setNewCorridor(e.target.value)}>
            {countries.map((c) => (
              <option key={c.country_code} value={c.country_code}>
                VN → {c.country_name}
              </option>
            ))}
          </select>
        </span>
        <button
          type="button"
          disabled={createConsolidation.isPending}
          onClick={() => createConsolidation.mutate({ destinationCountryCode: newCorridor })}
        >
          {createConsolidation.isPending ? "Creating..." : "New Consolidation"}
        </button>
        {selectedConsolidationId && <Link to={`/warehouse/consolidations/${selectedConsolidationId}`}>View selected →</Link>}
      </div>

      <form className="link-row" style={{ marginBottom: "1rem" }} onSubmit={handleBarcodeScan}>
        <input
          placeholder="Scan barcode (VNKE-... or PKG-...)"
          value={scanCode}
          onChange={(e) => setScanCode(e.target.value)}
        />
        <button type="submit" disabled={!selectedConsolidationId || !scanCode.trim() || addPackage.isPending}>
          Scan &amp; Batch
        </button>
      </form>
      {scanError && <p className="error">{scanError}</p>}
      {addPackage.isError && <p className="error">{getErrorDetail(addPackage.error) ?? "Could not add package."}</p>}

      {isLoading ? <p>Loading...</p> : (
        <div className="table-scroll">
          <table className="page-table">
            <thead><tr><th>Package</th><th>Tracking #</th><th>Weight</th><th></th></tr></thead>
            <tbody>
              {packagesPage?.packages.map((p) => (
                <tr key={p.id}>
                  <td><Link to={`/warehouse/packages/${p.id}`}>{p.package_code}</Link></td>
                  <td><code>{p.tracking_number}</code></td>
                  <td>{p.weight_grams != null ? `${p.weight_grams} g` : "-"}</td>
                  <td>
                    <button
                      type="button"
                      disabled={!selectedConsolidationId || addPackage.isPending}
                      onClick={() => addPackage.mutate(p.id)}
                    >
                      Add to Consolidation
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {packagesPage?.packages.length === 0 && <p>No packages waiting for consolidation.</p>}
    </div>
  );
}
