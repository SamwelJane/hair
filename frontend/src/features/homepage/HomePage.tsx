import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { CountryFlagSvg } from "../../components/CountryFlagSvg";
import { useLocale } from "../../lib/i18n/useLocale";
import { ProductCard } from "../catalog/ProductCard";
import { useHomepageContent } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

function HeroCarousel({ banners }: { banners: NonNullable<ReturnType<typeof useHomepageContent>["data"]>["banners"] }) {
  const [active, setActive] = useState(0);

  if (banners.length === 0) return null;
  const banner = banners[active];

  return (
    <div className="hero">
      {banners.map((b, i) => (
        <div
          key={b.id}
          className={`hero-slide${i === active ? " active" : ""}`}
          style={{ backgroundImage: `url(${b.image_url})` }}
        />
      ))}
      <div className="hero-content">
        <h1>{banner.headline}</h1>
        {banner.subheadline && <p>{banner.subheadline}</p>}
        {banner.cta_label && banner.cta_url && (
          <Link className="button-link" to={banner.cta_url}>{banner.cta_label}</Link>
        )}
      </div>
      {banners.length > 1 && (
        <div className="hero-dots">
          {banners.map((b, i) => (
            <button
              key={b.id}
              type="button"
              className={i === active ? "active" : ""}
              aria-label={`Show slide ${i + 1}`}
              onClick={() => setActive(i)}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export function HomePage() {
  const { data, isLoading } = useHomepageContent();
  const { dict, activeCountry, fmt } = useLocale();
  const navigate = useNavigate();
  const [trackCode, setTrackCode] = useState("");

  function handleTrackSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = trackCode.trim();
    if (!trimmed) return;
    navigate(`/track/${encodeURIComponent(trimmed)}`);
  }

  if (isLoading) return <div className="page"><LocalizedText>{"Loading..."}</LocalizedText></div>;
  if (!data) return null;

  const journeySteps = [
    { num: 1, title: dict.home.step1Title, desc: dict.home.step1Body },
    {
      num: 2,
      title: dict.home.step2Title,
      desc: fmt(dict.home.step2Body, { cc: activeCountry.country_code }),
    },
    {
      num: 3,
      title: fmt(dict.home.step3Title, { country: activeCountry.country_name }),
      desc: fmt(dict.home.step3Body, {
        currency: activeCountry.currency_code,
        hub: activeCountry.local_hub_name,
      }),
    },
  ];

  const primaryMethodLabel = activeCountry.payment_methods[0]?.label ?? "Mobile Money & Bank Transfer";

  return (
    <div>
      <HeroCarousel banners={data.banners} />

      <div className="trust-strip">
        <span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
          <CountryFlagSvg code="VN" width={18} height={12} />
          {dict.corridor.originLabel}
        </span>
        <span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>
          {primaryMethodLabel} ({activeCountry.currency_code})
        </span>
        <span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
          <CountryFlagSvg code={activeCountry.flag_code} width={18} height={12} />
          {activeCountry.country_name} · {activeCountry.estimated_days_min}–{activeCountry.estimated_days_max}d
        </span>
      </div>

      <div className="page">
        {data.featured_categories.length > 0 && (
          <section>
            <div className="rail-header">
              <h2>{dict.home.shopByCategory}</h2>
              <Link to="/guides">{dict.nav.guides} →</Link>
            </div>
            <div className="category-tile-grid">
              {data.featured_categories.map((category) => (
                <Link key={category.id} className="category-tile" to={`/products?category=${category.slug}`}>
                  <div className="category-tile-image">
                    {category.image_url && <img src={category.image_url} alt={category.name} />}
                  </div>
                  <span>{category.name}</span>
                </Link>
              ))}
            </div>
          </section>
        )}

        {data.featured_products.length > 0 && (
          <section className="callout">
            <div className="rail-header">
              <h2>{dict.home.featuredUnits}</h2>
              <Link to="/products">{dict.home.viewAll}</Link>
            </div>
            <div className="product-grid">
              {data.featured_products.map((product) => <ProductCard key={product.id} product={product} />)}
            </div>
          </section>
        )}

        {data.deals.length > 0 && (
          <section className="callout">
            <div className="rail-header">
              <h2>{dict.home.flashDeals}</h2>
              <Link to="/products">{dict.home.viewAll}</Link>
            </div>
            <div className="product-grid">
              {data.deals.map((product) => <ProductCard key={product.id} product={product} />)}
            </div>
          </section>
        )}

        {data.featured_categories.length === 0 && data.featured_products.length === 0 && data.deals.length === 0 && (
          <section className="callout" style={{ textAlign: "center" }}>
            <h2>Hiar Business</h2>
            <p className="muted">{dict.home.heroDefaultSubheadline}</p>
            <Link className="button-link" to="/products">{dict.home.shopAll}</Link>
          </section>
        )}

        <section className="callout">
          <div className="rail-header">
            <h2>{dict.home.whyUsTitle}</h2>
            <Link to="/guides">{dict.nav.guides}</Link>
          </div>
          <div className="journey-strip">
            {journeySteps.map((s) => (
              <div key={s.num} className="journey-step">
                <span className="journey-step__num">{s.num}</span>
                <strong>{s.title}</strong>
                <p className="muted" style={{ margin: "0.25rem 0 0", fontSize: "0.84rem" }}>{s.desc}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="callout">
          <h2>{fmt(dict.tracking.title, { country: activeCountry.country_name })}</h2>
          <p className="muted">
            {fmt(dict.tracking.placeholder, { cc: activeCountry.country_code })}
          </p>
          <form className="link-row" onSubmit={handleTrackSubmit}>
            <input
              placeholder={fmt(dict.tracking.placeholder, { cc: activeCountry.country_code })}
              value={trackCode}
              onChange={(e) => setTrackCode(e.target.value)}
            />
            <button type="submit" disabled={!trackCode.trim()}>{dict.tracking.searchBtn}</button>
          </form>
        </section>
      </div>
    </div>
  );
}
