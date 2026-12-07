import { apiClient } from "../../lib/apiClient";
import type { SupportedLocale } from "../../lib/i18n/localeStore";

export type LegalDocumentType = "privacy" | "terms";
export type LegalSection = { heading: string; paragraphs: string[]; bullets: string[] };
export type LegalTranslation = { title: string; summary: string; sections: LegalSection[] };
export type LegalTranslations = Record<SupportedLocale, LegalTranslation>;
export type LegalSourceReference = { label: string; url: string };
export type LegalMarket = { country_code: string; country_name: string };
export type LegalRevision = {
  id: string;
  document_type: LegalDocumentType;
  country_code: string;
  version: number;
  status: "DRAFT" | "PUBLISHED" | "SUPERSEDED";
  translations: Partial<LegalTranslations>;
  source_references: LegalSourceReference[];
  effective_date: string | null;
  created_at: string;
  updated_at: string;
  published_at: string | null;
};
export type LegalRevisionWrite = {
  document_type: LegalDocumentType;
  country_code: string;
  translations: Partial<LegalTranslations>;
  source_references: LegalSourceReference[];
  effective_date: string | null;
};

export async function fetchLegalDocument(
  documentType: LegalDocumentType,
  countryCode: string,
  locale: SupportedLocale,
) {
  const { data, error } = await apiClient.GET("/legal/{document_type}", {
    params: { path: { document_type: documentType }, query: { country_code: countryCode, locale } },
  });
  if (error || !data) throw new Error("Legal edition is unavailable");
  return data;
}

export async function fetchLegalRevisions(): Promise<LegalRevision[]> {
  const { data, error } = await apiClient.GET("/admin/legal-documents", {});
  if (error || !data) throw new Error("Could not load legal editions");
  return data as LegalRevision[];
}

export async function fetchLegalMarkets(): Promise<LegalMarket[]> {
  const { data, error } = await apiClient.GET("/admin/legal-documents/markets", {});
  if (error || !data) throw new Error("Could not load active markets");
  return data;
}

export async function saveLegalDraft(payload: LegalRevisionWrite): Promise<LegalRevision> {
  const { data, error } = await apiClient.PUT("/admin/legal-documents", { body: payload });
  if (error || !data) throw new Error("Could not save legal draft");
  return data as LegalRevision;
}

export async function publishLegalDraft(id: string): Promise<LegalRevision> {
  const { data, error } = await apiClient.POST("/admin/legal-documents/{revision_id}/publish", {
    params: { path: { revision_id: id } },
    body: { review_confirmed: true },
  });
  if (error || !data) throw new Error("Could not publish legal edition");
  return data as LegalRevision;
}
