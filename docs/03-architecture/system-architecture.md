
# TripSphere — System Architecture (C4 Model & Runtime Topology)

- **Document Version:** 1.0
- **Date:** December 2026
- **Architectural Style:** Modular Monolith (Django 5 + DRF) + Isolated Compute Workers + Deterministic Guardrails
- **Related Documents:** `srs.md`, `use-cases.md`, `module-boundaries.md`, `sequence-diagrams.md`

## 1. Architectural Principles

1. **Single Authoritative System of Record (SoR):** PostgreSQL 16 + PostGIS (`tripsphere` DB) is the sole source of canonical truth (`ADR-002`). Qdrant and Firebase Firestore Emulator act strictly as derived, rebuildable projections.
2. **Deterministic Guardrails Around Probabilistic AI:** All financial arithmetic (`DECIMAL(12,2)`), UTC/IANA timezone math, transfer-buffer rules, RBAC/ACL enforcement, and collision detection execute in deterministic Python/SQL modules—never inside LLM prompts.
3. **Human-in-the-Loop (HITL) Side-Effect Gate:** No AI pipeline or agent can overwrite canonical itinerary/reservation records or trigger external messages without a recorded human `ApprovalEvent` bound to a SHA-256 `action_payload_hash`.
4. **Local-First Resource Partitioning:** Containers are grouped into four Docker Compose profiles (`core`, `ml`, `ai`, `ops`) so active sprints run smoothly within a 16 GB RAM workstation envelope (`NFR-13`).

---

## 2. C4 Level 1 — System Context Diagram

```mermaid
flowchart TB
    Traveller["Primary Traveller / Group Organiser<br/>(TRAVELLER, ORGANISER)"]
    Reviewer["Support & Review Operator<br/>(REVIEWER, SUPPORT_ADMIN)"]
    Admin["Platform, Supplier & Content Admins<br/>(SUPPLIER_ADMIN, CONTENT_ADMIN, SYSTEM_ADMIN)"]

    TripSphere["TripSphere Platform<br/>Intelligent End-to-End Travel Planning,<br/>Booking Wallet & Journey Management"]

    Suppliers["Simulated & Developer Sandbox Suppliers<br/>(Local Simulators / Optional Amadeus Sandbox)"]
    GeoWeather["Open Data Geo & Weather Sources<br/>(OpenStreetMap ODbL / Open-Meteo CC BY 4.0)"]
    PublicMLData["Public Transport Research Datasets<br/>(UCI Bike Sharing / NYC TLC Parquet)"]

    Traveller -->|"Plans trips, compares offers, uploads synthetic docs,<br/>approves AI plans/quotes, asks RAG Q&A (HTTPS/WSS)"| TripSphere
    Reviewer -->|"Reviews OCR diffs, resolves collisions,<br/>audits exceptions (HTTPS)"| TripSphere
    Admin -->|"Monitors health, adapters, drift alerts,<br/>and redacted audit trails (HTTPS)"| TripSphere

    TripSphere -->|"Normalized search & idempotent booking<br/>via SupplierAdapter (REST / In-Process)"| Suppliers
    TripSphere -->|"Bounded static extracts & cached seasonal<br/>weather guidance (HTTPS)"| GeoWeather
    PublicMLData -->|"Offline versioned ingestion via DVC<br/>(Local Storage / Manifests)"| TripSphere
```

---

## 3. C4 Level 2 — Container Architecture & Trust Zones

```mermaid
flowchart TB
    subgraph ClientZone["Trust Zone 1: Browser Client"]
        WebApp["React 18 + Vite + TypeScript SPA<br/>(apps/web :5173)<br/>Accessible UI (WCAG 2.2 AA), Split-Screen Review,<br/>Forecast Charts, Citation Assistant"]
    end

    subgraph EdgeCoreZone["Trust Zone 2: Core Application & Authoritative Data (Compose Profile: core)"]
        DjangoAPI["Django 5 + DRF + Channels<br/>(apps/api :8000)<br/>RBAC, Domain Services, Deterministic Validators,<br/>SupplierAdapter Gateway, Outbox Dispatcher"]
        Postgres[("PostgreSQL 16 + PostGIS + pgvector<br/>(:5432)<br/>Sole System of Record (ACID, Audit, Checkpoints)")]
        Redis[("Redis 7<br/>(:6379)<br/>Celery Task Broker & WebSocket Channel Layer")]
        PrivateVault[("Private Non-Web-Root File Vault<br/>(./uploads)<br/>Opaque UUID Synthetic Vouchers")]
        FirestoreEmu["Firebase Firestore Emulator<br/>(:8080)<br/>Non-Authoritative Live Activity Projection"]
    end

    subgraph AIWorkerZone["Trust Zone 3: Isolated AI & Document Workers (Compose Profile: ai)"]
        DocWorker["Document Intelligence Worker<br/>(services/document-intelligence)<br/>Celery + OpenCV + Tesseract OCR +<br/>TorchVision CNN + Transformers/PEFT"]
        RagAgent["Grounded RAG & LangGraph Service<br/>(services/rag-agent)<br/>Hybrid Qdrant+FTS Retriever, Cross-Encoder,<br/>LangGraph Stateful Planner & Negotiation"]
        Qdrant[("Qdrant Vector Store<br/>(:6333)<br/>ACL-Filtered Derived Knowledge Chunks")]
        Ollama["Local Foundation Model Runtime<br/>(Ollama :11434)<br/>Quantized ~3B Local LLM + Local Embeddings"]
    end

    subgraph MLZone["Trust Zone 4: Predictive ML & MLOps (Compose Profile: ml)"]
        BentoML["BentoML Forecast Serving<br/>(services/forecast-serving :3000)<br/>Versioned Champion Model (/v1/predict)"]
        MLflow[("MLflow Tracking & Registry<br/>(:5000)<br/>Metrics, Artifacts & Promotion Stages")]
    end

    subgraph OpsZone["Trust Zone 5: Internal Automation & CI (Compose Profile: ops)"]
        N8N["n8n Community Edition<br/>(:5678 - Localhost Only)<br/>Internal Cron Refresh, Review Reminders,<br/>Adapter Polling & Failure Alerts (SUL)"]
    end

    WebApp -->|"REST JSON (/api/v1/*) & WSS (/ws/trips/*)"| DjangoAPI
    DjangoAPI -->|"SQL / PostGIS / Outbox"| Postgres
    DjangoAPI -->|"Enqueue Jobs & Pub/Sub"| Redis
    DjangoAPI -->|"ACL-Checked Stream Write/Read"| PrivateVault
    DjangoAPI -.->|"Async Derived Feed Projection"| FirestoreEmu

    Redis -->|"Consume Doc Jobs"| DocWorker
    DocWorker -->|"Read Private File"| PrivateVault
    DocWorker -->|"Persist Extractions & Collisions"| Postgres

    DjangoAPI -->|"Authenticated RPC / Internal HTTP"| RagAgent
    RagAgent -->|"ACL-Filtered Vector Search"| Qdrant
    RagAgent -->|"FTS Lexical & LangGraph Checkpoints"| Postgres
    RagAgent -->|"Local Inference"| Ollama

    DjangoAPI -->|"Internal Forecast Request"| BentoML
    BentoML -.->|"Load Approved Model"| MLflow

    DjangoAPI -->|"HMAC-SHA256 Outbox Webhooks"| N8N
    N8N -->|"Scoped Service-Token Callbacks"| DjangoAPI
```

C4 Level 3 — Django Core API Internal Component Structure (apps/api)
```Mermaid
flowchart LR
    Req["Incoming HTTP / WS Request"] --> CorrMW["Correlation-ID &<br/>Redacted JSON Logger"]
    CorrMW --> AuthRBAC["JWT/Session Auth &<br/>7-Role RBAC Guard"]
    AuthRBAC --> APILayer["DRF ViewSets &<br/>OpenAPI 3.1 Serializers"]

    APILayer --> DomainSvc["Domain Services<br/>(Trips, Itineraries, Wallet, Reviews)"]
    DomainSvc --> DetEngine["Deterministic Engines<br/>(ItineraryValidator, TripCostCalculator,<br/>CollisionEngine, PayloadHashVerifier)"]
    DomainSvc --> AdapterGW["SupplierAdapter Registry<br/>(Simulator / Optional Sandbox)"]
    DomainSvc --> ORM["Django ORM &<br/>Transactional Outbox"]
    ORM --> DB[("PostgreSQL 16 + PostGIS")]

```