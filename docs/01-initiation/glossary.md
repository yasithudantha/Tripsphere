@'
# TripSphere — Domain and Technical Glossary

- **Document Version:** 1.0
- **Date:** December 2026
- **Related Documents:** `scope-statement.md`, `srs.md` (Sprint S01), `data-dictionary.md` (Sprint S02)

## 1. Travel, Commercial & Booking Terms

| Term | Authoritative Definition in TripSphere |
| :--- | :--- |
| **Destination** | A geographical city, region, or travel hub stored with IANA timezone identifier, WGS-84 coordinates (`PostGIS`), seasonal climate profile, and provenance metadata. |
| **Point of Interest (POI)** | A categorized venue or location within a destination (attraction, restaurant, shopping venue, accommodation, or transport stop) attributed to a licensed data source such as OpenStreetMap. |
| **Offer** | A time-bounded, normalized service option returned by a `SupplierAdapter` (flight, stay, car hire, restaurant, activity, or shopping item) containing price, ISO-4217 currency, validity timestamp (`valid_until`), terms, and mandatory `source_mode`. An offer is **not** a confirmed booking. |
| **Source Mode (`source_mode`)** | Mandatory provenance tag indicating how an offer or record was obtained: `SIMULATED` (local deterministic simulator), `CACHED` (stored snapshot), `SANDBOX` (external developer test environment), or `SUPPLIER_CONFIRMED` (authoritative provider confirmation). |
| **Quote / Quote Request** | A structured request for tailored pricing or terms on a candidate service (`quote_request`) and the corresponding timestamped, source-backed supplier response (`quote_offer`) used in negotiation support. |
| **Counter-Offer Draft** | A human-reviewed, AI-assisted negotiation message composed strictly from verified offer terms and user-defined budget/flexibility limits. Never transmitted or accepted autonomously. |
| **Reservation** | A formal booking record linked to an approved offer and trip, maintaining separate `local_status` (TripSphere workflow state) and `supplier_status` (external provider state), an `idempotency_key`, and an immutable `reservation_event` history. |
| **Supplier-Confirmed** | A reservation or change state entered **only** after an explicit affirmative confirmation response and `provider_reference` are received from the supplier adapter. |
| **Voucher / Travel Document** | An uploaded synthetic PDF or image artifact (ticket, hotel voucher, car-hire agreement, receipt, insurance summary, or cancellation policy) stored in the private Document Vault for OCR, extraction, and reconciliation. |

## 2. Itinerary & Scheduling Terms

| Term | Authoritative Definition in TripSphere |
| :--- | :--- |
| **Trip** | The top-level container representing a planned journey with owner, invited members (`trip_member`), date range, base ISO-4217 currency, and lifecycle status. |
| **Itinerary Version** | An immutable or editable snapshot (`itinerary_version`) of a trip's scheduled items. Only one version per trip may hold `APPROVED` / active status at any moment; AI proposals start as `DRAFT` versions. |
| **Itinerary Item** | A single scheduled activity, flight, stay, transfer, or meal within an itinerary version, stored in UTC (`timestamptz`) alongside its destination IANA timezone and optional links to an `offer` or `reservation`. |
| **Transfer Buffer** | The deterministic minimum travel/transition window required between consecutive itinerary items (e.g., flight arrival to distant hotel check-in), computed using geospatial distance and documented transit assumptions. |

## 3. Document Intelligence, Collision & HITL Terms

| Term | Authoritative Definition in TripSphere |
| :--- | :--- |
| **Extraction Run** | A versioned execution (`extraction_run`) of the OCR + ML/LLM extraction pipeline on a specific `travel_document`, recording `model_name`, `model_version`, `parser_version`, and timestamps. |
| **Extracted Field** | A candidate structured key-value field proposed by an extraction run, paired with a confidence score (`0.0–1.0`) and source evidence (page number, text span, and normalized bounding box). |
| **Collision** | Any exact duplication or semantic inconsistency detected deterministically between a newly extracted document and existing trip, itinerary, or reservation records. |
| **Exact Duplicate** | A collision triggered when an uploaded file matches an existing SHA-256 hash or an identical `(supplier_id, supplier_reference, document_type)` already attached to the trip. |
| **Semantic Conflict** | A domain discrepancy flagged for human review, such as overlapping stays, activity outside flight arrival/departure bounds, insufficient transfer buffer, traveller name mismatch, currency/amount discrepancy, or expired cancellation deadline. |
| **Human-in-the-Loop (HITL)** | A mandatory governance gate requiring an authorized human (`traveller`, `organiser`, or `reviewer`) to inspect evidence and explicitly approve, edit, or reject AI proposals before canonical database records change or external side effects occur. |
| **Payload Hash (`action_payload_hash`)** | A cryptographic SHA-256 digest of the exact action parameters displayed to a human approver. If underlying data changes before execution, the hash mismatch invalidates approval and forces re-review. |

## 4. Architecture, RAG, Agent & MLOps Terms

| Term | Authoritative Definition in TripSphere |
| :--- | :--- |
| **System of Record (SoR)** | The single authoritative data store for canonical business truth. In TripSphere, **PostgreSQL + PostGIS** is the sole SoR (`ADR-002`). |
| **Projection** | A derived, non-authoritative read model synchronized asynchronously from PostgreSQL (specifically **Firebase Firestore Emulator** for live activity feeds and **Qdrant** for RAG vector chunks). |
| **Transactional Outbox** | A database table (`notification_outbox`) written within the same ACID transaction as canonical state mutations, guaranteeing reliable asynchronous event delivery without distributed two-phase commit. |
| **Idempotency Key** | A client-supplied unique token (`Idempotency-Key`) attached to retryable mutation requests (such as creating or cancelling a reservation) so duplicate network retries return the original result without creating duplicate bookings. |
| **Grounded Citation** | A verifiable inline reference linking an AI-generated RAG claim to a specific approved source document ID, version, page number, and heading retrieved under the user's ACL permissions. |
| **Forecast Origin ($t$)** | The exact timestamp at which a transport-demand prediction is generated; all model input features must be strictly observable at or before $t$ to prevent target leakage. |
| **Target Leakage** | Any modeling error where information from the prediction horizon ($> t$) or test/validation splits influences feature engineering, scaling, threshold selection, or training. |
'@ | Set-Content -Path "docs\01-initiation\glossary.md" -Encoding utf8