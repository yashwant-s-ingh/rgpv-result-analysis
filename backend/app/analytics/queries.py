"""Database-driven analytics queries for Dashboard, Subjects, Backlogs, Semesters, Toppers, and Colleges."""
from collections import defaultdict
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.entities import (
    AcademicYear,
    BacklogRecord,
    Branch,
    College,
    ExaminationResult,
    GradingScheme,
    Semester,
    SemesterResult,
    Student,
    Subject,
)


def _apply_common_filters(query, model, db: Session, academic_year_id: Optional[int], semester_id: Optional[int], branch_id: Optional[int], college_id: Optional[int] = None, scheme_id: Optional[int] = None):
    if academic_year_id and hasattr(model, "academic_year_id"):
        query = query.filter(model.academic_year_id == academic_year_id)
    if semester_id and hasattr(model, "semester_id"):
        query = query.filter(model.semester_id == semester_id)
    if branch_id or college_id or scheme_id:
        query = query.join(Student, model.student_id == Student.id)
        if branch_id:
            query = query.filter(Student.branch_id == branch_id)
        if college_id:
            query = query.filter(Student.college_id == college_id)
        if scheme_id:
            query = query.filter(Student.grading_scheme_id == scheme_id)
    return query


def get_dashboard_analytics(
    db: Session,
    academic_year_id: Optional[int] = None,
    semester_id: Optional[int] = None,
    branch_id: Optional[int] = None,
    college_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Compute all 8 KPI cards and 6 dashboard charts strictly from live DB rows."""
    student_q = db.query(Student)
    if branch_id:
        student_q = student_q.filter(Student.branch_id == branch_id)
    if college_id:
        student_q = student_q.filter(Student.college_id == college_id)
    students = student_q.all()
    student_ids = {s.id for s in students}
    student_map = {s.id: s for s in students}

    res_q = db.query(ExaminationResult).filter(ExaminationResult.is_latest_effective.is_(True))
    if academic_year_id:
        res_q = res_q.filter(ExaminationResult.academic_year_id == academic_year_id)
    if semester_id:
        res_q = res_q.filter(ExaminationResult.semester_id == semester_id)
    if student_ids:
        res_q = res_q.filter(ExaminationResult.student_id.in_(student_ids))
    else:
        res_q = res_q.filter(ExaminationResult.id == -1)
    effective_results = res_q.all()

    total_records_q = db.query(ExaminationResult)
    if academic_year_id:
        total_records_q = total_records_q.filter(ExaminationResult.academic_year_id == academic_year_id)
    if semester_id:
        total_records_q = total_records_q.filter(ExaminationResult.semester_id == semester_id)
    if student_ids:
        total_records_q = total_records_q.filter(ExaminationResult.student_id.in_(student_ids))
    else:
        total_records_q = total_records_q.filter(ExaminationResult.id == -1)
    total_results_uploaded = total_records_q.count()

    passed_count = sum(1 for r in effective_results if r.result_status in {"PASS", "GRACE"})
    failed_count = sum(1 for r in effective_results if r.result_status in {"FAIL", "ABSENT"})
    total_eff = len(effective_results)
    pass_pct = round((passed_count / total_eff) * 100.0, 2) if total_eff else 0.0
    fail_pct = round((failed_count / total_eff) * 100.0, 2) if total_eff else 0.0

    # Semester results for SGPA stats
    sr_q = db.query(SemesterResult)
    if academic_year_id:
        sr_q = sr_q.filter(SemesterResult.academic_year_id == academic_year_id)
    if semester_id:
        sr_q = sr_q.filter(SemesterResult.semester_id == semester_id)
    if student_ids:
        sr_q = sr_q.filter(SemesterResult.student_id.in_(student_ids))
    else:
        sr_q = sr_q.filter(SemesterResult.id == -1)
    sem_results = sr_q.all()

    sgpas = [float(sr.sgpa) for sr in sem_results]
    avg_sgpa = round(sum(sgpas) / len(sgpas), 2) if sgpas else 0.0
    highest_sgpa = round(max(sgpas), 2) if sgpas else 0.0

    # Deduplicated backlog records
    bl_q = db.query(BacklogRecord).filter(BacklogRecord.status == "PENDING")
    if semester_id:
        bl_q = bl_q.filter(BacklogRecord.semester_id == semester_id)
    if academic_year_id:
        bl_q = bl_q.filter(BacklogRecord.origin_academic_year_id == academic_year_id)
    if student_ids:
        bl_q = bl_q.filter(BacklogRecord.student_id.in_(student_ids))
    else:
        bl_q = bl_q.filter(BacklogRecord.id == -1)
    pending_backlogs = bl_q.all()
    total_backlogs = len(pending_backlogs)
    students_with_backlogs = len({b.student_id for b in pending_backlogs})

    has_synthetic = any(s.is_synthetic for s in students)

    # Chart 1: Pass vs Fail Pie
    pass_fail_pie = [
        {"name": "Passed", "value": passed_count, "color": "#10B981"},
        {"name": "Failed / Absent", "value": failed_count, "color": "#EF4444"},
    ]

    # Chart 2: Branch-wise Performance Bar
    branches = {b.id: b for b in db.query(Branch).all()}
    branch_buckets: Dict[int, Dict[str, Any]] = defaultdict(lambda: {"pass": 0, "total": 0, "sgpas": [], "pcts": []})
    for r in effective_results:
        st = student_map.get(r.student_id)
        if not st:
            continue
        b = branch_buckets[st.branch_id]
        b["total"] += 1
        b["pcts"].append(float(r.percentage))
        if r.result_status in {"PASS", "GRACE"}:
            b["pass"] += 1
    for sr in sem_results:
        st = student_map.get(sr.student_id)
        if st:
            branch_buckets[st.branch_id]["sgpas"].append(float(sr.sgpa))

    branch_performance = []
    for bid, data in sorted(branch_buckets.items(), key=lambda kv: branches[kv[0]].code if kv[0] in branches else ""):
        br = branches.get(bid)
        if not br:
            continue
        branch_performance.append({
            "branch_code": br.code,
            "branch_name": br.name,
            "pass_percentage": round((data["pass"] / data["total"]) * 100.0, 2) if data["total"] else 0.0,
            "avg_marks_pct": round(sum(data["pcts"]) / len(data["pcts"]), 2) if data["pcts"] else 0.0,
            "avg_sgpa": round(sum(data["sgpas"]) / len(data["sgpas"]), 2) if data["sgpas"] else 0.0,
            "total_records": data["total"],
        })

    # Chart 3: Semester-wise SGPA Line (ignore semester filter here so progression is visible)
    sem_map = {s.id: s for s in db.query(Semester).all()}
    sem_line_q = db.query(SemesterResult)
    if academic_year_id:
        sem_line_q = sem_line_q.filter(SemesterResult.academic_year_id == academic_year_id)
    if student_ids:
        sem_line_q = sem_line_q.filter(SemesterResult.student_id.in_(student_ids))
    else:
        sem_line_q = sem_line_q.filter(SemesterResult.id == -1)
    sem_buckets: Dict[int, List[SemesterResult]] = defaultdict(list)
    for sr in sem_line_q.all():
        sem_buckets[sr.semester_id].append(sr)

    semester_sgpa_trend = []
    for sid, rows in sorted(sem_buckets.items(), key=lambda kv: sem_map[kv[0]].number if kv[0] in sem_map else kv[0]):
        s_obj = sem_map.get(sid)
        if not s_obj:
            continue
        semester_sgpa_trend.append({
            "semester": f"Sem {s_obj.number}",
            "semester_number": s_obj.number,
            "avg_sgpa": round(sum(float(x.sgpa) for x in rows) / len(rows), 2),
            "avg_cgpa": round(sum(float(x.cgpa) for x in rows) / len(rows), 2),
            "avg_marks_pct": round(sum(float(x.marks_percentage) for x in rows) / len(rows), 2),
            "students_count": len(rows),
        })

    # Chart 4: Subject-wise Average Marks (top 10 by volume / lowest avg highlighted)
    subjects = {s.id: s for s in db.query(Subject).all()}
    subj_buckets: Dict[int, Dict[str, Any]] = defaultdict(lambda: {"pcts": [], "pass": 0, "total": 0})
    for r in effective_results:
        sb = subj_buckets[r.subject_id]
        sb["total"] += 1
        sb["pcts"].append(float(r.percentage))
        if r.result_status in {"PASS", "GRACE"}:
            sb["pass"] += 1

    subject_averages = []
    for sub_id, data in subj_buckets.items():
        sub = subjects.get(sub_id)
        if not sub:
            continue
        subject_averages.append({
            "subject_code": sub.code,
            "subject_name": sub.name,
            "avg_marks_pct": round(sum(data["pcts"]) / len(data["pcts"]), 2),
            "pass_percentage": round((data["pass"] / data["total"]) * 100.0, 2),
            "students": data["total"],
        })
    subject_averages.sort(key=lambda x: x["avg_marks_pct"])
    subject_averages_chart = subject_averages[:12]

    # Chart 5: Academic Performance Distribution (SGPA bands)
    bands = [
        ("9.0 - 10.0", 9.0, 10.01),
        ("8.0 - 8.99", 8.0, 9.0),
        ("7.0 - 7.99", 7.0, 8.0),
        ("6.0 - 6.99", 6.0, 7.0),
        ("5.0 - 5.99", 5.0, 6.0),
        ("< 5.0", 0.0, 5.0),
    ]
    perf_distribution = []
    for label, lo, hi in bands:
        cnt = sum(1 for g in sgpas if lo <= g < hi)
        perf_distribution.append({"range": label, "count": cnt})

    # Chart 6: Backlog Distribution by Semester (Pending vs Cleared)
    all_bl_q = db.query(BacklogRecord)
    if student_ids:
        all_bl_q = all_bl_q.filter(BacklogRecord.student_id.in_(student_ids))
    else:
        all_bl_q = all_bl_q.filter(BacklogRecord.id == -1)
    bl_by_sem: Dict[int, Dict[str, int]] = defaultdict(lambda: {"pending": 0, "cleared": 0})
    for b in all_bl_q.all():
        if b.status == "PENDING":
            bl_by_sem[b.semester_id]["pending"] += 1
        else:
            bl_by_sem[b.semester_id]["cleared"] += 1

    backlog_distribution = []
    for sid, counts in sorted(bl_by_sem.items(), key=lambda kv: sem_map[kv[0]].number if kv[0] in sem_map else kv[0]):
        s_obj = sem_map.get(sid)
        if not s_obj:
            continue
        backlog_distribution.append({
            "semester": f"Sem {s_obj.number}",
            "pending": counts["pending"],
            "cleared": counts["cleared"],
        })

    return {
        "contains_synthetic_data": has_synthetic,
        "kpis": {
            "total_students": len(students),
            "total_results_uploaded": total_results_uploaded,
            "effective_subject_results": total_eff,
            "pass_percentage": pass_pct,
            "fail_percentage": fail_pct,
            "total_backlogs": total_backlogs,
            "avg_sgpa": avg_sgpa,
            "highest_sgpa": highest_sgpa,
            "students_with_backlogs": students_with_backlogs,
        },
        "charts": {
            "pass_vs_fail": pass_fail_pie,
            "branch_performance": branch_performance,
            "semester_sgpa_trend": semester_sgpa_trend,
            "subject_averages": subject_averages_chart,
            "performance_distribution": perf_distribution,
            "backlog_distribution": backlog_distribution,
        },
    }


def get_subject_analytics(
    db: Session,
    academic_year_id: Optional[int] = None,
    semester_id: Optional[int] = None,
    branch_id: Optional[int] = None,
) -> Dict[str, Any]:
    q = db.query(ExaminationResult, Subject, Branch, Semester, Student).join(
        Subject, ExaminationResult.subject_id == Subject.id
    ).join(
        Branch, Subject.branch_id == Branch.id
    ).join(
        Semester, Subject.semester_id == Semester.id
    ).join(
        Student, ExaminationResult.student_id == Student.id
    ).filter(ExaminationResult.is_latest_effective.is_(True))

    if academic_year_id:
        q = q.filter(ExaminationResult.academic_year_id == academic_year_id)
    if semester_id:
        q = q.filter(ExaminationResult.semester_id == semester_id)
    if branch_id:
        q = q.filter(Student.branch_id == branch_id)

    rows = q.all()
    grouped: Dict[int, Dict[str, Any]] = {}
    for res, subj, branch, sem, _st in rows:
        entry = grouped.setdefault(
            subj.id,
            {
                "subject_id": subj.id,
                "code": subj.code,
                "name": subj.name,
                "branch_code": branch.code,
                "semester_number": sem.number,
                "subject_type": subj.subject_type,
                "credits": subj.credits,
                "max_marks": subj.max_total_marks,
                "marks": [],
                "pcts": [],
                "gps": [],
                "grades": defaultdict(int),
                "passed": 0,
                "failed": 0,
                "year_fail_rates": defaultdict(lambda: {"fail": 0, "total": 0}),
            },
        )
        entry["marks"].append(float(res.total_marks))
        entry["pcts"].append(float(res.percentage))
        entry["gps"].append(float(res.grade_point))
        entry["grades"][res.grade] += 1
        entry["year_fail_rates"][res.academic_year_id]["total"] += 1
        if res.result_status in {"PASS", "GRACE"}:
            entry["passed"] += 1
        else:
            entry["failed"] += 1
            entry["year_fail_rates"][res.academic_year_id]["fail"] += 1

    subjects_out = []
    for data in grouped.values():
        total = data["passed"] + data["failed"]
        pass_pct = round((data["passed"] / total) * 100.0, 2) if total else 0.0
        fail_pct = round((data["failed"] / total) * 100.0, 2) if total else 0.0
        avg_marks = round(sum(data["marks"]) / len(data["marks"]), 2) if data["marks"] else 0.0
        avg_pct = round(sum(data["pcts"]) / len(data["pcts"]), 2) if data["pcts"] else 0.0
        avg_gp = round(sum(data["gps"]) / len(data["gps"]), 2) if data["gps"] else 0.0
        # Difficulty index: higher = harder (combines fail rate and inverse average pct)
        difficulty_score = round((fail_pct * 0.65) + ((100.0 - avg_pct) * 0.35), 2)
        consistent_high_fail = (
            fail_pct >= 25.0
            or (
                len(data["year_fail_rates"]) >= 2
                and all((v["fail"] / v["total"]) >= 0.2 for v in data["year_fail_rates"].values() if v["total"])
            )
        )
        subjects_out.append({
            "subject_id": data["subject_id"],
            "code": data["code"],
            "name": data["name"],
            "branch_code": data["branch_code"],
            "semester": f"Sem {data['semester_number']}",
            "semester_number": data["semester_number"],
            "subject_type": data["subject_type"],
            "credits": data["credits"],
            "max_marks": data["max_marks"],
            "students_count": total,
            "passed_count": data["passed"],
            "failed_count": data["failed"],
            "pass_percentage": pass_pct,
            "fail_percentage": fail_pct,
            "avg_marks": avg_marks,
            "avg_percentage": avg_pct,
            "highest_marks": round(max(data["marks"]), 2) if data["marks"] else 0.0,
            "lowest_marks": round(min(data["marks"]), 2) if data["marks"] else 0.0,
            "avg_grade_point": avg_gp,
            "difficulty_score": difficulty_score,
            "consistent_high_failure": consistent_high_fail,
            "grade_distribution": dict(sorted(data["grades"].items())),
        })

    subjects_ranked_best = sorted(subjects_out, key=lambda x: (-x["pass_percentage"], -x["avg_percentage"]))
    most_difficult = sorted(subjects_out, key=lambda x: -x["difficulty_score"])[:10]
    highest_failure = sorted(subjects_out, key=lambda x: (-x["fail_percentage"], -x["failed_count"]))[:10]

    return {
        "total_subjects": len(subjects_out),
        "subjects": subjects_ranked_best,
        "most_difficult": most_difficult,
        "highest_failure_rate": highest_failure,
    }


def get_backlog_analytics(
    db: Session,
    academic_year_id: Optional[int] = None,
    semester_id: Optional[int] = None,
    branch_id: Optional[int] = None,
    student_id: Optional[int] = None,
) -> Dict[str, Any]:
    q = db.query(BacklogRecord, Student, Branch, Subject, Semester, AcademicYear).join(
        Student, BacklogRecord.student_id == Student.id
    ).join(
        Branch, Student.branch_id == Branch.id
    ).join(
        Subject, BacklogRecord.subject_id == Subject.id
    ).join(
        Semester, BacklogRecord.semester_id == Semester.id
    ).join(
        AcademicYear, BacklogRecord.origin_academic_year_id == AcademicYear.id
    )
    if academic_year_id:
        q = q.filter(BacklogRecord.origin_academic_year_id == academic_year_id)
    if semester_id:
        q = q.filter(BacklogRecord.semester_id == semester_id)
    if branch_id:
        q = q.filter(Student.branch_id == branch_id)
    if student_id:
        q = q.filter(Student.id == student_id)

    rows = q.all()
    total_unique = len(rows)
    pending = sum(1 for b, *_ in rows if b.status == "PENDING")
    cleared = sum(1 for b, *_ in rows if b.status == "CLEARED")

    by_student: Dict[int, Dict[str, Any]] = {}
    by_subject: Dict[str, Dict[str, Any]] = {}
    by_semester: Dict[int, Dict[str, Any]] = {}
    history = []

    cleared_ay_map = {ay.id: ay.label for ay in db.query(AcademicYear).all()}

    for bl, st, br, subj, sem, orig_ay in rows:
        se = by_student.setdefault(
            st.id,
            {
                "student_id": st.id,
                "enrollment_number": st.enrollment_number,
                "full_name": st.full_name,
                "branch_code": br.code,
                "pending_count": 0,
                "cleared_count": 0,
                "total_backlogs": 0,
                "subjects": [],
            },
        )
        se["total_backlogs"] += 1
        if bl.status == "PENDING":
            se["pending_count"] += 1
        else:
            se["cleared_count"] += 1
        se["subjects"].append(f"{subj.code} ({bl.status})")

        sub_key = f"{subj.code} - {subj.name}"
        sube = by_subject.setdefault(
            sub_key,
            {"subject_code": subj.code, "subject_name": subj.name, "pending": 0, "cleared": 0, "total": 0},
        )
        sube["total"] += 1
        sube["pending" if bl.status == "PENDING" else "cleared"] += 1

        seme = by_semester.setdefault(
            sem.number,
            {"semester": f"Sem {sem.number}", "semester_number": sem.number, "pending": 0, "cleared": 0},
        )
        seme["pending" if bl.status == "PENDING" else "cleared"] += 1

        history.append({
            "backlog_id": bl.id,
            "student_id": st.id,
            "enrollment_number": st.enrollment_number,
            "student_name": st.full_name,
            "branch_code": br.code,
            "subject_code": subj.code,
            "subject_name": subj.name,
            "semester": f"Sem {sem.number}",
            "origin_year": orig_ay.label,
            "cleared_year": cleared_ay_map.get(bl.cleared_academic_year_id) if bl.cleared_academic_year_id else None,
            "attempts_count": bl.attempts_count,
            "status": bl.status,
        })

    students_list = sorted(by_student.values(), key=lambda x: (-x["pending_count"], -x["total_backlogs"]))
    multiple_pending_students = [
        {**s, "warning_level": "critical" if s["pending_count"] >= 3 else "warning"}
        for s in students_list
        if s["pending_count"] >= 2
    ]

    return {
        "summary": {
            "total_unique_backlogs": total_unique,
            "pending_backlogs": pending,
            "cleared_backlogs": cleared,
            "students_with_pending_backlogs": sum(1 for s in students_list if s["pending_count"] > 0),
            "students_with_multiple_backlogs": len(multiple_pending_students),
            "clearance_rate": round((cleared / total_unique) * 100.0, 2) if total_unique else 0.0,
        },
        "by_subject": sorted(by_subject.values(), key=lambda x: (-x["pending"], -x["total"]))[:15],
        "by_semester": [by_semester[k] for k in sorted(by_semester.keys())],
        "students_with_backlogs": students_list,
        "multiple_backlog_alerts": multiple_pending_students,
        "history": sorted(history, key=lambda x: (0 if x["status"] == "PENDING" else 1, x["enrollment_number"], x["subject_code"])),
    }


def get_semester_comparison(
    db: Session,
    branch_id: Optional[int] = None,
    student_id: Optional[int] = None,
    academic_year_id: Optional[int] = None,
) -> Dict[str, Any]:
    q = db.query(SemesterResult, Semester, Student).join(
        Semester, SemesterResult.semester_id == Semester.id
    ).join(
        Student, SemesterResult.student_id == Student.id
    )
    if branch_id:
        q = q.filter(Student.branch_id == branch_id)
    if student_id:
        q = q.filter(Student.id == student_id)
    if academic_year_id:
        q = q.filter(SemesterResult.academic_year_id == academic_year_id)

    rows = q.all()
    sem_buckets: Dict[int, List[SemesterResult]] = defaultdict(list)
    per_student: Dict[int, List[tuple]] = defaultdict(list)

    for sr, sem, _st in rows:
        sem_buckets[sem.number].append(sr)
        per_student[sr.student_id].append((sem.number, sr))

    comparison = []
    prev_sgpa = None
    for snum in sorted(sem_buckets.keys()):
        items = sem_buckets[snum]
        avg_sgpa = round(sum(float(x.sgpa) for x in items) / len(items), 2)
        avg_cgpa = round(sum(float(x.cgpa) for x in items) / len(items), 2)
        avg_pct = round(sum(float(x.marks_percentage) for x in items) / len(items), 2)
        total_subs = sum(x.total_subjects for x in items)
        passed_subs = sum(x.passed_subjects for x in items)
        pass_sub_pct = round((passed_subs / total_subs) * 100.0, 2) if total_subs else 0.0
        backlogs = sum(x.active_backlogs for x in items)

        delta = round(avg_sgpa - prev_sgpa, 2) if prev_sgpa is not None else 0.0
        if prev_sgpa is None:
            trend = "baseline"
        elif delta >= 0.2:
            trend = "improved"
        elif delta <= -0.2:
            trend = "declined"
        else:
            trend = "consistent"
        prev_sgpa = avg_sgpa

        comparison.append({
            "semester": f"Sem {snum}",
            "semester_number": snum,
            "students_count": len(items),
            "avg_sgpa": avg_sgpa,
            "avg_cgpa": avg_cgpa,
            "avg_marks_pct": avg_pct,
            "passed_subjects_pct": pass_sub_pct,
            "active_backlogs": backlogs,
            "sgpa_delta": delta,
            "trend": trend,
        })

    # Per-student trajectory summary
    student_map = {s.id: s for s in db.query(Student).all()}
    branch_map = {b.id: b.code for b in db.query(Branch).all()}
    improved_students = []
    declining_students = []
    consistent_students = []

    for st_id, pairs in per_student.items():
        if len(pairs) < 2:
            continue
        pairs.sort(key=lambda p: p[0])
        first_sgpa = float(pairs[0][1].sgpa)
        last_sgpa = float(pairs[-1][1].sgpa)
        change = round(last_sgpa - first_sgpa, 2)
        st = student_map.get(st_id)
        if not st:
            continue
        item = {
            "student_id": st.id,
            "enrollment_number": st.enrollment_number,
            "full_name": st.full_name,
            "branch_code": branch_map.get(st.branch_id, ""),
            "from_semester": f"Sem {pairs[0][0]}",
            "to_semester": f"Sem {pairs[-1][0]}",
            "first_sgpa": first_sgpa,
            "latest_sgpa": last_sgpa,
            "change": change,
        }
        if change >= 0.4:
            improved_students.append(item)
        elif change <= -0.4:
            declining_students.append(item)
        else:
            consistent_students.append(item)

    return {
        "semesters": comparison,
        "trajectory_summary": {
            "improved_count": len(improved_students),
            "declining_count": len(declining_students),
            "consistent_count": len(consistent_students),
        },
        "improved_students": sorted(improved_students, key=lambda x: -x["change"])[:10],
        "declining_students": sorted(declining_students, key=lambda x: x["change"])[:10],
        "consistent_students": sorted(consistent_students, key=lambda x: -x["latest_sgpa"])[:10],
    }


def get_topper_analytics(
    db: Session,
    grading_scheme_id: Optional[int] = None,
    branch_id: Optional[int] = None,
    semester_id: Optional[int] = None,
    academic_year_id: Optional[int] = None,
    rank_by: str = "cgpa",
    exclude_with_backlogs: bool = True,
) -> Dict[str, Any]:
    """Scheme-aware ranking so incomparable examination schemes are never mixed."""
    schemes = db.query(GradingScheme).all()
    if grading_scheme_id:
        selected_scheme = next((s for s in schemes if s.id == grading_scheme_id), None)
    else:
        selected_scheme = next((s for s in schemes if s.is_default), schemes[0] if schemes else None)

    if not selected_scheme:
        return {"scheme": None, "top_10": [], "branch_toppers": [], "semester_toppers": [], "subject_toppers": []}

    students_q = db.query(Student, Branch).join(Branch, Student.branch_id == Branch.id).filter(
        Student.grading_scheme_id == selected_scheme.id
    )
    if branch_id:
        students_q = students_q.filter(Student.branch_id == branch_id)
    student_rows = students_q.all()
    student_ids = {s.id for s, _ in student_rows}
    st_info = {s.id: (s, b) for s, b in student_rows}

    if not student_ids:
        return {
            "scheme": {"id": selected_scheme.id, "code": selected_scheme.code, "name": selected_scheme.name},
            "rank_by": rank_by,
            "exclude_with_backlogs": exclude_with_backlogs,
            "top_10": [],
            "branch_toppers": [],
            "semester_toppers": [],
            "subject_toppers": [],
        }

    # Latest semester result per student (or filtered semester)
    sr_q = db.query(SemesterResult, Semester).join(Semester, SemesterResult.semester_id == Semester.id).filter(
        SemesterResult.student_id.in_(student_ids),
        SemesterResult.grading_scheme_id == selected_scheme.id,
    )
    if academic_year_id:
        sr_q = sr_q.filter(SemesterResult.academic_year_id == academic_year_id)
    if semester_id:
        sr_q = sr_q.filter(SemesterResult.semester_id == semester_id)
    sr_rows = sr_q.all()

    pending_map: Dict[int, int] = defaultdict(int)
    for b in db.query(BacklogRecord).filter(BacklogRecord.student_id.in_(student_ids), BacklogRecord.status == "PENDING").all():
        pending_map[b.student_id] += 1

    latest_sr_by_student: Dict[int, tuple] = {}
    for sr, sem in sr_rows:
        existing = latest_sr_by_student.get(sr.student_id)
        if not existing or sem.number > existing[1].number:
            latest_sr_by_student[sr.student_id] = (sr, sem)

    metric_key = rank_by if rank_by in {"cgpa", "sgpa", "marks_percentage"} else "cgpa"
    ranked_candidates = []
    for st_id, (sr, sem) in latest_sr_by_student.items():
        pending_cnt = pending_map.get(st_id, 0)
        if exclude_with_backlogs and pending_cnt > 0:
            continue
        st, br = st_info[st_id]
        ranked_candidates.append({
            "student_id": st.id,
            "enrollment_number": st.enrollment_number,
            "full_name": st.full_name,
            "branch_code": br.code,
            "branch_name": br.name,
            "semester": f"Sem {sem.number}",
            "sgpa": float(sr.sgpa),
            "cgpa": float(sr.cgpa),
            "marks_percentage": float(sr.marks_percentage),
            "active_backlogs": pending_cnt,
            "score": float(getattr(sr, metric_key)),
        })

    ranked_candidates.sort(key=lambda x: (-x["score"], -x["marks_percentage"], x["active_backlogs"]))
    for idx, item in enumerate(ranked_candidates, start=1):
        item["rank"] = idx

    # Branch-wise toppers
    branch_toppers_map: Dict[str, Dict] = {}
    for item in ranked_candidates:
        if item["branch_code"] not in branch_toppers_map:
            branch_toppers_map[item["branch_code"]] = item

    # Semester-wise toppers
    sem_top_candidates: Dict[int, List[Dict]] = defaultdict(list)
    for sr, sem in sr_rows:
        pending_cnt = pending_map.get(sr.student_id, 0)
        if exclude_with_backlogs and pending_cnt > 0:
            continue
        st, br = st_info[sr.student_id]
        sem_top_candidates[sem.number].append({
            "semester": f"Sem {sem.number}",
            "semester_number": sem.number,
            "student_id": st.id,
            "enrollment_number": st.enrollment_number,
            "full_name": st.full_name,
            "branch_code": br.code,
            "sgpa": float(sr.sgpa),
            "cgpa": float(sr.cgpa),
            "marks_percentage": float(sr.marks_percentage),
        })
    semester_toppers = []
    for snum in sorted(sem_top_candidates.keys()):
        best = max(sem_top_candidates[snum], key=lambda x: (x["sgpa"], x["marks_percentage"]))
        semester_toppers.append(best)

    # Subject-wise highest marks
    subj_q = db.query(ExaminationResult, Subject, Student, Branch).join(
        Subject, ExaminationResult.subject_id == Subject.id
    ).join(
        Student, ExaminationResult.student_id == Student.id
    ).join(
        Branch, Student.branch_id == Branch.id
    ).filter(
        ExaminationResult.is_latest_effective.is_(True),
        ExaminationResult.student_id.in_(student_ids),
        ExaminationResult.grading_scheme_id == selected_scheme.id,
    )
    if semester_id:
        subj_q = subj_q.filter(ExaminationResult.semester_id == semester_id)
    if academic_year_id:
        subj_q = subj_q.filter(ExaminationResult.academic_year_id == academic_year_id)

    subject_best: Dict[str, Dict] = {}
    for res, subj, st, br in subj_q.all():
        key = f"{subj.code}-{br.code}"
        cur = subject_best.get(key)
        if not cur or float(res.total_marks) > cur["marks_obtained"]:
            subject_best[key] = {
                "subject_code": subj.code,
                "subject_name": subj.name,
                "branch_code": br.code,
                "student_name": st.full_name,
                "enrollment_number": st.enrollment_number,
                "marks_obtained": float(res.total_marks),
                "max_marks": float(res.max_marks),
                "percentage": float(res.percentage),
                "grade": res.grade,
            }

    return {
        "scheme": {
            "id": selected_scheme.id,
            "code": selected_scheme.code,
            "name": selected_scheme.name,
            "batch_range": selected_scheme.batch_range,
        },
        "note": f"Rankings strictly compare students within scheme '{selected_scheme.code}' so incompatible schemes are never mixed.",
        "rank_by": metric_key,
        "exclude_with_backlogs": exclude_with_backlogs,
        "top_10": ranked_candidates[:10],
        "highest_sgpa": max((x["sgpa"] for x in ranked_candidates), default=0.0),
        "highest_cgpa": max((x["cgpa"] for x in ranked_candidates), default=0.0),
        "branch_toppers": sorted(branch_toppers_map.values(), key=lambda x: x["branch_code"]),
        "semester_toppers": semester_toppers,
        "subject_toppers": sorted(subject_best.values(), key=lambda x: (-x["percentage"], x["subject_code"]))[:15],
    }


def get_college_comparison(db: Session, academic_year_id: Optional[int] = None, semester_id: Optional[int] = None) -> List[Dict[str, Any]]:
    colleges = db.query(College).filter(College.is_authorized.is_(True)).all()
    out = []
    for col in colleges:
        dash = get_dashboard_analytics(db, academic_year_id=academic_year_id, semester_id=semester_id, college_id=col.id)
        out.append({
            "college_id": col.id,
            "code": col.code,
            "name": col.name,
            "city": col.city,
            **dash["kpis"],
        })
    return out
