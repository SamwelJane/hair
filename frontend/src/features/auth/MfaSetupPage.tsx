import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";
import { apiClient } from "../../lib/apiClient";
import { useAuth } from "../../lib/auth/useAuth";
import { tokenStore } from "../../lib/auth/tokenStore";
import { useLocale } from "../../lib/i18n/useLocale";

function safeCallback(value: string | null): string | null {
  if (!value) return null;
  try {
    const path = decodeURIComponent(value);
    return path.startsWith("/") && !path.startsWith("//") ? path : null;
  } catch {
    return null;
  }
}

function defaultDestination(role?: string): string {
  if (role === "ADMIN" || role === "STAFF") return "/admin";
  if (role === "SUPPLIER") return "/supplier";
  if (role === "WAREHOUSE" || role === "KENYA_OPS" || role === "COUNTRY_REP") return "/warehouse";
  return "/account";
}

export function MfaSetupPage() {
  const { t } = useLocale();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [secret, setSecret] = useState<string | null>(null);
  const [otpUri, setOtpUri] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [recoveryCodes, setRecoveryCodes] = useState<string[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function startEnrollment() {
    setError(null);
    setBusy(true);
    try {
      const { data, error: requestError } = await apiClient.POST("/auth/mfa/enroll");
      if (requestError) {
        const detail = typeof requestError.detail === "string" ? requestError.detail : "MFA setup could not be started.";
        throw new Error(t(detail));
      }
      setSecret(data.secret);
      setOtpUri(data.otpauth_uri);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : t("MFA setup could not be started."));
    } finally {
      setBusy(false);
    }
  }

  async function confirmEnrollment(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const { data, error: requestError } = await apiClient.POST("/auth/mfa/confirm", {
        body: { code: code.trim() },
      });
      if (requestError) {
        const detail = typeof requestError.detail === "string" ? requestError.detail : "That code could not be verified.";
        throw new Error(t(detail));
      }
      setRecoveryCodes(data.recovery_codes);
      if (!await tokenStore.refreshAccessToken()) {
        throw new Error(t("MFA was enabled, but your session could not refresh. Sign in again to continue."));
      }
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : t("That code could not be verified."));
    } finally {
      setBusy(false);
    }
  }

  async function copyRecoveryCodes() {
    if (!recoveryCodes) return;
    try {
      await navigator.clipboard.writeText(recoveryCodes.join("\n"));
    } catch {
      setError(t("Copy was unavailable. Select and save the recovery codes below."));
    }
  }

  if (!user) return null;

  if (user.mfa_enabled && !recoveryCodes) {
    return (
      <main className="page narrow">
        <h1>{t("Multi-factor authentication")}</h1>
        <p>{t("MFA is already enabled for this account. Use an authenticator or a saved recovery code when signing in.")}</p>
        <Link className="btn" to={defaultDestination(user.role)}>{t("Continue to your portal")}</Link>
      </main>
    );
  }

  return (
    <main className="page narrow">
      <h1>{recoveryCodes ? t("Save your recovery codes") : t("Secure your staff account")}</h1>
      {!recoveryCodes ? (
        <>
          <p>{t("Use an authenticator app to protect access to supplier, admin, and warehouse tools. MFA is required for staff portals in production.")}</p>
          {!secret ? (
            <button className="btn" type="button" disabled={busy} onClick={() => void startEnrollment()}>
              {busy ? t("Starting setup...") : t("Set up authenticator")}
            </button>
          ) : (
            <>
              <section className="callout" aria-labelledby="mfa-secret-heading">
                <h2 id="mfa-secret-heading">{t("Add this account to your authenticator")}</h2>
                <p>{t("Scan the setup link with a compatible authenticator, or enter the secret manually.")}</p>
                <p><strong>{t("Setup secret")}</strong></p>
                <code style={{ display: "block", overflowWrap: "anywhere", userSelect: "all" }}>{secret}</code>
                <p>
                  <a href={otpUri ?? undefined}>{t("Open authenticator setup link")}</a>
                </p>
                <p className="muted">{t("The setup secret grants access to your account. Keep it private.")}</p>
              </section>
              <form className="auth-form" onSubmit={(event) => void confirmEnrollment(event)}>
                <label>
                  {t("6-digit authenticator code")}
                  <input
                    required
                    autoComplete="one-time-code"
                    inputMode="numeric"
                    pattern="[0-9]{6}"
                    maxLength={6}
                    value={code}
                    onChange={(event) => setCode(event.target.value.replace(/\D/g, ""))}
                  />
                </label>
                <button className="btn" type="submit" disabled={busy || code.length !== 6}>
                  {busy ? t("Verifying...") : t("Enable MFA")}
                </button>
              </form>
            </>
          )}
        </>
      ) : (
        <>
          <p>{t("These codes are shown only once. Save them somewhere private; each code can be used once if you lose your authenticator.")}</p>
          <ol className="callout" aria-label={t("One-time recovery codes")}>
            {recoveryCodes.map((recoveryCode) => <li key={recoveryCode}><code>{recoveryCode}</code></li>)}
          </ol>
          <button className="btn btn--outline" type="button" onClick={() => void copyRecoveryCodes()}>
            {t("Copy recovery codes")}
          </button>
          <button className="btn" type="button" onClick={() => navigate(safeCallback(searchParams.get("callbackUrl")) ?? defaultDestination(user.role))}>
            {t("I saved my codes — continue")}
          </button>
        </>
      )}
      {error && <p className="error" role="alert">{error}</p>}
    </main>
  );
}
