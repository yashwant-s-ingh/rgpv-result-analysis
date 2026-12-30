"""Flexible CSV/Excel Result Upload, Auto-Column Mapping, Validation, and Safe Upsert."""
import io
import re
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
from sqlalchemy.orm import Session

from app.models.entities import (
    AcademicYear,
    Branch,
    College,
    ExaminationResult,
    GradingScheme,
    Notification,
    Semester,
    Student,
    Subject,
    UploadHistory,
    User,
)
from app.services.calculation_service import evaluate_subject_result, recalculate_student_academics

# Canonical fields expected by the RGPV result importer
CANONICAL_FIELDS = [
    {"key": "enrollment_number", "label": "Enrollment Number", "required": True},
    {"key": "student_name", "label": "Student Name", "required": True},
    {"key": "branch", "label": "Branch", "required": True},
    {"key": "semester", "label": "Semester", "required": True},
    {"key": "academic_year", "label": "Academic Year", "required": True},
    {"key": "subject_code", "label": "Subject Code", "required": True},
    {"key": "subject_name", "label": "Subject Name", "required": True},
    {"key": "credits", "label": "Credits", "required": False},
    {"key": "internal_marks", "label": "Internal Marks", "required": False},
    {"key": "external_marks", "label": "External Marks", "required": False},
    {"key": "total_marks", "label": "Total Marks", "required": False},
    {"key": "max_marks", "label": "Maximum Marks", "required": False},
    {"key": "grade", "label": "Grade", "required": False},
    {"key": "result_status", "label": "Result Status", "required": False},
    {"key": "exam_type", "label": "Exam Type (Regular/Supplementary/Revaluation)", "required": False},
    {"key": "attempt_number", "label": "Attempt Number", "required": False},
    {"key": "subject_type", "label": "Subject Type (Theory/Practical)", "required": False},
    {"key": "college_code", "label": "College Code", "required": False},
    {"key": "grading_scheme", "label": "Grading Scheme Code", "required": False},
]

# Synonym dictionary for intelligent auto-mapping across RGPV result formats
COLUMN_SYNONYMS: Dict[str, List[str]] = {
    "enrollment_number": [
        "enrollment number", "enrollment no", "enrollment_no", "enrollmentno",
        "enroll no", "roll no", "roll number", "enr_no", "reg no", "rgpv_enrollment", "enrollment",
    ],
    "student_name": [
        "student name", "name", "student_name", "candidate name", "full name", "fullname", "student",
    ],
    "branch": [
        "branch", "department", "dept", "program", "branch code", "branch_code", "stream", "discipline",
    ],
    "semester": [
        "semester", "sem", "sem_no", "semester no", "semester number",
    ],
    "academic_year": [
        "academic year", "academic_year", "session", "year", "exam session", "acad_year",
    ],
    "subject_code": [
        "subject code", "subject_code", "sub code", "course code", "paper code", "code", "sub_code",
    ],
    "subject_name": [
        "subject name", "subject_name", "sub name", "course name", "paper name", "subject", "title",
    ],
    "credits": [
        "credits", "credit", "cr", "subject credits", "credit_hours",
    ],
    "internal_marks": [
        "internal marks", "internal_marks", "internal", "mid sem", "midsem", "mst", "sessional", "int_marks", "ia",
    ],
    "external_marks": [
        "external marks", "external_marks", "external", "end sem", "endsem", "theory", "ext_marks", "ese", "university marks",
    ],
    "total_marks": [
        "total marks", "total_marks", "total", "marks obtained", "obtained", "score",
    ],
    "max_marks": [
        "maximum marks", "max marks", "max_marks", "total max", "out of", "full marks",
    ],
    "grade": [
        "grade", "letter grade", "final grade", "grd",
    ],
    "result_status": [
        "result status", "result_status", "status", "result", "pass/fail", "outcome", "remarks",
    ],
    "exam_type": [
        "exam type", "exam_type", "attempt type", "exam mode", "category", "type",
    ],
    "attempt_number": [
        "attempt number", "attempt_number", "attempt", "attempt_no", "try",
    ],
    "subject_type": [
        "subject type", "subject_type", "paper type", "course type", "component",
    ],
    "college_code": [
        "college code", "college_code", "institute code", "inst_code", "college",
    ],
    "grading_scheme": [
        "grading scheme", "grading_scheme", "scheme", "regulation", "exam scheme", "scheme_code",
    ],
}


def _normalize_header(h: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(h).strip().lower()).strip()


def auto_map_columns(headers: List[str]) -> Dict[str, str]:
    """Return mapping of canonical_field_key -> uploaded_header_name."""
    normalized_headers = {h: _normalize_header(h) for h in headers}
    mapping: Dict[str, str] = {}
    used_headers = set()

    for canonical, synonyms in COLUMN_SYNONYMS.items():
        # Exact synonym match first
        norm_syns = [_normalize_header(s) for s in synonyms]
        matched = None
        for h, nh in normalized_headers.items():
            if h in used_headers:
                continue
            if nh in norm_syns:
                matched = h
                break
        if not matched:
            for h, nh in normalized_headers.items():
                if h in used_headers:
                    continue
                if any(s in nh for s in norm_syns if len(s) >= 4):
                    matched = h
                    break
        if matched:
            mapping[canonical] = matched
            used_headers.add(matched)
    return mapping


def parse_dataframe(file_bytes: bytes, filename: str) -> Tuple[pd.DataFrame, str]:
    """Read CSV or Excel bytes into a clean Pandas DataFrame."""
    lower = filename.lower()
    if lower.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(file_bytes), dtype=object)
        file_format = "csv"
    elif lower.endswith((".xlsx", ".xls")):
        df = pd.read_excel(io.BytesIO(file_bytes), dtype=object)
        file_format = lower.rsplit(".", 1)[-1]
    else:
        raise ValueError("Unsupported file format. Please upload a .csv, .xlsx, or .xls file.")

    # Clean headers & drop completely empty rows
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(how="all").reset_index(drop=True)
    return df, file_format


def _parse_float(value: Any, default: Optional[float] = None) -> Optional[float]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return default
    s = str(value).strip()
    if s == "" or s.lower() in {"nan", "none", "null", "-", "na", "ab", "absent"}:
        return default
    try:
        return float(s)
    except ValueError:
        return None


def _parse_semester_num(value: Any) -> Optional[int]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    s = str(value).strip().upper()
    roman_map = {"VIII": 8, "VII": 7, "VI": 6, "V": 5, "IV": 4, "III": 3, "II": 2, "I": 1}
    for r, num in roman_map.items():
        if s == r or s == f"SEM {r}" or s == f"SEMESTER {r}":
            return num
    m = re.search(r"([1-8])", s)
    return int(m.group(1)) if m else None


def _parse_academic_year(value: Any) -> Optional[Tuple[str, int, int]]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    s = str(value).strip()
    m = re.match(r"^(20\d{2})\s*[-/]\s*(\d{2,4})$", s)
    if m:
        sy = int(m.group(1))
        ey_raw = m.group(2)
        ey = int(ey_raw) if len(ey_raw) == 4 else (sy // 100) * 100 + int(ey_raw)
        label = f"{sy}-{str(ey)[-2:]}"
        return label, sy, ey
    m2 = re.match(r"^(20\d{2})$", s)
    if m2:
        sy = int(m2.group(1))
        return f"{sy}-{str(sy + 1)[-2:]}", sy, sy + 1
    return None


def _normalize_status(value: Any) -> Optional[str]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    s = str(value).strip().upper()
    if s in {"", "NAN", "NONE"}:
        return None
    if "GRACE" in s:
        return "GRACE"
    if s in {"AB", "ABS", "ABSENT"}:
        return "ABSENT"
    if s in {"PASS", "P", "CLEARED", "PASS WITH GRACE"} or "PASS" in s:
        return "PASS"
    if s in {"FAIL", "F", "BACKLOG", "ATKT", "REAPPEAR", "SUPPLEMENTARY", "SUPP"} or "FAIL" in s:
        return "FAIL"
    return None


def _normalize_exam_type(value: Any) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "regular"
    s = str(value).strip().lower()
    if "supp" in s or "back" in s or "atkt" in s or "reappear" in s:
        return "supplementary"
    if "reval" in s or "recheck" in s or "retotal" in s:
        return "revaluation"
    return "regular"


def _normalize_subject_type(value: Any, code: str) -> str:
    if value is not None and not (isinstance(value, float) and pd.isna(value)):
        s = str(value).strip().lower()
        if "prac" in s or "lab" in s:
            return "practical"
        if "proj" in s:
            return "project"
        if "audit" in s:
            return "audit"
    if code.upper().endswith(("P", "LAB")):
        return "practical"
    return "theory"


def validate_and_preview(
    df: pd.DataFrame,
    column_mapping: Dict[str, str],
    db: Session,
) -> Dict[str, Any]:
    """Validate uploaded DataFrame using column_mapping without mutating DB."""
    required_keys = [f["key"] for f in CANONICAL_FIELDS if f["required"]]
    missing_mapped = [k for k in required_keys if not column_mapping.get(k) or column_mapping[k] not in df.columns]

    errors: List[Dict[str, Any]] = []
    warnings: List[Dict[str, Any]] = []
    preview_rows: List[Dict[str, Any]] = []
    seen_keys = set()

    # Cache existing records for duplicate detection
    existing_enr = {s.enrollment_number.upper(): s for s in db.query(Student).all()}

    valid_count = 0
    duplicate_count = 0

    if missing_mapped:
        return {
            "total_rows": len(df),
            "valid_rows": 0,
            "error_rows": len(df),
            "duplicate_rows": 0,
            "missing_required_mappings": missing_mapped,
            "errors": [{"row": 0, "field": k, "message": f"Required column '{k}' is not mapped."} for k in missing_mapped],
            "warnings": [],
            "preview_rows": [],
        }

    for idx, row in df.iterrows():
        row_num = int(idx) + 2  # 1-indexed + header row
        row_errors: List[str] = []
        row_warnings: List[str] = []

        def get_val(key: str):
            col = column_mapping.get(key)
            if not col or col not in df.columns:
                return None
            val = row[col]
            if isinstance(val, float) and pd.isna(val):
                return None
            return val

        enr = str(get_val("enrollment_number") or "").strip().upper()
        name = str(get_val("student_name") or "").strip()
        branch_code = str(get_val("branch") or "").strip().upper()
        sem_num = _parse_semester_num(get_val("semester"))
        ay_parsed = _parse_academic_year(get_val("academic_year"))
        sub_code = str(get_val("subject_code") or "").strip().upper()
        sub_name = str(get_val("subject_name") or "").strip()
        credits = _parse_float(get_val("credits"), default=3.0)
        max_marks = _parse_float(get_val("max_marks"), default=100.0)
        internal_raw = get_val("internal_marks")
        external_raw = get_val("external_marks")
        total_raw = get_val("total_marks")
        internal_marks = _parse_float(internal_raw, default=None)
        external_marks = _parse_float(external_raw, default=None)
        total_marks = _parse_float(total_raw, default=None)
        grade = str(get_val("grade") or "").strip().upper() or None
        status_norm = _normalize_status(get_val("result_status"))
        exam_type = _normalize_exam_type(get_val("exam_type"))
        attempt_num = int(_parse_float(get_val("attempt_number"), default=1.0) or 1)

        if not enr:
            row_errors.append("Missing Enrollment Number")
        if not name:
            row_errors.append("Missing Student Name")
        if not branch_code:
            row_errors.append("Missing Branch")
        if not sem_num:
            row_errors.append("Invalid or missing Semester (expected 1-8 or Roman I-VIII)")
        if not ay_parsed:
            row_errors.append("Invalid Academic Year (expected e.g. 2024-25)")
        if not sub_code:
            row_errors.append("Missing Subject Code")
        if not sub_name:
            row_errors.append("Missing Subject Name")
        if credits is None or credits < 0 or credits > 20:
            row_errors.append("Invalid Credits (expected 0-20)")
        if max_marks is None or max_marks <= 0 or max_marks > 400:
            row_errors.append("Invalid Maximum Marks")

        # Resolve marks combinations (support files with only total marks OR internal + external)
        if internal_marks is None and external_marks is None:
            if total_marks is not None:
                internal_marks = 0.0
                external_marks = total_marks
                row_warnings.append("Only total marks provided; mapped to external marks.")
            else:
                internal_marks = 0.0
                external_marks = 0.0
                if status_norm != "ABSENT":
                    row_errors.append("Missing marks (provide Internal/External or Total Marks)")
        else:
            internal_marks = internal_marks if internal_marks is not None else 0.0
            external_marks = external_marks if external_marks is not None else 0.0

        if internal_marks < 0 or external_marks < 0:
            row_errors.append("Marks cannot be negative")
        if max_marks and (internal_marks + external_marks) > max_marks + 0.01:
            row_errors.append(
                f"Total marks ({internal_marks + external_marks}) exceed Maximum Marks ({max_marks})"
            )

        # Duplicate detection within uploaded file
        dedup_key = (enr, sub_code, ay_parsed[0] if ay_parsed else "", sem_num or 0, exam_type, attempt_num)
        is_dup = False
        if dedup_key in seen_keys and enr and sub_code:
            is_dup = True
            duplicate_count += 1
            row_warnings.append("Duplicate row in file (same student, subject, session, exam type, attempt).")
        else:
            seen_keys.add(dedup_key)

        if enr and enr in existing_enr and not is_dup:
            row_warnings.append("Existing student matched; record will be added/safely updated.")

        if row_errors:
            for e in row_errors:
                errors.append({"row": row_num, "enrollment": enr, "subject": sub_code, "message": e})
        else:
            valid_count += 1

        if row_warnings:
            for w in row_warnings:
                warnings.append({"row": row_num, "enrollment": enr, "subject": sub_code, "message": w})

        if len(preview_rows) < 100:
            preview_rows.append({
                "row": row_num,
                "enrollment_number": enr,
                "student_name": name,
                "branch": branch_code,
                "semester": sem_num,
                "academic_year": ay_parsed[0] if ay_parsed else str(get_val("academic_year") or ""),
                "subject_code": sub_code,
                "subject_name": sub_name,
                "credits": credits,
                "internal_marks": internal_marks,
                "external_marks": external_marks,
                "total_marks": round((internal_marks or 0) + (external_marks or 0), 2),
                "max_marks": max_marks,
                "grade": grade,
                "result_status": status_norm,
                "exam_type": exam_type,
                "attempt_number": attempt_num,
                "is_valid": len(row_errors) == 0,
                "is_duplicate": is_dup,
                "errors": row_errors,
                "warnings": row_warnings,
            })

    return {
        "total_rows": len(df),
        "valid_rows": valid_count,
        "error_rows": len(df) - valid_count,
        "duplicate_rows": duplicate_count,
        "missing_required_mappings": [],
        "errors": errors,
        "warnings": warnings,
        "preview_rows": preview_rows,
    }


def import_results_dataframe(
    df: pd.DataFrame,
    filename: str,
    file_format: str,
    file_size_bytes: int,
    column_mapping: Dict[str, str],
    uploader: User,
    db: Session,
    update_existing: bool = True,
    notes: Optional[str] = None,
) -> UploadHistory:
    """Persist validated rows safely (upsert without duplicates) & recalculate academics."""
    validation = validate_and_preview(df, column_mapping, db)

    history = UploadHistory(
        uploaded_by=uploader.id,
        filename=filename,
        file_format=file_format,
        file_size_bytes=file_size_bytes,
        column_mapping_json=column_mapping,
        total_rows=len(df),
        status="pending",
        notes=notes,
        is_synthetic=False,
    )
    db.add(history)
    db.flush()

    if validation["missing_required_mappings"]:
        history.status = "failed"
        history.error_rows = len(df)
        history.error_report_json = validation["errors"]
        db.commit()
        db.refresh(history)
        return history

    default_college = db.query(College).first()
    if not default_college:
        default_college = College(code="PRIMARY", name="Primary Affiliated Institute", is_authorized=True)
        db.add(default_college)
        db.flush()

    default_scheme = db.query(GradingScheme).filter(GradingScheme.is_default.is_(True)).first()
    if not default_scheme:
        default_scheme = db.query(GradingScheme).first()

    # Build quick lookup maps
    colleges = {c.code.upper(): c for c in db.query(College).all()}
    branches = {b.code.upper(): b for b in db.query(Branch).all()}
    semesters = {s.number: s for s in db.query(Semester).all()}
    academic_years = {ay.label: ay for ay in db.query(AcademicYear).all()}
    schemes = {gs.code.upper(): gs for gs in db.query(GradingScheme).all()}
    students = {st.enrollment_number.upper(): st for st in db.query(Student).all()}

    inserted = 0
    updated = 0
    skipped = 0
    error_list: List[Dict[str, Any]] = []
    affected_students = set()
    seen_in_file = set()

    for idx, row in df.iterrows():
        row_num = int(idx) + 2

        def get_val(key: str):
            col = column_mapping.get(key)
            if not col or col not in df.columns:
                return None
            val = row[col]
            if isinstance(val, float) and pd.isna(val):
                return None
            return val

        enr = str(get_val("enrollment_number") or "").strip().upper()
        name = str(get_val("student_name") or "").strip()
        branch_code = str(get_val("branch") or "").strip().upper()
        sem_num = _parse_semester_num(get_val("semester"))
        ay_parsed = _parse_academic_year(get_val("academic_year"))
        sub_code = str(get_val("subject_code") or "").strip().upper()
        sub_name = str(get_val("subject_name") or "").strip()
        credits = _parse_float(get_val("credits"), default=3.0)
        max_marks = _parse_float(get_val("max_marks"), default=100.0)
        internal_marks = _parse_float(get_val("internal_marks"), default=None)
        external_marks = _parse_float(get_val("external_marks"), default=None)
        total_marks = _parse_float(get_val("total_marks"), default=None)
        grade_override = str(get_val("grade") or "").strip().upper() or None
        status_override = _normalize_status(get_val("result_status"))
        exam_type = _normalize_exam_type(get_val("exam_type"))
        attempt_num = max(1, int(_parse_float(get_val("attempt_number"), default=1.0) or 1))
        subj_type = _normalize_subject_type(get_val("subject_type"), sub_code)
        college_code_raw = str(get_val("college_code") or "").strip().upper()
        scheme_code_raw = str(get_val("grading_scheme") or "").strip().upper()

        # Basic validation guard
        if not (enr and name and branch_code and sem_num and ay_parsed and sub_code and sub_name):
            error_list.append({"row": row_num, "enrollment": enr, "subject": sub_code, "message": "Missing required field(s)."})
            continue
        if credits is None or credits < 0 or max_marks is None or max_marks <= 0:
            error_list.append({"row": row_num, "enrollment": enr, "subject": sub_code, "message": "Invalid credits or max marks."})
            continue

        if internal_marks is None and external_marks is None:
            if total_marks is not None:
                internal_marks = 0.0
                external_marks = total_marks
            elif status_override == "ABSENT":
                internal_marks = 0.0
                external_marks = 0.0
            else:
                error_list.append({"row": row_num, "enrollment": enr, "subject": sub_code, "message": "Missing marks."})
                continue
        else:
            internal_marks = internal_marks or 0.0
            external_marks = external_marks or 0.0

        if internal_marks < 0 or external_marks < 0 or (internal_marks + external_marks) > max_marks + 0.01:
            error_list.append({"row": row_num, "enrollment": enr, "subject": sub_code, "message": "Marks out of valid range."})
            continue

        dedup_key = (enr, sub_code, ay_parsed[0], sem_num, exam_type, attempt_num)
        if dedup_key in seen_in_file:
            skipped += 1
            error_list.append({"row": row_num, "enrollment": enr, "subject": sub_code, "message": "Duplicate record skipped within file."})
            continue
        seen_in_file.add(dedup_key)

        # Resolve college, branch, semester, academic year, scheme
        college = colleges.get(college_code_raw) if college_code_raw else default_college
        if not college:
            college = College(code=college_code_raw, name=f"Institute {college_code_raw}", is_authorized=True)
            db.add(college)
            db.flush()
            colleges[college_code_raw] = college

        branch = branches.get(branch_code)
        if not branch:
            branch = Branch(code=branch_code, name=branch_code, degree="B.Tech")
            db.add(branch)
            db.flush()
            branches[branch_code] = branch

        semester = semesters.get(sem_num)
        if not semester:
            semester = Semester(number=sem_num, name=f"Semester {sem_num}")
            db.add(semester)
            db.flush()
            semesters[sem_num] = semester

        ay_label, ay_start, ay_end = ay_parsed
        ay = academic_years.get(ay_label)
        if not ay:
            ay = AcademicYear(label=ay_label, start_year=ay_start, end_year=ay_end, is_active=False)
            db.add(ay)
            db.flush()
            academic_years[ay_label] = ay

        scheme = schemes.get(scheme_code_raw) if scheme_code_raw else default_scheme

        student = students.get(enr)
        if not student:
            student = Student(
                enrollment_number=enr,
                full_name=name,
                college_id=college.id,
                branch_id=branch.id,
                grading_scheme_id=scheme.id,
                admission_batch=f"{ay_start}-{str(ay_start + 4)[-2:]}",
                current_semester=sem_num,
                is_synthetic=False,
            )
            db.add(student)
            db.flush()
            students[enr] = student
        elif sem_num > student.current_semester:
            student.current_semester = sem_num

        subject = (
            db.query(Subject)
            .filter(
                Subject.code == sub_code,
                Subject.branch_id == branch.id,
                Subject.grading_scheme_id == scheme.id,
            )
            .first()
        )
        if not subject:
            max_ext = max_marks if subj_type == "practical" and internal_marks == 0 else round(max_marks * 0.7, 2)
            max_int = round(max_marks - max_ext, 2)
            subject = Subject(
                code=sub_code,
                name=sub_name,
                branch_id=branch.id,
                semester_id=semester.id,
                grading_scheme_id=scheme.id,
                subject_type=subj_type,
                credits=credits,
                max_internal_marks=max_int,
                max_external_marks=max_ext,
                max_total_marks=max_marks,
                min_pass_marks=round((scheme.pass_min_total_pct / 100.0) * max_marks, 2),
                min_external_pass=round((scheme.pass_min_external_pct / 100.0) * max_ext, 2),
            )
            db.add(subject)
            db.flush()

        tot, pct, grade, gp, status = evaluate_subject_result(
            internal_marks=internal_marks,
            external_marks=external_marks,
            max_marks=max_marks,
            subject=subject,
            scheme=scheme,
            grade_override=grade_override,
            status_override=status_override,
        )

        existing_res = (
            db.query(ExaminationResult)
            .filter(
                ExaminationResult.student_id == student.id,
                ExaminationResult.subject_id == subject.id,
                ExaminationResult.academic_year_id == ay.id,
                ExaminationResult.semester_id == semester.id,
                ExaminationResult.exam_type == exam_type,
                ExaminationResult.attempt_number == attempt_num,
            )
            .first()
        )

        if existing_res:
            if not update_existing:
                skipped += 1
                continue
            existing_res.internal_marks = internal_marks
            existing_res.external_marks = external_marks
            existing_res.total_marks = tot
            existing_res.max_marks = max_marks
            existing_res.percentage = pct
            existing_res.grade = grade
            existing_res.grade_point = gp
            existing_res.credits = credits
            existing_res.result_status = status
            existing_res.upload_id = history.id
            existing_res.is_synthetic = False
            updated += 1
        else:
            new_res = ExaminationResult(
                student_id=student.id,
                subject_id=subject.id,
                academic_year_id=ay.id,
                semester_id=semester.id,
                grading_scheme_id=scheme.id,
                upload_id=history.id,
                exam_type=exam_type,
                attempt_number=attempt_num,
                internal_marks=internal_marks,
                external_marks=external_marks,
                total_marks=tot,
                max_marks=max_marks,
                percentage=pct,
                grade=grade,
                grade_point=gp,
                credits=credits,
                result_status=status,
                is_synthetic=False,
            )
            db.add(new_res)
            inserted += 1

        affected_students.add(student.id)

    db.flush()

    # Recalculate SGPA, CGPA & deduplicated backlogs for every affected student
    for st_id in affected_students:
        recalculate_student_academics(db, st_id)

    history.inserted_rows = inserted
    history.updated_rows = updated
    history.skipped_rows = skipped
    history.error_rows = len(error_list)
    history.error_report_json = error_list
    if inserted == 0 and updated == 0 and error_list:
        history.status = "failed"
    elif error_list:
        history.status = "completed_with_errors"
    else:
        history.status = "completed"

    db.add(
        Notification(
            user_id=None,
            title=f"Result Upload: {filename}",
            message=f"Inserted {inserted}, updated {updated}, skipped {skipped}, errors {len(error_list)}.",
            severity="success" if not error_list else "warning",
        )
    )
    db.commit()
    db.refresh(history)
    return history
