import { useState } from "react";
import { Link } from "react-router";
import { apiClient } from "../../lib/apiClient";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const { error: apiError } = await apiClient.POST("/auth/forgot-password", {
        body: { email: email.trim() },
      });
      if (apiError) throw new Error("Could not submit reset request.");
      setSubmitted(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not process request.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="page narrow">
      <h1>Reset Password</h1>
      {submitted ? (
        <div className="callout">
          <p>
            If an account exists for <strong>{email}</strong>, password reset instructions have been sent.
          </p>
          <p className="muted">Check your inbox for your reset token and link.</p>
          <div className="link-row" style={{ marginTop: "1rem" }}>
            <Link className="button-link" to="/reset-password">Enter Reset Token</Link>
            <Link to="/login">Back to Sign in</Link>
          </div>
        </div>
      ) : (
        <form onSubmit={(e) => void handleSubmit(e)} className="auth-form">
          <p className="muted">Enter the email address for your Hiar Business account.</p>
          <label>
            <LocalizedText>{"Email"}</LocalizedText><input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          </label>
          {error && <p className="error">{error}</p>}
          <button type="submit" disabled={submitting}>
            {submitting ? "Sending..." : "Send Reset Link"}
          </button>
          <p className="muted">
            Remembered it? <Link to="/login"><LocalizedText>{"Sign in"}</LocalizedText></Link>
          </p>
        </form>
      )}
    </div>
  );
}
