@echo off
title Travel Planner Master Starter

echo [1/4] Starting Ollama (Phi3)...
:: Using 'start /min' runs it minimized so it doesn't clutter your screen
start /min "Ollama" cmd /k "ollama serve"
timeout /t 5

echo [2/4] Starting FastAPI Backend...
start "FastAPI" cmd /k "python -muvicorn app:app --reload"
timeout /t 3

echo [3/4] Starting n8n...
start "n8n" cmd /k "n8n start"
timeout /t 5

echo [4/4] Starting Streamlit...

start "Streamlit" cmd /k "python -mstreamlit run ui.py"
timeout /t 5

echo [Final Step] Force opening browser tabs...
start http://localhost:8501
start http://localhost:5678
start http://127.0.0.1:8000/docs

echo.
echo ==========================================
echo All services launched! 
echo If a page didn't load, wait 5 seconds and refresh.
echo ==========================================
pause