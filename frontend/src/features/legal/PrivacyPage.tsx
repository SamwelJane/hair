import { useState } from "react";
import { Link } from "react-router";
import { apiClient } from "../../lib/apiClient";
import { useLocale } from "../../lib/i18n/useLocale";

export function PrivacyPage() {
  const { t } = useLocale();
  const [trackingNumber, setTrackingNumber] = useState("");
  const [contact, setContact] = useState("");
  const [verificationId, setVerificationId] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [requestMessage, setRequestMessage] = useState("");
  const [requestError, setRequestError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function startExternalErasure(event: React.FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setRequestError("");
    setRequestMessage("");
    try {
      const { data, error } = await apiClient.POST("/privacy/external-shipment-erasure/start", {
        body: { tracking_number: trackingNumber.trim(), contact: contact.trim() },
      });
      if (error || !data) throw new Error(t("Could not start verification. Try again later or contact support."));
      setVerificationId(data.verification_id);
      setRequestMessage(data.message);
    } catch (error) {
      setRequestError(error instanceof Error ? error.message : t("Could not start verification. Try again later or contact support."));
    } finally {
      setSubmitting(false);
    }
  }

  async function verifyExternalErasure(event: React.FormEvent) {
    event.preventDefault();
    if (!verificationId) return;
    setSubmitting(true);
    setRequestError("");
    setRequestMessage("");
    try {
      const { data, error } = await apiClient.POST("/privacy/external-shipment-erasure/verify", {
        body: { verification_id: verificationId, code: code.trim() },
      });
      if (error || !data) throw new Error(t("Could not verify the code. Please try again or contact support."));
      setRequestMessage(data.message);
      setVerificationId(null);
      setTrackingNumber("");
      setContact("");
      setCode("");
    } catch (error) {
      setRequestError(error instanceof Error ? error.message : t("Could not verify the code. Please try again or contact support."));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="page narrow">
      <h1>{t("Data Privacy Notice")}</h1>
      <p className="muted">
        {t("How Hiar Business collects, uses, protects, and retains personal data across Vietnam-to-Kenya orders and logistics.")}
      </p>

      <section className="callout">
        <h2>{t("1. What We Collect")}</h2>
        <div className="table-scroll">
          <table className="page-table">
            <thead>
              <tr><th>{t("Data")}</th><th>{t("Why We Collect It")}</th><th>{t("Where It Lives")}</th></tr>
            </thead>
            <tbody>
              <tr>
                <td>{t("Name, email, password (hashed)")}</td>
                <td>{t("Account creation, authentication, and order receipts")}</td>
                <td>{t("Salted bcrypt password hashes; plaintext is never stored or logged")}</td>
              </tr>
              <tr>
                <td>{t("Shipping address and phone")}</td>
                <td>{t("Delivery, WhatsApp milestone alerts, and customs clearance")}</td>
                <td>{t("Order snapshot and saved account address book")}</td>
              </tr>
              <tr>
                <td>{t("M-Pesa phone and bank transfer proofs")}</td>
                <td>{t("STK Push requests and manual bank transfer verification")}</td>
                <td>{t("Daraja transaction references and payment proof uploads")}</td>
              </tr>
              <tr>
                <td>{t("Parcel inspection photos and weight")}</td>
                <td>{t("Damage verification, condition audits, and dispute resolution")}</td>
                <td>{t("Vietnam warehouse inspection records")}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p className="muted" style={{ marginTop: "0.75rem" }}>
          {t("We never collect or store payment card numbers.")}
        </p>
      </section>

      <section className="callout">
        <h2>{t("2. Privacy by Design in Fulfilment")}</h2>
        <ul>
          <li><strong>{t("Supplier isolation:")}</strong> {t("Factories in Vietnam receive only item specs, quantities, and masked initials — never your full name, phone number, email, or delivery address.")}</li>
          <li><strong>{t("De-identified parcel labels:")}</strong> {t("Printed physical air-freight labels show only masked initials (for example, Jane D.), tracking code, and destination city.")}</li>
          <li><strong>{t("Public tracking separation:")}</strong> {t("Public tracking URLs expose logistics milestones only, never personal contact information.")}</li>
        </ul>
      </section>

      <section className="callout">
        <h2>{t("3. Retention and Your Data Rights")}</h2>
        <p>
          {t("We do not currently have a published retention schedule. Order, payment, customs, and audit records may need to be kept to complete transactions, resolve disputes, and meet applicable obligations. Retention periods are being reviewed for the markets we serve.")}
        </p>
        <p>{t("Signed-in customers can export their account, order, and review data, deactivate their account, or submit an erasure request for admin review.")} <Link to="/account">{t("Manage your data in My Account")}</Link></p>
        <h3>{t("Request erasure for a parcel without an account")}</h3>
        <p>{t("Enter the parcel tracking number and the same phone number or email that was recorded when the parcel was received. If they match, we will send a one-time verification code. A privacy administrator reviews the request before any data is removed. A parcel in transit may need its essential delivery details until delivery or cancellation.")}</p>
        {!verificationId ? (
          <form className="auth-form" onSubmit={(event) => void startExternalErasure(event)}>
            <label>{t("Parcel tracking number")}
              <input required minLength={3} maxLength={64} value={trackingNumber} onChange={(event) => setTrackingNumber(event.target.value)} />
            </label>
            <label>{t("Phone number or email on the parcel")}
              <input required minLength={3} maxLength={254} autoComplete="email" value={contact} onChange={(event) => setContact(event.target.value)} />
            </label>
            <button type="submit" disabled={submitting}>{submitting ? t("Sending code...") : t("Send verification code")}</button>
          </form>
        ) : (
          <form className="auth-form" onSubmit={(event) => void verifyExternalErasure(event)}>
            <label>{t("Eight-digit verification code")}
              <input required inputMode="numeric" pattern="[0-9]{8}" minLength={8} maxLength={8} autoComplete="one-time-code" value={code} onChange={(event) => setCode(event.target.value.replace(/\D/g, "").slice(0, 8))} />
            </label>
            <button type="submit" disabled={submitting || code.length !== 8}>{submitting ? t("Checking code...") : t("Verify and submit request")}</button>
            <button type="button" className="btn btn--outline" disabled={submitting} onClick={() => { setVerificationId(null); setCode(""); setRequestMessage(""); }}>{t("Start over")}</button>
          </form>
        )}
        {requestMessage && <p className="success" role="status">{t(requestMessage)}</p>}
        {requestError && <p className="form-error" role="alert">{requestError}</p>}
        <p className="muted">{t("The code expires after 10 minutes. If you cannot use the recorded contact channel, contact support for a manual identity review.")}</p>
        <p className="muted">{t("Contact privacy & support:")} support@hiarbusiness.com</p>
      </section>
    </div>
  );
}
