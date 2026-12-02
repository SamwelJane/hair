import { useState } from "react";
import { useParams } from "react-router";
import { useQueryClient } from "@tanstack/react-query";
import { Code39BarcodeSvg } from "../../components/QrCodeSvg";
import { tokenStore } from "../../lib/auth/tokenStore";
import {
  getErrorDetail,
  useDeliverPackage,
  usePackage,
  usePrintLabel,
  useQCPackage,
  useReprintLabel,
  useWeighPackage,
} from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function PackageDetailPage() {
  const { packageId } = useParams<{ packageId: string }>();
  const { data: pkg, isLoading } = usePackage(packageId);
  const queryClient = useQueryClient();

  const qc = useQCPackage(packageId!);
  const [qcStatus, setQcStatus] = useState<"PENDING" | "PASSED" | "FAILED">("PASSED");
  const [qcCondition, setQcCondition] = useState<"" | "GOOD" | "DAMAGED">("");
  const [qcNotes, setQcNotes] = useState("");

  const weigh = useWeighPackage(packageId!);
  const [weightGrams, setWeightGrams] = useState("");
  const [lengthCm, setLengthCm] = useState("");
  const [widthCm, setWidthCm] = useState("");
  const [heightCm, setHeightCm] = useState("");

  const printLabel = usePrintLabel(packageId!);
  const reprintLabel = useReprintLabel(packageId!);
  const deliverPackage = useDeliverPackage(packageId!);

  const [recipientName, setRecipientName] = useState("");
  const [deliveryMethod, setDeliveryMethod] = useState("Nairobi Office Pickup");
  const [deliveryNotes, setDeliveryNotes] = useState("");

  const [photoFile, setPhotoFile] = useState<File | null>(null);
  const [photoError, setPhotoError] = useState<string | null>(null);
  const [uploadingPhoto, setUploadingPhoto] = useState(false);

  if (isLoading) return <div className="page"><LocalizedText>{"Loading..."}</LocalizedText></div>;
  if (!pkg) return <div className="page">Package not found.</div>;

  async function uploadPhoto(e: React.FormEvent) {
    e.preventDefault();
    if (!photoFile) return;
    setUploadingPhoto(true);
    setPhotoError(null);
    try {
      const formData = new FormData();
      formData.append("file", photoFile);
      const token = tokenStore.getState().accessToken;
      const resp = await fetch(`${tokenStore.apiBaseUrl}/warehouse/packages/${packageId}/photos`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: formData,
      });
      if (!resp.ok) {
        const body = await resp.json().catch(() => null);
        throw new Error(body?.detail ?? "Photo upload failed.");
      }
      setPhotoFile(null);
      await queryClient.invalidateQueries({ queryKey: ["warehouse-package", packageId] });
    } catch (err) {
      setPhotoError(err instanceof Error ? err.message : "Photo upload failed.");
    } finally {
      setUploadingPhoto(false);
    }
  }

  const labelData = printLabel.data ?? reprintLabel.data;

  return (
    <div className="page">
      <h1><LocalizedText>{"Package"}</LocalizedText> {pkg.package_code}</h1>
      <p className="badge">{pkg.status.replaceAll("_", " ")}</p>
      <p><LocalizedText>{"Tracking number:"}</LocalizedText> <strong>{pkg.tracking_number}</strong></p>
      <p className="muted">
        QC: {pkg.qc_status}
        {pkg.condition ? ` · Condition: ${pkg.condition}` : ""}
        {pkg.weight_grams != null ? ` · ${pkg.weight_grams} g` : ""}
        {pkg.weight_kg != null ? ` (${pkg.weight_kg} kg)` : ""}
        {pkg.volume_cbm != null ? ` · Volume: ${pkg.volume_cbm} m³` : ""}
      </p>
      {pkg.notes && <p className="muted"><LocalizedText>{"Notes:"}</LocalizedText> {pkg.notes}</p>}

      <h2>Quality Control</h2>
      <form
        className="link-row no-print"
        onSubmit={(e) => {
          e.preventDefault();
          qc.mutate({ qcStatus, condition: qcCondition || undefined, notes: qcNotes || undefined });
        }}
      >
        <select value={qcStatus} onChange={(e) => setQcStatus(e.target.value as "PENDING" | "PASSED" | "FAILED")}>
          <option value="PASSED">Passed</option>
          <option value="FAILED">Failed</option>
          <option value="PENDING"><LocalizedText>{"Pending"}</LocalizedText></option>
        </select>
        <select value={qcCondition} onChange={(e) => setQcCondition(e.target.value as "" | "GOOD" | "DAMAGED")}>
          <option value="">Condition unchanged</option>
          <option value="GOOD">Good</option>
          <option value="DAMAGED">Damaged</option>
        </select>
        <input placeholder="QC notes" value={qcNotes} onChange={(e) => setQcNotes(e.target.value)} />
        <button type="submit" disabled={qc.isPending}>Record QC</button>
      </form>
      {qc.isError && <p className="error">{getErrorDetail(qc.error) ?? "Could not record QC."}</p>}

      <h2>Weighing &amp; Box Dimensions</h2>
      <form
        className="link-row no-print"
        onSubmit={(e) => {
          e.preventDefault();
          weigh.mutate({
            weightGrams: Number(weightGrams),
            lengthCm: lengthCm || undefined,
            widthCm: widthCm || undefined,
            heightCm: heightCm || undefined,
          });
        }}
      >
        <input type="number" required min={1} placeholder="Weight (g)" value={weightGrams} onChange={(e) => setWeightGrams(e.target.value)} />
        <input type="number" step="0.1" placeholder="L (cm)" value={lengthCm} onChange={(e) => setLengthCm(e.target.value)} />
        <input type="number" step="0.1" placeholder="W (cm)" value={widthCm} onChange={(e) => setWidthCm(e.target.value)} />
        <input type="number" step="0.1" placeholder="H (cm)" value={heightCm} onChange={(e) => setHeightCm(e.target.value)} />
        <button type="submit" disabled={weigh.isPending}>Save Weight</button>
      </form>
      {weigh.isError && <p className="error">{getErrorDetail(weigh.error) ?? "Could not save weight."}</p>}

      <h2>Photos</h2>
      <div className="link-row">
        {pkg.photo_urls?.map((url) => (
          <img key={url} src={url} alt="Package" style={{ width: 96, height: 96, objectFit: "cover", borderRadius: 6 }} />
        ))}
        {(!pkg.photo_urls || pkg.photo_urls.length === 0) && <p className="muted">No photos yet.</p>}
      </div>
      <form className="link-row no-print" onSubmit={(e) => void uploadPhoto(e)}>
        <input type="file" accept="image/*" onChange={(e) => setPhotoFile(e.target.files?.[0] ?? null)} />
        <button type="submit" disabled={!photoFile || uploadingPhoto}>{uploadingPhoto ? "Uploading..." : "Upload Photo"}</button>
      </form>
      {photoError && <p className="error">{photoError}</p>}

      <h2>Thermal Air-Freight Label</h2>
      <div className="link-row no-print">
        {!pkg.label_printed_at ? (
          <button type="button" onClick={() => printLabel.mutate()} disabled={printLabel.isPending}>
            {printLabel.isPending ? "Generating..." : "Print Label"}
          </button>
        ) : (
          <button type="button" onClick={() => reprintLabel.mutate()} disabled={reprintLabel.isPending}>
            {reprintLabel.isPending ? "Reprinting..." : `Reprint Label (${pkg.label_reprint_count} reprint${pkg.label_reprint_count === 1 ? "" : "s"} so far)`}
          </button>
        )}
        {labelData && (
          <button type="button" onClick={() => window.print()}>
            Print 100×150mm Thermal Sheet
          </button>
        )}
      </div>
      {printLabel.isError && <p className="error">{getErrorDetail(printLabel.error) ?? "Could not print label."}</p>}
      {reprintLabel.isError && <p className="error">{getErrorDetail(reprintLabel.error) ?? "Could not reprint label."}</p>}
      {labelData && <LabelPreview label={labelData} />}

      {(pkg.status === "READY_FOR_DELIVERY" || pkg.status === "DELIVERED") && (
        <section className="callout no-print" style={{ marginTop: "1.5rem" }}>
          <h2 style={{ marginTop: 0 }}>Final Delivery / Collection Handoff</h2>
          {pkg.status === "DELIVERED" ? (
            <p className="success">Package marked Delivered to customer.</p>
          ) : (
            <form
              className="link-row"
              style={{ flexWrap: "wrap" }}
              onSubmit={(e) => {
                e.preventDefault();
                deliverPackage.mutate({
                  recipientName: recipientName.trim(),
                  deliveryMethod,
                  notes: deliveryNotes.trim() || undefined,
                });
              }}
            >
              <input
                required
                placeholder="Recipient Full Name *"
                value={recipientName}
                onChange={(e) => setRecipientName(e.target.value)}
              />
              <select value={deliveryMethod} onChange={(e) => setDeliveryMethod(e.target.value)}>
                <option value="Nairobi Office Pickup">Nairobi Office Pickup</option>
                <option value="Nairobi Courier Rider">Nairobi Courier Rider</option>
                <option value="Upcountry Wells Fargo / Parcel">Upcountry Courier</option>
              </select>
              <input
                placeholder="ID / Dispatch Notes"
                value={deliveryNotes}
                onChange={(e) => setDeliveryNotes(e.target.value)}
              />
              <button type="submit" disabled={deliverPackage.isPending || !recipientName.trim()}>
                {deliverPackage.isPending ? "Completing..." : "Mark Delivered"}
              </button>
            </form>
          )}
          {deliverPackage.isError && (
            <p className="error">{getErrorDetail(deliverPackage.error) ?? "Could not mark package delivered."}</p>
          )}
        </section>
      )}
    </div>
  );
}

function LabelPreview({
  label,
}: {
  label: {
    package_code: string;
    tracking_number: string;
    masked_customer_name: string;
    destination: string;
    weight_grams: number | null;
    qr_url: string;
  };
}) {
  return (
    <div className="thermal-label" style={{ marginTop: "1rem" }}>
      <p style={{ margin: "0 0 0.25rem", fontSize: "0.95rem" }}><strong>CHERUBIM EXPRESS</strong> · VN → KE</p>
      <p style={{ margin: "0 0 0.4rem", fontSize: "0.85rem" }}>
        PKG: {label.package_code}{label.weight_grams != null ? ` · ${(label.weight_grams / 1000).toFixed(2)}kg` : ""}
      </p>
      <Code39BarcodeSvg value={label.tracking_number} height={46} />
      <p style={{ margin: "0.35rem 0", fontSize: "1rem", letterSpacing: "0.06em" }}>
        <strong>{label.tracking_number}</strong>
      </p>
      <hr style={{ border: "none", borderTop: "1px solid #000", margin: "0.4rem 0" }} />
      <p style={{ margin: "0.2rem 0", fontSize: "0.88rem" }}>CONSIGNEE (MASKED): <strong>{label.masked_customer_name}</strong></p>
      <p style={{ margin: "0.2rem 0", fontSize: "0.88rem" }}>DEST: {label.destination}</p>
      <p style={{ margin: "0.4rem 0 0", fontSize: "0.72rem", wordBreak: "break-all" }}>TRACK: {label.qr_url}</p>
    </div>
  );
}
