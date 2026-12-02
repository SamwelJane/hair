import { useState } from "react";
import { useAddresses, useCreateAddress, useDeleteAddress, useSetDefaultAddress } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function AddressesPage() {
  const { data: addresses, isLoading } = useAddresses();
  const createAddress = useCreateAddress();
  const deleteAddress = useDeleteAddress();
  const setDefault = useSetDefaultAddress();

  const [label, setLabel] = useState("");
  const [fullName, setFullName] = useState("");
  const [line1, setLine1] = useState("");
  const [line2, setLine2] = useState("");
  const [city, setCity] = useState("");
  const [countryCode, setCountryCode] = useState("");
  const [postalCode, setPostalCode] = useState("");
  const [phone, setPhone] = useState("");
  const [isDefault, setIsDefault] = useState(false);

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    await createAddress.mutateAsync({
      label: label || undefined,
      full_name: fullName,
      line1,
      line2: line2 || undefined,
      city,
      country_code: countryCode.toUpperCase(),
      postal_code: postalCode || undefined,
      phone,
      is_default: isDefault,
    });
    setLabel(""); setFullName(""); setLine1(""); setLine2(""); setCity(""); setCountryCode(""); setPostalCode(""); setPhone(""); setIsDefault(false);
  }

  return (
    <div className="page narrow">
      <h1><LocalizedText>{"Saved Addresses"}</LocalizedText></h1>

      {isLoading && <p><LocalizedText>{"Loading..."}</LocalizedText></p>}
      <div className="address-list">
        {addresses?.map((a) => (
          <div key={a.id} className="address-card">
            <p><strong>{a.label || a.full_name}</strong> {a.is_default && <span className="badge"><LocalizedText>{"Default"}</LocalizedText></span>}</p>
            <p className="muted">
              {a.full_name} · {a.line1}{a.line2 ? `, ${a.line2}` : ""}, {a.city}, {a.country_code} {a.postal_code ?? ""} · {a.phone}
            </p>
            <div className="link-row">
              {!a.is_default && (
                <button type="button" onClick={() => setDefault.mutate(a.id)}><LocalizedText>{"Set as default"}</LocalizedText></button>
              )}
              <button type="button" className="danger" onClick={() => deleteAddress.mutate(a.id)}><LocalizedText>{"Delete"}</LocalizedText></button>
            </div>
          </div>
        ))}
        {addresses?.length === 0 && <p><LocalizedText>{"No saved addresses yet."}</LocalizedText></p>}
      </div>

      <h2><LocalizedText>{"Add Address"}</LocalizedText></h2>
      <form onSubmit={handleAdd} className="auth-form">
        <label><LocalizedText>{"Label (e.g. Home, Office)"}</LocalizedText><input value={label} onChange={(e) => setLabel(e.target.value)} /></label>
        <label><LocalizedText>{"Full name"}</LocalizedText><input required value={fullName} onChange={(e) => setFullName(e.target.value)} /></label>
        <label><LocalizedText>{"Address line 1"}</LocalizedText><input required value={line1} onChange={(e) => setLine1(e.target.value)} /></label>
        <label><LocalizedText>{"Address line 2"}</LocalizedText><input value={line2} onChange={(e) => setLine2(e.target.value)} /></label>
        <label><LocalizedText>{"City"}</LocalizedText><input required value={city} onChange={(e) => setCity(e.target.value)} /></label>
        <label><LocalizedText>{"Country code"}</LocalizedText><input required maxLength={2} value={countryCode} onChange={(e) => setCountryCode(e.target.value)} /></label>
        <label><LocalizedText>{"Postal code"}</LocalizedText><input value={postalCode} onChange={(e) => setPostalCode(e.target.value)} /></label>
        <label><LocalizedText>{"Phone"}</LocalizedText><input required value={phone} onChange={(e) => setPhone(e.target.value)} /></label>
        <label className="checkbox-label">
          <input type="checkbox" checked={isDefault} onChange={(e) => setIsDefault(e.target.checked)} />
          <LocalizedText>{"Set as default address"}</LocalizedText></label>
        <button type="submit" disabled={createAddress.isPending}><LocalizedText>{"Save Address"}</LocalizedText></button>
      </form>
    </div>
  );
}
