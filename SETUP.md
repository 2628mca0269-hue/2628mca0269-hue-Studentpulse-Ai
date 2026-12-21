# Setup (Windows PowerShell)

First: install PostgreSQL, run `CREATE DATABASE studentpulse;`, then set DATABASE_URL and SECRET_KEY in backend/.env. Faculty account: `python create_faculty.py` (inside backend).

Needs Python 3.11+, Node.js 22.12+ and Git.

    python --version
    node --version
    git --version

## Terminal 1: backend (port 8000)

    cd backend
    python -m venv venv
    .\venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    copy .env.example .env
    uvicorn app.main:app --reload --port 8000

## Terminal 2: frontend (port 5173)

    cd frontend
    npm install
    copy .env.example .env
    npm run dev

macOS/Linux: use `python3`, `source venv/bin/activate` and `cp`.
