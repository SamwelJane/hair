import { Link } from "react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { guideApi, type GuideRecord } from "./api";
import "./guides.css";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function GuideManagementPage({ admin }: { admin: boolean }) {
  const queryClient = useQueryClient();
  const queryKey = [admin ? "admin-guides" : "supplier-guides"];
  const { data: guides = [], isLoading, error } = useQuery({ queryKey, queryFn: () => admin ? guideApi.adminList() : guideApi.supplierList() });
  const action = useMutation({
    mutationFn: async ({ kind, guide }: { kind: "submit" | "approve" | "reject" | "archive"; guide: GuideRecord }) => {
      if (kind === "submit") return guideApi.submit(guide.id);
      if (kind === "approve") return guideApi.approve(guide.id);
      if (kind === "archive") return guideApi.archive(guide.id);
      const feedback = window.prompt("Share the changes needed before this guide can be approved:");
      if (!feedback) throw new Error("Rejection cancelled. Feedback is required.");
      return guideApi.reject(guide.id, feedback);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey }),
  });

  return (
    <div className="page guide-cms">
      <div className="guide-cms__heading"><div><span className="guide-eyebrow">{admin ? "Content review" : "Supplier resources"}</span><h1>{admin ? "Guides" : "My guides"}</h1><p>{admin ? "Review supplier submissions and publish guides for customers." : "Create practical, photo-led guides and submit them for admin approval."}</p></div><Link to={`/${admin ? "admin" : "supplier"}/guides/new`} className="button-link">+ Create guide</Link></div>
      {isLoading && <p>Loading guides…</p>}
      {error && <p className="form-error">{error.message}</p>}
      {action.error && <p className="form-error">{action.error.message}</p>}
      {!isLoading && guides.length === 0 && <div className="guide-cms__empty"><h2>No guides yet</h2><p>Use the template to create your first guide.</p></div>}
      <div className="guide-cms__list">
        {guides.map((guide) => {
          const translations = guide.translations as Record<string, { title?: string }>;
          const title = translations.en?.title || guide.slug;
          return <article className="guide-cms__row" key={guide.id}>
            <div><span className={`guide-cms__status guide-cms__status--${guide.status.toLowerCase()}`}>{guide.status.replaceAll("_", " ")}</span><h2>{title}</h2><p>/{guide.slug} · {guide.topic.replaceAll("_", " ")}</p>{guide.rejection_note && <p className="guide-cms__feedback">Admin feedback: {guide.rejection_note}</p>}</div>
            <div className="guide-cms__row-actions">{admin || guide.status !== "PENDING_REVIEW" ? <Link to={`/${admin ? "admin" : "supplier"}/guides/${guide.id}`}><LocalizedText>{"Edit"}</LocalizedText></Link> : <span>Awaiting admin review</span>}
              {!admin && ["DRAFT", "REJECTED"].includes(guide.status) && <button type="button" onClick={() => action.mutate({ kind: "submit", guide })}>Submit for review</button>}
              {admin && guide.status === "PENDING_REVIEW" && <><button type="button" onClick={() => action.mutate({ kind: "approve", guide })}>Approve and publish</button><button type="button" onClick={() => action.mutate({ kind: "reject", guide })}>Reject with feedback</button></>}
              {admin && guide.status !== "ARCHIVED" && <button type="button" onClick={() => action.mutate({ kind: "archive", guide })}>Archive</button>}
              {guide.status === "PUBLISHED" && <Link to={`/guides/${guide.slug}`} target="_blank">View live</Link>}
            </div>
          </article>;
        })}
      </div>
    </div>
  );
}

