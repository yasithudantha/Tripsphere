@'
# TripSphere — Project Scope Statement

- **Document Version:** 1.0
- **Date:** December 2026
- **Related Documents:** `charter.md`, `business-case.md`, `feasibility-study.md`, `glossary.md`

## 1. Core In-Scope Capabilities (Free Baseline)
TripSphere delivers an integrated, locally runnable travel orchestration and journey-management workspace covering:
1. **Identity, Profiles & Group Access:** Demo account authentication, 7-role RBAC, traveller profiles, private/shared preferences, and group trip membership.
2. **Destination Discovery:** Destination metadata (IANA timezones, coordinates, seasonal climate guidance) and attributed Points of Interest (POIs) across attractions, dining, shopping, stays, and transport.
3. **Multi-Service Offer Search & Comparison:** Standardized search and side-by-side comparison across simulated transport/flights, accommodation, car hire, restaurants, activities, and shopping offers.
4. **Versioned Itinerary Builder:** Day-by-day schedule editor with UTC/IANA timezone handling, deterministic overlap and transfer-buffer warnings, and fixed-precision multi-currency cost estimates.
5. **Booking Wallet & Simulated Lifecycle:** Reservation tracking separating `local_status` from `supplier_status`, idempotency keys, immutable status events, voucher attachments, and simulated payment states.
6. **Secure Document Vault & OCR/CV:** Allow-listed synthetic file uploads, SHA-256 hashing, OpenCV preprocessing, Tesseract OCR with bounding boxes, and TorchVision CNN document classification.
7. **Deterministic Collision Detection:** Rule-based detection of exact duplicates and semantic conflicts across names, dates, time ranges, locations, confirmation IDs, amounts, currencies, and cancellation deadlines.
8. **Human-in-the-Loop (HITL) Review Queue:** Side-by-side extraction inspection, field-level editing, explicit approval/rejection, atomic canonical commits, and immutable revision audit history.
9. **AI Travel Plan Proposals:** Budget-focused, Balanced, and Experience-focused itinerary proposals validated deterministically for cost and transfer buffers before user approval.
10. **Quote Comparison & Negotiation Drafting:** Comparison of verified, timestamped offers and human-approved counter-offer drafting within user-defined target limits.
11. **Grounded RAG Knowledge Assistant:** Hybrid vector (Qdrant) + lexical (PostgreSQL FTS) retrieval over ACL-filtered approved documents and policies with versioned citations and explicit no-answer refusal.
12. **Transport Demand Forecasting:** Chronological ML/DL forecasting (`Seasonal Naive`, `XGBoost`, `SVR`, and same-target `PyTorch ANN + RNN` ensemble) with actual-vs-predicted visualization.
13. **Notifications & Internal Automation:** Transactional outbox notifications, WebSockets, non-authoritative Firestore Emulator activity projections, and internal `n8n` operational workflows.
14. **Admin & MLOps/DevOps Governance:** Role-restricted operational consoles, redacted audit trails, DVC/MLflow/BentoML/Evidently lifecycle, Jenkins CI/CD, and AWS reference architecture.

## 2. Explicit Out-of-Scope Exclusions (Commercial & Safety Boundaries)
The following capabilities are **strictly excluded** from TripSphere's free baseline:
1. Real airline ticket issuance, PNR creation, or direct airline/GDS inventory management.
2. Real payment settlement, credit/debit card (`PAN`/`CVV`) storage, real refunds, or chargebacks.
3. Guaranteed live hotel, flight, restaurant, or car-hire availability or binding live pricing.
4. Autonomous booking, cancellation, payment, or legally/financially binding negotiation by an AI agent.
5. Authoritative immigration, visa, medical, legal, or personal safety determinations.
6. Real-time emergency response or guaranteed travel disruption insurance/rebooking services.
7. Ingestion, storage, or processing of real passport scans, national identity numbers, or facial-recognition data.

## 3. Phased Delivery Tier Boundaries (MVP vs. Advanced vs. Optional Labs)

| Delivery Tier | Target Releases | Included Capabilities |
| :--- | :--- | :--- |
| **Tier 1: Core Travel MVP** | `R0` – `R2` (`S01`–`S07`) | Auth/RBAC, profiles, attributed destination/POI catalogue, 6-service local supplier simulator, versioned itinerary with deterministic buffer/cost checks, idempotent booking wallet, simulated payments, and live WebSocket/Firestore projections. |
| **Tier 2: Full Intelligent Platform (Advanced)** | `R3` – `R7` (`S08`–`S18`) | Classical ML (`XGBoost`/`SVR`) + same-target `PyTorch ANN+RNN` ensemble, 8-class synthetic document vault, OpenCV/Tesseract/CNN/Transformers/PEFT-LoRA extraction, collision engine & HITL UI, Qdrant ACL RAG, LangGraph planner & negotiation drafts, internal `n8n` workflows, Admin console, full MLOps (`DVC`/`MLflow`/`BentoML`/`Evidently`), Jenkins CI/CD, security/WCAG/DR audits, and AWS reference design. |
| **Tier 3: Comparative & Hardware-Gated Labs** | Isolated (`S04`, `S11`, `S12`, `S14`) | `pgvector` semantic POI comparison lab (`S04`), local `Whisper` voice-note intake lab (`S11`), 4-bit `QLoRA` & `Multimodal` extraction benchmarks (`S12`—executed if local GPU/RAM permits, otherwise documented feasibility deferral), and isolated archived `AutoGen` comparison lab (`S14`—never in runtime dependencies). |

## 4. Key Assumptions, Constraints & Change Control
- **Zero-Spend Constraint:** Every required service runs locally via Docker Compose with zero mandatory paid APIs, subscriptions, or live cloud spend.
- **Deterministic Authority Rule:** PostgreSQL is the sole authoritative system of record (`ADR-002`); deterministic Python/SQL modules own all financial math, timezones, permissions, and conflict rules.
- **Scope Change Control:** Any proposed addition to in-scope capabilities requires updating `scope-statement.md`, `srs.md`, and `rtm.md` via pull request review before implementation.
'@ | Set-Content -Path "docs\01-initiation\scope-statement.md" -Encoding utf8