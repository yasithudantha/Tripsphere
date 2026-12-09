@'
# TripSphere — Field-Level Data Dictionary & Retention/Privacy Governance

- **Document Version:** 1.0
- **Date:** December 2026
- **Related Documents:** `database-schema-erd.md`, `srs.md`, `glossary.md`, `ADR-002`, `ADR-008`, `ADR-009`

## 1. Global Data Standards & Sensitivity Classifications

### 1.1 Data Type & Representation Rules (`NFR-06`)
- **Surrogate Identifiers:** `UUID` (`UUIDv4` via `gen_random_uuid()`) on all domain tables to prevent sequential ID enumeration (`NFR-04`).
- **Monetary Amounts:** `NUMERIC(12,2)` paired with `CHAR(3)` ISO-4217 currency codes (`USD`, `EUR`, `LKR`, `GBP`, `JPY`, etc.). Floating-point types (`FLOAT`, `DOUBLE PRECISION`) are strictly prohibited for financial columns.
- **Temporal Values:** `TIMESTAMPTZ` stored in UTC (`+00:00`) paired with `VARCHAR(64)` IANA timezone identifiers (e.g., `America/New_York`, `Asia/Colombo`).
- **Geospatial Coordinates:** PostGIS `GEOGRAPHY(Point, 4326)` storing `(longitude, latitude)` in WGS-84.

### 1.2 Sensitivity & Logging Classification Tiers (`NFR-05`, `NFR-15`)
| Classification Tag | Meaning | Log & API Exposure Rule |
| :--- | :--- | :--- |
| **`PUBLIC`** | Attributed reference data (destinations, POIs, weather, simulated offers). | Safe for authenticated/public discovery endpoints; must carry source attribution. |
| **`INTERNAL`** | Operational system metadata, workflow IDs, model metrics, and anonymized aggregates. | Exposed to authorized roles; safe for structured correlation logs. |
| **`CONFIDENTIAL_PII`** | User emails, full names, private preferences, synthetic voucher files, and trip memberships. | Strictly scoped via RBAC/trip ACL; automatically masked/redacted in application logs. |
| **`SECRET_CREDENTIAL`** | Password hashes, JWTs, HMAC signing keys, and scoped service tokens. | Never returned in any API payload; always replaced with `[REDACTED]` in logs and exports. |
| **`IMMUTABLE_AUDIT`** | Append-only audit, reservation status, and HITL review decision trails. | `UPDATE` and `DELETE` forbidden at application layer (`NFR-08`). |

---

## 2. Core Entity Field Dictionaries (`M01` – `M11`)

### 2.1 Identity, Profiles & Audit (`M01`)
| Table | Column | Type & Constraints | Classification | Domain Definition & Validation Rule |
| :--- | :--- | :--- | :---: | :--- |
| `user_account` | `id` | `UUID PK` | `INTERNAL` | Unique user identifier (`gen_random_uuid()`). |
| `user_account` | `email` | `VARCHAR(255) UNIQUE NOT NULL` | `CONFIDENTIAL_PII` | Normalized lowercase login email; redacted in logs. |
| `user_account` | `password_hash` | `VARCHAR(255) NOT NULL` | `SECRET_CREDENTIAL` | Argon2 / PBKDF2 salted hash; never serialized. |
| `user_account` | `full_name` | `VARCHAR(150) NOT NULL` | `CONFIDENTIAL_PII` | Display name (synthetic/demo name in baseline). |
| `role` | `code` | `VARCHAR(32) UNIQUE NOT NULL` | `INTERNAL` | Enum: `TRAVELLER`, `ORGANISER`, `REVIEWER`, `SUPPORT_ADMIN`, `SUPPLIER_ADMIN`, `CONTENT_ADMIN`, `SYSTEM_ADMIN`. |
| `traveller_profile` | `preferred_currency` | `CHAR(3) NOT NULL` | `CONFIDENTIAL_PII` | ISO-4217 currency code defaulting to `'USD'`. |
| `travel_preference` | `category` | `VARCHAR(32) NOT NULL` | `CONFIDENTIAL_PII` | Enum: `DIETARY`, `MOBILITY`, `BUDGET_TIER`, `SEATING`, `LODGING`. |
| `travel_preference` | `visibility` | `VARCHAR(16) NOT NULL` | `INTERNAL` | Enum: `PRIVATE` (owner only) or `SHARED` (visible to accepted `trip_member` peers). |
| `audit_event` | `correlation_id` | `UUID NOT NULL` | `IMMUTABLE_AUDIT` | Propagated `X-Correlation-ID` linking HTTP/worker/n8n actions. |
| `audit_event` | `before_json` / `after_json` | `JSONB` | `IMMUTABLE_AUDIT` | Sanitized pre/post state snapshots with secrets stripped prior to insert. |

### 2.2 Trips, Destinations & Supplier Offers (`M02`, `M03`, `M04`)
| Table | Column | Type & Constraints | Classification | Domain Definition & Validation Rule |
| :--- | :--- | :--- | :---: | :--- |
| `trip` | `start_date` / `end_date` | `DATE NOT NULL` | `CONFIDENTIAL_PII` | Must satisfy `start_date <= end_date`. |
| `trip` | `budget_cap` | `NUMERIC(12,2) NOT NULL` | `CONFIDENTIAL_PII` | Non-negative trip budget cap in `base_currency`. |
| `trip` | `status` | `VARCHAR(24) NOT NULL` | `INTERNAL` | Enum: `DRAFT`, `ACTIVE`, `COMPLETED`, `ARCHIVED`. |
| `trip_member` | `member_role` | `VARCHAR(24) NOT NULL` | `INTERNAL` | Enum: `ORGANISER` (can edit/approve) or `PARTICIPANT` (read + shared preferences). |
| `destination` | `iana_timezone` | `VARCHAR(64) NOT NULL` | `PUBLIC` | Valid IANA zone (e.g., `Europe/London`, `Asia/Tokyo`). |
| `poi` | `category` | `VARCHAR(32) NOT NULL` | `PUBLIC` | Enum: `ATTRACTION`, `RESTAURANT`, `SHOPPING`, `STAY`, `TRANSPORT`. |
| `poi` | `attribution` | `VARCHAR(255) NOT NULL` | `PUBLIC` | Mandatory `'© OpenStreetMap contributors'` string (`NFR-20`). |
| `weather_snapshot` | `source_attribution` | `VARCHAR(255) NOT NULL` | `PUBLIC` | `'Open-Meteo.com (CC BY 4.0)'` + `fetched_at` timestamp (`FR-017`). |
| `offer` | `vertical` | `VARCHAR(32) NOT NULL` | `PUBLIC` | Enum: `FLIGHT`, `ACCOMMODATION`, `CAR_HIRE`, `RESTAURANT`, `ACTIVITY`, `SHOPPING`. |
| `offer` | `source_mode` | `VARCHAR(24) NOT NULL` | `PUBLIC` | Enum: `SIMULATED`, `CACHED`, `SANDBOX`, `SUPPLIER_CONFIRMED` (`UR-15`). |
| `offer` | `valid_until` | `TIMESTAMPTZ NOT NULL` | `PUBLIC` | UTC expiration boundary; expired offers cannot be booked or negotiated. |

### 2.3 Versioned Itineraries & Booking Wallet (`M05`, `M06`)
| Table | Column | Type & Constraints | Classification | Domain Definition & Validation Rule |
| :--- | :--- | :--- | :---: | :--- |
| `itinerary_version` | `origin_type` | `VARCHAR(24) NOT NULL` | `INTERNAL` | Enum: `MANUAL`, `AI_BUDGET`, `AI_BALANCED`, `AI_EXPERIENCE`, `REPLAN`. |
| `itinerary_version` | `status` | `VARCHAR(24) NOT NULL` | `INTERNAL` | Enum: `DRAFT`, `APPROVED`, `SUPERSEDED`, `REJECTED` (partial unique index limits `APPROVED` to max 1 per trip). |
| `itinerary_item` | `start_at` / `end_at` | `TIMESTAMPTZ NOT NULL` | `CONFIDENTIAL_PII` | UTC start/end timestamps (`start_at <= end_at`), rendered using `iana_timezone`. |
| `itinerary_item` | `conflict_flags_json` | `JSONB NOT NULL` | `INTERNAL` | Deterministic `ItineraryValidator` warnings (e.g., `INSUFFICIENT_TRANSFER_BUFFER` + assumed transit minutes). |
| `reservation` | `idempotency_key` | `VARCHAR(128) NOT NULL` | `INTERNAL` | Client-supplied unique key (`UNIQUE (created_by, idempotency_key)`) preventing duplicate bookings on retry. |
| `reservation` | `local_status` | `VARCHAR(32) NOT NULL` | `INTERNAL` | Enum: `LOCAL_DRAFT`, `LOCAL_PENDING`, `PENDING_UNKNOWN`, `CONFIRMED`, `CANCEL_REQUESTED`, `CANCELLED`, `FAILED`. |
| `reservation` | `supplier_status` | `VARCHAR(32) NOT NULL` | `INTERNAL` | Enum: `UNCONFIRMED`, `SUPPLIER_CONFIRMED`, `SUPPLIER_CANCELLED`, `SUPPLIER_REJECTED`. |
| `payment_intent` | `simulated_ref` | `VARCHAR(128) UNIQUE NOT NULL` | `INTERNAL` | Synthetic simulator payment ID (`SIM-PAY-*`). Zero real `PAN`/`CVV` accepted (`NFR-05`). |
| `notification_outbox` | `status` | `VARCHAR(24) NOT NULL` | `INTERNAL` | Enum: `PENDING`, `DELIVERED`, `FAILED` driving reliable WebSocket, Firestore, and n8n dispatch. |

### 2.4 Document Intelligence, Collision Engine & HITL Review (`M07`, `M08`)
| Table | Column | Type & Constraints | Classification | Domain Definition & Validation Rule |
| :--- | :--- | :--- | :---: | :--- |
| `travel_document` | `object_key` | `UUID UNIQUE NOT NULL` | `CONFIDENTIAL_PII` | Opaque filename on private non-web-root disk (`./uploads/<object_key>`), decoupling storage from `original_filename`. |
| `travel_document` | `sha256` | `CHAR(64) NOT NULL` | `INTERNAL` | Hex SHA-256 digest used for exact-duplicate collision detection (`FR-043`). |
| `travel_document` | `size_bytes` | `BIGINT NOT NULL` | `INTERNAL` | Strictly bounded `1 <= size_bytes <= 10485760` (10 MB max, `NFR-18`). |
| `travel_document` | `status` | `VARCHAR(32) NOT NULL` | `INTERNAL` | Enum: `UPLOADED`, `PROCESSING`, `EXTRACTED`, `NEEDS_REVIEW`, `APPROVED`, `REJECTED`, `NEEDS_MORE_INFO`, `COMMITTED`. |
| `extracted_field` | `confidence` | `NUMERIC(4,3) NOT NULL` | `INTERNAL` | Field-level confidence in `[0.000, 1.000]`; `< 0.850` forces HITL review (`FR-044`). |
| `extracted_field` | `evidence_bbox_json` | `JSONB NULL` | `INTERNAL` | Normalized `[x, y, width, height]` coordinates on `evidence_page` for split-screen UI highlight. |
| `document_conflict` | `conflict_class` | `VARCHAR(24) NOT NULL` | `INTERNAL` | Enum: `EXACT_DUPLICATE` vs `SEMANTIC_CONFLICT` (`FR-043`). |
| `review_decision` | `decision` | `VARCHAR(24) NOT NULL` | `IMMUTABLE_AUDIT` | Enum: `APPROVED`, `REJECTED`, `NEEDS_MORE_INFO`, `REVISION` (non-destructive compensating updates). |

### 2.5 Forecasting, Grounded RAG & LangGraph Agents (`M09`, `M10`, `M11`)
| Table | Column | Type & Constraints | Classification | Domain Definition & Validation Rule |
| :--- | :--- | :--- | :---: | :--- |
| `forecast_run` | `forecast_origin` | `TIMESTAMPTZ NOT NULL` | `INTERNAL` | Cutoff timestamp $t$; all features must be observable at $\le t$ (`NFR-16`). |
| `demand_forecast` | `predicted_count` | `NUMERIC(10,2) NOT NULL` | `PUBLIC` | Non-negative predicted hourly zone pickups paired with `lower_bound`, `upper_bound`, and holdout `actual_count`. |
| `knowledge_source` | `allowed_role_ids` | `JSONB NOT NULL` | `INTERNAL` | Server-enforced ACL payload mirrored to Qdrant `knowledge_chunks` (`FR-050`, `FR-051`). |
| `approval_event` | `action_payload_hash` | `CHAR(64) NOT NULL` | `IMMUTABLE_AUDIT` | SHA-256 digest of exact tool action payload; any mutation invalidates approval (`FR-055`). |
| `negotiation_message` | `status` | `VARCHAR(24) NOT NULL` | `CONFIDENTIAL_PII` | Enum: `DRAFT`, `APPROVED_EXPORTED`, `SENT_SANDBOX` (autonomous sending prohibited). |

---

## 3. Data Retention, Erasure & Privacy Lifecycle (`FR-004`, `NFR-05`, `NFR-08`)

| Data Category | Default Retention Window | User-Initiated Deletion Behavior (`DELETE /api/v1/profile/` or `/trips/{id}/`) |
| :--- | :--- | :--- |
| **User Account & Profile (`M01`)** | Active until user requests account erasure. | Hard-deletes `traveller_profile`, `travel_preference`, and `user_role`; anonymizes `user_account.email` (`deleted-<uuid>@redacted.local`) and `full_name` (`Deleted User`) so foreign keys in immutable audit logs remain valid. |
| **Trips, Itineraries & Reservations (`M02`, `M05`, `M06`)** | Retained while trip is active/archived until user deletes trip or account. | Cascades deletion of `trip_member`, `itinerary_version`, `itinerary_item`, `reservation`, `payment_intent`, `quote_request`, and `agent_workflow` rows. |
| **Synthetic Travel Documents (`M07`)** | Until `retention_until` (default: trip `end_date + 90 days`) or user delete. | Unlinks binary file from `./uploads/<object_key>`, deletes `travel_document` / `extraction_run` / `extracted_field` rows, and purges associated vectors from Qdrant and `knowledge_source`. |
| **Immutable Audit & Review Trails (`audit_event`, `review_decision`)** | Retained for governance integrity (`NFR-08`). | Never deleted; `actor_user_id` is preserved as an opaque UUID reference while `before_json` / `after_json` contain zero unredacted secrets or real PII. |
| **Public Reference & ML Datasets (`M03`, `M09`)** | Retained across releases with version tags. | Unaffected by user erasure; contains zero user-identifiable records. |

---

## 4. Derived Projection Field Mapping (`ADR-002`)

| Authoritative PostgreSQL Source | Target Projection Store | Synchronized Fields | Rebuild Mechanism |
| :--- | :--- | :--- | :--- |
| `knowledge_source` (from `APPROVED`/`COMMITTED` docs & guides) | **Qdrant** (`knowledge_chunks`) | `chunk_id`, `document_id`, `document_version`, `trip_id`, `owner_id`, `allowed_role_ids`, `source_type`, `source_uri`, `page_number`, `heading`, `effective_from`, `effective_to`, `licence`, `ingested_at`, dense vector (`384-d`). | `POST /api/v1/knowledge/reindex` purges stale versions and re-embeds from PostgreSQL. |
| `notification_outbox` (`RESERVATION_*`, `ITINERARY_*`, `DOC_*` topics) | **Firebase Firestore Emulator** (`trips/{trip_id}/activity/{event_id}`) | `event_id`, `trip_id`, `topic`, `summary_label`, `status_badge`, `correlation_id`, `created_at` (zero sensitive PII or raw file URLs). | Replay `notification_outbox` rows from PostgreSQL if emulator restarts. |
'@ | Set-Content -Path "docs\04-data\data-dictionary.md" -Encoding utf8