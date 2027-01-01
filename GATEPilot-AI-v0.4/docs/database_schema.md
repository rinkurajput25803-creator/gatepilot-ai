# MVP relational schema

```mermaid
erDiagram
  USERS ||--|| STUDENT_PROFILES : owns
  USERS ||--o{ SESSIONS : authenticates
  USERS ||--o{ STUDY_TASKS : schedules
  SUBJECTS ||--o{ TOPICS : groups
  TOPICS ||--o{ TOPIC_PREREQUISITES : depends
  TOPICS ||--o{ QUESTIONS : contains
  USERS ||--o{ QUIZZES : takes
  QUIZZES ||--o{ QUESTION_ATTEMPTS : records
  QUESTIONS ||--o{ QUESTION_ATTEMPTS : answered
  USERS ||--o{ TOPIC_MASTERY : stores
  TOPICS ||--o{ TOPIC_MASTERY : tracks
  USERS ||--o{ REVISION_SCHEDULES : reviews
  USERS ||--o{ MESSAGES : chats
  USERS ||--o{ AGENT_MEMORY : saves
  USERS ||--o{ DOCUMENTS : uploads
  DOCUMENTS ||--o{ DOCUMENT_CHUNKS : contains
  USERS ||--o{ AGENT_EXECUTION_LOGS : runs
  USERS ||--o{ STUDY_SESSIONS : studies
```

SQLAlchemy creates the schema on first run. This is not an Alembic migration system. Profile data, question content, quiz question IDs and quiz results use JSON fields. The complete requested normalized schema is pending. Per-user rows are filtered by the authenticated ID; shared sample questions and syllabus are read-only via public application actions.
