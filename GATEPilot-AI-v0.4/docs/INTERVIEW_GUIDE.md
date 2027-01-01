# Interview guide

## Opening

GATEPilot AI is a local-first adaptive learning platform for GATE DA. Its core is a persistent study-evaluation-revision loop, rather than a general-purpose chat window. I configured, tested and extended it with AI assistance; I can explain the current architecture and demonstrate its actual behavior.

## Five-minute demonstration

1. Register a fresh local test account. Show the dashboard's actual empty state and independent page routes.
2. Generate a study plan. Open a syllabus topic and show prerequisites. Start a study session.
3. Build a practice set. Answer a question, mark another for review, wait for the saved status, refresh and resume. Show the SQLite-backed state and answer controls.
4. Submit and review negative marks, correct answers and mastery. Open Analytics and show the real evidence. Explain why the weighted mastery is rule-based, not a trained classifier.
5. Open Revision, create a flashcard and review it. Check reminders. Open `/docs` and `/ready` to show actual APIs and database health.

## Design questions to prepare

- Why make scoring deterministic rather than asking an LLM to grade multiple-choice questions?
- Why must the server validate quiz deadlines and prevent another user's access?
- How are unanswered questions distinguished from a selected zero index?
- How are missing mastery components renormalized, and why require distinct-question evidence?
- How does lexical PDF retrieval differ from vector RAG?
- Why keep a shared application shell but give each feature a real URL and separate module?
- What is the difference between configuration of an AI provider and verified live inference?
- How would you migrate to PostgreSQL and handle competing draft writes or duplicate submissions?

Don't claim React, FAISS, fully autonomous tool calling, live Gemini, production deployment or a successful browser test until you actually implement and verify them. Use real demo results, not hardcoded metrics. Learn the files in `backend/app/learning.py`, `backend/app/main.py`, `backend/app/ai.py` and `frontend/local/assessment.js` well enough to explain a function and modify a small feature during an interview.
