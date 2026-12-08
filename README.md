# AI CareerPilot

**An Intelligent AI-Based Job Discovery, Resume Optimization and Career Recommendation Platform**  
Built for college students and freshers using **FastAPI + SQLAlchemy + scikit-learn + PyMuPDF + python-docx + React + TypeScript + Tailwind CSS**.

---

## Core Modules Implemented

1. **AI Job Discovery** — Curated job source adapters, user-provided job description parser (`/api/v1/jobs/ingest`), normalization, deduplication, and multi-filter explorer.
2. **Smart Job Matching** — Multi-factor suitability scoring:
   `M = 0.40 * K + 0.30 * S + 0.20 * P + 0.10 * E`
   (required skill coverage `K`, TF-IDF / optional Sentence-Transformer cosine similarity `S`, project & experience relevance `P`, eligibility compatibility `E`).
3. **Resume Studio** — Generates job-specific resumes strictly from verified candidate profile data (never inventing skills or experience), inline editor, 3 templates, multi-version persistence, and real **PDF** & **DOCX** export.
4. **ATS Analyzer** — Checks keyword coverage, section structure, contact details, formatting, and readability with actionable recommendations and explicit estimate disclaimers.
5. **Skill Gap Coach** — Computes `G = R - C` (required skills minus verified candidate skills) and links curated free external learning resources (no internal quizzes/tests).
6. **Application Tracker** — Tracks `Saved`, `Applied`, `Interview`, and `Rejected` stages, notes, dates, and external portal links (applications are never submitted automatically without user action).
7. **Candidate Profile & Integrations** — PDF/DOCX resume upload & structured extraction, verification & editing tabs, and authorized GitHub/LinkedIn/Portfolio integration settings.

---

## Quick Start (Local Development)

### 1. Backend (FastAPI)

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

- API docs (Swagger UI): `http://127.0.0.1:8000/docs`
- Uses SQLite (`careerpilot.db`) by default for zero-config startup; set `DATABASE_URL` to use PostgreSQL (see `docker-compose.yml`).

### 2. Frontend (React + Vite + TypeScript)

```powershell
cd frontend
npm run dev
```

- App URL: `http://localhost:5173`
- Register a new student account at `/auth?mode=register`, upload a PDF/DOCX resume, and sync live jobs from Remotive & Arbeitnow.

### 3. Docker Compose (Optional PostgreSQL Stack)

```powershell
docker compose up --build
```

---

## Verification & AI Evaluation

Run automated end-to-end API + security isolation tests:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

Run quantitative AI/NLP evaluation metrics (Skill Extraction Precision/Recall/F1, Job Matching Precision@3 & NDCG@3, Factual Resume Guard, ATS Defect Detection):

```powershell
.\backend\.venv\Scripts\python.exe backend\scripts\evaluate_ai.py
```
