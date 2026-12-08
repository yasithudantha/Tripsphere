@'
# TripSphere — System Sequence Diagrams

- **Document Version:** 1.0
- **Date:** December 2026
- **Related Documents:** `system-architecture.md`, `module-boundaries.md`, `use-cases.md`

## 1. Sequence 1 — Idempotent Reservation & Adapter Timeout Retry (`UC-05` / `Journey A`)

```mermaid
sequenceDiagram
    autonumber
    actor User as Traveller (React UI)
    participant API as Django Core API (M06)
    participant DB as PostgreSQL (SoR)
    participant Adapter as SupplierAdapter (M04)
    participant Outbox as Outbox / Channels

    User->>API: POST /api/v1/reservations/ (Idempotency-Key: k-101)
    API->>DB: Check unique (user_id, idempotency_key)
    API->>DB: BEGIN TX: Insert Reservation(LOCAL_PENDING, UNCONFIRMED) + PaymentIntent(SIMULATED_AUTHORIZED)
    DB-->>API: Committed
    API->>Adapter: create_reservation(offer_id, idempotency_key="k-101")

    alt Network Timeout / Transient Error
        Adapter--xAPI: TimeoutException
        API->>DB: Update local_status=PENDING_UNKNOWN + append ReservationEvent
        API-->>User: HTTP 504 / 202 (local_status=PENDING_UNKNOWN, safe to retry)
        User->>API: Retry POST /api/v1/reservations/ (Idempotency-Key: k-101)
        API->>DB: Lookup existing reservation for k-101 (no duplicate row)
        API->>Adapter: Retry create_reservation(idempotency_key="k-101")
    end

    Adapter-->>API: Confirmed(provider_reference="SIM-HTL-8821", supplier_status="SUPPLIER_CONFIRMED")
    API->>DB: BEGIN TX: Update local_status=CONFIRMED, supplier_status=SUPPLIER_CONFIRMED + ReservationEvent + NotificationOutbox
    DB-->>API: Committed
    API-->>User: HTTP 201 Created (dual status + provider_reference)
    Outbox-->>User: WebSocket / Firestore Activity Update

```

## Sequence 2 — Async Document OCR/CV, Deterministic Collision & HITL Commit (UC-06, UC-07 / Journey B)

``` mermaid
sequenceDiagram
    autonumber
    actor User as Traveller
    participant API as Django Vault API (M07/M08)
    participant Vault as Private Storage
    participant Redis as Redis Broker
    participant Worker as Doc Intelligence Worker
    participant DB as PostgreSQL (SoR)
    actor Reviewer as Support Reviewer

    User->>API: POST /api/v1/documents/ (synthetic voucher PNG)
    API->>API: Validate extension, magic MIME, <=10MB, SHA-256, malware check
    API->>Vault: Store binary under opaque UUID key
    API->>DB: Insert TravelDocument(status=UPLOADED)
    API->>Redis: Enqueue process_document(doc_id)
    API-->>User: HTTP 202 Accepted (doc_id, status=UPLOADED)

    Redis->>Worker: Deliver task process_document(doc_id)
    Worker->>Vault: Read file bytes
    Worker->>Worker: OpenCV deskew/denoise -> Tesseract OCR (bboxes) -> TorchVision CNN -> Transformers Extraction
    Worker->>DB: Persist ExtractionRun + ExtractedField(confidence, page, bbox)
    Worker->>DB: Run deterministic CollisionEngine vs Trip/Itinerary/Reservations
    DB-->>Worker: Semantic conflict detected (DATE_MISMATCH: 12 Jun vs 13 Jun)
    Worker->>DB: Set TravelDocument(status=NEEDS_REVIEW), insert DocumentConflict (zero canonical overwrite)

    Reviewer->>API: GET /api/v1/reviews/queue/ & inspect split-screen evidence
    Reviewer->>API: POST /api/v1/reviews/{id}/decide (APPROVED + edited date + reason)
    API->>DB: BEGIN TX: Update canonical ItineraryItem + insert immutable ReviewDecision + AuditEvent + NotificationOutbox
    DB-->>API: Committed
    API-->>Reviewer: HTTP 200 OK (status=COMMITTED)

```

## Sequence 3 — Server-ACL-Filtered Hybrid RAG Query (UC-08 / Journey C)

``` mermaid
sequenceDiagram
    autonumber
    actor User as Traveller (React UI)
    participant API as Django Knowledge Proxy (M10)
    participant RAG as RAG Service (services/rag-agent)
    participant Qdrant as Qdrant Vector Store
    participant DB as PostgreSQL FTS
    participant LLM as Local Ollama LLM

    User->>API: POST /api/v1/knowledge/query ("What is my hotel cancellation deadline?")
    API->>API: Authenticate user & derive server-side ACL (owner_id, trip_ids, roles)
    API->>RAG: POST /internal/rag/query (question, server_derived_acl)
    par Hybrid ACL-Filtered Retrieval
        RAG->>Qdrant: Dense search with mandatory ACL + effective_date payload filter
        Qdrant-->>RAG: Top-K dense chunks
    and
        RAG->>DB: PostgreSQL tsvector FTS with mandatory ACL filter
        DB-->>RAG: Top-K lexical chunks
    end
    RAG->>RAG: Reciprocal Rank Fusion (RRF) + Cross-Encoder Rerank

    alt Top Rerank Score Below Threshold / Empty Context
        RAG-->>API: insufficient_evidence=true ("I cannot verify this rule from approved current sources.")
    else Valid Approved Evidence Found
        RAG->>LLM: Synthesize answer from untrusted-delimited chunks with citation schema
        LLM-->>RAG: Grounded answer + chunk IDs
        RAG-->>API: Answer + versioned citations (doc_id, version, page, heading) + retrieval_trace_id
    end
    API-->>User: HTTP 200 OK (AI-labeled response & clickable citations)

```

## Sequence 4 — Stateful LangGraph Planner & Payload-Hash HITL Resume (UC-09 / Journey D)

``` mermaid
sequenceDiagram
    autonumber
    actor User as Organiser / Traveller
    participant API as Django Agents API (M11)
    participant Graph as LangGraph Orchestrator
    participant Tools as Allow-Listed RBAC Tools
    participant Det as Deterministic Validator and Cost (M05)
    participant DB as PostgreSQL (SoR and Checkpoints)

    User->>API: POST /api/v1/plans/generate
    API->>Graph: Start workflow with thread_id

    Graph->>Tools: Search offers and retrieve policies
    Tools-->>Graph: Verified offers and policy constraints

    Graph->>Det: Validate Budget, Balanced and Experience variants
    Det-->>Graph: Cost breakdowns and conflict scores

    Graph->>DB: Save three DRAFT ItineraryVersions
    Graph->>DB: Save checkpoint and pending approval state

    Graph-->>API: Workflow paused with workflow_id and action_payload_hash
    API-->>User: HTTP 200 OK - Three proposals and approval required

    User->>API: POST /api/v1/approvals/id/decide

    API->>DB: Verify SHA-256 action_payload_hash

    alt Approval hash is invalid
        DB-->>API: Hash mismatch
        API-->>User: HTTP 409 Conflict - Approval rejected
    else Approval hash is valid
        API->>DB: Begin transaction
        API->>DB: Promote selected ItineraryVersion to APPROVED
        API->>DB: Insert immutable ApprovalEvent
        API->>DB: Insert AuditEvent and NotificationOutbox
        API->>DB: Commit transaction

        DB-->>API: Transaction committed

        API->>Graph: Resume checkpointed thread_id
        Graph->>DB: Verify committed approval receipt
        Graph-->>API: Workflow completed

        API-->>User: HTTP 200 OK - Approved itinerary, no autonomous bookings
    end

```
## Sequence 5 — Transactional Outbox to Internal n8n Automation (UC-10)

``` mermaid
sequenceDiagram
    autonumber
    participant DB as PostgreSQL (notification_outbox)
    participant Disp as Django Outbox Dispatcher
    participant N8N as Internal n8n (SUL Ops)
    participant API as Django Internal Ops API (M12/M13)

    DB->>Disp: Poll pending outbox event (e.g., DOC_NEEDS_REVIEW, X-Correlation-ID)
    Disp->>N8N: POST /webhook/review-reminder (X-Signature-256 HMAC + Correlation-ID)
    N8N->>N8N: Verify HMAC signature & evaluate SLA timer
    N8N->>API: POST /api/v1/internal/ops/notify-reviewer (Scoped Service Token)
    API->>API: Validate least-privilege service token & write AuditEvent
    API-->>N8N: HTTP 200 OK
    N8N-->>Disp: HTTP 200 OK
    Disp->>DB: Mark outbox event DELIVERED

```