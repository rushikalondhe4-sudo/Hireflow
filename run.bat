@echo off
rem Hireflow - Resume Screener and ATS Scorer (Windows)
cd /d "%~dp0"
if not exist .venv (
  echo Creating virtual environment...
  py -m venv .venv || python -m venv .venv
)
if not exist .env (
  copy /y .env.example .env >nul
  echo Created .env - open it in Notepad and paste your Gemini key to enable the chatbot.
)
call .venv\Scripts\activate
python -m pip install -q -r requirements.txt
echo.
echo Starting Hireflow at http://127.0.0.1:8000  (press Ctrl+C to stop)
start "" http://127.0.0.1:8000/overview.html
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
pause
