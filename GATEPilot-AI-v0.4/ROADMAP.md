# Roadmap — v0.4 to a production-ready learning product

## Phase 1 — Validate the new local release (current priority)

- [x] Ten route documents and feature render modules; shared shell, command search and reminders.
- [x] Focused assessment controller, persisted draft/resume, deadline enforcement, bookmark and question filters.
- [x] Topic details, grouped planner, flashcards, real mastery report and request IDs/readiness.
- [x] Execute backend and mocked frontend tests; archive their outputs.
- [ ] Run the Playwright smoke test on a Windows machine or ordinary CI runner; fix discovered visual/interaction issues. Capture real screenshots and publish the repository.
- [ ] Verify database-copy upgrade on the student's actual database and backup/restore behavior.

## Phase 2 — Complete AI and knowledge systems

- [ ] Verify live local-model inference with a suitable model; exercise success, timeout, invalid response and quota handling without credentials in tracked files.
- [ ] Move the current bounded deterministic router into fully verified LangGraph nodes; add durable checkpoints and allowlisted structured tool calls. Keep scoring and planning deterministic.
- [ ] Add semantic retrieval via lightweight embeddings/FAISS, per-user vector isolation, indexing limits and citation tests. The current keyword retriever must remain as a fallback.
- [ ] Add streaming, cancellation, separate conversation IDs, validation of generated answer keys, and actual token usage metering.

## Phase 3 — Expand and verify the exam engine

- [ ] Import authorized official question data with year/source metadata and verify answer keys; keep original and generated practice separate.
- [ ] Create a verified 65-question, 100-mark, 180-minute mock composition. Validate actual section allocation before using an official-pattern label.
- [ ] Add subject-level prerequisites, richer formula notebook, configurable mastery thresholds and spaced-review policy; include calibration tests.

## Phase 4 — React and engineering hardening

- [ ] Migrate the working route-specific modules into React/TypeScript/Vite in a fresh branch when npm and the actual target repository are available. Use contract tests to preserve API compatibility. Add KaTeX, Recharts and accessible components; run `tsc -b && vite build` and E2E checks.
- [ ] Add versioned database migrations, PostgreSQL driver/integration tests, concurrent transaction and idempotency tests, server-side session protection, durable rate limits, stricter upload limits and scheduler locking.
- [ ] Verify Docker build, health checks, HTTPS deployment, backups and operational monitoring; do not publish a hosted instance before security review.

## Phase 5 — Recruiter demonstration

- [ ] Add real screenshots/GIF using a separate local account with actual practice results. Explain the draft persistence, deterministic scoring, mastery feedback and AI fallback design.
- [ ] Publish GitHub releases and run CI. Prepare a five-minute live demo and be able to explain or modify the code without relying on an AI-generated script.

This roadmap does not treat unverified optional integrations as completed. The supplied v0.3 ZIP had native JavaScript rather than the React/FAISS/JWT architecture named in the upgrade brief. npm could not reach its registry in the execution environment, so the release intentionally preserves the working native frontend and existing token authentication.
