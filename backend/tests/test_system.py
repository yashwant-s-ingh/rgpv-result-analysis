"""Comprehensive unit and integration tests for production (zero fake data) RGPV system."""
import os
import tempfile

import pytest
from fastapi.testclient import TestClient

_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"
os.environ["SEED_SYNTHETIC_DATA"] = "false"

from app.main import app  # noqa: E402
from app.models.entities import GradingScheme, Subject  # noqa: E402
from app.services.calculation_service import (  # noqa: E402
    DEFAULT_RGPV_CBCS_SCALE,
    compute_cgpa,
    compute_sgpa,
    evaluate_subject_result,
)
from app.services.upload_service import auto_map_columns  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, username: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"username_or_email": username, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


# ---------------------------------------------------------------------------
# 1. Verified SGPA / CGPA / Grade Mapping Unit Tests
# ---------------------------------------------------------------------------
def test_sgpa_credit_weighted_verified_example():
    rows = [(4, 9, "PASS"), (4, 8, "PASS"), (3, 7, "PASS"), (4, 0, "FAIL"), (2, 10, "PASS")]
    assert compute_sgpa(rows, include_backlogs=True, decimals=2) == 6.41
    assert compute_sgpa(rows, include_backlogs=False, decimals=2) == 8.38


def test_cgpa_credit_weighted_vs_simple_average():
    sem_metrics = [
        {"sgpa": 7.50, "total_credits": 18},
        {"sgpa": 8.40, "total_credits": 22},
    ]
    assert compute_cgpa(sem_metrics, method="credit_weighted", decimals=2) == 8.0
    assert compute_cgpa(sem_metrics, method="sgpa_average", decimals=2) == 7.95


def test_external_pass_threshold_enforced():
    scheme = GradingScheme(
        code="TEST",
        name="Test",
        grade_scale_json=DEFAULT_RGPV_CBCS_SCALE,
        pass_min_total_pct=35.0,
        pass_min_external_pct=31.43,
    )
    subj = Subject(
        code="CS-301",
        name="Test Theory",
        subject_type="theory",
        credits=4.0,
        max_internal_marks=30.0,
        max_external_marks=70.0,
        max_total_marks=100.0,
        min_pass_marks=35.0,
        min_external_pass=22.0,
    )
    tot, _pct, grade, gp, status = evaluate_subject_result(25, 18, 100, subj, scheme)
    assert tot == 43.0 and status == "FAIL" and grade == "F" and gp == 0.0

    _tot, _pct, grade, gp, status = evaluate_subject_result(25, 50, 100, subj, scheme)
    assert status == "PASS" and grade == "B+" and gp == 8.0


def test_flexible_column_auto_mapping():
    headers = ["Roll No", "Candidate Name", "Dept", "Sem", "Session", "Course Code", "Course Name", "Mid Sem", "End Sem", "Cr", "Status"]
    mapping = auto_map_columns(headers)
    assert mapping["enrollment_number"] == "Roll No"
    assert mapping["student_name"] == "Candidate Name"
    assert mapping["internal_marks"] == "Mid Sem"
    assert mapping["external_marks"] == "End Sem"


# ---------------------------------------------------------------------------
# 2. Clean Production Start + Real Admin Setup Lock + Real Student Sign Up
# ---------------------------------------------------------------------------
def test_clean_database_and_one_time_admin_setup(client):
    # Fresh DB starts with zero users
    st = client.get("/api/auth/setup-status")
    assert st.status_code == 200
    assert st.json()["needs_admin_setup"] is True
    assert st.json()["total_users"] == 0

    # Student registration must be blocked until admin finishes setup
    r_early = client.post("/api/auth/register", json={
        "email": "early@college.edu",
        "username": "earlyuser",
        "full_name": "Early User",
        "password": "Password@123",
        "enrollment_number": "0103CS240001",
        "branch_code": "CS",
        "admission_batch": "2024-28",
    })
    assert r_early.status_code == 403

    # First-time admin setup succeeds and returns JWT
    setup_res = client.post("/api/auth/setup-admin", json={
        "email": "principal@mycollege.edu",
        "username": "principal",
        "full_name": "Dr. Principal",
        "password": "StrongPassword@123",
        "college_code": "0103",
        "college_name": "Real Engineering College",
        "college_city": "Bhopal",
        "academic_year_label": "2025-26",
    })
    assert setup_res.status_code == 201, setup_res.text
    admin_hdr = {"Authorization": f"Bearer {setup_res.json()['access_token']}"}

    # setup-status is now false and setup-admin is permanently locked (403)
    assert client.get("/api/auth/setup-status").json()["needs_admin_setup"] is False
    lock_res = client.post("/api/auth/setup-admin", json={
        "email": "attacker@evil.com",
        "username": "attacker",
        "full_name": "Attacker",
        "password": "Password@123",
        "college_code": "9999",
        "college_name": "Evil College",
        "academic_year_label": "2025-26",
    })
    assert lock_res.status_code == 403

    # Dashboard starts completely empty (0 fake students, 0 fake results)
    dash = client.get("/api/analytics/dashboard", headers=admin_hdr).json()
    assert dash["kpis"]["total_students"] == 0
    assert dash["kpis"]["total_results_uploaded"] == 0
    assert dash["contains_synthetic_data"] is False


def test_real_student_signup_login_and_rbac(client):
    admin_token = _login(client, "principal", "StrongPassword@123")
    admin_hdr = {"Authorization": f"Bearer {admin_token}"}

    # Register student 1
    s1 = client.post("/api/auth/register", json={
        "email": "anita@college.edu",
        "username": "anita24",
        "full_name": "Anita Verma",
        "password": "StudentPass@123",
        "enrollment_number": "0103CS240010",
        "branch_code": "CS",
        "admission_batch": "2024-28",
    })
    assert s1.status_code == 201, s1.text
    s1_hdr = {"Authorization": f"Bearer {s1.json()['access_token']}"}
    s1_student_id = s1.json()["user"]["student_id"]

    # Register student 2
    s2 = client.post("/api/auth/register", json={
        "email": "rohit@college.edu",
        "username": "rohit24",
        "full_name": "Rohit Sharma",
        "password": "StudentPass@123",
        "enrollment_number": "0103CS240011",
        "branch_code": "CS",
        "admission_batch": "2024-28",
    })
    assert s2.status_code == 201, s2.text
    s2_student_id = s2.json()["user"]["student_id"]

    # Duplicate email/enrollment rejected
    dup = client.post("/api/auth/register", json={
        "email": "anita@college.edu",
        "username": "anita_other",
        "full_name": "Dup",
        "password": "Password@123",
        "enrollment_number": "0103CS240099",
    })
    assert dup.status_code == 409

    # Student 1 can view self, CANNOT view student 2 or admin routes
    assert client.get(f"/api/results/{s1_student_id}", headers=s1_hdr).status_code == 200
    assert client.get(f"/api/results/{s2_student_id}", headers=s1_hdr).status_code == 403
    assert client.get("/api/auth/users", headers=s1_hdr).status_code == 403
    assert client.get("/api/reports/college", headers=s1_hdr).status_code == 403

    # Admin sees all 3 real user accounts
    users = client.get("/api/auth/users", headers=admin_hdr).json()
    assert len(users) == 3

    # Wrong password rejected
    bad_login = client.post("/api/auth/login", json={"username_or_email": "anita24", "password": "wrong"})
    assert bad_login.status_code == 401


def test_real_upload_backlog_clearing_reports_and_ml_guardrail(client):
    admin_token = _login(client, "principal", "StrongPassword@123")
    hdr = {"Authorization": f"Bearer {admin_token}"}

    # Upload initial results for Anita (1 PASS, 1 FAIL) + 1 invalid row
    csv_fail = (
        "Roll No,Candidate Name,Dept,Sem,Session,Course Code,Course Name,Cr,Mid Sem,End Sem,Max Marks,Exam Type,Attempt\n"
        "0103CS240010,Anita Verma,CS,1,2024-25,BT-101,Engineering Chemistry,4,22,48,100,regular,1\n"
        "0103CS240010,Anita Verma,CS,1,2024-25,BT-102,Mathematics-I,4,10,12,100,regular,1\n"
        "0103CS240010,Anita Verma,CS,1,2024-25,BT-199,Bad Row,4,60,60,100,regular,1\n"
    ).encode("utf-8")

    imp = client.post("/api/results/upload", headers=hdr, files={"file": ("sem1.csv", csv_fail, "text/csv")})
    assert imp.status_code == 200
    assert imp.json()["inserted_rows"] == 2
    assert imp.json()["error_rows"] == 1

    # Re-upload updates safely without duplicates
    imp2 = client.post("/api/results/upload", headers=hdr, files={"file": ("sem1.csv", csv_fail, "text/csv")})
    assert imp2.json()["inserted_rows"] == 0
    assert imp2.json()["updated_rows"] == 2

    # Upload supplementary pass -> clears backlog cleanly (no duplicates)
    csv_supp = (
        "Roll No,Candidate Name,Dept,Sem,Session,Course Code,Course Name,Cr,Mid Sem,End Sem,Max Marks,Exam Type,Attempt\n"
        "0103CS240010,Anita Verma,CS,1,2025-26,BT-102,Mathematics-I,4,19,44,100,supplementary,2\n"
    ).encode("utf-8")
    imp3 = client.post("/api/results/upload", headers=hdr, files={"file": ("supp.csv", csv_supp, "text/csv")})
    assert imp3.json()["inserted_rows"] == 1

    anita_id = client.get("/api/students?search=0103CS240010", headers=hdr).json()["items"][0]["id"]
    detail = client.get(f"/api/results/{anita_id}", headers=hdr).json()
    assert detail["summary"]["pending_backlogs"] == 0
    assert detail["summary"]["cleared_backlogs"] == 1
    assert len(detail["backlogs"]) == 1

    # PDF & Excel report generation works on real data
    pdf_rep = client.get(f"/api/reports/student/{anita_id}?format=pdf", headers=hdr)
    assert pdf_rep.status_code == 200 and pdf_rep.content.startswith(b"%PDF")
    xlsx_rep = client.get("/api/reports/college?format=xlsx", headers=hdr)
    assert xlsx_rep.status_code == 200 and len(xlsx_rep.content) > 500

    # ML strictly enforces minimum sample guardrail when fewer than 20 students exist
    ml_res = client.post("/api/analytics/ml/train", headers=hdr, json={"algorithm": "random_forest"})
    assert ml_res.status_code == 200
    assert ml_res.json()["status"] == "insufficient_data"
