import { useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { apiClient } from "../lib/apiClient";
import { tokenStore } from "../lib/auth/tokenStore";
import { useCategories, useSuppliers, useTaxonomy } from "../features/catalog/hooks";

const HAIR_CATEGORIES = [
  "BULK_HAIR",
  "EXTENSION",
  "WIG",
  "CLOSURE",
  "FRONTAL",
  "MACHINE_WEFT",
  "ACCESSORY",
  "HAIR_CARE",
  "LACE_ADHESIVE",
] as const;

const STOCK_TYPES = ["READY_TO_SHIP", "MADE_TO_ORDER", "DISCONTINUED"] as const;
const DRAWN_TYPES = ["SINGLE_DRAWN", "DOUBLE_DRAWN", "SUPER_DOUBLE_DRAWN"] as const;
const TEXTURE_CATEGORIES = ["STRAIGHT", "WAVY", "CURLY"] as const;
const ATTACHMENT_TYPES = ["SILK", "TAPE", "CLIP_IN", "PONYTAIL", "NANO_RING"] as const;
const TIP_TYPES = ["I_TIP", "U_TIP", "FLAT_TIP", "V_TIP"] as const;
const WIG_CONSTRUCTIONS = ["LACE_FRONT", "FULL_LACE", "CLOSURE_WIG", "U_PART", "GLUELESS"] as const;

export interface WholesaleTierItem {
  min_qty: number;
  discount_pct: string;
}

export interface SharedVariantItem {
  id: string;
  sku: string;
  length: string | null;
  density: string | null;
  texture: string | null;
  color: string | null;
  price_delta_usd: string;
  stock_qty: number;
  weight_override_grams: number | null;
}

export interface SharedImageItem {
  id: string;
  url: string;
}

export interface SharedProductRecord {
  id: string;
  name: string;
  category_id: string;
  supplier_id?: string;
  description: string;
  country_of_origin?: string;
  customs_hs_code?: string | null;
  base_price_usd: string;
  base_weight_grams: number;
  hair_category: string;
  stock_type: string;
  processing_time_days: number;
  status: string;
  hair_length?: string | null;
  texture?: string | null;
  color?: string | null;
  quality?: string | null;
  accessory_type?: string | null;
  drawn_type?: string | null;
  texture_category?: string | null;
  attachment_type?: string | null;
  tip_type?: string | null;
  wig_construction?: string | null;
  wig_cap_size?: string | null;
  hair_grade?: string | null;
  texture_pattern?: string | null;
  lace_type?: string | null;
  lace_size?: string | null;
  cap_size?: string | null;
  weft_type?: string | null;
  parting_style?: string | null;
  pieces_per_pack?: number | null;
  moq?: number;
  wholesale_tiers?: { min_qty: number; discount_pct: string | number }[];
  pre_plucked?: boolean;
  bleached_knots?: boolean;
  baby_hair?: boolean;
  glueless_elastic_band?: boolean;
  video_url?: string | null;
  video_is_uploaded?: boolean;
  variants?: SharedVariantItem[];
  images?: SharedImageItem[];
}

function extractApiError(err: unknown, fallback: string): string {
  if (typeof err === "object" && err && "detail" in err) {
    const detail = (err as { detail: unknown }).detail;
    if (Array.isArray(detail)) {
      return detail.map((d) => (typeof d === "object" && d && "msg" in d ? String(d.msg) : String(d))).join("; ");
    }
    return String(detail);
  }
  if (err instanceof Error && err.message) return err.message;
  return fallback;
}

function enumLabel(value: string): string {
  return value.replaceAll("_", " ");
}

export function HairProductForm({
  mode,
  productId,
  product,
  onCreated,
}: {
  mode: "admin" | "supplier";
  productId?: string;
  product?: SharedProductRecord;
  onCreated: (newId: string) => void;
}) {
  return (
    <HairProductFormBody
      key={product?.id ?? "new"}
      mode={mode}
      productId={productId}
      product={product}
      onCreated={onCreated}
    />
  );
}

function HairProductFormBody({
  mode,
  productId,
  product,
  onCreated,
}: {
  mode: "admin" | "supplier";
  productId?: string;
  product?: SharedProductRecord;
  onCreated: (newId: string) => void;
}) {
  const isEdit = Boolean(productId);
  const queryClient = useQueryClient();
  const { data: categories } = useCategories();
  const { data: suppliers } = useSuppliers();
  const { data: taxonomy } = useTaxonomy();

  const [name, setName] = useState(product?.name ?? "");
  const [categoryId, setCategoryId] = useState(product?.category_id ?? "");
  const [supplierId, setSupplierId] = useState(product?.supplier_id ?? "");
  const [description, setDescription] = useState(product?.description ?? "");
  const [countryOfOrigin, setCountryOfOrigin] = useState(product?.country_of_origin ?? "VN");
  const [customsHsCode, setCustomsHsCode] = useState(product?.customs_hs_code ?? "");
  const [hairCategory, setHairCategory] = useState(product?.hair_category ?? "WIG");
  const [stockType, setStockType] = useState(product?.stock_type ?? "MADE_TO_ORDER");
  const [basePriceUsd, setBasePriceUsd] = useState(product?.base_price_usd ?? "");
  const [baseWeightGrams, setBaseWeightGrams] = useState(String(product?.base_weight_grams ?? 200));
  const [processingTimeDays, setProcessingTimeDays] = useState(product?.processing_time_days ?? 7);
  const [status, setStatus] = useState<"draft" | "published">(
    (product?.status as "draft" | "published") ?? (mode === "supplier" ? "draft" : "published"),
  );

  // Extended domain fields
  const [hairGrade, setHairGrade] = useState(product?.hair_grade ?? "");
  const [drawnType, setDrawnType] = useState(product?.drawn_type ?? "");
  const [textureCategory, setTextureCategory] = useState(product?.texture_category ?? "");
  const [texturePattern, setTexturePattern] = useState(product?.texture_pattern ?? product?.texture ?? "");
  const [hairLength, setHairLength] = useState(product?.hair_length ?? "");
  const [color, setColor] = useState(product?.color ?? "");
  const [partingStyle, setPartingStyle] = useState(product?.parting_style ?? "");
  const [attachmentType, setAttachmentType] = useState(product?.attachment_type ?? "");
  const [tipType, setTipType] = useState(product?.tip_type ?? "");
  const [weftType, setWeftType] = useState(product?.weft_type ?? "");
  const [wigConstruction, setWigConstruction] = useState(product?.wig_construction ?? "");
  const [laceType, setLaceType] = useState(product?.lace_type ?? "");
  const [laceSize, setLaceSize] = useState(product?.lace_size ?? "");
  const [capSize, setCapSize] = useState(product?.cap_size ?? "");
  const [accessoryType, setAccessoryType] = useState(product?.accessory_type ?? "");
  const [piecesPerPack, setPiecesPerPack] = useState(product?.pieces_per_pack ? String(product.pieces_per_pack) : "");
  const [moq, setMoq] = useState(product?.moq ?? 1);
  const [videoUrl, setVideoUrl] = useState(product?.video_url ?? "");
  const [videoUploaded, setVideoUploaded] = useState(Boolean(product?.video_is_uploaded));
  const [prePlucked, setPrePlucked] = useState(Boolean(product?.pre_plucked));
  const [bleachedKnots, setBleachedKnots] = useState(Boolean(product?.bleached_knots));
  const [babyHair, setBabyHair] = useState(Boolean(product?.baby_hair));
  const [gluelessBand, setGluelessBand] = useState(Boolean(product?.glueless_elastic_band));

  const [tiers, setTiers] = useState<WholesaleTierItem[]>(
    (product?.wholesale_tiers ?? []).map((t) => ({ min_qty: t.min_qty, discount_pct: String(t.discount_pct) })),
  );
  const [newTierQty, setNewTierQty] = useState(3);
  const [newTierPct, setNewTierPct] = useState("5");

  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const isWigLike = hairCategory === "WIG" || hairCategory === "CLOSURE" || hairCategory === "FRONTAL";
  const isWeftOrExtension = hairCategory === "EXTENSION" || hairCategory === "MACHINE_WEFT" || hairCategory === "BULK_HAIR";
  const isAccessoryOrCare = hairCategory === "ACCESSORY" || hairCategory === "HAIR_CARE" || hairCategory === "LACE_ADHESIVE";

  function addTier() {
    if (newTierQty < 2 || Number(newTierPct) <= 0 || Number(newTierPct) > 50) return;
    setTiers((prev) => [...prev.filter((t) => t.min_qty !== newTierQty), { min_qty: newTierQty, discount_pct: newTierPct }]);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setSavedMsg(null);

    const commonFields = {
      name: name.trim(),
      category_id: categoryId,
      description: description.trim(),
      base_price_usd: basePriceUsd,
      base_weight_grams: Number(baseWeightGrams) || 200,
      hair_category: hairCategory as never,
      stock_type: stockType as never,
      processing_time_days: processingTimeDays,
      status,
      hair_grade: (hairGrade || null) as never,
      drawn_type: (drawnType || null) as never,
      texture_category: (textureCategory || null) as never,
      texture_pattern: texturePattern.trim() || null,
      texture: texturePattern.trim() || null,
      hair_length: hairLength.trim() || null,
      color: color.trim() || null,
      parting_style: partingStyle.trim() || null,
      attachment_type: (attachmentType || null) as never,
      tip_type: (tipType || null) as never,
      weft_type: (weftType || null) as never,
      wig_construction: (wigConstruction || null) as never,
      lace_type: (laceType || null) as never,
      lace_size: (laceSize || null) as never,
      cap_size: (capSize || null) as never,
      accessory_type: accessoryType.trim() || null,
      pieces_per_pack: piecesPerPack ? Number(piecesPerPack) : null,
      moq: Number(moq) || 1,
      wholesale_tiers: tiers,
      pre_plucked: prePlucked,
      bleached_knots: bleachedKnots,
      baby_hair: babyHair,
      glueless_elastic_band: gluelessBand,
      video_url: videoUrl.trim() || null,
    };

    try {
      if (mode === "admin") {
        const body = {
          ...commonFields,
          supplier_id: supplierId,
          country_of_origin: countryOfOrigin,
          customs_hs_code: customsHsCode.trim() || null,
        };
        if (isEdit) {
          const { error: err } = await apiClient.PATCH("/admin/products/{product_id}", {
            params: { path: { product_id: productId! } },
            body,
          });
          if (err) throw err;
          void queryClient.invalidateQueries({ queryKey: ["admin-product", productId] });
          void queryClient.invalidateQueries({ queryKey: ["admin-products"] });
          setSavedMsg("Product changes saved.");
        } else {
          const { data, error: err } = await apiClient.POST("/admin/products", { body });
          if (err) throw err;
          void queryClient.invalidateQueries({ queryKey: ["admin-products"] });
          onCreated(data.id);
        }
      } else {
        if (isEdit) {
          const { error: err } = await apiClient.PATCH("/supplier/products/{product_id}", {
            params: { path: { product_id: productId! } },
            body: commonFields,
          });
          if (err) throw err;
          void queryClient.invalidateQueries({ queryKey: ["supplier-product", productId] });
          void queryClient.invalidateQueries({ queryKey: ["supplier-products"] });
          setSavedMsg("Product changes saved.");
        } else {
          const { data, error: err } = await apiClient.POST("/supplier/products", { body: commonFields });
          if (err) throw err;
          void queryClient.invalidateQueries({ queryKey: ["supplier-products"] });
          onCreated(data.id);
        }
      }
    } catch (err) {
      setError(extractApiError(err, "Could not save this product. Check all required fields."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="page narrow">
      <h1>{isEdit ? `Edit: ${product?.name ?? "Product"}` : "New Product"}</h1>
      {mode === "supplier" && !isEdit && (
        <p className="muted">New supplier listings start in Draft status until published by Admin.</p>
      )}

      <form onSubmit={(e) => void handleSubmit(e)} className="auth-form">
        <label>
          Product Name *
          <input required value={name} onChange={(e) => setName(e.target.value)} />
        </label>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.75rem" }}>
          <label>
            Category *
            <select required value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
              <option value="">Select category</option>
              {categories?.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </label>
          <label>
            Hair Product Type *
            <select value={hairCategory} onChange={(e) => setHairCategory(e.target.value)}>
              {HAIR_CATEGORIES.map((h) => <option key={h} value={h}>{enumLabel(h)}</option>)}
            </select>
          </label>
        </div>

        {mode === "admin" && (
          <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr", gap: "0.75rem" }}>
            <label>
              Supplier *
              <select required value={supplierId} onChange={(e) => setSupplierId(e.target.value)}>
                <option value="">Select supplier</option>
                {suppliers?.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
              </select>
            </label>
            <label>
              Origin *
              <input required maxLength={2} value={countryOfOrigin} onChange={(e) => setCountryOfOrigin(e.target.value.toUpperCase())} />
            </label>
          </div>
        )}

        <label>
          Description *
          <textarea required rows={3} value={description} onChange={(e) => setDescription(e.target.value)} />
        </label>

        {mode === "admin" && <label>
          Customs HS code
          <input maxLength={24} placeholder="Broker-verified code, e.g. 6704.20" value={customsHsCode} onChange={(e) => setCustomsHsCode(e.target.value.trim())} />
          <small>Use the classification confirmed for this product by the customs broker.</small>
        </label>}

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "0.75rem" }}>
          <label>
            Supplier Cost / Base USD *
            <input required type="number" step="0.01" min="0.01" value={basePriceUsd} onChange={(e) => setBasePriceUsd(e.target.value)} />
          </label>
          <label>
            Base Weight (g) *
            <input required type="number" min="1" max="50000" value={baseWeightGrams} onChange={(e) => setBaseWeightGrams(e.target.value)} />
          </label>
          <label>
            Lead Time (days)
            <input type="number" min={0} max={90} value={processingTimeDays} onChange={(e) => setProcessingTimeDays(Number(e.target.value))} />
          </label>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "0.75rem" }}>
          <label>
            Availability Type
            <select value={stockType} onChange={(e) => setStockType(e.target.value)}>
              {STOCK_TYPES.map((st) => <option key={st} value={st}>{enumLabel(st)}</option>)}
            </select>
          </label>
          <label>
            Minimum Order Qty (MOQ)
            <input type="number" min={1} max={500} value={moq} onChange={(e) => setMoq(Math.max(1, Number(e.target.value) || 1))} />
          </label>
          <label>
            Pieces / Pack
            <input type="number" min={1} max={500} placeholder="e.g. 7 or 40" value={piecesPerPack} onChange={(e) => setPiecesPerPack(e.target.value)} />
          </label>
        </div>

        {/* Hair Specifications */}
        {!isAccessoryOrCare && (
          <div className="callout">
            <strong style={{ display: "block", marginBottom: "0.5rem" }}>Vietnamese Hair Specifications</strong>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.75rem" }}>
              <label>
                Hair Grade
                <select value={hairGrade} onChange={(e) => setHairGrade(e.target.value)}>
                  <option value="">Unspecified</option>
                  {(taxonomy?.hair_grades ?? []).map((g) => <option key={g} value={g}>{enumLabel(g)}</option>)}
                </select>
              </label>
              <label>
                Drawn Fullness
                <select value={drawnType} onChange={(e) => setDrawnType(e.target.value)}>
                  <option value="">Unspecified</option>
                  {DRAWN_TYPES.map((d) => <option key={d} value={d}>{enumLabel(d)}</option>)}
                </select>
              </label>
              <label>
                Texture Family
                <select value={textureCategory} onChange={(e) => setTextureCategory(e.target.value)}>
                  <option value="">Unspecified</option>
                  {TEXTURE_CATEGORIES.map((t) => <option key={t} value={t}>{enumLabel(t)}</option>)}
                </select>
              </label>
              <label>
                Texture Pattern
                <input list="texture-patterns" placeholder="e.g. Bone Straight" value={texturePattern} onChange={(e) => setTexturePattern(e.target.value)} />
                <datalist id="texture-patterns">
                  {(taxonomy?.texture_patterns ?? []).map((tp) => <option key={tp} value={tp} />)}
                </datalist>
              </label>
              <label>
                Default Length
                <input list="length-list" placeholder='e.g. 22"' value={hairLength} onChange={(e) => setHairLength(e.target.value)} />
                <datalist id="length-list">
                  {(taxonomy?.hair_lengths ?? []).map((hl) => <option key={hl.inches} value={`${hl.inches}"`} />)}
                </datalist>
              </label>
              <label>
                Default Color
                <input list="color-list" placeholder="e.g. Natural Black #1B" value={color} onChange={(e) => setColor(e.target.value)} />
                <datalist id="color-list">
                  {(taxonomy?.hair_colors ?? []).map((hc) => <option key={hc.name} value={hc.name} />)}
                </datalist>
              </label>
            </div>
          </div>
        )}

        {isWeftOrExtension && (
          <div className="callout">
            <strong style={{ display: "block", marginBottom: "0.5rem" }}>Bundle &amp; Extension Details</strong>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "0.75rem" }}>
              <label>
                Weft Type
                <select value={weftType} onChange={(e) => setWeftType(e.target.value)}>
                  <option value="">None / N/A</option>
                  {(taxonomy?.weft_types ?? []).map((w) => <option key={w} value={w}>{enumLabel(w)}</option>)}
                </select>
              </label>
              <label>
                Attachment Type
                <select value={attachmentType} onChange={(e) => setAttachmentType(e.target.value)}>
                  <option value="">None / N/A</option>
                  {ATTACHMENT_TYPES.map((a) => <option key={a} value={a}>{enumLabel(a)}</option>)}
                </select>
              </label>
              <label>
                Keratin Tip Type
                <select value={tipType} onChange={(e) => setTipType(e.target.value)}>
                  <option value="">None / N/A</option>
                  {TIP_TYPES.map((t) => <option key={t} value={t}>{enumLabel(t)}</option>)}
                </select>
              </label>
            </div>
          </div>
        )}

        {isWigLike && (
          <div className="callout">
            <strong style={{ display: "block", marginBottom: "0.5rem" }}>Wig, Closure &amp; Frontal Construction</strong>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.75rem" }}>
              <label>
                Wig Construction
                <select value={wigConstruction} onChange={(e) => setWigConstruction(e.target.value)}>
                  <option value="">None / N/A</option>
                  {WIG_CONSTRUCTIONS.map((w) => <option key={w} value={w}>{enumLabel(w)}</option>)}
                </select>
              </label>
              <label>
                Lace Material
                <select value={laceType} onChange={(e) => setLaceType(e.target.value)}>
                  <option value="">None</option>
                  {(taxonomy?.lace_types ?? []).map((l) => <option key={l} value={l}>{enumLabel(l)}</option>)}
                </select>
              </label>
              <label>
                Lace Size
                <select value={laceSize} onChange={(e) => setLaceSize(e.target.value)}>
                  <option value="">None</option>
                  {(taxonomy?.lace_sizes ?? []).map((l) => <option key={l} value={l}>{enumLabel(l)}</option>)}
                </select>
              </label>
              <label>
                Cap Size
                <select value={capSize} onChange={(e) => setCapSize(e.target.value)}>
                  <option value="">N/A</option>
                  {(taxonomy?.cap_sizes ?? []).map((c) => <option key={c} value={c}>{enumLabel(c)}</option>)}
                </select>
              </label>
              <label>
                Parting Style
                <input list="parting-styles" placeholder="e.g. Free Part" value={partingStyle} onChange={(e) => setPartingStyle(e.target.value)} />
                <datalist id="parting-styles">
                  {(taxonomy?.parting_styles ?? []).map((p) => <option key={p} value={p} />)}
                </datalist>
              </label>
            </div>
            <div className="link-row" style={{ marginTop: "0.75rem", flexWrap: "wrap" }}>
              <label style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
                <input type="checkbox" checked={prePlucked} onChange={(e) => setPrePlucked(e.target.checked)} /> Pre-plucked
              </label>
              <label style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
                <input type="checkbox" checked={bleachedKnots} onChange={(e) => setBleachedKnots(e.target.checked)} /> Bleached knots
              </label>
              <label style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
                <input type="checkbox" checked={babyHair} onChange={(e) => setBabyHair(e.target.checked)} /> Baby hair
              </label>
              <label style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
                <input type="checkbox" checked={gluelessBand} onChange={(e) => setGluelessBand(e.target.checked)} /> Glueless elastic band
              </label>
            </div>
          </div>
        )}

        {isAccessoryOrCare && (
          <label>
            Accessory / Product Type
            <input placeholder="e.g. Lace Glue, Silk Bonnet, Detangling Brush" value={accessoryType} onChange={(e) => setAccessoryType(e.target.value)} />
          </label>
        )}

        {!(mode === "supplier" && videoUploaded) && (
          <label>
            Texture Demo Video URL (Optional)
            <input
              type={videoUrl.startsWith("/uploads/") ? "text" : "url"}
              placeholder="https://..."
              value={videoUrl}
              onChange={(e) => setVideoUrl(e.target.value)}
            />
          </label>
        )}
        {mode === "supplier" && videoUploaded && (
          <p className="muted">An uploaded product video is active. Manage it in Product Media below.</p>
        )}

        {/* Wholesale Volume Tiers */}
        <div className="callout">
          <strong>Wholesale Tier Discounts</strong>
          {tiers.length > 0 && (
            <ul className="order-item-list" style={{ margin: "0.5rem 0" }}>
              {tiers.map((t) => (
                <li key={t.min_qty}>
                  <span>{t.min_qty}+ pcs → {t.discount_pct}% off</span>
                  <button type="button" className="danger" onClick={() => setTiers((prev) => prev.filter((x) => x.min_qty !== t.min_qty))}>
                    Remove
                  </button>
                </li>
              ))}
            </ul>
          )}
          <div className="link-row" style={{ marginTop: "0.5rem" }}>
            <input type="number" min={2} max={500} value={newTierQty} onChange={(e) => setNewTierQty(Number(e.target.value))} style={{ width: "6rem" }} />
            <input type="number" step="0.5" min="1" max="50" value={newTierPct} onChange={(e) => setNewTierPct(e.target.value)} style={{ width: "6rem" }} />
            <span>% off</span>
            <button type="button" onClick={addTier}>Add Tier</button>
          </div>
        </div>

        {(mode === "admin" || isEdit) && (
          <label>
            Listing Status
            <select value={status} onChange={(e) => setStatus(e.target.value as "draft" | "published")}>
              <option value="draft">Draft</option>
              <option value="published">Published</option>
            </select>
          </label>
        )}

        {error && <p className="error">{error}</p>}
        {savedMsg && <p className="success">{savedMsg}</p>}
        <button type="submit" disabled={saving}>
          {saving ? "Saving..." : isEdit ? "Save Changes" : "Create Product"}
        </button>
      </form>

      {isEdit && product && (
        <VariantsAndImagesSection
          mode={mode}
          productId={productId!}
          product={product}
          videoUrl={videoUrl}
          videoUploaded={videoUploaded}
          onVideoChanged={(url, uploaded) => {
            setVideoUrl(url ?? "");
            setVideoUploaded(uploaded);
          }}
        />
      )}
    </div>
  );
}

function VariantsAndImagesSection({
  mode,
  productId,
  product,
  videoUrl,
  videoUploaded,
  onVideoChanged,
}: {
  mode: "admin" | "supplier";
  productId: string;
  product: SharedProductRecord;
  videoUrl: string;
  videoUploaded: boolean;
  onVideoChanged: (url: string | null, uploaded: boolean) => void;
}) {
  const queryClient = useQueryClient();
  const [sku, setSku] = useState("");
  const [length, setLength] = useState("");
  const [color, setColor] = useState("");
  const [texture, setTexture] = useState("");
  const [density, setDensity] = useState("");
  const [priceDelta, setPriceDelta] = useState("0");
  const [stockQty, setStockQty] = useState(0);
  const [weightOverride, setWeightOverride] = useState("");
  const [variantError, setVariantError] = useState<string | null>(null);

  const [files, setFiles] = useState<File[]>([]);
  const imageInputRef = useRef<HTMLInputElement>(null);
  const [uploadingImage, setUploadingImage] = useState(false);
  const [imageError, setImageError] = useState<string | null>(null);
  const [videoFile, setVideoFile] = useState<File | null>(null);
  const videoInputRef = useRef<HTMLInputElement>(null);
  const [uploadingVideo, setUploadingVideo] = useState(false);
  const [videoError, setVideoError] = useState<string | null>(null);
  const [deletingVideo, setDeletingVideo] = useState(false);

  const cacheKey = mode === "admin" ? ["admin-product", productId] : ["supplier-product", productId];
  const baseApiPath = mode === "admin" ? "/admin/products" : "/supplier/products";
  const imageLimit = mode === "supplier" ? 4 : 8;
  const imageCount = product.images?.length ?? 0;

  function invalidate() {
    void queryClient.invalidateQueries({ queryKey: cacheKey });
  }

  async function addVariant(e: React.FormEvent) {
    e.preventDefault();
    setVariantError(null);
    const body = {
      sku: sku.trim(),
      length: length.trim() || undefined,
      color: color.trim() || undefined,
      texture: texture.trim() || undefined,
      density: density.trim() || undefined,
      price_delta_usd: priceDelta || "0",
      stock_qty: stockQty,
      weight_override_grams: weightOverride ? Number(weightOverride) : undefined,
    };

    const { error } =
      mode === "admin"
        ? await apiClient.POST("/admin/products/{product_id}/variants", { params: { path: { product_id: productId } }, body })
        : await apiClient.POST("/supplier/products/{product_id}/variants", { params: { path: { product_id: productId } }, body });

    if (error) {
      setVariantError(extractApiError(error, "Could not add variant."));
      return;
    }
    setSku("");
    setLength("");
    setColor("");
    setTexture("");
    setDensity("");
    setPriceDelta("0");
    setStockQty(0);
    setWeightOverride("");
    invalidate();
  }

  async function updateStock(variant: SharedVariantItem, quantity: number) {
    setVariantError(null);
    const body = {
      sku: variant.sku,
      length: variant.length ?? undefined,
      density: variant.density ?? undefined,
      texture: variant.texture ?? undefined,
      color: variant.color ?? undefined,
      price_delta_usd: variant.price_delta_usd,
      stock_qty: Math.max(0, quantity),
      weight_override_grams: variant.weight_override_grams ?? undefined,
    };
    const { error } =
      mode === "admin"
        ? await apiClient.PATCH("/admin/products/{product_id}/variants/{variant_id}", {
            params: { path: { product_id: productId, variant_id: variant.id } },
            body,
          })
        : await apiClient.PATCH("/supplier/products/{product_id}/variants/{variant_id}", {
            params: { path: { product_id: productId, variant_id: variant.id } },
            body,
          });
    if (error) {
      setVariantError(extractApiError(error, "Could not update variant stock."));
      return;
    }
    invalidate();
  }

  async function deleteVariant(variantId: string) {
    setVariantError(null);
    const { error } =
      mode === "admin"
        ? await apiClient.DELETE("/admin/products/{product_id}/variants/{variant_id}", {
            params: { path: { product_id: productId, variant_id: variantId } },
          })
        : await apiClient.DELETE("/supplier/products/{product_id}/variants/{variant_id}", {
            params: { path: { product_id: productId, variant_id: variantId } },
          });
    if (error) {
      setVariantError(extractApiError(error, "Could not delete variant."));
      return;
    }
    invalidate();
  }

  async function uploadImage(e: React.FormEvent) {
    e.preventDefault();
    if (!files.length) return;
    if (files.some((selected) => selected.size > 5 * 1024 * 1024)) {
      setImageError("Each image must be 5 MB or smaller.");
      return;
    }
    if (imageCount + files.length > imageLimit) {
      setImageError(`You can upload ${Math.max(0, imageLimit - imageCount)} more image(s).`);
      return;
    }
    setUploadingImage(true);
    setImageError(null);
    let uploadedCount = 0;
    try {
      for (const selected of files) {
        const formData = new FormData();
        formData.append("file", selected);
        const token = tokenStore.getState().accessToken;
        const res = await fetch(`${tokenStore.apiBaseUrl}${baseApiPath}/${productId}/images`, {
          method: "POST",
          headers: token ? { Authorization: `Bearer ${token}` } : {},
          body: formData,
        });
        if (!res.ok) {
          const body = await res.json().catch(() => null);
          throw new Error(body?.detail ?? "Image upload failed.");
        }
        uploadedCount += 1;
      }
      setFiles([]);
      if (imageInputRef.current) imageInputRef.current.value = "";
      invalidate();
    } catch (err) {
      const detail = extractApiError(err, "Image upload failed.");
      setFiles(files.slice(uploadedCount));
      if (imageInputRef.current) imageInputRef.current.value = "";
      if (uploadedCount > 0) invalidate();
      setImageError(
        uploadedCount > 0
          ? `${uploadedCount} image(s) uploaded; the remaining upload failed: ${detail}`
          : detail,
      );
    } finally {
      setUploadingImage(false);
    }
  }

  async function deleteImage(imageId: string) {
    setImageError(null);
    const { error } =
      mode === "admin"
        ? await apiClient.DELETE("/admin/products/{product_id}/images/{image_id}", {
            params: { path: { product_id: productId, image_id: imageId } },
          })
        : await apiClient.DELETE("/supplier/products/{product_id}/images/{image_id}", {
            params: { path: { product_id: productId, image_id: imageId } },
          });
    if (error) {
      setImageError(extractApiError(error, "Could not remove image."));
      return;
    }
    invalidate();
  }

  async function uploadVideo(e: React.FormEvent) {
    e.preventDefault();
    if (!videoFile) return;
    if (videoFile.size > 100 * 1024 * 1024) {
      setVideoError("The video must be 100 MB or smaller.");
      return;
    }
    setUploadingVideo(true);
    setVideoError(null);
    try {
      const formData = new FormData();
      formData.append("file", videoFile);
      const token = tokenStore.getState().accessToken;
      const res = await fetch(`${tokenStore.apiBaseUrl}/supplier/products/${productId}/video`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: formData,
      });
      const body = await res.json().catch(() => null);
      if (!res.ok) throw new Error(body?.detail ?? "Video upload failed.");
      onVideoChanged(body.video_url ?? null, Boolean(body.video_is_uploaded));
      setVideoFile(null);
      if (videoInputRef.current) videoInputRef.current.value = "";
      invalidate();
    } catch (err) {
      setVideoError(extractApiError(err, "Video upload failed."));
    } finally {
      setUploadingVideo(false);
    }
  }

  async function deleteVideo() {
    setDeletingVideo(true);
    setVideoError(null);
    const { error } = await apiClient.DELETE("/supplier/products/{product_id}/video", {
      params: { path: { product_id: productId } },
    });
    setDeletingVideo(false);
    if (error) {
      setVideoError(extractApiError(error, "Could not remove product video."));
      return;
    }
    onVideoChanged(null, false);
    invalidate();
  }

  return (
    <>
      <div className="callout">
        <h2>Images ({imageCount} / {imageLimit})</h2>
        <div className="link-row" style={{ flexWrap: "wrap" }}>
          {product.images?.map((img) => (
            <div key={img.id} style={{ display: "flex", flexDirection: "column", gap: "0.35rem", alignItems: "center" }}>
              <img src={img.url} alt="" style={{ width: 96, height: 96, objectFit: "cover", borderRadius: 6 }} />
              <button type="button" className="danger" onClick={() => void deleteImage(img.id)}>Remove</button>
            </div>
          ))}
        </div>
        <form onSubmit={(e) => void uploadImage(e)} className="link-row" style={{ marginTop: "0.75rem" }}>
          <input
            ref={imageInputRef}
            type="file"
            accept="image/jpeg,image/png,image/webp,image/gif"
            multiple
            disabled={imageCount >= imageLimit || uploadingImage}
            onChange={(e) => {
              const selected = Array.from(e.target.files ?? []);
              setImageError(null);
              setFiles(selected);
              if (imageCount + selected.length > imageLimit) {
                setImageError(`You can upload ${Math.max(0, imageLimit - imageCount)} more image(s).`);
              }
            }}
          />
          <button type="submit" disabled={!files.length || imageCount >= imageLimit || uploadingImage}>
            {uploadingImage ? "Uploading..." : "Upload Images"}
          </button>
        </form>
        <p className="muted">JPEG, PNG, WebP, or GIF. Up to 5 MB each.</p>
        {imageError && <p className="error">{imageError}</p>}
      </div>

      {mode === "supplier" && (
        <div className="callout">
          <h2>Product Video (one clip, up to 6 seconds)</h2>
          {videoUploaded && videoUrl && (
            <video
              src={videoUrl.startsWith("/uploads/") ? `${tokenStore.apiBaseUrl}${videoUrl}` : videoUrl}
              controls
              playsInline
              preload="metadata"
              style={{ display: "block", width: "min(100%, 480px)", maxHeight: 320, marginBottom: "0.75rem" }}
            />
          )}
          {!videoUploaded && videoUrl && (
            <p>External video URL is active. Uploading a clip will replace it.</p>
          )}
          <form onSubmit={(e) => void uploadVideo(e)} className="link-row" style={{ flexWrap: "wrap" }}>
            <input
              ref={videoInputRef}
              type="file"
              accept="video/mp4,video/webm,.mp4,.webm"
              onChange={(e) => setVideoFile(e.target.files?.[0] ?? null)}
            />
            {videoFile && <span>{videoFile.name}</span>}
            <button type="submit" disabled={!videoFile || uploadingVideo}>
              {uploadingVideo ? "Trimming and uploading..." : videoUrl ? "Replace Video" : "Upload Video"}
            </button>
            {videoUrl && (
              <button type="button" className="danger" disabled={deletingVideo} onClick={() => void deleteVideo()}>
                {deletingVideo ? "Removing..." : "Remove Video"}
              </button>
            )}
          </form>
          <p className="muted">Upload MP4 or WebM, up to 100 MB. Longer clips are trimmed to their first 6 seconds.</p>
          {videoError && <p className="error">{videoError}</p>}
        </div>
      )}

      <div className="callout">
        <h2>Variants ({product.variants?.length ?? 0})</h2>
        {variantError && <p className="error">{variantError}</p>}
        <div className="table-scroll">
          <table className="page-table">
            <thead>
              <tr><th>SKU</th><th>Length</th><th>Color</th><th>Density</th><th>Texture</th><th>Price Δ</th><th>Weight (g)</th><th>Stock</th><th /></tr>
            </thead>
            <tbody>
              {product.variants?.map((v) => (
                <tr key={v.id}>
                  <td><code>{v.sku}</code></td>
                  <td>{v.length ?? "-"}</td>
                  <td>{v.color ?? "-"}</td>
                  <td>{v.density ?? "-"}</td>
                  <td>{v.texture ?? "-"}</td>
                  <td>${v.price_delta_usd}</td>
                  <td>{v.weight_override_grams ?? "-"}</td>
                  <td>
                    <input
                      type="number"
                      min={0}
                      defaultValue={v.stock_qty}
                      style={{ width: "4.5rem" }}
                      onBlur={(e) => void updateStock(v, Number(e.target.value))}
                    />
                  </td>
                  <td>
                    <button type="button" className="danger" onClick={() => void deleteVariant(v.id)}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <form onSubmit={(e) => void addVariant(e)} className="link-row" style={{ marginTop: "0.75rem", flexWrap: "wrap" }}>
          <input placeholder="SKU *" required value={sku} onChange={(e) => setSku(e.target.value)} />
          <input placeholder='Length (e.g. 22")' value={length} onChange={(e) => setLength(e.target.value)} />
          <input placeholder="Color" value={color} onChange={(e) => setColor(e.target.value)} />
          <input placeholder="Density (e.g. 180%)" value={density} onChange={(e) => setDensity(e.target.value)} />
          <input placeholder="Texture" value={texture} onChange={(e) => setTexture(e.target.value)} />
          <input placeholder="Price Δ USD" type="number" step="0.01" value={priceDelta} onChange={(e) => setPriceDelta(e.target.value)} />
          <input placeholder="Weight (g)" type="number" min="1" value={weightOverride} onChange={(e) => setWeightOverride(e.target.value)} />
          <input placeholder="Stock" type="number" min="0" value={stockQty} onChange={(e) => setStockQty(Number(e.target.value))} />
          <button type="submit">Add Variant</button>
        </form>
      </div>
    </>
  );
}
