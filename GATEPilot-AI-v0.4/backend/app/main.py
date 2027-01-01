import os,time,secrets,hashlib,logging,threading
from collections import defaultdict,deque
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Annotated,Literal,Any
from datetime import date,timedelta
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1]/'.env')
from fastapi import FastAPI,Depends,HTTPException,UploadFile,File,Request
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel,Field,field_validator
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError,InvalidHashError
from sqlalchemy import select,delete,text,or_
from sqlalchemy.exc import IntegrityError
from .db import *
from .seed import seed
from .learning import *
from .ai import run,document_answer,generate_ai_questions,provider_name
logging.basicConfig(level=logging.INFO)
ph=PasswordHasher();security=HTTPBearer(auto_error=False)
DEFAULT={'name':'Student','university':'','degree':'B.Tech CSE (AIML)','target_exam':'GATE DA 2027','daily_hours':3,'language':'Hinglish','difficulty':'Beginner to advanced','target':'Maximum possible GATE score','preference':'Concepts, numerical problems and verified previous year questions','exam_date':'2027-02-14','theme':'dark'}
@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    with Session() as db:seed(db)
    scheduler=None
    if os.getenv('ENABLE_SCHEDULER','1')=='1':
        try:
            from apscheduler.schedulers.background import BackgroundScheduler
            scheduler=BackgroundScheduler(timezone='Asia/Kolkata')
            def daily():
                with Session() as db:
                    for uid in db.scalars(select(User.id)).all():
                        try:notification_check(db,uid)
                        except Exception:db.rollback();logging.exception('Daily plan failed')
            scheduler.add_job(daily,'cron',hour=6,id='daily-plan',replace_existing=True,coalesce=True,max_instances=1,misfire_grace_time=3600);scheduler.start()
        except ImportError:logging.warning('APScheduler not installed; automation inactive')
    app.state.scheduler=scheduler
    try:yield
    finally:
        if scheduler:scheduler.shutdown(wait=False)
app=FastAPI(title='GATEPilot AI',version='0.4.0',lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173'],allow_methods=['GET','POST','PUT','DELETE'],allow_headers=['Authorization','Content-Type'])
@app.middleware('http')
async def request_context(request:Request,call_next):
    request_id=secrets.token_hex(12);started=time.monotonic()
    try:response=await call_next(request)
    except Exception:
        logging.exception('Request failed id=%s',request_id)
        response=JSONResponse({'detail':'Unexpected server error','request_id':request_id},status_code=500)
    response.headers['X-Request-ID']=request_id
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['X-Frame-Options']='DENY'
    if request.url.path.startswith('/api/'):
        response.headers['Cache-Control']='no-store'
        logging.info('request_id=%s method=%s status=%s duration_ms=%d',request_id,request.method,response.status_code,(time.monotonic()-started)*1000)
    return response
limits=defaultdict(deque);lock=threading.Lock()
@app.middleware('http')
async def rate_limit(request:Request,call_next):
    if request.url.path.startswith('/api/'):
        key=(request.client.host if request.client else 'local',request.url.path.startswith('/api/auth/'));nowtime=time.monotonic();cap=15 if key[1] else 180
        with lock:
            queue=limits[key]
            while queue and queue[0]<nowtime-60:queue.popleft()
            if len(queue)>=cap:return JSONResponse({'detail':'Too many requests. Try again shortly.'},status_code=429)
            queue.append(nowtime)
    return await call_next(request)
def get_db():
    with Session() as db:yield db
DB=Annotated[Any,Depends(get_db)]
def digest(token):return hashlib.sha256(token.encode()).hexdigest()
def auth(db:DB,cred:Annotated[HTTPAuthorizationCredentials|None,Depends(security)]):
    t=db.get(Token,digest(cred.credentials)) if cred else None
    if not t or t.expires<time.time():raise HTTPException(401,'Sign in required')
    return t.user_id
UID=Annotated[int,Depends(auth)]
class Credentials(BaseModel):
    email:str=Field(min_length=3,max_length=254)
    password:str=Field(min_length=8,max_length=128)
    @field_validator('email')
    @classmethod
    def email_check(cls,v):
        v=v.strip().lower()
        if '@' not in v or v.count('@')!=1 or not all(v.split('@')) or any(c.isspace() for c in v):raise ValueError('Enter a valid email')
        return v
class ProfileInput(BaseModel):
    name:str=Field(min_length=1,max_length=120);university:str=Field(max_length=150);degree:str=Field(max_length=100);target_exam:str=Field(max_length=100);daily_hours:float=Field(ge=.5,le=8);language:str=Field(max_length=40);difficulty:str=Field(max_length=80);target:str=Field(max_length=200);preference:str=Field(max_length=500);exam_date:date;theme:Literal['light','dark']='dark'
def token(db,uid):
    value=secrets.token_urlsafe(32);db.add(Token(digest=digest(value),user_id=uid,expires=time.time()+86400*7));db.commit();return {'token':value}
@app.post('/api/auth/register',status_code=201)
def register(body:Credentials,db:DB):
    u=User(email=body.email,password=ph.hash(body.password));db.add(u)
    try:db.flush();db.add(Profile(user_id=u.id,data=DEFAULT.copy()));db.commit()
    except IntegrityError:db.rollback();raise HTTPException(409,'Account already exists')
    return token(db,u.id)
@app.post('/api/auth/login')
def login(body:Credentials,db:DB):
    u=db.scalar(select(User).where(User.email==body.email))
    try:ok=ph.verify(u.password if u else ph.hash('dummy-password-for-timing'),body.password)
    except (VerifyMismatchError,InvalidHashError):ok=False
    if not u or not ok:raise HTTPException(401,'Invalid credentials')
    return token(db,u.id)
@app.post('/api/auth/logout')
def logout(db:DB,uid:UID,cred:Annotated[HTTPAuthorizationCredentials,Depends(security)]):
    db.execute(delete(Token).where(Token.digest==digest(cred.credentials)));db.commit();return {'ok':True}
@app.get('/api/profile')
def profile(db:DB,uid:UID):return db.get(Profile,uid).data
@app.put('/api/profile')
def put_profile(body:ProfileInput,db:DB,uid:UID):
    db.get(Profile,uid).data=body.model_dump(mode='json');db.commit();plan(db,uid,regenerate=True);return profile(db,uid)
class ThemeInput(BaseModel):
    theme:Literal['light','dark']
@app.put('/api/profile/theme')
def set_theme(body:ThemeInput,db:DB,uid:UID):
    obj=db.get(Profile,uid);obj.data={**obj.data,'theme':body.theme};db.commit();return obj.data
@app.get('/api/syllabus')
def get_syllabus(db:DB,uid:UID):return {'year':2027,'source':'https://gate2027.iitm.ac.in/exam_papers_and_syllabus','subjects':syllabus(db,uid),'note':'App-grouped study units, not verbatim official syllabus.'}
@app.get('/api/topics/{id}')
def get_topic(id:str,db:DB,uid:UID):
    topic(db,id)
    return next(t for subject in syllabus(db,uid) for t in subject['topics'] if t['id']==id)
@app.get('/api/dashboard')
def dashboard(db:DB,uid:UID):
    p=profile(db,uid);a=analytics(db,uid);tasks=plan(db,uid);due=[dict(row(r),name=topic(db,r.topic_id).name) for r in user_rows(db,Revision,uid) if r.quality is None]
    return dict(a,profile=p,days=max(0,(date.fromisoformat(p['exam_date'])-today()).days),tasks=tasks,revisions=due,recommendation=('Revisit '+a['weak_topics'][0]['name'] if a['weak_topics'] else 'Start a planned foundational topic and try a short quiz.'),ai_configured=provider_name()!='offline',ai_provider=provider_name())
class PlanBody(BaseModel):
    days:int=Field(1,ge=1,le=31);regenerate:bool=False
@app.post('/api/planner/generate')
def generate_plan(body:PlanBody,db:DB,uid:UID):return plan(db,uid,body.days,body.regenerate)
@app.get('/api/planner/today')
def today_tasks(db:DB,uid:UID):return plan(db,uid)
@app.get('/api/planner/all')
def all_tasks(db:DB,uid:UID):return [dict(row(t),name=topic(db,t.topic_id).name) for t in sorted(user_rows(db,Task,uid),key=lambda t:(t.day,t.id))]
class TaskBody(BaseModel):done:bool
@app.put('/api/planner/tasks/{id}')
def update_task(id:int,body:TaskBody,db:DB,uid:UID):
    t=db.get(Task,id)
    if not t or t.user_id!=uid:raise HTTPException(404,'Task not found')
    t.done=body.done
    if body.done and t.kind=='learn':schedule_revision(db,uid,t.topic_id)
    db.commit();return row(t)
class ChatBody(BaseModel):
    message:str=Field(min_length=1,max_length=8000);topic_id:str|None=None
@app.post('/api/agent/chat')
@app.post('/api/agent/run')
def chat(body:ChatBody,db:DB,uid:UID):
    try:return run(db,uid,body.message,body.topic_id)
    except HTTPException:
        db.rollback();db.add(Log(user_id=uid,action='agent request',status='error'));db.commit();raise
@app.get('/api/agent/history')
def history(db:DB,uid:UID):return [row(x) for x in db.scalars(select(Message).where(Message.user_id==uid).order_by(Message.id.desc()).limit(100))][::-1]
class QuizBody(BaseModel):
    topic_id:str|None=None;count:int=Field(5,ge=1,le=30);difficulty:Literal['easy','medium','hard']|None=None;mistakes:bool=False;ai:bool=False;question_type:Literal['MCQ','MSQ','NAT']|None=None;source:Literal['original','generated']|None=None;bookmarked:bool=False
@app.post('/api/quiz/generate')
def quiz_generate(body:QuizBody,db:DB,uid:UID):
    ids=None
    if body.ai:
        if body.question_type or body.source or body.bookmarked:raise HTTPException(422,'For fresh AI questions use Any type and source, without bookmarks.')
        if body.mistakes:raise HTTPException(422,'Choose either generated questions or previous mistakes, not both.')
        if body.count>10:raise HTTPException(422,'AI generation supports up to 10 questions per request.')
        if not body.topic_id:raise HTTPException(422,'Select topic for AI generation')
        try:ids=generate_ai_questions(db,uid,body.topic_id,body.count,body.difficulty)
        except (ValueError,TypeError) as e:raise HTTPException(502,'Model returned invalid question data') from e
    return create_quiz(db,uid,body.topic_id,body.count,difficulty=body.difficulty,mistakes=body.mistakes,question_ids=ids,question_type=body.question_type,source=body.source,bookmarked=body.bookmarked)
@app.post('/api/mock/start')
def mock_start(body:QuizBody,db:DB,uid:UID):return create_quiz(db,uid,body.topic_id,body.count,'mini-mock')
class SubmitBody(BaseModel):
    quiz_id:int;answers:dict[str,int|float|list[int]|str|None]=Field(default_factory=dict,max_length=100);seconds:dict[str,Annotated[int,Field(ge=0,le=86400)]]=Field(default_factory=dict,max_length=100)
@app.post('/api/quiz/submit')
@app.post('/api/mock/submit')
def quiz_submit(body:SubmitBody,db:DB,uid:UID):return submit(db,uid,body.quiz_id,body.answers,body.seconds)
@app.get('/api/quiz/results/{id}')
def get_result(id:int,db:DB,uid:UID):
    q=db.get(Quiz,id)
    if not q or q.user_id!=uid or q.result is None:raise HTTPException(404,'Result not found')
    return q.result
@app.get('/api/mock/history')
def mock_history(db:DB,uid:UID):return [q.result for q in user_rows(db,Quiz,uid) if q.kind=='mini-mock' and q.result is not None]
@app.get('/api/analytics')
def get_analytics(db:DB,uid:UID):return analytics(db,uid)
@app.get('/api/analytics/weak-topics')
def get_weak(db:DB,uid:UID):return weak(db,uid)
@app.get('/api/revision/due')
def revision_due(db:DB,uid:UID):return [dict(row(x),name=topic(db,x.topic_id).name,due_now=x.due<=str(today())) for x in sorted(user_rows(db,Revision,uid),key=lambda r:r.due) if x.quality is None]
class RevBody(BaseModel):id:int;quality:int=Field(ge=0,le=5)
@app.post('/api/revision/complete')
def revision_complete(body:RevBody,db:DB,uid:UID):
    r=db.get(Revision,body.id)
    if not r or r.user_id!=uid:raise HTTPException(404,'Revision not found')
    if r.quality is not None:raise HTTPException(409,'Already completed')
    r.quality=body.quality;stage=min(4,r.stage+1) if body.quality>=3 else 0
    intervals=[1,3,7,15,30];new=Revision(user_id=uid,topic_id=r.topic_id,due=str(today()+timedelta(days=intervals[stage])),stage=stage);db.add(new);db.flush();m=update_mastery(db,uid,r.topic_id);db.commit();return {'next':row(new),'mastery':m}
@app.get('/api/mistakes')
def mistakes(db:DB,uid:UID):return [dict(row(a),prompt=db.get(Question,a.question_id).data['prompt'],solution=db.get(Question,a.question_id).data['solution']) for a in user_rows(db,Attempt,uid) if a.answered and not a.correct]
@app.post('/api/documents/upload')
async def upload(db:DB,uid:UID,file:UploadFile=File(...)):
    data=await file.read(10*1024*1024+1)
    if len(data)>10*1024*1024:raise HTTPException(413,'PDF exceeds 10 MiB')
    if not (file.filename or '').lower().endswith('.pdf') or not data.startswith(b'%PDF-'):raise HTTPException(415,'PDF only')
    import fitz
    try:
        with fitz.open(stream=data,filetype='pdf') as pdf:
            if pdf.needs_pass or len(pdf)>300:raise HTTPException(422,'Encrypted PDF or more than 300 pages')
            d=Document(user_id=uid,name=Path(file.filename).name[:255],pages=len(pdf));db.add(d);db.flush();n=0
            for i,page in enumerate(pdf):
                text=page.get_text()[:100000]
                for j in range(0,len(text),1000):
                    if text[j:j+1200].strip():db.add(Chunk(document_id=d.id,page=i+1,content=text[j:j+1200]));n+=1
            if not n:raise HTTPException(422,'No extractable text; scanned PDFs require OCR outside this app')
        db.commit();return dict(row(d),chunks=n)
    except HTTPException:db.rollback();raise
    except Exception:db.rollback();raise HTTPException(422,'Could not parse PDF')
@app.get('/api/documents')
def documents(db:DB,uid:UID):return [row(x) for x in user_rows(db,Document,uid)]
@app.post('/api/documents/chat')
def docs_chat(body:ChatBody,db:DB,uid:UID):return document_answer(db,uid,body.message)
@app.delete('/api/documents/{id}')
def delete_document(id:int,db:DB,uid:UID,confirm:bool=False):
    d=db.get(Document,id)
    if not d or d.user_id!=uid:raise HTTPException(404,'Document not found')
    if not confirm:raise HTTPException(400,'Confirmation required')
    db.delete(d);db.commit();return {'ok':True}
class NoteBody(BaseModel):content:str=Field(min_length=1,max_length=20000)
@app.get('/api/memory')
def memory(db:DB,uid:UID):return [row(x) for x in user_rows(db,Memory,uid)]
@app.post('/api/memory',status_code=201)
def add_memory(body:NoteBody,db:DB,uid:UID):
    m=Memory(user_id=uid,content=body.content);db.add(m);db.commit();return row(m)
@app.put('/api/memory/{id}')
def edit_memory(id:int,body:NoteBody,db:DB,uid:UID):
    m=db.get(Memory,id)
    if not m or m.user_id!=uid:raise HTTPException(404,'Note not found')
    m.content=body.content;db.commit();return row(m)
@app.delete('/api/memory/{id}')
def delete_memory(id:int,db:DB,uid:UID,confirm:bool=False):
    m=db.get(Memory,id)
    if not m or m.user_id!=uid:raise HTTPException(404,'Note not found')
    if not confirm:raise HTTPException(400,'Confirmation required')
    db.delete(m);db.commit();return {'ok':True}
class SessionBody(BaseModel):topic_id:str
@app.post('/api/session/start')
def session_start(body:SessionBody,db:DB,uid:UID):
    topic(db,body.topic_id)
    if any(s.ended is None for s in user_rows(db,StudySession,uid)):raise HTTPException(409,'A session is already active')
    s=StudySession(user_id=uid,topic_id=body.topic_id,started=time.time());db.add(s);db.commit();return row(s)
@app.post('/api/session/{id}/end')
def session_end(id:int,db:DB,uid:UID):
    s=db.get(StudySession,id)
    if not s or s.user_id!=uid:raise HTTPException(404,'Session not found')
    if s.ended is None:s.ended=time.time();db.commit()
    return row(s)
@app.get('/api/session/active')
def active(db:DB,uid:UID):return next((row(s) for s in user_rows(db,StudySession,uid) if s.ended is None),None)
@app.get('/api/export')
def export(db:DB,uid:UID):return {'profile':profile(db,uid),'attempts':[row(a) for a in user_rows(db,Attempt,uid)],'mastery':get_analytics(db,uid),'tasks':all_tasks(db,uid),'notes':memory(db,uid),'messages':history(db,uid),'revisions':[row(r) for r in user_rows(db,Revision,uid)],'flashcards':get_flashcards(db,uid),'bookmarks':[row(b) for b in user_rows(db,Bookmark,uid)],'documents':documents(db,uid)}
@app.get('/api/ai/status')
def ai_status(uid:UID):return {'provider':provider_name(),'configured':provider_name()!='offline','note':'Configuration only; live model availability is not verified.'}
@app.get('/api/health')
def health():return {'status':'ok','version':'0.4.0'}
@app.get('/health')
def public_health():return health()
@app.get('/ready')
def ready(db:DB):
    try:db.execute(text('SELECT 1'))
    except Exception:raise HTTPException(503,'Database not ready')
    scheduler=getattr(app.state,'scheduler',None)
    return {'status':'ready','database':'connected','scheduler':'running' if scheduler and scheduler.running else 'inactive','ai_provider':provider_name(),'ai_live_verified':False}
@app.get('/api/questions')
def question_bank(db:DB,uid:UID,topic_id:str|None=None,question_type:Literal['MCQ','MSQ','NAT']|None=None,bookmarked:bool=False):
    query=select(Question).where(or_(Question.user_id.is_(None),Question.user_id==uid))
    if topic_id:query=query.where(Question.topic_id==topic_id)
    saved={b.question_id for b in user_rows(db,Bookmark,uid)}
    return [dict(id=q.id,topic_id=q.topic_id,bookmarked=q.id in saved,**{k:v for k,v in q.data.items() if k not in ('answer','solution','tolerance')}) for q in db.scalars(query.order_by(Question.id)) if (not question_type or q.data['type']==question_type) and (not bookmarked or q.id in saved)]
class BookmarkBody(BaseModel):bookmarked:bool
@app.put('/api/questions/{id}/bookmark')
def bookmark(id:int,body:BookmarkBody,db:DB,uid:UID):
    q=db.get(Question,id)
    if not q or q.user_id not in (None,uid):raise HTTPException(404,'Question not found')
    old=db.get(Bookmark,(uid,id))
    if body.bookmarked and not old:db.add(Bookmark(user_id=uid,question_id=id))
    if not body.bookmarked and old:db.delete(old)
    db.commit();return {'bookmarked':body.bookmarked}
class DraftBody(BaseModel):
    answers:dict[str,int|float|list[int]|str|None]=Field(default_factory=dict,max_length=100)
    seconds:dict[str,Annotated[int,Field(ge=0,le=86400)]]=Field(default_factory=dict,max_length=100)
    review:list[int]=Field(default_factory=list,max_length=100)
    visited:list[int]=Field(default_factory=list,max_length=100)
def owned_quiz(db,uid,id):
    q=db.get(Quiz,id)
    if not q or q.user_id!=uid:raise HTTPException(404,'Quiz not found')
    return q
@app.get('/api/quiz/active')
def active_quizzes(db:DB,uid:UID):
    return [dict(id=q.id,kind=q.kind,created=q.created,deadline=q.deadline,actual_count=len(q.question_ids)) for q in sorted(user_rows(db,Quiz,uid),key=lambda q:q.id,reverse=True) if q.result is None][:20]
@app.get('/api/quiz/{id}')
def resume_quiz(id:int,db:DB,uid:UID):
    q=owned_quiz(db,uid,id)
    if q.result is not None:return {'result':q.result}
    if q.deadline and time.time()>q.deadline:return {'result':submit(db,uid,id,{}, {})}
    draft=db.get(QuizDraft,id)
    questions=[db.get(Question,i) for i in q.question_ids]
    saved={b.question_id for b in user_rows(db,Bookmark,uid)}
    return {'id':q.id,'kind':q.kind,'deadline':q.deadline,'requested_count':len(questions),'actual_count':len(questions),'questions':[dict(id=x.id,topic_id=x.topic_id,bookmarked=x.id in saved,**{k:v for k,v in x.data.items() if k not in ('answer','solution','tolerance')}) for x in questions],'draft':row(draft) if draft else None}
@app.put('/api/quiz/{id}/draft')
def save_draft(id:int,body:DraftBody,db:DB,uid:UID):
    q=owned_quiz(db,uid,id)
    if q.result is not None or (q.deadline and time.time()>q.deadline):raise HTTPException(409,'Assessment closed; submit or view the result.')
    allowed=set(q.question_ids); keys={str(i) for i in allowed}
    if not set(body.answers)<=keys or not set(body.seconds)<=keys or not set(body.review+body.visited)<=allowed:raise HTTPException(422,'Draft contains an unrelated question')
    draft=db.get(QuizDraft,id) or QuizDraft(quiz_id=id)
    for k,v in body.model_dump().items():setattr(draft,k,v)
    draft.updated=now();db.add(draft);db.commit();return {'saved_at':draft.updated}
class RevisionScheduleBody(BaseModel):topic_id:str
@app.post('/api/revision/schedule')
def manual_revision(body:RevisionScheduleBody,db:DB,uid:UID):
    topic(db,body.topic_id);r=schedule_revision(db,uid,body.topic_id);db.commit();return row(r)
@app.post('/api/planner/reschedule')
def reschedule(db:DB,uid:UID):return plan(db,uid,7,regenerate=True)
class FlashcardBody(BaseModel):
    front:str=Field(min_length=1,max_length=2000)
    back:str=Field(min_length=1,max_length=5000)
class RecallBody(BaseModel):recalled:bool
@app.get('/api/revision/flashcards')
def get_flashcards(db:DB,uid:UID):return [dict(row(f),due_now=f.due<=str(today())) for f in sorted(user_rows(db,Flashcard,uid),key=lambda f:(f.due,f.id))]
@app.post('/api/revision/flashcards',status_code=201)
def add_flashcard(body:FlashcardBody,db:DB,uid:UID):
    f=Flashcard(user_id=uid,front=body.front,back=body.back,due=str(today()),stage=0);db.add(f);db.commit();return row(f)
@app.post('/api/revision/flashcards/{id}/review')
def review_flashcard(id:int,body:RecallBody,db:DB,uid:UID):
    f=db.get(Flashcard,id)
    if not f or f.user_id!=uid:raise HTTPException(404,'Flashcard not found')
    if f.due>str(today()):raise HTTPException(409,'Flashcard not due yet')
    intervals=[1,3,7,15,30];interval=intervals[f.stage] if body.recalled else 1;f.stage=min(4,f.stage+1) if body.recalled else 0;f.due=str(today()+timedelta(days=interval));db.commit();return row(f)
@app.delete('/api/revision/flashcards/{id}')
def remove_flashcard(id:int,db:DB,uid:UID,confirm:bool=False):
    f=db.get(Flashcard,id)
    if not f or f.user_id!=uid:raise HTTPException(404,'Flashcard not found')
    if not confirm:raise HTTPException(400,'Confirmation required')
    db.delete(f);db.commit();return {'ok':True}
def notification_check(db,uid):
    day=str(today());n=sum(r.quality is None and r.due<=day for r in user_rows(db,Revision,uid));f=sum(r.due<=day for r in user_rows(db,Flashcard,uid));tasks=plan(db,uid);remaining=sum(not t['done'] for t in tasks)
    for label,count,message in [('revisions',n,'topic revisions due'),('flashcards',f,'flashcards due'),('tasks',remaining,'study tasks remaining')]:
        key=f'{day}:{label}';old=db.scalar(select(Notification).where(Notification.user_id==uid,Notification.key==key))
        if count:
            msg=f'{count} {message} today.'
            if not old:db.add(Notification(user_id=uid,key=key,message=msg))
            elif old.message!=msg:old.message=msg
        elif old:old.read=True
    db.commit()
@app.get('/api/notifications')
def notifications(db:DB,uid:UID):return [row(n) for n in sorted(user_rows(db,Notification,uid),key=lambda n:n.id,reverse=True)][:30]
@app.post('/api/notifications/trigger-check')
def trigger_notifications(db:DB,uid:UID):
    try:notification_check(db,uid)
    except IntegrityError:db.rollback() # concurrent check may already have inserted identical reminders
    return notifications(db,uid)
@app.put('/api/notifications/{id}/read')
def mark_notification(id:int,db:DB,uid:UID):
    n=db.get(Notification,id)
    if not n or n.user_id!=uid:raise HTTPException(404,'Notification not found')
    n.read=True;db.commit();return row(n)
@app.get('/api/analytics/report')
def progress_report(db:DB,uid:UID):
    a=analytics(db,uid);subjects=[]
    for subject in syllabus(db,uid):
        scores=[t['mastery'] for t in subject['topics'] if t['mastery'] is not None]
        subjects.append({'name':subject['name'],'assessed':len(scores),'total':len(subject['topics']),'mastery':round(sum(scores)/len(scores),1) if scores else None})
    return {'generated':now(),'summary':a,'subjects':subjects,'recommendations':[f"Revisit {x['name']} ({x['score']}% mastery)." for x in a['weak_topics'][:3]] or ['Complete a practice quiz to establish baseline evidence.'],'mode':'deterministic report'}
app.mount('/',StaticFiles(directory=ROOT/'frontend'/'local',html=True),name='ui')
