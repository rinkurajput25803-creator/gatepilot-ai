# Release 0.2 verification
- Executed 11 backend tests on Python 3.13.5: all passed (see test-results-v0.2.txt).
- Executed `node --check frontend/local/app.js`: passed.
- The test suite covers original authentication/scoring/planning/persistence/retrieval flows, new bank reseed idempotency, 10 medium Logic questions, offline tutor selections, no configured model, mocked local API success/error, generated-question selection and difficulty validation.
- New question count: 122 (29 existing + 93 additions, includes numerical template variants). All 27 study units have starter lessons; coverage and difficulty are not independently audited.
- Fixed: unavailable AI option is disabled; generated questions use their own returned IDs; requested/actual count now shown; future plans may use projected earlier learning tasks as prerequisites (not proof of mastery).
- Not verified: real browser execution, Windows/Python 3.10 v0.2, live Ollama/Gemini, LangGraph, APScheduler, full exam mock, semantic retrieval, PostgreSQL, and production security. Original browser restriction was not resolved. No live model responses claimed.
- Known limitations: tutor offline responses are fixed starter lessons rather than interactive free-form teaching; questions may have limited variety; user-provided answers are stored locally; small model generation is not independent key verification; projected planning assumes tasks are completed as scheduled; existing native UI remains.
