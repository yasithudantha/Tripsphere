@'
# TripSphere — Architecture Decision Records (ADR Index)

- **Document Version:** 1.0
- **Date:** December 2026
- **Format:** Context -> Decision -> Alternatives Considered -> Consequences

| ADR ID | Title | Status | Primary Modules |
| :--- | :--- | :---: | :---: |
| **ADR-001** | Modular Monolith (Django 5 + DRF) + Isolated Compute Workers over Early Microservices | Accepted | `M01`–`M14` |
| **ADR-002** | PostgreSQL 16 + PostGIS as Single System of Record vs. Derived Projections (Qdrant & Firestore Emulator) | Accepted | `M01`–`M14` |
| **ADR-003** | Qdrant as Primary ACL-Filtered RAG Vector Store vs. PostgreSQL `pgvector` Comparison Lab | Accepted | `M03`, `M10` |
| **ADR-004** | LangGraph with Durable PostgreSQL Checkpointing & Payload-Hash HITL Interrupts | Accepted | `M08`, `M11` |
| **ADR-005** | Self-Hosted n8n Community Edition Strictly for Internal Operational Automation (`SUL` Compliance) | Accepted | `M12`, `M13` |
| **ADR-006** | Local-First Compact Open-Weight Model Policy (`~3B` Quantized LLM & Lightweight CV) | Accepted | `M07`, `M09`, `M10`, `M11` |
| **ADR-007** | Standardized `SupplierAdapter` Abstraction with Dual Statuses, `source_mode` & `Idempotency-Key` | Accepted | `M04`, `M06` |
| **ADR-008** | Deterministic Guardrails Around Probabilistic AI (Currency, Timezones, Buffers & Collisions) | Accepted | `M05`, `M08`, `M11` |
| **ADR-009** | Security-First Private Document Vault (Magic Bytes, Opaque UUID Storage & BBox Provenance) | Accepted | `M07`, `M08` |
| **ADR-010** | Reproducible MLOps & Chronological Leakage-Controlled Evaluation (`DVC`, `MLflow`, `BentoML`, `Evidently`) | Accepted | `M09`, `M14` |
| **ADR-011** | Exclusion of Archived Microsoft AutoGen from Runtime Dependencies (Isolated Comparison Lab Only) | Accepted | `M11` |
'@ | Set-Content -Path "docs\03-architecture\adrs\README.md" -Encoding utf8


@'
# ADR-001: Modular Monolith (Django 5 + DRF) + Isolated Compute Workers over Early Microservices

- **Status:** Accepted
- **Date:** December 2026

## Context
TripSphere spans 14 functional modules (`M01`–`M14`) including transactional travel bookings, human-in-the-loop reviews, heavy OCR/CV processing, RAG/agent orchestration, and ML demand forecasting, running on a local 16 GB RAM workstation with zero paid cloud infrastructure.

## Decision
Implement core business workflows (`M01`–`M06`, `M08`, `M13`) as a well-structured **modular monolith** in Django 5 + DRF backed by a single PostgreSQL 16 database, while isolating resource-intensive workloads into dedicated worker/service containers (`services/document-intelligence`, `services/rag-agent`, `services/forecast-serving`).

## Alternatives Considered
1. **14 Independent Microservices from Day 1:** Rejected due to distributed transaction overhead, duplicated auth/RBAC boilerplate, network serialization latency, and excessive RAM consumption.
2. **Single Synchronous Python Process:** Rejected because OCR, CNN inference, LLM synthesis, and model training would block interactive HTTP requests (`NFR-02`).

## Consequences
- **Positive:** ACID transactions across trips, itineraries, reservations, reviews, and audit logs; simple local debugging; clean async isolation for heavy AI/ML tasks.
- **Negative:** Requires strict module-boundary discipline (`module-boundaries.md`) to prevent cross-app spaghetti imports inside `apps/api`.
'@ | Set-Content -Path "docs\03-architecture\adrs\ADR-001-modular-monolith-and-workers.md" -Encoding utf8

@'
# ADR-002: PostgreSQL 16 + PostGIS as Single System of Record vs. Derived Projections

- **Status:** Accepted
- **Date:** December 2026

## Context
TripSphere requires ACID relational integrity for bookings and audit logs, PostGIS geospatial queries for POIs, vector similarity search for RAG (`Qdrant`), and live activity stream updates (`Firebase Firestore Emulator`). Maintaining multiple writable sources of truth risks split-brain state.

## Decision
Designate **PostgreSQL 16 + PostGIS** as the **sole authoritative System of Record (SoR)**. All canonical writes commit in PostgreSQL alongside `audit_event` and `notification_outbox` records. **Qdrant** and **Firebase Firestore Emulator** operate strictly as derived, rebuildable projections.

## Alternatives Considered
1. **Dual-Write directly from API views to Postgres, Qdrant, and Firestore:** Rejected because partial network failures leave search indexes and UI feeds inconsistent with transactional database state.
2. **Firestore as Primary Document Store:** Rejected due to weak multi-table relational invariants and local emulator ephemerality.

## Consequences
- **Positive:** Zero split-brain ambiguity; wiping Qdrant or restarting the Firestore Emulator never loses canonical data because both rebuild deterministically from PostgreSQL.
- **Negative:** Projection updates are eventually consistent via asynchronous outbox/indexing workers.
'@ | Set-Content -Path "docs\03-architecture\adrs\ADR-002-postgres-sor-and-projections.md" -Encoding utf8

@'
# ADR-003: Qdrant as Primary ACL-Filtered RAG Vector Store vs. PostgreSQL pgvector Lab

- **Status:** Accepted
- **Date:** December 2026

## Context
TripSphere's Knowledge Assistant (`M10`) must retrieve document chunks and destination policies with strict server-side multi-tenant ACL filtering (`owner_id`, `trip_id`, `allowed_role_ids`, `effective_to`), while also offering an educational comparison against PostgreSQL `pgvector` for POI semantic discovery (`M03`).

## Decision
Use **Qdrant** (self-hosted Docker container) as the primary RAG vector store for `knowledge_chunks` combined with PostgreSQL Full-Text Search (`tsvector`) for hybrid retrieval, while enabling `pgvector` inside PostgreSQL for a bounded semantic POI similarity comparison lab (`S04`).

## Alternatives Considered
1. **Hosted Cloud Vector Databases (Pinecone / Weaviate Cloud):** Rejected under the strict zero-cost, offline-reproducible local baseline.
2. **In-Memory FAISS Index:** Rejected due to lack of native payload-indexed ACL filtering, persistence lifecycle, and concurrent service access.

## Consequences
- **Positive:** Fast HNSW search with rich payload indexes for mandatory pre-filtering before LLM context assembly (`NFR-04`), plus practical comparative exposure to `pgvector`.
- **Negative:** Requires synchronized chunk deletion/re-indexing when `TravelDocument` versions change (`T-S13-02`).
'@ | Set-Content -Path "docs\03-architecture\adrs\ADR-003-qdrant-rag-and-pgvector-lab.md" -Encoding utf8

@'
# ADR-004: LangGraph with Durable PostgreSQL Checkpointing & Payload-Hash HITL Interrupts

- **Status:** Accepted
- **Date:** December 2026

## Context
Multi-step AI travel planning (`Budget`, `Balanced`, `Experience`) and supplier quote counter-offer drafting require tool calls, deterministic validation, and mandatory human approval before any state-mutating action occurs (`UR-09`, `FR-055`).

## Decision
Implement agent orchestration using **LangGraph** backed by a **PostgreSQL checkpointer**, explicit typed state, allow-listed RBAC-checked tools, and `interrupt()` approval pauses bound to a cryptographic SHA-256 `action_payload_hash`.

## Alternatives Considered
1. **Unstructured ReAct Loop in Memory:** Rejected because pauses cannot survive container restarts and unconstrained loops risk runaway tool invocations.
2. **Microsoft AutoGen:** Rejected for runtime production use due to upstream archive status (`ADR-011`).

## Consequences
- **Positive:** Paused workflows survive service restarts; tampered payloads invalidate stale approvals; every graph step is inspectable and bounded (`NFR-14`).
- **Negative:** Slightly higher upfront graph schema design compared to single-shot prompt chains.
'@ | Set-Content -Path "docs\03-architecture\adrs\ADR-004-langgraph-postgresql-hitl.md" -Encoding utf8

@'
# ADR-005: Self-Hosted n8n Community Edition Strictly for Internal Operational Automation

- **Status:** Accepted
- **Date:** December 2026

## Context
TripSphere needs recurring internal automations (nightly data refresh, overdue `NEEDS_REVIEW` reminders, sandbox supplier polling, and model/workflow failure alerts) without polluting core Django domain code or violating `n8n`'s fair-code Sustainable Use License (`SUL`).

## Decision
Deploy self-hosted **n8n Community Edition** (`ops` Compose profile) exclusively on internal localhost/Docker networks for back-office operational workflows authenticated via HMAC-SHA256 webhooks and least-privilege service tokens. **n8n** must never duplicate Django business logic or be exposed to end-users.

## Alternatives Considered
1. **Exposing n8n UI to Travellers:** Rejected because hosting a multi-tenant workflow builder for external users risks violating `n8n` Sustainable Use License (`SUL`) restrictions (`NFR-20`).
2. **Hardcoding all cron/webhook notifications in Python:** Rejected because visual workflow exports (`workflows/n8n/*.json`) cleanly decouple operational alert routing from core business rules.

## Consequences
- **Positive:** Full SUL license compliance; zero business-rule duplication; secret-free JSON workflow exports versioned in Git.
- **Negative:** Requires automated secret scanning (`T-S15-06`) to ensure exported workflow JSON files contain zero embedded credentials.
'@ | Set-Content -Path "docs\03-architecture\adrs\ADR-005-n8n-internal-ops-sul-compliance.md" -Encoding utf8

@'
# ADR-006: Local-First Compact Open-Weight Model Policy for 16 GB RAM Workstation Envelope

- **Status:** Accepted
- **Date:** December 2026

## Context
TripSphere must run reproducibly on a reference Windows 11 laptop with **16 GB RAM**, **512 GB NVMe SSD**, and **NVIDIA RTX 3060 GPU** (or CPU fallback) with zero paid LLM inference APIs (`NFR-13`).

## Decision
Adopt compact open-weight models (`~3B` quantized local LLM via Ollama such as `qwen2.5:3b`, lightweight embeddings `BAAI/bge-small-en-v1.5`, cross-encoder `ms-marco-MiniLM-L-6-v2`, and `MobileNetV3-Small`/`ResNet18` for document CNN classification) paired with modular Docker Compose profiles (`core`, `ml`, `ai`, `ops`). Heavy 4-bit `QLoRA` or multimodal vision-language runs remain hardware-gated optional experiments.

## Alternatives Considered
1. **Paid Cloud LLM APIs (OpenAI / Anthropic):** Rejected under the strict zero-cost local reproducibility mandate.
2. **7B–13B+ Local Models by Default:** Rejected due to system RAM/VRAM exhaustion when running alongside PostgreSQL, Qdrant, Redis, and React.

## Consequences
- **Positive:** Reliable local execution without out-of-memory crashes; zero API billing.
- **Negative:** Small local models require strict Pydantic structured-output validation and deterministic guardrails (`ADR-008`) to compensate for lower reasoning capacity.
'@ | Set-Content -Path "docs\03-architecture\adrs\ADR-006-compact-local-models-and-profiles.md" -Encoding utf8

@'
# ADR-007: Standardized SupplierAdapter Abstraction with Dual Statuses, source_mode & Idempotency-Key

- **Status:** Accepted
- **Date:** December 2026

## Context
TripSphere integrates simulated providers across 6 travel verticals (flights, accommodation, car hire, restaurants, activities, shopping) plus optional developer sandboxes without being a commercial GDS. Network retries or unconfirmed local drafts must never create duplicate or falsely confirmed bookings.

## Decision
Route all external/simulated search and booking operations through a uniform `SupplierAdapter` interface enforcing: (1) explicit `source_mode` (`SIMULATED`, `CACHED`, `SANDBOX`, `SUPPLIER_CONFIRMED`), (2) independent `local_status` and `supplier_status` fields, (3) mandatory `Idempotency-Key` headers backed by unique DB constraints, and (4) two-step cancellation (`CANCEL_REQUESTED` -> `CANCELLED`).

## Alternatives Considered
1. **Direct REST calls from Itinerary views to simulator/sandbox endpoints:** Rejected because provider payload changes would leak across the codebase and timeout retries would duplicate reservations.

## Consequences
- **Positive:** Swapping a local simulator for a developer sandbox requires zero changes to itineraries, booking wallet, or UI; network timeouts transition safely to `PENDING_UNKNOWN`.
- **Negative:** Requires contract tests (`tests/contract/test_supplier_adapter.py`) for every adapter implementation.
'@ | Set-Content -Path "docs\03-architecture\adrs\ADR-007-supplier-adapter-and-idempotency.md" -Encoding utf8

@'
# ADR-008: Deterministic Guardrails Around Probabilistic AI (Currency, Timezones, Buffers & Collisions)

- **Status:** Accepted
- **Date:** December 2026

## Context
LLMs are prone to floating-point/arithmetic hallucinations, timezone offset mistakes, and inconsistent rule judgments when comparing travel dates, currencies, or cancellation policies.

## Decision
Delegate all financial calculations (`DECIMAL(12,2)` grouped by ISO-4217 currency), UTC/IANA timezone conversions, consecutive-item transfer-buffer checks (`ItineraryValidator`), and exact-duplicate vs. semantic-conflict rules (`CollisionEngine`) exclusively to deterministic Python/SQL modules. LLMs only propose candidates, draft text, or summarize retrieved citations.

## Alternatives Considered
1. **LLM-as-a-Judge for Schedule & Document Conflict Detection:** Rejected due to non-deterministic false negatives on date/currency discrepancies.

## Consequences
- **Positive:** 100% deterministic, unit-testable financial totals and conflict detection (`NFR-06`, `FR-032`, `FR-043`).
- **Negative:** Requires explicit rule definitions for each conflict category in `reviews/collision_engine.py`.
'@ | Set-Content -Path "docs\03-architecture\adrs\ADR-008-deterministic-guardrails-over-llm.md" -Encoding utf8

@'
# ADR-009: Security-First Private Document Vault & Bounding-Box Evidence Provenance

- **Status:** Accepted
- **Date:** December 2026

## Context
Travellers upload synthetic vouchers and policies that pass through OCR and extraction workers. Serving uploads from public static folders or overwriting canonical records silently creates severe security and data-integrity vulnerabilities (`RSK-01`, `RSK-03`).

## Decision
Enforce extension allow-lists, `python-magic` MIME inspection, 10 MB size limits, SHA-256 deduplication, malware scanning hooks, and opaque UUID storage outside the web root served solely via ACL-checked Django streaming views. Preserve page numbers and normalized `[x, y, w, h]` bounding boxes on every `ExtractedField` for split-screen HITL review.

## Alternatives Considered
1. **Storing uploads in Django `MEDIA_ROOT` served directly by Nginx/Whitenoise:** Rejected because predictable URLs bypass trip-level ACL checks (`NFR-18`).

## Consequences
- **Positive:** Blocks spoofed executables, path traversal, and cross-user file downloads while giving reviewers visual bounding-box proof.
- **Negative:** Slightly higher download latency due to authenticated streaming through Django.
'@ | Set-Content -Path "docs\03-architecture\adrs\ADR-009-private-document-vault-and-provenance.md" -Encoding utf8

@'
# ADR-010: Reproducible MLOps & Chronological Leakage-Controlled Evaluation

- **Status:** Accepted
- **Date:** December 2026

## Context
Transport demand forecasting (`M09`) compares Seasonal Naive, XGBoost, SVR, PyTorch ANN, PyTorch RNN, and an ANN+RNN ensemble. Random splitting, full-dataset scaling, or repeated test-set tuning invalidates time-series benchmarks.

## Decision
Enforce strict chronological `70/15/15` train/validation/test splits, fit all scalers/encoders strictly on the training window, align ANN and RNN on identical `(zone_id, origin_t, y_true)` samples, tune ensemble weights strictly on validation data, evaluate the untouched test window once after freezing models, and manage pipelines via `DVC`, `MLflow` Model Registry, `BentoML` serving, and `Evidently AI` drift monitoring (`NFR-16`).

## Alternatives Considered
1. **K-Fold Random Cross-Validation:** Rejected because future pickups leak into past training windows.
2. **Serving PyTorch models directly inside Django request threads:** Rejected to preserve clean serving isolation and versioned rollbacks (`NFR-11`).

## Consequences
- **Positive:** Scientifically honest benchmark results (even if the neural ensemble does not beat XGBoost) and single-command `dvc repro` reproducibility.
- **Negative:** Requires strict discipline locking `ALLOW_FINAL_TEST_EVAL` until validation tuning is complete.
'@ | Set-Content -Path "docs\03-architecture\adrs\ADR-010-mlops-and-leakage-free-forecasting.md" -Encoding utf8

@'
# ADR-011: Exclusion of Archived Microsoft AutoGen from Runtime Dependencies

- **Status:** Accepted
- **Date:** December 2026

## Context
The TripSphere specification includes a comparative learning exercise evaluating multi-agent orchestration frameworks (`LangGraph` vs. `Microsoft AutoGen`). However, the classic Microsoft AutoGen repository is archived/unmaintained upstream.

## Decision
**Strictly prohibit `autogen` / `pyautogen` from all production `requirements.txt`, Dockerfiles, and runtime services.** Execute the AutoGen comparative benchmark solely inside an isolated virtual environment under `ml/labs/autogen_comparison/` (`T-S14-07`) while using `LangGraph` (`ADR-004`) for all runtime agent workflows.

## Alternatives Considered
1. **Shipping AutoGen alongside LangGraph in `services/rag-agent`:** Rejected due to unpatched upstream security risks, dependency conflicts, and lack of durable PostgreSQL checkpointing.

## Consequences
- **Positive:** Zero unmaintained third-party code in runnable containers while preserving the architectural comparison learning artifact.
- **Negative:** Requires an automated CI dependency check verifying `autogen` never enters runtime manifests.
'@ | Set-Content -Path "docs\03-architecture\adrs\ADR-011-autogen-deprecation-comparison.md" -Encoding utf8