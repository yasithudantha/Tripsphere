# TripSphere — Project Charter

- **Document Version:** 1.0
- **Date:** December 2026
- **Project Title:** TripSphere — Intelligent End-to-End Travel Planning, Booking and Journey Management Platform
- **Project Sponsor & Principal Engineer:** Yasith Udantha
- **Authoritative Baseline:** `TripSphere_Comprehensive_Project_Blueprint.pdf` (v1.0)

## 1. Purpose and Authorization
This Project Charter formally authorizes the architecture, development, verification, and documentation of **TripSphere**, an educational and production-style portfolio software engineering platform. TripSphere unifies multi-service travel discovery, itinerary construction, booking wallet tracking, human-reviewed document extraction, conflict detection, grounded retrieval-augmented assistance, transport demand forecasting, and controlled workflow automation into a single auditable workspace.

## 2. Product Vision and Boundary
- **Product Vision:** *One trip, one trusted workspace, many coordinated services.* TripSphere reduces multi-service travel coordination friction without allowing AI components to silently execute irreversible purchases or invent booking availability.
- **Explicit Product Boundary:** TripSphere is an **orchestration and trip-management platform**. It is **not** an airline reservation system, Global Distribution System (GDS), hotel property-management system, or licensed payment processor. External suppliers remain the sole authority for live availability, fares, ticket issuance, cancellations, and refunds.
- **Baseline Execution Mode:**
  - Deterministic local supplier simulators across flights, accommodation, car hire, restaurants, activities, and shopping, fronted by a swappable `SupplierAdapter` interface.
  - Optional free developer sandbox adapters (e.g., Amadeus test environment) strictly segregated from live inventory claims.
  - Simulated payment authorization and settlement states with zero real payment card storage or charging.
  - Synthetic travel documents and public datasets (`UCI Bike Sharing`, `NYC TLC`, `OpenStreetMap`, `Open-Meteo`).

## 3. Core Project Goals
1. Reduce the manual effort required to plan and coordinate a multi-service trip.
2. Present a consolidated day-by-day itinerary, multi-currency cost estimate, and dual local/supplier booking status.
3. Detect date, time, traveller-name, location, price, currency, and policy conflicts across trip records and documents.
4. Transform unstructured synthetic travel documents into human-reviewed, searchable structured records.
5. Generate multiple feasible travel-plan proposals (Budget, Balanced, Experience) aligned with user constraints.
6. Support controlled quote comparison and human-approved counter-offer drafting.
7. Deliver answers grounded strictly in approved travel documents and policy sources with verifiable citations.
8. Forecast hourly transport demand across destination zones as an applied ML/DL benchmark (including an honest ANN + RNN ensemble evaluation).
9. Maintain complete auditability across all approvals, state transitions, edits, and model/agent decisions.

## 4. Measurable Success Criteria (Exit Targets)
1. **Consolidated Itinerary:** A user can create a trip and combine transport, accommodation, car hire, food, and activity items in one versioned itinerary.
2. **Extraction Accuracy:** At least **90%** of required fields across the defined synthetic document test set are extracted accurately prior to human correction, measured using per-field precision and recall.
3. **Extraction Provenance:** 100% of saved extractions retain source-document reference, page/bounding-box evidence, model/version, confidence score, review status, and immutable audit history.
4. **Grounded Citations:** 100% of RAG responses using retrieved policy/document content include versioned citations; unsupported or expired queries are explicitly declined.
5. **Human-in-the-Loop Side-Effect Gate:** Zero travel-plan proposals, reservations, cancellations, or external negotiation messages execute without a recorded human approval action tied to a payload hash.
6. **Supplier Contract & Idempotency:** All supplier mutation calls enforce `Idempotency-Key` headers and persist `provider_reference` and `supplier_status` independently from `local_status`.
7. **Forecasting Rigor:** PyTorch ANN, PyTorch RNN, and their validation-weighted blend are evaluated on identical chronological holdout origins against a Seasonal Naive baseline and classical models (XGBoost, SVR); the ensemble is retained only if validation performance improves and holdout test performance remains competitive.
8. **Usability & Accessibility:** Core user journeys meet keyboard navigation, focus-visibility, contrast, and semantic labeling checks targeting **WCAG 2.2 AA**.
9. **Automated CI Quality Gates:** Jenkins CI executes linting, unit, integration, contract, and security checks before accepting any release candidate.

## 5. High-Level Constraints and Governance Rules
- **Zero-Cost Constraint:** Zero required paid subscriptions, paid LLM inference APIs, or paid cloud infrastructure; the entire runnable baseline operates locally via Docker Compose.
- **Privacy Constraint:** Zero real passport numbers, national IDs, faces, or payment card numbers (`PAN`/`CVV`) in repositories, logs, or demo fixtures.
- **Licensing Constraint:** All datasets, models, maps, and libraries must have verified licenses and attributions recorded in `LICENSES_AND_ATTRIBUTION.md` prior to use.