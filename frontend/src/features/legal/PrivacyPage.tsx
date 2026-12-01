import { Link } from "react-router";

export function PrivacyPage() {
  return (
    <div className="page narrow">
      <h1>Data Privacy Notice</h1>
      <p className="muted">
        How Hiar Business collects, uses, protects, and retains personal data across Vietnam-to-Kenya orders and logistics.
      </p>

      <section className="callout">
        <h2>1. What We Collect</h2>
        <div className="table-scroll">
          <table className="page-table">
            <thead>
              <tr><th>Data</th><th>Why We Collect It</th><th>Where It Lives</th></tr>
            </thead>
            <tbody>
              <tr>
                <td>Name, email, password (hashed)</td>
                <td>Account creation, authentication, and order receipts</td>
                <td>Encrypted password hashes; plaintext is never stored or logged</td>
              </tr>
              <tr>
                <td>Shipping address &amp; phone</td>
                <td>Delivery, WhatsApp milestone alerts, and Kenyan customs clearance</td>
                <td>Order snapshot &amp; saved account address book</td>
              </tr>
              <tr>
                <td>M-Pesa phone &amp; bank proofs</td>
                <td>STK Push requests and manual bank transfer verification</td>
                <td>Daraja API transaction refs &amp; secure proof-of-payment uploads</td>
              </tr>
              <tr>
                <td>Parcel QC photos &amp; weight</td>
                <td>Damage verification, condition audits, and dispute resolution</td>
                <td>Vietnam warehouse inspection records</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p className="muted" style={{ marginTop: "0.75rem" }}>
          We never collect or store payment card numbers.
        </p>
      </section>

      <section className="callout">
        <h2>2. Privacy by Design in Fulfilment</h2>
        <ul>
          <li><strong>Supplier isolation:</strong> Factories in Vietnam receive only item specs, quantities, and masked initials — never your full name, phone number, email, or delivery address.</li>
          <li><strong>De-identified parcel labels:</strong> Printed physical air-freight labels show only masked initials (e.g., <code>Jane D.</code>), tracking code, and destination city.</li>
          <li><strong>Public tracking separation:</strong> Public tracking URLs expose logistics milestones only, never personal contact information.</li>
        </ul>
      </section>

      <section className="callout">
        <h2>3. Retention &amp; Your Data Rights</h2>
        <p>
          Order and customs compliance records are retained for 7 years per financial and customs regulations. Signed-in customers can export all personal records anytime from <Link to="/account">My Account → Export My Data</Link> or deactivate their account.
        </p>
        <p className="muted">Contact privacy &amp; support: support@hiarbusiness.com</p>
      </section>
    </div>
  );
}
