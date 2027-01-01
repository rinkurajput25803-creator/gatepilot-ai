import os,tempfile
from pathlib import Path
TEST_DIR=tempfile.TemporaryDirectory(prefix='gatepilot-tests-')
os.environ['DATABASE_URL']='sqlite:///'+str(Path(TEST_DIR.name)/'tests.db')
os.environ['ENABLE_SCHEDULER']='0'
os.environ['GEMINI_API_KEY']=''
os.environ['GEMINI_MODEL']=''

os.environ["AI_PROVIDER"]="offline"
