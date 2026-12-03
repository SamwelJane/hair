import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "../../lib/apiClient";
import { useLocale } from "../../lib/i18n/useLocale";

const PAGE_LOAD_TIME = Date.now();

export function AdminPrivacyRequestsPage() {
  const { t } = useLocale();
  const queryClient = useQueryClient();
  const [now, setNow] = useState(PAGE_LOAD_TIME);
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [reviewDates, setReviewDates] = useState<Record<string, string>>({});
  const [cleanupNotes, setCleanupNotes] = useState<Record<string, string>>({});
  const [errorMessage, setErrorMessage] = useState("");
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 60_000);
    return () => window.clearInterval(timer);
  }, []);
  const { data: requests, isLoading } = useQuery({
    queryKey: ["admin-privacy-requests"],
    queryFn: async () => {
      const { data, error } = await apiClient.GET("/admin/privacy/requests", {});
      if (error) throw error;
      return data;
    },
  });
  const resolve = useMutation({
    mutationFn: async ({ id, decision }: { id: string; decision: "retain" | "fulfill" }) => {
      const resolution_note = notes[id]?.trim() ?? "";
      if (resolution_note.length < 10) throw new Error(t("Enter at least 10 characters explaining the decision."));
      const date = reviewDates[id];
      if (decision === "retain" && !date) throw new Error(t("Choose a date to review retained data again."));
      const review_again_at = decision === "retain" ? new Date(`${date}T23:59:59`).toISOString() : null;
      const { error } = await apiClient.POST("/admin/privacy/requests/{request_id}/resolve", {
        params: { path: { request_id: id } },
        body: { decision, resolution_note, review_again_at },
      });
      if (error) throw new Error(t("The request could not be resolved. Refresh and review its current status."));
    },
    onSuccess: () => {
      setErrorMessage("");
      void queryClient.invalidateQueries({ queryKey: ["admin-privacy-requests"] });
      void queryClient.invalidateQueries({ queryKey: ["admin-users"] });
    },
    onError: (error) => setErrorMessage(error.message),
  });
  const completeCleanup = useMutation({
    mutationFn: async (id: string) => {
      const note = cleanupNotes[id]?.trim() ?? "";
      if (note.length < 10) throw new Error(t("Record which external processor follow-up was completed."));
      const { error } = await apiClient.POST("/admin/privacy/requests/{request_id}/processor-cleanup", {
        params: { path: { request_id: id } },
        body: { note },
      });
      if (error) throw new Error(t("Could not record processor cleanup. Refresh and try again."));
    },
    onSuccess: () => {
      setErrorMessage("");
      void queryClient.invalidateQueries({ queryKey: ["admin-privacy-requests"] });
    },
    onError: (error) => setErrorMessage(error.message),
  });
  const retryMediaCleanup = useMutation({
    mutationFn: async (id: string) => {
      const { error } = await apiClient.POST("/admin/privacy/requests/{request_id}/media-cleanup", {
        params: { path: { request_id: id } },
      });
      if (error) throw new Error(t("Could not retry photo cleanup. Refresh and try again."));
    },
    onSuccess: () => {
      setErrorMessage("");
      void queryClient.invalidateQueries({ queryKey: ["admin-privacy-requests"] });
    },
    onError: (error) => setErrorMessage(error.message),
  });

  return (
    <div className="page">
      <h1>{t("Privacy erasure requests")}</h1>
      <p>{t("Review each request against the approved retention rules. Do not put personal contact details in review notes. A parcel in transit cannot be erased through this workflow; retain only what is needed, record the basis, and set a review date.")}</p>
      {errorMessage && <p role="alert" className="form-error">{errorMessage}</p>}
      {isLoading ? <p>{t("Loading requests...")}</p> : requests?.length ? (
        <div className="table-scroll">
          <table className="page-table">
            <thead><tr><th>{t("Subject")}</th><th>{t("Requested")}</th><th>{t("Status")}</th><th>{t("Review note")}</th><th>{t("Decision and follow-up")}</th></tr></thead>
            <tbody>{requests.map((request) => {
              const reviewIsDue = request.status === "RETAINED" && request.review_again_at !== null && new Date(request.review_again_at).getTime() <= now;
              const canReview = request.status === "PENDING" || reviewIsDue;
              return (
              <tr key={request.id}>
                <td>{request.subject_type === "external_shipment"
                  ? <>{t("External shipment")}<br /><small>{request.external_shipment_tracking_number}</small></>
                  : <>{request.user_name}<br /><small>{request.user_email}</small></>}</td>
                <td>{new Date(request.requested_at).toLocaleString()}</td>
                <td>{request.status}{request.reviewed_at ? <><br /><small>{new Date(request.reviewed_at).toLocaleString()}</small></> : null}
                  {request.review_again_at && <><br /><small>{t("Review again:")} {new Date(request.review_again_at).toLocaleDateString()}</small></>}
                  {request.media_cleanup_pending && <p className="form-error">{t("Package photo deletion needs a retry.")}</p>}
                  {request.processor_cleanup_pending && <p className="form-error">{t("External processor follow-up is still open.")}</p>}
                </td>
                <td>{canReview ? <>
                  <textarea aria-label={t("Review note")} rows={3} minLength={10} value={notes[request.id] ?? ""} onChange={(event) => setNotes((current) => ({ ...current, [request.id]: event.target.value }))} />
                </> : request.resolution_note}</td>
                <td>{canReview ? (reviewIsDue ? t("Re-review due") : t("Awaiting review")) : t("Reviewed")}
                  {canReview && <>
                    <label>{t("Review retained data again on")}
                      <input type="date" min={new Date(now).toISOString().slice(0, 10)} value={reviewDates[request.id] ?? ""} onChange={(event) => setReviewDates((current) => ({ ...current, [request.id]: event.target.value }))} />
                    </label>
                    <div style={{ display: "flex", gap: ".5rem", flexWrap: "wrap" }}>
                      <button type="button" disabled={resolve.isPending} onClick={() => resolve.mutate({ id: request.id, decision: "fulfill" })}>{t("Fulfill erasure")}</button>
                      <button type="button" disabled={resolve.isPending || !reviewDates[request.id]} onClick={() => resolve.mutate({ id: request.id, decision: "retain" })}>{t("Retain and restrict")}</button>
                    </div>
                  </>}
                  {request.processor_cleanup_pending && <div className="auth-form">
                    <label>{t("Record external processor follow-up")}
                      <textarea rows={2} minLength={10} value={cleanupNotes[request.id] ?? ""} onChange={(event) => setCleanupNotes((current) => ({ ...current, [request.id]: event.target.value }))} />
                    </label>
                    <button type="button" disabled={completeCleanup.isPending || (cleanupNotes[request.id]?.trim().length ?? 0) < 10} onClick={() => completeCleanup.mutate(request.id)}>{t("Mark processor follow-up complete")}</button>
                  </div>}
                  {request.media_cleanup_pending && <button type="button" disabled={retryMediaCleanup.isPending} onClick={() => retryMediaCleanup.mutate(request.id)}>{t("Retry package photo deletion")}</button>}
                </td>
              </tr>
              );
            })}</tbody>
          </table>
        </div>
      ) : <p>{t("No privacy erasure requests.")}</p>}
    </div>
  );
}
