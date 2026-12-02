import { useState } from "react";
import { Link } from "react-router";
import { apiClient } from "../../lib/apiClient";
import { useQuery } from "@tanstack/react-query";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

function useAdminProducts(q: string, status: string, page: number) {
  return useQuery({
    queryKey: ["admin-products", q, status, page],
    queryFn: async () => {
      const { data, error } = await apiClient.GET("/admin/products", {
        params: { query: { q: q || undefined, status: (status || undefined) as never, page } },
      });
      if (error) throw error;
      return data;
    },
  });
}

export function AdminProductsPage() {
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const { data, isLoading } = useAdminProducts(q, status, page);

  return (
    <div className="page">
      <div className="link-row" style={{ justifyContent: "space-between" }}>
        <h1><LocalizedText>{"Products"}</LocalizedText></h1>
        <Link to="/admin/products/new" className="button-link">New Product</Link>
      </div>
      <div className="filter-bar">
        <input placeholder="Search by name..." value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
        <select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
          <option value=""><LocalizedText>{"All statuses"}</LocalizedText></option>
          <option value="draft"><LocalizedText>{"Draft"}</LocalizedText></option>
          <option value="published"><LocalizedText>{"Published"}</LocalizedText></option>
        </select>
      </div>

      {isLoading ? <p><LocalizedText>{"Loading..."}</LocalizedText></p> : (
        <div className="table-scroll">
          <table className="page-table">
            <thead><tr><th><LocalizedText>{"Name"}</LocalizedText></th><th>Category</th><th><LocalizedText>{"Supplier"}</LocalizedText></th><th><LocalizedText>{"Price"}</LocalizedText></th><th><LocalizedText>{"Variants"}</LocalizedText></th><th><LocalizedText>{"Status"}</LocalizedText></th><th /></tr></thead>
            <tbody>
              {data?.items.map((p) => (
                <tr key={p.id}>
                  <td>{p.name}</td>
                  <td>{p.category_name}</td>
                  <td>{p.supplier_name}</td>
                  <td>${p.base_price_usd}</td>
                  <td>{p.variant_count}</td>
                  <td>{p.status}</td>
                  <td><Link to={`/admin/products/${p.id}`}><LocalizedText>{"Edit"}</LocalizedText></Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data?.items.length === 0 && <p>No products match your filters.</p>}

      {data && data.total > data.page_size && (
        <div className="pagination">
          <button type="button" disabled={page === 1} onClick={() => setPage((p) => p - 1)}><LocalizedText>{"Previous"}</LocalizedText></button>
          <span><LocalizedText>{"Page"}</LocalizedText> {page}</span>
          <button type="button" disabled={page * data.page_size >= data.total} onClick={() => setPage((p) => p + 1)}><LocalizedText>{"Next"}</LocalizedText></button>
        </div>
      )}
    </div>
  );
}
