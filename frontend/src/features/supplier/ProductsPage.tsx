import { Link } from "react-router";
import { useSupplierProducts } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function SupplierProductsPage() {
  const { data: products, isLoading } = useSupplierProducts();

  if (isLoading) return <div className="page"><LocalizedText>{"Loading..."}</LocalizedText></div>;

  return (
    <div className="page">
      <div className="link-row" style={{ justifyContent: "space-between", marginBottom: "1rem" }}>
        <h1 style={{ margin: 0 }}>My Catalog</h1>
        <Link to="/supplier/products/new" className="button-link">+ Add Product</Link>
      </div>
      <div className="table-scroll">
        <table className="page-table">
          <thead>
            <tr>
              <th><LocalizedText>{"Name"}</LocalizedText></th>
              <th><LocalizedText>{"Type"}</LocalizedText></th>
              <th>Fulfillment</th>
              <th>MOQ</th>
              <th><LocalizedText>{"Variants"}</LocalizedText></th>
              <th>Price (USD)</th>
              <th><LocalizedText>{"Status"}</LocalizedText></th>
              <th />
            </tr>
          </thead>
          <tbody>
            {products?.map((p) => (
              <tr key={p.id}>
                <td>{p.name}</td>
                <td>{p.hair_category.replaceAll("_", " ")}</td>
                <td>{p.stock_type.replaceAll("_", " ")}</td>
                <td>{p.moq ?? 1}</td>
                <td>{p.variants?.length ?? 0}</td>
                <td>${p.base_price_usd}</td>
                <td><span className="badge">{p.status}</span></td>
                <td><Link to={`/supplier/products/${p.id}`}><LocalizedText>{"Edit"}</LocalizedText></Link></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {products?.length === 0 && <p>No products yet.</p>}
    </div>
  );
}
