import { useState } from "react";
import { useSearchParams } from "react-router";
import { useLocale } from "../../lib/i18n/useLocale";
import { ProductCard } from "./ProductCard";
import { useCategories, useProductFacets, useProducts, type ProductFilters } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function ProductsPage() {
  const { dict, activeCountry, fmt } = useLocale();
  const [searchParams, setSearchParams] = useSearchParams();
  const [draftQuery, setDraftQuery] = useState(searchParams.get("q") ?? "");

  const filters: ProductFilters = {
    category: searchParams.get("category") ?? undefined,
    q: searchParams.get("q") ?? undefined,
    min_price: searchParams.get("minPrice") ?? undefined,
    max_price: searchParams.get("maxPrice") ?? undefined,
    length: searchParams.get("length") ?? undefined,
    texture: searchParams.get("texture") ?? undefined,
    color: searchParams.get("color") ?? undefined,
    sort: (searchParams.get("sort") as ProductFilters["sort"]) ?? undefined,
    page: Number(searchParams.get("page")) || 1,
  };

  const { data, isLoading, isError } = useProducts(filters);
  const { data: categories } = useCategories();
  const { data: facets } = useProductFacets();

  function updateFilter(key: string, value: string) {
    const next = new URLSearchParams(searchParams);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.delete("page");
    setSearchParams(next);
  }

  function clearFilters() {
    setDraftQuery("");
    setSearchParams(new URLSearchParams());
  }

  const hasFilters = Boolean(filters.category || filters.q || filters.length || filters.texture || filters.color);

  return (
    <div className="page">
      <h1>{dict.catalog.heading}</h1>
      <p className="muted" style={{ marginTop: "-0.35rem", marginBottom: "1rem" }}>
        {fmt(dict.catalog.subtitle, {
          currency: activeCountry.currency_code,
          country: activeCountry.country_name,
        })}
      </p>

      <form
        className="filter-bar"
        onSubmit={(e) => {
          e.preventDefault();
          updateFilter("q", draftQuery.trim());
        }}
      >
        <input
          type="search"
          placeholder={dict.nav.searchPlaceholder}
          value={draftQuery}
          onChange={(e) => setDraftQuery(e.target.value)}
        />
        <select value={filters.category ?? ""} onChange={(e) => updateFilter("category", e.target.value)}>
          <option value="">{dict.catalog.allCategories}</option>
          {categories?.map((c) => (
            <option key={c.id} value={c.slug}>{c.name}</option>
          ))}
        </select>
        <select value={filters.length ?? ""} onChange={(e) => updateFilter("length", e.target.value)}>
          <option value="">{dict.product.selectLength}</option>
          {facets?.lengths.map((l) => (
            <option key={l} value={l}>{l}</option>
          ))}
        </select>
        <select value={filters.texture ?? ""} onChange={(e) => updateFilter("texture", e.target.value)}>
          <option value="">{dict.product.selectTexture}</option>
          {facets?.textures.map((t) => (
            <option key={t} value={t}>{t}</option>
          ))}
        </select>
        <select value={filters.color ?? ""} onChange={(e) => updateFilter("color", e.target.value)}>
          <option value="">{dict.product.selectColor}</option>
          {facets?.colors.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <select value={filters.sort ?? "newest"} onChange={(e) => updateFilter("sort", e.target.value)}>
          <option value="newest">{dict.catalog.sortNewest}</option>
          <option value="price_asc">{dict.catalog.sortPriceAsc}</option>
          <option value="price_desc">{dict.catalog.sortPriceDesc}</option>
        </select>
        <button type="submit">Apply</button>
        {hasFilters && (
          <button type="button" onClick={clearFilters}><LocalizedText>{"Clear"}</LocalizedText></button>
        )}
      </form>

      {isLoading && <p><LocalizedText>{"Loading products..."}</LocalizedText></p>}
      {isError && <p className="error">Could not load products.</p>}

      <div className="product-grid">
        {data?.items.map((product) => <ProductCard key={product.id} product={product} />)}
        {data?.items.length === 0 && (
          <div className="callout">
            <p>{dict.catalog.emptyTitle}</p>
            <button type="button" onClick={clearFilters}>Reset Filters</button>
          </div>
        )}
      </div>

      {data && data.total > data.page_size && (
        <div className="pagination">
          <button
            type="button"
            disabled={(filters.page ?? 1) === 1}
            onClick={() => updateFilter("page", String((filters.page ?? 1) - 1))}
          >
            <LocalizedText>{"Previous"}</LocalizedText></button>
          <span><LocalizedText>{"Page"}</LocalizedText> {filters.page ?? 1}</span>
          <button
            type="button"
            disabled={(filters.page ?? 1) * data.page_size >= data.total}
            onClick={() => updateFilter("page", String((filters.page ?? 1) + 1))}
          >
            <LocalizedText>{"Next"}</LocalizedText></button>
        </div>
      )}
    </div>
  );
}
