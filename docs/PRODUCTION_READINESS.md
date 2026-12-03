# Production readiness and market activation

This project is a provider-neutral application. The operator must select and
configure hosting, database, Redis, object storage, email, and WhatsApp providers
for each environment. A deploy is ready only after the checks below pass.

## Deploy sequence

1. Build from a reviewed commit and install locked dependencies for the API,
   web frontend, and mobile app.
2. Provision PostgreSQL and Redis with backups, TLS/private networking, access
   controls, and monitoring. The API and arq worker must share the same Redis.
3. Configure production secrets in the hosting secret manager. Never copy the
   development `.env.example` values into production.
4. Run `alembic upgrade head` online against the target database once as a
   release job. Historical revisions include data backfills that query existing
   rows, so offline `--sql` generation is not supported. Do not run migrations
   independently in every API worker.
5. Deploy the API and the persistent arq worker. Publish the web build with
   `VITE_API_BASE_URL` set to the API origin. Mobile builds use the same API.
6. Require `/health/live` for process liveness and `/health/ready` for traffic
   readiness. The ready probe checks PostgreSQL and Redis.
7. Verify the release against production-like data and provider sandboxes before
   enabling checkout. Keep the prior application image available for rollback;
   take a database backup before migrations that alter or remove data.

## Required production configuration

- `APP_ENV=production`, a unique 32+ character `JWT_SECRET`, a strong
  `META_WHATSAPP_VERIFY_TOKEN`, a persistent Fernet `MFA_ENCRYPTION_KEY`, HTTPS
  `FRONTEND_URL`, HTTPS-only `CORS_ORIGINS`, and Cloudinary credentials
  (production package QC requires photo evidence).
- Privileged accounts must enroll a TOTP authenticator before using supplier,
  admin, or warehouse operations. Recovery codes are single-use. An admin with
  MFA can reset another user's enrollment with an audited reason; admins cannot
  reset their own account. Reset revokes access and refresh sessions. Keep at
  least two active administrators enrolled in MFA; the application blocks
  deactivation if it would leave fewer than two. Follow
  `docs/ADMIN_MFA_RECOVERY.md` for the two-person last-admin procedure and
  rehearse it in the deployment environment before launch. Keep
  `MFA_ENCRYPTION_KEY` stable; changing it without first re-encrypting or
  resetting stored enrollments prevents users signing in.
- External-shipment privacy verification requires a working email provider for
  recorded email addresses and an approved WhatsApp verification template for
  phone numbers. Configure `META_WHATSAPP_PRIVACY_OTP_TEMPLATE` to the exact
  approved template name and verify delivery before enabling public requests.
- Production Daraja credentials, `MPESA_ENV=production`, and a callback URL at
  `/payments/mpesa/callback?token=<MPESA_WEBHOOK_SECRET>`. The secret must be at
  least 32 characters. If Safaricom publishes callback source ranges for the
  selected product, configure `MPESA_ALLOWED_IPS` as an additional control.
- A shared Redis service. Production rate-limited actions fail closed if Redis
  cannot enforce a shared limit.
- Current admin FX rates and a live FX feed. Production rejects FX inputs older
  than `EXCHANGE_RATE_MAX_STALE_HOURS` (24 by default); an admin must refresh
  manual rates when the live feed is unavailable.
- Working email, WhatsApp, and media credentials for the features that are
  enabled. Confirm notification delivery with a controlled order before launch.

## Country activation gate

All ten configured destinations are seeded as **not ready**. Checkout and the
public country list only expose active, approved destinations. Before an admin
approves a market, the system checks for:

- an active destination rule, verified local hub and support contact;
- customer-facing instructions for every configured payment method;
- an admin-reviewed HS code on every published product;
- current sourced tariff rows for every published product HS code; and
- a recorded approval reference.

Saving shipping/payment details or tariffs revokes market readiness. The admin
must review and approve again. Rates and tariff classifications still need
validation by local payment partners, customs brokers, and qualified local
advisers; seed entries are operational placeholders and are not launch evidence.
Enable destinations progressively after that review.

## Payment operations

Kenya M-Pesa STK callbacks are accepted only with the configured secret, the
expected KES amount, and a unique provider receipt. A missing or mismatched
field leaves the payment failed and does not advance the order. The warehouse
admin queue exposes the Daraja checkout reference and provider receipt for
reconciliation.

Other destination mobile money and bank-transfer rails remain manual: record
the provider reference and receipt, reconcile against the merchant account,
then approve through the country payment workflow. Do not mark a payment paid
from a customer screenshot alone. The app does not yet integrate live local
payment APIs outside Kenya.

## Release automation

CI runs Python lint/type checks, upgrades a fresh PostgreSQL database through
all Alembic revisions, and runs backend tests against a database whose name
contains `test`. Web CI regenerates the API client from the running backend,
checks that the generated contract is committed, then runs frontend lint,
build, and Vitest. Keep the test database isolated: the integration fixture
drops and recreates all tables before each test.

## Outstanding launch decisions

Before serving real customers, the business must still choose its hosting
provider, set jurisdiction-specific retention periods and lawful bases with
qualified counsel, verify each destination's actual tariffs/payment contacts,
and confirm the responsible person and response time for privacy requests and
payment disputes. Maintain two active MFA-enabled admins and rehearse the
documented last-admin recovery using the production control plane before
launch. Configure and test the external-shipment verification email/WhatsApp
channels. Erasure decisions remain human-reviewed until counsel approves
jurisdiction-specific retention periods and lawful bases; there is no automatic
retention deletion. Automated deployment and disaster-recovery drills are still
not implemented by the application.
The current web build also emits a chunk-size warning for its ~520 KB minified
main bundle (~163 KB gzip); review the initial-load budget for low-bandwidth
mobile connections before setting the production performance target.
