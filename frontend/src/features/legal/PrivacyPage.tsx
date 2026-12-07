import { useState } from "react";
import { Link } from "react-router";
import { apiClient } from "../../lib/apiClient";
import { useLocale } from "../../lib/i18n/useLocale";
import { LegalDocumentContent } from "./LegalDocumentContent";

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
      <LegalDocumentContent documentType="privacy" />
      <section className="callout">
        <h2>{t("Request erasure for a parcel without an account")}</h2>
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
        <p className="muted">{t("Signed-in customers can manage their account data in")}: <Link to="/account">{t("My Account")}</Link></p>
        <p className="muted">{t("Contact privacy & support:")} <a href="mailto:support@hiarbusiness.com">support@hiarbusiness.com</a></p>
      </section>
    </div>
  );
}
