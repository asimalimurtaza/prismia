# Prismia Backend

> AI-powered recruitment and talent intelligence backend built around agentic workflows.

Prismia is an AI-powered backend designed to support modern recruitment workflows through **AI agents, resume intelligence, candidate evaluation, job matching, and automated interview workflows**.

The system combines a Python backend with **FastAPI, MongoDB, LangChain, LangGraph, semantic embeddings, and LLM-powered workflows** to create an extensible foundation for AI-assisted recruitment.

---

## Overview

Traditional recruitment workflows require recruiters to manually review resumes, compare candidates against job requirements, perform screening, and coordinate interviews.

Prismia explores how these workflows can be augmented with intelligent AI systems.

The backend provides services for:

* Candidate management
* Job management
* Resume processing
* Resume intelligence
* Candidate-job matching
* AI-assisted screening
* Interview workflows
* Authentication
* AI agent orchestration
* Semantic similarity and embeddings

The goal is to move beyond a simple chatbot and build **structured AI workflows that can perform meaningful tasks within an application domain**.

---

## Key Features

### Candidate Management

Prismia provides backend functionality for managing candidate information and recruitment data.

Candidate workflows can include:

* Candidate profiles
* Resume information
* Skills
* Experience
* Education
* Application information
* Candidate evaluation

---

### Job Management

Recruitment teams can manage job opportunities and their requirements.

Job information can be used by the AI layer to evaluate candidate suitability.

Relevant information includes:

* Job descriptions
* Required skills
* Experience requirements
* Qualifications
* Job metadata

---

### Resume Intelligence

Prismia processes candidate resumes and extracts useful information that can be used throughout the recruitment workflow.

The AI layer can help identify:

* Skills
* Experience
* Education
* Relevant qualifications
* Candidate strengths
* Potential matches against job requirements

---

### Candidate Matching

Prismia uses semantic representations and AI-assisted analysis to compare candidates against job requirements.

Instead of relying exclusively on keyword matching, the system can use semantic similarity to identify relationships between:

```text
Candidate
    │
    ├── Skills
    ├── Experience
    ├── Education
    └── Resume Content
            │
            ▼
      Semantic Representation
            │
            ▼
        Job Requirements
            │
            ▼
      Candidate Matching
```

This provides a foundation for more intelligent candidate ranking and recommendation workflows.

---

## AI Agent Architecture

One of the core goals of Prismia is to explore **agentic AI architecture** rather than treating an LLM as a simple request/response API.

The system uses **LangGraph** to model AI workflows as structured graphs.

A simplified conceptual workflow:

```text
                    User Request
                         │
                         ▼
                ┌─────────────────┐
                │ Request / Intent│
                │    Processing   │
                └────────┬────────┘
                         │
                         ▼
                ┌─────────────────┐
                │ Agent Workflow  │
                │   / LangGraph   │
                └────────┬────────┘
                         │
              ┌──────────┼──────────┐
              │          │          │
              ▼          ▼          ▼
          Candidate     Resume      Job
          Analysis    Analysis   Analysis
              │          │          │
              └──────────┼──────────┘
                         │
                         ▼
                ┌─────────────────┐
                │ Matching /      │
                │ Decision Logic   │
                └────────┬────────┘
                         │
                         ▼
                ┌─────────────────┐
                │ Structured      │
                │ AI Response     │
                └─────────────────┘
```

LangGraph provides the workflow layer required to represent stateful, multi-step AI processes.

This architecture can be extended with additional agents, tools, validation steps, and domain-specific workflows.

---

## Why LangGraph?

LLM applications can become difficult to maintain when complex logic is implemented as a collection of independent prompts.

Prismia uses LangGraph to provide a more structured approach to AI workflows.

This allows the system to model:

* Multiple processing steps
* Stateful workflows
* Conditional routing
* Agent interactions
* Tool execution
* Structured outputs
* Workflow-level control

This makes the AI layer easier to reason about and extend as functionality grows.

---

## AI Stack

### LangGraph

Used to orchestrate structured AI workflows and agentic processes.

### LangChain

Used for LLM integration, prompts, tools, embeddings, and AI application components.

### Large Language Models

LLMs are used for tasks such as:

* Resume analysis
* Candidate evaluation
* Job understanding
* Recruitment assistance
* Natural-language interaction

### Embeddings

Semantic embeddings are used to represent text in vector space and support similarity-based workflows.

### Sentence Transformers

Used for generating semantic representations for text-based matching and analysis.

---

## Backend Architecture

Prismia uses a Python-based backend architecture.

```text
                       Client
                         │
                         ▼
                  ┌─────────────┐
                  │   FastAPI   │
                  │     API     │
                  └──────┬──────┘
                         │
             ┌───────────┼───────────┐
             │           │           │
             ▼           ▼           ▼
        Authentication  Services   AI Layer
                                      │
                              ┌───────┴───────┐
                              │               │
                              ▼               ▼
                         LangChain       LangGraph
                              │               │
                              └───────┬───────┘
                                      │
                                      ▼
                              LLM / Embeddings
                                      │
                                      ▼
                              ┌──────────────┐
                              │   MongoDB    │
                              └──────────────┘
```

The architecture separates API concerns from domain services and AI orchestration, allowing the system to evolve without tightly coupling the entire application to a single AI workflow.

---

## Technology Stack

### Backend

* Python
* FastAPI
* Pydantic
* REST APIs

### AI / LLM

* LangChain
* LangGraph
* Large Language Models
* Prompt engineering
* Structured AI workflows

### Machine Learning

* Sentence Transformers
* Semantic embeddings
* Scikit-learn
* NumPy
* Pandas

### Database

* MongoDB

### Authentication & Integrations

* JWT-based authentication
* Google APIs
* External service integrations

### Development

* Python virtual environments
* Git
* REST API tooling

---

## Project Structure

A simplified view of the backend architecture:

```text
prismia-backend/
│
├── app/
│   ├── api/
│   │   ├── routes/
│   │   └── dependencies/
│   │
│   ├── agents/
│   │   ├── graphs/
│   │   ├── nodes/
│   │   └── tools/
│   │
│   ├── services/
│   │
│   ├── models/
│   │
│   ├── schemas/
│   │
│   ├── core/
│   │
│   └── main.py
│
├── tests/
│
├── requirements.txt
├── .env.example
└── README.md
```

The exact structure may evolve as additional agents and recruitment workflows are introduced.

---

## Example AI Workflow

A simplified candidate evaluation workflow can be represented as:

```text
Resume
  │
  ▼
Resume Processing
  │
  ▼
Information Extraction
  │
  ├── Skills
  ├── Experience
  ├── Education
  └── Qualifications
  │
  ▼
Semantic Representation
  │
  ▼
Job Requirement Analysis
  │
  ▼
Candidate / Job Matching
  │
  ▼
AI Evaluation
  │
  ▼
Structured Result
```

This workflow can be expanded with additional validation, ranking, recommendation, and human-review steps.

---

## API

The backend exposes REST APIs through FastAPI.

The API layer is responsible for:

* Authentication
* Candidate operations
* Job operations
* Resume processing
* AI operations
* Interview workflows
* Application data

FastAPI also provides automatic API documentation.

When running locally, interactive API documentation is available through:

```text
http://localhost:8000/docs
```

---

## Getting Started

### Prerequisites

Install:

* Python 3.10+
* MongoDB
* Git

### Clone

```bash
git clone https://github.com/AsimAliMurtaza/prismia-backend.git

cd prismia-backend
```

### Create a virtual environment

Windows:

```bash
python -m venv venv

venv\Scripts\activate
```

macOS / Linux:

```bash
python3 -m venv venv

source venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Configure environment variables

Create a `.env` file based on the provided environment configuration.

Example:

```env
MONGODB_URI=mongodb://localhost:27017/prismia

JWT_SECRET=your-secret

# AI provider configuration
# Add required model/API credentials here.

# Google API configuration where required.
```

Never commit production credentials or API keys.

### Start the server

```bash
uvicorn app.main:app --reload
```

The API should then be available at:

```text
http://localhost:8000
```

Interactive API documentation:

```text
http://localhost:8000/docs
```

---

## Engineering Principles

Prismia is being developed around several principles.

### Structured AI

AI functionality should be represented as explicit workflows rather than a collection of disconnected prompts.

### Separation of Concerns

API endpoints, domain services, database access, and AI orchestration should remain independently maintainable.

### Extensible Agent Architecture

New agents, tools, and workflows should be possible without redesigning the entire backend.

### Human-in-the-Loop

AI-generated decisions should be treated as assistance rather than unquestionable authority, particularly in recruitment-related workflows.

### Structured Outputs

AI responses should be converted into predictable structures whenever possible so downstream application logic can consume them reliably.

---

## Future Improvements

Potential areas for continued development include:

* Multi-agent recruitment workflows
* Advanced candidate ranking
* Improved semantic search
* Retrieval-Augmented Generation
* Agent tool calling
* Human-in-the-loop review
* Interview intelligence
* Candidate recommendations
* Recruitment analytics
* AI workflow observability
* Evaluation frameworks for AI outputs
* Background job processing
* Improved test coverage
* Production deployment

---

## Project Status

**Active Development**

Prismia is an evolving AI engineering project focused on exploring practical applications of agentic AI within recruitment workflows.

The architecture and AI workflows will continue to evolve as new capabilities are introduced.

---

## Author

**Asim Ali Murtaza**

Software Engineer focused on AI engineering and full-stack development.

# Team

**Rida Mushtaq**
**Rafiya Rehan**
**Ayesha Shafqat**

* GitHub: https://github.com/AsimAliMurtaza
* LinkedIn: https://www.linkedin.com/in/asimalimurtaza/
* Portfolio: https://asimalimurtaza.lovable.app/
* Homepage: https://bitcloudstudios.com

---

## License

This project is currently under active development. Licensing and contribution guidelines may be added as the project matures.
