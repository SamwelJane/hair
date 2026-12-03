import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Link, useNavigate } from "react-router";
import { CountryFlagSvg } from "../../components/CountryFlagSvg";
import { apiClient } from "../../lib/apiClient";
import { useAuth } from "../../lib/auth/useAuth";
import type { SupportedLocale } from "../../lib/i18n/localeStore";
import { useLocale } from "../../lib/i18n/useLocale";
import { downloadAccountExport, useDeactivateAccount } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function AccountPage() {
  const { user, logout } = useAuth();
  const { dict, locale, setLocale, countries, activeCountry, setCountryCode } = useLocale();
  const navigate = useNavigate();
  const deactivate = useDeactivateAccount();
  const [confirming, setConfirming] = useState(false);
  const [confirmingErasure, setConfirmingErasure] = useState(false);
  const erasureRequest = useMutation({
    mutationFn: async () => {
      const { data, error } = await apiClient.POST("/account/erasure-request", {});
      if (error) throw new Error("Could not submit the account erasure request. Please try again.");
      return data;
    },
  });

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [pwSaving, setPwSaving] = useState(false);
  const [pwMessage, setPwMessage] = useState<string | null>(null);
  const [pwError, setPwError] = useState<string | null>(null);

  async function handleDeactivate() {
    await deactivate.mutateAsync();
    await logout();
    navigate("/");
  }

  async function handleChangePassword(e: React.FormEvent) {
    e.preventDefault();
    setPwError(null);
    setPwMessage(null);
    setPwSaving(true);
    try {
      const { error } = await apiClient.POST("/auth/change-password", {
        body: { current_password: currentPassword, new_password: newPassword },
      });
      if (error) {
        const detail = typeof error === "object" && error && "detail" in error
          ? String((error as { detail: unknown }).detail)
          : "Could not update password.";
        throw new Error(detail);
      }
      setCurrentPassword("");
      setNewPassword("");
      setPwMessage("Password updated cleanly.");
    } catch (err) {
      setPwError(err instanceof Error ? err.message : "Could not update password.");
    } finally {
      setPwSaving(false);
    }
  }

  return (
    <div className="page narrow">
      <h1>{dict.account.title}</h1>
      <div className="callout">
        <p><strong>{user?.name}</strong></p>
        <p className="muted">{user?.email}{user?.phone ? ` · ${user.phone}` : ""}</p>
        <div className="link-row">
          <Link to="/account/orders">{dict.account.ordersNav} →</Link>
          <Link to="/account/addresses">{dict.account.addressesNav} →</Link>
        </div>
      </div>

      <div className="callout">
        <h2>{dict.account.preferencesTitle}</h2>
        <div className="auth-form">
          <label>
            {dict.corridor.languageLabel}
            <select
              value={locale}
              onChange={(e) => void setLocale(e.target.value as SupportedLocale)}
            >
              <option value="en">English (EN)</option>
              <option value="fr">Français (FR)</option>
              <option value="vi">Tiếng Việt (VI)</option>
            </select>
          </label>
          <label>
            {dict.corridor.deliverTo}
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <CountryFlagSvg code={activeCountry.flag_code} width={22} height={15} />
              <select
                value={activeCountry.country_code}
                onChange={(e) => void setCountryCode(e.target.value)}
                style={{ flex: 1 }}
              >
                {countries.map((c) => (
                  <option key={c.country_code} value={c.country_code}>
                    {c.country_name} ({c.currency_code})
                  </option>
                ))}
              </select>
            </div>
          </label>
        </div>
      </div>

      <div className="callout">
        <h2><LocalizedText>{"Change Password"}</LocalizedText></h2>
        <form className="auth-form" onSubmit={(e) => void handleChangePassword(e)}>
          <label>
            <LocalizedText>{"Current Password"}</LocalizedText><input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
            />
          </label>
          <label>
            <LocalizedText>{"New Password (min 8 characters)"}</LocalizedText><input
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
            />
          </label>
          {pwError && <p className="error">{pwError}</p>}
          {pwMessage && <p className="success">{pwMessage}</p>}
          <button type="submit" disabled={pwSaving}>
            {pwSaving ? "Updating..." : "Update Password"}
          </button>
        </form>
      </div>

      <div className="callout">
        <h2><LocalizedText>{"Your Data & Privacy"}</LocalizedText></h2>
        <p><LocalizedText>{"You can download a copy of your account, order, and review data, or deactivate your account at any time."}</LocalizedText></p>
        <p><LocalizedText>{"You may submit an account erasure request. An admin will review it and may retain records when a documented obligation applies."}</LocalizedText></p>
        {erasureRequest.isSuccess && <p role="status" className="success"><LocalizedText>{"Your erasure request is awaiting admin review."}</LocalizedText></p>}
        {erasureRequest.isError && <p role="alert" className="error">{erasureRequest.error.message}</p>}
        <div className="link-row">
          <button type="button" onClick={() => void downloadAccountExport()}><LocalizedText>{"Export My Data"}</LocalizedText></button>
          {!confirmingErasure ? (
            <button type="button" className="danger" disabled={erasureRequest.isPending || erasureRequest.isSuccess} onClick={() => setConfirmingErasure(true)}><LocalizedText>{"Request account erasure"}</LocalizedText></button>
          ) : (
            <>
              <span><LocalizedText>{"This will be reviewed before account data is redacted."}</LocalizedText></span>
              <button type="button" className="danger" disabled={erasureRequest.isPending} onClick={() => { erasureRequest.mutate(); setConfirmingErasure(false); }}><LocalizedText>{"Submit erasure request"}</LocalizedText></button>
              <button type="button" onClick={() => setConfirmingErasure(false)}><LocalizedText>{"Cancel"}</LocalizedText></button>
            </>
          )}
          {!confirming ? (
            <button type="button" className="danger" onClick={() => setConfirming(true)}><LocalizedText>{"Deactivate My Account"}</LocalizedText></button>
          ) : (
            <>
              <span><LocalizedText>{"Are you sure?"}</LocalizedText></span>
              <button type="button" className="danger" disabled={deactivate.isPending} onClick={() => void handleDeactivate()}>
                <LocalizedText>{"Yes, deactivate"}</LocalizedText></button>
              <button type="button" onClick={() => setConfirming(false)}><LocalizedText>{"Cancel"}</LocalizedText></button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
