#!/usr/bin/env bash
# Hireflow - Resume Screener and ATS Scorer (macOS / Linux)
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
[ -f .env ] || { cp .env.example .env; echo "Created .env - edit it and paste your Gemini key to enable the chatbot."; }
source .venv/bin/activate
python -m pip install -q -r requirements.txt
echo "Starting Hireflow at http://127.0.0.1:8000  (Ctrl+C to stop)"
(sleep 2; (xdg-open http://127.0.0.1:8000/overview.html || open http://127.0.0.1:8000/overview.html) >/dev/null 2>&1) &
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
