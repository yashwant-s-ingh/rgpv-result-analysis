# Final-Year Project Report Summary — RGPV Student Result Analysis System

## 1. Abstract
The **RGPV Student Result Analysis System** is a full-stack academic analytics and decision-support web platform built for engineering colleges affiliated with Rajiv Gandhi Proudyogiki Vishwavidyalaya (RGPV), Bhopal. It automates ingestion of heterogeneous CSV/Excel examination sheets, enforces configurable grading regulations, eliminates duplicate backlog counting across supplementary attempts, delivers interactive visual analytics, exports publication-ready PDF/Excel reports, and integrates an optional Scikit-learn early-warning module with strict transparency guardrails.

## 2. Problem Statement
Engineering departments commonly receive result data in inconsistent spreadsheets and manually calculate pass percentages, topper lists, subject failure rates, and backlogs. This manual workflow is error-prone, struggles with supplementary/revaluation reconciliation, risks mixing incompatible academic schemes in rankings, and lacks student-level privacy controls.

## 3. Objectives
1. Normalize examination data into a relational PostgreSQL schema supporting multiple colleges, branches, semesters, academic years, and grading schemes.
2. Provide flexible column mapping and row-level validation before database insertion.
3. Implement configurable SGPA/CGPA calculations and accurate backlog lifecycle deduplication.
4. Enforce role-based access control (Admin vs Student) using JWT and bcrypt.
5. Deliver interactive analytics, scheme-isolated rankings, and downloadable PDF/Excel reports.
6. Provide optional, ethically framed ML decision support with clear accuracy metrics and disclaimers.

## 4. Methodology & System Modules
- **Data Layer:** 13 normalized tables (`database/schema/schema.sql`).
- **Domain Engine:** `calculation_service.py` (SGPA, CGPA, grade mapping, effective-attempt resolution, backlog sync).
- **Ingestion Pipeline:** `upload_service.py` (synonym-based header auto-mapping, preview validation, error CSV, safe upsert).
- **Analytics & Reporting:** `queries.py` + `report_service.py` (ReportLab + Matplotlib + OpenPyXL).
- **ML Module:** `predictor.py` (Random Forest, Logistic Regression, Decision Tree with minimum-sample check and non-leaking features).
- **Presentation Layer:** React 18 + Vite + Tailwind CSS + Recharts responsive dashboard.

## 5. Limitations & Future Scope
- Official university result sheets vary across academic ordinances; administrators must verify scheme mappings in Settings before official reporting.
- Future extensions: automated PDF marksheet OCR parsing, email/SMS alerts for backlog deadlines, institutional SSO integration, and multi-batch cohort retention modeling.
