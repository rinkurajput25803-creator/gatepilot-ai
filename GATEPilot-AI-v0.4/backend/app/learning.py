from datetime import date, timedelta, datetime
from zoneinfo import ZoneInfo
from collections import defaultdict
from sqlalchemy import select, delete, or_
from .db import *
from .questions import score
import time
from fastapi import HTTPException

def today(): return datetime.now(ZoneInfo('Asia/Kolkata')).date()
def user_rows(db,cls,uid): return db.scalars(select(cls).where(cls.user_id==uid)).all()
def topic(db,tid):
    t=db.get(Topic,tid)
    if not t: raise HTTPException(404,'Unknown topic')
    return t

def mastery_score(recent=None,historical=None,revision=None,efficiency=None):
    pairs=[(x,w) for x,w in zip([recent,historical,revision,efficiency],[.4,.25,.2,.15]) if x is not None]
    return round(sum(max(0,min(100,x))*w for x,w in pairs)/sum(w for _,w in pairs),2) if pairs else 0

def next_action(value,evidence):
    if value<40:return 'relearn'
    if value<60:return 'guided practice'
    if value<80:return 'timed practice'
    if evidence<5:return 'collect evidence'
    return 'mastered' if value>=90 else 'advance and revise'

def update_mastery(db,uid,tid):
    a=db.scalars(select(Attempt).where(Attempt.user_id==uid,Attempt.topic_id==tid,Attempt.answered==True).order_by(Attempt.id)).all()
    r=db.scalars(select(Revision).where(Revision.user_id==uid,Revision.topic_id==tid,Revision.quality.is_not(None))).all()
    def acc(seq):return 100*sum(x.correct for x in seq)/len(seq) if seq else None
    times=[min(100,100*120/x.seconds) if x.correct else 0 for x in a if x.seconds>0]
    m=mastery_score(acc(a[-5:]),acc(a),sum(x.quality for x in r)/len(r)*20 if r else None,sum(times)/len(times) if times else None)
    evidence=len({x.question_id for x in a}); obj=db.get(Mastery,(uid,tid)) or Mastery(user_id=uid,topic_id=tid)
    obj.score=m;obj.evidence=evidence;obj.action=next_action(m,evidence);db.add(obj);db.flush();return row(obj)

def schedule_revision(db,uid,tid):
    old=db.scalar(select(Revision).where(Revision.user_id==uid,Revision.topic_id==tid,Revision.quality.is_(None)))
    if old:return old
    obj=Revision(user_id=uid,topic_id=tid,due=str(today()+timedelta(days=1)),stage=0);db.add(obj);db.flush();return obj

def weak(db,uid):
    return sorted([dict(row(m),name=topic(db,m.topic_id).name) for m in user_rows(db,Mastery,uid) if m.score<80],key=lambda x:x['score'])

def syllabus(db,uid):
    ms={m.topic_id:m for m in user_rows(db,Mastery,uid)}; result=[]
    for s in db.scalars(select(Subject).order_by(Subject.id)):
        ts=[]
        for t in db.scalars(select(Topic).where(Topic.subject_id==s.id)):
            m=ms.get(t.id); ts.append(dict(row(t),mastery=m.score if m else None,evidence=m.evidence if m else 0,action=m.action if m else 'not assessed',prerequisites=list(db.scalars(select(Prerequisite.prerequisite_id).where(Prerequisite.topic_id==t.id)))))
        result.append(dict(row(s),topics=ts))
    return result

def plan(db,uid,days=1,regenerate=False):
    p=db.get(Profile,uid).data; start=today(); end=date.fromisoformat(p['exam_date']); all_tasks=user_rows(db,Task,uid)
    # Completed tasks remain immutable; pending tasks are regenerated or rescheduled, not duplicated.
    overdue=[t for t in all_tasks if not t.done and t.day<str(start)]
    for t in overdue: db.delete(t)
    if regenerate:
        for t in all_tasks:
            if not t.done and t.day>=str(start): db.delete(t)
    db.flush(); all_tasks=user_rows(db,Task,uid)
    ms={m.topic_id:m for m in user_rows(db,Mastery,uid)}
    prereq=defaultdict(list)
    for r in db.scalars(select(Prerequisite)):prereq[r.topic_id].append(r.prerequisite_id)
    topics=list(db.scalars(select(Topic).order_by(Topic.subject_id,Topic.id)))
    pending_rev=[r for r in user_rows(db,Revision,uid) if r.quality is None]
    planned=set(); completed={t.topic_id for t in all_tasks if t.done and t.kind=='learn'}
    projected=set(completed)
    for offset in range(days):
        d=start+timedelta(days=offset); day=str(d)
        if d>=end:break
        existing=[t for t in all_tasks if t.day==day]
        if any(not t.done for t in existing):
            planned.update(t.topic_id for t in existing)
            projected.update(t.topic_id for t in existing if t.kind=='learn')
            continue
        remaining=max(0,int(p['daily_hours']*60)-sum(t.minutes for t in existing)); assigned={t.topic_id for t in existing}
        def add(tid,kind,mins):
            nonlocal remaining
            mins=min(remaining,mins)
            if mins<=0:return
            t=Task(user_id=uid,topic_id=tid,day=day,kind=kind,minutes=mins,done=False);db.add(t);remaining-=mins;assigned.add(tid)
        for r in sorted(pending_rev,key=lambda r:r.due):
            if r.due<=day and r.topic_id not in assigned and r.topic_id not in planned and remaining>=10:add(r.topic_id,'revision',20);planned.add(r.topic_id)
        candidates=[t for t in topics if all(pre in projected or (pre in ms and ms[pre].score>=80 and ms[pre].evidence>=5) for pre in prereq[t.id])]
        overdue_ids={t.topic_id for t in overdue}
        candidates.sort(key=lambda t:(t.id not in overdue_ids,t.id in planned,t.id in completed,ms[t.id].score if t.id in ms else 60,t.subject_id,t.id))
        newly_learned=set()
        for t in candidates:
            if remaining<=0:break
            if t.id in assigned or (t.id in ms and ms[t.id].action=='mastered'):continue
            kind='practice' if t.id in ms or t.id in projected else 'learn'
            add(t.id,kind,45);planned.add(t.id)
            if kind=='learn':newly_learned.add(t.id)
        projected.update(newly_learned)
    db.commit();return [dict(row(t),name=topic(db,t.topic_id).name) for t in sorted(user_rows(db,Task,uid),key=lambda t:(t.day,t.id)) if t.day>=str(start) and t.day<str(start+timedelta(days=days))]

def analytics(db,uid):
    a=user_rows(db,Attempt,uid); m=user_rows(db,Mastery,uid); sessions=user_rows(db,StudySession,uid); tasks=user_rows(db,Task,uid)
    answered=[x for x in a if x.answered]; correct=sum(x.correct for x in answered)
    daily=defaultdict(lambda:{'attempted':0,'correct':0,'minutes':0})
    for x in answered:
        day=datetime.fromisoformat(x.created).astimezone(ZoneInfo('Asia/Kolkata')).date().isoformat();daily[day]['attempted']+=1;daily[day]['correct']+=int(x.correct)
    for s in sessions:
        if s.ended:daily[datetime.fromtimestamp(s.started,ZoneInfo('Asia/Kolkata')).date().isoformat()]['minutes']+=round((s.ended-s.started)/60,1)
    streak=0;d=today()
    if str(d) not in daily:d-=timedelta(days=1)
    while str(d) in daily:streak+=1;d-=timedelta(days=1)
    return {'attempted':len(answered),'correct':correct,'accuracy':round(100*correct/len(answered),1) if answered else None,'completion':round(100*len({t.topic_id for t in tasks if t.done and t.kind=='learn'})/len(list(db.scalars(select(Topic.id)))),1),'mastered':sum(x.action=='mastered' for x in m),'minutes':round(sum(v['minutes'] for v in daily.values()),1),'streak':streak,'daily':[dict(date=d,**v) for d,v in sorted(daily.items())],'weak_topics':weak(db,uid),'mastery':[dict(row(x),name=topic(db,x.topic_id).name) for x in m]}

def create_quiz(db,uid,tid=None,count=5,kind='practice',difficulty=None,mistakes=False,question_ids=None,question_type=None,source=None,bookmarked=False):
    if tid:topic(db,tid)
    query=select(Question).where(or_(Question.user_id==None,Question.user_id==uid))
    if tid:query=query.where(Question.topic_id==tid)
    if question_ids is not None:query=query.where(Question.id.in_(question_ids))
    qs=list(db.scalars(query)); attempts=user_rows(db,Attempt,uid); attempted={a.question_id for a in attempts if a.answered}; wrong={a.question_id for a in attempts if a.answered and not a.correct}
    if difficulty:qs=[q for q in qs if q.data['difficulty']==difficulty]
    if question_type:qs=[q for q in qs if q.data['type']==question_type]
    if source=='original':qs=[q for q in qs if q.user_id is None]
    if source=='generated':qs=[q for q in qs if q.user_id==uid]
    if bookmarked:
        saved={b.question_id for b in user_rows(db,Bookmark,uid)}
        qs=[q for q in qs if q.id in saved]
    if mistakes:qs=[q for q in qs if q.id in wrong]
    qs.sort(key=lambda q:(q.id in attempted,q.id));qs=qs[:count]
    if not qs:raise HTTPException(404,'No matching saved questions. Try Any difficulty or a different topic.')
    quiz=Quiz(user_id=uid,question_ids=[q.id for q in qs],kind=kind,deadline=time.time()+len(qs)*120 if kind=='mini-mock' else None);db.add(quiz);db.commit()
    saved={b.question_id for b in user_rows(db,Bookmark,uid)}
    return {'id':quiz.id,'kind':kind,'deadline':quiz.deadline,'requested_count':count,'actual_count':len(qs),'questions':[dict(id=q.id,topic_id=q.topic_id,bookmarked=q.id in saved,**{k:v for k,v in q.data.items() if k not in ('answer','solution','tolerance')}) for q in qs]}

def submit(db,uid,qid,answers,seconds):
    qz=db.get(Quiz,qid)
    if not qz or qz.user_id!=uid:raise HTTPException(404,'Quiz not found')
    if qz.result is not None:return qz.result
    expired=qz.deadline is not None and time.time()>qz.deadline
    if expired:
        draft=db.get(QuizDraft,qid)
        answers=draft.answers if draft else {};seconds=draft.seconds if draft else {}
    details=[]; touched=set(); maxmarks=0
    for question_id in qz.question_ids:
        q=db.get(Question,question_id); key=str(question_id);ans=answers.get(key);answered,correct,mark=score(q.data,ans);maxmarks+=q.data['marks'];touched.add(q.topic_id)
        db.add(Attempt(user_id=uid,quiz_id=qid,question_id=q.id,topic_id=q.topic_id,correct=correct,answered=answered,score=mark,seconds=seconds.get(key,0),response={'answer':ans}));details.append({'id':q.id,'topic_id':q.topic_id,'prompt':q.data['prompt'],'correct':correct,'answered':answered,'score':mark,'answer':q.data['answer'],'solution':q.data['solution'],'response':ans,'type':q.data['type'],'options':q.data.get('options',[]),'marks':q.data['marks'],'source':q.data.get('source','')})
    db.flush(); ms=[]
    for tid in sorted(touched):
        if any(x['topic_id']==tid and x['answered'] for x in details):
            ms.append(update_mastery(db,uid,tid));schedule_revision(db,uid,tid)
    result={'id':qid,'kind':qz.kind,'expired':expired,'score':round(sum(x['score'] for x in details),3),'max_marks':maxmarks,'details':details,'mastery':ms,'negative_marks':round(-sum(min(0,x['score']) for x in details),3),'correct_count':sum(x['correct'] for x in details),'answered_count':sum(x['answered'] for x in details)};qz.result=result
    db.add(Log(user_id=uid,action='evaluate → mastery → revision',status='ok'));db.commit();horizon=max([1]+[(date.fromisoformat(t.day)-today()).days+1 for t in user_rows(db,Task,uid) if not t.done]);plan(db,uid,min(31,horizon),regenerate=True);return result
