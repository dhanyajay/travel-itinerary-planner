@echo off
echo ====================================================
echo   LAUNCHING TRAVEL AGENT ECOSYSTEM
echo ====================================================

:: 1. Start Ollama
echo [1/4] Starting Ollama...
start "Ollama" cmd /k "ollama serve"

:: 2. Start local n8n
echo [2/4] Starting n8n...
start "n8n" cmd /k "n8n start"

:: 3. Start FastAPI Backend
echo [3/4] Starting FastAPI...
start "FastAPI" cmd /k "python -m uvicorn app:app --reload --port 8000"

:: 4. Start Streamlit UI
echo [4/4] Starting Streamlit...
start "Streamlit" cmd /k "python -m streamlit run ui.py"

:: 5. Open Browser Links
echo [5/5] Opening Dashboards...
timeout /t 10
start http://localhost:5678
start http://localhost:8000/docs

echo ----------------------------------------------------
echo ALL SYSTEMS ONLINE
echo n8n: http://localhost:5678
echo API: http://localhost:8000/docs
echo UI:  http://localhost:8501
echo ====================================================
pause