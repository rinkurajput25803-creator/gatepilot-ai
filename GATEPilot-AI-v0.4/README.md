# GATEPilot AI

**Adaptive GATE DA preparation, with a persistent learning loop.**

GATEPilot is a local-first education workspace for planning, learning, practicing, and reviewing. Unlike a general-purpose chat interface, the application stores assessment evidence, calculates topic mastery, and uses that evidence to select future learning actions.

This release (`v0.4`) is a tested local MVP with ten independently addressable page documents and a shared product shell. The current frontend is native browser JavaScript modules, HTML and CSS; it is not a React build. No npm install is required to run it.

## Product capabilities

| Area | Implemented in this release |
| --- | --- |
| Dashboard | Actual study progress, daily tasks, countdown, live study-session timer, bounded supervisor trace |
| Tutor | Stored conversation history, curated offline lessons, optional local AI adapter |
| Planner | Daily/weekly/monthly task allocation with prerequisites and rescheduling |
| Syllabus | Searchable subject cards, detailed topic/prerequisite drawer, deep links to tutor and practice |
| Practice | Original question bank, type/source/difficulty/topic filters, mistakes and bookmarks |
| Mini-mocks | One question at a time, countdown, five-state palette, NAT keypad, server-saved drafts and resume |
| Analytics | Actual accuracy, topic/subject mastery, negative marks, printable deterministic report |
| Revision | Spaced topic revisions, flashcards with recall scheduling, mistake notebook and notes |
| Library | PDF extraction, keyword retrieval and page citations |
| Settings | Editable profile, persistent theme and learning-data export |
| Shared shell | Keyboard command palette, reminders inbox, provider configuration status, ten independent routes |

The sample bank contains 122 original questions, not official previous-year questions. Mini-mocks are deliberately not advertised as complete official-pattern GATE papers. No fabricated activity metrics are inserted.

## Architecture

```mermaid
flowchart LR
  A[Ten page documents] --> B[Shared browser shell / ES modules]
  B --> C[FastAPI REST API]
  C --> D[Bounded supervisor]
  D --> E[Planner / Tutor / Question / Report / Retrieval]
  C --> F[Scoring / Mastery / Spaced repetition]
  E --> G[(SQLite via SQLAlchemy)]
  F --> G
  C --> G
  E -. optional .-> H[Local model adapter]
  E -. optional .-> I[LangGraph routing]
  J[Optional APScheduler] --> G
```

The deterministic route is the verified fallback. Live model execution, optional LangGraph and scheduler execution, semantic FAISS retrieval and production deployment are not verified in this environment.

## Windows quickstart

Extract the ZIP and open the **inner project directory** in VS Code (the directory containing `backend`, `frontend`, and `README.md`). In PowerShell:

```powershell
cd backend
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Use `py -3.13` instead if installed. Core tests executed with Python 3.13.5; this release has not been verified on Windows or Python 3.10. If a venv already exists, reuse it only in the correct project folder. For a previously configured `.env`, do not overwrite it; remove exposed credentials before reuse.

Open http://127.0.0.1:8000 and register or sign in. The login entry directs authenticated users to `/workspace/dashboard/`. Keep the server running while using the app. Subsequent launches: `start-project.bat` from the project root. No API key is required. For optional local AI, see the provider setup notes in `SECURITY.md` and the official Ollama documentation. Configure only providers you are eligible to use. Provider badges indicate configuration, not proof of live inference.

## Pages and API

| Route | Page |
| --- | --- |
| `/workspace/dashboard/` | Dashboard |
| `/workspace/tutor/` | AI Tutor |
| `/workspace/planner/` | Study Planner |
| `/workspace/syllabus/` | Syllabus |
| `/workspace/practice/` | Practice |
| `/workspace/mock/` | Mini-mock |
| `/workspace/analytics/` | Analytics |
| `/workspace/revision/` | Revision |
| `/workspace/library/` | Knowledge Base |
| `/workspace/settings/` | Settings |

Swagger: http://127.0.0.1:8000/docs · Liveness: `/health` · Database readiness: `/ready`.

Each page is an independent HTML document served by FastAPI's static application mount. The shared shell dynamically imports the corresponding feature module. Navigation changes browser URLs and loads real page documents, with deep links for topics and assessment IDs. Session storage carries the authenticated session, and SQLite carries durable student state.

## Development layout

```
backend/app/          models, routes, planning, scoring, AI and retrieval
backend/tests/        Pytest and opt-in Playwright smoke test
frontend/local/       shared shell, design tokens and assessment controller
frontend/local/pages/  feature-specific render modules
frontend/local/workspace/  ten independent page documents
frontend/tests/       Node rendering and state tests
.github/workflows/    automated checks and optional browser workflow
docs/                 architecture, interview guide and verification logs
```

## Testing

From `backend/` after creating the virtual environment:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

From the project root (Node.js 22 recommended for tests):

```powershell
node --test frontend/tests/render.test.cjs
```

For an actual browser test (not completed in the development environment):

```powershell
cd backend
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe tests/browser_smoke.py
```

Local release checks: 18 backend tests and 10 mocked frontend rendering/state tests passed, plus module syntax checks. Browser navigation was blocked by the execution environment. See `docs/verification-v0.4.md` and the raw logs. Tests run against temporary databases and do not include private learning records.

## Optional container run

The included single-service `Dockerfile` and `compose.yaml` are an unverified development deployment option. From the project root, `docker compose up --build` would serve the application on localhost:8000. No external key is required. The named volume preserves the SQLite database; back it up before removing the volume. This is not a production deployment configuration.

## Publish and present

Follow `GITHUB.md` to publish the source. Start private, verify `.env` and database files are ignored, and capture your own screenshots from a running application using demo-only data. `docs/INTERVIEW_GUIDE.md` explains the technical design and an interview demonstration sequence. Be clear about AI assistance and what you personally understand and have tested.

## Remaining engineering work

See `ROADMAP.md`. React/TypeScript migration, full official mocks and verified PYQs, semantic retrieval, live LLM/tool calling, PostgreSQL migration tests, durable concurrent job/quiz handling, and complete browser verification remain open. This is a portfolio MVP rather than a production-grade SaaS service.
