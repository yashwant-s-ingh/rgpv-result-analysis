"""Result querying, manual entry, flexible CSV/Excel preview, upload, and error reports."""
import csv
import io
import json
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import (
    AcademicYear,
    BacklogRecord,
    Branch,
    ExaminationResult,
    GradingScheme,
    Semester,
    SemesterResult,
    Student,
    Subject,
    UploadHistory,
    User,
)
from app.schemas.schemas import ManualResultCreate
from app.services.calculation_service import evaluate_subject_result, recalculate_student_academics
from app.services.upload_service import (
    CANONICAL_FIELDS,
    auto_map_columns,
    import_results_dataframe,
    parse_dataframe,
    validate_and_preview,
)
from app.utils.config import get_settings
from app.utils.security import get_current_user, require_admin

router = APIRouter(prefix="/results", tags=["Results & Upload"])


def _read_and_check_file(file: UploadFile) -> tuple[bytes, str]:
    settings = get_settings()
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename missing.")
    lower = file.filename.lower()
    if not lower.endswith((".csv", ".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="Only .csv, .xlsx, or .xls files are supported.")
    data = file.file.read()
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(data) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )
    return data, file.filename


@router.get("/upload/fields")
def get_canonical_upload_fields(_admin: User = Depends(require_admin)):
    return {"fields": CANONICAL_FIELDS}


@router.post("/upload/preview")
def preview_upload(
    file: UploadFile = File(...),
    column_mapping_json: Optional[str] = Form(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    data, filename = _read_and_check_file(file)
    try:
        df, file_format = parse_dataframe(data, filename)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse file: {exc}")

    headers = list(df.columns)
    suggested_mapping = auto_map_columns(headers)
    if column_mapping_json:
        try:
            active_mapping = json.loads(column_mapping_json)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid column_mapping_json.")
    else:
        active_mapping = suggested_mapping

    validation = validate_and_preview(df, active_mapping, db)
    return {
        "filename": filename,
        "file_format": file_format,
        "file_size_bytes": len(data),
        "detected_headers": headers,
        "canonical_fields": CANONICAL_FIELDS,
        "column_mapping": active_mapping,
        "suggested_mapping": suggested_mapping,
        **validation,
    }


@router.post("/upload")
def confirm_upload(
    file: UploadFile = File(...),
    column_mapping_json: Optional[str] = Form(default=None),
    update_existing: bool = Form(default=True),
    notes: Optional[str] = Form(default=None),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    data, filename = _read_and_check_file(file)
    try:
        df, file_format = parse_dataframe(data, filename)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse file: {exc}")

    if column_mapping_json:
        try:
            mapping = json.loads(column_mapping_json)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid column_mapping_json.")
    else:
        mapping = auto_map_columns(list(df.columns))

    history = import_results_dataframe(
        df=df,
        filename=filename,
        file_format=file_format,
        file_size_bytes=len(data),
        column_mapping=mapping,
        uploader=admin,
        db=db,
        update_existing=update_existing,
        notes=notes,
    )
    return {
        "upload_id": history.id,
        "filename": history.filename,
        "status": history.status,
        "total_rows": history.total_rows,
        "inserted_rows": history.inserted_rows,
        "updated_rows": history.updated_rows,
        "skipped_rows": history.skipped_rows,
        "error_rows": history.error_rows,
        "error_report": history.error_report_json or [],
        "created_at": history.created_at.isoformat() if history.created_at else None,
    }


@router.get("/upload/history")
def list_upload_history(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(UploadHistory).order_by(UploadHistory.created_at.desc()).limit(50).all()
    users = {u.id: u.full_name for u in db.query(User).all()}
    return [
        {
            "id": r.id,
            "filename": r.filename,
            "file_format": r.file_format,
            "file_size_bytes": r.file_size_bytes,
            "uploaded_by": users.get(r.uploaded_by, "System"),
            "total_rows": r.total_rows,
            "inserted_rows": r.inserted_rows,
            "updated_rows": r.updated_rows,
            "skipped_rows": r.skipped_rows,
            "error_rows": r.error_rows,
            "status": r.status,
            "notes": r.notes,
            "is_synthetic": r.is_synthetic,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.get("/upload/{upload_id}/errors")
def download_upload_error_report(
    upload_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rec = db.query(UploadHistory).filter(UploadHistory.id == upload_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Upload record not found.")
    errors = rec.error_report_json or []
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Row", "Enrollment", "Subject", "Message"])
    for e in errors:
        writer.writerow([e.get("row", ""), e.get("enrollment", ""), e.get("subject", ""), e.get("message", "")])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="upload_{upload_id}_errors.csv"'},
    )


@router.post("/manual", status_code=status.HTTP_201_CREATED)
def add_manual_result(
    payload: ManualResultCreate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    student = db.query(Student).filter(Student.id == payload.student_id).first()
    subject = db.query(Subject).filter(Subject.id == payload.subject_id).first()
    ay = db.query(AcademicYear).filter(AcademicYear.id == payload.academic_year_id).first()
    sem = db.query(Semester).filter(Semester.id == payload.semester_id).first()
    if not (student and subject and ay and sem):
        raise HTTPException(status_code=400, detail="Invalid student, subject, academic year, or semester ID.")
    scheme = db.query(GradingScheme).filter(GradingScheme.id == student.grading_scheme_id).first()
    max_m = payload.max_marks or subject.max_total_marks
    if payload.internal_marks + payload.external_marks > max_m + 0.01:
        raise HTTPException(status_code=400, detail="Total marks exceed maximum marks.")

    tot, pct, grade, gp, res_status = evaluate_subject_result(
        payload.internal_marks,
        payload.external_marks,
        max_m,
        subject,
        scheme,
        grade_override=payload.grade_override,
        status_override=payload.status_override,
    )
    existing = (
        db.query(ExaminationResult)
        .filter(
            ExaminationResult.student_id == student.id,
            ExaminationResult.subject_id == subject.id,
            ExaminationResult.academic_year_id == ay.id,
            ExaminationResult.semester_id == sem.id,
            ExaminationResult.exam_type == payload.exam_type,
            ExaminationResult.attempt_number == payload.attempt_number,
        )
        .first()
    )
    if existing:
        existing.internal_marks = payload.internal_marks
        existing.external_marks = payload.external_marks
        existing.total_marks = tot
        existing.max_marks = max_m
        existing.percentage = pct
        existing.grade = grade
        existing.grade_point = gp
        existing.credits = subject.credits
        existing.result_status = res_status
    else:
        db.add(
            ExaminationResult(
                student_id=student.id,
                subject_id=subject.id,
                academic_year_id=ay.id,
                semester_id=sem.id,
                grading_scheme_id=scheme.id,
                exam_type=payload.exam_type,
                attempt_number=payload.attempt_number,
                internal_marks=payload.internal_marks,
                external_marks=payload.external_marks,
                total_marks=tot,
                max_marks=max_m,
                percentage=pct,
                grade=grade,
                grade_point=gp,
                credits=subject.credits,
                result_status=res_status,
                is_synthetic=False,
            )
        )
    db.flush()
    recalculate_student_academics(db, student.id)
    db.commit()
    return {"message": "Result saved and SGPA/CGPA recalculated.", "total_marks": tot, "grade": grade, "result_status": res_status}


@router.get("")
def list_results(
    branch_id: Optional[int] = Query(default=None),
    semester_id: Optional[int] = Query(default=None),
    academic_year_id: Optional[int] = Query(default=None),
    enrollment_number: Optional[str] = Query(default=None),
    result_status: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    effective_only: bool = Query(default=True),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = (
        db.query(ExaminationResult, Student, Branch, Subject, Semester, AcademicYear)
        .join(Student, ExaminationResult.student_id == Student.id)
        .join(Branch, Student.branch_id == Branch.id)
        .join(Subject, ExaminationResult.subject_id == Subject.id)
        .join(Semester, ExaminationResult.semester_id == Semester.id)
        .join(AcademicYear, ExaminationResult.academic_year_id == AcademicYear.id)
    )
    if effective_only:
        q = q.filter(ExaminationResult.is_latest_effective.is_(True))
    if current_user.role != "admin":
        q = q.filter(Student.user_id == current_user.id)
    if branch_id:
        q = q.filter(Student.branch_id == branch_id)
    if semester_id:
        q = q.filter(ExaminationResult.semester_id == semester_id)
    if academic_year_id:
        q = q.filter(ExaminationResult.academic_year_id == academic_year_id)
    if enrollment_number:
        q = q.filter(Student.enrollment_number.ilike(f"%{enrollment_number.strip()}%"))
    if result_status:
        q = q.filter(ExaminationResult.result_status == result_status.upper())
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(or_(Student.full_name.ilike(like), Student.enrollment_number.ilike(like), Subject.code.ilike(like), Subject.name.ilike(like)))

    total = q.count()
    rows = (
        q.order_by(Student.enrollment_number.asc(), Semester.number.asc(), Subject.code.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    items = [
        {
            "id": r.id,
            "student_id": st.id,
            "enrollment_number": st.enrollment_number,
            "student_name": st.full_name,
            "branch_code": br.code,
            "semester_number": sem.number,
            "semester": f"Sem {sem.number}",
            "academic_year": ay.label,
            "subject_code": subj.code,
            "subject_name": subj.name,
            "subject_type": subj.subject_type,
            "credits": r.credits,
            "internal_marks": r.internal_marks,
            "external_marks": r.external_marks,
            "total_marks": r.total_marks,
            "max_marks": r.max_marks,
            "percentage": r.percentage,
            "grade": r.grade,
            "grade_point": r.grade_point,
            "exam_type": r.exam_type,
            "attempt_number": r.attempt_number,
            "result_status": r.result_status,
            "is_latest_effective": r.is_latest_effective,
        }
        for r, st, br, subj, sem, ay in rows
    ]
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/semester/{semester_num}")
def get_semester_results(
    semester_num: int,
    branch_id: Optional[int] = Query(default=None),
    academic_year_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sem = db.query(Semester).filter(Semester.number == semester_num).first()
    if not sem:
        raise HTTPException(status_code=404, detail="Semester not found.")
    q = (
        db.query(SemesterResult, Student, Branch, AcademicYear)
        .join(Student, SemesterResult.student_id == Student.id)
        .join(Branch, Student.branch_id == Branch.id)
        .join(AcademicYear, SemesterResult.academic_year_id == AcademicYear.id)
        .filter(SemesterResult.semester_id == sem.id)
    )
    if current_user.role != "admin":
        q = q.filter(Student.user_id == current_user.id)
    if branch_id:
        q = q.filter(Student.branch_id == branch_id)
    if academic_year_id:
        q = q.filter(SemesterResult.academic_year_id == academic_year_id)
    rows = q.order_by(SemesterResult.sgpa.desc()).all()
    return {
        "semester": semester_num,
        "count": len(rows),
        "items": [
            {
                "student_id": st.id,
                "enrollment_number": st.enrollment_number,
                "student_name": st.full_name,
                "branch_code": br.code,
                "academic_year": ay.label,
                "total_subjects": sr.total_subjects,
                "passed_subjects": sr.passed_subjects,
                "failed_subjects": sr.failed_subjects,
                "total_credits": sr.total_credits,
                "earned_credits": sr.earned_credits,
                "marks_percentage": sr.marks_percentage,
                "sgpa": sr.sgpa,
                "cgpa": sr.cgpa,
                "active_backlogs": sr.active_backlogs,
                "overall_status": sr.overall_status,
            }
            for sr, st, br, ay in rows
        ],
    }


@router.get("/{student_id}")
def get_student_detailed_results(
    student_id: int,
    semester_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")
    if current_user.role != "admin" and student.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied: students may only view their own results.")

    branch = db.query(Branch).filter(Branch.id == student.branch_id).first()
    scheme = db.query(GradingScheme).filter(GradingScheme.id == student.grading_scheme_id).first()

    sr_rows = (
        db.query(SemesterResult, Semester, AcademicYear)
        .join(Semester, SemesterResult.semester_id == Semester.id)
        .join(AcademicYear, SemesterResult.academic_year_id == AcademicYear.id)
        .filter(SemesterResult.student_id == student.id)
        .order_by(Semester.number.asc())
        .all()
    )

    res_q = (
        db.query(ExaminationResult, Subject, Semester, AcademicYear)
        .join(Subject, ExaminationResult.subject_id == Subject.id)
        .join(Semester, ExaminationResult.semester_id == Semester.id)
        .join(AcademicYear, ExaminationResult.academic_year_id == AcademicYear.id)
        .filter(ExaminationResult.student_id == student.id)
    )
    if semester_id:
        res_q = res_q.filter(ExaminationResult.semester_id == semester_id)
    all_subject_rows = res_q.order_by(Semester.number.asc(), Subject.code.asc(), ExaminationResult.attempt_number.asc()).all()

    bl_rows = (
        db.query(BacklogRecord, Subject, Semester, AcademicYear)
        .join(Subject, BacklogRecord.subject_id == Subject.id)
        .join(Semester, BacklogRecord.semester_id == Semester.id)
        .join(AcademicYear, BacklogRecord.origin_academic_year_id == AcademicYear.id)
        .filter(BacklogRecord.student_id == student.id)
        .all()
    )

    latest_sr = sr_rows[-1][0] if sr_rows else None
    return {
        "student": {
            "id": student.id,
            "enrollment_number": student.enrollment_number,
            "full_name": student.full_name,
            "branch_code": branch.code if branch else "",
            "branch_name": branch.name if branch else "",
            "admission_batch": student.admission_batch,
            "current_semester": student.current_semester,
            "grading_scheme_code": scheme.code if scheme else "",
            "grading_scheme_name": scheme.name if scheme else "",
            "is_synthetic": student.is_synthetic,
        },
        "summary": {
            "cgpa": float(latest_sr.cgpa) if latest_sr else 0.0,
            "latest_sgpa": float(latest_sr.sgpa) if latest_sr else 0.0,
            "latest_marks_percentage": float(latest_sr.marks_percentage) if latest_sr else 0.0,
            "pending_backlogs": sum(1 for b, *_ in bl_rows if b.status == "PENDING"),
            "cleared_backlogs": sum(1 for b, *_ in bl_rows if b.status == "CLEARED"),
            "semesters_completed": len(sr_rows),
        },
        "semesters": [
            {
                "semester_id": sem.id,
                "semester_number": sem.number,
                "semester": f"Sem {sem.number}",
                "academic_year": ay.label,
                "total_subjects": sr.total_subjects,
                "passed_subjects": sr.passed_subjects,
                "failed_subjects": sr.failed_subjects,
                "total_credits": sr.total_credits,
                "earned_credits": sr.earned_credits,
                "total_marks_obtained": sr.total_marks_obtained,
                "total_max_marks": sr.total_max_marks,
                "marks_percentage": sr.marks_percentage,
                "sgpa": sr.sgpa,
                "cgpa": sr.cgpa,
                "active_backlogs": sr.active_backlogs,
                "overall_status": sr.overall_status,
            }
            for sr, sem, ay in sr_rows
        ],
        "subject_results": [
            {
                "id": r.id,
                "semester_id": sem.id,
                "semester": f"Sem {sem.number}",
                "semester_number": sem.number,
                "academic_year": ay.label,
                "subject_code": subj.code,
                "subject_name": subj.name,
                "subject_type": subj.subject_type,
                "credits": r.credits,
                "internal_marks": r.internal_marks,
                "external_marks": r.external_marks,
                "total_marks": r.total_marks,
                "max_marks": r.max_marks,
                "percentage": r.percentage,
                "grade": r.grade,
                "grade_point": r.grade_point,
                "exam_type": r.exam_type,
                "attempt_number": r.attempt_number,
                "result_status": r.result_status,
                "is_latest_effective": r.is_latest_effective,
            }
            for r, subj, sem, ay in all_subject_rows
        ],
        "backlogs": [
            {
                "id": b.id,
                "subject_code": subj.code,
                "subject_name": subj.name,
                "semester": f"Sem {sem.number}",
                "origin_year": ay.label,
                "attempts_count": b.attempts_count,
                "status": b.status,
            }
            for b, subj, sem, ay in bl_rows
        ],
    }
