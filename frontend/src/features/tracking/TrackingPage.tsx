import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate, useParams } from "react-router";
import { CountryFlagSvg } from "../../components/CountryFlagSvg";
import { apiClient } from "../../lib/apiClient";
import { useLocale } from "../../lib/i18n/useLocale";

function resolveStageIndex(status: string): number {
  switch (status) {
    case "PENDING_PAYMENT":
      return 0;
    case "PAID":
      return 1;
    case "SENT_TO_SUPPLIER":
    case "SUPPLIER_PROCESSING":
    case "READY_FOR_PICKUP":
    case "EXPECTED":
      return 2;
    case "RECEIVED":
    case "RECEIVED_AT_OFFICE":
    case "READY_FOR_CONSOLIDATION":
    case "CONSOLIDATED":
      return 3;
    case "IN_TRANSIT":
    case "SHIPPED_INTERNATIONALLY":
    case "AT_CUSTOMS_KENYA":
      return 4;
    case "READY_FOR_DELIVERY":
    case "DELIVERED":
      return 5;
    default:
      return 0;
  }
}

export function TrackingPage() {
  const { trackingNumber } = useParams<{ trackingNumber: string }>();
  const navigate = useNavigate();
  const { dict, countries, activeCountry, fmt } = useLocale();
  const [searchCode, setSearchCode] = useState(trackingNumber ?? "");

  const prefixMatch = trackingNumber?.match(/^VN([A-Z]{2})-/i);
  const trackingCountry =
    (prefixMatch
      ? countries.find((c) => c.country_code === prefixMatch[1].toUpperCase())
      : undefined) ?? activeCountry;

  const stages = [
    { key: "ORDERED", label: "Order Placed" },
    { key: "PAID", label: "Payment Confirmed" },
    { key: "PRODUCTION", label: "Vietnam Production" },
    { key: "WAREHOUSE", label: "Vietnam Warehouse QC" },
    { key: "TRANSIT", label: `Air Freight to ${trackingCountry.country_name}` },
    { key: "DEST", label: `${trackingCountry.country_name} Customs & Pickup` },
  ];

  const { data: tracking, isLoading, isError } = useQuery({
    queryKey: ["tracking", trackingNumber],
    enabled: !!trackingNumber,
    queryFn: async () => {
      const { data, error } = await apiClient.GET("/track/{tracking_number}", {
        params: { path: { tracking_number: trackingNumber! } },
      });
      if (error) throw error;
      return data;
    },
  });

  function handleLookup(e: React.FormEvent) {
    e.preventDefault();
    const cleaned = searchCode.trim();
    if (!cleaned) return;
    navigate(`/track/${encodeURIComponent(cleaned)}`);
  }

  const currentStage = tracking ? resolveStageIndex(tracking.status) : -1;

  return (
    <div className="page">
      <h1 style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
        <CountryFlagSvg code={trackingCountry.flag_code} width={26} height={18} />
        <span>{fmt(dict.tracking.title, { country: trackingCountry.country_name })}</span>
      </h1>
      <form className="link-row" style={{ marginBottom: "1.5rem" }} onSubmit={handleLookup}>
        <input
          placeholder={fmt(dict.tracking.placeholder, { cc: activeCountry.country_code })}
          value={searchCode}
          onChange={(e) => setSearchCode(e.target.value)}
        />
        <button type="submit" disabled={!searchCode.trim()}>{dict.tracking.searchBtn}</button>
      </form>

      {!trackingNumber && (
        <div className="callout">
          <p className="muted">Enter your tracking number from your confirmation email or WhatsApp update above.</p>
        </div>
      )}

      {trackingNumber && isLoading && <p>Loading shipment status...</p>}
      {trackingNumber && isError && (
        <p className="error">We couldn&apos;t find a shipment with tracking number <strong>{trackingNumber}</strong>.</p>
      )}

      {tracking && (
        <>
          <div className="callout">
            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.75rem", alignItems: "center" }}>
              <div>
                <h2 style={{ margin: 0 }}>{tracking.tracking_number}</h2>
                {tracking.delivery_estimate && (
                  <p className="muted" style={{ margin: "0.25rem 0 0" }}>
                    Estimated total transit: {tracking.delivery_estimate.min_days}–{tracking.delivery_estimate.max_days} days from dispatch
                  </p>
                )}
              </div>
              <span className="badge">{tracking.status.replaceAll("_", " ")}</span>
            </div>

            {tracking.status === "CANCELLED" || tracking.status === "EXCEPTION" ? (
              <p className="error" style={{ marginTop: "0.75rem" }}>
                {tracking.status === "CANCELLED"
                  ? "This order was cancelled."
                  : `An operational review is underway on this parcel. Our ${trackingCountry.country_name} support team will update you shortly.`}
              </p>
            ) : (
              <div className="stepper" aria-label="Shipment progress">
                {stages.map((stage, idx) => {
                  const isDone = idx < currentStage || tracking.status === "DELIVERED";
                  const isActive = idx === currentStage && tracking.status !== "DELIVERED";
                  return (
                    <div
                      key={stage.key}
                      className={`stepper__step${isDone ? " stepper__step--done" : isActive ? " stepper__step--active" : ""}`}
                    >
                      <div>{isDone ? "✓ " : isActive ? "● " : ""}{stage.label}</div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {tracking.packages.length > 0 && (
            <section style={{ marginTop: "1.25rem" }}>
              <h2>Packages ({tracking.packages.length})</h2>
              <ul className="order-item-list">
                {tracking.packages.map((p) => (
                  <li key={p.package_code}>
                    <span>{p.package_code}</span>
                    <span className="badge">{p.status.replaceAll("_", " ")}</span>
                  </li>
                ))}
              </ul>
            </section>
          )}

          <section style={{ marginTop: "1.25rem" }}>
            <h2>Timeline</h2>
            <ol className="milestone-list">
              {tracking.events.map((e) => (
                <li key={e.id}>
                  <p className="milestone-label">{e.label}</p>
                  <p className="muted">
                    {new Date(e.occurred_at).toLocaleString()} {e.location ? `· ${e.location}` : ""}
                  </p>
                </li>
              ))}
              {tracking.events.length === 0 && <li>No updates recorded yet.</li>}
            </ol>
          </section>
        </>
      )}
    </div>
  );
}
