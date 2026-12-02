import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router";
import { apiClient } from "../../lib/apiClient";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

type ExceptionStatus = "OPEN" | "IN_REVIEW" | "RESOLVED";
type RecoveryAction = "NONE" | "REOPEN_PACKAGE" | "APPROVE_WEIGHT" | "CLOSE_ONLY";

const RECOVERY_ACTIONS: { value: RecoveryAction; label: string }[] = [
  { value: "NONE", label: "Close Exception Only (No State Change)" },
  { value: "REOPEN_PACKAGE", label: "Reopen Exception Package → READY FOR CONSOLIDATION" },
  { value: "APPROVE_WEIGHT", label: "Approve Weight Mismatch & Log Override" },
  { value: "CLOSE_ONLY", label: "Confirm Discrepancy Handled" },
];

function ExceptionsQueuePage({ portal }: { portal: "warehouse" | "admin" }) {
  const queryClient = useQueryClient();
  const [statusFilter, setStatusFilter] = useState<"" | ExceptionStatus>("OPEN");
  const [page, setPage] = useState(1);
  const [resolutionDrafts, setResolutionDrafts] = useState<Record<string, string>>({});
  const [recoveryDrafts, setRecoveryDrafts] = useState<Record<string, RecoveryAction>>({});
  const [actionError, setActionError] = useState<string | null>(null);

  const queryKey = ["ops-exceptions", portal, statusFilter, page];

  const { data, isLoading } = useQuery({
    queryKey,
    queryFn: async () => {
      const params = {
        query: {
          status: statusFilter ? (statusFilter as ExceptionStatus) : undefined,
          page,
        },
      };
      const { data: res, error } =
        portal === "admin"
          ? await apiClient.GET("/admin/exceptions", params)
          : await apiClient.GET("/warehouse/exceptions", params);
      if (error) throw error;
      return res;
    },
  });

  const assignMutation = useMutation({
    mutationFn: async (exceptionId: string) => {
      const params = { params: { path: { exception_id: exceptionId } }, body: {} };
      const { error } =
        portal === "admin"
          ? await apiClient.POST("/admin/exceptions/{exception_id}/assign", params)
          : await apiClient.POST("/warehouse/exceptions/{exception_id}/assign", params);
      if (error) throw error;
    },
    onSuccess: () => {
      setActionError(null);
      void queryClient.invalidateQueries({ queryKey: ["ops-exceptions"] });
    },
    onError: (err) => setActionError(String((err as { detail?: unknown })?.detail ?? "Could not assign exception.")),
  });

  const resolveMutation = useMutation({
    mutationFn: async ({
      exceptionId,
      resolution,
      recoveryAction,
    }: {
      exceptionId: string;
      resolution: string;
      recoveryAction: RecoveryAction;
    }) => {
      const opts = {
        params: { path: { exception_id: exceptionId } },
        body: { resolution, recovery_action: recoveryAction },
      };
      const { error } =
        portal === "admin"
          ? await apiClient.POST("/admin/exceptions/{exception_id}/resolve", opts)
          : await apiClient.POST("/warehouse/exceptions/{exception_id}/resolve", opts);
      if (error) throw error;
    },
    onSuccess: () => {
      setActionError(null);
      void queryClient.invalidateQueries({ queryKey: ["ops-exceptions"] });
      void queryClient.invalidateQueries({ queryKey: ["warehouse-dashboard"] });
      void queryClient.invalidateQueries({ queryKey: ["warehouse-packages"] });
    },
    onError: (err) => setActionError(String((err as { detail?: unknown })?.detail ?? "Could not resolve exception.")),
  });

  return (
    <div className="page">
      <h1>Operational Exceptions Queue</h1>
      <p className="muted">
        Track and resolve QC failures, missing/damaged parcels, weight discrepancies, and Kenya customs holds.
      </p>

      <div className="tab-row">
        {(["OPEN", "IN_REVIEW", "RESOLVED", ""] as const).map((s) => (
          <button
            key={s || "ALL"}
            type="button"
            className={`pill-option${statusFilter === s ? " pill-option--active" : ""}`}
            onClick={() => { setStatusFilter(s); setPage(1); }}
          >
            {s ? s.replaceAll("_", " ") : "All Exceptions"}
          </button>
        ))}
      </div>

      {actionError && <p className="error">{actionError}</p>}
      {isLoading && <p>Loading exceptions...</p>}

      <div className="address-list">
        {data?.items.map((ex) => {
          const isOpen = ex.status !== "RESOLVED";
          const resolutionText = resolutionDrafts[ex.id] ?? "";
          const recovery = recoveryDrafts[ex.id] ?? (ex.entity_type === "Package" ? "REOPEN_PACKAGE" : "NONE");
          return (
            <div key={ex.id} className="address-card">
              <div className="link-row" style={{ justifyContent: "space-between", flexWrap: "wrap" }}>
                <div>
                  <strong>{ex.type.replaceAll("_", " ")}</strong>
                  <span className="badge" style={{ marginLeft: "0.5rem" }}>{ex.severity}</span>
                </div>
                <span className="badge">{ex.status.replaceAll("_", " ")}</span>
              </div>

              <p className="muted" style={{ margin: "0.4rem 0" }}>
                Entity: <strong>{ex.entity_type}</strong> (
                {ex.entity_type === "Package" && portal === "warehouse" ? (
                  <Link to={`/warehouse/packages/${ex.entity_id}`}>{ex.entity_id}</Link>
                ) : ex.entity_type === "Consolidation" && portal === "warehouse" ? (
                  <Link to={`/warehouse/consolidations/${ex.entity_id}`}>{ex.entity_id}</Link>
                ) : (
                  <code>{ex.entity_id}</code>
                )}
                ) · Created {new Date(ex.created_at).toLocaleString()}
              </p>

              {ex.description && <p>{ex.description}</p>}
              {ex.owner_name && <p className="muted">Assigned to: <strong>{ex.owner_name}</strong></p>}
              {ex.resolution && (
                <p className="success">
                  Resolution: {ex.resolution} {ex.resolved_at ? `(${new Date(ex.resolved_at).toLocaleString()})` : ""}
                </p>
              )}

              {isOpen && (
                <div style={{ marginTop: "0.75rem", display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                  <div className="link-row">
                    <button
                      type="button"
                      disabled={assignMutation.isPending}
                      onClick={() => assignMutation.mutate(ex.id)}
                    >
                      Claim / Assign to Me
                    </button>
                  </div>
                  <form
                    className="link-row"
                    style={{ flexWrap: "wrap" }}
                    onSubmit={(e) => {
                      e.preventDefault();
                      resolveMutation.mutate({ exceptionId: ex.id, resolution: resolutionText, recoveryAction: recovery });
                    }}
                  >
                    <input
                      required
                      placeholder="Resolution notes..."
                      value={resolutionText}
                      onChange={(e) => setResolutionDrafts((prev) => ({ ...prev, [ex.id]: e.target.value }))}
                      style={{ flex: "1 1 200px" }}
                    />
                    <select
                      value={recovery}
                      onChange={(e) => setRecoveryDrafts((prev) => ({ ...prev, [ex.id]: e.target.value as RecoveryAction }))}
                    >
                      {RECOVERY_ACTIONS.map((a) => (
                        <option key={a.value} value={a.value}>{a.label}</option>
                      ))}
                    </select>
                    <button type="submit" disabled={resolveMutation.isPending || !resolutionText.trim()}>
                      Resolve
                    </button>
                  </form>
                </div>
              )}
            </div>
          );
        })}
        {!isLoading && data?.items.length === 0 && <p className="muted">No exceptions match this filter.</p>}
      </div>

      {data && data.total > data.page_size && (
        <div className="pagination">
          <button type="button" disabled={page === 1} onClick={() => setPage((p) => p - 1)}><LocalizedText>{"Previous"}</LocalizedText></button>
          <span><LocalizedText>{"Page"}</LocalizedText> {page}</span>
          <button type="button" disabled={page * data.page_size >= data.total} onClick={() => setPage((p) => p + 1)}><LocalizedText>{"Next"}</LocalizedText></button>
        </div>
      )}
    </div>
  );
}

export function WarehouseExceptionsPage() {
  return <ExceptionsQueuePage portal="warehouse" />;
}

export function AdminExceptionsPage() {
  return <ExceptionsQueuePage portal="admin" />;
}
