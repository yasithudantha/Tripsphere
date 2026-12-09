@'
# TripSphere — REST & WebSocket API Contract Specification

- **Document Version:** 1.0
- **Date:** December 2026
- **Base URL:** `/api/v1` (JSON over HTTPS/HTTP) & `/ws/trips/{trip_id}/` (Django Channels WebSocket)
- **Machine-Readable Schema:** `docs/05-api/openapi-v1.yaml`
- **Related Documents:** `srs.md`, `database-schema-erd.md`, `data-dictionary.md`, `ADR-007`

---

## 1. Global HTTP Conventions & Security Headers

### 1.1 Standard Request Headers
| Header | Required | Format / Rule | Purpose |
| :--- | :---: | :--- | :--- |
| `Authorization` | Protected routes | `Bearer <jwt_token>` (or HttpOnly session + `X-CSRFToken`) | Authenticates caller and resolves 7-role RBAC principal (`FR-001`, `FR-002`). |
| `X-Correlation-ID` | Optional (Auto-generated if absent) | UUIDv4 (`e.g., 550e8400-e29b-41d4-a716-446655440000`) | Propagated across Django, Celery workers, RAG/Agent services, and `n8n` (`NFR-15`). |
| `Idempotency-Key` | Mandatory on booking/cancel mutations | Client-generated unique string (`<= 128` chars) | Prevents duplicate reservations or cancellations on network retries (`FR-036`). |
| `X-Service-Token` | Internal ops callbacks only | Scoped least-privilege service token | Authenticates internal `n8n` callbacks to `/api/v1/internal/ops/*` (`ADR-005`). |

### 1.2 Standard Error Envelope
Every `4xx` and `5xx` response returns a uniform JSON structure with secrets/PII scrubbed:
```json
{
  "error": {
    "code": "INSUFFICIENT_APPROVAL_HASH",
    "message": "The approval payload hash does not match the current itinerary state.",
    "details": {
      "field": "action_payload_hash"
    },
    "correlation_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
