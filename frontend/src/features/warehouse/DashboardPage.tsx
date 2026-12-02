import { Link } from "react-router";
import { useWarehouseDashboard } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function WarehouseDashboardPage() {
  const { data: kpis, isLoading } = useWarehouseDashboard();

  if (isLoading) return <div className="page"><LocalizedText>{"Loading..."}</LocalizedText></div>;

  return (
    <div className="page">
      <h1>Logistics Operations Dashboard</h1>

      <h2>Needs Action</h2>
      <div className="product-grid">
        <Tile label="Pending QC" value={kpis?.pending_qc} to="/warehouse/packages?status=RECEIVED" />
        <Tile label="Pending Weighing" value={kpis?.pending_weighing} to="/warehouse/packages?status=RECEIVED" />
        <Tile label="Pending Labeling" value={kpis?.pending_labeling} to="/warehouse/packages" />
        <Tile label="Exceptions" value={kpis?.exceptions} to="/warehouse/exceptions" />
      </div>

      <h2 style={{ marginTop: "1.5rem" }}>In Progress</h2>
      <div className="product-grid">
        <Tile label="Ready for Consolidation" value={kpis?.ready_for_consolidation} to="/warehouse/consolidation-queue" />
        <Tile label="Active Consolidations" value={kpis?.active_consolidations} to="/warehouse/consolidations" />
        <Tile label="Consolidated" value={kpis?.consolidated} to="/warehouse/packages?status=CONSOLIDATED" />
      </div>

      <h2 style={{ marginTop: "1.5rem" }}>Completed &amp; Alerts</h2>
      <div className="product-grid">
        <Tile label="Received Today" value={kpis?.received_today} to="/warehouse/packages" />
        <Tile label="Damaged Packages" value={kpis?.damaged} to="/warehouse/exceptions" />
      </div>

      <p style={{ marginTop: "1.5rem" }} className="link-row">
        <Link className="button-link" to="/warehouse/receive">Receive a Package →</Link>
        <Link to="/warehouse/consolidation-queue">Consolidation Queue →</Link>
        <Link to="/warehouse/exceptions">Exceptions Queue →</Link>
        <Link to="/warehouse/customs">Kenya Customs Queue →</Link>
      </p>
    </div>
  );
}

function Tile({ label, value, to }: { label: string; value: number | undefined; to: string }) {
  return (
    <Link to={to} className="product-card" style={{ textDecoration: "none", color: "inherit" }}>
      <div style={{ padding: "1rem" }}>
        <p className="muted">{label}</p>
        <p className="total">{value ?? 0}</p>
      </div>
    </Link>
  );
}
