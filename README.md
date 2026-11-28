# ResearchFlow AI: A Multi-Agent Research Assistant

[![Research Platform](https://img.shields.io/badge/Platform-ResearchFlow%20AI-blue.svg)](https://github.com/)
[![Frontend](https://img.shields.io/badge/Frontend-React%20%2B%20Vite-61dafb.svg)](https://vite.dev/)
[![Backend](https://img.shields.io/badge/Backend-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)
[![Status](https://img.shields.io/badge/Status-Step%201%20MVP%20Initialized-success.svg)](#)

> **Autonomous Multi-Agent Scholarly Investigation Platform**  
> **Project Deadline:** November 25, 2026  
> **Objective:** Build an AI research assistant that accepts a user's research question and coordinates 5 specialized agents to autonomously discover, verify, analyze, and report findings.

---

## 📂 Project Structure

```
ResearchFlow_AI/
├── frontend/                  # React single-page application (Vite)
│   ├── public/                # Static assets
│   ├── src/
│   │   ├── components/        # Modular dashboard components
│   │   │   ├── Header.jsx           # App branding & backend status pill
│   │   │   ├── ResearchInput.jsx    # Topic input & Start Research action
│   │   │   ├── WorkspaceArea.jsx    # Results & pipeline staging area
│   │   │   └── AgentsOverview.jsx   # 5-Agent architecture placeholders
│   │   ├── api.js             # API service for health check & research execution
│   │   ├── config.js          # Frontend environment configuration
│   │   ├── App.jsx            # Main app shell & backend health polling
│   │   ├── App.css            # Dashboard layout & responsive styling
│   │   ├── index.css          # Design system & color tokens
│   │   └── main.jsx           # React DOM root entry
│   ├── index.html             # HTML template
│   ├── package.json           # Frontend dependencies & scripts
│   └── vite.config.js         # Vite configuration
├── backend/                   # Python FastAPI backend service
│   ├── .venv/                 # Virtual environment (local)
│   ├── .env.example           # Example environment template for Groq
│   ├── config.py              # Configuration loader for Groq API keys and models
│   ├── planner_schema.py      # Pydantic schema for ResearchPlan
│   ├── planner_agent.py       # LangGraph Research Planner Agent with ChatGroq
│   ├── main.py                # FastAPI app, endpoints, and CORS config
│   ├── test_step3.py          # Unit & integration test suite (Groq + LangGraph)
│   └── requirements.txt       # Backend dependencies (fastapi, uvicorn, langchain-groq, langgraph)
├── .gitignore                 # Root ignore rules for Git (.env, .venv, node_modules)
└── README.md                  # Project overview and setup instructions
```

---

## 🤖 Planned Multi-Agent Architecture

The system is designed to coordinate five specialized agents in a staged research workflow:

| Stage | Agent Name | Core Responsibilities | Planned Tech Stack |
|:---:|:---|:---|:---|
| **1** | **Research Planner Agent** | Decomposes broad research questions into structured sub-queries, defines methodology, and determines scope boundaries. | LangGraph Orchestrator |
| **2** | **Web Research Agent** | Executes multi-source literature retrieval across scholarly databases and authoritative web sources. | Semantic Scholar API |
| **3** | **Fact-Checking Agent** | Verifies claims against primary sources, flags contradictions, and calculates credibility scores. | Cross-Verification Engine |
| **4** | **Analysis Agent** | Synthesizes qualitative evidence, extracts quantitative metrics, and identifies research trends and open gaps. | Synthesis Core |
| **5** | **Report Generation Agent** | Compiles structured academic reports with executive summaries, formal citations (APA/IEEE), and export layouts. | PDF Generation Engine |

*Note: In this Step 1 MVP, all agent panels serve as interactive UI placeholders while foundational architecture is prepared.*

---

## 🚀 Getting Started

### Prerequisites

- **Node.js**: v18.0.0 or higher ([Download Node.js](https://nodejs.org/))
- **Python**: v3.10, v3.11, or v3.12 ([Download Python](https://www.python.org/))

---

### 1. Backend Setup (FastAPI)

1. Open a terminal and navigate to the `backend/` directory:
   ```bash
   cd backend
   ```

2. Create a Python virtual environment:
   ```bash
   # Windows (PowerShell / Command Prompt)
   python -m venv .venv

   # macOS / Linux
   python3 -m venv .venv
   ```

3. Activate the virtual environment:
   ```bash
   # Windows (PowerShell)
   .\.venv\Scripts\Activate.ps1

   # Windows (Command Prompt)
   .\.venv\Scripts\activate.bat

   # macOS / Linux
   source .venv/bin/activate
   ```

4. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

5. Configure Groq API Key:
   ```bash
   # Copy .env.example to .env
   cp .env.example .env     # Linux / macOS
   copy .env.example .env   # Windows CMD / PowerShell

   # Edit .env and paste your Groq API key (get free key at https://console.groq.com/keys):
   # GROQ_API_KEY=gsk_...
   # GROQ_MODEL=llama-3.3-70b-versatile
   ```

6. Run Step 3 tests (runs offline with mock LLM):
   ```bash
   python test_step3.py
   ```

7. Launch the FastAPI development server:
   ```bash
   uvicorn main:app --reload --port 8000
   ```
   *(Or from the project root: `uvicorn backend.main:app --reload --port 8000`)*

8. Verify the backend endpoints in your browser:
   - **Root Status:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/) → `{"message": "Welcome to ResearchFlow AI Backend API", "status": "running", "docs": "/docs"}`
   - **Health Check:** [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) → `{"status": "healthy"}`
   - **Interactive API Docs (Swagger UI):** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

### 2. Frontend Setup (React + Vite)

1. Open a second terminal and navigate to the `frontend/` directory:
   ```bash
   cd frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Start the Vite development server:
   ```bash
   npm run dev
   ```

4. Open the application:
   - Navigate to [http://localhost:5173/](http://localhost:5173/) in your web browser.
   - The top header will automatically display **"Backend API: Connected"** when your FastAPI backend is running!

5. *(Optional)* Build for production or lint code:
   ```bash
   # Build production assets into frontend/dist
   npm run build

   # Run linter
   npm run lint
   ```

---

## 🔌 API Endpoints Summary

| Method | Endpoint | Description | Sample Response / Payload |
|:---|:---|:---|:---|
| `GET` | `/` | Root API status & welcome payload | `{"message": "...", "status": "running"}` |
| `GET` | `/health` | Health probe for frontend & uptime monitoring | `{"status": "healthy"}` |
| `POST` | `/api/research/start` | Initiates research investigation & plan generation | Input: `{"research_topic": "..."}`<br>Output: `{"research_topic": "...", "status": "success", "research_questions": [...], "search_keywords": [...], "agents_status": {...}}` |
| `GET` | `/docs` | Interactive Swagger UI API documentation | HTML page |

---

## 🛠️ Implementation Progress

- **Step 1 (Initialized):** React (Vite) + FastAPI skeleton, CORS configuration, UI placeholders, and health check.
- **Step 2 (Connected):** Connected the frontend search input to `POST /api/research/start`, handling topic validation, in-flight loading states, research questions/keywords generation, and agent status tracking.
- **Step 3 (Real Research Planner with Groq + LangGraph):**
  - Migrated LLM provider to **Groq** via `ChatGroq` (`langchain-groq`).
  - Configurable model with `GROQ_MODEL` (default: `llama-3.3-70b-versatile`).
  - Implemented modular **LangGraph** `StateGraph` workflow: `START → planner_node → validator_node → END`.
  - Pydantic schema validation for complete research plans (objectives, questions, search queries, keywords, subtopics, and scope).
  - Preserved dashboard design while expanding the workspace to render objectives, subtopics, queries, and scope.
  - Comprehensive unit test suite with offline mocking and optional live integration test.
