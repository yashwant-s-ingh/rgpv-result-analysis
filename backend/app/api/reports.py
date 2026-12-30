"""Downloadable PDF & Excel report endpoints for all 6 report types."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import Student, User
from app.services.report_service import (
    generate_backlog_report,
    generate_branch_report,
    generate_college_report,
    generate_semester_report,
    generate_student_report,
    generate_subject_report,
)
from app.utils.security import get_current_user, require_admin

router = APIRouter(prefix="/reports", tags=["Reports"])


def _stream_file(content: bytes, filename: str, media_type: str) -> Response:
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/student/{student_id}")
def report_student(
    student_id: int,
    format: str = Query(default="pdf", pattern="^(pdf|xlsx)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")
    if current_user.role != "admin" and student.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Students may only download their own reports.")
    try:
        content, fname, mtype = generate_student_report(db, student_id, format)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return _stream_file(content, fname, mtype)


@router.get("/semester/{semester_num}")
def report_semester(
    semester_num: int,
    academic_year_id: Optional[int] = Query(default=None),
    branch_id: Optional[int] = Query(default=None),
    format: str = Query(default="pdf", pattern="^(pdf|xlsx)$"),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        content, fname, mtype = generate_semester_report(db, semester_num, academic_year_id, branch_id, format)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return _stream_file(content, fname, mtype)


@router.get("/branch/{branch_id}")
def report_branch(
    branch_id: int,
    academic_year_id: Optional[int] = Query(default=None),
    semester_id: Optional[int] = Query(default=None),
    format: str = Query(default="pdf", pattern="^(pdf|xlsx)$"),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        content, fname, mtype = generate_branch_report(db, branch_id, academic_year_id, semester_id, format)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return _stream_file(content, fname, mtype)


@router.get("/subjects")
def report_subjects(
    subject_id: Optional[int] = Query(default=None),
    academic_year_id: Optional[int] = Query(default=None),
    semester_id: Optional[int] = Query(default=None),
    branch_id: Optional[int] = Query(default=None),
    format: str = Query(default="pdf", pattern="^(pdf|xlsx)$"),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    content, fname, mtype = generate_subject_report(db, subject_id, academic_year_id, semester_id, branch_id, format)
    return _stream_file(content, fname, mtype)


@router.get("/backlogs")
def report_backlogs(
    academic_year_id: Optional[int] = Query(default=None),
    semester_id: Optional[int] = Query(default=None),
    branch_id: Optional[int] = Query(default=None),
    format: str = Query(default="pdf", pattern="^(pdf|xlsx)$"),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    content, fname, mtype = generate_backlog_report(db, academic_year_id, semester_id, branch_id, format)
    return _stream_file(content, fname, mtype)


@router.get("/college")
def report_college(
    academic_year_id: Optional[int] = Query(default=None),
    semester_id: Optional[int] = Query(default=None),
    format: str = Query(default="pdf", pattern="^(pdf|xlsx)$"),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    content, fname, mtype = generate_college_report(db, academic_year_id, semester_id, format)
    return _stream_file(content, fname, mtype)
