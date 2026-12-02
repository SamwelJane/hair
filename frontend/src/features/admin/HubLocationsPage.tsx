import { useState } from "react";
import { getErrorDetail, useCreateWarehouseLocation, useWarehouseLocations } from "../warehouse/hooks";
import { useLocale } from "../../lib/i18n/useLocale";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function HubLocationsPage() {
  const { countries } = useLocale();
  const { data: locations, isLoading } = useWarehouseLocations();
  const create = useCreateWarehouseLocation();
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [country, setCountry] = useState("CM");
  const [city, setCity] = useState("");

  function submit(e: React.FormEvent) {
    e.preventDefault();
    create.mutate({ code, name, country, city: city || undefined }, {
      onSuccess: () => { setCode(""); setName(""); setCity(""); },
    });
  }

  return (
    <div className="page">
      <h1><LocalizedText>{"Warehouse & Transit Hubs"}</LocalizedText></h1>
      <p className="muted"><LocalizedText>{"Register the warehouse locations used as origins and destinations for shipment legs."}</LocalizedText></p>
      <form className="form-grid" onSubmit={submit}>
        <label><LocalizedText>{"Location code"}</LocalizedText><input required value={code} onChange={(e) => setCode(e.target.value.toUpperCase())} placeholder="CM-DLA" /></label>
        <label><LocalizedText>{"Location name"}</LocalizedText><input required value={name} onChange={(e) => setName(e.target.value)} placeholder="Douala Transit Hub" /></label>
        <label><LocalizedText>{"Country"}</LocalizedText><select value={country} onChange={(e) => setCountry(e.target.value)}>
          {countries.map((item) => <option key={item.country_code} value={item.country_code}>{item.country_name} ({item.country_code})</option>)}
        </select></label>
        <label><LocalizedText>{"City"}</LocalizedText><input value={city} onChange={(e) => setCity(e.target.value)} placeholder="Douala" /></label>
        <button type="submit" disabled={create.isPending}>{create.isPending ? "Saving..." : "Add Hub"}</button>
      </form>
      {create.isError && <p className="error">{getErrorDetail(create.error) ?? "Could not create the hub."}</p>}
      {create.isSuccess && <p className="muted"><LocalizedText>{"Hub added. It is now available to warehouse operations."}</LocalizedText></p>}
      <h2><LocalizedText>{"Available locations"}</LocalizedText></h2>
      {isLoading ? <p><LocalizedText>{"Loading..."}</LocalizedText></p> : (
        <div className="table-scroll"><table className="page-table">
          <thead><tr><th><LocalizedText>{"Code"}</LocalizedText></th><th><LocalizedText>{"Name"}</LocalizedText></th><th><LocalizedText>{"Country"}</LocalizedText></th><th><LocalizedText>{"City"}</LocalizedText></th><th><LocalizedText>{"Type"}</LocalizedText></th></tr></thead>
          <tbody>{locations?.map((location) => (
            <tr key={location.id}><td>{location.code}</td><td>{location.name}</td><td>{location.country}</td><td>{location.city ?? "—"}</td><td>{location.type}</td></tr>
          ))}</tbody>
        </table></div>
      )}
    </div>
  );
}
