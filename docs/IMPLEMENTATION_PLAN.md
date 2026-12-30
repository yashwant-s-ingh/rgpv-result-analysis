# RGPV Student Result Analysis System — Implementation Plan

## Architecture Overview
A full-stack academic analytics platform built with **React + Vite + Tailwind CSS + Recharts** on the frontend, **FastAPI + SQLAlchemy + Pydantic + Pandas + NumPy + Scikit-learn + ReportLab** on the backend, and **PostgreSQL** (with SQLite local fallback when PostgreSQL is unavailable).

## Normalized Database Tables (13 Tables)
`colleges`, `branches`, `academic_years`, `semesters`, `grading_schemes`, `users`, `students`, `subjects`, `upload_history`, `examination_results`, `semester_results`, `backlog_records`, `notifications`.

## Execution Phases
1. **Foundation & Project Structure** — directory layout, environment config, PostgreSQL DDL, backend & frontend scaffolding.
2. **Backend Database & ORM Models** — SQLAlchemy 2.0 models, session factory (PostgreSQL + SQLite fallback), idempotent synthetic data seeder (clearly labelled synthetic).
3. **Authentication, RBAC & Security** — bcrypt hashing, JWT tokens, `admin` vs `student` authorization dependencies, strict student data isolation.
4. **RGPV Calculation Engine & Backlog Deduplication** — configurable grading schemes (grade mapping, grade points, credits, external/total pass criteria, regular/supplementary/revaluation resolution, SGPA/CGPA computation, unique student-subject backlog lifecycle).
5. **Flexible CSV/Excel Upload & Validation** — auto-detection + custom column mapping, preview step, missing/duplicate/invalid-mark detection, downloadable error report CSV, safe re-upload upsert.
6. **Analytics, Reports & Optional ML** — dashboard KPIs & 6 charts, subject/semester/backlog/topper/college analytics, 6 downloadable PDF + Excel reports, Scikit-learn risk & weak-subject analyzer with minimum-data guardrails and disclaimers.
7. **React Frontend** — premium SaaS UI (white/light-grey, navy/indigo, green/red/orange), 11-item sidebar, top bar with filters/search/notifications/profile, responsive mobile drawer, all pages wired to live APIs.
8. **Sample Data, Docker, Documentation & Tests** — multi-format synthetic CSV/XLSX samples, `Dockerfile`s & `docker-compose.yml`, Mermaid architecture & ER diagrams, full docs suite, pytest suite.
9. **End-to-End Verification** — install dependencies, run pytest, verify calculations/uploads/RBAC/reports, build frontend, smoke-test live server.

## Note on Local Environment
- Currently detected: Python 3.11 (Homebrew) and Python 3.14; `node`, `npm`, `psql`, and `docker` are not yet installed in the visible PATH.
- All code and Docker configs will be built for full PostgreSQL + React + FastAPI deployment, with local SQLite fallback so the backend and tests can run immediately once Python packages are installed.
