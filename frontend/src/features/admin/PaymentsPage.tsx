import { useAdminPayments, useConfirmBankTransfer, useRejectBankTransfer } from "./hooks";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function AdminPaymentsPage() {
  const { data, isLoading } = useAdminPayments();
  const confirm = useConfirmBankTransfer();
  const reject = useRejectBankTransfer();

  if (isLoading) return <div className="page"><LocalizedText>{"Loading..."}</LocalizedText></div>;

  return (
    <div className="page">
      <h1>Payments &amp; Proof Verification</h1>

      <h2>Pending Bank Transfer / Paybill Payments</h2>
      <div className="table-scroll">
        <table className="page-table">
          <thead>
            <tr><th><LocalizedText>{"Order"}</LocalizedText></th><th><LocalizedText>{"Customer"}</LocalizedText></th><th><LocalizedText>{"Amount (KES)"}</LocalizedText></th><th><LocalizedText>{"Reference"}</LocalizedText></th><th>Receipt Proof</th><th /></tr>
          </thead>
          <tbody>
            {data?.pending_bank_transfers.map((p) => (
              <tr key={p.id}>
                <td><strong>{p.order_number}</strong></td>
                <td>{p.customer_email}</td>
                <td>KES {Number(p.amount_kes).toLocaleString("en-KE")}</td>
                <td>{p.provider_ref ? <code>{p.provider_ref}</code> : <span className="muted">-</span>}</td>
                <td>
                  {p.proof_of_payment_url ? (
                    <a href={p.proof_of_payment_url} target="_blank" rel="noreferrer">View Receipt ↗</a>
                  ) : (
                    <span className="muted">None uploaded</span>
                  )}
                </td>
                <td className="link-row">
                  <button type="button" disabled={confirm.isPending || reject.isPending} onClick={() => confirm.mutate(p.id)}>
                    Confirm Received
                  </button>
                  <button type="button" className="danger" disabled={confirm.isPending || reject.isPending} onClick={() => reject.mutate(p.id)}>
                    <LocalizedText>{"Reject"}</LocalizedText></button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {data?.pending_bank_transfers.length === 0 && <p>No pending bank transfer payments.</p>}

      <h2>M-Pesa Payments (Automatic)</h2>
      <p className="muted">M-Pesa payments confirm automatically via Safaricom callback — shown for reconciliation.</p>
      <div className="table-scroll">
        <table className="page-table">
          <thead><tr><th><LocalizedText>{"Order"}</LocalizedText></th><th><LocalizedText>{"Customer"}</LocalizedText></th><th><LocalizedText>{"Amount (KES)"}</LocalizedText></th><th><LocalizedText>{"Status"}</LocalizedText></th><th>Checkout reference</th><th>Provider receipt</th></tr></thead>
          <tbody>
            {data?.mpesa_payments.map((p) => (
              <tr key={p.id}>
                <td>{p.order_number}</td>
                <td>{p.customer_email}</td>
                <td>{p.amount_kes}</td>
                <td><span className="badge">{p.status}</span></td>
                <td>{p.provider_ref ?? "-"}</td>
                <td>{p.provider_receipt_number ?? "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2>Recent Bank Transfer History</h2>
      <div className="table-scroll">
        <table className="page-table">
          <thead><tr><th><LocalizedText>{"Order"}</LocalizedText></th><th><LocalizedText>{"Customer"}</LocalizedText></th><th><LocalizedText>{"Amount (KES)"}</LocalizedText></th><th><LocalizedText>{"Status"}</LocalizedText></th><th><LocalizedText>{"Reference"}</LocalizedText></th><th>By</th></tr></thead>
          <tbody>
            {data?.resolved_bank_transfers.map((p) => (
              <tr key={p.id}>
                <td>{p.order_number}</td>
                <td>{p.customer_email}</td>
                <td>{p.amount_kes}</td>
                <td><span className="badge">{p.status}</span></td>
                <td>{p.provider_ref ?? "-"}</td>
                <td>{p.confirmed_by_name ?? "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
