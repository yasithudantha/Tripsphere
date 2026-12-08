@'
# TripSphere — User & Operator Personas

- **Document Version:** 1.0
- **Date:** December 2026
- **Related Document:** `stakeholder-register.md`

## Persona 1: Kavindi Perera — Detail-Oriented Solo & Leisure Traveller (`TRAVELLER`)
- **Age / Profile:** 26, Software Quality Analyst planning a 6-day multi-city trip.
- **Technical Comfort:** High (desktop & mobile web; uses keyboard shortcuts and expects clear status indicators).
- **Goals:**
  - Compare flights, hotels, airport transfers, and local activities in one place without juggling 10 browser tabs.
  - Upload booking PDFs/screenshots and verify that check-in dates, passenger names, and cancellation deadlines match her itinerary.
  - Ask natural-language questions about her own cancellation policies and get exact source citations rather than guesses.
- **Frustrations:**
  - Accidentally booking an evening activity that overlaps with hotel check-in or lacks realistic airport transfer buffer time.
  - AI tools that hallucinate refund policies or invent prices that do not match the supplier quote.
- **Primary Journeys:** `Journey A` (Discovery & Booking), `Journey B` (Document Upload & Conflict Check), `Journey C` (RAG Policy Q&A).

## Persona 2: Nimal Jayasinghe — Group Trip Organiser (`ORGANISER`)
- **Age / Profile:** 34, Project Coordinator organising a 4-person regional trip with a strict shared budget cap.
- **Technical Comfort:** Moderate.
- **Goals:**
  - Generate Budget, Balanced, and Experience itinerary options within a target currency budget.
  - Compare supplier quotes and prepare a polite counter-offer draft when a group transfer quote exceeds budget.
  - Keep a clear version history so group members can see what changed and who approved each booking.
- **Frustrations:**
  - Hidden currency conversion differences across flight, hotel, and car-hire quotes.
  - Any automated system sending messages or committing reservations before he reviews and approves the exact numbers.
- **Primary Journeys:** `Journey A`, `Journey D` (Quote Comparison & Negotiation Drafting), `Journey E` (Disruption Replanning).

## Persona 3: Tharushi Silva — Document Review & Support Specialist (`REVIEWER` / `SUPPORT_ADMIN`)
- **Age / Profile:** 29, Travel Operations & Customer Support Reviewer.
- **Technical Comfort:** Moderate-High; processes high volumes of exception queues daily.
- **Goals:**
  - Inspect low-confidence OCR extractions side by side with highlighted bounding boxes on the original voucher image.
  - Resolve date, duplicate-reference, or currency collisions safely without overwriting historical audit records.
  - Assist travellers whose flight delay invalidates downstream hotel or transfer bookings.
- **Frustrations:**
  - Black-box AI updates that silently overwrite canonical database rows without showing confidence scores or audit reasons.
- **Accessibility Needs:** High-contrast diff badges, logical tab order across split-screen review panes, and clear keyboard focus rings.
- **Primary Journeys:** `Journey B` (HITL Review Queue), `Journey E` (Disruption & Replanning).

## Persona 4: Ruwan Fernando — Supplier & Integration Administrator (`SUPPLIER_ADMIN`)
- **Age / Profile:** 38, Travel Connectivity & API Operations Lead.
- **Technical Comfort:** High.
- **Goals:**
  - Verify that supplier adapters isolate external schemas, enforce idempotency keys on retries, and clearly distinguish `LOCAL_DRAFT` from `SUPPLIER_CONFIRMED` states.
  - Monitor simulator/sandbox latency and error rates from one operational console.
- **Frustrations:**
  - Duplicate reservation requests caused by network timeouts or supplier API changes leaking into core domain models.
- **Primary Journeys:** Operational Adapter Management (`M04`, `M13`).

## Persona 5: Dilini Wickramasinghe — Platform & ML Operations Engineer (`SYSTEM_ADMIN`)
- **Age / Profile:** 31, Platform & MLOps Engineer responsible for system reliability and model governance.
- **Technical Comfort:** Expert (Docker, PostgreSQL, Jenkins, MLflow, DVC, BentoML).
- **Goals:**
  - Reproduce transport demand forecasting pipelines deterministically (`dvc repro`) and promote models only after untouched holdout verification.
  - Monitor data/prediction drift (Evidently AI), queue backlogs, and redacted correlation traces across services.
- **Frustrations:**
  - Unmonitored model degradation, leaked secrets in workflow exports, or heavy ML jobs blocking interactive user APIs.
- **Primary Journeys:** MLOps Lifecycle & Operational Health Governance (`M09`, `M13`, `M14`).
'@ | Set-Content -Path "docs\01-initiation\personas.md" -Encoding utf8