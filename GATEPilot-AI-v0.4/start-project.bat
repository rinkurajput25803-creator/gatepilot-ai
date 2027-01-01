@echo off
setlocal
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
 echo Install dependencies first using the README instructions.
 pause
 exit /b 1
)
echo GATEPilot AI: http://127.0.0.1:8000
echo Open that address in your browser after startup.
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
