# API

Start the application and open `/docs` for generated Swagger documentation, or `/openapi.json` for the machine-readable API. Except registration, login and health, requests require `Authorization: Bearer <token>`. Routes cover profile, dashboard, syllabus, planner, agent, quizzes, mini-mocks, analytics, revisions, mistakes, documents, notes, study sessions and data export. Source: `backend/app/main.py`. Input schemas are Pydantic models.
