import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Link, useParams } from "react-router";
import { apiClient } from "../../lib/apiClient";
import { tokenStore } from "../../lib/auth/tokenStore";
import { useLocale } from "../../lib/i18n/useLocale";
import { useAddCartItem } from "../cart/hooks";
import { ProductCard } from "./ProductCard";
import { useProductDetail, useProducts, useTaxonomy } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

function humanize(value: string): string {
  return value.replaceAll("_", " ").toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
}

function VariantSwatchLabel({ label, hex }: { label: string; hex?: string | null }) {
  return (
    <>
      {hex && <span className="swatch-dot" style={{ backgroundColor: hex }} aria-hidden="true" />}
      <span>{label}</span>
    </>
  );
}

function getEmbeddedVideoUrl(videoUrl: string): string | null {
  try {
    const url = new URL(videoUrl);
    const host = url.hostname.toLowerCase().replace(/^www\./, "");

    if (host === "youtu.be" || host === "youtube.com" || host === "youtube-nocookie.com") {
      const segments = url.pathname.split("/").filter(Boolean);
      const videoId = host === "youtu.be"
        ? segments[0]
        : url.searchParams.get("v") ?? (segments[0] === "watch" ? null : segments[1]);
      return videoId
        ? `https://www.youtube-nocookie.com/embed/${encodeURIComponent(videoId)}?autoplay=1&mute=1&playsinline=1&controls=1`
        : null;
    }

    if (host === "vimeo.com" || host === "player.vimeo.com") {
      const videoId = url.pathname.split("/").filter(Boolean).find((segment) => /^\d+$/.test(segment));
      return videoId
        ? `https://player.vimeo.com/video/${videoId}?autoplay=1&muted=1&playsinline=1&controls=1`
        : null;
    }
  } catch {
    return null;
  }
  return null;
}

function ProductVideoPlayer({ videoUrl, productName }: { videoUrl: string; productName: string }) {
  const source = videoUrl.startsWith("/uploads/")
    ? `${tokenStore.apiBaseUrl}${videoUrl}`
    : videoUrl;
  const embedUrl = getEmbeddedVideoUrl(videoUrl);

  return (
    <div className="product-gallery-video-wrap">
      {embedUrl ? (
        <iframe
          className="product-gallery-embed"
          src={embedUrl}
          title={`${productName} product video`}
          allow="autoplay; encrypted-media; picture-in-picture; fullscreen"
          allowFullScreen
        />
      ) : (
        <video
          className="product-gallery-video"
          src={source}
          controls
          autoPlay
          muted
          playsInline
          preload="auto"
          aria-label={`${productName} product video`}
        />
      )}
      <a className="product-gallery-video-link" href={source} target="_blank" rel="noreferrer">
        Open video in a new tab ↗
      </a>
    </div>
  );
}

function AnimatedPhotoPreview({ imageUrl, productName }: { imageUrl: string; productName: string }) {
  return (
    <div className="product-photo-motion">
      <img src={imageUrl} alt="" aria-hidden="true" />
      <div className="product-photo-motion-caption">
        <span>Animated photo preview</span>
        <strong>{productName}</strong>
      </div>
    </div>
  );
}

export function ProductDetailPage() {
  const { slug } = useParams<{ slug: string }>();
  const { dict, activeCountry, formatLocal, fmt } = useLocale();
  const { data: product, isLoading, isError } = useProductDetail(slug);
  const { data: taxonomy } = useTaxonomy();
  const addItem = useAddCartItem();
  const [selectedVariantId, setSelectedVariantId] = useState<string | null>(null);
  const [quantityOverride, setQuantityOverride] = useState<number | null>(null);
  const [gallerySelection, setGallerySelection] = useState<{ productId: string | null; index: number }>({
    productId: null,
    index: 0,
  });
  const [lightboxOpen, setLightboxOpen] = useState(false);

  const { data: relatedData } = useProducts({ category: product?.category.slug });

  const activeImage = product?.id === gallerySelection.productId ? gallerySelection.index : 0;
  function setActiveImage(index: number) {
    setGallerySelection({ productId: product?.id ?? null, index });
  }

  const estimateMutation = useMutation({
    mutationFn: async (payload: { product_id: string; variant_id?: string | null; quantity: number }) => {
      const { data, error } = await apiClient.POST("/pricing/calculate", {
        body: { ...payload, country_code: activeCountry.country_code },
      });
      if (error) throw error;
      return data;
    },
  });

  if (isLoading) return <div className="page"><LocalizedText>{"Loading..."}</LocalizedText></div>;
  if (isError || !product) return <div className="page">Product not found.</div>;

  const images = product.images ?? [];
  // The demo seed's old flower clip was only a media placeholder, not a product demo.
  const productVideoUrl =
    product.video_url === "https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4"
      ? null
      : product.video_url;
  const media = [
    ...(productVideoUrl ? [{ type: "video" as const, key: "product-video", url: productVideoUrl }] : []),
    ...(!productVideoUrl && images[0]
      ? [{ type: "preview" as const, key: "photo-preview", url: images[0].url }]
      : []),
    ...images.map((img) => ({ type: "image" as const, key: img.id, url: img.url })),
  ];
  const variants = product.variants ?? [];
  const reviews = product.reviews ?? [];
  const activeMedia = media[activeImage] ?? media[0];
  const activeImageMedia = activeMedia?.type === "image" ? activeMedia : null;
  const moq = product.moq ?? 1;
  const quantity = Math.max(moq, quantityOverride ?? moq);

  const isRTS = product.stock_type === "READY_TO_SHIP";
  const isMTO = product.stock_type === "MADE_TO_ORDER";
  const isDiscontinued = product.stock_type === "DISCONTINUED";

  // Select default available variant synchronously if none picked yet
  const firstAvailableVariant = variants.find((v) => !isRTS || v.stock_qty > 0) ?? variants[0];
  const activeVariant =
    variants.find((v) => v.id === selectedVariantId) ?? (variants.length > 0 ? firstAvailableVariant : undefined);

  // Price computation reflecting variant delta, wholesale tier, or active deal
  const basePlusDelta = Number(product.base_price_usd) + Number(activeVariant?.price_delta_usd ?? 0);
  const sortedTiers = [...(product.wholesale_tiers ?? [])].sort((a, b) => b.min_qty - a.min_qty);
  const matchedTier = sortedTiers.find((t) => quantity >= t.min_qty);
  const hasDeal = product.sale_price_usd != null;

  let displayUnitUsd = basePlusDelta;
  if (matchedTier) {
    displayUnitUsd = displayUnitUsd * (1 - Number(matchedTier.discount_pct) / 100);
  }
  if (hasDeal && Number(product.base_price_usd) > 0) {
    const dealFactor = Number(product.sale_price_usd) / Number(product.base_price_usd);
    displayUnitUsd = Math.min(displayUnitUsd, basePlusDelta * dealFactor);
  }

  const colorHexMap = new Map((taxonomy?.hair_colors ?? []).map((c) => [c.name.toLowerCase(), c.hex_swatch]));
  const distinctLengths = [...new Set(variants.map((v) => v.length).filter((x): x is string => Boolean(x)))];
  const distinctColors = [...new Set(variants.map((v) => v.color).filter((x): x is string => Boolean(x)))];
  const distinctDensities = [...new Set(variants.map((v) => v.density).filter((x): x is string => Boolean(x)))];
  const distinctTextures = [...new Set(variants.map((v) => v.texture).filter((x): x is string => Boolean(x)))];

  function selectDimension(key: "length" | "color" | "density" | "texture", value: string) {
    const cur = activeVariant;
    // Prefer exact match preserving other currently selected attributes
    const exact = variants.find(
      (v) =>
        v[key] === value &&
        (key === "length" || !cur?.length || v.length === cur.length) &&
        (key === "color" || !cur?.color || v.color === cur.color) &&
        (key === "density" || !cur?.density || v.density === cur.density) &&
        (key === "texture" || !cur?.texture || v.texture === cur.texture),
    );
    const fallback = variants.find((v) => v[key] === value);
    const next = exact ?? fallback;
    if (next) {
      setSelectedVariantId(next.id);
      estimateMutation.reset();
    }
  }

  const wigFeatureFlags = [
    ...(product.pre_plucked ? ["Pre-plucked hairline"] : []),
    ...(product.bleached_knots ? ["Bleached knots"] : []),
    ...(product.baby_hair ? ["Natural baby hair"] : []),
    ...(product.glueless_elastic_band ? ["Glueless elastic band"] : []),
    ...(product.wig_features ?? []),
  ];

  const specs: [string, string][] = [
    ["Sourcing", `Direct ${product.country_of_origin === "VN" ? "Vietnam" : product.country_of_origin} Factory · Quality Verified`],
    ["Lead time", isRTS ? "Immediate warehouse dispatch (1–2d)" : `${product.processing_time_days} days factory production`],
    ...(product.hair_grade ? ([["Hair Grade", humanize(product.hair_grade)]] as [string, string][]) : []),
    ...(product.drawn_type ? ([["Drawn Type", humanize(product.drawn_type)]] as [string, string][]) : []),
    ...(product.texture_pattern ?? product.texture ? ([["Texture Pattern", product.texture_pattern ?? product.texture!]] as [string, string][]) : []),
    ...(product.lace_type ? ([["Lace Material", humanize(product.lace_type)]] as [string, string][]) : []),
    ...(product.lace_size ? ([["Lace Size", humanize(product.lace_size)]] as [string, string][]) : []),
    ...(product.cap_size ?? product.wig_cap_size ? ([["Cap Size", product.cap_size ? humanize(product.cap_size) : product.wig_cap_size!]] as [string, string][]) : []),
    ...(product.weft_type ? ([["Weft Construction", humanize(product.weft_type)]] as [string, string][]) : []),
    ...(product.parting_style ? ([["Parting Style", product.parting_style]] as [string, string][]) : []),
    ...(product.wig_construction ? ([["Wig Construction", humanize(product.wig_construction)]] as [string, string][]) : []),
    ...(product.pieces_per_pack ? ([["Pieces / Pack", `${product.pieces_per_pack} pcs`]] as [string, string][]) : []),
    ...(product.accessory_type ? ([["Type", humanize(product.accessory_type)]] as [string, string][]) : []),
  ];

  const relatedProducts = (relatedData?.items ?? []).filter((p) => p.id !== product.id).slice(0, 4);
  const variantOutOfStock = Boolean(activeVariant && isRTS && activeVariant.stock_qty < quantity);

  return (
    <div className="page">
      <p className="breadcrumb">
        <Link to="/">Home</Link> / <Link to="/products"><LocalizedText>{"Shop"}</LocalizedText></Link> /{" "}
        <Link to={`/products?category=${product.category.slug}`}>{product.category.name}</Link> / {product.name}
      </p>

      <div className="product-detail">
        <div>
          <div
            className="product-detail-image"
            style={{ cursor: activeImageMedia ? "zoom-in" : "default" }}
            onClick={() => activeImageMedia && setLightboxOpen(true)}
          >
            {activeMedia?.type === "video" ? (
              <ProductVideoPlayer videoUrl={activeMedia.url} productName={product.name} />
            ) : activeMedia?.type === "preview" ? (
              <AnimatedPhotoPreview imageUrl={activeMedia.url} productName={product.name} />
            ) : activeImageMedia ? (
              <img src={activeImageMedia.url} alt={product.name} />
            ) : (
              <div className="placeholder" />
            )}
          </div>
          {media.length > 1 && (
            <div className="gallery-thumbs">
              {media.map((item, i) => (
                <button
                  key={item.key}
                  type="button"
                  className={`gallery-thumb${i === activeImage ? " active" : ""}`}
                  onClick={() => setActiveImage(i)}
                  aria-label={
                    item.type === "video"
                      ? `Play ${product.name} video`
                      : item.type === "preview"
                        ? `View ${product.name} animated photo preview`
                        : `View ${product.name} photo ${media.slice(0, i + 1).filter((entry) => entry.type === "image").length}`
                  }
                >
                  {item.type === "video" ? (
                    <span className="gallery-video-thumb" aria-hidden="true">▶ Video</span>
                  ) : item.type === "preview" ? (
                    <span className="gallery-video-thumb" aria-hidden="true">▶ Preview</span>
                  ) : (
                    <img src={item.url} alt="" />
                  )}
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="product-detail-info">
          <div className="spec-badges" style={{ marginTop: 0 }}>
            {isRTS && <span className="spec-badge spec-badge--rts">Ready to Ship</span>}
            {isMTO && <span className="spec-badge spec-badge--mto">Made to Order ({product.processing_time_days}d)</span>}
            {isDiscontinued && <span className="spec-badge">Discontinued</span>}
            {moq > 1 && <span className="spec-badge">Wholesale MOQ: {moq}</span>}
          </div>

          <h1>{product.name}</h1>

          {hasDeal ? (
            <p className="price">
              <span className="price-strike">${basePlusDelta.toFixed(2)}</span>
              <span className="price-sale">${displayUnitUsd.toFixed(2)}</span>
              <span className="muted" style={{ fontSize: "0.95rem", marginLeft: "0.5rem" }}>
                ({formatLocal(displayUnitUsd)})
              </span>
            </p>
          ) : (
            <p className="price">
              ${displayUnitUsd.toFixed(2)}{" "}
              <span className="muted" style={{ fontSize: "0.95rem", fontWeight: 500 }}>
                ({formatLocal(displayUnitUsd)})
              </span>
              {matchedTier && <span className="muted" style={{ fontSize: "0.85rem", marginLeft: "0.5rem" }}>(-{matchedTier.discount_pct}% bulk tier)</span>}
            </p>
          )}

          {product.average_rating != null && (
            <p className="rating">
              {"★".repeat(Math.round(product.average_rating))}
              {"☆".repeat(5 - Math.round(product.average_rating))} ({reviews.length} reviews)
            </p>
          )}
          <p>{product.description}</p>

          {wigFeatureFlags.length > 0 && (
            <div className="spec-badges">
              {wigFeatureFlags.map((flag) => (
                <span key={flag} className="spec-badge">✓ {flag}</span>
              ))}
            </div>
          )}

          {/* Grouped Interactive Variant Selectors */}
          {variants.length > 0 && (
            <div className="callout" style={{ padding: "0.9rem 1rem" }}>
              {distinctLengths.length > 0 && (
                <div className="pill-group">
                  <span className="pill-group__label">Length</span>
                  <div className="pill-grid">
                    {distinctLengths.map((len) => {
                      const active = activeVariant?.length === len;
                      return (
                        <button
                          key={len}
                          type="button"
                          className={`pill-option${active ? " pill-option--active" : ""}`}
                          onClick={() => selectDimension("length", len)}
                        >
                          {len}
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}

              {distinctColors.length > 0 && (
                <div className="pill-group">
                  <span className="pill-group__label">Color</span>
                  <div className="pill-grid">
                    {distinctColors.map((col) => {
                      const active = activeVariant?.color === col;
                      return (
                        <button
                          key={col}
                          type="button"
                          className={`pill-option${active ? " pill-option--active" : ""}`}
                          onClick={() => selectDimension("color", col)}
                        >
                          <VariantSwatchLabel label={col} hex={colorHexMap.get(col.toLowerCase())} />
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}

              {distinctTextures.length > 0 && (
                <div className="pill-group">
                  <span className="pill-group__label">Texture</span>
                  <div className="pill-grid">
                    {distinctTextures.map((tex) => (
                      <button
                        key={tex}
                        type="button"
                        className={`pill-option${activeVariant?.texture === tex ? " pill-option--active" : ""}`}
                        onClick={() => selectDimension("texture", tex)}
                      >
                        {tex}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {distinctDensities.length > 0 && (
                <div className="pill-group">
                  <span className="pill-group__label">Density</span>
                  <div className="pill-grid">
                    {distinctDensities.map((den) => (
                      <button
                        key={den}
                        type="button"
                        className={`pill-option${activeVariant?.density === den ? " pill-option--active" : ""}`}
                        onClick={() => selectDimension("density", den)}
                      >
                        {den}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {/* Direct fallback if variants only vary by SKU or user wants full matrix glance */}
              {distinctLengths.length === 0 && distinctColors.length === 0 && distinctTextures.length === 0 && distinctDensities.length === 0 && (
                <div className="pill-group">
                  <span className="pill-group__label">Options</span>
                  <div className="pill-grid">
                    {variants.map((v) => {
                      const unavailable = isRTS && v.stock_qty === 0;
                      return (
                        <button
                          key={v.id}
                          type="button"
                          disabled={unavailable}
                          className={`pill-option${activeVariant?.id === v.id ? " pill-option--active" : ""}${unavailable ? " pill-option--disabled" : ""}`}
                          onClick={() => setSelectedVariantId(v.id)}
                        >
                          {v.sku}
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}

              {activeVariant && (
                <p className="muted" style={{ margin: "0.4rem 0 0", fontSize: "0.82rem" }}>
                  SKU: <code>{activeVariant.sku}</code> ·{" "}
                  {isMTO
                    ? `Crafted to order (${product.processing_time_days}d)`
                    : activeVariant.stock_qty > 0
                      ? `${activeVariant.stock_qty} in stock`
                      : "Out of stock"}
                </p>
              )}
            </div>
          )}

          {/* Wholesale Tier Pricing Table */}
          {sortedTiers.length > 0 && (
            <div className="callout">
              <strong>Wholesale Volume Discounts</strong>
              <div className="table-scroll" style={{ marginTop: "0.5rem" }}>
                <table className="page-table">
                  <thead><tr><th>Minimum Qty</th><th>Discount</th><th>Est. Unit Price</th></tr></thead>
                  <tbody>
                    {[...sortedTiers].reverse().map((tier) => (
                      <tr key={tier.min_qty}>
                        <td>{tier.min_qty}+ pcs</td>
                        <td>{tier.discount_pct}% off</td>
                        <td>${(basePlusDelta * (1 - Number(tier.discount_pct) / 100)).toFixed(2)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div className="link-row" style={{ marginTop: "0.75rem" }}>
            <label>
              <LocalizedText>{"Quantity"}</LocalizedText> {moq > 1 ? `(min ${moq})` : ""}
              <input
                type="number"
                min={moq}
                max={50}
                value={quantity}
                onChange={(e) => setQuantityOverride(Math.max(moq, Number(e.target.value) || moq))}
                style={{ width: "5.5rem", marginLeft: "0.5rem" }}
              />
            </label>

            <button
              type="button"
              disabled={addItem.isPending || isDiscontinued || variantOutOfStock}
              onClick={() =>
                addItem.mutate({
                  product_id: product.id,
                  variant_id: activeVariant?.id ?? null,
                  quantity,
                })
              }
            >
              {isDiscontinued
                ? "Unavailable"
                : variantOutOfStock
                  ? "Insufficient Stock"
                  : addItem.isPending
                    ? "Adding..."
                    : "Add to cart"}
            </button>

            <button
              type="button"
              disabled={estimateMutation.isPending}
              onClick={() =>
                estimateMutation.mutate({
                  product_id: product.id,
                  variant_id: activeVariant?.id ?? null,
                  quantity,
                })
              }
            >
              {estimateMutation.isPending
                ? dict.product.calculating
                : fmt(dict.product.calculateBtn, { currency: activeCountry.currency_code })}
            </button>

            <button
              type="button"
              style={{ borderColor: "var(--accent)", color: "var(--accent)" }}
              onClick={() => {
                window.dispatchEvent(
                  new CustomEvent("hiar:open-chat", {
                    detail: {
                      threadType: "PRODUCT_NEGOTIATION",
                      productId: product.id,
                      countryCode: activeCountry.country_code,
                      subject: product.name,
                    },
                  }),
                );
              }}
            >
              {dict.product.askSpecialist}
            </button>
          </div>
          {addItem.isSuccess && <p className="success">{dict.product.addedToCart} <Link to="/cart">View Cart →</Link></p>}
          {addItem.isError && (
            <p className="error">
              {typeof addItem.error === "object" && addItem.error && "detail" in addItem.error
                ? String((addItem.error as { detail: unknown }).detail)
                : "Could not add this selection to cart."}
            </p>
          )}

          {estimateMutation.data && (
            <div className="callout" style={{ marginTop: "0.75rem" }}>
              <strong>
                {fmt(dict.product.estimateTitle, { country: activeCountry.country_name })} ({quantity} pcs, {estimateMutation.data.total_weight_grams}g)
              </strong>
              <p className="muted" style={{ margin: "0.35rem 0" }}>
                {dict.product.subtotal}: ${estimateMutation.data.subtotal_usd} · {fmt(dict.product.airFreight, { country: activeCountry.country_name })}: ${estimateMutation.data.shipping_fee_usd} ·
                Packaging: ${estimateMutation.data.packaging_fee_usd} · Handling: ${estimateMutation.data.handling_fee_usd} ·
                {dict.product.customsDuty}: ${estimateMutation.data.customs_estimate_usd}
              </p>
              <p className="total" style={{ margin: 0 }}>
                {dict.product.totalUsd}: ${estimateMutation.data.total_amount_usd} (
                {formatLocal(estimateMutation.data.total_amount_usd, estimateMutation.data.total_amount_local)})
              </p>
            </div>
          )}

          <dl className="product-meta">
            {specs.map(([label, value]) => (
              <div key={label} style={{ display: "contents" }}>
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>

          <h2>Customer Reviews</h2>
          {reviews.length === 0 && <p><LocalizedText>{"No reviews yet."}</LocalizedText></p>}
          <ul className="review-list">
            {reviews.map((r) => (
              <li key={r.id}>
                <strong>{r.user_name}</strong> — {"★".repeat(r.rating)}
                <p>{r.body}</p>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {relatedProducts.length > 0 && (
        <section className="callout">
          <div className="rail-header">
            <h2>You may also like</h2>
            <Link to="/guides">Hair Care &amp; Buying Guide →</Link>
          </div>
          <div className="product-grid">
            {relatedProducts.map((p) => <ProductCard key={p.id} product={p} />)}
          </div>
        </section>
      )}

      {lightboxOpen && activeImageMedia && (
        <div
          className="lightbox-overlay"
          role="dialog"
          aria-modal="true"
          onClick={() => setLightboxOpen(false)}
        >
          <img src={activeImageMedia.url} alt={product.name} onClick={(e) => e.stopPropagation()} />
        </div>
      )}
    </div>
  );
}
