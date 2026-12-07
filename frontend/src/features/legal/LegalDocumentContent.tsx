import { useQuery } from "@tanstack/react-query";
import { useLocale } from "../../lib/i18n/useLocale";
import { fetchLegalDocument, type LegalDocumentType } from "./api";

export function LegalDocumentContent({ documentType }: { documentType: LegalDocumentType }) {
  const { activeCountry, locale, t, formatDate } = useLocale();
  const documentQuery = useQuery({
    queryKey: ["legal-document", documentType, activeCountry.country_code, locale],
    queryFn: () => fetchLegalDocument(documentType, activeCountry.country_code, locale),
  });

  if (documentQuery.isPending) {
    return <p role="status">{t("Loading legal notice...")}</p>;
  }

  if (documentQuery.isError) {
    return (
      <section className="callout" role="status">
        <h1>{t(documentType === "privacy" ? "Privacy Notice" : "Terms of Service")}</h1>
        <h2>{t("Legal edition unavailable")}</h2>
        <p>{t("An approved legal edition for {country} is not available yet. Please contact support.", { country: activeCountry.country_name })}</p>
        <p><a href="mailto:support@hiarbusiness.com">support@hiarbusiness.com</a></p>
      </section>
    );
  }

  const document = documentQuery.data;
  return (
    <article className="legal-document">
      {document.is_global_fallback && (
        <div className="callout legal-document__fallback" role="status">
          <strong>{t("Global interim edition")}</strong>
          <p>{t("A country-specific edition for {country} is not published yet. This global interim edition applies until the local edition is approved.", { country: document.country_name })}</p>
        </div>
      )}
      <header className="legal-document__header">
        <h1>{document.translation.title}</h1>
        <p className="muted">{document.translation.summary}</p>
        <small className="muted">
          {document.country_name} · {t("Version")} {document.version}
          {document.effective_date ? ` · ${t("Effective")}: ${formatDate(document.effective_date)}` : ""}
        </small>
      </header>
      {document.translation.sections.map((section, index) => (
        <section className="callout" key={`${index}-${section.heading}`}>
          <h2>{section.heading}</h2>
          {(section.paragraphs ?? []).map((paragraph, paragraphIndex) => <p key={paragraphIndex}>{paragraph}</p>)}
          {(section.bullets ?? []).length > 0 && <ul>{(section.bullets ?? []).map((bullet, bulletIndex) => <li key={bulletIndex}>{bullet}</li>)}</ul>}
        </section>
      ))}
      {document.source_references.length > 0 && (
        <section className="legal-document__sources">
          <h2>{t("Legal references")}</h2>
          <ul>
            {document.source_references.map((source) => (
              <li key={source.url}><a href={source.url} target="_blank" rel="noreferrer">{source.label}</a></li>
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}
