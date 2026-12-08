@'
# TripSphere — Licenses and Attribution Register

- **Document Version:** 1.0
- **Date:** December 2026
- **Compliance Requirement:** `NFR-20` (Zero unauthorized datasets, unattributed maps/weather, or non-compliant dependencies)

## 1. Public Datasets and Geographic / Weather Sources

| Source Name | License / Terms | Mandatory Attribution & Usage Conditions |
| :--- | :--- | :--- |
| **UCI Bike Sharing Dataset** | Creative Commons Attribution 4.0 International (**CC BY 4.0**) | Citation required: *Fanaee-T, Hadi, and Gama, Joao, "Event labeling combining ensemble detectors and background knowledge", Progress in Artificial Intelligence (2013): pp. 1–15, Springer Berlin Heidelberg.* Used for pipeline validation and baseline benchmarking. |
| **NYC TLC Trip Record Data** | Public Open Data (NYC Taxi and Limousine Commission) | Retained attribution to **NYC Taxi & Limousine Commission (TLC)**. Raw Parquet files are excluded from Git (`.gitignore`); only deterministic download manifests and scripts are committed. |
| **OpenStreetMap (OSM)** | Open Database License (**ODbL 1.0**) | Mandatory visible UI and API attribution: **`© OpenStreetMap contributors`**. Uses static/bounded regional extracts; bulk scraping against public Overpass endpoints is prohibited. |
| **Open-Meteo Weather & Climate API** | Creative Commons Attribution 4.0 International (**CC BY 4.0**) | Used strictly under **non-commercial educational** terms with local caching, retrieval timestamps, attribution to **Open-Meteo.com**, and non-guaranteed forecast disclaimers. |
| **Synthetic Travel Documents** | Project-Original Synthetic Fixtures (CC0 / MIT) | 100% fabricated traveller names, booking references, QR/barcodes, and vouchers generated programmatically (`ml/synthetic/`). Zero real personal data or biometric images. |

## 2. Core Software Frameworks & Infrastructure Licenses

| Component / Stack | License | Usage Scope in TripSphere |
| :--- | :--- | :--- |
| **Python 3.11 & Core Scientific Stack** (`NumPy`, `Pandas`, `PyArrow`, `SciPy`, `Scikit-learn`) | PSF / BSD-3-Clause | Data engineering, feature pipelines, and classical ML evaluation. |
| **Django 5 & Django REST Framework** | BSD-3-Clause | Core backend modular monolith, RBAC, REST APIs, and transactional business rules. |
| **PostgreSQL 16 + PostGIS + pgvector** | PostgreSQL License / GPL-2.0 (PostGIS) | Single authoritative System of Record (`ADR-002`), geospatial queries, and comparison vector lab. |
| **React 18 + Vite + TypeScript** | MIT | Single-page frontend workspace (`apps/web`). |
| **Redis & Celery** | BSD-3-Clause | Local message broker, Django Channels WebSocket layer, and asynchronous background workers. |
| **PyTorch, TorchVision & Hugging Face Transformers / PEFT** | BSD-3-Clause / Apache-2.0 | Tabular ANN, Sequence RNN/LSTM/GRU, 8-class document CNN, and LoRA/Transformer extraction. |
| **XGBoost** | Apache-2.0 | Classical gradient-boosted baseline for hourly zone transport demand forecasting. |
| **OpenCV (`opencv-python-headless`) & Tesseract OCR** | Apache-2.0 | Document image preprocessing (deskew, denoise, threshold) and bounding-box OCR extraction. |
| **Qdrant & LangChain / LangGraph** | Apache-2.0 / MIT | Local ACL-filtered vector database (`ADR-003`) and stateful PostgreSQL-checkpointed agent orchestration (`ADR-004`). |
| **MLflow, DVC, BentoML & Evidently AI** | Apache-2.0 | Experiment tracking, Model Registry, reproducible data/model pipelines, isolated serving, and drift monitoring. |
| **Jenkins, Playwright, Locust & OWASP ZAP** | MIT / Apache-2.0 | Local CI/CD automation, E2E/accessibility verification, load benchmarking, and security scanning. |

## 3. Fair-Code, Local Model & Archived Library Governance

| Asset | License / Status | Mandatory Governance Boundary |
| :--- | :--- | :--- |
| **n8n Community Edition** | **Sustainable Use License (SUL)** (Fair-Code) | Permitted strictly for TripSphere's **internal back-office operational automations** (`ADR-005`). TripSphere does **not** expose an embedded workflow builder or resell n8n to external end-users. |
| **Local Open-Weight LLMs & Embeddings** (via Ollama / Hugging Face, e.g., `Qwen2.5`, `Llama-3.2`, `BAAI/bge-small-en-v1.5`) | Apache-2.0 / MIT / Community Open Weights | Executed locally via Ollama / Sentence-Transformers with zero paid inference APIs; specific model tags and weights licenses are recorded in Model Cards and `rag-source-index-register.md`. |
| **Microsoft AutoGen** | MIT (**Archived / Unmaintained upstream**) | **Excluded from all production runtime dependencies (`ADR-011`).** Used strictly inside an isolated comparison lab (`ml/labs/autogen_comparison/`) to document architectural and maintenance trade-offs against LangGraph. |
'@ | Set-Content -Path "LICENSES_AND_ATTRIBUTION.md" -Encoding utf8