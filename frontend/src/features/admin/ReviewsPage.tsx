import { useAdminReviews, useModerateReview } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function AdminReviewsPage() {
  const { data: reviews, isLoading } = useAdminReviews();
  const moderate = useModerateReview();

  if (isLoading) return <div className="page"><LocalizedText>{"Loading..."}</LocalizedText></div>;

  return (
    <div className="page">
      <h1><LocalizedText>{"Reviews"}</LocalizedText></h1>
      <div className="address-list">
        {reviews?.map((r) => (
          <div key={r.id} className="address-card">
            <div className="link-row">
              <strong>{r.product_name}</strong>
              <span>{r.user_name}</span>
              <span className="rating">{"★".repeat(r.rating)}</span>
              <span className="badge">{r.status}</span>
            </div>
            <p className="muted">{r.body}</p>
            {r.status === "pending" && (
              <div className="link-row">
                <button type="button" onClick={() => moderate.mutate({ reviewId: r.id, status: "approved" })}><LocalizedText>{"Approve"}</LocalizedText></button>
                <button type="button" className="danger" onClick={() => moderate.mutate({ reviewId: r.id, status: "rejected" })}><LocalizedText>{"Reject"}</LocalizedText></button>
              </div>
            )}
          </div>
        ))}
        {reviews?.length === 0 && <p><LocalizedText>{"No reviews yet."}</LocalizedText></p>}
      </div>
    </div>
  );
}
