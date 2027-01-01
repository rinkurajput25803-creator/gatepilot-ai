"""Run separately: python tests/browser_smoke.py (requires Playwright and Chromium)."""
import os,sys,tempfile,subprocess,time,shutil
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    env=dict(os.environ,DATABASE_URL='sqlite:///'+str(Path(tmp)/'browser.db'),ENABLE_SCHEDULER='0',GEMINI_API_KEY='',GEMINI_MODEL='',AI_PROVIDER='offline')
    with open(Path(tmp)/'server.log','w+') as log:
        proc=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8765'],cwd=ROOT,env=env,stdout=log,stderr=log)
        try:
            for _ in range(80):
                try:
                    if httpx.get('http://127.0.0.1:8765/api/health').status_code==200:break
                except httpx.HTTPError:time.sleep(.2)
            else:raise RuntimeError('Server failed to start')
            with sync_playwright() as p:
                exe=os.getenv('CHROMIUM_PATH') or shutil.which('chromium')
                browser=p.chromium.launch(executable_path=exe,headless=True,args=['--no-sandbox'] if sys.platform.startswith('linux') else [])
                page=browser.new_page(viewport={'width':1280,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
                page.goto('http://127.0.0.1:8765/')
                page.locator('#email').fill('browser@example.test');page.locator('#password').fill('password1234');page.locator('#register').click();page.locator('#continue').wait_for();assert '/workspace/dashboard/' in page.url;print('PASS browser registration and dashboard route')
                def nav(label,anchor,slug):
                    page.get_by_role('button',name=label,exact=True).click();page.locator(anchor).wait_for();assert f'/workspace/{slug}/' in page.url
                nav('Study Planner','#week','planner');page.locator('#week').click();page.locator('[data-task]').first.wait_for();print('PASS planner UI')
                nav('AI Tutor','#message','tutor');page.locator('#message').fill('Teach me BFS');page.locator('#send').click();page.get_by_text('BFS — curated offline lesson',exact=False).wait_for();print('PASS offline tutor')
                nav('Practice Center','#startQuiz','practice');page.locator('#topic').select_option('search');page.locator('#count').fill('3');page.locator('#startQuiz').click();page.locator('#submitQuiz').wait_for();page.locator('input[type=radio][value="0"]').check();page.locator('#nextQuestion').click();page.locator('input[type=checkbox][value="0"]').check();page.locator('input[type=checkbox][value="1"]').check();page.locator('#nextQuestion').click();page.locator('#natAnswer').fill('15');page.locator('#natAnswer').blur();page.get_by_text('Saved to database',exact=True).wait_for();page.reload();page.locator('[data-resume]').first.click();page.locator('#submitQuiz').wait_for();page.locator('[data-index="2"]').click();assert page.locator('#natAnswer').input_value()=='15';page.locator('#submitQuiz').click();page.get_by_text('2.667',exact=False).first.wait_for();print('PASS assessment resume and scoring')
                nav('Analytics','#printReport','analytics');page.get_by_text('66.7%',exact=True).first.wait_for();print('PASS analytics updates')
                nav('Revision Center','#note','revision');page.locator('#note').fill('Queue = FIFO');page.locator('#addNote').click();page.get_by_text('Queue = FIFO',exact=True).wait_for();print('PASS revision and note storage')
                nav('Knowledge Base','#upload','library');nav('Syllabus Tracker','[data-topic-detail]','syllabus');page.locator('[data-topic-detail]').first.click();page.locator('#topicTutor').wait_for();page.locator('#closeTopic').click();nav('Mock Test','#startQuiz','mock');nav('Settings','#saveProfile','settings');page.locator('#theme').select_option('light');page.locator('#saveProfile').click();page.wait_for_function("document.body.classList.contains('light')");print('PASS remaining pages and theme settings')
                page.reload();page.locator('#saveProfile').wait_for();nav('Revision Center','#note','revision');page.get_by_text('Queue = FIFO',exact=True).wait_for();assert not errors,errors;print('PASS browser reload and no uncaught JS errors');browser.close()
        finally:
            proc.terminate();proc.wait(timeout=10)
