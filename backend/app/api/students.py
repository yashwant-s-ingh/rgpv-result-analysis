"""Student CRUD APIs with strict role-based data privacy."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import (
    BacklogRecord,
    Branch,
    College,
    GradingScheme,
    Semester,
    SemesterResult,
    Student,
    User,
)
from app.schemas.schemas import StudentCreate, StudentUpdate
from app.utils.security import get_current_user, hash_password, require_admin

router = APIRouter(prefix="/students", tags=["Students"])


def _student_summary_dict(st: Student, db: Session) -> dict:
    branch = db.query(Branch).filter(Branch.id == st.branch_id).first()
    college = db.query(College).filter(College.id == st.college_id).first()
    scheme = db.query(GradingScheme).filter(GradingScheme.id == st.grading_scheme_id).first()
    latest_sr = (
        db.query(SemesterResult, Semester)
        .join(Semester, SemesterResult.semester_id == Semester.id)
        .filter(SemesterResult.student_id == st.id)
        .order_by(Semester.number.desc())
        .first()
    )
    pending_bl = (
        db.query(BacklogRecord)
        .filter(BacklogRecord.student_id == st.id, BacklogRecord.status == "PENDING")
        .count()
    )
    return {
        "id": st.id,
        "enrollment_number": st.enrollment_number,
        "full_name": st.full_name,
        "email": st.email,
        "college_id": st.college_id,
        "college_code": college.code if college else "",
        "college_name": college.name if college else "",
        "branch_id": st.branch_id,
        "branch_code": branch.code if branch else "",
        "branch_name": branch.name if branch else "",
        "grading_scheme_id": st.grading_scheme_id,
        "grading_scheme_code": scheme.code if scheme else "",
        "admission_batch": st.admission_batch,
        "current_semester": st.current_semester,
        "latest_sgpa": float(latest_sr[0].sgpa) if latest_sr else 0.0,
        "cgpa": float(latest_sr[0].cgpa) if latest_sr else 0.0,
        "marks_percentage": float(latest_sr[0].marks_percentage) if latest_sr else 0.0,
        "overall_status": latest_sr[0].overall_status if latest_sr else "NO_RESULTS",
        "pending_backlogs": pending_bl,
        "has_login": st.user_id is not None,
        "is_synthetic": st.is_synthetic,
    }


@router.get("")
def list_students(
    search: Optional[str] = Query(default=None),
    branch_id: Optional[int] = Query(default=None),
    college_id: Optional[int] = Query(default=None),
    semester: Optional[int] = Query(default=None),
    status_filter: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Student)
    # Students may only see their own profile
    if current_user.role != "admin":
        q = q.filter(Student.user_id == current_user.id)
    else:
        if search:
            like = f"%{search.strip()}%"
            q = q.filter(or_(Student.enrollment_number.ilike(like), Student.full_name.ilike(like)))
        if branch_id:
            q = q.filter(Student.branch_id == branch_id)
        if college_id:
            q = q.filter(Student.college_id == college_id)
        if semester:
            q = q.filter(Student.current_semester == semester)

    students = q.order_by(Student.enrollment_number.asc()).all()
    items = [_student_summary_dict(s, db) for s in students]

    if status_filter:
        sf = status_filter.upper()
        if sf == "BACKLOG":
            items = [x for x in items if x["pending_backlogs"] > 0]
        else:
            items = [x for x in items if x["overall_status"] == sf]

    total = len(items)
    start = (page - 1) * page_size
    end = start + page_size
    return {"total": total, "page": page, "page_size": page_size, "items": items[start:end]}


@router.get("/{student_id}")
def get_student(
    student_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")
    if current_user.role != "admin" and student.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only view your own student profile.")
    return _student_summary_dict(student, db)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_student(
    payload: StudentCreate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    enr = payload.enrollment_number.strip().upper()
    if db.query(Student).filter(Student.enrollment_number == enr).first():
        raise HTTPException(status_code=409, detail="Enrollment number already exists.")

    branch = db.query(Branch).filter(Branch.id == payload.branch_id).first()
    if not branch:
        raise HTTPException(status_code=400, detail="Invalid branch_id.")

    college = (
        db.query(College).filter(College.id == payload.college_id).first()
        if payload.college_id
        else db.query(College).first()
    )
    scheme = (
        db.query(GradingScheme).filter(GradingScheme.id == payload.grading_scheme_id).first()
        if payload.grading_scheme_id
        else (db.query(GradingScheme).filter(GradingScheme.is_default.is_(True)).first() or db.query(GradingScheme).first())
    )
    if not college or not scheme:
        raise HTTPException(status_code=400, detail="College and grading scheme must exist first.")

    user_id = None
    if payload.create_login:
        email = (payload.email or f"{enr.lower()}@rgpv-student.local").strip().lower()
        username = enr.lower()
        if db.query(User).filter(or_(User.email == email, User.username == username)).first():
            raise HTTPException(status_code=409, detail="Login account email or username already exists.")
        user = User(
            email=email,
            username=username,
            full_name=payload.full_name.strip(),
            password_hash=hash_password(payload.password or "Student@123"),
            role="student",
            is_active=True,
        )
        db.add(user)
        db.flush()
        user_id = user.id

    student = Student(
        user_id=user_id,
        enrollment_number=enr,
        full_name=payload.full_name.strip(),
        email=payload.email,
        college_id=college.id,
        branch_id=branch.id,
        grading_scheme_id=scheme.id,
        admission_batch=payload.admission_batch,
        current_semester=payload.current_semester,
        is_synthetic=False,
    )
    db.add(student)
    db.commit()
    db.refresh(student)
    return _student_summary_dict(student, db)


@router.put("/{student_id}")
def update_student(
    student_id: int,
    payload: StudentUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    for field in ["full_name", "email", "college_id", "branch_id", "grading_scheme_id", "admission_batch", "current_semester"]:
        val = getattr(payload, field)
        if val is not None:
            setattr(student, field, val)
    db.commit()
    db.refresh(student)
    return _student_summary_dict(student, db)


@router.delete("/{student_id}")
def delete_student(
    student_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")
    db.delete(student)
    db.commit()
    return {"message": f"Student {student.enrollment_number} deleted."}
