# Data Privacy Notice

This document describes what personal data Hiar Business collects, why, how long
it is kept, and how a customer can exercise their data rights. It is written to
be published as the `/privacy` page content and kept in sync with it.

## What we collect

| Data | Why we collect it | Where it lives |
|---|---|---|
| Name, email, password (hashed) | Account creation, login | `users` table (`password_hash` is bcrypt-hashed, never stored or logged in plaintext) |
| Shipping address, phone number | Delivering orders, customs declarations | `orders.shipping_address` (JSON), snapshotted per order |
| Order and payment history | Fulfilling orders, support, accounting | `orders`, `order_items`, `payments` |
| M-Pesa phone number | Initiating M-Pesa STK push payments | Passed to Daraja; callback metadata is stored on the payment until redacted during approved account erasure |
| Bank transfer proof of payment (optional upload) | Manually reconciling bank transfers | `payments.proof_of_payment_url` |
| Product reviews | Displayed publicly on product pages after admin approval | `reviews` |
| Admin/warehouse/ops action history | Security, dispute resolution, accountability | `audit_logs`, `order_status_history` |
| **Non-account ("external shipment") customer name, phone, and optional email** | A customer who bought from a Vietnamese supplier outside the platform (e.g. WhatsApp/Facebook) still needs their parcel tracked through Cherubim warehouse, consolidation, and Kenya customs | `external_shipments.customer_name` / `.customer_phone` / `.customer_email`, captured by warehouse staff at intake - no `users` row is created for this person, since they never register an account |
| **Package photos, weight/dimensions, QC notes** | Verifying condition on arrival, resolving damage/loss disputes | `packages.photo_urls` / `packages.photo_public_ids` (media provider), `packages.weight_grams`/`length_cm`/`width_cm`/`height_cm`, `packages.notes` |
| **Customs declaration data** (HS code, declared value, duty/VAT) | Legally required for clearing goods through Kenyan customs | `customs_declarations` |
| **Operational exceptions** (damage, loss, customs queries, mismatches) | Tracking and resolving fulfilment problems | `ops_exceptions` (polymorphic `entity_type`/`entity_id`, same pattern as `audit_logs`) |

We do not collect payment card numbers - M-Pesa and bank transfer are handled by
Safaricom and the customer's own bank respectively.

### Warehouse shipping labels are deliberately de-identified

A physical label printed at the Vietnam warehouse (`services/packages.py::build_label`)
never carries a customer's full name - only a masked form (`mask_customer_name`,
e.g. "Jane Doe" → "Jane D."), the tracking number, and destination city/country.
This applies identically to platform-order packages and external-shipment
packages. The full name only ever appears inside the authenticated admin/
warehouse portal, never on paper that travels with the parcel.

### The public tracking page and customer-facing timeline

`GET /track/{tracking_number}` (`routers/tracking.py`) and the `TrackingEvent`
timeline it renders are intentionally free of PII beyond what the tracking
number's holder already knows: package/consolidation status, location
strings ("Vietnam", "Kenya", free-text transit updates), and event labels. No
endpoint resolves a tracking number back to a name, phone number, or address
without authentication as the order's owner (platform orders) or admin/
warehouse/ops role (external shipments, which have no "owner" login at all).

## Retention

The application does not configure a data-retention schedule. The business
must define periods and lawful bases for each record type with qualified
counsel. `audit_logs` and `ops_exceptions` currently have no automatic expiry.

## Data subject rights

Signed-in customers can submit an account erasure request from the
application or `POST /account/erasure-request`. A strict admin reviews it at
`/admin/privacy/requests`; the decision and reason are audit-logged. The admin
can retain the record with a documented basis or fulfill the request. On
fulfillment, the system deactivates and pseudonymizes the account, removes saved
addresses, redacts the customer's order address, review text, chat content,
payment callback payload, proof-upload link, and package photos, and revokes
access and refresh sessions. New warehouse photos retain the media asset ID so the media
provider can delete the underlying file. Photos uploaded before this change
have no stored asset ID and require a one-time media-provider cleanup review.
Order, payment, shipment, tracking, and audit records remain
available in de-identified form. This application workflow does not set a legal
retention period; an operator must define retention and review obligations with
qualified counsel before acting on a request.

Customers can also contact support for:
- **Access** - a copy of their account, order, payment, and (for external
  shipments) shipment-intake data.
- **Correction** - of inaccurate profile, address, or external-shipment
  contact data.

People without an account can request erasure of an external-shipment record
from the form on `/privacy`. They provide the parcel tracking number and the
same phone number or email recorded at intake. When those details match, the
system sends an eight-digit code to that recorded contact. Codes expire after
10 minutes and allow up to five attempts. The public response does not confirm
whether a shipment or contact matched. The verified request then appears in
the same reviewed admin queue as account requests.

Used and expired verification challenges are removed hourly by the background
worker. The public API also prunes stale challenge rows when a new request is
started.

An admin must record a decision and reason. Retaining data requires a future
review date; the shipment is then marked privacy-restricted, its contact fields
are hidden from non-admin warehouse users, and automated WhatsApp status
messages are suppressed. Erasure is blocked while a shipment is in progress;
staff must retain only the information needed for delivery, document the basis,
and review it again after delivery or cancellation. When approved after
delivery or cancellation, the application redacts shipment contact/reference
fields, package notes and photos, free-text tracking notes/locations, package
exception descriptions, and package customs notes. It attempts to delete
Cloudinary photo assets and keeps a retryable cleanup record if a deletion
fails.

The application cannot erase copies held by freight carriers, customs
authorities, Meta/WhatsApp, email providers, or database backups. A fulfilled
external-shipment request therefore remains flagged for operator follow-up;
the operator must check the applicable provider and backup procedures and
record completion in the admin queue. The system does not apply a fixed
retention period or automatically delete data based on a legal assumption.

## Third parties data is shared with

- **Safaricom (Daraja API)** - phone number and amount, to process M-Pesa payments.
- **Cloudinary** - product images, and package condition/QC photos captured at
  the warehouse (no other personal data embedded in those photos beyond what
  is visible in the image itself).
- **Resend** (email) and **Twilio** (WhatsApp) - contact details needed to
  send the notification in question: supplier phone/email for new-order
  alerts, and customer/external-shipment phone number for order-status,
  package-received, and customs-cleared updates (`app/services/notifications/`).
- Suppliers themselves never receive customer names, addresses, or contact
  information - only what is needed to produce the order (product, variant,
  quantity), per the managed-marketplace model.
- Freight carriers and Kenyan customs authorities receive only what is legally
  required to move and clear a shipment (declared value, HS code, consignee
  name/destination) - never account credentials or payment details.

## Security measures

- Passwords are hashed with bcrypt, never stored or logged in plaintext.
- Staff and supplier MFA secrets are encrypted at rest with `MFA_ENCRYPTION_KEY`;
  TOTP codes are replay-protected and recovery codes are one-time. An admin
  reset of another user's enrollment requires an audited reason and revokes
  all access and refresh sessions. Production admin management keeps at least
  two active MFA-enabled administrators. The sole-admin emergency process is
  documented in `docs/ADMIN_MFA_RECOVERY.md` and uses the protected deployment
  control plane rather than an application login bypass.
- Role-based access control restricts admin/staff/warehouse/Kenya-ops-only
  data to those roles, at the operation level (`app/core/permissions.py`) as
  well as the endpoint-role level (`app/core/deps.py`) - see
  `docs/VNKE_ROADMAP.md` Phase 4/11 for why both layers exist.
- Login and payment-initiation endpoints are rate-limited (see
  `app/core/rate_limit.py`).
- Admin/warehouse/ops mutations are recorded in an audit log (see
  `app/services/audit.py::log_audit`), and operational problems are tracked
  in a dedicated exceptions table rather than left as untracked notes.

This notice is a starting point, not legal advice - have it reviewed against
the specific data protection law that applies to your customers (e.g. Kenya's
Data Protection Act, or GDPR if serving EU residents) before relying on it.
