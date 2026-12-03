import { Link } from "react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { guideApi, type GuideRecord } from "./api";
import "./guides.css";
import { LocalizedText } from "../../lib/i18n/LocalizedText";
import { useLocale } from "../../lib/i18n/useLocale";

export function GuideManagementPage({ admin }: { admin: boolean }) {
  const { t, statusLabel } = useLocale();
  const queryClient = useQueryClient();
  const queryKey = [admin ? "admin-guides" : "supplier-guides"];
  const { data: guides = [], isLoading, error } = useQuery({ queryKey, queryFn: () => admin ? guideApi.adminList() : guideApi.supplierList() });
  const action = useMutation({
    mutationFn: async ({ kind, guide }: { kind: "submit" | "approve" | "reject" | "archive"; guide: GuideRecord }) => {
      if (kind === "submit") return guideApi.submit(guide.id);
      if (kind === "approve") return guideApi.approve(guide.id);
      if (kind === "archive") return guideApi.archive(guide.id);
      const feedback = window.prompt(t("Share the changes needed before this guide can be approved:"));
      if (!feedback) throw new Error(t("Rejection cancelled. Feedback is required."));
      return guideApi.reject(guide.id, feedback);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey }),
  });

  return (
    <div className="page guide-cms">
      <div className="guide-cms__heading"><div><span className="guide-eyebrow">{admin ? t("Content review") : t("Supplier resources")}</span><h1>{admin ? t("Guides") : t("My guides")}</h1><p>{admin ? t("Review supplier submissions and publish guides for customers.") : t("Create practical, photo-led guides and submit them for admin approval.")}</p></div><Link to={`/${admin ? "admin" : "supplier"}/guides/new`} className="button-link">+ {t("Create guide")}</Link></div>
      {isLoading && <p>{t("Loading guides…")}</p>}
      {error && <p className="form-error">{error.message}</p>}
      {action.error && <p className="form-error">{action.error.message}</p>}
      {!isLoading && guides.length === 0 && <div className="guide-cms__empty"><h2>{t("No guides yet")}</h2><p>{t("Use the template to create your first guide.")}</p></div>}
      <div className="guide-cms__list">
        {guides.map((guide) => {
          const translations = guide.translations as Record<string, { title?: string }>;
          const title = translations.en?.title || guide.slug;
          return <article className="guide-cms__row" key={guide.id}>
            <div><span className={`guide-cms__status guide-cms__status--${guide.status.toLowerCase()}`}>{statusLabel(guide.status)}</span><h2>{title}</h2><p>/{guide.slug} · {t(({ CHOOSING: "Choosing", QUALITY: "Quality and fullness", LENGTH_TEXTURE: "Length and texture", FIT: "Lace and fit", CARE: "Care and wear", OTHER: "Other" } as Record<string, string>)[guide.topic] ?? "Other")}</p>{guide.rejection_note && <p className="guide-cms__feedback">{t("Admin feedback")}: {guide.rejection_note}</p>}</div>
            <div className="guide-cms__row-actions">{admin || guide.status !== "PENDING_REVIEW" ? <Link to={`/${admin ? "admin" : "supplier"}/guides/${guide.id}`}><LocalizedText>{"Edit"}</LocalizedText></Link> : <span>{t("Awaiting admin review")}</span>}
              {!admin && ["DRAFT", "REJECTED"].includes(guide.status) && <button type="button" onClick={() => action.mutate({ kind: "submit", guide })}>{t("Submit for review")}</button>}
              {admin && guide.status === "PENDING_REVIEW" && <><button type="button" onClick={() => action.mutate({ kind: "approve", guide })}>{t("Approve and publish")}</button><button type="button" onClick={() => action.mutate({ kind: "reject", guide })}>{t("Reject with feedback")}</button></>}
              {admin && guide.status !== "ARCHIVED" && <button type="button" onClick={() => action.mutate({ kind: "archive", guide })}>{t("Archive")}</button>}
              {guide.status === "PUBLISHED" && <Link to={`/guides/${guide.slug}`} target="_blank">{t("View live")}</Link>}
            </div>
          </article>;
        })}
      </div>
    </div>
  );
}

