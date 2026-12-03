import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";
import { useAuth, AuthRequestError } from "../../lib/auth/useAuth";
import { useMergeGuestCartOnLogin } from "../cart/hooks";
import { getGuestCartToken } from "../../lib/cart/guestCartToken";
import { useLocale } from "../../lib/i18n/useLocale";

const showDemoLogin = import.meta.env.DEV && import.meta.env.VITE_ENABLE_DEMO_LOGIN !== "false";

function sanitizeCallbackUrl(raw: string | null): string | null {
  if (!raw) return null;
  try {
    const decoded = decodeURIComponent(raw);
    if (decoded.startsWith("/") && !decoded.startsWith("//")) {
      return decoded;
    }
  } catch {
    return null;
  }
  return null;
}

export function LoginPage() {
  const { t } = useLocale();
  const { login } = useAuth();
  const mergeCart = useMergeGuestCartOnLogin();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  function getDestinationForRole(role?: string) {
    const callbackUrl = sanitizeCallbackUrl(searchParams.get("callbackUrl"));
    if (callbackUrl) return callbackUrl;
    if (role === "ADMIN" || role === "STAFF") return "/admin";
    if (role === "SUPPLIER") return "/supplier";
    if (role === "WAREHOUSE" || role === "KENYA_OPS" || role === "COUNTRY_REP") return "/warehouse";
    return "/account";
  }

  async function performLogin(targetEmail: string, targetPass: string, targetMfaCode = mfaCode) {
    setError(null);
    setSubmitting(true);
    try {
      const loggedInUser = await login(targetEmail, targetPass, targetMfaCode.trim() || undefined);
      if (getGuestCartToken()) await mergeCart.mutateAsync().catch(() => undefined);
      navigate(getDestinationForRole(loggedInUser.role));
    } catch (err) {
      setError(err instanceof AuthRequestError ? t(err.message) : t("Something went wrong. Please try again."));
    } finally {
      setSubmitting(false);
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    await performLogin(email, password);
  }

  return (
    <div className="page narrow">
      <h1>{t("Sign In to Hiar Business")}</h1>
      <p className="muted">
        {showDemoLogin
          ? t("Enter your account credentials or select a demo role below for instant access.")
          : t("Enter your account email and password to access your portal.")}
      </p>

      {showDemoLogin && (
        <div style={{ margin: "1.25rem 0", padding: "1rem", background: "#f5f0eb", borderRadius: "8px", border: "1px solid #e4dcd6" }}>
          <p style={{ fontWeight: 700, fontSize: "0.85rem", margin: "0 0 0.5rem", color: "#2b2320" }}>Instant Demo Access (Development Only):</p>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.5rem" }}>
            <button
              type="button"
              className="btn btn--outline"
              style={{ fontSize: "0.78rem", padding: "0.4rem" }}
              onClick={() => { setEmail("admin@hiarbusiness.com"); setPassword("AdminPass123!"); void performLogin("admin@hiarbusiness.com", "AdminPass123!"); }}
            >
              Admin Portal
            </button>
            <button
              type="button"
              className="btn btn--outline"
              style={{ fontSize: "0.78rem", padding: "0.4rem" }}
              onClick={() => { setEmail("orders@hanoiluxehair.vn"); setPassword("SupplierPOC2025!"); void performLogin("orders@hanoiluxehair.vn", "SupplierPOC2025!"); }}
            >
              Supplier Portal
            </button>
            <button
              type="button"
              className="btn btn--outline"
              style={{ fontSize: "0.78rem", padding: "0.4rem" }}
              onClick={() => { setEmail("warehouse@cherubim.vn"); setPassword("WarehousePass123!"); void performLogin("warehouse@cherubim.vn", "WarehousePass123!"); }}
            >
              Warehouse Portal
            </button>
            <button
              type="button"
              className="btn btn--outline"
              style={{ fontSize: "0.78rem", padding: "0.4rem" }}
              onClick={() => { setEmail("customer@example.com"); setPassword("CustomerPass123!"); void performLogin("customer@example.com", "CustomerPass123!"); }}
            >
              Customer Store
            </button>
          </div>
        </div>
      )}

      <form onSubmit={handleSubmit} className="auth-form">
        <label>{t("Email")}<input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        <label>{t("Password")}<input required type="password" value={password} onChange={(e) => setPassword(e.target.value)} /></label>
        <label>
          {t("Authenticator or recovery code")}
          <input
            type="text"
            inputMode="text"
            autoComplete="one-time-code"
            value={mfaCode}
            onChange={(e) => setMfaCode(e.target.value)}
            aria-describedby="mfa-login-help"
          />
        </label>
        <p id="mfa-login-help" className="muted">{t("Leave this blank if multi-factor authentication is not enabled for your account.")}</p>
        {error && <p className="error">{error}</p>}
        <button type="submit" disabled={submitting}>{submitting ? t("Signing in...") : t("Log in")}</button>
      </form>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "1rem", flexWrap: "wrap", gap: "0.5rem" }}>
        <p style={{ margin: 0 }}>{t("Don't have an account?")} <Link to="/register">{t("Create account")}</Link></p>
        <Link to="/forgot-password">{t("Forgot your password?")}</Link>
      </div>
    </div>
  );
}
