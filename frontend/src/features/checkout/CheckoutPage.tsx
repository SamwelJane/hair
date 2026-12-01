import { useState } from "react";
import { useNavigate } from "react-router";
import { CountryFlagSvg } from "../../components/CountryFlagSvg";
import { useAuth } from "../../lib/auth/useAuth";
import { formatLocalFromUsd } from "../../lib/i18n/currency";
import { useLocale } from "../../lib/i18n/useLocale";
import { useAddresses } from "../account/hooks";
import { useCart, useClearCart } from "../cart/hooks";
import { setGuestCartToken } from "../../lib/cart/guestCartToken";
import { useCheckoutSummary, useSubmitCheckout } from "./hooks";

function CopyButton({ text, label }: { text: string; label: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      type="button"
      onClick={() => {
        void navigator.clipboard.writeText(text);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      }}
      aria-label={`Copy ${label}`}
      style={{
        padding: "3px 10px",
        fontSize: "0.75rem",
        borderRadius: "4px",
        border: "1px solid var(--border)",
        background: copied ? "#e8f5e9" : "#ffffff",
        color: copied ? "#2e7d32" : "var(--ink)",
        fontWeight: 600,
        cursor: "pointer",
      }}
    >
      {copied ? "Copied" : "Copy"}
    </button>
  );
}

export function CheckoutPage() {
  const navigate = useNavigate();
  const { user, isAuthenticated } = useAuth();
  const { dict, countries, activeCountry, fmt } = useLocale();
  const { data: cart } = useCart();
  const { data: savedAddresses } = useAddresses();
  const submit = useSubmitCheckout();
  const clearCart = useClearCart();

  const defaultAddr = isAuthenticated
    ? (savedAddresses?.find((a) => a.is_default) ?? savedAddresses?.[0])
    : undefined;

  // Nullable overrides allow user edits while synchronously picking up async user/address data without useEffect setState.
  const [fullNameOverride, setFullNameOverride] = useState<string | null>(null);
  const [emailOverride, setEmailOverride] = useState<string | null>(null);
  const [line1Override, setLine1Override] = useState<string | null>(null);
  const [line2Override, setLine2Override] = useState<string | null>(null);
  const [cityOverride, setCityOverride] = useState<string | null>(null);
  const [countryOverride, setCountryOverride] = useState<string | null>(null);
  const [postalOverride, setPostalOverride] = useState<string | null>(null);
  const [phoneOverride, setPhoneOverride] = useState<string | null>(null);
  const [discountCode, setDiscountCode] = useState("");

  const fullName = fullNameOverride ?? defaultAddr?.full_name ?? user?.name ?? "";
  const email = emailOverride ?? user?.email ?? "";
  const line1 = line1Override ?? defaultAddr?.line1 ?? "";
  const line2 = line2Override ?? defaultAddr?.line2 ?? "";
  const city = cityOverride ?? defaultAddr?.city ?? "";
  const countryCode = (countryOverride ?? defaultAddr?.country_code ?? activeCountry.country_code).toUpperCase();
  const postalCode = postalOverride ?? defaultAddr?.postal_code ?? "";
  const phone = phoneOverride ?? defaultAddr?.phone ?? user?.phone ?? "";

  const checkoutCountry =
    countries.find((c) => c.country_code.toUpperCase() === countryCode) ?? activeCountry;
  const supportsMpesa = checkoutCountry.country_code === "KE";
  const hasMobileMoney = checkoutCountry.payment_methods.some(
    (m) => m.code === "MOBILE_MONEY" || m.type === "MOBILE_MONEY",
  );
  const defaultMethod: "MPESA" | "MOBILE_MONEY" | "BANK_TRANSFER" = supportsMpesa
    ? "MPESA"
    : hasMobileMoney
      ? "MOBILE_MONEY"
      : "BANK_TRANSFER";

  const [showPaymentModal, setShowPaymentModal] = useState(false);
  const [paymentMethodOverride, setPaymentMethodOverride] = useState<"MPESA" | "MOBILE_MONEY" | "BANK_TRANSFER" | null>(null);
  const paymentMethod =
    paymentMethodOverride && (paymentMethodOverride !== "MPESA" || supportsMpesa)
      ? paymentMethodOverride
      : defaultMethod;
  const setPaymentMethod = setPaymentMethodOverride;
  const [mpesaPhone, setMpesaPhone] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const items = (cart?.items ?? []).map((i) => ({ product_id: i.product_id, variant_id: i.variant_id, quantity: i.quantity }));
  const summary = useCheckoutSummary(items, countryCode, discountCode);

  if (!cart || cart.items.length === 0) {
    return <div className="page">{dict.cart.empty}</div>;
  }

  function applySavedAddress(addr: NonNullable<typeof savedAddresses>[number]) {
    setFullNameOverride(addr.full_name);
    setLine1Override(addr.line1);
    setLine2Override(addr.line2 ?? "");
    setCityOverride(addr.city);
    setCountryOverride(addr.country_code);
    setPostalOverride(addr.postal_code ?? "");
    setPhoneOverride(addr.phone);
  }

  function handleOpenPayment(e: React.FormEvent) {
    e.preventDefault();
    if (!fullName.trim() || !line1.trim() || !city.trim() || !countryCode.trim() || !phone.trim() || (!isAuthenticated && !email.trim())) {
      setFormError("Please fill in all required shipping fields before proceeding to payment.");
      return;
    }
    setFormError(null);
    if (!mpesaPhone.trim()) {
      setMpesaPhone(phone);
    }
    setShowPaymentModal(true);
  }

  async function handleExecutePayment(selectedMethod: "MPESA" | "MOBILE_MONEY" | "BANK_TRANSFER") {
    setSubmitError(null);
    if (selectedMethod === "MPESA" && !mpesaPhone.trim()) {
      setSubmitError("Please provide a valid M-Pesa phone number.");
      return;
    }

    try {
      const result = await submit.mutateAsync({
        items,
        shipping_address: {
          full_name: fullName,
          email: isAuthenticated ? undefined : email,
          line1,
          line2: line2 || undefined,
          city,
          country_code: countryCode,
          postal_code: postalCode || undefined,
          phone,
        },
        discount_code: discountCode || undefined,
        payment_method: selectedMethod,
        mpesa_phone: selectedMethod === "MPESA" ? mpesaPhone : undefined,
      });

      await clearCart.mutateAsync().catch(() => undefined);
      setGuestCartToken(null);
      setShowPaymentModal(false);
      navigate(`/checkout/confirmation/${result.order_number}`, {
        state: { paymentInstructions: result.payment_instructions, guestAccessToken: result.guest_access_token },
      });
    } catch (err) {
      const detail = typeof err === "object" && err && "detail" in err
        ? String((err as { detail: unknown }).detail)
        : "Payment initiation failed. Your cart items are still preserved.";
      setSubmitError(detail);
    }
  }

  const localTotalDisplay = summary.data
    ? formatLocalFromUsd(summary.data.total_amount_usd, checkoutCountry, summary.data.total_amount_local)
    : null;
  const mobileMoneyConfig = checkoutCountry.payment_methods.find(
    (m) => m.code === "MOBILE_MONEY" || m.type === "MOBILE_MONEY",
  );
  const bankConfig = checkoutCountry.payment_methods.find(
    (m) => m.code === "BANK_TRANSFER" || m.type === "BANK_TRANSFER",
  );

  return (
    <div className="page checkout">
      <h1>{fmt(dict.checkout.title, { country: checkoutCountry.country_name })}</h1>

      {isAuthenticated && savedAddresses && savedAddresses.length > 0 && (
        <div className="callout" style={{ marginBottom: "1rem" }}>
          <strong style={{ display: "block", marginBottom: "0.5rem" }}>Saved Delivery Addresses</strong>
          <div className="pill-grid">
            {savedAddresses.map((addr) => (
              <button
                key={addr.id}
                type="button"
                className="pill-option"
                onClick={() => applySavedAddress(addr)}
              >
                {addr.label ? `${addr.label}: ` : ""}{addr.full_name} — {addr.city}
                {addr.is_default ? " (Default)" : ""}
              </button>
            ))}
          </div>
        </div>
      )}

      <form onSubmit={handleOpenPayment} className="checkout-form">
        <fieldset>
          <legend>Shipping Details</legend>
          <label>
            Full Name <span style={{ color: "var(--danger)" }}>*</span>
            <input required value={fullName} onChange={(e) => setFullNameOverride(e.target.value)} />
          </label>
          {!isAuthenticated && (
            <label>
              Email Address <span style={{ color: "var(--danger)" }}>*</span>
              <input required type="email" value={email} onChange={(e) => setEmailOverride(e.target.value)} />
            </label>
          )}
          <label>
            Address Line 1 <span style={{ color: "var(--danger)" }}>*</span>
            <input required value={line1} onChange={(e) => setLine1Override(e.target.value)} />
          </label>
          <label>
            Address Line 2 (Optional)
            <input value={line2} onChange={(e) => setLine2Override(e.target.value)} />
          </label>
          <label>
            City / Town <span style={{ color: "var(--danger)" }}>*</span>
            <input required value={city} onChange={(e) => setCityOverride(e.target.value)} />
          </label>
          <label>
            {dict.checkout.countryField} <span style={{ color: "var(--danger)" }}>*</span>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <CountryFlagSvg code={checkoutCountry.flag_code} width={22} height={15} />
              <select
                required
                value={countryCode}
                onChange={(e) => setCountryOverride(e.target.value.toUpperCase())}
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
          <label>
            Postal Code (Optional)
            <input value={postalCode} onChange={(e) => setPostalOverride(e.target.value)} />
          </label>
          <label>
            Phone Number <span style={{ color: "var(--danger)" }}>*</span>
            <input required placeholder="e.g. 0712345678" value={phone} onChange={(e) => setPhoneOverride(e.target.value)} />
          </label>
        </fieldset>

        <label>
          Discount Code
          <input placeholder="Enter promo code" value={discountCode} onChange={(e) => setDiscountCode(e.target.value)} />
        </label>

        {summary.data && (
          <div className="checkout-summary">
            <h3>{dict.checkout.summaryTitle} ({checkoutCountry.country_name})</h3>
            <p>{dict.product.subtotal}: ${summary.data.subtotal_usd}</p>
            <p>{fmt(dict.product.airFreight, { country: checkoutCountry.country_name })} ({summary.data.total_weight_grams} g): ${summary.data.shipping_fee_usd}</p>
            {Number(summary.data.packaging_fee_usd) > 0 && <p>Protective Packaging: ${summary.data.packaging_fee_usd}</p>}
            <p>Platform Handling: ${summary.data.handling_fee_usd}</p>
            <p>{checkoutCountry.country_name} {dict.product.customsDuty}: ${summary.data.customs_estimate_usd}</p>
            {Number(summary.data.discount_usd) > 0 && <p>Discount: -${summary.data.discount_usd}</p>}
            <div className="total" style={{ marginTop: "0.75rem", borderTop: "1px solid var(--border)", paddingTop: "0.75rem" }}>
              <div>{dict.product.totalUsd}: <strong>${summary.data.total_amount_usd}</strong></div>
              {localTotalDisplay && (
                <div style={{ color: "var(--accent)", fontSize: "1.2rem", marginTop: "0.25rem" }}>
                  {fmt(dict.product.totalLocal, { currency: checkoutCountry.currency_code })}: <strong>{localTotalDisplay}</strong>
                </div>
              )}
            </div>
          </div>
        )}

        {summary.isError && <p className="error">Could not price this order for that address yet.</p>}
        {formError && <p className="error">{formError}</p>}

        <button type="submit" className="btn btn--primary" style={{ width: "100%", padding: "0.9rem", fontSize: "1rem", fontWeight: 700 }}>
          Proceed to Payment
        </button>
      </form>

      {showPaymentModal && (
        <div className="modal-overlay" onClick={() => setShowPaymentModal(false)}>
          <div
            className="modal-card"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: "540px", padding: "1.5rem" }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", borderBottom: "1px solid var(--border)", paddingBottom: "0.75rem" }}>
              <h2 style={{ fontSize: "1.25rem", margin: 0 }}>Select Payment Method</h2>
              <button
                type="button"
                onClick={() => setShowPaymentModal(false)}
                style={{ background: "none", border: "none", fontSize: "1.25rem", cursor: "pointer", color: "var(--muted)", padding: "4px" }}
                aria-label="Close payment modal"
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
              </button>
            </div>

            <div style={{ background: "#f8f5f2", padding: "1rem", borderRadius: "8px", border: "1px solid var(--border)", textAlign: "center" }}>
              <div style={{ fontSize: "0.75rem", color: "var(--muted)", textTransform: "uppercase", letterSpacing: "0.5px" }}>
                Total Payable Amount
              </div>
              <div style={{ fontSize: "1.6rem", fontWeight: 700, color: "var(--ink)", margin: "0.25rem 0" }}>
                ${summary.data?.total_amount_usd}
              </div>
              {localTotalDisplay && (
                <div style={{ fontSize: "1.2rem", fontWeight: 700, color: "var(--accent)" }}>
                  {localTotalDisplay}
                </div>
              )}
            </div>

            <div style={{ display: "grid", gridTemplateColumns: supportsMpesa || hasMobileMoney ? "1fr 1fr" : "1fr", gap: "0.5rem" }}>
              {supportsMpesa && (
                <button
                  type="button"
                  onClick={() => { setPaymentMethod("MPESA"); setSubmitError(null); }}
                  style={{
                    padding: "0.75rem 0.5rem",
                    borderRadius: "6px",
                    border: paymentMethod === "MPESA" ? "2px solid #00a651" : "1px solid var(--border)",
                    background: paymentMethod === "MPESA" ? "#f0fdf4" : "var(--surface)",
                    color: paymentMethod === "MPESA" ? "#15803d" : "var(--ink)",
                    fontWeight: 700,
                    cursor: "pointer",
                    textAlign: "center",
                  }}
                >
                  M-Pesa STK Push
                </button>
              )}
              {hasMobileMoney && !supportsMpesa && (
                <button
                  type="button"
                  onClick={() => { setPaymentMethod("MOBILE_MONEY"); setSubmitError(null); }}
                  style={{
                    padding: "0.75rem 0.5rem",
                    borderRadius: "6px",
                    border: paymentMethod === "MOBILE_MONEY" ? "2px solid #0284c7" : "1px solid var(--border)",
                    background: paymentMethod === "MOBILE_MONEY" ? "#eff6ff" : "var(--surface)",
                    color: paymentMethod === "MOBILE_MONEY" ? "#0369a1" : "var(--ink)",
                    fontWeight: 700,
                    cursor: "pointer",
                    textAlign: "center",
                  }}
                >
                  {mobileMoneyConfig?.label ?? "Mobile Money"}
                </button>
              )}
              <button
                type="button"
                onClick={() => { setPaymentMethod("BANK_TRANSFER"); setSubmitError(null); }}
                style={{
                  padding: "0.75rem 0.5rem",
                  borderRadius: "6px",
                  border: paymentMethod === "BANK_TRANSFER" ? "2px solid #a32a29" : "1px solid var(--border)",
                  background: paymentMethod === "BANK_TRANSFER" ? "#fff5f5" : "var(--surface)",
                  color: paymentMethod === "BANK_TRANSFER" ? "#a32a29" : "var(--ink)",
                  fontWeight: 700,
                  cursor: "pointer",
                  textAlign: "center",
                }}
              >
                {bankConfig?.label ?? `Bank Transfer (${checkoutCountry.currency_code})`}
              </button>
            </div>

            {paymentMethod === "MPESA" && supportsMpesa && (
              <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem", background: "#ffffff", padding: "1.25rem", borderRadius: "8px", border: "1px solid var(--border)", color: "#000000" }}>
                <p style={{ margin: 0, fontSize: "0.85rem", color: "#111827" }}>
                  An automated M-Pesa STK prompt will appear on your phone screen. Enter your M-Pesa PIN to complete checkout.
                </p>
                <label style={{ display: "flex", flexDirection: "column", gap: "0.35rem", fontSize: "0.85rem", fontWeight: 600, color: "#000000" }}>
                  Safaricom Phone Number
                  <input
                    required
                    type="tel"
                    placeholder="e.g. 0712345678 or 254712345678"
                    value={mpesaPhone}
                    onChange={(e) => setMpesaPhone(e.target.value)}
                    style={{ padding: "0.7rem", borderRadius: "6px", border: "1px solid #111827", fontSize: "0.95rem", background: "#ffffff", color: "#000000" }}
                  />
                </label>
                <button
                  type="button"
                  disabled={submit.isPending}
                  onClick={() => void handleExecutePayment("MPESA")}
                  style={{
                    background: "#00a651",
                    color: "#ffffff",
                    border: "none",
                    borderRadius: "6px",
                    padding: "0.85rem",
                    fontWeight: 700,
                    fontSize: "1rem",
                    cursor: submit.isPending ? "not-allowed" : "pointer",
                    marginTop: "0.5rem",
                  }}
                >
                  {submit.isPending ? "Sending STK Prompt..." : `Send Prompt for ${localTotalDisplay ?? ""}`}
                </button>
              </div>
            )}

            {paymentMethod === "MOBILE_MONEY" && hasMobileMoney && (
              <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem", background: "#ffffff", padding: "1.25rem", borderRadius: "8px", border: "1px solid var(--border)" }}>
                <strong>{mobileMoneyConfig?.label ?? `Mobile Money (${checkoutCountry.country_name})`}</strong>
                <p style={{ margin: 0, fontSize: "0.85rem", color: "#374151" }}>
                  {mobileMoneyConfig?.instructions ?? `Send ${localTotalDisplay ?? ""} via your local Mobile Money provider and upload your reference on the next step.`}
                </p>
                {checkoutCountry.local_support_whatsapp && (
                  <p className="muted" style={{ margin: 0, fontSize: "0.8rem" }}>
                    Local Verification Desk ({checkoutCountry.country_name}): <strong>{checkoutCountry.local_support_whatsapp}</strong>
                  </p>
                )}
                <button
                  type="button"
                  disabled={submit.isPending}
                  onClick={() => void handleExecutePayment("MOBILE_MONEY")}
                  style={{
                    background: "#0284c7",
                    color: "#ffffff",
                    border: "none",
                    borderRadius: "6px",
                    padding: "0.85rem",
                    fontWeight: 700,
                    fontSize: "1rem",
                    cursor: submit.isPending ? "not-allowed" : "pointer",
                  }}
                >
                  {submit.isPending ? dict.checkout.placingOrder : `${dict.checkout.placeOrderBtn} (${localTotalDisplay ?? ""})`}
                </button>
              </div>
            )}

            {paymentMethod === "BANK_TRANSFER" && (
              <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
                <div style={{ background: "#fafafa", border: "1px solid var(--border)", borderRadius: "6px", padding: "0.85rem" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "0.4rem 0", borderBottom: "1px solid #eee" }}>
                    <span style={{ color: "var(--muted)", fontSize: "0.85rem" }}>Paybill Business Number:</span>
                    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                      <strong>247247</strong>
                      <CopyButton text="247247" label="Paybill" />
                    </div>
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "0.4rem 0", borderBottom: "1px solid #eee" }}>
                    <span style={{ color: "var(--muted)", fontSize: "0.85rem" }}>Account Number:</span>
                    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                      <strong>0310173604563</strong>
                      <CopyButton text="0310173604563" label="Account" />
                    </div>
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "0.4rem 0", borderBottom: "1px solid #eee" }}>
                    <span style={{ color: "var(--muted)", fontSize: "0.85rem" }}>Account Name:</span>
                    <strong>Cherubim Express Ltd</strong>
                  </div>
                  {localTotalDisplay && (
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "0.4rem 0" }}>
                      <span style={{ color: "var(--muted)", fontSize: "0.85rem" }}>Exact Amount:</span>
                      <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                        <strong style={{ color: "var(--accent)" }}>{localTotalDisplay}</strong>
                        <CopyButton text={String(summary.data?.total_amount_local ?? summary.data?.total_amount_kes ?? "")} label="Amount" />
                      </div>
                    </div>
                  )}
                </div>

                {bankConfig?.instructions && (
                  <div style={{ fontSize: "0.8rem", color: "var(--muted)", lineHeight: 1.4 }}>
                    {bankConfig.instructions}
                  </div>
                )}

                <button
                  type="button"
                  disabled={submit.isPending}
                  onClick={() => void handleExecutePayment("BANK_TRANSFER")}
                  style={{
                    background: "#a32a29",
                    color: "#ffffff",
                    border: "none",
                    borderRadius: "6px",
                    padding: "0.85rem",
                    fontWeight: 700,
                    fontSize: "1rem",
                    cursor: submit.isPending ? "not-allowed" : "pointer",
                    marginTop: "0.5rem",
                  }}
                >
                  {submit.isPending ? "Placing Order..." : "Place Order & Upload Reference Next"}
                </button>
              </div>
            )}

            {submitError && (
              <div className="callout" style={{ borderColor: "var(--danger)", margin: 0 }}>
                <p className="error" style={{ margin: 0 }}>{submitError}</p>
                {paymentMethod === "MPESA" && (
                  <button
                    type="button"
                    style={{ marginTop: "0.5rem" }}
                    onClick={() => { setPaymentMethod("BANK_TRANSFER"); setSubmitError(null); }}
                  >
                    Switch to Equity Bank Paybill Instead
                  </button>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
