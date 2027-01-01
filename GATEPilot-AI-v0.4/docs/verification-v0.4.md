# Verification report — v0.4

## Executed successfully

- Python 3.13.5: `python -m pytest -q` — 18 passed. Includes prior regression suite, separate page routes, question filters/bookmarks, draft persistence across application restart, per-user access, saved-only grading after deadline, topic details, flashcards, reminders and real report aggregation.
- Node.js 22.16.0: `node --test frontend/tests/render.test.cjs` — 10 passed. These are mocked rendering/state tests, not browser interaction tests.
- All frontend JavaScript module syntax checks passed.
- The backend server started during the browser smoke test; the browser navigation failed with `ERR_BLOCKED_BY_ADMINISTRATOR`.

Raw logs: `test-results-v0.4.txt`, `frontend-tests-v0.4.txt`, `browser-results-v0.4.txt`.

## Bugs addressed

- Previous page switches were in-memory only; independent route documents and route-aware initialization now support direct page visits and refreshes.
- The former assessment UI showed every question at once and discarded answers on reload. Drafts now persist in the database and the new exam controller supports question navigation, answer/mark states, autosaving, and resume.
- Previously an expired quiz discarded all responses. Late submissions now grade only the last server-accepted draft.
- Added type/source/bookmarked filters; question bank responses never expose answer keys before evaluation.
- Topic details now include actual assessment/prerequisite data rather than a bare topic row.

## Not verified or not implemented

Real browser E2E and visual inspection; Windows/Python 3.10; live AI; LangGraph optional path; APScheduler live background execution; PostgreSQL; Docker; remote GitHub workflows. The npm registry was unreachable. No React/Vite build exists in this release; no full official mock, FAISS embeddings, SSE streaming, 26-table schema, JWT migration or production deployment is claimed. Existing auth uses expiring opaque bearer tokens stored hashed in the database, not JWT. SQLite startup `create_all` adds four tables; it is not a migration framework.

## Privacy and manual actions

Do not publish a database, `.env`, uploaded notes, or previously exposed API credentials. Revoke exposed keys. The release runs without cloud AI. The archive contains only source, empty data directory, documentation and tests. GitHub publishing is a user action; no repo has been pushed by the assistant.
