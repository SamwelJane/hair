import { useState } from "react";
import { useAuth } from "../../lib/auth/useAuth";
import { useLocale } from "../../lib/i18n/useLocale";
import { useAdminUsers, useCreateUser, useResetUserMfa, useToggleUserActive } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

type CreateRole = "ADMIN" | "STAFF" | "SUPPLIER" | "CUSTOMER" | "WAREHOUSE" | "KENYA_OPS" | "COUNTRY_REP";

export function AdminUsersPage() {
  const { countries, t } = useLocale();
  const { user: currentUser } = useAuth();
  const { data: users, isLoading } = useAdminUsers();
  const createUser = useCreateUser();
  const toggleActive = useToggleUserActive();
  const resetMfa = useResetUserMfa();

  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [role, setRole] = useState<CreateRole>("STAFF");
  const [assignedCountry, setAssignedCountry] = useState("KE");
  const [preferredLocale, setPreferredLocale] = useState<"en" | "fr" | "vi">("en");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [mfaResetTargetId, setMfaResetTargetId] = useState<string | null>(null);
  const [mfaResetReason, setMfaResetReason] = useState("");
  const [mfaResetMessage, setMfaResetMessage] = useState<string | null>(null);

  async function handleMfaReset(event: React.FormEvent) {
    event.preventDefault();
    if (!mfaResetTargetId) return;
    setError(null);
    setMfaResetMessage(null);
    try {
      await resetMfa.mutateAsync({ userId: mfaResetTargetId, reason: mfaResetReason.trim() });
      setMfaResetTargetId(null);
      setMfaResetReason("");
      setMfaResetMessage(t("MFA was reset and the user's sessions were revoked. Verify they receive a security notice and enroll again before using staff tools."));
    } catch {
      setError(t("Could not reset user MFA. Refresh and try again."));
    }
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await createUser.mutateAsync({
        email,
        name,
        role,
        password,
        assigned_country_code: role === "COUNTRY_REP" || role === "KENYA_OPS" ? assignedCountry : null,
        preferred_locale: preferredLocale,
      });
      setEmail(""); setName(""); setPassword("");
    } catch {
      setError("Could not create user - email may already be registered.");
    }
  }

  if (isLoading) return <div className="page"><LocalizedText>{"Loading..."}</LocalizedText></div>;
  const activeMfaAdminCount = users?.filter((candidate) => candidate.role === "ADMIN" && candidate.is_active && candidate.mfa_enabled).length ?? 0;

  return (
    <div className="page">
      <h1><LocalizedText>{"Users"}</LocalizedText></h1>
      {activeMfaAdminCount < 2 && <div className="callout" role="alert">
        <strong>{t("Admin recovery coverage is low.")}</strong>{" "}
        {t("Keep at least two active administrator accounts enrolled in MFA. Current count: {count}.", { count: activeMfaAdminCount })}
      </div>}
      <div className="table-scroll">
        <table className="page-table">
          <thead><tr><th><LocalizedText>{"Email"}</LocalizedText></th><th><LocalizedText>{"Name"}</LocalizedText></th><th><LocalizedText>{"Role"}</LocalizedText></th><th>Country / Lang</th><th><LocalizedText>{"Status"}</LocalizedText></th><th><LocalizedText>{"Multi-factor authentication"}</LocalizedText></th><th /></tr></thead>
          <tbody>
            {users?.map((u) => (
              <tr key={u.id}>
                <td>{u.email}</td><td>{u.name}</td><td>{u.role}</td>
                <td>{u.assigned_country_code ?? u.preferred_country_code ?? "KE"} · {(u.preferred_locale ?? "en").toUpperCase()}</td>
                <td>{u.is_active ? "Active" : "Deactivated"}</td>
                <td>{u.role === "CUSTOMER" ? t("Not required") : u.mfa_enabled ? t("Enabled") : t("Not enrolled")}</td>
                <td>
                  <button type="button" className={u.is_active ? "danger" : ""} onClick={() => {
                    void toggleActive.mutateAsync(u.id).catch(() => setError(t("Cannot deactivate an MFA administrator if that would leave fewer than two. Add and enroll a replacement first.")));
                  }}>{u.is_active ? "Deactivate" : "Activate"}</button>
                  {currentUser?.role === "ADMIN" && u.role !== "CUSTOMER" && u.mfa_enabled && u.id !== currentUser.id && (
                    <button type="button" className="btn btn--outline" onClick={() => { setMfaResetTargetId(u.id); setMfaResetReason(""); setError(null); setMfaResetMessage(null); }}>
                      {t("Reset MFA")}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {mfaResetMessage && <p role="status" className="success">{mfaResetMessage}</p>}
      {error && <p role="alert" className="error">{error}</p>}
      {mfaResetTargetId && (
        <section className="callout">
          <h2>{t("Reset MFA for {name}", { name: users?.find((candidate) => candidate.id === mfaResetTargetId)?.name ?? "user" })}</h2>
          <p>{t("This clears the lost authenticator and recovery codes, revokes all sessions, and requires MFA setup again at the next sign-in.")}</p>
          <p>{t("When email delivery is configured, the user receives a security notice. Otherwise, contact them through a verified channel after resetting MFA.")}</p>
          <form className="auth-form" onSubmit={(event) => void handleMfaReset(event)}>
            <label>{t("Reason for MFA reset")}
              <textarea required minLength={10} maxLength={500} value={mfaResetReason} onChange={(event) => setMfaResetReason(event.target.value)} />
            </label>
            <div className="link-row">
              <button type="submit" className="danger" disabled={resetMfa.isPending || mfaResetReason.trim().length < 10}>{resetMfa.isPending ? t("Resetting MFA...") : t("Reset MFA")}</button>
              <button type="button" onClick={() => setMfaResetTargetId(null)}>{t("Cancel")}</button>
            </div>
          </form>
        </section>
      )}

      <h2><LocalizedText>{"Create User"}</LocalizedText></h2>
      <form onSubmit={handleCreate} className="auth-form">
        <label><LocalizedText>{"Email"}</LocalizedText><input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        <label><LocalizedText>{"Name"}</LocalizedText><input required value={name} onChange={(e) => setName(e.target.value)} /></label>
        <label><LocalizedText>{"Role"}</LocalizedText><select value={role} onChange={(e) => setRole(e.target.value as CreateRole)}>
            <option value="STAFF">Staff</option>
            <option value="ADMIN">Admin</option>
            <option value="SUPPLIER"><LocalizedText>{"Supplier"}</LocalizedText></option>
            <option value="CUSTOMER"><LocalizedText>{"Customer"}</LocalizedText></option>
            <option value="WAREHOUSE">Vietnam Warehouse</option>
            <option value="KENYA_OPS">Kenya Ops</option>
            <option value="COUNTRY_REP">Country Rep</option>
          </select>
        </label>
        {(role === "COUNTRY_REP" || role === "KENYA_OPS") && (
          <label>Assigned Country Corridor
            <select value={assignedCountry} onChange={(e) => setAssignedCountry(e.target.value)}>
              {countries.map((c) => (
                <option key={c.country_code} value={c.country_code}>{c.country_name} ({c.country_code})</option>
              ))}
            </select>
          </label>
        )}
        <label>Preferred Language
          <select value={preferredLocale} onChange={(e) => setPreferredLocale(e.target.value as "en" | "fr" | "vi")}>
            <option value="en"><LocalizedText>{"English"}</LocalizedText></option>
            <option value="fr">Français</option>
            <option value="vi">Tiếng Việt</option>
          </select>
        </label>
        <label><LocalizedText>{"Password"}</LocalizedText><input required type="password" minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} /></label>
        {error && <p className="error">{error}</p>}
        <button type="submit" disabled={createUser.isPending}><LocalizedText>{"Create User"}</LocalizedText></button>
      </form>
    </div>
  );
}
