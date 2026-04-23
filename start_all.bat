#!/bin/bash

echo "🚀 Starting AI Travel Planner..."

# --- Start Ollama ---
echo "Starting Ollama..."
start cmd.exe /k "ollama serve"

sleep 5

# --- Load model (optional but useful) ---
echo "Loading LLM model..."
start cmd.exe /k "ollama run phi3"

sleep 5

# --- Start FastAPI ---
echo "Starting FastAPI..."
start cmd.exe /k "python -m uvicorn app:app --reload"

sleep 5

# --- Start n8n ---
echo "Starting n8n..."
start cmd.exe /k "npx n8n"

sleep 5

# --- Start Streamlit ---
echo "Starting UI..."
start cmd.exe /k "streamlit run ui.py"

echo "✅ All services started!"
echo "👉 Open: http://localhost:8501"