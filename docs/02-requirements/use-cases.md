@'
# TripSphere — Use Case Specifications & Core User Journeys (Journeys A–E)

- **Document Version:** 1.0
- **Date:** December 2026
- **Related Documents:** `urs.md`, `user-stories.md`, `srs.md`

## 1. Use Case Index (`UC-01` – `UC-10`)

| Use Case ID | Use Case Name | Primary Actor(s) | Linked Requirements | Primary Modules |
| :--- | :--- | :--- | :--- | :--- |
| **UC-01** | Authenticate, Manage Profile & Export/Erase Personal Data | `TRAVELLER`, `ORGANISER` | `UR-01`, `UR-02`, `UR-16`, `FR-001`–`FR-004` | `M01` |
| **UC-02** | Create Trip, Invite Group Members & Enforce Privacy Scope | `TRAVELLER`, `ORGANISER` | `UR-01`, `UR-12`, `FR-010`–`FR-012` | `M02` |
| **UC-03** | Discover Destinations, POIs, Weather & Multi-Service Offers | `TRAVELLER`, `ORGANISER` | `UR-03`, `UR-15`, `FR-015`–`FR-022` | `M03`, `M04` |
| **UC-04** | Build Versioned Itinerary & Validate Buffers / Multi-Currency Costs | `TRAVELLER`, `ORGANISER` | `UR-04`, `FR-030`–`FR-034` | `M05` |
| **UC-05** | Create/Cancel Idempotent Reservation & Track Simulated Payment | `TRAVELLER`, `ORGANISER` | `UR-05`, `UR-09`, `UR-15`, `FR-035`–`FR-039` | `M06` |
| **UC-06** | Upload Synthetic Travel Document & Run Async CV/OCR/Extraction | `TRAVELLER`, `ORGANISER` | `UR-05`, `UR-06`, `FR-040`–`FR-042`, `NFR-18` | `M07` |
| **UC-07** | Inspect Collisions & Approve/Edit Extraction via HITL Review Queue | `REVIEWER`, `TRAVELLER` | `UR-06`, `UR-07`, `UR-09`, `FR-043`–`FR-045` | `M08` |
| **UC-08** | Query Grounded RAG Knowledge & Citation Assistant | `TRAVELLER`, `REVIEWER` | `UR-10`, `FR-050`–`FR-052`, `NFR-04`, `NFR-17` | `M10` |
| **UC-09** | Generate 3-Variant AI Plan & Draft Approved Negotiation Counter-Offer | `TRAVELLER`, `ORGANISER` | `UR-08`, `UR-09`, `UR-11`, `FR-033`, `FR-053`–`FR-055` | `M11` |
| **UC-10** | Monitor Operational Health, Audit Logs & Zone Demand Forecasts | `SUPPORT_ADMIN`, `SUPPLIER_ADMIN`, `CONTENT_ADMIN`, `SYSTEM_ADMIN` | `UR-13`, `UR-14`, `FR-060`–`FR-063` | `M09`, `M12`, `M13`, `M14` |

---

## 2. Detailed Use Case Specifications

### UC-01: Authenticate, Manage Profile & Export/Erase Personal Data
- **Actors:** Primary Traveller (`STK-01`), Trip Organiser (`STK-02`).
- **Preconditions:** User has valid demo registration credentials; PostgreSQL is online.
- **Main Success Flow:**
  1. User submits login credentials to `POST /api/v1/auth/login/`.
  2. Django verifies hashed password, checks rate-limit counters, issues scoped session/JWT credentials, and logs a redacted `AuditEvent`.
  3. User updates profile preferences (dietary, accessibility, budget tier) marking sensitive items `PRIVATE` and public items `SHARED`.
  4. User triggers `GET /api/v1/profile/export/` to download a complete JSON archive of owned profile, trip, and document metadata.
- **Alternate & Exception Flows:**
  - *A1 (Account/Trip Erasure):* User invokes `DELETE /api/v1/profile/` or `DELETE /api/v1/trips/{id}/`; system erases/anonymizes PII and purges private files and Qdrant chunks while retaining anonymized immutable audit records.
  - *E1 (Unauthorized Cross-User Access):* Requesting another user's profile or private preferences returns `HTTP 403 PERMISSION_DENIED`.

### UC-02: Create Trip, Invite Group Members & Enforce Privacy Scope
- **Actors:** Trip Organiser (`STK-02`), Primary Traveller (`STK-01`).
- **Preconditions:** Actor is authenticated (`TRAVELLER` or `ORGANISER`).
- **Main Success Flow:**
  1. Actor submits trip title, `start_date`, `end_date`, `party_size`, base ISO-4217 currency, and `budget_cap` (`DECIMAL(12,2)`).
  2. System validates `start_date <= end_date` and `party_size >= 1`, creates `Trip` in `DRAFT` state, and assigns creator as `OWNER`/`ORGANISER` in `trip_member`.
  3. Organiser invites participants by email/handle with role `PARTICIPANT` or `ORGANISER`.
  4. Accepted members view shared trip schedules and `SHARED` preferences while `PRIVATE` preferences remain filtered out at the serializer/query layer.
- **Exception Flows:**
  - *E1 (Invalid Date Range or Currency):* Returns `HTTP 400 VALIDATION_ERROR` with field-level details.

### UC-03: Discover Destinations, POIs, Weather & Multi-Service Offers
- **Actors:** Primary Traveller (`STK-01`), Trip Organiser (`STK-02`).
- **Preconditions:** Destination/POI seed data and `SupplierAdapter` registry are active.
- **Main Success Flow:**
  1. User searches destinations and filters POIs by category (`ATTRACTION`, `RESTAURANT`, `SHOPPING`, `STAY`, `TRANSPORT`), radius (`ST_DWithin`), and accessibility tags.
  2. System returns PostGIS-filtered POIs with `© OpenStreetMap contributors` attribution and cached Open-Meteo seasonal guidance with retrieval timestamp and disclaimer.
  3. User queries multi-service offers across flights, accommodation, car hire, restaurants, activities, and shopping.
  4. Backend invokes registered `SupplierAdapter` implementations, normalizes prices (`DECIMAL(12,2)`), currencies, `valid_until` timestamps, and `source_mode` (`SIMULATED`, `CACHED`, `SANDBOX`), and renders a side-by-side comparison table.
- **Exception Flows:**
  - *E1 (Optional Sandbox Timeout):* Adapter degrades gracefully to cached/simulated results or returns a structured `ADAPTER_UNAVAILABLE` error without crashing the UI.

### UC-04: Build Versioned Itinerary & Validate Buffers / Multi-Currency Costs
- **Actors:** Primary Traveller (`STK-01`), Trip Organiser (`STK-02`).
- **Preconditions:** Trip exists and actor has edit permission (`OWNER` or `ORGANISER`).
- **Main Success Flow:**
  1. Actor creates or clones an `itinerary_version` (`DRAFT`) and adds `itinerary_item` entries linked to destinations or offers.
  2. System stores `start_at` and `end_at` in UTC (`timestamptz`) alongside the destination IANA timezone and displays local wall-clock times with explicit UTC offsets.
  3. Deterministic `ItineraryValidator` checks consecutive items for overlaps and minimum transfer buffers, attaching conflict warnings with the assumed transit duration source.
  4. Deterministic `TripCostCalculator` sums `DECIMAL(12,2)` item costs grouped by ISO-4217 currency (applying conversion only when an explicit dated FX snapshot is selected).
  5. Actor promotes the validated draft to `APPROVED`; PostgreSQL atomically demotes any previously active version so at most one version is `APPROVED`.
- **Exception Flows:**
  - *E1 (Insufficient Transfer Buffer):* Item saves with a non-blocking `INSUFFICIENT_TRANSFER_BUFFER` badge and clear travel-time rationale so the user can adjust timing before booking.

### UC-05: Create/Cancel Idempotent Reservation & Track Simulated Payment
- **Actors:** Primary Traveller (`STK-01`), Trip Organiser (`STK-02`), Supplier Adapter (`STK-07`).
- **Preconditions:** Approved itinerary item linked to an active non-expired offer; client supplies a unique `Idempotency-Key` header.
- **Main Success Flow:**
  1. Actor reviews reservation summary (including `source_mode` disclaimer) and confirms booking with `Idempotency-Key: <uuid>`.
  2. Django persists `Reservation` (`local_status = LOCAL_PENDING`, `supplier_status = UNCONFIRMED`) and `PaymentIntent` (`SIMULATED_AUTHORIZED`) within an atomic transaction.
  3. Backend calls `SupplierAdapter.create_reservation()` forwarding the `Idempotency-Key`.
  4. On affirmative response, Django records `provider_reference`, updates `supplier_status = SUPPLIER_CONFIRMED` and `local_status = CONFIRMED`, appends an immutable `reservation_event`, and emits a transactional outbox notification.
- **Alternate & Exception Flows:**
  - *A1 (Two-Step Cancellation):* Requesting cancellation sets `local_status = CANCEL_REQUESTED` first; `CANCELLED` is recorded only after supplier confirmation.
  - *E1 (Network Timeout & Client Retry):* If the adapter times out, `local_status` transitions to `PENDING_UNKNOWN` (never falsely `CONFIRMED`). Retrying with the same `Idempotency-Key` returns the existing reservation record without creating a duplicate row.
  - *E2 (Real Card PAN/CVV Rejected):* Any payload matching real payment card patterns is rejected immediately (`HTTP 400`) and scrubbed before logging.

### UC-06: Upload Synthetic Travel Document & Run Async CV/OCR/Extraction
- **Actors:** Primary Traveller (`STK-01`), Document Intelligence Worker (`M07`).
- **Preconditions:** Authenticated trip member; Redis and Celery document worker running.
- **Main Success Flow:**
  1. User uploads a synthetic PDF, PNG, or JPEG voucher to `POST /api/v1/documents/`.
  2. Django validates file extension, `python-magic` MIME signature, size (`<= 10 MB`), SHA-256 hash, and malware scanner check, stores the binary under an opaque UUID key outside the web root, creates `TravelDocument(status=UPLOADED)`, enqueues a Celery task, and returns `HTTP 202 Accepted`.
  3. Async worker runs OpenCV preprocessing (deskew, denoise, adaptive threshold), extracts text with normalized `[x, y, w, h]` bounding boxes via PyMuPDF/Tesseract OCR, classifies document type via the 8-class TorchVision CNN, and runs schema-validated Transformer/PEFT extraction.
  4. Worker persists `ExtractionRun` and `ExtractedField` rows with confidence scores and bounding-box evidence, then triggers `CollisionEngine` (`UC-07`).
- **Exception Flows:**
  - *E1 (Spoofed MIME, Oversize, or Path Traversal):* Upload is rejected immediately (`HTTP 400` or `415`), nothing is written to disk, and a security `AuditEvent` is logged.

### UC-07: Inspect Collisions & Approve/Edit Extraction via HITL Review Queue
- **Actors:** Support/Review Operator (`STK-03`), Primary Traveller (`STK-01`).
- **Preconditions:** `ExtractionRun` completed; `CollisionEngine` evaluated rules against existing trip, itinerary, and reservation records.
- **Main Success Flow:**
  1. `CollisionEngine` classifies exact duplicates (SHA-256 or matching `(supplier_id, supplier_reference)`) separately from semantic conflicts (date/time overlap, transfer buffer, traveller name mismatch, currency/amount discrepancy, expired cancellation deadline).
  2. Any extraction with `confidence < 0.85` or active `DocumentConflict` transitions to `NEEDS_REVIEW` without touching canonical `Trip`, `ItineraryItem`, or `Reservation` tables.
  3. Reviewer opens the Split-Screen Review Workspace, inspects highlighted bounding boxes on the original document alongside side-by-side conflict diffs, corrects field values if needed, enters a mandatory reason, and clicks `Approve`.
  4. PostgreSQL atomically updates canonical records, writes an immutable `ReviewDecision` (`before_json`, `after_json`, `reviewer_id`, `reason`), transitions status to `COMMITTED`, and emits an outbox event for RAG indexing (`UC-08`).
- **Alternate & Exception Flows:**
  - *A1 (Post-Approval Compensating Revision):* If a correction is needed after approval, `POST /api/v1/reviews/{id}/revise` creates a new revision record while preserving the original `ReviewDecision` intact.

### UC-08: Query Grounded RAG Knowledge & Citation Assistant
- **Actors:** Primary Traveller (`STK-01`), Support Operator (`STK-03`).
- **Preconditions:** Qdrant `knowledge_chunks` collection and PostgreSQL FTS index populated from `APPROVED`/`COMMITTED` documents and attributed destination policies.
- **Main Success Flow:**
  1. User submits a natural-language question via `POST /api/v1/knowledge/query`.
  2. Django verifies user/trip permissions and passes server-derived ACL filters (`owner_id`, `trip_id`, `allowed_role_ids`, active `effective_from/to`) to `services/rag-agent`.
  3. Hybrid retriever runs dense Qdrant search + PostgreSQL FTS lexical search under the mandatory ACL filter, fuses via Reciprocal Rank Fusion (RRF), and reranks with a local cross-encoder.
  4. Local LLM synthesizes a response strictly from untrusted-delimited passages, returning inline versioned citations (`document_id`, `version`, `page`, `heading`, `quote_snippet`) and `retrieval_trace_id`.
- **Exception Flows:**
  - *E1 (Missing, Expired, or Unauthorized Evidence):* When top rerank confidence falls below threshold or passages belong to another user, the assistant explicitly states: *"I cannot verify this rule from approved current sources"* with zero fabricated policy claims.

### UC-09: Generate 3-Variant AI Plan & Draft Approved Negotiation Counter-Offer
- **Actors:** Trip Organiser (`STK-02`), Primary Traveller (`STK-01`), LangGraph Orchestrator (`M11`).
- **Preconditions:** Trip exists with destination/budget constraints; LangGraph PostgreSQL checkpointer and allow-listed tool registry are active.
- **Main Success Flow:**
  1. User triggers `POST /api/v1/plans/generate` specifying priorities and budget cap.
  2. LangGraph invokes backend-authorized read tools (`search_local_offers`, `retrieve_policy`, `forecast_zone_demand`) and generates 3 distinct proposals: **Budget-Focused**, **Balanced**, and **Experience-Focused**.
  3. Deterministic `ItineraryValidator` and `TripCostCalculator` validate every proposal outside the LLM, attaching per-item rationales, source offer IDs, and uncertainty notes.
  4. Graph pauses at a PostgreSQL-checkpointed HITL interrupt (`DRAFT` status); zero booking APIs are called.
  5. User reviews proposals in the UI and submits explicit approval (`POST /api/v1/approvals/{id}/decide`) carrying the SHA-256 `action_payload_hash`, resuming the graph to promote the chosen draft itinerary.
- **Alternate & Exception Flows:**
  - *A1 (Quote Comparison & Counter-Offer Drafting):* User selects a verified non-expired `QuoteOffer` and target price; LangGraph drafts a polite counter-offer (`DRAFT`), pauses for user edit/approval, and logs an immutable `NegotiationMessage` upon approval without ever auto-accepting or paying.
  - *E1 (Payload Tampering Between Approval Request & Execution):* If underlying offer/itinerary parameters changed after approval generation, SHA-256 hash verification fails closed and forces fresh user review.

### UC-10: Monitor Operational Health, Audit Logs & Zone Demand Forecasts
- **Actors:** Support Admin, Supplier Admin, Content Admin, System Admin (`STK-03`–`STK-06`).
- **Preconditions:** Actor holds an authorized admin role; BentoML forecast service, Evidently monitor, and internal `n8n` workflows are running.
- **Main Success Flow:**
  1. Admin opens the role-gated Admin Console (`/api/v1/admin/*`).
  2. System Admin inspects live service health (Postgres, Redis, Qdrant, Firestore, Workers, BentoML, n8n), redacted correlation-ID audit trails, and Evidently drift reports.
  3. Transport Analyst/System Admin queries hourly pickup demand forecasts (`/api/v1/forecasts/zones/{id}`) served by the champion model in BentoML and inspects holdout actual-vs-predicted charts alongside Model Card limitations.
  4. Internal `n8n` workflows execute scheduled data refreshes, `NEEDS_REVIEW` SLA reminders, supplier status polls, and failure alerts using HMAC-signed webhooks and least-privilege service tokens.
- **Exception Flows:**
  - *E1 (Privilege Escalation Attempt):* A `TRAVELLER` or unauthorized admin role requesting restricted admin endpoints receives `HTTP 403` and triggers a security `AuditEvent`.

---

## 3. Core End-to-End User Journeys (`Journeys A–E`)

### Journey A: Multi-Service Trip Creation, Discovery, Itinerary Assembly & Idempotent Booking
1. **Trip Setup (`M01`, `M02`):** `Kavindi` logs in, verifies `PRIVATE` dietary/accessibility preferences, creates a 5-day trip with base currency `USD` and budget `2500.00`, and invites `Nimal` as `PARTICIPANT`.
2. **Discovery & Comparison (`M03`, `M04`):** `Kavindi` filters destination POIs within 5 km (seeing `© OpenStreetMap contributors` and cached Open-Meteo weather guidance) and compares `SIMULATED` flight, hotel, car-hire, restaurant, and activity offers side by side.
3. **Itinerary & Validation (`M05`):** She adds items to `Itinerary Version 1 (DRAFT)`. `ItineraryValidator` flags a tight airport-to-hotel transfer buffer with assumed transit time; she adjusts the check-in window, reviews exact multi-currency totals from `TripCostCalculator`, and promotes Version 1 to `APPROVED`.
4. **Booking Wallet & Idempotency (`M06`):** She confirms the hotel offer with `Idempotency-Key: k-101`. Simulated payment authorizes (`SIMULATED_AUTHORIZED`), `SupplierAdapter` returns `provider_reference = SIM-HTL-8821` (`SUPPLIER_CONFIRMED`), and the Booking Wallet displays the live status timeline via WebSockets and Firestore projection.

### Journey B: Synthetic Document Upload, OCR/CV, Deterministic Collision & HITL Approval
1. **Secure Upload (`M07`):** `Kavindi` uploads a synthetic hotel voucher PNG showing check-in on `12 June` into a trip whose approved itinerary starts on `13 June`. Django validates MIME/size/SHA-256, stores the file privately, and returns `202 Accepted`.
2. **Async Intelligence (`M07`):** The Celery worker deskews the image with OpenCV, extracts text and normalized bounding boxes with Tesseract OCR, classifies it as `hotel_voucher` via the TorchVision CNN, and extracts structured JSON fields with confidence scores.
3. **Collision Detection (`M08`):** `CollisionEngine` detects a `DATE_MISMATCH` semantic conflict against the existing `13 June` stay and routes the extraction to `NEEDS_REVIEW` without overwriting canonical records.
4. **Side-by-Side HITL Commit (`M08`):** Reviewer `Tharushi` opens the split-screen Review Queue, sees the highlighted `12 June` bounding box next to the `13 June` itinerary link, edits the approved value, enters reason `"Verified revised early check-in voucher"`, and clicks `Approve`. PostgreSQL commits the update atomically and preserves the original extraction and `ReviewDecision` in immutable audit history.

### Journey C: Grounded RAG Policy & Itinerary Q&A with ACL Isolation
1. **Approved Indexing (`M10`):** Upon `COMMITTED` status in Journey B, the approved voucher and attributed destination cancellation policies are chunked, embedded locally (`BAAI/bge-small-en-v1.5`), and indexed in Qdrant with `owner_id`, `trip_id`, `version`, and `effective_to` payloads.
2. **Cited Answer (`M10`):** `Kavindi` asks: *"What is the free cancellation deadline for my hotel?"* Hybrid Qdrant + PostgreSQL FTS retrieval filters strictly to her `trip_id`, reranks top chunks, and returns the exact deadline with a clickable inline citation (`doc_id`, `v1`, `page 1`).
3. **No-Answer & Cross-Tenant Guardrail (`M10`):** When `Kavindi` asks about an undocumented visa rule, the assistant refuses to guess (*"I cannot verify this rule from approved current sources"*). When another user queries `Kavindi`'s booking code, server-derived ACL pre-filtering blocks all chunks (`0%` leakage).

### Journey D: Quote Comparison & Human-Approved Negotiation Counter-Offer Drafting
1. **Quote Capture (`M04`, `M11`):** Organiser `Nimal` requests group airport transfer quotes (`QuoteRequest`) and receives two verified, non-expired `QuoteOffer` responses (`460.00 USD` and `430.00 USD`).
2. **LangGraph Drafting (`M11`):** `Nimal` sets a target price of `385.00 USD` with flexible pickup window (`±30 min`) and triggers `POST /api/v1/quotes/{id}/draft-counter`. LangGraph validates offer expiry, drafts a polite counter-offer referencing verified terms, and pauses at a PostgreSQL-checkpointed HITL interrupt (`status = DRAFT`).
3. **Approval & Immutable Log (`M11`):** `Nimal` edits one sentence in the Negotiation Workbench and clicks `Approve & Export` (`ApprovalEvent` bound to SHA-256 `action_payload_hash`). TripSphere records the approved `NegotiationMessage` without autonomously binding payment or external acceptance.

### Journey E: Flight Delay Disruption, Knock-On Conflict Detection & Safe Replanning
1. **Disruption Signal (`M04`, `M06`):** A simulated/sandbox flight status poll reports a 3-hour arrival delay on `Kavindi`'s outbound flight (`local_status` updated via validated adapter event).
2. **Knock-On Detection (`M05`, `M08`):** Deterministic `ItineraryValidator` and `CollisionEngine` immediately flag downstream collisions: `INSUFFICIENT_TRANSFER_BUFFER` for the airport pickup and an evening restaurant reservation falling before adjusted arrival.
3. **Governed Replanning (`M11`, `M06`):** `Kavindi` requests a disruption replan in LangGraph, compares proposed shift options (`DRAFT` itinerary version), explicitly approves the updated schedule, and submits a two-step modification/cancellation request (`CANCEL_REQUESTED` -> `CANCELLED` only upon supplier confirmation).
'@ | Set-Content -Path "docs\02-requirements\use-cases.md" -Encoding utf8