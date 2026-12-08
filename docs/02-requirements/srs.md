@'
# TripSphere — Software Requirements Specification (SRS)

- **Document Version:** 1.0
- **Date:** December 2026
- **Standard Alignment:** IEEE 830 / ISO/IEC/IEEE 29148 Structure
- **Related Documents:** `scope-statement.md`, `glossary.md`, `urs.md`, `user-stories.md`

## 1. System Overview and Modular Context
TripSphere is structured as a modular Django 5 + DRF monolith backed by PostgreSQL 16 + PostGIS (single authoritative System of Record), paired with a React + Vite + TypeScript frontend and isolated compute services (`services/document-intelligence`, `services/rag-agent`, `services/forecast-serving`) across 14 functional modules (`M01`–`M14`).

## 2. Functional Requirements (`FR-001` – `FR-063`)

### 2.1 Identity, RBAC, Profiles & Privacy (`M01`)
| ID | Priority | URS Link | Requirement Specification | Verification Method |
| :--- | :---: | :--- | :--- | :--- |
| **FR-001** | `M` | `UR-01`, `UR-16` | The system shall authenticate users via secure session/JWT tokens with password hashing (Argon2/PBKDF2), login rate limiting, and explicit logout invalidation. | Auth integration test |
| **FR-002** | `M` | `UR-12`, `UR-13` | The system shall enforce Role-Based Access Control (RBAC) across 7 distinct roles: `TRAVELLER`, `ORGANISER`, `REVIEWER`, `SUPPORT_ADMIN`, `SUPPLIER_ADMIN`, `CONTENT_ADMIN`, and `SYSTEM_ADMIN`. | RBAC permission matrix test |
| **FR-003** | `M` | `UR-02` | Authenticated users shall manage personal traveller profiles and travel preferences (dietary, accessibility/mobility, budget tier, seating) tagged as `PRIVATE` or `SHARED`. | Profile API & privacy test |
| **FR-004** | `M` | `UR-16` | Authenticated users shall export their owned personal and trip data as structured JSON and trigger account/trip deletion that erases/anonymizes PII while preserving immutable audit integrity. | Export & erasure test |

### 2.2 Trip Workspace & Group Collaboration (`M02`)
| ID | Priority | URS Link | Requirement Specification | Verification Method |
| :--- | :---: | :--- | :--- | :--- |
| **FR-010** | `M` | `UR-01` | Users shall create, read, update, and archive trips specifying title, start/end dates (`start_date <= end_date`), party size (`>= 1`), base ISO-4217 currency, and `DECIMAL(12,2)` budget cap. | Trip CRUD & validation test |
| **FR-011** | `S` | `UR-12` | Trip owners/organisers shall invite participants via `trip_member` roles (`ORGANISER`, `PARTICIPANT`), manage invitation status, and hide `PRIVATE` member preferences from other members. | Group ACL & visibility test |
| **FR-012** | `M` | `UR-01` | Trips shall enforce valid lifecycle transitions (`DRAFT -> ACTIVE -> COMPLETED -> ARCHIVED`) with audit event emission on state changes. | State machine unit test |

### 2.3 Destination Catalogue & Geospatial/Weather Discovery (`M03`)
| ID | Priority | URS Link | Requirement Specification | Verification Method |
| :--- | :---: | :--- | :--- | :--- |
| **FR-015** | `M` | `UR-03` | The system shall store destinations with valid IANA timezone identifiers, PostGIS WGS-84 coordinates (`POINT(lon lat)`), seasonal climate summaries, and provenance metadata. | Destination schema & query test |
| **FR-016** | `M` | `UR-03` | Users shall search and filter Points of Interest (POIs) by destination, category (`ATTRACTION`, `RESTAURANT`, `SHOPPING`, `STAY`, `TRANSPORT`), distance radius (PostGIS `ST_DWithin`), and accessibility tags, displaying `© OpenStreetMap contributors` attribution. | PostGIS search & UI attribution test |
| **FR-017** | `S` | `UR-03` | The system shall serve cached Open-Meteo weather/climate guidance annotated with retrieval timestamp, source attribution, and a non-guaranteed forecast disclaimer. | Weather cache & UI disclaimer test |

### 2.4 Supplier Adapters & Multi-Service Offer Search (`M04`)
| ID | Priority | URS Link | Requirement Specification | Verification Method |
| :--- | :---: | :--- | :--- | :--- |
| **FR-020** | `M` | `UR-03`, `UR-15` | All external/simulated inventory searches and booking mutations shall pass through a standardized `SupplierAdapter` interface supporting `FLIGHT`, `ACCOMMODATION`, `CAR_HIRE`, `RESTAURANT`, `ACTIVITY`, and `SHOPPING`. | Adapter contract test |
| **FR-021** | `M` | `UR-03`, `UR-15` | Every normalized offer shall persist `DECIMAL(12,2)` amount, ISO-4217 currency, `valid_until` UTC timestamp, cancellation summary, and mandatory `source_mode` (`SIMULATED`, `CACHED`, `SANDBOX`, `SUPPLIER_CONFIRMED`). | Offer schema & badge test |
| **FR-022** | `M` | `UR-03` | Users shall compare multiple normalized offers side by side across price, currency, schedule window, terms, and source mode. | Offer comparison UI/API test |

### 2.5 Versioned Itinerary & Deterministic Validation/Cost Engine (`M05`)
| ID | Priority | URS Link | Requirement Specification | Verification Method |
| :--- | :---: | :--- | :--- | :--- |
| **FR-030** | `M` | `UR-04` | Each trip shall support versioned itineraries (`itinerary_version`) enforcing the database invariant that at most one version per trip holds `APPROVED` active status at any time. | DB partial unique constraint test |
| **FR-031** | `M` | `UR-04` | Every `itinerary_item` shall store start/end timestamps in UTC (`timestamptz`) alongside its destination IANA timezone and render local wall-clock times with explicit timezone offsets. | Timezone conversion & DST test |
| **FR-032** | `M` | `UR-04` | A deterministic `ItineraryValidator` shall detect schedule overlaps and insufficient transfer buffers between consecutive items, explicitly reporting the assumed transit duration source. | Deterministic validator unit test |
| **FR-033** | `M` | `UR-08`, `UR-09` | AI-generated itinerary proposals shall be saved strictly as `DRAFT` itinerary versions and validated by `ItineraryValidator` before user review; unapproved versions shall never trigger bookings. | Planner draft isolation test |
| **FR-034** | `M` | `UR-04` | A deterministic `TripCostCalculator` shall compute itinerary totals using exact `DECIMAL(12,2)` arithmetic grouped by currency, converting currencies only when a dated FX rate snapshot is explicitly selected. | Multi-currency arithmetic test |

### 2.6 Booking Wallet, Idempotent Reservations & Simulated Payments (`M06`)
| ID | Priority | URS Link | Requirement Specification | Verification Method |
| :--- | :---: | :--- | :--- | :--- |
| **FR-035** | `M` | `UR-05`, `UR-15` | Reservations shall persist `local_status` independently from `supplier_status` and `provider_reference`, preventing unconfirmed local drafts from displaying as supplier-confirmed bookings. | Dual-status state test |
| **FR-036** | `M` | `UR-05`, `UR-09` | All reservation creation and cancellation endpoints shall require an `Idempotency-Key` header backed by a unique DB constraint so network retries never create duplicate bookings. | Idempotency retry & timeout test |
| **FR-037** | `M` | `UR-05` | Every reservation state transition shall append an immutable `reservation_event` record and allow linking verified synthetic vouchers in the Booking Wallet. | Event append-only & wallet test |
| **FR-038** | `M` | `UR-05`, `UR-09` | Simulated payments (`payment_intent`) shall track authorization and settlement states using simulated references while strictly rejecting any real payment card (`PAN`/`CVV`) input. | Simulated payment & PAN-block test |
| **FR-039** | `M` | `UR-05` | Submitting a reservation cancellation shall transition `local_status` to `CANCEL_REQUESTED` until the supplier adapter confirms cancellation (`CANCELLED`). | Cancellation two-step state test |

### 2.7 Document Vault, CV/OCR & Structured Extraction (`M07`)
| ID | Priority | URS Link | Requirement Specification | Verification Method |
| :--- | :---: | :--- | :--- | :--- |
| **FR-040** | `M` | `UR-05`, `UR-06` | Document upload (`POST /api/v1/documents/`) shall enforce extension allow-lists, `python-magic` MIME verification, 10 MB size limit, SHA-256 hashing, malware scanning hook, and opaque UUID storage outside the web root. | Malicious upload security suite |
| **FR-041** | `M` | `UR-05` | Uploaded documents shall be downloadable and deletable exclusively by authorized trip owners/organisers or assigned reviewers via ACL-checked streaming endpoints. | Document ACL & IDOR test |
| **FR-042** | `M` | `UR-06` | An asynchronous Celery worker shall preprocess images (OpenCV), extract text with normalized bounding boxes (PyMuPDF/Tesseract OCR), classify document type (TorchVision 8-class CNN), and extract schema-validated fields (Transformers/PEFT) with confidence scores and page/bbox provenance. | Async CV/OCR/extraction test |

### 2.8 Deterministic Collision Detection & HITL Review (`M08`)
| ID | Priority | URS Link | Requirement Specification | Verification Method |
| :--- | :---: | :--- | :--- | :--- |
| **FR-043** | `M` | `UR-07` | A deterministic `CollisionEngine` shall classify exact duplicates (SHA-256 or matching `(supplier_id, supplier_reference)`) separately from semantic conflicts (date/time overlap, transfer buffer, name mismatch, currency/amount discrepancy, expired cancellation deadline). | Collision rule matrix test |
| **FR-044** | `M` | `UR-06`, `UR-07` | Low-confidence (`< 0.85`) or conflicted extractions shall route to `NEEDS_REVIEW` and render side by side with bounding-box evidence and links to conflicting records without overwriting canonical tables. | HITL routing & non-overwrite test |
| **FR-045** | `M` | `UR-07`, `UR-09` | Reviewer approval shall atomically update canonical trip/reservation records in PostgreSQL, record an immutable `ReviewDecision` with reason, and support non-destructive compensating revisions. | Transactional commit & rollback test |

### 2.9 Grounded RAG Knowledge & Citation Assistant (`M10`)
| ID | Priority | URS Link | Requirement Specification | Verification Method |
| :--- | :---: | :--- | :--- | :--- |
| **FR-050** | `S` | `UR-10` | Only `APPROVED`/`COMMITTED` documents and attributed destination/policy sources shall be chunked, embedded locally, and indexed in Qdrant with ACL, version, and effective-date metadata; document updates/deletes shall purge stale chunks. | Ingestion gate & stale-purge test |
| **FR-051** | `S` | `UR-10` | Retrieval shall derive mandatory Qdrant and PostgreSQL FTS ACL filters strictly from the authenticated Django principal, combining dense + lexical candidates via RRF and cross-encoder reranking. | Cross-tenant ACL isolation test |
| **FR-052** | `S` | `UR-10` | Grounded generation shall wrap retrieved passages as untrusted data, output inline versioned citations (`document_id`, `version`, `page`, `heading`), and explicitly refuse to answer when supporting evidence is absent or expired. | Ragas/DeepEval & no-answer test |

### 2.10 Stateful LangGraph Planner & Negotiation Support (`M11`)
| ID | Priority | URS Link | Requirement Specification | Verification Method |
| :--- | :---: | :--- | :--- | :--- |
| **FR-053** | `M` | `UR-08`, `UR-09` | Agent workflows shall invoke only allow-listed, Pydantic-validated backend tools subject to Django RBAC checks, execution timeouts, and step limits, with zero supplier secrets in LLM context. | Tool schema & RBAC guardrail test |
| **FR-054** | `M` | `UR-08`, `UR-11` | A PostgreSQL-checkpointed LangGraph orchestrator shall generate 3 itinerary proposals (`Budget`, `Balanced`, `Experience`) and draft polite counter-offers strictly from verified, non-expired quotes within user-defined target limits. | LangGraph checkpoint & quote test |
| **FR-055** | `M` | `UR-09`, `UR-11` | Any state-mutating action (itinerary promotion, reservation, cancellation, counter-offer dispatch) shall pause at a LangGraph HITL interrupt and execute only after a valid human `ApprovalEvent` matching the SHA-256 `action_payload_hash`. | Payload-hash tamper & block test |

### 2.11 Transport Forecasting, Automation, Admin & MLOps (`M09`, `M12`, `M13`, `M14`)
| ID | Priority | URS Link | Requirement Specification | Verification Method |
| :--- | :---: | :--- | :--- | :--- |
| **FR-060** | `S` | `UR-14` | Demand forecast requests shall invoke an isolated, versioned BentoML inference service (`/v1/predict`) running the empirically selected champion model (`Seasonal Naive`, `XGBoost`, `SVR`, `PyTorch ANN`, `PyTorch RNN`, or validation-weighted `ANN+RNN Ensemble`). | BentoML contract & inference test |
| **FR-061** | `S` | `UR-14` | Every `forecast_run` and `demand_forecast` record shall persist `model_name`, `model_version`, `dataset_version`, `feature_version`, `forecast_origin`, predicted demand, confidence bounds, and paired holdout `actual_count`. | Forecast persistence schema test |
| **FR-062** | `S` | `UR-14` | The Forecast Dashboard UI shall display hourly zone predictions, uncertainty bands, actual-vs-predicted comparison charts, and Model Card limitation disclosures. | Forecast UI Vitest check |
| **FR-063** | `S` | `UR-13` | Role-gated Admin consoles and internal `n8n` operational workflows (authenticated via HMAC signatures and least-privilege service tokens) shall provide service health checks, failed-job triage, drift alerts (Evidently AI), and redacted correlation-ID audit trails. | Admin RBAC, HMAC & redaction test |

---

## 3. Non-Functional Requirements (`NFR-01` – `NFR-20`)

| ID | Category | Quantified Requirement Specification | Verification Method |
| :--- | :--- | :--- | :--- |
| **NFR-01** | Performance | Standard interactive CRUD endpoints shall achieve `p95 < 500 ms` and PostGIS POI radius queries on 50,000 seeded records shall achieve `p95 < 1000 ms` under local benchmark load. | Locust / k6 benchmark (`S17`) |
| **NFR-02** | Performance | Heavy OCR, CNN, Transformer extraction, RAG synthesis, LangGraph execution, and batch forecasting shall run asynchronously off the synchronous Django request thread. | HTTP 202 & worker queue test |
| **NFR-03** | Availability | Core travel CRUD, itinerary management, and booking wallet workflows (`core` Compose profile) shall remain functional when optional `ml`, `ai`, or `ops` profiles are stopped. | Profile degradation smoke test |
| **NFR-04** | Security / Auth | All non-public endpoints shall enforce authentication and object-level ownership/role checks (zero IDOR); RAG ACL filters shall be derived exclusively server-side. | OWASP/IDOR & RAG ACL suite |
| **NFR-05** | Privacy | Zero real passport numbers, national IDs, facial biometrics, or payment card numbers (`PAN`/`CVV`) shall exist in code, logs, fixtures, or databases. | Secret/PII regex scanner |
| **NFR-06** | Data Integrity | All monetary values shall use `DECIMAL(12,2)` with explicit ISO-4217 currency codes; all timestamps shall be stored in UTC (`timestamptz`) with explicit IANA timezones. | Schema & financial unit tests |
| **NFR-07** | Reliability | Supplier booking/cancellation endpoints shall enforce idempotency keys; asynchronous notifications and projections shall use the transactional outbox (`notification_outbox`). | Retry & outbox reliability test |
| **NFR-08** | Auditability | Security actions, reservation transitions, and HITL review decisions shall write append-only audit records capturing actor, timestamp, before/after state, and reason. | Immutability & audit query test |
| **NFR-09** | AI Transparency | Every AI-generated plan, extracted field, forecast, and RAG response shall display clear AI/source labels, confidence or citation provenance, and Model Card limitations. | UI & API contract inspection |
| **NFR-10** | Accessibility | Core user flows shall target **WCAG 2.2 AA**: full keyboard navigation, visible focus indicators, semantic HTML/ARIA labels, >= 4.5:1 contrast, and non-color status badges. | `axe-core` / Playwright audit |
| **NFR-11** | Maintainability | Core business rules shall reside solely in Django/Python domain services behind clean interfaces (`SupplierAdapter`); `n8n` workflows shall contain zero duplicated domain logic. | Architecture & code review |
| **NFR-12** | Portability | The platform shall boot reproducibly on a clean clone via Docker Compose (`core`, `ml`, `ai`, `ops` profiles) with pinned lockfiles and deterministic seeds. | Clean-clone reproduction test |
| **NFR-13** | Resource Efficiency | Active sprint profiles shall execute within a 16 GB RAM / 512 GB SSD local workstation envelope using compact quantized local models (`~3B` LLM, `MobileNetV3`/`ResNet18`). | Docker stats resource check |
| **NFR-14** | Queue Boundedness | Background workers and agent graphs shall enforce explicit execution timeouts, max retry counts, max step caps, and dead-letter failure states. | Timeout & loop-cap unit tests |
| **NFR-15** | Observability | All services shall emit structured JSON logs carrying `X-Correlation-ID` while automatically redacting passwords, bearer tokens, HMAC secrets, and sensitive fields. | Log redaction & trace test |
| **NFR-16** | ML Evaluation Rigor | Demand forecasting shall use strict chronological `70/15/15` train/val/test splits, train-only scalers, identical forecast origins across all models, and a single frozen test evaluation. | Leakage & alignment test suite |
| **NFR-17** | RAG Evaluation | RAG pipelines shall be evaluated on a golden QA + red-team dataset for retrieval Recall@K, faithfulness, citation accuracy, no-answer refusal, and 0% prompt-injection tool hijack. | Ragas/DeepEval & Promptfoo run |
| **NFR-18** | Upload Hardening | File uploads shall validate extensions, magic bytes, size (`<= 10 MB`), and malware checks, storing files under opaque UUID keys outside public static directories. | Upload security & traversal test |
| **NFR-19** | Disaster Recovery | PostgreSQL backup (`pg_dump`) and restore scripts shall recover database state with zero record loss in repeatable local DR drills. | DR backup/restore drill (`S17`) |
| **NFR-20** | License Compliance | All datasets, models, maps, and tools shall comply with documented terms in `LICENSES_AND_ATTRIBUTION.md` (`n8n` internal-only SUL; archived `AutoGen` excluded from runtime). | Dependency & license audit |

---

## 4. External Interface & Data Integrity Summary
- **REST & OpenAPI Interface:** Versioned JSON API under `/api/v1/` documented via OpenAPI 3.1 (`drf-spectacular`) with standard error envelope (`code`, `message`, `details`, `correlation_id`).
- **Real-Time & Projection Interfaces:** Authenticated Django Channels WebSockets (`/ws/trips/{trip_id}/`) for live status notifications; Firebase Firestore Emulator strictly as a non-authoritative activity projection (`ADR-002`).
- **Supplier Adapter Boundary:** Internal services never couple directly to external supplier schemas; all offers and booking calls normalize through `SupplierAdapter` with explicit `source_mode` tags.
'@ | Set-Content -Path "docs\02-requirements\srs.md" -Encoding utf8