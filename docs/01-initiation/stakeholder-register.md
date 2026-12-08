@'
# TripSphere — Stakeholder Register

- **Document Version:** 1.0
- **Date:** December 2026
- **Related Documents:** `charter.md`, `business-case.md`, `feasibility-study.md`

## 1. Internal & Operational Stakeholders (Platform Roles)

| Stakeholder ID | Role / Group | Category | Key Interests & Expectations | Influence | Impact | Access & Governance Boundary |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **STK-01** | **Primary Traveller** (`TRAVELLER`) | End User | Unified trip workspace, accurate multi-currency budget totals, schedule conflict alerts, safe document vault, cited policy Q&A, and explicit control over AI proposals. | High | High | Scoped strictly to own trips, documents, quotes, and approved itineraries. Zero access to other users' records or admin tools. |
| **STK-02** | **Trip Organiser** (`ORGANISER`) | End User | Coordinating group dates, participant roles, shared expenses, and comparing 3 AI plan variants (Budget, Balanced, Experience) before group sign-off. | High | High | Owner/collaborator privileges on shared trips; can invite participants and submit itinerary approvals; cannot bypass supplier confirmation rules. |
| **STK-03** | **Support & Review Operator** (`REVIEWER` / `SUPPORT_ADMIN`) | Operations | Clear side-by-side OCR evidence highlights, deterministic conflict explanations, fast HITL review queue triage, and immutable audit trails. | High | High | Can inspect assigned review queues, edit/approve/reject extracted fields, and inspect redacted logs; cannot modify system RBAC or supplier credentials. |
| **STK-04** | **Supplier & Integration Admin** (`SUPPLIER_ADMIN`) | Operations | Standardized `SupplierAdapter` health visibility, sandbox vs simulator mode control, idempotency verification, and timeout/error alerts. | Medium | High | Can configure adapter modes (`SIMULATED` / `SANDBOX`) and inspect adapter health metrics; cannot view private traveller documents. |
| **STK-05** | **Content & Destination Admin** (`CONTENT_ADMIN`) | Operations | Fresh, properly attributed destination guides, weather caches, and approved policy documents inside the RAG knowledge base. | Medium | Medium | Can manage destination guides and trigger approved policy re-indexing; cannot approve traveller reservations or view private trip wallets. |
| **STK-06** | **Platform & System Admin** (`SYSTEM_ADMIN`) | Engineering / Ops | Service uptime across Docker services, Jenkins CI gates, DVC/MLflow/BentoML model promotions, Evidently drift alerts, and backup/restore readiness. | High | High | Full operational console visibility with redacted PII/secrets and mandatory audit logging on every administrative action. |

## 2. External & Ecosystem Stakeholders (Non-Interactive / Governance)

| Stakeholder ID | External Entity / Source | Relationship | Governance & Compliance Requirement |
| :--- | :--- | :--- | :--- |
| **STK-07** | **Simulated & Sandbox Travel Suppliers** (Local Simulators, Optional Amadeus Test Sandbox) | Inventory & Reservation Providers | Accessed strictly through backend `SupplierAdapter` interfaces with `Idempotency-Key` headers; clearly labeled `SIMULATED` or `SANDBOX`. |
| **STK-08** | **Open Data & Map Providers** (OpenStreetMap, Open-Meteo, NYC TLC, UCI Bike Sharing) | Public Dataset & Reference Providers | Strict adherence to ODbL 1.0 (`© OpenStreetMap contributors`), CC BY 4.0 citations, and non-commercial educational rate limits. |
| **STK-09** | **Academic Evaluators & Technical Reviewers** | Portfolio & Engineering Assessors | Require transparent traceability (RTM), honest ML/DL holdout benchmarks, reproducible Docker setup, and verifiable test/security evidence. |

## 3. Communication & Engagement Cadence
- **Milestone Demos (`R0`–`R7`):** Conducted at the conclusion of Sprints `S02`, `S05`, `S07`, `S10`, `S12`, `S15`, `S17`, and `S18` using live local workflows and recorded evaluation artifacts.
- **Operational Alerts:** Routed asynchronously via Django `notification_outbox` and internal `n8n` workflows (`Workflow B` review reminders and `Workflow D` model/service health alerts).
'@ | Set-Content -Path "docs\01-initiation\stakeholder-register.md" -Encoding utf8