@'
# TripSphere — Physical PostgreSQL + PostGIS ERD & Schema Specification

- **Document Version:** 1.0
- **Date:** December 2026
- **Database Engine:** PostgreSQL 16 + `postgis` + `pgvector` + `pgcrypto`
- **Authoritative Rule:** Sole System of Record (`ADR-002`); all monetary amounts use `DECIMAL(12,2)` with ISO-4217 codes; all timestamps use `TIMESTAMPTZ` (UTC) paired with IANA timezone identifiers (`NFR-06`).

---

## 1. Entity-Relationship Diagram (Core Domains `M01`–`M11`)

```mermaid
erDiagram
    USER_ACCOUNT ||--o{ USER_ROLE : has
    ROLE ||--o{ USER_ROLE : assigned_to
    USER_ACCOUNT ||--|| TRAVELLER_PROFILE : owns
    USER_ACCOUNT ||--o{ TRAVEL_PREFERENCE : sets
    USER_ACCOUNT ||--o{ AUDIT_EVENT : triggers

    USER_ACCOUNT ||--o{ TRIP : owns
    TRIP ||--o{ TRIP_MEMBER : includes
    USER_ACCOUNT ||--o{ TRIP_MEMBER : participates

    DESTINATION ||--o{ POI : contains
    DESTINATION ||--o{ WEATHER_SNAPSHOT : has
    DESTINATION ||--o{ ITINERARY_ITEM : locates

    SUPPLIER ||--o{ OFFER : provides
    SUPPLIER ||--o{ RESERVATION : fulfills

    TRIP ||--o{ ITINERARY_VERSION : versions
    ITINERARY_VERSION ||--o{ ITINERARY_ITEM : schedules
    OFFER ||--o{ ITINERARY_ITEM : links_to

    TRIP ||--o{ RESERVATION : books
    OFFER ||--o{ RESERVATION : converts_from
    RESERVATION ||--o{ RESERVATION_EVENT : logs
    RESERVATION ||--o{ PAYMENT_INTENT : simulates

    TRIP ||--o{ TRAVEL_DOCUMENT : stores
    TRAVEL_DOCUMENT ||--o{ EXTRACTION_RUN : analyzed_by
    EXTRACTION_RUN ||--o{ EXTRACTED_FIELD : produces
    TRAVEL_DOCUMENT ||--o{ DOCUMENT_CONFLICT : raises
    EXTRACTION_RUN ||--o{ REVIEW_DECISION : decided_via

    TRIP ||--o{ AGENT_WORKFLOW : runs
    AGENT_WORKFLOW ||--o{ APPROVAL_EVENT : gates
    TRIP ||--o{ QUOTE_REQUEST : requests
    QUOTE_REQUEST ||--o{ QUOTE_OFFER : receives
    QUOTE_OFFER ||--o{ NEGOTIATION_MESSAGE : negotiates