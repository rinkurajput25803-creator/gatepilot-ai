import os
from pathlib import Path
from datetime import datetime, timezone
from sqlalchemy import create_engine, event, String, Integer, Float, Boolean, ForeignKey, Text, JSON, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
ROOT=Path(__file__).resolve().parents[2]
def now(): return datetime.now(timezone.utc).isoformat()
class Base(DeclarativeBase): pass
class User(Base):
    __tablename__='users'
    id:Mapped[int]=mapped_column(primary_key=True)
    email:Mapped[str]=mapped_column(String(254),unique=True)
    password:Mapped[str]=mapped_column(Text)
class Profile(Base):
    __tablename__='student_profiles'
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),primary_key=True)
    data:Mapped[dict]=mapped_column(JSON)
class Token(Base):
    __tablename__='sessions'
    digest:Mapped[str]=mapped_column(String(64),primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    expires:Mapped[float]=mapped_column(Float)
class Subject(Base):
    __tablename__='subjects'
    id:Mapped[str]=mapped_column(String(30),primary_key=True)
    name:Mapped[str]=mapped_column(String(160))
class Topic(Base):
    __tablename__='topics'
    id:Mapped[str]=mapped_column(String(40),primary_key=True)
    subject_id:Mapped[str]=mapped_column(ForeignKey('subjects.id'),index=True)
    name:Mapped[str]=mapped_column(String(200))
    details:Mapped[str]=mapped_column(Text)
class Prerequisite(Base):
    __tablename__='topic_prerequisites'
    topic_id:Mapped[str]=mapped_column(ForeignKey('topics.id'),primary_key=True)
    prerequisite_id:Mapped[str]=mapped_column(ForeignKey('topics.id'),primary_key=True)
class Task(Base):
    __tablename__='study_tasks'
    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    topic_id:Mapped[str]=mapped_column(ForeignKey('topics.id'))
    day:Mapped[str]=mapped_column(String(10),index=True)
    kind:Mapped[str]=mapped_column(String(20))
    minutes:Mapped[int]=mapped_column(Integer)
    done:Mapped[bool]=mapped_column(Boolean,default=False)
class Question(Base):
    __tablename__='questions'
    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int|None]=mapped_column(ForeignKey('users.id'),nullable=True,index=True)
    topic_id:Mapped[str]=mapped_column(ForeignKey('topics.id'))
    data:Mapped[dict]=mapped_column(JSON)
class Quiz(Base):
    __tablename__='quizzes'
    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    question_ids:Mapped[list]=mapped_column(JSON)
    created:Mapped[str]=mapped_column(String(40),default=now)
    deadline:Mapped[float|None]=mapped_column(Float,nullable=True)
    kind:Mapped[str]=mapped_column(String(15),default='practice')
    result:Mapped[dict|None]=mapped_column(JSON,nullable=True)
class Attempt(Base):
    __tablename__='question_attempts'
    __table_args__=(UniqueConstraint('quiz_id','question_id'),)
    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    quiz_id:Mapped[int]=mapped_column(ForeignKey('quizzes.id'))
    question_id:Mapped[int]=mapped_column(ForeignKey('questions.id'))
    topic_id:Mapped[str]=mapped_column(ForeignKey('topics.id'),index=True)
    correct:Mapped[bool]=mapped_column(Boolean)
    answered:Mapped[bool]=mapped_column(Boolean)
    score:Mapped[float]=mapped_column(Float)
    seconds:Mapped[int]=mapped_column(Integer)
    response:Mapped[dict]=mapped_column(JSON)
    created:Mapped[str]=mapped_column(String(40),default=now)
class Mastery(Base):
    __tablename__='topic_mastery'
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),primary_key=True)
    topic_id:Mapped[str]=mapped_column(ForeignKey('topics.id'),primary_key=True)
    score:Mapped[float]=mapped_column(Float)
    evidence:Mapped[int]=mapped_column(Integer)
    action:Mapped[str]=mapped_column(String(30))
class Revision(Base):
    __tablename__='revision_schedules'
    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    topic_id:Mapped[str]=mapped_column(ForeignKey('topics.id'))
    due:Mapped[str]=mapped_column(String(10))
    stage:Mapped[int]=mapped_column(Integer,default=0)
    quality:Mapped[int|None]=mapped_column(Integer,nullable=True)
class Message(Base):
    __tablename__='messages'
    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    role:Mapped[str]=mapped_column(String(15))
    content:Mapped[str]=mapped_column(Text)
    created:Mapped[str]=mapped_column(String(40),default=now)
class Memory(Base):
    __tablename__='agent_memory'
    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    content:Mapped[str]=mapped_column(Text)
    created:Mapped[str]=mapped_column(String(40),default=now)
class Document(Base):
    __tablename__='documents'
    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    name:Mapped[str]=mapped_column(String(255))
    pages:Mapped[int]=mapped_column(Integer)
class Chunk(Base):
    __tablename__='document_chunks'
    id:Mapped[int]=mapped_column(primary_key=True)
    document_id:Mapped[int]=mapped_column(ForeignKey('documents.id',ondelete='CASCADE'),index=True)
    page:Mapped[int]=mapped_column(Integer)
    content:Mapped[str]=mapped_column(Text)
class Log(Base):
    __tablename__='agent_execution_logs'
    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    action:Mapped[str]=mapped_column(String(80))
    status:Mapped[str]=mapped_column(String(20))
    created:Mapped[str]=mapped_column(String(40),default=now)
class StudySession(Base):
    __tablename__='study_sessions'
    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    topic_id:Mapped[str]=mapped_column(ForeignKey('topics.id'))
    started:Mapped[float]=mapped_column(Float)
    ended:Mapped[float|None]=mapped_column(Float,nullable=True)

class QuizDraft(Base):
    """Last server-accepted responses, including timed exam state."""
    __tablename__='quiz_drafts'
    quiz_id:Mapped[int]=mapped_column(ForeignKey('quizzes.id'),primary_key=True)
    answers:Mapped[dict]=mapped_column(JSON,default=dict)
    seconds:Mapped[dict]=mapped_column(JSON,default=dict)
    review:Mapped[list]=mapped_column(JSON,default=list)
    visited:Mapped[list]=mapped_column(JSON,default=list)
    updated:Mapped[str]=mapped_column(String(40),default=now)
class Bookmark(Base):
    __tablename__='question_bookmarks'
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),primary_key=True)
    question_id:Mapped[int]=mapped_column(ForeignKey('questions.id'),primary_key=True)

class Flashcard(Base):
    __tablename__='flashcards'
    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    front:Mapped[str]=mapped_column(Text)
    back:Mapped[str]=mapped_column(Text)
    due:Mapped[str]=mapped_column(String(10))
    stage:Mapped[int]=mapped_column(Integer,default=0)
class Notification(Base):
    __tablename__='notifications'
    __table_args__=(UniqueConstraint('user_id','key'),)
    id:Mapped[int]=mapped_column(primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    key:Mapped[str]=mapped_column(String(80))
    message:Mapped[str]=mapped_column(Text)
    read:Mapped[bool]=mapped_column(Boolean,default=False)
    created:Mapped[str]=mapped_column(String(40),default=now)

def make_engine(url):
    e=create_engine(url,connect_args={'check_same_thread':False} if url.startswith('sqlite') else {})
    if url.startswith('sqlite'):
        @event.listens_for(e,'connect')
        def fk(conn, _): conn.execute('PRAGMA foreign_keys=ON')
    return e
engine=make_engine(os.getenv('DATABASE_URL',f'sqlite:///{ROOT / "data" / "gatepilot.db"}'))
Session=sessionmaker(engine,expire_on_commit=False)
def row(obj): return {c.key:getattr(obj,c.key) for c in obj.__table__.columns}
