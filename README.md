# StudentPulse AI

AI-Powered Student Success, Skill Analysis, and Career Readiness Platform built with **React (Vite)**, **Python FastAPI**, **PostgreSQL**, deterministic rule-based Python scoring (**zero machine learning**), and the **Google Gemini API** (`google-genai` SDK).

## Architecture
- **Presentation Layer (`frontend/`):** React 19, Vite, Bootstrap 5, Axios, Recharts, Lucide React.
- **Application Layer (`backend/app/`):** FastAPI, Pydantic v2, SQLAlchemy 2.x, JWT (`pyjwt`), `hashlib.scrypt` password hashing, Google Gen AI SDK (`gemini_service.py`).
- **Data Layer (PostgreSQL):** `users`, `student_profiles`, `student_skills`, `assessments`, `projects`, `certifications`, `action_plan_tasks`, `interview_sessions`, `readiness_history`.
- **Two Dashboards Only:**
  1. **Student Dashboard** — Overview, Skills & Gaps, Evidence (Projects/Certifications/Assessments), Action Plan, Interview Prep, AI Assistant, Profile.
  2. **Faculty / Placement Dashboard** — Cohort KPIs, Top Skill Gaps chart, Students Requiring Improvement, search & readiness filters, individual performance details.

## Scoring Formula (Deterministic Python Only)
- **Skill Gap:** `max(0, Required Score - Current Score)` (normalized `0–100`, weighted by role skill importance).
- **Overall Readiness:** `50%` Technical Skills + `20%` Projects + `10%` Certifications + `10%` Assessments + `10%` Interview Prep.

## Local Setup & Run Instructions

### 1. Backend 
```bash
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install google-genai
copy .env.example .env   # Fill in DATABASE_URL, SECRET_KEY, and GEMINI_API_KEY
python create_faculty.py # Create faculty/placement login account(s)
python seed_demo.py      # Optional: seed 4 labeled demo students
uvicorn app.main:app --reload

API docs: http://127.0.0.1:8000/docs

## 2. Frontend
cd frontend
npm install
copy .env.example .env
npm run dev

App UI: http://localhost:5173

End-to-End Demo Flow
Register or log in as a Student.
Complete Profile, select a Career Goal, and add Skills.
Add Projects, Certifications (with clickable URLs), and Assessments.
Review Overview (KPIs, Recharts comparison chart, Readiness Pillars).
Use AI Assistant (Explain My Gaps, Suggest Roles, Chat) and Generate 4-Week AI Plan.
Practice questions in Interview Prep and inspect structured Gemini feedback.
Log out and sign in as Faculty to monitor cohort readiness, skill-gap distribution, and individual student details.

---

### Final ESE Pre-Demo Checklist
- Update `requirements.txt` after installing `google-genai` (`pip freeze` or add `google-genai` line).
- Confirm `.env` is listed in `.gitignore` so neither `SECRET_KEY`, `DATABASE_URL`, nor `GEMINI_API_KEY` is pushed to GitHub.
- Test these edge cases once before your demo:
  - Student tries to hit `GET /api/students` or `GET /api/faculty/overview` → returns **`403`**.
  - Registering a duplicate email → returns **`409`**.
  - Wrong password → returns **`401`**.
  - Missing/invalid `GEMINI_API_KEY` → returns **`503`/`502`** error banner instead of faking AI text.
  - Project/certification URLs open cleanly in a new tab.

You’ve now built and integrated the complete end-to-end **StudentPulse AI** ESE application with React, FastAPI, PostgreSQL, deterministic Python skill-gap analysis, Google Gemini AI, and exactly two dashboards. If you hit any runtime error while testing `seed_demo.py` or a Gemini endpoint, paste the error message here and we’ll fix it immediately!
