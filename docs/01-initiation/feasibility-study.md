# TripSphere — Feasibility Study

- **Document Version:** 1.0
- **Date:** December 2026
- **Related Documents:** `charter.md`, `business-case.md`

## 1. Technical Feasibility — FEASIBLE (High Confidence)
- **Architecture Maturity:** Proven modular monolith pattern (Django 5 + DRF + PostgreSQL 16/PostGIS) paired with Redis/Celery workers, Qdrant vector search, and React + Vite + TypeScript frontend.
- **AI/ML & Document Stack:** OpenCV, Tesseract OCR, PyTorch/TorchVision, Hugging Face Transformers/PEFT, XGBoost, and LangGraph are mature, well-documented Python libraries capable of local execution.
- **Mitigated Technical Complexity:**
  - *Database Consistency:* Eliminated split-brain risk by designating PostgreSQL as the sole system of record (`ADR-002`) and treating Firestore Emulator and Qdrant strictly as derived/indexed projections.
  - *LLM Reliability:* Offloaded all currency arithmetic, timezone math, schedule buffer checks, and permission enforcement to deterministic Python/SQL modules rather than LLM prompts.

## 2. Resource & Local Hardware Feasibility — FEASIBLE (With Guardrails)
- **Reference Development Workstation:** Windows 11 laptop equipped with **16 GB RAM**, **512 GB NVMe SSD**, and **NVIDIA RTX 3060 GPU**, supplemented by an **Ubuntu Linux VM (Oracle VirtualBox)** and Docker Compose profiles.
- **Memory & Compute Allocation Strategy:**
  - **Compose Profiles (`core`, `ml`, `ai`, `ops`):** Services are partitioned into modular Docker Compose profiles so developers only run active containers needed for the current sprint, preventing 16 GB RAM exhaustion.
  - **CPU-First / Small-Model Policy (`ADR-006`):** Local LLMs use compact quantized weights (`~3B` parameters via Ollama), CV uses lightweight backbones (`MobileNetV3-Small` / `ResNet18`), and PEFT uses LoRA adapters. Heavy 4-bit `QLoRA` or multimodal vision-language experiments remain optional extensions gated by GPU memory verification.
  - **Dataset Sizing:** NYC TLC Parquet ingestion starts with a 2–3 month slice and columnar PyArrow filtering before scaling, keeping disk and RAM usage well within the 512 GB SSD / 16 GB RAM envelope.

## 3. Economic Feasibility — FEASIBLE (Zero Mandatory Spend)
- **Development & Runtime Cost:** $0.00. No paid API keys, cloud VMs, or proprietary licenses are required.
- **CI/CD & MLOps Cost:** Self-hosted local Jenkins, MLflow, DVC (local remote), BentoML, and Evidently AI eliminate SaaS runner or registry fees.
- **Cloud Architecture Cost:** AWS deployment (`EC2`, `RDS`, `S3`, `ECS`, `SQS`, `CloudWatch`, `IAM`, `VPC`) is documented via architecture diagrams and cost-estimation worksheets without incurring live AWS billing.

## 4. Operational Feasibility — FEASIBLE
- **Reproducibility:** Docker Compose health checks, pinned dependency lockfiles, `.env.example` templates, and Bash automation scripts (`check-env.sh`, `db-backup.sh`, `db-restore.sh`) enable single-command startup and recovery.
- **Human Governance:** Built-in HITL review queues, payload-hash approval tokens, redacted correlation logs, and admin operational consoles ensure operators can inspect, audit, and override automated workflows cleanly.

## 5. Schedule Feasibility — FEASIBLE (18-Sprint Phased Roadmap)
- **Dependency-Driven Phasing:** Structured into 18 incremental sprints across 8 progressive releases (`R0`–`R7`):
  - *Sprints S01–S02 (`R0`):* Governance, Requirements, Architecture, ERD, OpenAPI, Base Docker Stack.
  - *Sprints S03–S07 (`R1–R2`):* Core Travel Management MVP (Identity, Destinations, Simulator Offers, Itineraries, Booking Wallet).
  - *Sprints S08–S10 (`R3`):* Transport Demand Data Pipeline, Classical Baselines, and PyTorch ANN + RNN Ensemble.
  - *Sprints S11–S12 (`R4`):* Synthetic Document Vault, CV/OCR/CNN, Transformers/PEFT Extraction, Collision Engine & HITL UI.
  - *Sprints S13–S15 (`R5`):* Grounded Qdrant RAG, LangGraph Planner/Negotiation Agents, n8n Ops & Admin Console.
  - *Sprints S16–S18 (`R6–R7`):* MLOps (DVC/MLflow/BentoML/Evidently), Jenkins CI/CD, Security/Perf/WCAG/DR Audits, AWS Reference & Final Release.
- **Parallelism Opportunity:** Data engineering and classical ML (`S08–S09`) share no runtime dependency with UI sprints (`S03–S07`) once `S02` completes, providing schedule buffer.

## 6. Legal, Licensing & Compliance Feasibility — FEASIBLE (With Verified Guardrails)
- **Dataset Compliance:**
  - *UCI Bike Sharing:* CC BY 4.0 — compliant with citation to Fanaee-T (2013).
  - *NYC TLC Trip Data:* Public open data — compliant when retaining attribution and storing download scripts/manifests rather than redistributing raw files.
  - *OpenStreetMap:* ODbL 1.0 — compliant by displaying `© OpenStreetMap contributors` attribution and avoiding bulk public Overpass scraping.
  - *Open-Meteo:* CC BY 4.0 — compliant strictly under non-commercial educational usage terms.
- **Tooling Compliance:**
  - *Microsoft AutoGen:* Verified archived and unmaintained; excluded from production runtime (`ADR-011`) and restricted to an isolated comparison lab.
  - *n8n Community Edition:* Licensed under the fair-code **Sustainable Use License (SUL)**; compliant because TripSphere deploys n8n strictly for internal background operations without exposing an embedded workflow builder to end-users.
- **Privacy & Regulatory Avoidance:** Using 100% synthetic identities, fake booking references, and simulated payments avoids GDPR/PCI-DSS real-data liabilities in the educational baseline while practicing privacy-by-design controls.

## 7. Overall Feasibility Verdict
**APPROVED TO PROCEED.** TripSphere is technically, economically, operationally, legally, and schedule-feasible under the defined local-first architectural constraints.