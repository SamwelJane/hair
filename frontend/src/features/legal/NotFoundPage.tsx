import { Link } from "react-router";

export function NotFoundPage() {
  return (
    <div className="page narrow" style={{ textAlign: "center", paddingTop: "3rem" }}>
      <h1>Page not found</h1>
      <p className="muted">The page you requested could not be found or has moved.</p>
      <div className="link-row" style={{ justifyContent: "center", marginTop: "1rem" }}>
        <Link className="button-link" to="/">Return Home</Link>
        <Link to="/products">Browse Catalog</Link>
      </div>
    </div>
  );
}
