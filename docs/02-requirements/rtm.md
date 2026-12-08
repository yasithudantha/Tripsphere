@'
# TripSphere — Requirements Traceability Matrix (RTM)

- **Document Version:** 1.0 (Sprint S01 Baseline)
- **Date:** December 2026
- **Status Lifecycle:** `SPECIFIED` (S01) -> `DESIGNED` (S02) -> `IMPLEMENTED` (S03–S16) -> `VERIFIED` (Automated Test & Demo Passed)
- **Related Documents:** `urs.md`, `user-stories.md`, `srs.md`, `use-cases.md`

## 1. Functional Requirements Traceability (`FR-001` – `FR-063`)

| FR ID | URS Link | Use Case / Journey | Module | Target Sprint(s) | Planned Verification Suite | Status |
| :--- | :--- | :--- | :---: | :---: | :--- | :---: |
| **FR-001** | `UR-01`, `UR-16` | `UC-01` / `Journey A` | `M01` | `S03`, `S17` | `apps/api/tests/test_auth.py` | `SPECIFIED` |
| **FR-002** | `UR-12`, `UR-13` | `UC-01`, `UC-10` | `M01` | `S03`, `S15`, `S17` | `apps/api/tests/test_rbac_matrix.py` | `SPECIFIED` |
| **FR-003** | `UR-02` | `UC-01` / `Journey A` | `M01` | `S03` | `apps/api/tests/test_profiles.py` | `SPECIFIED` |
| **FR-004** | `UR-16` | `UC-01` | `M01` | `S03`, `S17` | `apps/api/tests/test_privacy_export_delete.py` | `SPECIFIED` |
| **FR-010** | `UR-01` | `UC-02` / `Journey A` | `M02` | `S03`, `S06` | `apps/api/tests/test_trips_crud.py` | `SPECIFIED` |
| **FR-011** | `UR-12` | `UC-02` / `Journey A` | `M02` | `S03`, `S06` | `apps/api/tests/test_trip_members_acl.py` | `SPECIFIED` |
| **FR-012** | `UR-01` | `UC-02` | `M02` | `S03` | `apps/api/tests/test_trip_state_machine.py` | `SPECIFIED` |
| **FR-015** | `UR-03` | `UC-03` / `Journey A` | `M03` | `S04` | `apps/api/tests/test_destinations.py` | `SPECIFIED` |
| **FR-016** | `UR-03` | `UC-03` / `Journey A` | `M03` | `S04`, `S17` | `apps/api/tests/test_poi_postgis.py` | `SPECIFIED` |
| **FR-017** | `UR-03` | `UC-03` / `Journey A` | `M03` | `S04` | `apps/api/tests/test_weather_cache.py` | `SPECIFIED` |
| **FR-020** | `UR-03`, `UR-15` | `UC-03` / `Journey A` | `M04` | `S05` | `tests/contract/test_supplier_adapter.py` | `SPECIFIED` |
| **FR-021** | `UR-03`, `UR-15` | `UC-03` / `Journey A` | `M04` | `S05` | `apps/api/tests/test_offers_normalization.py` | `SPECIFIED` |
| **FR-022** | `UR-03` | `UC-03` / `Journey A` | `M04` | `S05` | `apps/web/src/__tests__/OfferCompare.test.tsx` | `SPECIFIED` |
| **FR-030** | `UR-04` | `UC-04` / `Journey A` | `M05` | `S06` | `apps/api/tests/test_itinerary_versions.py` | `SPECIFIED` |
| **FR-031** | `UR-04` | `UC-04` / `Journey A` | `M05` | `S06` | `apps/api/tests/test_itinerary_timezones.py` | `SPECIFIED` |
| **FR-032** | `UR-04` | `UC-04` / `Journey A`, `E` | `M05` | `S06` | `apps/api/tests/test_itinerary_validator.py` | `SPECIFIED` |
| **FR-033** | `UR-08`, `UR-09` | `UC-09` / `Journey E` | `M05`, `M11` | `S06`, `S14` | `apps/api/tests/test_planner_draft_gate.py` | `SPECIFIED` |
| **FR-034** | `UR-04` | `UC-04` / `Journey A` | `M05` | `S06` | `apps/api/tests/test_cost_calculator.py` | `SPECIFIED` |
| **FR-035** | `UR-05`, `UR-15` | `UC-05` / `Journey A` | `M06` | `S07` | `apps/api/tests/test_reservations_dual_status.py` | `SPECIFIED` |
| **FR-036** | `UR-05`, `UR-09` | `UC-05` / `Journey A` | `M06` | `S07` | `apps/api/tests/test_reservations_idempotency.py` | `SPECIFIED` |
| **FR-037** | `UR-05` | `UC-05` / `Journey A` | `M06` | `S07` | `apps/api/tests/test_booking_wallet.py` | `SPECIFIED` |
| **FR-038** | `UR-05`, `UR-09` | `UC-05` / `Journey A` | `M06` | `S07`, `S17` | `apps/api/tests/test_simulated_payments.py` | `SPECIFIED` |
| **FR-039** | `UR-05` | `UC-05` / `Journey E` | `M06` | `S07` | `apps/api/tests/test_reservation_cancellation.py` | `SPECIFIED` |
| **FR-040** | `UR-05`, `UR-06` | `UC-06` / `Journey B` | `M07` | `S11`, `S17` | `apps/api/tests/test_documents_vault.py` | `SPECIFIED` |
| **FR-041** | `UR-05` | `UC-06` / `Journey B` | `M07` | `S11`, `S17` | `apps/api/tests/test_documents_acl.py` | `SPECIFIED` |
| **FR-042** | `UR-06` | `UC-06` / `Journey B` | `M07` | `S11`, `S12` | `ml/eval/eval_extraction.py` | `SPECIFIED` |
| **FR-043** | `UR-07` | `UC-07` / `Journey B`, `E` | `M08` | `S12` | `apps/api/tests/test_collision_engine.py` | `SPECIFIED` |
| **FR-044** | `UR-06`, `UR-07` | `UC-07` / `Journey B` | `M08` | `S12` | `apps/api/tests/test_hitl_reviews.py` | `SPECIFIED` |
| **FR-045** | `UR-07`, `UR-09` | `UC-07` / `Journey B` | `M08` | `S12` | `apps/api/tests/test_hitl_atomic_commit.py` | `SPECIFIED` |
| **FR-050** | `UR-10` | `UC-08` / `Journey C` | `M10` | `S13` | `apps/api/tests/test_rag_ingestion.py` | `SPECIFIED` |
| **FR-051** | `UR-10` | `UC-08` / `Journey C` | `M10` | `S13`, `S17` | `apps/api/tests/test_rag_acl.py` | `SPECIFIED` |
| **FR-052** | `UR-10` | `UC-08` / `Journey C` | `M10` | `S13` | `tests/eval/rag_golden_set.json` (Ragas/Promptfoo) | `SPECIFIED` |
| **FR-053** | `UR-08`, `UR-09` | `UC-09` / `Journey D`, `E` | `M11` | `S14` | `tests/eval/agent_eval_suite.py` | `SPECIFIED` |
| **FR-054** | `UR-08`, `UR-11` | `UC-09` / `Journey D`, `E` | `M11` | `S14` | `apps/api/tests/test_agents_planning.py` | `SPECIFIED` |
| **FR-055** | `UR-09`, `UR-11` | `UC-09` / `Journey D`, `E` | `M11` | `S14`, `S17` | `apps/api/tests/test_approval_payload_hash.py` | `SPECIFIED` |
| **FR-060** | `UR-14` | `UC-10` | `M09`, `M14` | `S09`, `S10`, `S16` | `tests/contract/test_bentoml_forecast.py` | `SPECIFIED` |
| **FR-061** | `UR-14` | `UC-10` | `M09` | `S10`, `S16` | `apps/api/tests/test_forecasts.py` | `SPECIFIED` |
| **FR-062** | `UR-14` | `UC-10` | `M09` | `S10` | `apps/web/src/__tests__/ForecastDashboard.test.tsx` | `SPECIFIED` |
| **FR-063** | `UR-13` | `UC-10` | `M12`, `M13`, `M14` | `S15`, `S16` | `apps/api/tests/test_admin_n8n.py` | `SPECIFIED` |

---

## 2. Non-Functional Requirements Traceability (`NFR-01` – `NFR-20`)

| NFR ID | Category | Target Sprint(s) | Verification Mechanism | Status |
| :--- | :--- | :---: | :--- | :---: |
| **NFR-01** | Performance (`p95 < 500ms` CRUD, `< 1000ms` 50k POI) | `S04`, `S17` | Locust / k6 benchmark suite (`docs/08-testing/perf-report.md`) | `SPECIFIED` |
| **NFR-02** | Async Worker Offloading | `S07`, `S10`, `S11`, `S14` | Celery + Redis `HTTP 202` integration tests | `SPECIFIED` |
| **NFR-03** | Graceful Profile Degradation (`core` isolated) | `S02`, `S07`, `S18` | Docker Compose `core`-only smoke test | `SPECIFIED` |
| **NFR-04** | Authentication, RBAC & Server-Side ACLs | `S03`, `S13`, `S15`, `S17` | OWASP/IDOR & cross-tenant RAG ACL test suites | `SPECIFIED` |
| **NFR-05** | Zero Real PII / Biometrics / Payment Cards | `S01`, `S11`, `S17` | Automated regex/secret/PII scanner & synthetic generator | `SPECIFIED` |
| **NFR-06** | Fixed-Precision Currency & UTC/IANA Storage | `S02`, `S06`, `S07` | PostgreSQL schema checks & `TripCostCalculator` unit tests | `SPECIFIED` |
| **NFR-07** | Idempotency & Transactional Outbox Reliability | `S07`, `S15` | Retry duplicate-suppression & outbox delivery tests | `SPECIFIED` |
| **NFR-08** | Append-Only Audit Trail & Non-Destructive Revisions | `S03`, `S07`, `S12`, `S15` | Immutability constraints & `ReviewDecision` history tests | `SPECIFIED` |
| **NFR-09** | AI Transparency, Citations & Model Card Disclosures | `S10`, `S12`, `S13`, `S14` | UI badge checks & `model-card-demand-forecast.md` | `SPECIFIED` |
| **NFR-10** | Accessibility (`WCAG 2.2 AA`) | `S03`–`S15`, `S17` | Playwright + `axe-core` & keyboard navigation audit | `SPECIFIED` |
| **NFR-11** | Clean Architecture & Zero Duplicate Logic in `n8n` | `S02`, `S05`, `S15` | Architecture boundary review & `n8n-integration-contract.md` | `SPECIFIED` |
| **NFR-12** | Clean-Clone Docker Compose Reproducibility | `S02`, `S17`, `S18` | Fresh workspace `docker compose --profile core up` drill | `SPECIFIED` |
| **NFR-13** | 16 GB RAM / 512 GB SSD Local Resource Envelope | `S02`, `S10`, `S13`, `S17` | `docker stats` profiling & compact quantized model selection | `SPECIFIED` |
| **NFR-14** | Worker Timeouts, Retry Caps & Agent Step Limits | `S11`, `S14` | Loop-termination & timeout unit tests | `SPECIFIED` |
| **NFR-15** | Structured Correlation Logs & Secret Redaction | `S02`, `S15`, `S17` | `X-Correlation-ID` propagation & log redaction assertions | `SPECIFIED` |
| **NFR-16** | Chronological Leakage-Free ML/DL Evaluation | `S08`, `S09`, `S10` | Split boundary, train-only scaler & frozen test assertions | `SPECIFIED` |
| **NFR-17** | Golden QA & Red-Team RAG Evaluation | `S13` | Ragas / DeepEval & Promptfoo evaluation report | `SPECIFIED` |
| **NFR-18** | Upload Hardening (MIME, Size, Scan, Opaque Storage) | `S11`, `S17` | Malicious file upload & path traversal security suite | `SPECIFIED` |
| **NFR-19** | PostgreSQL Backup & Restore Disaster Recovery | `S02`, `S17` | `db-backup.sh` & `db-restore.sh` drill (`docs/09-operations/`) | `SPECIFIED` |
| **NFR-20** | License & Attribution Compliance | `S01`, `S14`, `S15`, `S18` | `LICENSES_AND_ATTRIBUTION.md` & dependency audit check | `SPECIFIED` |
'@ | Set-Content -Path "docs\02-requirements\rtm.md" -Encoding utf8