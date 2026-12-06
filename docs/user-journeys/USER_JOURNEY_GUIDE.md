# User Journey Guide

Open the [interactive visual presentation](index.html) for the illustrated walkthrough.

## What this guide covers

This guide describes the four requested user experiences in the current Hiar Business application: Customer, Supplier, Warehouse, and Country Representative. It follows the route tree, visible navigation, page components, API permissions, service behavior, data models, and relevant existing integration tests in this repository.

This is a description of the implementation found in the repository on 3 December 2026. It is not a statement that every outside service, deployment setting, provider credential, or live operational account has been verified. Admin and Staff are mentioned where their approval or support is part of a journey; their full portal is outside the four-portal scope.

The Country Representative is a role-specific view of the shared Warehouse route tree. It is not a separate frontend application. The application currently defaults a representative without an assigned country to KE; access is filtered by the representative’s effective country on the logistics and payment routes that implement country scoping.

## How to read each section

Every portal section uses the requested explanation format:

1. **Section name** — the application navigation label or the closest named page.
2. **Purpose** — what it is.
3. **Why it matters** — why it is useful.
4. **What the user sees** — the displayed information.
5. **What the user does** — the actions available in that screen.
6. **Behind the scenes** — the records or processes affected.
7. **Next step** — the next user or process in the journey.

## 1. Customer journey

### Journey at a glance

The customer chooses a destination country, browses products and guides, puts a product in the cart, and submits an order. The system creates an order and tracking number and starts the selected payment method. Once payment succeeds, the order is routed to its supplier or suppliers. The supplier acknowledges and makes the goods, Vietnam warehouse staff receive and inspect the parcel, and logistics staff group it onto an international shipment leg. The destination-country team records customs clearance and the final handoff. The customer can follow the public tracking timeline and, when signed in, use the account order pages.

### Shared corridor controls

**Section name:** Country, language, and corridor toolbar.

**Purpose:** Sets the market context used around the storefront.

**Why it matters:** The destination affects available products, currencies, estimated shipping, payment choices, and the local wording shown by translated screens.

**What the user sees:** Country and language controls and the Vietnam-to-destination corridor. Customer-facing price summaries can show local currency alongside the USD basis.

**What the user does:** Selects the destination market and preferred language.

**Behind the scenes:** The frontend stores the locale and active country preferences; country configuration provides currency, payment methods, and corridor defaults. Checkout submits the actual selected shipping country.

**Next step:** Shop, estimate a landed cost, or open a guide for the chosen market.

### Home

**Section name:** Home.

**Purpose:** Introduces the storefront and provides starting points for shopping and tracking.

**Why it matters:** A first-time visitor can see featured products, categories, promotions, market context, and the main operating steps without first searching.

**What the user sees:** A configured hero placement when one exists, featured categories and products, available promotional placements, a Vietnam-to-destination trust strip, a short how-it-works explanation, and a tracking lookup. When there is no configured placement, the page uses a default shop entry.

**What the user does:** Opens the catalog, selects a featured item, reads a guide, or enters a tracking number.

**Behind the scenes:** Homepage placements and catalog data are loaded from the API using the current market context. The tracking form links into the public tracking journey.

**Next step:** Browse products, learn about a hair topic, or follow an existing parcel.

### Shop and product search

**Section name:** Shop.

**Purpose:** Lists published products that customers can inspect and buy.

**Why it matters:** Search and filters help a buyer narrow the hair catalog by the attributes that affect fit and value.

**What the user sees:** Product cards, search results, category and hair filters, sort options, and pages of results. The catalog supports filters such as category, length, texture, color, and price order.

**What the user does:** Searches by text, selects filters, changes sort order, moves between result pages, or opens a product.

**Behind the scenes:** The catalog API returns products available for customer display and applies query, category, and attribute filtering. The customer UI does not expose supplier selection or internal fulfillment details.

**Next step:** Open a product detail page or change the search.

### Product detail

**Section name:** Product detail.

**Purpose:** Gives the customer the product facts and choices needed before adding an item to the cart.

**Why it matters:** Hair construction, length, texture, color, quality, and variant differences matter to both suitability and price.

**What the user sees:** Product images, hair specifications, available variants, price, minimum order quantity, stock or fulfillment details, customer reviews that have passed moderation, related products, and a landed-cost estimate for the selected destination. The estimate can show product subtotal, freight, packaging, handling, customs estimate, and local-currency amount.

**What the user does:** Chooses a variant and quantity, checks the landed estimate, opens an image larger, adds the item to the cart, or asks a specialist through product-context chat.

**Behind the scenes:** The cart stores product, variant, and quantity. Price and freight estimates come from server-side pricing and shipping services. A product-context chat thread carries the product and country context to the messaging experience.

**Next step:** Continue shopping, review the cart, or ask the supplier or support team a question.

### Guides

**Section name:** Guides.

**Purpose:** Provides practical education about choosing, checking, fitting, and caring for hair products.

**Why it matters:** A buyer can understand product terms and care steps before paying.

**What the user sees:** Published guide topics and a guide page with a short answer, explanatory sections, takeaways, photos, and optional short videos. Guide content supports English, French, and Vietnamese when those translations have been supplied.

**What the user does:** Opens a topic, reads the steps, and follows any linked product or care advice.

**Behind the scenes:** Public pages load published guides only. Supplier-authored guides remain subject to the separate admin review step described in the Supplier journey.

**Next step:** Return to the catalog with better product knowledge or continue reading.

### Footer and utility links

**Section name:** Footer.

**Purpose:** Keeps secondary storefront destinations available after the main page content.

**Why it matters:** A customer can reach key product categories, guides, tracking, account, and service policies from any storefront page.

**What the user sees:** Shop-all and category links for wigs, extensions, bulk hair, and hair care; links to tracking, guides, Privacy, Terms, and Account.

**What the user does:** Opens a category or utility page without returning to the top navigation.

**Behind the scenes:** Links lead to the same catalog filters and public or protected routes used elsewhere in the customer journey.

**Next step:** Browse the selected category or continue with tracking, account, or policy information.

### Cart

**Section name:** Cart.

**Purpose:** Collects chosen products and variants before checkout.

**Why it matters:** The customer can correct quantities and review the current subtotal before giving delivery details.

**What the user sees:** Cart lines, selected variants, quantity controls, remove controls, and an order subtotal in the active corridor context.

**What the user does:** Changes quantities, removes an item, continues shopping, or proceeds to checkout.

**Behind the scenes:** A signed-in customer’s cart is associated with the account. The storefront also supports a guest cart, which can be merged into the account cart after sign-in or registration.

**Next step:** Checkout with the intended destination and contact details.

### Checkout and payment

**Section name:** Checkout.

**Purpose:** Captures the delivery address and starts the payment flow.

**Why it matters:** The destination and contact details determine the right corridor and allow the platform and carriers to identify the order.

**What the user sees:** Shipping details, saved addresses for signed-in users, discount-code entry, a cost summary, local currency details, and payment methods supported by the selected country. Kenya may use M-Pesa; other markets can use configured mobile-money or bank-transfer methods.

**What the user does:** Enters or selects a delivery address, checks the total, applies a discount if available, selects a payment method, enters any required phone or payment information, and submits.

**Behind the scenes:** The backend validates the cart, destination, pricing, discount, and payment selection; creates an order and a stable tracking number; records the payment attempt; and returns payment instructions or provider status. Provider callbacks or authorized payment verification update payment status. Manual bank or mobile-money verification is available to authorized payment staff, including a country representative for their assigned country.

**Next step:** The customer sees confirmation and payment instructions. A successful payment advances the order toward supplier processing; an unsuccessful payment leaves the order unpaid and should not start fulfillment.

### Order confirmation

**Section name:** Order confirmation.

**Purpose:** Confirms that an order was created and gives the customer the reference needed to follow it.

**Why it matters:** The order number and tracking number connect the commercial order to later physical package events.

**What the user sees:** Order reference, tracking reference, next-step information, and any payment instructions returned by checkout.

**What the user does:** Saves the reference, follows the payment instruction, or opens tracking and the account order detail.

**Behind the scenes:** The confirmation route receives the order number and can receive guest access information through navigation state. The tracking number remains stable through warehouse label printing and reprinting.

**Next step:** Payment confirmation, supplier processing, and customer tracking.

### Track

**Section name:** Track.

**Purpose:** Gives a public way to look up an order or external shipment.

**Why it matters:** The customer can follow progress without accessing staff-only warehouse screens.

**What the user sees:** A combined status, package status and quality-control state, event timeline, destination, route legs where recorded, and an estimated delivery window when a matching shipping rule exists.

**What the user does:** Enters a tracking number or opens a direct tracking link.

**Behind the scenes:** The public endpoint checks order tracking numbers and external shipment tracking numbers. It combines package tracking events with relevant order status history and ordered consolidation legs. The response is designed not to disclose the customer’s name, phone, or address.

**Next step:** Wait for the next event or contact the business if the displayed record needs attention.

### Account and sign-in

**Section name:** Account.

**Purpose:** Provides signed-in customers with profile and order tools.

**Why it matters:** Account access keeps personal delivery details and order actions attached to the right customer.

**What the user sees:** Account profile and preference controls, password actions, links to orders and saved addresses, and data and privacy actions.

**What the user does:** Registers, signs in, requests a password reset, changes a password or preferences, opens orders and addresses, downloads account data, requests erasure, or deactivates the account.

**Behind the scenes:** Protected account pages require authentication. An erasure request is recorded for admin review; the UI explains that a documented business or legal obligation may require some records to be retained. Deactivation is a separate action from erasure.

**Next step:** Manage a specific order or address, or return to shopping.

### Orders and order detail

**Section name:** My Orders.

**Purpose:** Lists the customer’s own orders and opens a detailed order record.

**Why it matters:** Customers can see order state, cost, package milestones, and any available post-delivery action.

**What the user sees:** A paginated order list and a detail view with item lines, order status, tracking, and package statuses as warehouse records appear.

**What the user does:** Opens an order, tracks it, requests cancellation while it is still eligible and before warehouse receipt, submits a return request after delivery, or submits a product review after delivery.

**Behind the scenes:** Order ownership is checked on protected routes. Cancellation, returns, and reviews have server-side eligibility rules; returns and reviews are not available simply because the page is open.

**Next step:** Fulfillment continues through the supplier and logistics teams; a return or review enters its own moderation or support process.

### Saved addresses

**Section name:** Saved Addresses.

**Purpose:** Stores delivery destinations for later orders.

**Why it matters:** Reusing a verified address reduces checkout effort and typing mistakes.

**What the user sees:** Saved address cards, default-address state, and add, set-default, or delete controls.

**What the user does:** Adds an address, sets an address as default, or removes an address. The current page does not provide an address edit action.

**Behind the scenes:** Address records belong to the signed-in customer and can be selected during checkout.

**Next step:** Use an address at checkout.

### Legal and account recovery pages

**Section name:** Privacy, Terms, Login, Register, Forgot Password, and Reset Password.

**Purpose:** Provides the customer-facing rules and the account recovery path.

**Why it matters:** Visitors can understand the service terms, create an account, and regain account access.

**What the user sees:** Legal text and the relevant account form. Login and registration are reachable through the storefront navigation; password recovery is reached from the login flow.

**What the user does:** Reads the policies, registers, signs in, requests a reset email, or submits a valid reset credential.

**Behind the scenes:** Authentication, password reset tokens, and account ownership are handled by protected backend routes and services.

**Next step:** Return to the storefront or authenticated customer account.

## 2. Supplier journey

### Journey at a glance

The supplier maintains a catalog and responds to supplier-specific sub-orders created from customer purchases. The supplier can acknowledge with an estimated number of production days, start production, mark the goods ready, and drop a sealed, tracked parcel at the Vietnam hub. Suppliers can also request promotional placement, submit a guide for admin review, and communicate through the shared messaging inbox.

Supplier access requires the SUPPLIER role and a supplier profile. A supplier sees only products and supplier-order records associated with that profile.

### Dashboard

**Section name:** Dashboard.

**Purpose:** Gives a quick operating and performance summary.

**Why it matters:** The supplier can see work waiting for action and the parcel handoff instructions in one place.

**What the user sees:** Counts for new/awaiting acknowledgement, in production, ready for drop-off, and declined orders; payout, on-time fulfillment, average processing lead time, and active promotions; plus the warehouse drop-off hub name and address.

**What the user does:** Opens orders, adds a product, or requests promotion. The dashboard reminds the supplier to mark every sealed parcel with its VNKE tracking code.

**Behind the scenes:** Dashboard values are derived from supplier-specific orders, payout data, and promotion records.

**Next step:** Review pending orders or maintain the product catalog.

### Orders

**Section name:** Orders.

**Purpose:** Manages the supplier’s portion of paid customer orders.

**Why it matters:** Orders can contain products from different suppliers, so each supplier must see and update only their own work.

**What the user sees:** Tabs for all, sent, acknowledged, in production, ready, and declined; order/sub-order references; buyer display name; item specifications and quantities; payout per unit; ETA; decline notes; and drop-off tracking and hub information when assigned.

**What the user does:** Acknowledges an order and enters an ETA, starts production, marks it ready for warehouse drop-off, or declines with a reason.

**Behind the scenes:** The backend enforces the allowed progression: SENT to ACKNOWLEDGED or DECLINED; ACKNOWLEDGED to IN_PRODUCTION or DECLINED; IN_PRODUCTION to READY. Status updates are audited, notifications are queued, and the customer-facing order state is synchronized from supplier-order states. Marking READY makes the order eligible for physical warehouse receiving.

**Next step:** Pack and label the goods with the existing tracking reference, then deliver the sealed parcel to the designated hub.

### Products

**Section name:** Products.

**Purpose:** Maintains the supplier’s own hair catalog.

**Why it matters:** Detailed, consistent product specifications help customers choose and let the platform price and fulfill an item accurately.

**What the user sees:** A catalog table with name, product type, fulfillment type, MOQ, variants, base price, status, and edit link.

**What the user does:** Adds or edits a listing, supplies the product facts, manages variants and stock, and uploads product images.

**Behind the scenes:** The server sets the supplier identity and country of origin from the supplier profile. New supplier listings are created as DRAFT. An admin product endpoint can set publication status. The supplier form does not provide a publish control; however, the supplier write schema currently accepts a status field on updates, which is an authorization gap described in the evaluation.

**Next step:** An admin review/publication step is expected for customer visibility; after publication, the listing can appear in the storefront and be purchased.

### Guides

**Section name:** Guides.

**Purpose:** Lets the supplier prepare practical educational content for customers.

**Why it matters:** Specific guidance about selecting, checking, fitting, and caring for hair can help customers make better buying decisions.

**What the user sees:** Their guide list, status, topic, admin feedback, and links to create or edit a guide.

**What the user does:** Saves a draft, fills the guide template in English, French, and Vietnamese, adds step photos and optional short video, records photo sources and permissions, confirms usage rights, and submits for review. Rejected guides can be revised and resubmitted.

**Behind the scenes:** The supplier API scopes guides to the supplier and starts them as DRAFT. Submission changes the record to pending review. An admin can approve and publish or reject with feedback. Published content is visible on the customer Guides page.

**Next step:** Wait for admin review, revise if needed, or share the live customer-facing guide after approval.

### Promotions

**Section name:** Promotions.

**Purpose:** Requests a paid or rate-card catalog placement for one of the supplier’s products.

**Why it matters:** A supplier can ask for more visibility on selected storefront placements.

**What the user sees:** Existing requests with placement slot, product, status, rate, duration, dates, admin notes, impressions, clicks, and attributed orders.

**What the user does:** Requests a Hero Banner, Flash Deal, Category Top, or Trending Badge placement, selects a product, chooses a duration from 7 to 90 days in weekly increments, and can add a headline and banner URL.

**Behind the scenes:** A request is stored for admin decision; the form shows an estimated rate-card cost. Approval and scheduling are handled in the Admin portal.

**Next step:** Admin review, then an approved placement can run during its scheduled period and accumulate performance counts.

### Messages

**Section name:** Messages.

**Purpose:** Gives suppliers a shared inbox for customer and supplier conversations.

**Why it matters:** Product questions and commercial follow-up can be kept with relevant product, country, and order context.

**What the user sees:** Conversation threads, counterparty alias, country, thread type, subject, last-message preview, status, and the selected message history. Where translation is available, the original text can be toggled.

**What the user does:** Opens a thread, writes a message, and may include a quoted unit price and MOQ.

**Behind the scenes:** Messages store source language and quote fields; the inbox uses the chat API and a realtime update hook. The displayed translated text depends on translation data returned for the message.

**Next step:** The other participant receives the reply in the same conversation.

## 3. Warehouse journey

### Journey at a glance

The Vietnam warehouse confirms physical arrival against the existing order tracking number or records an off-platform supplier parcel as an external shipment. Staff inspect, weigh, photograph, label, and batch eligible parcels. Every consolidation is one route leg, with an origin and destination country. Staff record departure and carrier progress. If a parcel passes through an intermediate country, the responsible team records that arrival and operations staff manually open the next eligible leg from the new country hub.

Warehouse-only write permissions are enforced by the backend. A page can still render some controls that a particular role cannot use; those discrepancies are called out under the affected sections and in the System Evaluation.

### Dashboard

**Section name:** Dashboard.

**Purpose:** Shows the warehouse work queue and current operational counts.

**Why it matters:** Staff can prioritize parcels that need inspection, weighing, labels, consolidation, or exception handling.

**What the user sees:** Pending QC, pending weighing, pending labeling, exceptions, ready-for-consolidation parcels, active consolidations, consolidated parcels, parcels received today, and damaged parcels. Tiles link to the relevant operational list.

**What the user does:** Opens a queue from a count or uses shortcuts to receive a package, open consolidation, resolve an exception, or view customs.

**Behind the scenes:** Counts are aggregated from package, consolidation, and exception records.

**Next step:** Complete the next action on the selected queue item.

### Receive Package

**Section name:** Receive Package.

**Purpose:** Records a platform order parcel physically arriving at the Vietnam warehouse.

**Why it matters:** The order’s existing tracking number is the bridge from supplier work to physical fulfillment.

**What the user sees:** A scan-first tracking-number field, optional scale weight in grams, condition, and notes. The screen displays a live grams-to-kilograms conversion.

**What the user does:** Scans or enters the existing tracking number, records what is physically observable, and submits.

**Behind the scenes:** The backend finds the existing order, attaches or advances its expected package, and keeps the same tracking number. It converts grams to kilograms, records a receipt event and audit entry, and can raise an exception if the measured weight differs substantially from supplier-declared weight.

**Next step:** Open the package record to complete the quality checklist, dimensions, photos, and label.

### Package Registry

**Section name:** Package Registry.

**Purpose:** Finds and monitors package records.

**Why it matters:** Staff can inspect the present status, quality state, weight, and volume before choosing the next action.

**What the user sees:** A paginated table, a status filter, and a search box whose visible hint says package code or tracking number.

**What the user does:** Filters by status, searches, opens a package, and uses the detail screen.

**Behind the scenes:** The backend applies status and text filtering and returns country-scoped records for representative roles. At present the text query matches package code, while the UI hint also promises tracking-number search; tracking-number search is not implemented by that list query.

**Next step:** Open package detail to inspect, document, or hand off the parcel.

### Package detail

**Section name:** Package detail.

**Purpose:** Holds the operational history and package-level actions.

**Why it matters:** The receiving team needs one record for QC evidence, freight measurements, labels, status, and final handoff.

**What the user sees:** Package code and stable tracking number; status, QC result, condition, weight, volume, notes, and photos; an eight-item hair-product inspection checklist; weighing and dimension fields; thermal label controls; and, at READY_FOR_DELIVERY, a recipient/method/notes form.

**What the user does:** Records product/order match, length, texture/color, construction, shedding, odor, packaging, and weight checks; records weight and dimensions; adds clear photos; prints or reprints a label; and, where authorized, records final collection or courier handoff.

**Behind the scenes:** Production configuration requires a passed checklist, recorded weight, and at least two photos before a production QC pass. QC failure moves a package into exception handling. Dimensions are converted to volume. Labels mask the customer name and reuse the existing tracking number. Delivery is restricted server-side to country operations roles.

**Next step:** A QC-passed parcel becomes eligible for consolidation. After customs clearance at its final destination, a country operations user records delivery or collection.

**Role note:** The shared page currently renders QC, weighing, photo, and label controls to Country Rep roles even though the API denies those roles those permissions. The final delivery form can appear to Warehouse users even though the API denies them delivery permission. Treat those controls as role/UI mismatches; the server remains the authority.

### New External Shipment

**Section name:** New External Shipment.

**Purpose:** Records a parcel for a customer who bought from a Vietnamese seller outside the storefront.

**Why it matters:** An off-platform buyer can receive tracking and logistics handling without creating a platform shopping account.

**What the user sees:** A form for customer name and phone, optional email, supplier reference, notes, optional initial weight, and destination country.

**What the user does:** Warehouse staff enter the contact and shipment details and submit.

**Behind the scenes:** The service creates an ExternalShipment record, creates its first Package, and issues a VNKE-EXT tracking number. The external shipment is a separate ownership path from a platform order. Privacy restrictions can limit contact display after a verified erasure request.

**Next step:** The warehouse team inspects and batches the parcel; the customer can use the generated tracking number on the public tracking page.

### External Shipments

**Section name:** External Shipments.

**Purpose:** Lists and opens off-platform customer consignments.

**Why it matters:** Staff can distinguish non-platform consignments from platform orders while using the same downstream package and logistics process.

**What the user sees:** External tracking number, customer or reference information, destination, and shipment status.

**What the user does:** Searches or opens an external shipment record.

**Behind the scenes:** Warehouse roles can create and read these records; Country Rep roles can read country-scoped records but cannot create them. If contact data is privacy-restricted, the detail page displays a restriction notice.

**Next step:** Use the linked package in the same QC, consolidation, and tracking flow.

### Consolidation Queue

**Section name:** Consolidation Queue.

**Purpose:** Groups eligible parcels into an international shipment leg.

**Why it matters:** A consolidation lets several packages travel together while preserving each package’s final destination and its route history.

**What the user sees:** Packages ready for consolidation or at an intermediate transit hub, current/open batches, an origin hub selector, destination country/hub selectors, a handling-mode selector, and barcode or list-based package selection.

**What the user does:** Creates a batch for one next leg, scans or selects eligible packages, and chooses TRANSIT or IMPORT_REEXPORT handling when the selected country is an intermediate stop.

**Behind the scenes:** The system validates package status, current hub, route leg, final destination, and handling mode. It stores a numbered package-consolidation leg with the selected handling mode and recalculates batch weight, volume, and declared value. A package cannot be in two active consolidations at once.

**Next step:** Review the batch, mark it ready for export, and progress departure and transit updates.

### Consolidations

**Section name:** Consolidations.

**Purpose:** Lists and manages the status of route-leg batches.

**Why it matters:** Operators need to know which batches are open, ready, departed, in transit, arrived, or closed.

**What the user sees:** Consolidation code, origin-to-destination corridor, status, parcel count, weight, and volume.

**What the user does:** Filters the list and opens a batch detail page.

**Behind the scenes:** A consolidation represents one freight batch and one country-to-country leg. When marked in transit, the system creates a shipment code and stores carrier details.

**Next step:** Continue the leg in its detail page or open the next leg after an intermediate arrival.

### Consolidation detail

**Section name:** Consolidation detail.

**Purpose:** Records the milestones and carrier facts for one route leg.

**Why it matters:** Customers and receiving teams need a leg-by-leg record of the parcel’s progress.

**What the user sees:** Origin and destination, batch code, weight and volume, carrier and carrier reference when supplied, current location, departure and arrival dates, package list, and exception controls.

**What the user does:** Removes a package while the batch is open, marks a populated batch ready for export, records departure, records carrier and transit reference, adds location updates, marks arrival at the destination, or reports a delay, customs, missing-parcel, or damage exception.

**Behind the scenes:** The service applies state transitions and records tracking events and audit logs. Arrival at a transit stop can set TRANSIT parcels to AT_TRANSIT_HUB; IMPORT_REEXPORT parcels receive a customs declaration. At the final destination, a customs declaration is created for clearance. The system does not automatically plan or open a subsequent country leg.

**Next step:** At an intermediate transit hub, authorized operations staff decide and manually create the next country leg; at the final destination, clear customs.

### Customs

**Section name:** Customs.

**Purpose:** Lists customs records waiting for preparation, declaration, query response, or clearance.

**Why it matters:** A final import or an intermediate import/re-export stop needs a recorded customs decision before the parcel can proceed.

**What the user sees:** Customs declarations with corridor, batch or package, handling mode, HS code, value, duty/VAT, status, and notes.

**What the user does:** Filters the queue and opens a declaration.

**Behind the scenes:** Country-scoped users see declarations for their assigned country; the API requires customs permission for updates.

**Next step:** Record the declaration details or resolve a raised customs query.

### Customs declaration detail

**Section name:** Customs declaration detail.

**Purpose:** Records the customs data and clearance decision for a package or batch leg.

**Why it matters:** A transit stop that requires import/re-export handling must not be treated as the final delivery country; the final destination must still be reached.

**What the user sees:** Declaration status and route context, form fields for HS code, declared value, duty, VAT, notes, and query response controls.

**What the user does:** Declares the goods, raises a query with a note, or clears a valid declaration.

**Behind the scenes:** Clearing an intermediate package declaration returns it to READY_FOR_CONSOLIDATION so it can take the next leg. Clearing the final-country declaration advances it to READY_FOR_DELIVERY. The system logs a tracking event and sends a customs-cleared notification where the relevant contact and notification configuration are available.

**Next step:** For an intermediate stop, open the next consolidation leg; for a final stop, arrange customer pickup or delivery.

### Exceptions

**Section name:** Exceptions.

**Purpose:** Tracks problems such as failed QC, damage, missing parcels, weight mismatch, and customs holds.

**Why it matters:** A problem should be assigned and resolved with a recorded explanation rather than silently skipped.

**What the user sees:** Open, in-review, resolved, or all exception records; type, severity, linked package or consolidation, owner, notes, and resolution.

**What the user does:** Claims an exception, records a resolution, and chooses an available recovery action such as reopening a package for consolidation or recording a weight override.

**Behind the scenes:** The exception list is readable by Warehouse and Country Rep roles, but assigning and resolving warehouse exceptions currently requires packages.qc. The Country Rep roles do not have that permission, so the visible action forms fail with a server-side 403 for those users.

**Next step:** Warehouse staff with QC authority resolve it, or an admin handles escalation; the package then returns to a valid workflow state if the recovery action permits it.

### Messages

**Section name:** Messages.

**Purpose:** Provides the shared conversation inbox to warehouse staff.

**Why it matters:** Operational questions can be handled in the same customer/supplier thread context.

**What the user sees:** Threads, counterpart, country, order or product context, status, messages, translation text where supplied, and quote fields.

**What the user does:** Opens a thread and sends an update or reply.

**Behind the scenes:** The shared chat API records message text, language, context, and optional quote details; realtime hooks refresh the open thread.

**Next step:** The customer, supplier, or other authorized participant continues the conversation.

## 4. Country Representative journey

### Journey at a glance

The Country Rep (COUNTRY_REP or KENYA_OPS role) works the destination-country side of the same logistics records. The current user interface displays the assigned country in the portal title and uses the shared Warehouse route tree. The role can review country-scoped packages and external shipments, verify manual payments for its assigned country, confirm arrivals, handle customs, complete delivery, and access the shared inbox. It cannot perform Vietnam warehouse intake, product QC, labels, create external intake records, or create outbound consolidations.

### Dashboard

**Section name:** Dashboard.

**Purpose:** Shows logistics work counts in the shared warehouse dashboard.

**Why it matters:** The representative can quickly see queues that need attention and open the relevant country operations page.

**What the user sees:** Operational counts and links for packages, customs, consolidations, exceptions, and other available warehouse queues. The portal title includes the configured assigned country.

**What the user does:** Opens an available queue or a shipment, package, payment, customs, or exception record.

**Behind the scenes:** Role permissions and country filters determine what records and mutations the server permits. KENYA_OPS and COUNTRY_REP use the assigned country, defaulting to KE when it is unset.

The shared dashboard counter endpoint currently counts packages and consolidations globally; it does not apply the representative’s assigned-country filter. Treat those dashboard figures as overall operational counts rather than the representative’s country-only workload.

**Next step:** Verify a manual payment, confirm a shipment-leg arrival, clear customs, or arrange handoff.

### Country Payments

**Section name:** Country Payments.

**Purpose:** Reviews manual bank-transfer and mobile-money payments for the representative’s corridor.

**Why it matters:** An order cannot enter supplier fulfillment until its payment has been accepted.

**What the user sees:** Country, order, customer email, payment provider, local or KES amount, reference, submitted proof, and confirm/reject controls.

**What the user does:** Checks the receipt or reference and confirms or rejects a pending manual payment.

**Behind the scenes:** The API filters payment records to the assigned shipping country. A successful confirmation marks payment successful, advances the order through its payment state, and can start supplier notifications and fulfillment. The server rejects an attempt to confirm another country’s payment.

**Next step:** The supplier receives its order portion after payment confirmation; rejected payments remain outside fulfillment until resolved.

### External Shipments

**Section name:** External Shipments.

**Purpose:** Reads records for off-platform customer parcels destined for the assigned country.

**Why it matters:** These customers still need destination-side logistics visibility even though they did not buy through the storefront.

**What the user sees:** Country-scoped shipment records, tracking references, status, and detail pages. Contact details can be restricted after a privacy request.

**What the user does:** Reviews a shipment or follows it to package and customs detail.

**Behind the scenes:** Country Rep is read-only for external shipment creation; the backend scopes results by assigned destination country.

**Next step:** Review the package and its arrival, customs, and delivery status.

### Package Registry

**Section name:** Package Registry.

**Purpose:** Provides read access to parcels traveling to the representative’s country.

**Why it matters:** The destination representative can confirm current package state and open its operational details.

**What the user sees:** Package code, tracking number, status, QC, weight, and volume with status filtering and a search box.

**What the user does:** Filters and opens a package.

**Behind the scenes:** The backend restricts package visibility to the assigned destination corridor. The same list query currently searches package code only, despite the UI hint mentioning tracking number.

**Next step:** Use package detail for status context; complete customs or delivery actions that the role is authorized to perform.

### Consolidations

**Section name:** Consolidations.

**Purpose:** Reads country-relevant route-leg batches and confirms their arrival.

**Why it matters:** The destination team needs to acknowledge a physical arrival before customs or onward movement proceeds.

**What the user sees:** Consolidation code, origin/destination corridor, status, count, weight, and volume.

**What the user does:** Opens a consolidation, checks its carrier and contents, confirms arrival, and can report a shipment exception.

**Behind the scenes:** The API limits a representative to batches destined for the assigned country. Arrival creates package arrival states and, where required, customs declarations. The permission exists for a country representative to confirm arrival.

**Next step:** Clear customs at a required clearance stop. If this is an intermediate stop, staff must manually create an onward leg after clearance or transit handling.

### Customs & Clearance

**Section name:** Customs & Clearance.

**Purpose:** Handles declarations and decisions for the assigned destination corridor.

**Why it matters:** Customs must be declared and cleared before final delivery or onward transit can continue.

**What the user sees:** A country-filtered customs queue and details such as package/batch, handling mode, HS code, declared value, duty, VAT, status, and notes.

**What the user does:** Enters a declaration, raises or responds to a query, and clears the declaration when approved.

**Behind the scenes:** The customs service records state changes, audit information, package status and tracking events. Intermediate clearance returns a parcel to the consolidation queue; final-country clearance makes it ready for delivery.

**Next step:** Build the next route leg for an intermediate stop or record final customer handoff at the final country.

### Exceptions

**Section name:** Exceptions.

**Purpose:** Makes logistics problems visible to the country team.

**Why it matters:** The country team may be the first to notice a missing, late, damaged, or customs-held parcel.

**What the user sees:** Exception type, severity, associated entity, description, status, owner, and resolution details.

**What the user does:** The screen displays claim/assign and resolve/recovery controls.

**Behind the scenes:** Listing is allowed for the representative role, but warehouse exception assignment and resolution use the packages.qc permission, which Country Rep roles do not have. Those visible controls fail with a server-side 403. This is a confirmed UI and permission mismatch; use an authorized Warehouse or Admin role for resolution.

**Next step:** Escalate the exception to an authorized resolver and continue once the record has a valid resolution.

### Messages

**Section name:** Messages.

**Purpose:** Gives the representative access to the shared customer, supplier, and operational chat inbox.

**Why it matters:** The team can communicate updates and answer shipment or payment questions with order and country context.

**What the user sees:** Threads, partner aliases, country, type, status, message history, translations where present, and optional quoted price/MOQ.

**What the user does:** Opens a relevant thread and sends an update.

**Behind the scenes:** The shared messaging API records and distributes messages; any translation is shown from the data returned by the chat service.

**Next step:** The other participant receives the message and replies in that thread.

### Final delivery handoff

**Section name:** Package detail handoff (opened from Package Registry).

**Purpose:** Records the final pickup or delivery when customs has made the package ready for delivery.

**Why it matters:** A final scan and recipient record gives the customer and business a clear completion event.

**What the user sees:** When a package is READY_FOR_DELIVERY, the shared package detail screen can show recipient name, delivery method, and notes fields.

**What the user does:** Enters the recipient’s name, selects office pickup or courier method, adds dispatch notes when needed, and marks the package delivered.

**Behind the scenes:** The API allows delivery completion to Country Rep and KENYA_OPS roles, records a delivery event, updates package/order state, and can send a notification.

**Next step:** The customer sees DELIVERED on tracking and can submit an eligible review or return request.

## Shared behavior and role boundaries

- Portal route guards provide a first layer of access control; backend dependencies enforce each protected action.
- Supplier, admin/staff, warehouse, and country operations are separate roles. A frontend link or a visible button does not grant permission by itself.
- Staff-facing state changes commonly create audit entries and package/order tracking events. Notification jobs are queued for selected status changes; delivery depends on the configured worker and providers.
- Customer-visible tracking is built from stable order or external-shipment tracking references, package events, and ordered consolidation-leg history.
- A multi-country route remains one final-destination order or shipment. Its route is a sequence of consolidation legs; an intermediate country does not replace the final destination.
- Product, guide, promotion, and payment decisions can involve Admin even though Admin is not one of the four requested journeys.

