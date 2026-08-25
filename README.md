# Prismia Enterprise Multi-Agent Recruitment Framework

> **AI-Powered Multi-Agent Recruitment & Talent Intelligence Backend Engine**

Prismia is an enterprise-grade, frontend-agnostic **Multi-Agent AI Recruitment System Framework** built with **FastAPI, LangChain, LangGraph, SentenceTransformers, MongoDB, and PostgreSQL**. 

It serves as a backend framework for recruiting platforms, ATS integrations, AI chatbots, and automated hiring pipelines.

---

## Technical Architecture Blueprint

```text
                               ┌──────────────────────────────────────────┐
                               │   Frontend / External ATS / Web Client   │
                               └─────────────────────┬────────────────────┘
                                                     │ REST / SSE Streaming / Webhooks
                                                     ▼
       ┌───────────────────────────────────────────────────────────────────────────────────────┐
       │                              API Gateway & Auth Layer                                 │
       │                       (FastAPI v2.0, Pydantic V2 Schemas)                             │
       └─────────────────────────────────────┬─────────────────────────────────────────────────┘
                                             │
                                             ▼
       ┌───────────────────────────────────────────────────────────────────────────────────────┐
       │                         Multi-Agent Orchestration Supervisor                          │
       │                               (LangGraph State Machine)                               │
       └───────┬─────────────────┬──────────────────┬──────────────────┬─────────────────┬─────┘
               │                 │                  │                  │                 │
               ▼                 ▼                  ▼                  ▼                 ▼
       ┌───────────────┐ ┌───────────────┐  ┌───────────────┐  ┌───────────────┐ ┌───────────────┐
       │ Resume        │ │ Sourcing &    │  │ Interview     │  │ Evaluation &  │ │ Onboarding    │
       │ Intelligence  │ │ Outreach      │  │ Logistics     │  │ Scorecard     │ │ Agent         │
       │ Agent         │ │ Agent         │  │ Agent         │  │ Agent         │ │               │
       └───────┬───────┘ └───────┬───────┘  └───────┬───────┘  └───────┬───────┘ └───────┬───────┘
               │                 │                  │                  │                 │
               └─────────────────┴─────────┬────────┴──────────────────┴─────────────────┘
                                           │
                                           ▼
       ┌───────────────────────────────────────────────────────────────────────────────────────┐
       │                         Pluggable Tool & Provider Layer                               │
       │   - Parsers: PDF, DOCX, CSV                                                           │
       │   - Vector Embeddings: SentenceTransformers (all-MiniLM-L6-v2)                        │
       │   - Email & Calendar Adapters: SMTP / Google / Outlook / Mock                          │
       │   - ATS Adapters: Greenhouse / Lever / Native PG                                      │
       └───────────────────────────────────┬───────────────────────────────────────────────────┘
                                           │
                                           ▼
       ┌───────────────────────────────────────────────────────────────────────────────────────┐
       │                        Dual Database Persistence Architecture                         │
       │  ┌─────────────────────────────────────────┐  ┌────────────────────────────────────┐  │
       │  │        PostgreSQL (Structured)          │  │        MongoDB (Unstructured)      │  │
       │  │  - Candidates, Applications, Jobs       │  │  - Raw Resume JSONs & Documents    │  │
       │  │  - Interviews, Users, Audit Logs        │  │  - Resume Vector Chunks & Embeddings│  │
       │  │  - Workflow Checkpointing State        │  │  - Unstructured Feedback Notes     │  │
       │  └─────────────────────────────────────────┘  └────────────────────────────────────┘  │
       └───────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Key Features

### 1. Dual Database Engine (PostgreSQL + MongoDB)
- **PostgreSQL**: Manages structured relational data (`Candidates`, `Jobs`, `Applications`, `Interviews`, `Users`) with dialect-agnostic models supporting both SQLite (local dev) and PostgreSQL (production).
- **MongoDB**: Document database storing raw resume uploads, multi-page text extractions, and `SentenceTransformers` vector embedding chunks.

### 2. Multi-Agent Team (Supervisor Architecture)
- **Supervisor Orchestrator** ([`app/agents/supervisor.py`](file:///c:/Users/Asim/Desktop/prismia/app/agents/supervisor.py)): Analyzes recruiter intent and dynamically routes requests to worker sub-agents.
- **Resume Screening Agent** ([`app/agents/resume_screening.py`](file:///c:/Users/Asim/Desktop/prismia/app/agents/resume_screening.py)): Performs vector similarity scoring, skill matching, and candidate ranking.
- **Interview Scheduling Agent** ([`app/agents/interview_scheduling.py`](file:///c:/Users/Asim/Desktop/prismia/app/agents/interview_scheduling.py)): Checks interviewer availability slots and books interview records.
- **Outreach Agent** ([`app/agents/outreach.py`](file:///c:/Users/Asim/Desktop/prismia/app/agents/outreach.py)): Drafts candidate outreach, status updates, and formal offer letters.
- **Evaluation Agent** ([`app/agents/evaluation.py`](file:///c:/Users/Asim/Desktop/prismia/app/agents/evaluation.py)): Collects interview ratings, computes scorecards, and makes hiring recommendations.

### 3. Dual Execution Modes
- **Mode 1: Automated Background Pipeline (Zero Human Prompts)**: Worker process ([`app/workers/automated_pipeline_worker.py`](file:///c:/Users/Asim/Desktop/prismia/app/workers/automated_pipeline_worker.py)) ingests resumes automatically from Gmail/Google Forms, extracts text, indexes embeddings, and sends status emails in the background.
- **Mode 2: Interactive Co-Pilot Agent**: Recruiters interact via natural language chat ([`POST /api/v1/agents/orchestrate`](file:///c:/Users/Asim/Desktop/prismia/app/api/v1/endpoints/agents.py)) or Server-Sent Events (SSE) streaming.

---

## Clean Architecture Directory Layout

```text
prismia/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── endpoints/
│   │       │   ├── agents.py       # Orchestrator & SSE streaming
│   │       │   ├── candidates.py   # Candidate upload & management
│   │       │   ├── jobs.py         # Job requisitions & JDs
│   │       │   └── interviews.py   # Interview logistics & feedback
│   │       └── router.py           # Master API v1 router
│   ├── core/
│   │   ├── config.py               # Dotenv settings & BaseSettings configuration
│   │   ├── database/
│   │   │   ├── mongo.py            # MongoDB vector/document store connection
│   │   │   └── postgres.py         # PostgreSQL / SQLite connection & session
│   │   └── utils/
│   │       ├── file_parser.py      # PDF, DOCX, CSV ingestion utilities
│   │       ├── csv_parser.py       # Candidate CSV header validation
│   │       ├── embeddings.py       # SentenceTransformers embedding generator
│   │       └── similarity.py       # Vector cosine similarity utility
│   ├── models/
│   │   ├── db_models.py            # Dialect-agnostic SQLAlchemy models
│   │   └── schemas.py              # Pydantic API Request/Response schemas
│   ├── agents/
│   │   ├── base_agent.py           # BaseAgentGraph state machine
│   │   ├── supervisor.py           # Orchestrator Supervisor Agent
│   │   ├── resume_screening.py     # Resume Screening Sub-Agent
│   │   ├── interview_scheduling.py # Interview Scheduling Sub-Agent
│   │   ├── outreach.py             # Candidate Outreach Sub-Agent
│   │   └── evaluation.py           # Candidate Evaluation Sub-Agent
│   ├── services/
│   │   └── interview_service.py    # Core interview scheduling logic
│   ├── tools/
│   │   ├── providers/
│   │   │   ├── email_provider.py   # Email provider adapter (SMTP / Mock)
│   │   │   ├── calendar_provider.py# Calendar provider adapter (Google / Outlook / Mock)
│   │   │   └── ats_provider.py     # ATS data access adapter
│   │   ├── ingestion_tools.py      # Gmail & Google Forms ingestion tools
│   │   └── recruitment_tools.py    # LangChain recruitment tools
│   └── workers/
│       └── automated_pipeline_worker.py # Background automated ingestion worker
├── scripts/
│   └── test_agents.py              # CLI interactive agent runner
├── main.py                         # FastAPI App Entrypoint
├── requirements.txt                # System dependencies
└── .env                            # Environment configuration
```

---

## Setup & Installation Guide

### Prerequisites
- **Python**: 3.10+ (Recommended Python 3.12)
- **Database**: MongoDB (Local or MongoDB Atlas) and PostgreSQL (or built-in SQLite fallback)

### Step 1: Clone & Create Virtual Environment
```bash
git clone https://github.com/AsimAliMurtaza/prismia.git
cd prismia

# Create virtual environment
python -m venv venv

# Activate virtual environment (Windows)
.\venv\Scripts\activate

# Activate virtual environment (Linux/Mac)
source venv/bin/activate
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Configure Environment Variables
Create a `.env` file in the root directory (copied from `.env.example`):
```env
# AI Models
GROQ_API_KEY=your_groq_api_key_here
MODEL=llama-3.3-70b-versatile
MINI_MODEL=llama-3.1-8b-instant
EMBEDDING_MODEL=all-MiniLM-L6-v2

# Databases
POSTGRES_DATABASE_URL=sqlite:///./prismia.db
MONGO_URI=mongodb://localhost:27017/prismia

# Mail Server Config (Optional for Production SMTP)
SMTP_EMAIL=
SMTP_PASSWORD=

# Dev Settings
DEV_MODE=true
```

---

## Running the Application

### 1. Run FastAPI Live Server
```bash
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```
- **Interactive OpenAPI Documentation**: Open `http://127.0.0.1:8000/docs` in your browser.
- **Root Health Check**: Open `http://127.0.0.1:8000/`.

### 2. Run Interactive CLI Agent Tester
To test the multi-agent orchestration directly from your terminal:
```bash
python scripts/test_agents.py
```

### 3. Run Background Automated Pipeline Worker
To run the automated pipeline worker (polls Gmail & Google Forms and processes applications without human interaction):
```bash
python app/workers/automated_pipeline_worker.py
```

---

## API Documentation & Integration

### 1. Multi-Agent Orchestration REST API
`POST /api/v1/agents/orchestrate`

**Request Payload:**
```json
{
  "session_id": "session_101",
  "message": "Screen candidate resumes for Senior Python Engineer role"
}
```

**Response Payload:**
```json
{
  "session_id": "session_101",
  "target_agent": "resume_screening",
  "response": "Top candidates matching Senior Python Engineer: ...",
  "status": "success"
}
```

### 2. Real-time Agent Output SSE Stream
`POST /api/v1/agents/stream`

**Frontend SSE Connection Example:**
```javascript
const response = await fetch("http://localhost:8000/api/v1/agents/stream", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    session_id: "session_101",
    message: "Screen candidates for Python role"
  })
});
```

### 3. Bulk Candidate CSV Upload
`POST /api/v1/candidates/upload`

```bash
curl -F "file=@candidates.csv" http://127.0.0.1:8000/api/v1/candidates/upload
```

---

## License & Contribution
Built as an open framework for AI recruitment automation. Contributions and PRs are welcome!
