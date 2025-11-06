# AI-powered Mental Health Chatbot

This repository contains a FastAPI-based mental health chatbot backend.

Quick setup (Windows PowerShell):

1. Create and activate a virtual environment
```powershell
python -m venv .venv
# Activate in PowerShell
.\.venv\Scripts\Activate.ps1
```

2. Upgrade pip and install dependencies
```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

3. Ensure your `.env` contains `GOOGLE_API_KEY` if you plan to use Google LLMs.

4. Run the server
```powershell
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

5. Endpoints to test:
- GET /ping
- GET /health
- GET /crisis_keywords

Troubleshooting
- If `uvicorn` is not found, ensure the virtual environment is activated and `uvicorn` is installed.
- If LLM endpoints return messages like `[LLM backend not available: ...]` or `[LLM backend not configured: GOOGLE_API_KEY is missing]`, install and configure the required LLM integration packages and set `GOOGLE_API_KEY` in `.env`.

Notes
- The project uses lazy imports for optional LLM libraries so the API can start even when heavy dependencies are missing. This makes local testing of basic endpoints easier.
- If you want, I can update `requirements.txt` with pinned versions for reproducibility.
