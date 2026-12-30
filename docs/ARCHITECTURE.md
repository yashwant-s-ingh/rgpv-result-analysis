# System Architecture — RGPV Student Result Analysis System

```mermaid
flowchart TB
    subgraph Client["Frontend Layer (React + Vite + Tailwind + Recharts)"]
        UI_Admin["Admin Workspace\n(11 Modules)"]
        UI_Student["Student Portal\n(Personal Scoped View)"]
        Ctx["AuthContext & FilterContext"]
    end

    subgraph Edge["Reverse Proxy (Nginx / Vite Proxy)"]
        Proxy["/api -> FastAPI :8000"]
    end

    subgraph Backend["Backend Layer (Python FastAPI)"]
        Auth["Auth & RBAC Middleware\n(JWT + bcrypt)"]
        API["REST API Routers\n(auth, students, masters, results, analytics, reports)"]
        Upload["Upload & Column Mapping Service\n(Pandas / OpenPyXL)"]
        Calc["RGPV Calculation Engine\n(Configurable Schemes, SGPA/CGPA)"]
        Backlog["Backlog Deduplication Service\n(Regular / Supp / Reval)"]
        Analytics["Analytics Query Engine"]
        Reports["PDF (ReportLab + Matplotlib)\n& Excel Report Service"]
        ML["Optional ML Module\n(Scikit-learn)"]
    end

    subgraph DB["Persistence Layer"]
        PG["PostgreSQL 16\n(13 Normalized Tables)\nSQLite Fallback for Dev"]
    end

    UI_Admin --> Ctx --> Proxy
    UI_Student --> Ctx --> Proxy
    Proxy --> Auth --> API
    API --> Upload --> Calc
    Calc --> Backlog
    API --> Analytics
    API --> Reports
    API --> ML
    Calc --> PG
    Backlog --> PG
    Analytics --> PG
    Reports --> PG
    ML --> PG
```

## Design Highlights
1. **Strict Separation of Concerns:** API validation (Pydantic), ORM persistence (SQLAlchemy), domain calculations (`calculation_service.py`), analytics (`queries.py`), ML (`predictor.py`), and reporting (`report_service.py`) are cleanly decoupled.
2. **Idempotent Re-Upload Pipeline:** Composite unique constraint `(student_id, subject_id, academic_year_id, semester_id, exam_type, attempt_number)` prevents duplicate exam rows.
3. **Scheme-Isolated Rankings:** `TopperAnalysis` always filters by `grading_scheme_id` so students from incompatible ordinances are never mixed in rankings.
4. **Defense-in-Depth RBAC:** Every protected route verifies the JWT bearer token and enforces role checks server-side; students can never query another student's ID.
