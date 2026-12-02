import { Link } from "react-router";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function TermsPage() {
  return (
    <div className="page narrow">
      <h1>Terms of Service</h1>
      <p className="muted">Commercial, custom manufacturing, cross-border freight, and return terms for Hiar Business Ltd.</p>

      <section className="callout">
        <h2>1. Made-to-Order &amp; Ready-to-Ship Hair</h2>
        <ul>
          <li><strong>Ready-to-Ship items:</strong> Dispatched from our Vietnam partner hub to Cherubim Express warehouse immediately upon payment confirmation.</li>
          <li><strong>Made-to-Order items:</strong> Custom length, density, color, or lace construction requires supplier production lead time (typically 5–14 days) before warehouse QC and air consolidation.</li>
          <li><strong>Wholesale MOQ &amp; Tiers:</strong> Wholesale minimum order quantities and bulk discounts are enforced automatically in your cart and checkout totals.</li>
        </ul>
      </section>

      <section className="callout">
        <h2>2. Landed Pricing, Customs &amp; Currency</h2>
        <p>
          Checkout displays a complete landed breakdown in USD and Kenyan Shillings (KES): product subtotal, $2.00 handling, protective packaging, air freight ($60/kg default unless overridden by country shipping rules), and Kenya customs duty/VAT estimates.
        </p>
      </section>

      <section className="callout">
        <h2>3. Cancellations &amp; Returns</h2>
        <ul>
          <li><strong>Pending Payment orders:</strong> Can be cancelled anytime with zero fee, or expire automatically after 48 hours if unpaid.</li>
          <li><strong>In-Production / Paid orders:</strong> Orders can be cancelled before physical warehouse receipt/export dispatch subject to platform cancellation fees.</li>
          <li><strong>Quality Guarantee:</strong> All hair undergoes physical length, weight, and visual inspection in Vietnam before departure. Unused items with intact lace/tags may request a return within 7 days of Nairobi delivery via <Link to="/account/orders"><LocalizedText>{"Order History"}</LocalizedText></Link>.</li>
        </ul>
      </section>
    </div>
  );
}
