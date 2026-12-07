import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useLocale } from "../../lib/i18n/useLocale";
import "../guides/guides.css";
import {
  fetchLegalMarkets,
  fetchLegalRevisions,
  publishLegalDraft,
  saveLegalDraft,
  type LegalDocumentType,
  type LegalMarket,
  type LegalRevision,
  type LegalSection,
  type LegalSourceReference,
  type LegalTranslation,
  type LegalTranslations,
} from "./api";

const LANGUAGES = ["en", "fr", "vi"] as const;
const LANGUAGE_LABEL: Record<(typeof LANGUAGES)[number], string> = { en: "English", fr: "Français", vi: "Tiếng Việt" };
const EMPTY_TRANSLATION: LegalTranslation = { title: "", summary: "", sections: [{ heading: "", paragraphs: [""], bullets: [] }] };
const EMPTY_REVISIONS: LegalRevision[] = [];

type EditorState = {
  scopeKey: string;
  translations: LegalTranslations;
  sources: LegalSourceReference[];
  effectiveDate: string;
  reviewConfirmed: boolean;
};

function emptyTranslations(): LegalTranslations {
  return { en: structuredClone(EMPTY_TRANSLATION), fr: structuredClone(EMPTY_TRANSLATION), vi: structuredClone(EMPTY_TRANSLATION) };
}

function today(): string {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
}

export function AdminLegalDocumentsPage() {
  const { t } = useLocale();
  const queryClient = useQueryClient();
  const [documentType, setDocumentType] = useState<LegalDocumentType>("privacy");
  const [countryCode, setCountryCode] = useState("GLOBAL");
  const [activeLocale, setActiveLocale] = useState<(typeof LANGUAGES)[number]>("en");
  const [editedState, setEditedState] = useState<EditorState | null>(null);
  const [notice, setNotice] = useState("");
  const [errorMessage, setErrorMessage] = useState("");

  const marketsQuery = useQuery({ queryKey: ["admin-legal-markets"], queryFn: fetchLegalMarkets });
  const revisionsQuery = useQuery({ queryKey: ["admin-legal-documents"], queryFn: fetchLegalRevisions });
  const revisions = revisionsQuery.data ?? EMPTY_REVISIONS;
  const scopeKey = `${documentType}:${countryCode}`;
  const market = marketsQuery.data?.find((item) => item.country_code === countryCode);
  const currentRecord = useMemo(() => {
    const scoped = revisions
      .filter((item) => item.country_code === countryCode && item.document_type === documentType)
      .sort((a, b) => b.version - a.version);
    return scoped.find((item) => item.status === "DRAFT") ?? scoped.find((item) => item.status === "PUBLISHED");
  }, [countryCode, documentType, revisions]);

  const savedEditorState = useMemo<EditorState>(() => ({
    scopeKey,
    translations: currentRecord ? {
      en: { ...EMPTY_TRANSLATION, ...currentRecord.translations.en },
      fr: { ...EMPTY_TRANSLATION, ...currentRecord.translations.fr },
      vi: { ...EMPTY_TRANSLATION, ...currentRecord.translations.vi },
    } : emptyTranslations(),
    sources: currentRecord?.source_references ?? [],
    effectiveDate: currentRecord?.effective_date ?? today(),
    reviewConfirmed: false,
  }), [currentRecord, scopeKey]);
  const editorState = editedState?.scopeKey === scopeKey ? editedState : savedEditorState;
  const { translations, sources, effectiveDate, reviewConfirmed } = editorState;

  function updateEditorState(patch: Partial<Omit<EditorState, "scopeKey">>) {
    setEditedState((current) => ({
      ...(current?.scopeKey === scopeKey ? current : savedEditorState),
      ...patch,
      scopeKey,
    }));
  }

  const saveMutation = useMutation({
    mutationFn: saveLegalDraft,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["admin-legal-documents"] });
      await queryClient.invalidateQueries({ queryKey: ["legal-document"] });
      updateEditorState({ reviewConfirmed: false });
      setNotice(t("Draft saved. It is not visible to customers until published."));
      setErrorMessage("");
    },
    onError: (error) => setErrorMessage(error.message),
  });
  const publishMutation = useMutation({
    mutationFn: publishLegalDraft,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["admin-legal-documents"] });
      await queryClient.invalidateQueries({ queryKey: ["legal-document"] });
      updateEditorState({ reviewConfirmed: false });
      setNotice(t("Legal edition published."));
      setErrorMessage("");
    },
    onError: (error) => setErrorMessage(error.message),
  });

  function updateTranslation(patch: Partial<LegalTranslation>) {
    updateEditorState({
      reviewConfirmed: false,
      translations: {
        ...translations,
        [activeLocale]: { ...translations[activeLocale], ...patch },
      },
    });
  }

  function updateSection(index: number, patch: Partial<LegalSection>) {
    const active = translations[activeLocale];
    updateTranslation({ sections: active.sections.map((section, itemIndex) => itemIndex === index ? { ...section, ...patch } : section) });
  }

  function updateSource(index: number, patch: Partial<LegalSourceReference>) {
    updateEditorState({
      reviewConfirmed: false,
      sources: sources.map((source, itemIndex) => itemIndex === index ? { ...source, ...patch } : source),
    });
  }

  const payload = {
    document_type: documentType,
    country_code: countryCode,
    translations,
    source_references: sources.filter((source) => source.label.trim() && source.url.trim()),
    effective_date: effectiveDate || null,
  };

  async function saveDraft(): Promise<LegalRevision | undefined> {
    setNotice("");
    setErrorMessage("");
    try {
      return await saveMutation.mutateAsync(payload);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : t("Could not save legal draft."));
      return undefined;
    }
  }

  async function publish() {
    if (!reviewConfirmed) {
      setErrorMessage(t("Confirm that the legal copy and sources have been reviewed."));
      return;
    }
    const draft = await saveDraft();
    if (!draft) return;
    try {
      await publishMutation.mutateAsync(draft.id);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : t("Could not publish legal edition."));
    }
  }

  if (marketsQuery.isPending || revisionsQuery.isPending) return <div className="page"><p>{t("Loading legal editions...")}</p></div>;
  if (marketsQuery.isError || revisionsQuery.isError) return <div className="page"><p className="form-error">{t("Could not load legal editions. Refresh and try again.")}</p></div>;

  const activeTranslation = translations[activeLocale];
  const saving = saveMutation.isPending || publishMutation.isPending;
  const editionStatus = currentRecord?.status ?? "DRAFT";
  const displayedVersion = currentRecord?.version ?? 1;

  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <h1>{t("Legal documents")}</h1>
          <p>{t("Maintain the Privacy Notice and Terms for each active market. Drafts stay private until an admin publishes them.")}</p>
        </div>
      </div>

      <section className="callout">
        <div className="auth-form">
          <div className="form-grid">
            <label>{t("Document")}
              <select value={documentType} onChange={(event) => setDocumentType(event.target.value as LegalDocumentType)}>
                <option value="privacy">{t("Privacy Notice")}</option>
                <option value="terms">{t("Terms of Service")}</option>
              </select>
            </label>
            <label>{t("Market")}
              <select value={countryCode} onChange={(event) => setCountryCode(event.target.value)}>
                {(marketsQuery.data as LegalMarket[]).map((item) => <option key={item.country_code} value={item.country_code}>{item.country_name}</option>)}
              </select>
            </label>
          </div>
          <p className="muted">{t("Status")}: <strong>{t(editionStatus)}</strong> · {t("Version")} {displayedVersion}{market ? ` · ${market.country_code}` : ""}</p>
          {currentRecord?.status === "PUBLISHED" && <p className="muted">{t("Saving edits creates a new draft version. The published edition remains visible until the new version is published.")}</p>}
        </div>
      </section>

      <div className="legal-editor-grid">
        <section className="callout legal-editor">
          <h2>{t("Edit edition")}</h2>
          <div className="guide-cms__locale-tabs" role="tablist" aria-label={t("Legal document language")}>
            {LANGUAGES.map((language) => <button key={language} type="button" role="tab" aria-selected={activeLocale === language} className={activeLocale === language ? "is-active" : ""} onClick={() => setActiveLocale(language)}>{LANGUAGE_LABEL[language]}</button>)}
          </div>
          <div className="auth-form">
            <label>{t("Page title")}<input value={activeTranslation.title} maxLength={180} onChange={(event) => updateTranslation({ title: event.target.value })} /></label>
            <label>{t("Introduction")}<textarea rows={3} value={activeTranslation.summary} maxLength={600} onChange={(event) => updateTranslation({ summary: event.target.value })} /></label>
            {activeTranslation.sections.map((section, index) => (
              <fieldset key={index} className="legal-editor__section">
                <legend>{t("Section")} {index + 1}</legend>
                <label>{t("Heading")}<input value={section.heading} maxLength={180} onChange={(event) => updateSection(index, { heading: event.target.value })} /></label>
                <label>{t("Paragraphs (one per line)")}<textarea rows={5} value={section.paragraphs.join("\n")} onChange={(event) => updateSection(index, { paragraphs: event.target.value.split("\n") })} /></label>
                <label>{t("Optional bullet points (one per line)")}<textarea rows={3} value={section.bullets.join("\n")} onChange={(event) => updateSection(index, { bullets: event.target.value.split("\n") })} /></label>
                <button type="button" className="button-link button-link--outline" onClick={() => updateTranslation({ sections: activeTranslation.sections.filter((_item, itemIndex) => itemIndex !== index) })} disabled={activeTranslation.sections.length <= 1}>{t("Remove section")}</button>
              </fieldset>
            ))}
            <button type="button" className="button-link button-link--outline" onClick={() => updateTranslation({ sections: [...activeTranslation.sections, { heading: "", paragraphs: [""], bullets: [] }] })} disabled={activeTranslation.sections.length >= 30}>{t("Add section")}</button>
          </div>

          <fieldset className="legal-editor__sources">
            <legend>{t("Legal source references")}</legend>
            <p className="muted">{t("Use HTTPS links to official laws, regulators, or authoritative guidance. Starter references are research leads and require review.")}</p>
            {sources.map((source, index) => (
              <div className="auth-form" key={index}>
                <label>{t("Source title")}<input value={source.label} maxLength={240} onChange={(event) => updateSource(index, { label: event.target.value })} /></label>
                <label>{t("HTTPS source URL")}<input type="url" value={source.url} onChange={(event) => updateSource(index, { url: event.target.value })} /></label>
                <button type="button" className="button-link button-link--outline" onClick={() => updateEditorState({ reviewConfirmed: false, sources: sources.filter((_item, itemIndex) => itemIndex !== index) })}>{t("Remove source")}</button>
              </div>
            ))}
            <button type="button" className="button-link button-link--outline" onClick={() => updateEditorState({ reviewConfirmed: false, sources: [...sources, { label: "", url: "" }] })}>{t("Add source")}</button>
          </fieldset>

          <label>{t("Effective date")}<input type="date" value={effectiveDate} onChange={(event) => updateEditorState({ reviewConfirmed: false, effectiveDate: event.target.value })} /></label>
          <label className="legal-editor__review"><input type="checkbox" checked={reviewConfirmed} onChange={(event) => updateEditorState({ reviewConfirmed: event.target.checked })} /> {t("I reviewed this edition and approve publication in all three languages.")}</label>
          {notice && <p role="status" className="success">{notice}</p>}
          {errorMessage && <p role="alert" className="form-error">{errorMessage}</p>}
          <div className="legal-editor__actions">
            <button type="button" className="button-link button-link--outline" disabled={saving} onClick={() => void saveDraft()}>{saving ? t("Saving...") : t("Save draft")}</button>
            <button type="button" disabled={saving || !reviewConfirmed} onClick={() => void publish()}>{publishMutation.isPending ? t("Publishing...") : t("Publish all languages")}</button>
          </div>
        </section>

        <section className="callout legal-editor__preview">
          <h2>{t("Preview")} · {LANGUAGE_LABEL[activeLocale]}</h2>
          <p className="muted">{activeTranslation.title || t("Page title")}</p>
          <p>{activeTranslation.summary || t("Introduction")}</p>
          {activeTranslation.sections.map((section, index) => (
            <section key={index}>
              <h3>{section.heading || `${t("Section")} ${index + 1}`}</h3>
              {section.paragraphs.filter((paragraph) => paragraph.trim()).map((paragraph, paragraphIndex) => <p key={paragraphIndex}>{paragraph}</p>)}
              {section.bullets.some((bullet) => bullet.trim()) && <ul>{section.bullets.filter((bullet) => bullet.trim()).map((bullet, bulletIndex) => <li key={bulletIndex}>{bullet}</li>)}</ul>}
            </section>
          ))}
          {sources.length > 0 && <><h3>{t("Legal references")}</h3><ul>{sources.filter((source) => source.label && source.url).map((source) => <li key={source.url}><a href={source.url} target="_blank" rel="noreferrer">{source.label}</a></li>)}</ul></>}
        </section>
      </div>
    </div>
  );
}
