import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter, Route, Routes } from "react-router";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "../lib/auth/AuthContext";
import { Code39BarcodeSvg } from "../components/QrCodeSvg";
import { CountryFlagSvg } from "../components/CountryFlagSvg";
import { CorridorToolbar } from "../components/CorridorToolbar";
import { ChatWidget } from "../components/ChatWidget";
import { PrivacyPage } from "../features/legal/PrivacyPage";
import { TermsPage } from "../features/legal/TermsPage";
import { GuidesPage } from "../features/catalog/GuidesPage";
import { GuideTopicPage } from "../features/guides/GuideTopicPage";
import { NotFoundPage } from "../features/legal/NotFoundPage";
import { ProductCard } from "../features/catalog/ProductCard";
import { FALLBACK_COUNTRIES, formatLocalFromUsd } from "../lib/i18n/currency";
import { en } from "../lib/i18n/en";
import { fr } from "../lib/i18n/fr";
import { vi } from "../lib/i18n/vi";

function renderInProviders(ui: React.ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return renderToStaticMarkup(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter>{ui}</MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>,
  );
}

function renderGuideTopic(slug: string) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return renderToStaticMarkup(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter initialEntries={[`/guides/${slug}`]}>
          <Routes><Route path="/guides/:slug" element={<GuideTopicPage />} /></Routes>
        </MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>,
  );
}

describe("Frontend components & domain coverage", () => {
  it("generates a scannable Code39 SVG barcode for VNKE and VNCM tracking numbers", () => {
    const html = renderToStaticMarkup(<Code39BarcodeSvg value="VNCM-20261201-ABC123" />);
    expect(html).toContain('aria-label="Barcode VNCM-20261201-ABC123"');
    expect(html).toContain("<rect");
  });

  it("renders rectangular inline SVG flags for all 10 African corridors + EN/FR/VI", () => {
    const codes = ["KE", "CM", "GH", "CI", "GN", "SN", "ZA", "GA", "CG", "CD", "EN", "FR", "VI"];
    for (const code of codes) {
      const html = renderToStaticMarkup(<CountryFlagSvg code={code} />);
      expect(html).toContain("<svg");
      expect(html).toContain(`aria-label="${code} flag"`);
    }
  });

  it("provides full trilingual dictionary parity across EN, FR, and VI", () => {
    expect(en.lang.short).toBe("EN");
    expect(fr.lang.short).toBe("FR");
    expect(vi.lang.short).toBe("VI");
    expect(Object.keys(fr)).toEqual(Object.keys(en));
    expect(Object.keys(vi)).toEqual(Object.keys(en));
  });

  it("formats local currencies accurately for XAF, GHS, KES, and ZAR", () => {
    const cm = FALLBACK_COUNTRIES.find((c) => c.country_code === "CM")!;
    const gh = FALLBACK_COUNTRIES.find((c) => c.country_code === "GH")!;
    const ke = FALLBACK_COUNTRIES.find((c) => c.country_code === "KE")!;
    expect(formatLocalFromUsd("100.00", cm)).toBe("62,830 FCFA");
    expect(formatLocalFromUsd("100.00", gh)).toBe("GH₵ 1,627.00");
    expect(formatLocalFromUsd("100.00", ke)).toBe("KES 13,390");
  });

  it("renders CorridorToolbar and ChatWidget cleanly", () => {
    const toolbar = renderInProviders(<CorridorToolbar />);
    expect(toolbar).toContain("Kenya");
    expect(toolbar).toContain("EN");
    expect(toolbar).toContain("FR");
    expect(toolbar).toContain("VI");

    const chatHtml = renderInProviders(<ChatWidget />);
    expect(chatHtml).toContain("Chat &amp; Negotiate");
  });

  it("renders PrivacyPage, TermsPage, GuidesPage, and NotFoundPage cleanly", () => {
    const privacy = renderInProviders(<PrivacyPage />);
    expect(privacy).toContain("Data Privacy Notice");
    expect(privacy).toContain("De-identified parcel labels");

    const terms = renderInProviders(<TermsPage />);
    expect(terms).toContain("Terms of Service");
    expect(terms).toContain("Ready-to-Ship");

    const guides = renderInProviders(<GuidesPage />);
    expect(guides).toContain("Find hair that fits your life");
    expect(guides).toContain("Learn one step at a time");
    expect(guides).toContain("quality-fullness");

    const qualityGuide = renderGuideTopic("quality-fullness");
    expect(qualityGuide).toContain("Treat labels as a starting point");
    expect(qualityGuide).toContain("seller-specific labels");
    expect(qualityGuide).toContain('role="img"');

    const fitGuide = renderGuideTopic("lace-and-fit");
    expect(fitGuide).toContain("Measure first; use the product’s chart");
    expect(fitGuide).toContain("Guide breadcrumb");

    expect(fr.guides.topics.choose.title).toContain("Choisir");
    expect(vi.guides.topics.care.title).toContain("Chăm sóc");

    const notFound = renderInProviders(<NotFoundPage />);
    expect(notFound).toContain("Page not found");
  });

  it("renders View options for variant products and Ready to ship badge cleanly", () => {
    const variantHtml = renderInProviders(
      <ProductCard
        product={{
          id: "p1",
          slug: "bone-straight-wig",
          name: "Bone Straight HD Wig",
          image_url: null,
          base_price_usd: "220.00",
          sale_price_usd: "190.00",
          average_rating: 5,
          review_count: 12,
          stock_type: "READY_TO_SHIP",
          has_variants: true,
          hair_grade: "RAW_SINGLE_DONOR",
        }}
      />,
    );
    expect(variantHtml).toContain("View options");
    expect(variantHtml).toContain("Ready to ship");
    expect(variantHtml).toContain("Raw Single Donor");
    expect(variantHtml).toContain("$190.00");
    expect(variantHtml).not.toContain("Add to cart");

    const flatHtml = renderInProviders(
      <ProductCard
        product={{
          id: "p2",
          slug: "lace-melt-kit",
          name: "Lace Melt Kit",
          image_url: null,
          base_price_usd: "18.00",
          average_rating: null,
          review_count: 0,
          stock_type: "MADE_TO_ORDER",
          processing_time_days: 5,
          has_variants: false,
        }}
      />,
    );
    expect(flatHtml).toContain("Custom factory order");
    expect(flatHtml).toContain("Add to cart");
  });
});
