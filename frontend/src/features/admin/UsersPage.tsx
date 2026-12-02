import { useState } from "react";
import { useLocale } from "../../lib/i18n/useLocale";
import { useAdminUsers, useCreateUser, useToggleUserActive } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

type CreateRole = "ADMIN" | "STAFF" | "SUPPLIER" | "CUSTOMER" | "WAREHOUSE" | "KENYA_OPS" | "COUNTRY_REP";

export function AdminUsersPage() {
  const { countries } = useLocale();
  const { data: users, isLoading } = useAdminUsers();
  const createUser = useCreateUser();
  const toggleActive = useToggleUserActive();

  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [role, setRole] = useState<CreateRole>("STAFF");
  const [assignedCountry, setAssignedCountry] = useState("KE");
  const [preferredLocale, setPreferredLocale] = useState<"en" | "fr" | "vi">("en");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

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

  return (
    <div className="page">
      <h1><LocalizedText>{"Users"}</LocalizedText></h1>
      <div className="table-scroll">
        <table className="page-table">
          <thead><tr><th><LocalizedText>{"Email"}</LocalizedText></th><th><LocalizedText>{"Name"}</LocalizedText></th><th><LocalizedText>{"Role"}</LocalizedText></th><th>Country / Lang</th><th><LocalizedText>{"Status"}</LocalizedText></th><th /></tr></thead>
          <tbody>
            {users?.map((u) => (
              <tr key={u.id}>
                <td>{u.email}</td><td>{u.name}</td><td>{u.role}</td>
                <td>{u.assigned_country_code ?? u.preferred_country_code ?? "KE"} · {(u.preferred_locale ?? "en").toUpperCase()}</td>
                <td>{u.is_active ? "Active" : "Deactivated"}</td>
                <td><button type="button" className={u.is_active ? "danger" : ""} onClick={() => toggleActive.mutate(u.id)}>{u.is_active ? "Deactivate" : "Activate"}</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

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
