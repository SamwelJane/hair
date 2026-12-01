import { useEffect, useState } from "react";
import { Link } from "react-router";
import { useLocale } from "../../lib/i18n/useLocale";
import { useAddCartItem } from "../cart/hooks";

export type ProductCardData = {
  id: string;
  slug: string;
  name: string;
  image_url: string | null;
  base_price_usd: string;
  sale_price_usd?: string | null;
  average_rating: number | null;
  review_count: number;
  deal_ends_at?: string | null;
  stock_type?: "READY_TO_SHIP" | "MADE_TO_ORDER" | "DISCONTINUED";
  processing_time_days?: number;
  has_variants?: boolean;
  hair_grade?: string | null;
};

function formatCountdown(msRemaining: number): string {
  if (msRemaining <= 0) return "Deal ended";
  const totalMinutes = Math.floor(msRemaining / 60_000);
  const days = Math.floor(totalMinutes / (60 * 24));
  const hours = Math.floor((totalMinutes % (60 * 24)) / 60);
  const minutes = totalMinutes % 60;
  if (days > 0) return `${days}d ${hours}h left`;
  return `${hours}h ${minutes}m left`;
}

function DealCountdown({ endsAt }: { endsAt: string }) {
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 60_000);
    return () => clearInterval(id);
  }, []);

  return <p className="countdown">{formatCountdown(new Date(endsAt).getTime() - now)}</p>;
}

function formatGrade(value: string): string {
  return value.replaceAll("_", " ").toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
}

export function ProductCard({ product }: { product: ProductCardData }) {
  const addItem = useAddCartItem();
  const { dict, formatLocal } = useLocale();
  const hasDeal = product.sale_price_usd != null;
  const effectiveUsd = hasDeal ? product.sale_price_usd! : product.base_price_usd;
  const discountPct = hasDeal
    ? Math.round((1 - Number(product.sale_price_usd) / Number(product.base_price_usd)) * 100)
    : null;

  return (
    <div className="product-card">
      <Link to={`/products/${product.slug}`}>
        <div className="product-card-image">
          {product.image_url ? <img src={product.image_url} alt={product.name} /> : <div className="placeholder" />}
          {discountPct != null && discountPct > 0 && <span className="deal-badge">-{discountPct}%</span>}
        </div>
        <h3>{product.name}</h3>
        <div className="spec-badges" style={{ padding: "0 0.75rem", margin: "0.25rem 0" }}>
          {product.stock_type === "READY_TO_SHIP" ? (
            <span className="spec-badge spec-badge--rts">{dict.catalog.readyStockBadge}</span>
          ) : (
            <span className="spec-badge spec-badge--mto">
              {dict.catalog.madeToOrderBadge}{product.processing_time_days ? ` · ${product.processing_time_days}d` : ""}
            </span>
          )}
          {product.hair_grade && <span className="spec-badge">{formatGrade(product.hair_grade)}</span>}
        </div>
        {hasDeal ? (
          <p className="price">
            <span className="price-strike">${product.base_price_usd}</span>
            <span className="price-sale">${product.sale_price_usd}</span>
          </p>
        ) : (
          <p className="price">{product.has_variants ? `from $${product.base_price_usd}` : `$${product.base_price_usd}`}</p>
        )}
        <p className="muted" style={{ margin: "0 0.75rem 0.35rem", fontSize: "0.78rem", fontWeight: 600 }}>
          ≈ {formatLocal(effectiveUsd)}
        </p>
        {product.deal_ends_at && <DealCountdown endsAt={product.deal_ends_at} />}
        {product.average_rating != null && (
          <p className="rating">
            {"★".repeat(Math.round(product.average_rating))}
            {"☆".repeat(5 - Math.round(product.average_rating))} ({product.review_count})
          </p>
        )}
      </Link>
      {product.has_variants ? (
        <Link className="button-link" style={{ margin: "0 0.75rem", textAlign: "center" }} to={`/products/${product.slug}`}>
          {dict.catalog.viewDetails}
        </Link>
      ) : (
        <button
          type="button"
          disabled={addItem.isPending}
          onClick={() => addItem.mutate({ product_id: product.id, quantity: 1 })}
        >
          {addItem.isPending ? dict.product.adding : dict.catalog.addToCart}
        </button>
      )}
    </div>
  );
}
