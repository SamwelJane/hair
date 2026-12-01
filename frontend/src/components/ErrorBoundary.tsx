import { Component, type ErrorInfo, type ReactNode } from "react";

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, message: "" };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error.message || "Unexpected application error." };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("Unhandled UI error:", error, info.componentStack);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="page narrow" style={{ paddingTop: "3rem" }}>
          <div className="callout">
            <h1>Something went wrong</h1>
            <p className="muted">We hit an unexpected rendering issue. Your session and cart remain safe.</p>
            <p className="error" style={{ fontSize: "0.85rem" }}>{this.state.message}</p>
            <div className="link-row" style={{ marginTop: "1rem" }}>
              <button type="button" onClick={() => window.location.reload()}>
                Reload Page
              </button>
              <a className="button-link" href="/">
                Back to Storefront
              </a>
            </div>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
