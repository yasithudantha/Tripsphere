@'
# TripSphere — SWOT Analysis

- **Document Version:** 1.0
- **Date:** December 2026
- **Related Documents:** `charter.md`, `business-case.md`, `feasibility-study.md`

## 1. SWOT Matrix

### Strengths (Internal Enablers)
1. **Deterministic Guardrails Around Probabilistic AI:** Currency math, timezone conversions, transfer-buffer rules, RBAC, and collision detection execute in deterministic Python/SQL modules rather than LLM prompts.
2. **Strict Human-in-the-Loop (HITL) Governance:** Payload-hash-bound approval interrupts ensure AI never silently mutates canonical bookings or sends external messages.
3. **Single Source of Truth Architecture:** PostgreSQL 16 + PostGIS serves as the authoritative transactional store (`ADR-002`), eliminating split-brain state across Qdrant and Firestore Emulator projections.
4. **Zero-Cost, Local-First Reproducibility:** Entire stack runs offline/locally via Docker Compose profiles (`core`, `ml`, `ai`, `ops`) with zero paid API or cloud dependencies.
5. **End-to-End Engineering Breadth:** Combines full-stack web engineering, CV/OCR, classical & deep learning forecasting, grounded RAG, stateful LangGraph agents, and CI/CD + MLOps in one cohesive domain.

### Weaknesses (Internal Constraints)
1. **Simulated / Sandbox Inventory Only:** Without commercial GDS contracts, flight/hotel availability relies on deterministic simulators and optional free developer sandboxes rather than live global inventory.
2. **Local Hardware Compute Ceiling:** Running PostgreSQL, Redis, Qdrant, Ollama LLM, PyTorch training, and Jenkins simultaneously on a 16 GB RAM workstation requires disciplined Docker Compose profile management and compact quantized models.
3. **Proxy Forecasting Datasets:** Transport demand models train on public proxy datasets (`UCI Bike Sharing` and `NYC TLC`) rather than proprietary multi-city TripSphere booking telemetry, requiring explicit domain-transfer disclaimers in the Model Card.

### Opportunities (External & Architectural Upside)
1. **Swappable `SupplierAdapter` Contract:** Clean interface isolation allows future integration with live commercial NDC/GDS aggregators without rewriting itinerary, wallet, or UI layers.
2. **Audit-Ready Enterprise AI Pattern:** Evidence-linked bounding-box extraction, ACL-filtered hybrid RAG, and immutable `ReviewDecision` logs align directly with modern regulated-industry AI governance standards.
3. **Cloud-Ready Reference Blueprint:** Containerized services, stateless workers, and AWS architectural mappings (`EC2`, `RDS`, `S3`, `ECS`, `SQS`) enable smooth cloud deployment whenever funding is available.

### Threats (External & Operational Risks)
1. **Prompt Injection & Cross-Tenant Data Leakage:** Malicious text hidden inside uploaded vouchers or careless vector filtering could attempt to override agent instructions or expose another traveller's chunks.
2. **Archived / Fair-Code Dependency Pitfalls:** Using unmaintained libraries (e.g., archived Microsoft AutoGen) or violating fair-code terms (`n8n` Sustainable Use License) would introduce security or licensing vulnerabilities.
3. **Scope Creep Across 18 Sprints:** Attempting to build all 14 modules simultaneously could delay a working core travel product.

## 2. Strategic Action Summary
- **Leverage Strengths to Counter Threats:** Enforce server-derived Qdrant ACL pre-filters, untrusted-data delimiters, Promptfoo red-team tests, isolated AutoGen lab boundaries (`ADR-011`), and strict `n8n` internal-only operation.
- **Mitigate Weaknesses via Phased Releases:** Lock in a complete Core Travel MVP by `Release R2` (`Sprint S07`) before activating heavy `ml` and `ai` Docker Compose profiles.
'@ | Set-Content -Path "docs\01-initiation\swot-analysis.md" -Encoding utf8