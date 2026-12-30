"""Configurable RGPV SGPA, CGPA, Grade Mapping, and Backlog Synchronization Engine."""
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.entities import (
    AcademicYear,
    BacklogRecord,
    ExaminationResult,
    GradingScheme,
    Semester,
    SemesterResult,
    Student,
    Subject,
)


DEFAULT_RGPV_CBCS_SCALE = [
    {"grade": "A+", "min_pct": 91.0, "max_pct": 100.0, "points": 10.0, "is_pass": True},
    {"grade": "A", "min_pct": 81.0, "max_pct": 90.99, "points": 9.0, "is_pass": True},
    {"grade": "B+", "min_pct": 71.0, "max_pct": 80.99, "points": 8.0, "is_pass": True},
    {"grade": "B", "min_pct": 61.0, "max_pct": 70.99, "points": 7.0, "is_pass": True},
    {"grade": "C+", "min_pct": 51.0, "max_pct": 60.99, "points": 6.0, "is_pass": True},
    {"grade": "C", "min_pct": 41.0, "max_pct": 50.99, "points": 5.0, "is_pass": True},
    {"grade": "D", "min_pct": 35.0, "max_pct": 40.99, "points": 4.0, "is_pass": True},
    {"grade": "F", "min_pct": 0.0, "max_pct": 34.99, "points": 0.0, "is_pass": False},
]

DEFAULT_RGPV_GRACE_SCALE = [
    {"grade": "O", "min_pct": 90.0, "max_pct": 100.0, "points": 10.0, "is_pass": True},
    {"grade": "A+", "min_pct": 80.0, "max_pct": 89.99, "points": 9.0, "is_pass": True},
    {"grade": "A", "min_pct": 70.0, "max_pct": 79.99, "points": 8.0, "is_pass": True},
    {"grade": "B+", "min_pct": 60.0, "max_pct": 69.99, "points": 7.0, "is_pass": True},
    {"grade": "B", "min_pct": 50.0, "max_pct": 59.99, "points": 6.0, "is_pass": True},
    {"grade": "C", "min_pct": 40.0, "max_pct": 49.99, "points": 5.0, "is_pass": True},
    {"grade": "P", "min_pct": 35.0, "max_pct": 39.99, "points": 4.0, "is_pass": True},
    {"grade": "F", "min_pct": 0.0, "max_pct": 34.99, "points": 0.0, "is_pass": False},
]

EXAM_TYPE_PRIORITY = {
    "regular": 1,
    "revaluation": 2,
    "supplementary": 3,
}


def evaluate_subject_result(
    internal_marks: float,
    external_marks: float,
    max_marks: float,
    subject: Optional[Subject],
    scheme: GradingScheme,
    grade_override: Optional[str] = None,
    status_override: Optional[str] = None,
) -> Tuple[float, float, str, float, str]:
    """Compute (total_marks, percentage, grade, grade_point, result_status).

    Respects subject-specific pass thresholds when available, falling back to
    scheme-level percentage thresholds. Handles theory & practical subjects cleanly.
    """
    internal = max(0.0, float(internal_marks))
    external = max(0.0, float(external_marks))
    total = round(internal + external, 2)
    max_m = float(max_marks) if max_marks and max_marks > 0 else (subject.max_total_marks if subject else 100.0)
    pct = round(min(100.0, max(0.0, (total / max_m) * 100.0)), 2) if max_m > 0 else 0.0

    # Determine pass/fail criteria
    if status_override and status_override.upper() in {"PASS", "FAIL", "ABSENT", "GRACE"}:
        status = status_override.upper()
    else:
        min_total_required = (
            subject.min_pass_marks
            if (subject and subject.min_pass_marks is not None and abs(subject.max_total_marks - max_m) < 0.01)
            else (scheme.pass_min_total_pct / 100.0) * max_m
        )
        max_ext = subject.max_external_marks if subject else (max_m * 0.7)
        min_ext_required = (
            subject.min_external_pass
            if (subject and subject.min_external_pass is not None and max_ext > 0)
            else (scheme.pass_min_external_pct / 100.0) * max_ext
        )

        # For pure practical/project subjects with 0 external max, skip external threshold
        ext_ok = True if max_ext <= 0 else (external >= min_ext_required - 1e-6)
        tot_ok = total >= min_total_required - 1e-6
        status = "PASS" if (ext_ok and tot_ok) else "FAIL"

    scale: List[Dict] = list(scheme.grade_scale_json or DEFAULT_RGPV_CBCS_SCALE)
    grade_lookup = {item["grade"].upper(): item for item in scale}

    # Resolve grade and grade point
    if status in {"FAIL", "ABSENT"}:
        fail_entry = grade_lookup.get("F") or min(scale, key=lambda x: x["points"])
        grade = (grade_override.upper().strip() if grade_override else fail_entry["grade"])
        if status == "ABSENT":
            grade = "AB"
        grade_point = 0.0
    elif grade_override and grade_override.strip().upper() in grade_lookup:
        entry = grade_lookup[grade_override.strip().upper()]
        grade = entry["grade"]
        grade_point = float(entry["points"]) if entry.get("is_pass", True) else 0.0
        if status == "GRACE" and grade_point == 0.0:
            # Minimum passing point for grace pass
            pass_points = [float(x["points"]) for x in scale if x.get("is_pass", True) and float(x["points"]) > 0]
            grade_point = min(pass_points) if pass_points else 4.0
    else:
        matched = None
        for item in sorted(scale, key=lambda x: float(x["min_pct"]), reverse=True):
            if pct >= float(item["min_pct"]) - 1e-6 and item.get("is_pass", True):
                matched = item
                break
        if not matched:
            # Passed by grace or boundary rounding -> lowest passing grade
            pass_items = [x for x in scale if x.get("is_pass", True)]
            matched = min(pass_items, key=lambda x: float(x["points"])) if pass_items else scale[-1]
        grade = matched["grade"]
        grade_point = float(matched["points"])

    return total, pct, grade, round(grade_point, 2), status


def compute_sgpa(
    rows: List[Tuple[float, float, str]],
    include_backlogs: bool = True,
    decimals: int = 2,
) -> float:
    """Calculate SGPA from list of (credits, grade_point, result_status).

    Formula (standard credit-weighted SGPA):
        SGPA = sum(credits_i * grade_point_i) / sum(credits_i)
    When include_backlogs is False, failed/absent subjects are excluded from denominator.
    """
    numerator = 0.0
    denominator = 0.0
    for credits, gp, status in rows:
        cr = float(credits)
        if cr <= 0:
            continue
        is_pass = status in {"PASS", "GRACE"}
        if not include_backlogs and not is_pass:
            continue
        numerator += cr * (float(gp) if is_pass else 0.0)
        denominator += cr
    if denominator <= 0:
        return 0.0
    return round(numerator / denominator, decimals)


def compute_cgpa(
    semester_metrics: List[Dict],
    method: str = "credit_weighted",
    decimals: int = 2,
) -> float:
    """Calculate cumulative GPA across semesters.

    method='credit_weighted': sum(sem_sgpa * sem_credits) / sum(sem_credits)
    method='sgpa_average':    simple arithmetic mean of semester SGPAs
    """
    if not semester_metrics:
        return 0.0
    if method == "sgpa_average":
        return round(sum(float(m["sgpa"]) for m in semester_metrics) / len(semester_metrics), decimals)

    # Default: credit_weighted
    total_weighted = sum(float(m["sgpa"]) * float(m["total_credits"]) for m in semester_metrics if float(m["total_credits"]) > 0)
    total_credits = sum(float(m["total_credits"]) for m in semester_metrics if float(m["total_credits"]) > 0)
    if total_credits <= 0:
        return 0.0
    return round(total_weighted / total_credits, decimals)


def recalculate_student_academics(db: Session, student_id: int) -> List[SemesterResult]:
    """Synchronize effective results, deduplicated backlogs, SGPA, and CGPA for a student.

    Rules:
    - For each (student, subject), sort attempts chronologically by academic year start_year,
      attempt_number, exam_type priority, and id.
    - Revaluation replaces the latest effective result for that attempt.
    - Supplementary attempts update backlog status to CLEARED on PASS without creating
      duplicate backlog rows.
    """
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        return []

    scheme = db.query(GradingScheme).filter(GradingScheme.id == student.grading_scheme_id).first()
    if not scheme:
        scheme = db.query(GradingScheme).filter(GradingScheme.is_default.is_(True)).first()
    if not scheme:
        return []

    all_results = (
        db.query(ExaminationResult, AcademicYear)
        .join(AcademicYear, ExaminationResult.academic_year_id == AcademicYear.id)
        .filter(ExaminationResult.student_id == student_id)
        .all()
    )

    if not all_results:
        db.query(SemesterResult).filter(SemesterResult.student_id == student_id).delete()
        db.query(BacklogRecord).filter(BacklogRecord.student_id == student_id).delete()
        db.flush()
        return []

    # Group by subject_id to resolve effective result & backlog lifecycle
    by_subject: Dict[int, List[Tuple[ExaminationResult, AcademicYear]]] = {}
    for res, ay in all_results:
        by_subject.setdefault(res.subject_id, []).append((res, ay))

    existing_backlogs = {
        b.subject_id: b
        for b in db.query(BacklogRecord).filter(BacklogRecord.student_id == student_id).all()
    }
    touched_backlog_subjects = set()

    effective_by_semester: Dict[int, List[Tuple[ExaminationResult, AcademicYear]]] = {}

    for subject_id, attempts in by_subject.items():
        # Sort oldest -> newest
        attempts.sort(
            key=lambda pair: (
                pair[1].start_year,
                pair[0].attempt_number,
                EXAM_TYPE_PRIORITY.get(pair[0].exam_type, 1),
                pair[0].id or 0,
            )
        )
        # Mark only latest attempt as effective
        for idx, (res, _ay) in enumerate(attempts):
            res.is_latest_effective = idx == len(attempts) - 1

        latest_res, latest_ay = attempts[-1]
        effective_by_semester.setdefault(latest_res.semester_id, []).append((latest_res, latest_ay))

        # Backlog lifecycle: did the student ever fail/absent this subject?
        failed_attempts = [(r, a) for r, a in attempts if r.result_status in {"FAIL", "ABSENT"}]
        if failed_attempts:
            touched_backlog_subjects.add(subject_id)
            origin_res, origin_ay = failed_attempts[0]
            backlog = existing_backlogs.get(subject_id)
            if not backlog:
                backlog = BacklogRecord(
                    student_id=student_id,
                    subject_id=subject_id,
                    semester_id=origin_res.semester_id,
                    origin_academic_year_id=origin_ay.id,
                    origin_result_id=origin_res.id,
                )
                db.add(backlog)
                existing_backlogs[subject_id] = backlog

            backlog.semester_id = origin_res.semester_id
            backlog.origin_academic_year_id = origin_ay.id
            backlog.origin_result_id = origin_res.id
            backlog.attempts_count = len(attempts)

            if latest_res.result_status in {"PASS", "GRACE"}:
                backlog.status = "CLEARED"
                backlog.cleared_result_id = latest_res.id
                backlog.cleared_academic_year_id = latest_ay.id
                if not backlog.cleared_at:
                    backlog.cleared_at = datetime.now(timezone.utc)
            else:
                backlog.status = "PENDING"
                backlog.cleared_result_id = None
                backlog.cleared_academic_year_id = None
                backlog.cleared_at = None

    # Remove stale backlog rows if failing records were deleted/corrected
    for subject_id, backlog in list(existing_backlogs.items()):
        if subject_id not in touched_backlog_subjects:
            db.delete(backlog)

    db.flush()

    # Order semesters by semester number
    sem_map = {s.id: s for s in db.query(Semester).all()}
    sorted_sem_ids = sorted(effective_by_semester.keys(), key=lambda sid: sem_map[sid].number if sid in sem_map else sid)

    existing_sem_results = {
        sr.semester_id: sr
        for sr in db.query(SemesterResult).filter(SemesterResult.student_id == student_id).all()
    }
    cumulative_metrics: List[Dict] = []
    updated_semester_results: List[SemesterResult] = []
    active_sem_ids = set(sorted_sem_ids)

    # Active pending backlogs per semester
    pending_by_sem: Dict[int, int] = {}
    for b in db.query(BacklogRecord).filter(BacklogRecord.student_id == student_id, BacklogRecord.status == "PENDING").all():
        pending_by_sem[b.semester_id] = pending_by_sem.get(b.semester_id, 0) + 1

    for sem_id in sorted_sem_ids:
        entries = effective_by_semester[sem_id]
        total_subjects = len(entries)
        passed_subjects = sum(1 for r, _ in entries if r.result_status in {"PASS", "GRACE"})
        grace_subjects = sum(1 for r, _ in entries if r.result_status == "GRACE")
        failed_subjects = sum(1 for r, _ in entries if r.result_status in {"FAIL", "ABSENT"})

        total_credits = round(sum(float(r.credits) for r, _ in entries), 2)
        earned_credits = round(
            sum(float(r.credits) for r, _ in entries if r.result_status in {"PASS", "GRACE"}),
            2,
        )
        total_marks_obt = round(sum(float(r.total_marks) for r, _ in entries), 2)
        total_max_marks = round(sum(float(r.max_marks) for r, _ in entries), 2)
        marks_pct = round((total_marks_obt / total_max_marks) * 100.0, 2) if total_max_marks > 0 else 0.0

        sgpa_input = [(r.credits, r.grade_point, r.result_status) for r, _ in entries]
        sgpa = compute_sgpa(
            sgpa_input,
            include_backlogs=scheme.include_backlogs_in_sgpa,
            decimals=scheme.sgpa_rounding_decimals,
        )
        cumulative_metrics.append({"sgpa": sgpa, "total_credits": total_credits})
        cgpa = compute_cgpa(
            cumulative_metrics,
            method=scheme.cgpa_method,
            decimals=scheme.sgpa_rounding_decimals,
        )

        # Latest academic year in this semester
        latest_ay_id = max(entries, key=lambda pair: pair[1].start_year)[1].id
        active_backlogs = pending_by_sem.get(sem_id, 0)

        if failed_subjects == 0:
            overall_status = "PASS_WITH_GRACE" if grace_subjects > 0 else "PASS"
        elif failed_subjects <= 2:
            overall_status = "ATKT"
        else:
            overall_status = "FAIL"

        sr = existing_sem_results.get(sem_id)
        if not sr:
            sr = SemesterResult(
                student_id=student_id,
                semester_id=sem_id,
                academic_year_id=latest_ay_id,
                grading_scheme_id=scheme.id,
            )
            db.add(sr)

        sr.academic_year_id = latest_ay_id
        sr.grading_scheme_id = scheme.id
        sr.total_subjects = total_subjects
        sr.passed_subjects = passed_subjects
        sr.failed_subjects = failed_subjects
        sr.total_credits = total_credits
        sr.earned_credits = earned_credits
        sr.total_marks_obtained = total_marks_obt
        sr.total_max_marks = total_max_marks
        sr.marks_percentage = marks_pct
        sr.sgpa = sgpa
        sr.cgpa = cgpa
        sr.active_backlogs = active_backlogs
        sr.overall_status = overall_status
        updated_semester_results.append(sr)

    for sem_id, sr in existing_sem_results.items():
        if sem_id not in active_sem_ids:
            db.delete(sr)

    db.flush()
    return updated_semester_results
