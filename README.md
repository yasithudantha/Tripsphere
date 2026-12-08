
# TripSphere

## 1. Project Overview

TripSphere is an AI-powered travel orchestration and trip-management platform designed to help users plan, organize, and manage their travel experiences in one place.

It aims to combine travel information, intelligent document processing, AI agents, machine learning predictions, and personalized travel planning.

### Project Vision

To build an intelligent travel platform that simplifies travel planning through automation, data-driven recommendations, and AI-powered assistance.

### Main Goals

- Organize and manage complete travel plans.
- Generate personalized travel recommendations.
- Extract information from travel documents using AI.
- Detect conflicts and inconsistencies in travel documents.
- Use AI agents to assist with travel planning.
- Forecast travel demand and destination trends.
- Integrate with external travel suppliers through adapters.

## 2. Technology Stack

The following versions are the initial pinned reference versions.

| Technology | Version |
|---|---|
| Python | 3.11 |
| Node.js | 20 |
| PostgreSQL | 16 |
| Django | To be finalized |
| React | To be finalized |
| Docker | To be finalized |
| LangGraph | To be finalized |
| PyTorch | To be finalized |

Note: Final dependency versions will be recorded in their respective dependency files.

## 3. Project Structure

```text
tripsphere/
│
├── apps/                  # Main frontend and backend applications
├── services/              # Independent AI and backend services
├── ml/                    # Machine learning development
├── workflows/             # Automation and AI agent workflows
├── infra/                 # Infrastructure and DevOps
├── data/                  # Dataset organization
├── uploads/               # Local uploaded files
├── docs/                  # Project documentation
├── tests/                 # Automated testing
├── .github/               # GitHub templates and automation
│
├── .env.example           # Safe environment template
├── .gitignore             # Files excluded from Git
├── .gitattributes         # Git line-ending configuration
├── CONTRIBUTING.md        # Contribution guidelines
└── README.md              # Project introduction
```

## 4. Prerequisites

Before setting up the project, install:

- Git
- Python 3.11
- Node.js 20
- PostgreSQL 16
- Visual Studio Code

Additional tools and services will be introduced during the relevant development sprints.

## 5. Clean Clone Setup

### Step 1: Clone the repository

```bash
git clone <REPOSITORY_URL>
cd tripsphere
```

Replace `<REPOSITORY_URL>` with the actual GitHub repository URL.

### Step 2: Create your local environment file

Windows CMD:

```cmd
copy .env.example .env
```

Linux / macOS / Git Bash:

```bash
cp .env.example .env
```

### Step 3: Configure environment variables

Open `.env` and update the local database credentials and other required settings.

Never commit `.env` or real secrets to GitHub.

### Step 4: Install dependencies

Install application and service dependencies using their respective dependency files when they are introduced during development.

### Step 5: Start development

Follow the setup instructions in the relevant application and service directories.

Note: The initial repository skeleton does not yet contain all application code or dependency files. Complete setup commands will be added as development progresses.

## 6. Environment & Security Rules

- Never commit `.env` files.
- Never commit API keys, passwords, or private credentials.
- Never commit raw or processed production datasets.
- Never commit uploaded user documents.
- Never commit large model weights or checkpoints.
- Keep small, approved synthetic test fixtures and dataset manifests in Git.

## 7. Development Workflow

1. Create a feature branch from `main`.
2. Implement the assigned task.
3. Run relevant tests and quality checks.
4. Commit your changes with meaningful messages.
5. Open a Pull Request.
6. Complete the review process.
7. Merge approved changes into `main`.

Refer to [CONTRIBUTING.md](CONTRIBUTING.md) for development rules.

## 8. Project Status

Currently: Initial repository setup and engineering foundation (Sprint S01).

## 9. License

License: To be determined.
