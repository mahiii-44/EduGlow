# EduGlow
AI-powered Tamil Nadu State Board learning platform (Classes 1–12).

## Project status
This ZIP contains the initial project scaffold (Phase 2), not the complete production platform.
Features such as verified syllabus content, authentication, RAG, quizzes, admin tools and deployment will be implemented and tested phase by phase.

## Requirements
- Node.js 20+
- Python 3.11+
- Git
- VS Code

## Frontend
```bash
cd frontend
npm install
npm run dev
```
Open the local URL printed by Vite.

## Backend
Open another terminal:
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Backend health check: http://127.0.0.1:8000/health
API docs: http://127.0.0.1:8000/docs

## Environment
Copy `backend/.env.example` to `backend/.env` and add credentials only when the relevant integration is implemented. Never commit `.env`.

## Next phases
1. Install and verify dependencies.
2. Build the premium responsive UI.
3. Add syllabus-backed content and backend features incrementally.
