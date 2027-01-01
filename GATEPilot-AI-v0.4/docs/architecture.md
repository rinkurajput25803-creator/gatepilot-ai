# Architecture and trade-offs

## Frontend

`frontend/local/workspace/<route>/index.html` is a real page document. FastAPI serves each directory, allowing bookmarks, refresh and browser history. `app.js` manages common shell, authentication and routing; `pages/` contains lazily imported page-specific render functions. `assessment.js` owns the active assessment controller and result rendering. The shared shell is retained to prevent duplicated layout code. Native browser modules avoid an npm build dependency; React migration is an explicit future branch, not an architectural claim.

## State and persistence

The browser stores an expiring opaque bearer credential in session storage. The server stores its SHA-256 digest and user association. Passwords use Argon2. All learning data is server-side SQLAlchemy/SQLite. User scope is checked before returning private data. SQLite table creation supports the new `quiz_drafts`, `question_bookmarks`, `flashcards`, and `notifications` tables. A real multi-user service requires migrations, rate limits across workers and a full auth/security review.

## Assessment protocol

The server returns question IDs/options but not answer keys. A draft PUT validates that all question IDs belong to the user's quiz. Browser writes are queued in sequence. The server rejects draft updates after the deadline. After expiry, the last accepted draft is graded instead of late incoming answers. The client shows the timer; the server enforces it. Submitted results include score, negative marks, response review and updated mastery. Concurrency across simultaneous tabs/processes still needs explicit transaction and version tests.

## Adaptive engine

The weighted mastery score combines recent accuracy (40%), historical accuracy (25%), revision performance (20%) and time efficiency (15%). Missing values are excluded and weights renormalized. A minimum of five distinct answered questions is required before assigning mastery. Practice attempts and recall events affect future plans. Scheduling and evaluation are deterministic for repeatability. The supervisor selects a bounded workflow using intent and student state; optional LangGraph can execute the route when installed. It is not unrestricted autonomous LLM tool execution.

## AI and retrieval

A modular provider interface supports offline curated content and optional local-model inference. The cloud adapter is retained for eligible use. Provider status is configuration-only. PDF text is extracted with PyMuPDF and retrieved by lexical matching, with document/page citations. Semantic embeddings, FAISS, streaming, checkpointed multi-step graph and live-model evaluation remain future work.

## Observability and deployment

Request IDs, request timing, generic 500 responses, cache-control on APIs, `/health` and `/ready` are included. `/ready` verifies SQL connectivity and reports scheduler/configuration status without claiming AI inference is working. The optional scheduler generates daily reminders when installed and running; manual notification checks work without it. The Docker recipe is a local development option, untested here. For hosted use: migrations, PostgreSQL, distributed locks, TLS, secure secret management, quotas, backups and load testing.
