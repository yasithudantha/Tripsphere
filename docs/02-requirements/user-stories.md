@'
# TripSphere — User Stories and Acceptance Criteria

- **Document Version:** 1.0
- **Date:** December 2026
- **Related Documents:** `urs.md`, `personas.md`, `srs.md` (Sprint S01)

## Epic E03: Identity, Profiles & Access Isolation (`S03`)
- **US-03-01 (`M`, `UR-02`, `UR-16`):** As a Primary Traveller (`Kavindi`), I want to register an account, configure my dietary and accessibility preferences with `PRIVATE` visibility, and export my profile JSON so that my personal constraints stay secure.
  - **Given** two registered travellers `Traveller A` and `Traveller B`, **When** `Traveller B` requests `GET /api/v1/profile/` or `Traveller A`'s preferences, **Then** the API returns `HTTP 403 PERMISSION_DENIED` and zero records are leaked.

## Epic E04: Destination Catalogue & Geospatial Discovery (`S04`)
- **US-04-01 (`M`, `UR-03`):** As a Traveller, I want to filter destination POIs by category (attraction, restaurant, shopping, stay, transport), distance radius, and wheelchair accessibility with clear OpenStreetMap and weather attributions.
  - **Given** a seeded destination with attributed POIs and cached Open-Meteo seasonal guidance, **When** I search within 5 km for accessible restaurants, **Then** matching POIs return in under 1 second (p95 on 50k POIs) displaying `© OpenStreetMap contributors` and weather retrieval timestamp + disclaimer.

## Epic E05: Supplier Adapters & Multi-Service Offer Comparison (`S05`)
- **US-05-01 (`M`, `UR-03`, `UR-15`):** As a Traveller, I want to search and compare flight, hotel, car-hire, restaurant, activity, and shopping offers side by side with visible source badges (`SIMULATED`, `CACHED`, `SANDBOX`).
  - **Given** a multi-service offer search in the local simulator, **When** results render in the UI, **Then** every offer displays fixed-precision price + ISO currency, `valid_until` expiry time, cancellation terms, and a prominent `SIMULATED` badge.

## Epic E06: Trip Workspace, Versioned Itinerary & Conflict/Cost Engine (`S06`)
- **US-06-01 (`M`, `UR-01`, `UR-04`, `UR-12`):** As a Trip Organiser (`Nimal`), I want to create a shared trip, invite group participants, build versioned daily itineraries, and receive immediate transfer-buffer warnings and multi-currency cost breakdowns when times change.
  - **Given** an itinerary with a flight arriving at `14:00` and an activity starting at `14:30` in a distant location, **When** the activity is added or the flight arrival is delayed, **Then** the system flags an `INSUFFICIENT_TRANSFER_BUFFER` conflict and displays the assumed travel-time source (`Blueprint §4.4 AC #1`).
  - **Given** itinerary items priced in `USD` and `EUR`, **When** the cost summary calculates totals, **Then** currencies are summed separately using exact `DECIMAL(12,2)` arithmetic unless an explicit dated FX rate table is applied.

## Epic E07: Booking Wallet, Idempotent Reservations & Simulated Payments (`S07`)
- **US-07-01 (`M`, `UR-05`, `UR-09`, `UR-15`):** As a Traveller, I want to confirm an approved itinerary item into a simulated reservation with idempotency protection and track its status history in my Booking Wallet.
  - **Given** a supplier network timeout after a reservation request, **When** the client retries with the exact same `Idempotency-Key`, **Then** the system does not create a duplicate local reservation and keeps `local_status = PENDING_UNKNOWN` until the supplier confirms (`Blueprint §4.4 AC #4`).
  - **Given** a cancellation request for a confirmed reservation, **When** the supplier has not yet confirmed cancellation, **Then** the reservation displays `CANCEL_REQUESTED` rather than `CANCELLED` or `REFUNDED`.

## Epic E11 & E12: Document Vault, OCR/CV, Collision Detection & HITL Review (`S11`–`S12`)
- **US-12-01 (`M`, `UR-06`, `UR-07`, `UR-09`):** As a Traveller and Support Reviewer (`Tharushi`), I want uploaded vouchers to extract structured fields with bounding-box evidence, detect collisions against existing bookings, and require human review before updating canonical records.
  - **Given** a voucher with a hotel check-in on `12 June` and a conflicting itinerary stay beginning `13 June`, **When** extraction completes and enters review, **Then** the conflict is shown side by side with links to both source records and no automatic overwrite occurs (`Blueprint §4.4 AC #2`).
  - **Given** a reviewer edits a field and clicks `Approve` with a mandatory reason, **When** the transaction commits, **Then** canonical records update atomically while the original extraction and prior `ReviewDecision` remain preserved in immutable audit history.

## Epic E13: Grounded RAG Knowledge & Citation Assistant (`S13`)
- **US-13-01 (`S`, `UR-10`):** As a Traveller, I want to ask policy and itinerary questions and receive answers cited to my approved documents—or a clear refusal if no valid source exists.
  - **Given** a RAG question about a hotel cancellation rule, **When** an approved current policy passage exists under my trip ACL, **Then** the answer cites the document ID, version, and page; **When** no valid passage exists (or the passage belongs to another traveller), **Then** the assistant states that it cannot verify the rule (`Blueprint §4.4 AC #5`).

## Epic E14: Stateful LangGraph AI Planner & Negotiation Support (`S14`)
- **US-14-01 (`M`, `UR-08`, `UR-09`):** As a Traveller, I want the AI Planner to generate Budget, Balanced, and Experience itinerary variants with deterministic cost/buffer validation and wait for my explicit approval before creating any booking.
  - **Given** an AI-generated itinerary proposal, **When** the traveller has not explicitly approved it, **Then** zero reservation APIs are called (`Blueprint §4.4 AC #3`).
- **US-14-02 (`S`, `UR-11`, `UR-09`):** As a Trip Organiser, I want to compare verified supplier quotes and have the AI draft a polite counter-offer within my target budget for my review and manual approval.
  - **Given** a verified non-expired quote of `450.00 USD` and a user target of `390.00 USD`, **When** a counter-offer draft is generated, **Then** it remains in `DRAFT` state until human edit/approval and never binds payment or acceptance autonomously.

## Epic E15–E18: Internal Ops Automation, Admin Console, Forecasting & Production (`S15`–`S18`)
- **US-15-01 (`S`, `UR-13`):** As a Support or System Admin (`Ruwan` / `Dilini`), I want automated review reminders, supplier status polling, service health checks, and redacted correlation-ID audit logs in one console.
  - **Given** an extraction sitting in `NEEDS_REVIEW` beyond the SLA threshold, **When** internal `n8n` Workflow B triggers, **Then** a reviewer notification is dispatched using scoped credentials while Django remains the sole source of truth.
- **US-16-01 (`S`, `UR-14`):** As a Transport Analyst, I want hourly pickup demand forecasts for selected taxi zones alongside chronological holdout actual-vs-predicted charts and Model Card limitations.
  - **Given** a selected zone and forecast origin $t$, **When** I inspect the Forecast Dashboard, **Then** I see predicted demand, confidence bounds, historical actuals, and exact model/dataset version metadata.
'@ | Set-Content -Path "docs\02-requirements\user-stories.md" -Encoding utf8