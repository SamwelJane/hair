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
  useWarehouseLocations,
} from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function ConsolidationQueuePage() {
  const { countries, activeCountry } = useLocale();
  const { data: packagesPage, isLoading } = usePackages({ status: "READY_FOR_CONSOLIDATION", page: 1 });
  const { data: hubPackagesPage } = usePackages({ status: "AT_TRANSIT_HUB", page: 1 });
  const { data: locations } = useWarehouseLocations();
  const { data: openConsolidations } = useConsolidations({ status: "OPEN", page: 1 });
  const createConsolidation = useCreateConsolidation();

  const [selectedOverride, setSelectedOverride] = useState("");
  const [newCorridor, setNewCorridor] = useState(activeCountry.country_code);
  const [originWarehouseId, setOriginWarehouseId] = useState("");
  const [destinationWarehouseId, setDestinationWarehouseId] = useState("");
  const [handlingMode, setHandlingMode] = useState<"TRANSIT" | "IMPORT_REEXPORT">("TRANSIT");
  const [scanCode, setScanCode] = useState("");
  const [scanError, setScanError] = useState<string | null>(null);

  const selectedConsolidationId =
    selectedOverride ||
    createConsolidation.data?.id ||
    openConsolidations?.consolidations[0]?.id ||
    "";

  const addPackage = useAddPackageToConsolidation(selectedConsolidationId);
  const availablePackages = [...(packagesPage?.packages ?? []), ...(hubPackagesPage?.packages ?? [])];
  const selectedOriginId = originWarehouseId || locations?.find((w) => w.country === "VN")?.id || "";
  const destinationLocations = locations?.filter((w) => w.country === newCorridor) ?? [];

  function handleBarcodeScan(e: React.FormEvent) {
    e.preventDefault();
    setScanError(null);
    const cleaned = scanCode.trim().toLowerCase();
    if (!cleaned || !selectedConsolidationId) return;
    const match = availablePackages.find(
      (p) => p.tracking_number.toLowerCase() === cleaned || p.package_code.toLowerCase() === cleaned,
    );
    if (!match) {
      setScanError(`No READY FOR CONSOLIDATION package matches "${scanCode.trim()}".`);
      return;
    }
    addPackage.mutate({ packageId: match.id, handlingMode }, { onSuccess: () => setScanCode("") });
  }

  return (
    <div className="page">
      <h1><LocalizedText>{"Consolidation Queue"}</LocalizedText></h1>
      <p className="muted">Group parcels by the next shipment leg. A leg can include parcels with different final destinations.</p>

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
                {locations?.find((w) => w.id === selectedOriginId)?.country ?? "VN"} → {c.country_name}
              </option>
            ))}
          </select>
        </span>
        <select aria-label="Leg origin hub" value={selectedOriginId} onChange={(e) => setOriginWarehouseId(e.target.value)}>
          <option value="">Choose origin hub...</option>
          {locations?.map((w) => <option key={w.id} value={w.id}>{w.name} ({w.country})</option>)}
        </select>
        <select aria-label="Destination hub" value={destinationWarehouseId} onChange={(e) => setDestinationWarehouseId(e.target.value)}>
          <option value="">Destination country hub</option>
          {destinationLocations.map((w) => <option key={w.id} value={w.id}>{w.name}{w.city ? ` · ${w.city}` : ""}</option>)}
        </select>
        <button
          type="button"
          disabled={createConsolidation.isPending || !selectedOriginId}
          onClick={() => createConsolidation.mutate({ originWarehouseId: selectedOriginId, destinationWarehouseId: destinationWarehouseId || undefined, destinationCountryCode: newCorridor })}
        >
          {createConsolidation.isPending ? "Creating..." : "New Consolidation"}
        </button>
        {selectedConsolidationId && <Link to={`/warehouse/consolidations/${selectedConsolidationId}`}>View selected →</Link>}
      </div>

      <label className="link-row" style={{ margin: "0.75rem 0" }}>
        <span>Intermediate stop handling</span>
        <select value={handlingMode} onChange={(e) => setHandlingMode(e.target.value as "TRANSIT" | "IMPORT_REEXPORT")}>
          <option value="TRANSIT">Transit / cross-dock</option>
          <option value="IMPORT_REEXPORT">Import and re-export clearance</option>
        </select>
      </label>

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

      {isLoading ? <p><LocalizedText>{"Loading..."}</LocalizedText></p> : (
        <div className="table-scroll">
          <table className="page-table">
            <thead><tr><th><LocalizedText>{"Package"}</LocalizedText></th><th><LocalizedText>{"Tracking #"}</LocalizedText></th><th><LocalizedText>{"Weight"}</LocalizedText></th><th></th></tr></thead>
            <tbody>
              {availablePackages.map((p) => (
                <tr key={p.id}>
                  <td><Link to={`/warehouse/packages/${p.id}`}>{p.package_code}</Link></td>
                  <td><code>{p.tracking_number}</code></td>
                  <td>{p.weight_grams != null ? `${p.weight_grams} g` : "-"}</td>
                  <td>
                    <button
                      type="button"
                      disabled={!selectedConsolidationId || addPackage.isPending}
                      onClick={() => addPackage.mutate({ packageId: p.id, handlingMode })}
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
      {availablePackages.length === 0 && <p>No packages waiting for consolidation.</p>}
    </div>
  );
}
