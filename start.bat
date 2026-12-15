@echo off
title HindSOC - SOC Triage Agent with Hindsight Memory
echo Starting HindSOC Backend (http://localhost:8000)...
start "HindSOC Backend" cmd /k "cd /d %~dp0backend && .venv\Scripts\uvicorn.exe app.main:app --reload --port 8000"
timeout /t 2 /nobreak >nul
echo Starting HindSOC Frontend (http://localhost:5173)...
start "HindSOC Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"
echo.
echo HindSOC is launching! Open http://localhost:5173 in your browser.
