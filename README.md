# IntelliHire – AI-Powered Recruitment Management System

IntelliHire is a full-stack Applicant Tracking System (ATS) and AI recruitment platform that automates PDF resume extraction, NLP skill/entity parsing, semantic job–candidate matching, candidate ranking, interview management, and hiring analytics.

## Tech Stack
- **Frontend**: React 18, Vite, TypeScript, Tailwind CSS, Shadcn UI, Recharts, Lucide Icons
- **Backend**: Python FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL (with SQLite dev/test fallback), JWT Authentication (`PyJWT` + `bcrypt`)
- **AI / ML**: PyMuPDF (`fitz`), spaCy NLP (`EntityRuler` + NER), Sentence Transformers (`all-MiniLM-L6-v2`), Python weighted candidate ranking engine

## Project Structure
- `backend/`: FastAPI application, SQLAlchemy ORM models, Alembic migrations, AI/ML pipeline (`app/ai/`), REST API (`/api/v1`), and pytest suite (`tests/`)
- `frontend/`: React + Vite + Tailwind + Shadcn UI application with role-based dashboards for Admin, Recruiter, and Candidate
- `docker-compose.yml`: PostgreSQL 16 service configuration

## Quick Start

### 1. Database (PostgreSQL via Docker or Local)
```bash
copy .env.example .env
docker compose up -d
```
*(If PostgreSQL is not running and `DATABASE_URL` is unset, the backend defaults to a local SQLite database `backend/intellihire.db` so you can run and test immediately.)*

### 2. Backend Setup
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r backend\requirements.txt
python -m spacy download en_core_web_sm
```

Run database migrations and start the API:
```bash
cd backend
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
API docs are available at `http://127.0.0.1:8000/docs`.

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

## Optional Demo Seeding
Set `SEED_ADMIN_PASSWORD`, `SEED_RECRUITER_PASSWORD`, and `SEED_CANDIDATE_PASSWORD` in `.env` before first startup to auto-seed sample Admin (`admin@intellihire.ai`), Recruiter (`recruiter@intellihire.ai`), and Candidate (`alex.chen@example.com`) accounts along with sample jobs and resumes.

## Resume Matching
Matching combines semantic skill similarity, required/preferred skill coverage, experience, and education. Weights are configurable with `MATCH_WEIGHT_SEMANTIC` (default `0.30`), `MATCH_WEIGHT_SKILLS` (`0.35`), `MATCH_WEIGHT_EXPERIENCE` (`0.20`), and `MATCH_WEIGHT_EDUCATION` (`0.15`); they are normalized at scoring time, and must not all be zero. Candidate names, contact details, and raw resume text are excluded from score inputs. Scores are advisory and do not automatically reject applicants.

The authenticated API supports `POST /api/v1/matching/analyze` with `job_id` and `resume_id`, `POST /api/v1/matching/score` to calculate and persist a score, `POST /api/v1/matching/jobs/{job_id}/rank` to rank applicants, and `GET /api/v1/matching/results/{job_id}/{resume_id}` to retrieve the latest saved analysis. Apply Alembic migrations with `alembic upgrade head` before using the persisted result endpoint.

## Running Tests
```bash
.venv\Scripts\python.exe -m pytest backend\tests -v
cd frontend && npm run build
```
