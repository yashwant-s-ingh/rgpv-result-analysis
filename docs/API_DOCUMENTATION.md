# REST API Documentation

Interactive OpenAPI / Swagger UI is automatically served at `http://localhost:8000/docs` when the backend is running.

All endpoints except `/api/health`, `/api/auth/login`, and `/api/auth/register` require `Authorization: Bearer <JWT>`.

## Authentication
- `POST /api/auth/login` — Authenticate with username or email and password; returns JWT & user object.
- `POST /api/auth/register` — Register a student account (auto-links enrollment number if provided).
- `GET /api/auth/me` — Current authenticated user profile.
- `POST /api/auth/change-password` — Update password.

## Students (Role-scoped)
- `GET /api/students` — Search, filter, paginate (Admin: all; Student: own profile only).
- `GET /api/students/{id}` — Student summary (Student restricted to own ID).
- `POST /api/students` — Create student (Admin).
- `PUT /api/students/{id}` — Update student (Admin).
- `DELETE /api/students/{id}` — Delete student & cascade results (Admin).

## Results & Upload
- `GET /api/results/upload/fields` — Canonical field definitions for column mapping (Admin).
- `POST /api/results/upload/preview` — Multipart file + optional `column_mapping_json`; validates without saving (Admin).
- `POST /api/results/upload` — Confirm upload, upsert safely, recalculate SGPA/CGPA/backlogs (Admin).
- `GET /api/results/upload/history` — Upload audit log (Admin).
- `GET /api/results/upload/{id}/errors` — Download validation error report CSV (Admin).
- `POST /api/results/manual` — Add/update a single exam record manually (Admin).
- `GET /api/results` — Filtered subject-level results.
- `GET /api/results/{student_id}` — Detailed transcript, semester history, and backlog timeline.
- `GET /api/results/semester/{semester_num}` — Semester-level SGPA/CGPA snapshots.

## Analytics & Optional ML
- `GET /api/analytics/dashboard` — 8 KPIs + 6 chart series from live DB queries.
- `GET /api/analytics/subjects` — Subject rankings, difficulty index, consistent high-failure flags.
- `GET /api/analytics/backlogs` — Unique backlogs, clearance rate, multiple-pending warnings.
- `GET /api/analytics/semesters` — Semester trends & student improvement/decline cohorts.
- `GET /api/analytics/toppers` — Scheme-isolated rankings (`grading_scheme_id`, `rank_by`, `exclude_with_backlogs`).
- `GET /api/analytics/colleges` — Authorized college comparison (Admin).
- `POST /api/analytics/ml/train` — Train & evaluate Random Forest / Logistic Regression / Decision Tree (Admin).
- `GET /api/analytics/ml/insights/{student_id}` — Personalized trend estimate & study tips.

## Reports (`?format=pdf` or `?format=xlsx`)
- `GET /api/reports/student/{student_id}` — Individual student transcript (Admin or owner).
- `GET /api/reports/semester/{semester_num}` — Semester report (Admin).
- `GET /api/reports/branch/{branch_id}` — Branch report (Admin).
- `GET /api/reports/subjects` — Subject analysis report (Admin).
- `GET /api/reports/backlogs` — Backlog report (Admin).
- `GET /api/reports/college` — College-wide executive report (Admin).

## Master Data & Settings
- `GET /api/masters/overview` — Colleges, branches, academic years, semesters, grading schemes.
- `POST /api/masters/branches`, `/academic-years`, `/colleges`, `/subjects`, `/grading-schemes` (Admin).
- `PUT /api/masters/grading-schemes/{id}` — Updates scheme & recalculates affected students (Admin).
- `GET /api/masters/notifications` & `POST /api/masters/notifications/{id}/read`.
