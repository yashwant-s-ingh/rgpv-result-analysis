# Testing Documentation

Automated backend unit and integration tests live in [`backend/tests/test_system.py`](../backend/tests/test_system.py).

## Running the Test Suite
```bash
cd backend
pytest -v
```

## Test Coverage Matrix
| Test Function | What It Verifies |
| --- | --- |
| `test_sgpa_credit_weighted_verified_example` | Exact manually verified RGPV-style SGPA (`109 / 17 = 6.41` with backlogs; `109 / 13 = 8.38` without). |
| `test_cgpa_credit_weighted_vs_simple_average` | Distinguishes credit-weighted CGPA (`8.00`) from arithmetic SGPA mean (`7.95`). |
| `test_external_pass_threshold_enforced` | Ensures failing external marks fails the subject even when total marks >= 35%. |
| `test_flexible_column_auto_mapping` | Confirms alternate headers (`Roll No`, `Dept`, `Mid Sem`, `End Sem`, etc.) auto-map accurately. |
| `test_health_and_unauthenticated_protection` | Unauthenticated requests to protected endpoints return `401`. |
| `test_admin_and_student_rbac_privacy` | Admin sees 50 synthetic records; student sees only self (`403` on peer IDs & admin routes) and downloads own PDF. |
| `test_csv_upload_preview_validation_and_backlog_deduplication` | Validates invalid rows (`50+80 > 100`), error CSV download, idempotent re-upload (0 inserted, 1 updated), and supplementary PASS clearing existing backlog (`PENDING` → `CLEARED`, `attempts_count=2`, total backlog count = 1). |
| `test_analytics_reports_and_ml_endpoints` | Verifies dashboard, subject, backlog, semester, topper analytics; all PDF/XLSX exports; and ML synthetic-data disclaimer flag. |
