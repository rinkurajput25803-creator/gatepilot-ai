import fitz,pytest
from fastapi.testclient import TestClient
from app.main import app
from app.learning import mastery_score,next_action,today
from app.questions import score
from datetime import timedelta

@pytest.fixture(scope='module')
def client():
    with TestClient(app) as c:yield c

def account(c,email):
    r=c.post('/api/auth/register',json={'email':email,'password':'testpassword123'});assert r.status_code==201,r.text
    return {'Authorization':'Bearer '+r.json()['token']}
@pytest.fixture(scope='module')
def h(client):return account(client,'student@example.test')

def test_auth(client,h):
    assert client.get('/api/profile').status_code==401
    assert client.get('/api/profile',headers=h).json()['language']=='Hinglish'
    assert client.post('/api/auth/login',json={'email':'student@example.test','password':'wrongpass'}).status_code==401
    assert client.post('/api/auth/login',json={'email':'student@example.test','password':'testpassword123'}).status_code==200

def test_profile_plan(client,h):
    p=client.get('/api/profile',headers=h).json();p['daily_hours']=2;p['exam_date']=str(today()+timedelta(days=50));assert client.put('/api/profile',headers=h,json=p).status_code==200
    r=client.post('/api/planner/generate',headers=h,json={'days':7,'regenerate':True});assert r.status_code==200,r.text
    tasks=r.json();assert tasks
    for day in {t['day'] for t in tasks}:assert sum(t['minutes'] for t in tasks if t['day']==day)<=120
    r2=client.post('/api/planner/generate',headers=h,json={'days':7});assert [t['id'] for t in r2.json()]==[t['id'] for t in tasks]
    assert client.put('/api/planner/tasks/'+str(tasks[0]['id']),headers=h,json={'done':True}).status_code==200
    assert client.get('/api/revision/due',headers=h).json()

def test_scoring():
    mc={'type':'MCQ','answer':1,'marks':2};ms={'type':'MSQ','answer':[0,2],'marks':2};nat={'type':'NAT','answer':2.5,'marks':1,'tolerance':.01}
    assert score(mc,0)==(True,False,-2/3);assert score(mc,None)==(False,False,0);assert score(mc,1)==(True,True,2)
    assert score(ms,[2,0])==(True,True,2);assert score(ms,[0])==(True,False,0);assert score(ms,[0,0,2])==(True,False,0)
    assert score(nat,2.505)==(True,True,1);assert score(nat,'nan')==(True,False,0)

def test_mastery():
    assert mastery_score(100,0,50,100)==65;assert mastery_score(80,80)==80;assert mastery_score()==0
    assert next_action(100,1)=='collect evidence';assert next_action(95,5)=='mastered';assert next_action(20,10)=='relearn'

def test_agent_and_quiz_loop(client,h):
    r=client.post('/api/agent/run',headers=h,json={'message':'Teach me BFS','topic_id':'search'});assert r.status_code==200,r.text;assert 'curated offline lesson' in r.json()['answer']
    r=client.post('/api/agent/run',headers=h,json={'message':'test me','topic_id':'search'});assert r.status_code==200,r.text;assert r.json()['route']=='questions';q=r.json()['quiz'];assert len(q['questions'])==3;assert all('answer' not in x and 'solution' not in x for x in q['questions'])
    qs=q['questions'];b={'quiz_id':q['id'],'answers':{str(qs[0]['id']):0,str(qs[1]['id']):[0,1],str(qs[2]['id']):15},'seconds':{str(x['id']):40 for x in qs}}
    r=client.post('/api/quiz/submit',headers=h,json=b);assert r.status_code==200,r.text;res=r.json();assert res['score']==2.667;assert res['mastery'][0]['topic_id']=='search';assert res['mastery'][0]['evidence']==3;assert client.post('/api/quiz/submit',headers=h,json=b).json()==res
    assert client.get('/api/analytics',headers=h).json()['attempted']==3;assert len(client.get('/api/mistakes',headers=h).json())==1
    rev=next(x for x in client.get('/api/revision/due',headers=h).json() if x['topic_id']=='search');n=client.post('/api/revision/complete',headers=h,json={'id':rev['id'],'quality':4});assert n.status_code==200,n.text;assert n.json()['next']['due']==str(today()+timedelta(days=3))
    assert client.post('/api/agent/chat',headers=h,json={'message':'weak topics'}).json()['route']=='weakness'
    assert client.post('/api/agent/chat',headers=h,json={'message':'progress report'}).json()['route']=='report'
    assert client.post('/api/agent/chat',headers=h,json={'message':'Teach me matrix decomposition'}).status_code==200

def test_document_isolation(client,h):
    doc=fitz.open();p=doc.new_page();p.insert_text((70,80),'Eigenvectors preserve their direction under a linear transformation.');pdf=doc.tobytes();doc.close()
    r=client.post('/api/documents/upload',headers=h,files={'file':('notes.pdf',pdf,'application/pdf')});assert r.status_code==200,r.text;did=r.json()['id']
    r=client.post('/api/documents/chat',headers=h,json={'message':'eigenvectors'});assert r.status_code==200;assert r.json()['sources'][0]['page']==1
    other=account(client,'other@example.test');assert client.get('/api/documents',headers=other).json()==[];assert client.post('/api/documents/chat',headers=other,json={'message':'eigenvectors'}).json()['sources']==[];assert client.delete(f'/api/documents/{did}?confirm=true',headers=other).status_code==404
    assert client.delete(f'/api/documents/{did}',headers=h).status_code==400;assert client.delete(f'/api/documents/{did}?confirm=true',headers=h).status_code==200
    assert client.post('/api/documents/upload',headers=h,files={'file':('bad.pdf',b'not a pdf','application/pdf')}).status_code==415

def test_note_and_restart(client,h):
    r=client.post('/api/memory',headers=h,json={'content':'BFS uses a queue'});assert r.status_code==201;mid=r.json()['id'];assert client.put(f'/api/memory/{mid}',headers=h,json={'content':'BFS uses a FIFO queue'}).status_code==200
    with TestClient(app) as restarted:
        assert restarted.get('/api/memory',headers=h).json()[0]['content']=='BFS uses a FIFO queue';assert restarted.get('/api/analytics',headers=h).json()['attempted']==3
        assert restarted.get('/api/agent/history',headers=h).json();assert restarted.post('/api/agent/run',headers=h,json={'message':'continue learning'}).status_code in (200,503)
    assert client.delete(f'/api/memory/{mid}?confirm=true',headers=h).status_code==200

def test_mock_sessions_and_ui(client,h):
    q=client.post('/api/mock/start',headers=h,json={'count':4}).json();assert q['deadline'];r=client.post('/api/mock/submit',headers=h,json={'quiz_id':q['id']});assert r.status_code==200;assert len(client.get('/api/mock/history',headers=h).json())==1
    s=client.post('/api/session/start',headers=h,json={'topic_id':'search'}).json();assert client.get('/api/session/active',headers=h).json()['id']==s['id'];assert client.post(f"/api/session/{s['id']}/end",headers=h).status_code==200
    assert client.get('/').status_code==200;assert 'GATEPilot AI' in client.get('/').text;assert client.get('/app.js').status_code==200;assert client.get('/styles.css').status_code==200
    assert client.get('/openapi.json').status_code==200

def test_expanded_bank_and_offline_lessons(client,h):
    from app.curriculum import CONTENT,extra_bank
    from app.db import Session,Question
    from app.seed import seed
    from sqlalchemy import select
    with Session() as db:
        n=len(list(db.scalars(select(Question))))
        seed(db);assert len(list(db.scalars(select(Question))))==n
        assert n==29+len(list(extra_bank()))
    assert len(CONTENT)==27
    r=client.post('/api/quiz/generate',headers=h,json={'topic_id':'logic','count':10,'difficulty':'medium'});assert r.status_code==200,r.text
    q=r.json();assert q['actual_count']==10 and all(x['difficulty']=='medium' and 'answer' not in x for x in q['questions'])
    r=client.post('/api/quiz/generate',headers=h,json={'topic_id':'logic','count':30,'difficulty':'hard'});assert r.json()['actual_count']==2
    for tid in ('logic','matrix','nn','verbal'):
        r=client.post('/api/agent/chat',headers=h,json={'message':'Teach this topic','topic_id':tid});assert r.status_code==200 and r.json()['mode']=='curated offline lesson'
    assert client.get('/api/ai/status',headers=h).json()['configured'] is False

def test_local_provider_contract(monkeypatch):
    from app.ai import provider,provider_name
    from app.questions import QuestionData
    import httpx
    monkeypatch.setenv('AI_PROVIDER','ollama');monkeypatch.setenv('OLLAMA_MODEL','test-local-model')
    assert provider_name()=='ollama'
    def post(self,url,json):
        assert url=='http://127.0.0.1:11434/api/chat' and json['stream'] is False and 'format' in json
        return httpx.Response(200,json={'message':{'content':'[]'}},request=httpx.Request('POST',url))
    monkeypatch.setattr(httpx.Client,'post',post)
    assert provider().complete('practice',schema=list[QuestionData])=='[]'
    def fail(*args,**kwargs):raise httpx.ConnectError('offline')
    monkeypatch.setattr(httpx.Client,'post',fail)
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as e:provider().complete('practice')
    assert e.value.status_code==503

def test_generated_selection_and_validation(client,h,monkeypatch):
    import app.ai as ai,json
    from app.questions import QuestionData
    class Fake:
        def complete(self,*args,**kwargs):return json.dumps([QuestionData(type='NAT',prompt='What is 2 plus 7?',answer=9,solution='2+7=9',difficulty='medium').model_dump()])
    monkeypatch.setattr(ai,'provider',lambda:Fake())
    r=client.post('/api/quiz/generate',headers=h,json={'topic_id':'logic','count':1,'difficulty':'medium','ai':True});assert r.status_code==200,r.text
    assert r.json()['questions'][0]['prompt']=='What is 2 plus 7?'
    assert 'not independently verified' in r.json()['questions'][0]['source']
    r=client.post('/api/quiz/generate',headers=h,json={'topic_id':'logic','count':1,'difficulty':'hard','ai':True});assert r.status_code==502


def test_theme_and_release_assets(client,h):
    tasks=client.get('/api/planner/all',headers=h).json()
    response=client.put('/api/profile/theme',headers=h,json={'theme':'light'})
    assert response.status_code==200 and response.json()['theme']=='light'
    assert client.get('/api/planner/all',headers=h).json()==tasks
    assert client.get('/api/profile',headers=h).json()['theme']=='light'
    assert client.put('/api/profile/theme',headers=h,json={'theme':'invalid'}).status_code==422
    assert client.put('/api/profile/theme',json={'theme':'dark'}).status_code==401
    assert client.get('/api/health').json()['version']=='0.4.0'
    assert client.get('/favicon.svg').status_code==200
    assert 'hero-countdown' in client.get('/styles.css').text
    assert 'quiz-palette' in client.get('/assessment.js').text

def test_workspace_routes_and_health(client,h):
    for slug in ['dashboard','tutor','planner','syllabus','practice','mock','analytics','revision','library','settings']:
        res=client.get(f'/workspace/{slug}/');assert res.status_code==200;assert f'data-route="{slug}"' in res.text
        assert client.get(f'/pages/{slug}.js').status_code==200
    res=client.get('/ready');assert res.json()['database']=='connected';assert len(res.headers['X-Request-ID'])==24;assert res.headers['X-Content-Type-Options']=='nosniff'
    assert client.get('/api/questions',headers=h).headers['Cache-Control']=='no-store'

def test_question_filters_bookmarks_and_privacy(client,h):
    bank=client.get('/api/questions?topic_id=logic&question_type=MCQ',headers=h).json();assert bank and all(q['type']=='MCQ' and 'answer' not in q and 'solution' not in q for q in bank)
    q=bank[0];i=q['id'];assert client.put(f'/api/questions/{i}/bookmark',headers=h,json={'bookmarked':True}).status_code==200
    other=account(client,'bookmark-other@example.test');assert client.get('/api/questions?bookmarked=true',headers=other).json()==[]
    qs=client.get('/api/questions?bookmarked=true',headers=h).json();assert any(x['id']==i for x in qs)
    r=client.post('/api/quiz/generate',headers=h,json={'topic_id':'logic','question_type':'MCQ','bookmarked':True,'source':'original','count':5});assert r.status_code==200;assert r.json()['actual_count']==1
    assert client.put(f'/api/questions/{i}/bookmark',headers=h,json={'bookmarked':False}).json()=={'bookmarked':False}

def test_persisted_drafts_deadline_and_cross_account(client,h):
    from app.db import Session,Quiz
    import time
    q=client.post('/api/mock/start',headers=h,json={'topic_id':'search','count':3}).json();qid=q['id'];a=q['questions'][0]['id']
    body={'answers':{str(a):1},'seconds':{str(a):9},'review':[a],'visited':[a]}
    assert client.put(f'/api/quiz/{qid}/draft',headers=h,json=body).status_code==200
    other=account(client,'draft-other@example.test');assert client.get(f'/api/quiz/{qid}',headers=other).status_code==404;assert client.put(f'/api/quiz/{qid}/draft',headers=other,json=body).status_code==404
    assert client.put(f'/api/quiz/{qid}/draft',headers=h,json={**body,'visited':[999999]}).status_code==422
    with TestClient(app) as restarted:
        saved=restarted.get(f'/api/quiz/{qid}',headers=h).json();assert saved['draft']['answers']==body['answers'];assert saved['draft']['review']==[a];assert all('answer' not in x for x in saved['questions'])
    with Session() as db:
        db.get(Quiz,qid).deadline=time.time()-20;db.commit()
    assert client.put(f'/api/quiz/{qid}/draft',headers=h,json={'answers':{str(a):0}}).status_code==409
    result=client.get(f'/api/quiz/{qid}',headers=h).json()['result'];assert result['expired'] and result['answered_count']==1 and result['details'][0]['response']==1
    assert client.get(f'/api/quiz/results/{qid}',headers=h).json()==result
    assert client.get(f'/api/quiz/results/{qid}',headers=other).status_code==404
    assert qid not in [x['id'] for x in client.get('/api/quiz/active',headers=h).json()]

def test_topic_details_and_manual_revision(client,h):
    t=client.get('/api/topics/search',headers=h).json();assert 'structures' in t['prerequisites'];assert 'evidence' in t
    first=client.post('/api/revision/schedule',headers=h,json={'topic_id':'eigen'}).json();second=client.post('/api/revision/schedule',headers=h,json={'topic_id':'eigen'}).json();assert first['id']==second['id']

def test_flashcards_review_and_isolation(client,h):
    f=client.post('/api/revision/flashcards',headers=h,json={'front':'Queue order?','back':'FIFO'});assert f.status_code==201;f=f.json();i=f['id']
    other=account(client,'flash-other@example.test');assert client.get('/api/revision/flashcards',headers=other).json()==[]
    assert client.post(f'/api/revision/flashcards/{i}/review',headers=other,json={'recalled':True}).status_code==404
    n=client.post(f'/api/revision/flashcards/{i}/review',headers=h,json={'recalled':True}).json();assert n['due']==str(today()+timedelta(days=1));assert n['stage']==1
    assert client.post(f'/api/revision/flashcards/{i}/review',headers=h,json={'recalled':True}).status_code==409
    assert any(x['id']==i for x in client.get('/api/export',headers=h).json()['flashcards'])
    assert client.delete(f'/api/revision/flashcards/{i}',headers=h).status_code==400
    assert client.delete(f'/api/revision/flashcards/{i}?confirm=true',headers=h).status_code==200

def test_notifications_and_report(client,h):
    f=client.post('/api/revision/flashcards',headers=h,json={'front':'A?','back':'B'}).json()
    ns=client.post('/api/notifications/trigger-check',headers=h).json();assert ns and any('flashcards due' in x['message'] for x in ns)
    ns2=client.post('/api/notifications/trigger-check',headers=h).json();assert [x['id'] for x in ns]==[x['id'] for x in ns2]
    i=next(x['id'] for x in ns if 'flashcards due' in x['message']);assert client.put(f'/api/notifications/{i}/read',headers=h).json()['read']
    other=account(client,'reminder-other@example.test');assert client.get('/api/notifications',headers=other).json()==[];assert client.put(f'/api/notifications/{i}/read',headers=other).status_code==404
    r=client.get('/api/analytics/report',headers=h).json();assert len(r['subjects'])==8 and r['summary']['attempted']==client.get('/api/analytics',headers=h).json()['attempted'];assert r['mode']=='deterministic report'
    assert client.get('/api/analytics/report',headers=other).json()['summary']['attempted']==0
    client.delete(f"/api/revision/flashcards/{f['id']}?confirm=true",headers=h)
