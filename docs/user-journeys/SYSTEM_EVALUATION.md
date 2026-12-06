# System Evaluation and Verification

Companion documents: [USER_JOURNEY_GUIDE.md](USER_JOURNEY_GUIDE.md), [END_TO_END_WORKFLOW.md](END_TO_END_WORKFLOW.md), and the [interactive presentation](index.html).

## Scope

This evaluation covers the four requested operational journeys and their links: Customer, Supplier, Warehouse, and Country Representative. Admin/Staff are included only as supporting roles where the implemented journey relies on their review or permission. This is a repository-based evaluation of the current source, tests, schemas, and route structure; it is not a security certification, external-provider audit, or live production sign-off.

No application code, frontend component, backend logic, API, schema, database record, role permission, dependency, or business process was changed for this documentation exercise.

## What was inspected

- Frontend route tree and portal layouts for storefront, supplier, and the shared Warehouse/Country Rep portal.
- Page components for catalog, checkout, order/account, supplier work, package intake and detail, consolidations, customs, payments, exceptions, and messages.
- FastAPI route handlers, permission dependencies, services, key SQLAlchemy models, status enums, country-scoping logic, and tracking construction.
- Existing backend integration tests for end-to-end fulfillment, supplier orders/products, payment, warehouse packages, external shipments, consolidation, customs, multi-country scope, and public tracking.
- Roadmap notes where they relate to logistics scope.

The test files were read, not executed. The integration suite’s autouse fixture drops and recreates every table and refuses to run unless its database name contains “test”. No isolated test database was confirmed for this documentation task, so executing those tests could risk changing a developer database. No live browser session or connected external carrier/payment account was used.

## Executive view

The repository has a connected commerce and fulfillment foundation rather than four unrelated portals. A customer order creates supplier-specific work; supplier progress leads to expected packages; the Vietnam warehouse records physical receipt and quality; each consolidation records one country-to-country leg; the destination team handles country payments, arrivals, customs, and final handoff; the customer tracking response combines order history, package events, and ordered route legs.

The main path is represented in code and the existing integration suite. The strongest evidence is the end-to-end test that exercises payment confirmation, supplier acknowledgement/production/readiness, expected-package creation, warehouse receipt, consolidation/customs progression, country-side delivery, and public tracking. Existing tests also cover failed payment isolation, package QC and exception creation, weight calculations, external shipment creation, customs clearance, role checks, and country-scoped payment visibility.

Several implementation gaps or verification limits matter before treating the workflows as fully production-ready.

## Portal inventory

| Portal | Current implementation | Main sections |
|---|---|---|
| Customer | Public storefront with protected account pages | Home, Shop, Guides, Track, Cart, Checkout/Confirmation, Account, Orders, Addresses, authentication and legal pages |
| Supplier | SUPPLIER role-gated portal | Dashboard, Orders, Products, Guides, Promotions, Messages |
| Warehouse | WAREHOUSE role-gated view of shared Warehouse pages | Dashboard, Receive Package, Package Registry, New External Shipment, External Shipments, Consolidation Queue, Consolidations, Customs, Exceptions, Messages |
| Country Representative | COUNTRY_REP and KENYA_OPS roles reuse the Warehouse routes and layout with a different menu | Dashboard, Country Payments, External Shipments, Package Registry, Consolidations, Customs & Clearance, Exceptions, Messages, plus final delivery from package detail |

Admin/Staff support product and guide publication, promotion review, some payment actions, user and privacy requests, and operational escalation. Their complete portal is intentionally not one of the four documented journeys.

## Verification matrix

| Area | What the implementation provides | Evidence found in repository | Assessment |
|---|---|---|---|
| Customer checkout | Address, corridor, discount, payment method, order, tracking number, confirmation | Checkout API and UI; integration tests for guest/payment status and order records | Implemented in code; provider operation depends on deployment configuration |
| Supplier workflow | Supplier-scoped records and constrained SENT → ACKNOWLEDGED → IN_PRODUCTION → READY transitions; decline path | Supplier service and integration tests for valid/invalid transitions | Core flow implemented |
| Supplier handoff | Expected package records are created as supplier work becomes ready; Vietnam receive advances the existing package | End-to-end fulfillment test and package receipt tests | Covered for the standard one-leg start |
| Warehouse QC | Checklist, weight, photo evidence, status progression, and failure exceptions | Package service and tests for pass, production evidence requirement, failure exception, dimensions | Implemented; production evidence guard is environment-dependent |
| External shipment | Staff intake for a non-platform purchase; creates tracking record and package | External shipment UI/service and integration tests; customer create is forbidden | Implemented; Country Rep is read-only |
| Consolidation | Batch creation, eligibility checks, totals, one-leg milestones, carrier data, arrival | Consolidation service and tests for batch creation, eligibility, transitions, carrier references, arrival | Implemented for tested standard path |
| Multi-country legs | Ordered package legs, intermediate handling modes, next-leg hub validation, country scope | PackageConsolidationLeg model and service code; no dedicated onward-leg scenario test found | Source-level feature present; scenario coverage incomplete |
| Customs | Declare/query/clear; final clear makes package deliverable; intermediate per-package clear returns it for onward consolidation | Customs service and integration tests for invalid and successful clear, status advancement, notification | Implemented in tested standard path |
| Country payments | Country-filtered pending manual payment review, confirmation/rejection, server-side country restriction | Warehouse payments router and multi-country integration test | Implemented and country-scoped |
| Final delivery | Country operations role records recipient/method; package/order and tracking advance | Package route/service and end-to-end fulfillment test | Implemented despite contradictory roadmap wording |
| Public tracking | Public lookup for order or external tracking number, package/timeline, route legs, estimate when a rule exists | Tracking route and integration tests for multi-package, exception, external, and route behavior | Implemented for available records; estimate is conditional |
| Role enforcement | Backend permission and assigned-country checks in addition to frontend route guards | Permission map, route dependencies, and role-scope integration tests | Strong server-side checks exist; some frontend actions do not match them |
| Privacy and account tools | Customer export, deactivation, erasure request; external shipment privacy restriction flows | Account/privacy routes and services; privacy unit/integration test files | Present in source; runtime delivery and retention operations were not exercised |
| Notifications | Selected supplier, package, customs, and delivery events call or queue configured email/WhatsApp tasks | Service calls, worker modules, and notification-focused tests | Code path present; deployed queue/provider health not verified |

## Confirmed gaps and recommendations

### 1. Role-inappropriate operational controls are rendered

**Finding:** The package detail page renders QC, weighing, photo, and label actions for all users who can open that page. The backend only grants those actions to Warehouse/Admin/Staff roles. The same page can render final delivery controls to Warehouse staff, but delivery permission is limited to Admin/Staff/Country Rep/KENYA_OPS. The shared warehouse exception page renders claim and resolve actions to Country Rep users, while the endpoints require packages.qc, which Country Rep/KENYA_OPS do not have.

**Impact:** A user can see an action, submit it, and receive a 403. This is confusing and appears as a broken workflow even though backend data protection still rejects the mutation.

**Recommendation:** Gate each control by explicit capability or role, align the exception resolver permission with the intended Country Rep responsibility, and add route-level tests for both allowed and denied actions.

### 2. Package search hint overpromises

**Finding:** Package Registry says it searches by package code or tracking number. The current list endpoint applies the text query to package_code; it does not match the associated order/external tracking number.

**Impact:** A staff member who scans or pastes the customer-facing tracking number into the registry search may see no result.

**Recommendation:** Either implement the promised tracking-number match against the order and external-shipment owners or make the UI hint accurately describe package-code-only search. Add one test for each supported identifier.

### 3. Supplier product status is accepted on supplier writes

**Finding:** Supplier product creation forces DRAFT, but SupplierProductRequest includes a status field and the update route passes the supplied status through to the product update service. The supplier form does not show a publish selector; however, the backend write contract should not rely on the form to prevent a supplier from sending PUBLISHED directly.

**Impact:** A direct API request may bypass the intended admin publication gate.

**Recommendation:** Enforce the supplier publication boundary in the server service/route: supplier create and update must preserve or restrict status to non-published values; only an authorized admin can publish. Add a test that attempts to publish through a supplier token.

### 4. Multi-leg routing lacks dedicated scenario tests

**Finding:** Source code records sequence and handling mode, accepts a later leg after the previous consolidation arrives/closes, and checks that the next leg originates in the previous destination country. Arrival and clearance implement TRANSIT and IMPORT_REEXPORT outcomes. We found standard consolidation and arrival tests, but no test that sends a final-Kenya parcel through an intermediate country and then into a second leg.

**Impact:** The feature is source-supported but a representative operational scenario is not proven by the existing test suite we inspected.

**Recommendation:** Add isolated tests for VN → intermediate transit → final import and VN → intermediate import/re-export → final import, including route-leg ordering, country restrictions, status transitions, and public tracking. Use only a dedicated test database.

### 5. Route execution is manual

**Finding:** Each consolidation is one leg. Operators select the origin and destination hub, record carrier and movement, confirm arrival, and create any next leg. The inspected code does not provide automatic itinerary planning or establish live carrier scan ingestion.

**Impact:** Accuracy and timeliness depend on staff recording route and customs events. Customers may see stale tracking if updates are not entered.

**Recommendation:** For launch markets, document ownership and timing for each manual scan. If volumes require it, prioritize route validation and carrier integrations as separate future work; do not imply they already exist.

### 6. Country assignment has a silent KE fallback

**Finding:** COUNTRY_REP and KENYA_OPS scope uses assigned_country_code or defaults to KE.

**Impact:** A new representative with an omitted assignment can be scoped to Kenya without an explicit setup decision.

**Recommendation:** Require and verify an assigned country during account provisioning for country-scoped roles; retain an explicit, audited exception only if Kenya is intentionally the default.

### 7. Operational localization is partial

**Finding:** Layout navigation and selected strings use locale dictionaries or LocalizedText, while many supplier and warehouse page labels, actions, and instructions are literal English.

**Impact:** Switching language does not guarantee that every portal screen changes language, especially operational forms and exception details.

**Recommendation:** Inventory strings across all four route trees, add missing dictionary entries, and verify each route in every supported locale with a locale coverage test.

### 8. Roadmap text conflicts with current delivery implementation

**Finding:** The roadmap says Phase 8 Kenya Fulfilment is dropped, but current source exposes a delivery endpoint and package detail handoff; the end-to-end integration test drives Country Rep delivery through to DELIVERED.

**Impact:** Product documentation and implementation disagree about the supported scope.

**Recommendation:** Reconcile roadmap language with the current shipped behavior so future contributors and operators know which delivery duties are live.

### 9. Country Representative dashboard figures are not country-scoped

**Finding:** The Country Rep role uses the shared warehouse dashboard, but the dashboard aggregation counts package and consolidation records without applying effective_rep_country. Record lists and details do apply country scope in their routes.

**Impact:** A representative can see global queue totals instead of a count for the assigned country. The figures can mislead workload planning and expose aggregate activity outside the assigned corridor.

**Recommendation:** Apply the assigned-country scope to dashboard counts or label the figures clearly as global operational totals.

## Incomplete or not verified here

- The guide verifies code paths and tests by inspection, but does not prove the production database is migrated, seeded, backed up, or healthy.
- No live browser walk-through was performed; screen descriptions are based on current React components and routes.
- Integration tests were not run because the suite destroys and recreates all tables and an isolated test database was not confirmed.
- No live M-Pesa, bank, mobile-money, email, WhatsApp, Redis/arq, or media-storage credentials were exercised.
- No real carrier or customs authority integration is established by the inspected workflow; staff-entered shipment and clearance data drive those milestones.
- A multi-package order can show progress from its least advanced package and an exception can dominate its summary. Operations should be aware that an order-level headline is not a package-by-package substitute.
- Some package statuses retained in filters, such as AT_CUSTOMS_KENYA, coexist with generic multi-country AWAITING_CUSTOMS; confirm legacy labels before using them in cross-country operating instructions.

## Production-readiness recommendations by priority

| Priority | Recommendation | Reason |
|---|---|---|
| P1 | Close the supplier product publish status bypass and align role-visible controls with backend permissions | Prevent unintended publication and avoid operators hitting denied actions |
| P1 | Add end-to-end integration tests for both intermediate-country modes and a second route leg | Prove the core managed multi-country promise |
| P1 | Confirm production migrations, permissions, MFA, secrets, queue, notification, storage, backup, and restore procedures in the deployed environment | Repository inspection cannot prove deployment readiness |
| P2 | Fix or clarify the Package Registry search behavior | Prevent missed parcels when users search by the displayed tracking reference |
| P2 | Make country assignment explicit and validate it at account provisioning | Prevent accidental Kenya scope from a missing assignment |
| P2 | Complete locale coverage for supplier, warehouse, and Country Rep screens | Make language choice dependable across role portals |
| P2 | Scope Country Rep dashboard counts or label them as global totals | Avoid misleading country workload figures and unnecessary aggregate visibility |
| P2 | Reconcile the roadmap with actual delivery behavior | Keep implementation scope and operating documentation consistent |
| P3 | Establish manual scan ownership and event timing; assess carrier integrations when justified by operating volume | Reduce tracking gaps while the flow remains operator-driven |

## Overall conclusion

The codebase demonstrates a meaningful end-to-end commerce and Vietnam-to-destination fulfillment flow. Core transitions, package evidence, country-scoped operations, customs handling, public tracking, and final delivery are represented and have supporting tests. Production confidence is held back most by permissions that do not match rendered controls, one supplier product publication boundary that is not fully enforced at the API contract, the lack of explicit second-leg route tests, and external services/deployment controls that this repository inspection could not validate.

This report documents those gaps only. No gap was implemented or changed as part of this task.

