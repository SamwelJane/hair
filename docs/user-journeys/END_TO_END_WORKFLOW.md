# End-to-End Workflow

For the individual portal sections, see [USER_JOURNEY_GUIDE.md](USER_JOURNEY_GUIDE.md). The visual version is [index.html](index.html).

## Scope and evidence

This workflow follows the current customer, supplier, warehouse, and Country Representative implementation. Each state transition below is based on route handlers, service functions, models, and existing integration tests. It describes the available process; it does not assume that an external airline, customs authority, or courier is connected to the application.

The normal storefront journey uses an order and its supplier-order records. Off-platform purchases use an ExternalShipment and its package instead. Both paths converge into package, consolidation-leg, customs, tracking, and handoff records.

## 1. System interaction map

~~~mermaid
flowchart LR
    C[Customer storefront] -->|cart, address, destination, payment| S[System of record]
    S -->|paid supplier order and tracking number| V[Supplier portal]
    V -->|acknowledge, produce, mark ready| S
    S -->|expected parcel and VNKE tracking| W[Vietnam warehouse]
    W -->|receive, inspect, weigh, photos, label| S
    W -->|consolidation leg and carrier updates| L[Route leg]
    L -->|events and route history| S
    R[Country Representative] -->|country payment review| S
    R -->|arrival, customs and delivery actions| L
    S -->|public status and route legs| C
    X[Off-platform customer] -->|contact and destination recorded by warehouse| W
    W -->|VNKE-EXT tracking and package| S
~~~

The system of record connects separate entities: Order, SupplierOrder, Payment, Package, ExternalShipment, Consolidation, PackageConsolidationLeg, CustomsDeclaration, OpsException, TrackingEvent, and user/account records. A platform order can have supplier-order parts and packages; an external shipment has no storefront order. Package ownership is constrained to exactly one of Order or ExternalShipment.

## 2. Standard platform order: customer to final handoff

~~~mermaid
sequenceDiagram
    autonumber
    actor Customer
    participant Store as Customer portal
    participant API as Backend and database
    actor Supplier
    actor WH as Vietnam warehouse
    actor Rep as Country Representative

    Customer->>Store: Choose corridor, product, variant and quantity
    Customer->>Store: Submit address, discount and payment choice
    Store->>API: Create order and payment attempt
    API-->>Store: Order number, tracking number, payment instructions
    API->>API: Confirm payment through provider callback or authorized review
    API->>Supplier: Supplier-specific order becomes actionable
    Supplier->>API: Acknowledge with ETA
    Supplier->>API: Start production
    Supplier->>API: Mark ready for drop-off
    API->>API: Update order state; create expected package record(s)
    WH->>API: Scan existing tracking number at receipt
    API->>API: Attach receipt; record weight and tracking event
    WH->>API: Record QC checklist, photos, dimensions, label
    API->>API: Pass to READY_FOR_CONSOLIDATION or open exception
    WH->>API: Batch package on a route leg; record departure and carrier
    API->>API: Store ordered leg, package status and tracking events
    Rep->>API: Confirm arrival and complete customs decision
    API->>API: Set READY_FOR_DELIVERY at final destination
    Rep->>API: Record recipient and delivery method
    API-->>Customer: Public timeline reaches DELIVERED
~~~

### Step-by-step record and status flow

| Step | Responsible user | Action and record | Result in the system | Next actor |
|---|---|---|---|---|
| 1. Select | Customer | Choose destination, product, variant, quantity | Cart contains the requested items; pricing and shipping estimate use the corridor | Customer |
| 2. Order | Customer | Submit address, optional discount, and payment method | Order, stable tracking number, order lines, and payment attempt are created | Payment provider or authorized verifier |
| 3. Pay | Provider / authorized payment staff | Return a successful callback or confirm an eligible manual payment | Payment becomes successful; order advances into supplier fulfillment and notifications can be queued | Supplier |
| 4. Acknowledge | Supplier | Move its SupplierOrder from SENT to ACKNOWLEDGED and provide ETA | Supplier status and customer-facing order status synchronize | Supplier |
| 5. Produce | Supplier | Move to IN_PRODUCTION, then READY | Status event and notification are recorded; expected package record(s) are available for warehouse intake | Warehouse |
| 6. Receive | Warehouse | Scan the existing order tracking number | Existing expected package becomes RECEIVED; no new customer tracking number is minted | Warehouse |
| 7. Inspect | Warehouse | Weigh, document condition, complete QC and upload evidence | Passing QC gives READY_FOR_CONSOLIDATION; failed QC raises an exception | Warehouse exception owner or consolidation operator |
| 8. Batch a leg | Warehouse | Create an open consolidation for origin and next destination; add eligible packages | Leg membership is sequenced; totals and declared value are recomputed | Warehouse |
| 9. Dispatch and follow | Warehouse | Mark ready, depart, attach carrier/reference, record transit position | Consolidation becomes an international route leg; package tracking records the event | Receiving country team |
| 10. Arrive and clear | Country Representative / authorized operations | Confirm arrival, enter HS/value/duty/VAT, answer queries, clear | At final destination, parcel becomes READY_FOR_DELIVERY; an intermediate clearing stop can return it to READY_FOR_CONSOLIDATION | Country operations or warehouse at next hub |
| 11. Handoff | Country Representative / KENYA_OPS | Record recipient, delivery method, and optional notes | Package and order become DELIVERED and a public tracking event is available | Customer |
| 12. After delivery | Customer | Review product or request a return if eligible | Review/return enters its own server-side rules and moderation | Support/Admin |

The SupplierOrder is separate from the customer Order. This lets one customer order contain work for more than one supplier without giving each supplier access to another supplier’s work.

## 3. Payment decisions

~~~mermaid
flowchart TD
    A[Customer submits checkout] --> B{Payment method and country}
    B -->|M-Pesa or provider method| C[Provider request/callback]
    B -->|Bank or manual mobile money| D[Payment pending or initiated]
    C --> E{Provider result}
    E -->|Success| F[Order can enter supplier fulfillment]
    E -->|Failure| G[Order stays unpaid; no fulfillment side effect]
    D --> H[Country Rep sees only assigned-country queue]
    H --> I{Receipt verified?}
    I -->|Confirm| F
    I -->|Reject| J[Payment rejected; customer/support follow-up]
~~~

The country payment queue covers bank-transfer and mobile-money records that need manual review. Kenya or another configured corridor may use a provider-specific method. The system has tests for idempotent M-Pesa callbacks, bank confirmation, failed payment isolation, and representative country scope. Actual provider success still depends on deployed credentials and callback availability.

## 4. Off-platform external shipment path

~~~mermaid
flowchart LR
    A[Customer buys from supplier outside storefront] --> B[Warehouse enters contact and destination]
    B --> C[ExternalShipment record]
    C --> D[First Package and VNKE-EXT tracking]
    D --> E[QC, weight and photos]
    E --> F[Consolidation leg]
    F --> G[Country arrival and customs]
    G --> H[Customer uses public tracking]
~~~

No customer account is required to create the logistics record; a warehouse user performs intake. The customer contact and final destination are retained on the ExternalShipment record so tracking, notifications, and privacy requests can refer to the correct shipment. Country Rep roles can read assigned-country external shipments but cannot create them.

## 5. Multi-country and intermediate-country routing

A parcel’s final country comes from its order or external-shipment record. Each Consolidation is a single country-to-country leg. PackageConsolidationLeg records the package’s ordered route history and handling mode.

Example: origin Vietnam, final destination Kenya, intermediate consolidation in Cameroon.

~~~mermaid
flowchart LR
    VN[VN warehouse] -->|Leg 1: VN to CM| CM[Cameroon hub]
    CM -->|TRANSIT: record arrival, then create next leg| KE[Kenya destination]
    CM -->|IMPORT_REEXPORT: clear intermediate customs, then create next leg| KE
    KE --> KEC[Kenya customs clearance]
    KEC --> H[Customer pickup or courier handoff]
~~~

1. Warehouse creates a VN-to-CM consolidation and adds the Kenya-bound parcel with TRANSIT or IMPORT_REEXPORT handling.
2. The backend checks the parcel’s current hub and final destination, creates route sequence 1, and prevents it being added to another active consolidation.
3. The carrier and shipment updates are entered by an operator. Those updates are manual records; no automatic carrier scan ingestion is established by the inspected route code.
4. On arrival in Cameroon, TRANSIT mode makes the package AT_TRANSIT_HUB. IMPORT_REEXPORT creates a customs declaration. When that intermediate declaration is cleared, the package is eligible for consolidation again.
5. Warehouse or authorized operations staff manually create the Cameroon-to-Kenya leg, choose the correct destination hub, and add the parcel. The system verifies that the next leg starts in the previous leg’s destination country and increments route sequence.
6. Kenya arrival creates a final-country customs declaration. Clearance moves the package to READY_FOR_DELIVERY. The Country Representative records the final handoff.
7. Public tracking shows the ordered legs, each leg’s corridor and handling mode, plus the available package events.

This is a supported operational pattern in the service code, not an automatic route planner. The current integration tests inspected cover ordinary consolidation arrival and clearance; we found no dedicated test that exercises the second leg and both intermediate handling modes.

## 6. Important decisions and alternative outcomes

| Decision point | Current behavior | What happens next |
|---|---|---|
| Payment succeeds? | Provider callback or authorized manual review marks payment successful | Order can be dispatched to supplier and fulfillment can begin |
| Payment fails or is rejected? | Failed payment remains unpaid; manual rejection records a negative decision | No successful-payment fulfillment path should start |
| Supplier accepts? | Supplier acknowledges and provides ETA, or declines with a reason | Accepted work moves to production; a decline becomes an exception/support issue |
| QC passes? | Production settings require all eight checks, weight, and two or more photos | Package becomes eligible for consolidation |
| QC fails? | Package becomes EXCEPTION and an OpsException is created | Authorized staff assign and resolve the exception |
| Is the country a transit stop? | TRANSIT creates AT_TRANSIT_HUB on arrival; IMPORT_REEXPORT creates customs work | Transit can be added to another leg; import/re-export must be cleared before onward consolidation |
| Is this the final destination? | Final import clearance moves package to READY_FOR_DELIVERY | Country operations records customer handoff |
| Is a user acting inside assigned country? | Country Rep reads and mutates country-scoped records where permission allows | Out-of-country access is rejected by the backend |

## 7. Statuses are related but not identical

The customer Order status summarizes the commercial order. SupplierOrder status describes one supplier’s production work. Package status describes the physical parcel. Consolidation status describes a freight batch/leg. Customs status describes a declaration. These are related by service logic and events; they are not a single universal status field.

Common supplier states: SENT → ACKNOWLEDGED → IN_PRODUCTION → READY; DECLINED is an alternative.

Common package states: EXPECTED → RECEIVED → READY_FOR_CONSOLIDATION → CONSOLIDATED → IN_TRANSIT → AT_TRANSIT_HUB or AWAITING_CUSTOMS → READY_FOR_DELIVERY → DELIVERED. EXCEPTION can interrupt the path.

Common consolidation states: OPEN → READY_FOR_EXPORT → DEPARTED → IN_TRANSIT → ARRIVED → CLOSED.

Common customs states: PREPARING → DECLARED or QUERY_RAISED → CLEARED.

The public tracking endpoint combines recorded package and order activity and includes ordered route legs. Its combined order status uses the least advanced package for multi-package orders and surfaces an exception when any package is in exception.

## 8. What the application does automatically

- Creates order and shipment references when the corresponding record is made.
- Applies country-based catalog, pricing, payment, and shipping configuration.
- Reuses the order tracking number at warehouse receipt and label reprint.
- Calculates weight conversion and volume from dimensions.
- Recomputes consolidation totals and commercial declared value when packages change.
- Validates allowed role, country, object ownership, and state transition at the API.
- Writes tracking events for selected milestones and audit entries for material operations.
- Synchronizes customer order status from supplier/package progress.
- Queues selected supplier/customer notifications and sends some customs/delivery notifications through configured services.
- Builds public tracking from order history, package events, and ordered consolidation legs.

## 9. What remains an operator action

- Physical parcel receipt, inspection, scale reading, photos, label printing, and handoff confirmation.
- Creating each consolidation and selecting the next destination hub.
- Carrier name, carrier reference, current location, arrival, and exceptions.
- Customs HS code, declared value, duty, VAT, query, and clearance decision.
- Manual payment receipt review.
- The decision and timing for a second or later route leg.

The UI contains some role-inappropriate controls; the server rejects actions outside the role’s permission. See System Evaluation for verified mismatches and review items.

