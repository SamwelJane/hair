import { useState } from "react";
import { Link, useSearchParams } from "react-router";
import { apiClient } from "../../lib/apiClient";

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const [token, setToken] = useState(searchParams.get("token") ?? "");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [done, setDone] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setSubmitting(true);
    try {
      const { error: apiError } = await apiClient.POST("/auth/reset-password", {
        body: { token: token.trim(), password },
      });
      if (apiError) {
        const detail = typeof apiError === "object" && apiError && "detail" in apiError
          ? String((apiError as { detail: unknown }).detail)
          : "Invalid or expired reset token.";
        throw new Error(detail);
      }
      setDone(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reset password.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="page narrow">
      <h1>Choose a New Password</h1>
      {done ? (
        <div className="callout">
          <p>Your password has been updated successfully.</p>
          <Link className="button-link" to="/login">Sign in now</Link>
        </div>
      ) : (
        <form onSubmit={(e) => void handleSubmit(e)} className="auth-form">
          <label>
            Reset Token
            <input
              required
              minLength={64}
              maxLength={64}
              placeholder="Paste the 64-character token from your email"
              value={token}
              onChange={(e) => setToken(e.target.value)}
            />
          </label>
          <label>
            New Password
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          <label>
            Confirm Password
            <input
              type="password"
              required
              minLength={8}
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
            />
          </label>
          {error && <p className="error">{error}</p>}
          <button type="submit" disabled={submitting}>
            {submitting ? "Updating..." : "Update Password"}
          </button>
        </form>
      )}
    </div>
  );
}
