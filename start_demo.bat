@echo off
title QuickFix Voice AI Repair Agent
cd /d "C:\Users\monum\.gemini\antigravity\scratch\voice-ai-repair-agent"
echo Starting QuickFix Voice AI Repair Agent on http://127.0.0.1:8000 ...
start "" cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:8000"
".venv\Scripts\uvicorn.exe" src.api.app:app --host 127.0.0.1 --port 8000
pause
