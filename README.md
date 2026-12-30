# RGPV Student Result Analysis System

A full-stack academic analytics and performance intelligence platform designed for engineering students and colleges affiliated with **Rajiv Gandhi Proudyogiki Vishwavidyalaya (RGPV)**, Madhya Pradesh, India.

> **Synthetic Data Notice:** All seeded sample records and files in `database/sample_data/` are clearly labelled **SYNTHETIC** data created solely for testing and demonstration. They do **not** represent official RGPV student results.

---

## Key Features

- **Role-Based Access Control (JWT + bcrypt):** Separate **Admin** and **Student** workspaces. Students can strictly access only their own records, insights, and downloadable reports.
- **Database-Driven Admin Dashboard:** 8 real-time KPI cards and 6 interactive Recharts visualizations (Pass/Fail pie, Branch performance, Semester SGPA/CGPA trend, Subject averages, SGPA distribution, Backlog distribution) + authorized multi-college comparison.
- **Flexible CSV/Excel Result Uploader:** Auto-detects synonyms across different RGPV sheet formats, provides a manual column-mapping step, live validation preview (missing values, duplicates, invalid marks), downloadable error CSV report, and idempotent re-upload upsert.
- **Configurable RGPV Grading & Calculation Engine:** Stores grade scales, grade points, credits, passing thresholds (total & external), rounding rules, and CGPA method (`credit_weighted` or `sgpa_average`) in the database—never hardcoded. Handles theory, practical, supplementary, and revaluation records.
- **Deduplicated Backlog Tracking:** Maintains a unique `(student_id, subject_id)` lifecycle record so supplementary attempts update status (`PENDING` → `CLEARED`) without ever double-counting backlogs.
- **Subject, Semester & Topper Analysis:** Difficulty ranking, consistent high-failure detection, improved/declining/consistent student trajectories, and **scheme-isolated rankings** (never mixes incomparable grading schemes).
- **Downloadable PDF & Excel Reports:** All 6 report types exported directly from live database queries with embedded Matplotlib charts.
- **Optional AI/ML Performance Intelligence:** Scikit-learn (`Random Forest`, `Logistic Regression`, `Decision Tree`) module with train/test metrics, feature importance, weak-subject detection, personalized study suggestions, minimum-data guardrails, and clear synthetic/uncertainty disclaimers.

---

## Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend | React 18, Vite, Tailwind CSS, Recharts, Lucide React, React Router |
| Backend | Python 3.11+, FastAPI, SQLAlchemy 2.0, Pydantic v2, Pandas, NumPy |
| ML & Reports | Scikit-learn, ReportLab, Matplotlib, OpenPyXL |
| Auth & Security | JWT (`PyJWT`), `bcrypt` password hashing, RBAC |
| Database | PostgreSQL 16 (production/Docker) with automatic SQLite fallback for local testing |
| Deployment | Docker, Docker Compose, Nginx |

---

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/          # REST routers (auth, students, masters, results, analytics, reports)
│   │   ├── analytics/    # Live DB analytics queries
│   │   ├── database/     # Engine, session, synthetic seed
│   │   ├── ml/           # Optional Scikit-learn module
│   │   ├── models/       # Normalized SQLAlchemy ORM models (13 tables)
│   │   ├── schemas/      # Pydantic v2 schemas
│   │   ├── services/     # SGPA/CGPA engine, flexible uploader, PDF/Excel reports
│   │   ├── utils/        # Config, bcrypt, JWT, RBAC guards
│   │   └── main.py       # FastAPI entrypoint
│   ├── tests/            # pytest unit & integration tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/   # Reusable UI cards, badges, banners, states
│   │   ├── context/      # AuthContext, FilterContext
│   │   ├── layouts/      # Responsive sidebar (11 items) & top navbar
│   │   ├── pages/        # All application pages
│   │   └── services/     # Fetch API client & file downloader
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── database/
│   ├── schema/schema.sql # Normalized PostgreSQL DDL
│   └── sample_data/      # Clearly labelled synthetic CSV samples
├── docs/                 # Architecture, ER, API, User Manual, Testing, FYP Report
├── .env.example
└── docker-compose.yml
```

---

## Demo Credentials (Synthetic Seed)

| Role | Username | Password |
| --- | --- | --- |
| **Admin** | `admin` | `Admin@123` |
| **Student** | `student` | `Student@123` |

---

## Running Locally

### Option A: Docker Compose (Recommended — PostgreSQL 16 + FastAPI + React/Nginx)

```bash
cp .env.example .env
docker compose up --build
```
- Frontend: http://localhost:3000
- Backend API Docs (Swagger UI): http://localhost:8000/docs

### Option B: Local Development (Backend + Frontend)

**1. Backend**
```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# Uses PostgreSQL if DATABASE_URL is set, otherwise creates backend/rgpv_results.db (SQLite)
uvicorn app.main:app --reload --port 8000
```

**2. Frontend**
```bash
cd frontend
npm install
npm run dev
```
- Frontend Dev Server: http://localhost:5173 (proxies `/api` to `http://localhost:8000`)

**3. Running Tests**
```bash
cd backend
pytest -v
```

---

## Documentation Index

- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Database ER Diagram & Schema](docs/ER_DIAGRAM.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [User Manual](docs/USER_MANUAL.md)
- [Testing Documentation](docs/TESTING.md)
- [Final-Year Project Report Guide](docs/FINAL_YEAR_PROJECT_REPORT.md)
