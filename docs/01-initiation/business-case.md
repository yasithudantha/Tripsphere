# TripSphere — Business Case

- **Document Version:** 1.0
- **Date:** December 2026
- **Related Document:** `docs/01-initiation/charter.md`

## 1. Problem Statement and Real-World Pain Points
Planning and managing a multi-day, multi-service trip forces travellers and group organisers to coordinate interdependent decisions across flights, accommodation, local transport/car hire, dining, attractions, shopping, and compliance documents. Today, confirmations and policies are scattered across unrelated booking websites, email threads, PDF attachments, and messaging apps.

- **Cascading Knock-On Effects:** A delayed flight arrival invalidates hotel check-in windows, tightens transfer buffers to booked activities, and affects car-hire pickup times.
- **Manual Reconciliation Errors:** Travellers manually cross-check dates, timezones, passenger name spellings, currencies, and cancellation deadlines, leading to overlooked overlaps, duplicate bookings, and unexpected fees.
- **Uncontrolled AI Risks:** Naive consumer travel chatbots frequently invent unavailable prices, hallucinate cancellation rules, or propose unverified actions without audit trails.

**Core Problem Statement:** Travellers and support operators lack a single, auditable workspace that coordinates multiple travel services, reconciles unstructured booking documents against itinerary state, and assists with plan revisions under strict human control.

## 2. Stakeholder Value Proposition
| Stakeholder Group | Current Pain Point | TripSphere Value Delivered |
| :--- | :--- | :--- |
| **Primary Traveller** | Repeated data entry across sites; scattered PDFs; hidden budget creep; unrecognized schedule clashes. | Single consolidated timeline, multi-currency cost visibility, automatic transfer-buffer warnings, document vault, and citation-backed answers. |
| **Trip Organiser** | Managing group preferences, approvals, and budget alignment across multiple participants. | Shared trip workspace, role-scoped participant permissions, versioned itinerary proposals, and transparent change history. |
| **Support / Review Operator** | Manually reading messy vouchers and investigating booking disputes without clear evidence links. | Highlighted side-by-side extraction diffs, deterministic collision flags, confidence routing, and immutable review audit trails. |
| **Platform / Supplier Admin** | Brittle third-party API integrations, silent job failures, and unmonitored model drift. | Standardized adapter contracts, idempotent retries, redacted correlation logs, health dashboards, and Evidently drift alerts. |

## 3. Cost-Benefit and Resource Model (Zero-Spend Baseline)
- **Capital & Licensing Expenditure:** **$0.00 USD.** All runtime frameworks (Python, Django/DRF, React/TypeScript, PostgreSQL/PostGIS/pgvector, Qdrant, PyTorch, Hugging Face Transformers, LangGraph, MLflow, DVC, BentoML, Evidently AI, Jenkins, Docker Compose) are locally runnable under free/open-source or compliant self-hosted terms (`n8n` Community Edition for internal operations).
- **Dataset & External API Cost:** **$0.00 USD.** Uses public research datasets (`UCI Bike Sharing`, `NYC TLC`), ODbL-attributed `OpenStreetMap` extracts, non-commercial educational `Open-Meteo` caching, deterministic local supplier simulators, and synthetic documents.
- **Cloud Cost Control:** AWS services (`EC2`, `S3`, `RDS`, `ECS/Fargate`, `SQS`, `IAM`, `VPC`, `SageMaker/Bedrock`) are designed as an architectural and cost-modeling deliverable without provisioning billable cloud resources.

## 4. Strategic Alternatives Evaluated
1. **Option A — Pure Microservices from Day 1:** Rejected for initial build due to excessive distributed-transaction complexity, operational overhead, and latency on local hardware.
2. **Option B — Unconstrained LLM Chatbot Wrapper:** Rejected because probabilistic models cannot guarantee fixed-precision financial math, timezone/buffer rules, ACL isolation, or safe booking state transitions.
3. **Option C — Modular Monolith + Isolated Compute Workers + Deterministic Guardrails (Selected):** Combines a single transactional Django/PostgreSQL system of record with isolated workers for OCR/CV, ML forecasting, and stateful LangGraph RAG/agents, delivering production-grade architectural discipline within local hardware limits.

## 5. Key Strategic Risks and Mitigations
- **Broad Multi-Domain Scope:** Mitigated via an 18-sprint, 8-release incremental roadmap (`R0` through `R7`) delivering a working Core Travel MVP by `R2` (`S07`) before layering AI/ML capabilities.
- **Commercial Inventory Unavailability:** Mitigated by cleanly separating the `SupplierAdapter` contract from deterministic local simulators and explicitly labeling all offer source modes (`SIMULATED`, `CACHED`, `SANDBOX`, `SUPPLIER_CONFIRMED`).
- **AI Extraction & Hallucination Risk:** Mitigated via confidence thresholds, deterministic collision rules, mandatory Human-in-the-Loop (HITL) approval gates, and citation-required RAG synthesis.