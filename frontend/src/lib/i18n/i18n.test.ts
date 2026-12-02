import { describe, expect, it } from "vitest";
import { formatDate, formatNumber, translateStatus, translateUi } from "@hiar-business/i18n";
import { en } from "./en";
import { fr } from "./fr";
import { vi } from "./vi";

describe("shared locale helpers", () => {
  it("translates common UI labels and keeps fallback text", () => {
    expect(translateUi(fr, "Add to cart")).toBe("Ajouter au panier");
    expect(translateUi(vi, "Add to cart")).toBe("Thêm vào giỏ");
    expect(translateUi(fr, "A supplier authored title")).toBe("A supplier authored title");
  });

  it("translates statuses regardless of dictionary capitalization", () => {
    expect(translateStatus(fr, "SUPPLIER_PROCESSING")).toBe("En préparation chez le fournisseur");
    expect(translateStatus(en, "IN_TRANSIT")).toBe("In transit");
  });

  it("formats dates and numbers with the selected locale", () => {
    expect(formatDate("fr", "2025-12-31T12:00:00Z")).toMatch(/31/);
    expect(formatNumber("fr", 1234.5)).toContain(",");
  });
});
