
@'
# TripSphere — Module Boundaries & Dependency Governance (`M01` – `M14`)

- **Document Version:** 1.0
- **Date:** December 2026
- **Related Documents:** `system-architecture.md`, `srs.md`, `rtm.md`

## 1. Module Ownership & Boundary Matrix

| Module ID | Module Name | Codebase Location | Owned PostgreSQL Tables | Allowed Upstream Callers | Strictly Prohibited Coupling |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **M01** | **Identity, RBAC, Profiles & Privacy** | `apps/api/accounts/` | `user_account`, `role`, `user_role`, `traveller_profile`, `travel_preference`, `audit_event` | All API endpoints & middleware | Must never expose `PRIVATE` preferences in group serializers or log passwords/tokens. |
| **M02** | **Trip Workspace & Group Collaboration** | `apps/api/trips/` | `trip`, `trip_member` | `M01`, `M05`, `M06`, `M07`, `M11` | Must never allow non-members to read/write trip records (`IDOR` prevention). |
| **M03** | **Destination Catalogue & Geospatial/Weather** | `apps/api/destinations/` | `destination`, `poi`, `weather_snapshot` | `M02`, `M05`, `M10`, `M11` | Must never run live bulk scraping against public Overpass endpoints; must always emit OSM/Open-Meteo attribution. |
| **M04** | **Supplier Adapters & Multi-Service Search** | `apps/api/suppliers/` | `supplier`, `offer` | `M05`, `M06`, `M11`, `M12` | Core domain models must never import provider-specific JSON shapes; all calls must normalize through `SupplierAdapter` with `source_mode`. |
| **M05** | **Versioned Itinerary & Deterministic Validation/Cost** | `apps/api/itineraries/` | `itinerary_version`, `itinerary_item` | `M02`, `M06`, `M08`, `M11` | LLMs/Agents must never compute monetary totals, timezone conversions, or buffer checks directly. |
| **M06** | **Booking Wallet, Idempotent Reservations & Payments** | `apps/api/bookings/` | `reservation`, `reservation_event`, `payment_intent`, `notification_outbox` | `M05`, `M08`, `M11` (post-approval only) | Must never store real `PAN`/`CVV`; must never mark `SUPPLIER_CONFIRMED` without adapter confirmation + `Idempotency-Key`. |
| **M07** | **Document Vault, CV/OCR & Structured Extraction** | `apps/api/documents/`, `services/document-intelligence/` | `travel_document`, `extraction_run`, `extracted_field` | `M02`, `M06`, `M08` | Must never serve uploaded files from public static routes or mutate canonical `Trip`/`Reservation` tables directly. |
| **M08** | **Deterministic Collision Detection & HITL Review** | `apps/api/reviews/` | `document_conflict`, `review_decision` | `M07`, `M05`, `M06`, `M13` | Must never auto-overwrite canonical records on conflict/low confidence; prior `ReviewDecision` rows are immutable. |
| **M09** | **Transport Demand Forecasting & ML/DL Engine** | `apps/api/forecasts/`, `ml/` | `forecast_run`, `demand_forecast` | `M11` (read tool), `M13`, `M14` | Must never share scalers across train/val/test splits or evaluate ANN/RNN on mismatched forecast origins. |
| **M10** | **Grounded RAG Knowledge & Citation Assistant** | `apps/api/knowledge/`, `services/rag-agent/` | `knowledge_source` (+ Qdrant `knowledge_chunks`) | `M01`, `M07` (approved docs), `M11` | Must never index unapproved/rejected documents or accept client-supplied Qdrant ACL filters. |
| **M11** | **Stateful Agentic Planner & Negotiation Support** | `apps/api/agents/`, `services/rag-agent/graphs/` | `agent_workflow`, `approval_event`, `quote_request`, `quote_offer`, `negotiation_message` | `M02`, `M05`, `M06` | Must never execute state-mutating tools without a verified human `ApprovalEvent` matching `action_payload_hash`; `AutoGen` forbidden in runtime. |
| **M12** | **Internal Workflow Automation (`n8n`)** | `workflows/n8n/`, `apps/api/internal_ops/` | Uses `notification_outbox` & `audit_event` | Django outbox dispatcher & internal cron | `n8n` must never duplicate Django business logic, hold superuser tokens, or expose an end-user UI (`SUL` compliance). |
| **M13** | **Admin, Governance, Audit & Health Console** | `apps/api/admin_console/`, `apps/web/src/pages/admin/` | Reads operational metrics & `audit_event` | `REVIEWER`, `SUPPORT/SUPPLIER/CONTENT/SYSTEM_ADMIN` | Must never display unredacted secrets, passwords, or unauthorized traveller PII. |
| **M14** | **MLOps Platform (DVC, MLflow, BentoML, Evidently)** | `services/forecast-serving/`, `dvc.yaml`, `ml/` | Model artifacts & drift reports | `M09`, `M12` (Workflow D), `M13` | Must never auto-promote a model to `Production` without passing holdout evaluation and human promotion gate. |

## 2. Cross-Cutting Architectural Rules

- **Authoritative Write Path:** All canonical state mutations (`Trip`, `ItineraryVersion`, `Reservation`, `ReviewDecision`, `ApprovalEvent`) commit inside Django PostgreSQL transactions alongside `AuditEvent` and `NotificationOutbox` entries.
- **Projection Rebuildability:** Deleting Qdrant or restarting the Firebase Firestore Emulator must never cause permanent data loss; both projections can be rebuilt deterministically from PostgreSQL (`POST /api/v1/knowledge/reindex` and outbox replay).
'@ | Set-Content -Path "docs\03-architecture\module-boundaries.md" -Encoding utf8
