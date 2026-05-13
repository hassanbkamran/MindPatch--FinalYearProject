@echo off
title MindPatch Monitoring Agent

set FLASK_URL=http://localhost:5001
set RAILS_URL=http://localhost:3000
set AGENT_API_TOKEN=mindpatch-agent
set CONFIDENCE_THRESHOLD=0.75
set WINDOW_SECONDS=30

echo.
echo  ===================================================
echo   MindPatch Desktop Monitoring Agent
echo   Flask  : %FLASK_URL%
echo   Rails  : %RAILS_URL%
echo   Window : %WINDOW_SECONDS%s
echo  ===================================================
echo.
echo  Make sure Rails + Flask are running in WSL2 first.
echo  (bash start.sh in your WSL2 terminal)
echo.

cd /d "%~dp0"
pip install -q -r requirements.txt
python agent.py

pause
