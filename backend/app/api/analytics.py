"""Analytics and Optional AI/ML REST APIs."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.analytics.queries import (
    get_backlog_analytics,
    get_college_comparison,
    get_dashboard_analytics,
    get_semester_comparison,
    get_subject_analytics,
    get_topper_analytics,
)
from app.database.session import get_db
from app.ml.predictor import get_student_ai_insight, train_and_evaluate_model
from app.models.entities import Student, User
from app.schemas.schemas import MLTrainRequest
from app.utils.security import get_current_user, require_admin

router = APIRouter(prefix="/analytics", tags=["Analytics & AI"])


def _resolve_own_student_id(current_user: User, db: Session) -> Optional[int]:
    if current_user.role == "admin":
        return None
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    return st.id if st else -1


@router.get("/dashboard")
def dashboard(
    academic_year_id: Optional[int] = Query(default=None),
    semester_id: Optional[int] = Query(default=None),
    branch_id: Optional[int] = Query(default=None),
    college_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "admin":
        # Return student-scoped personal overview payload
        st = db.query(Student).filter(Student.user_id == current_user.id).first()
        if not st:
            return {"role": "student", "student_linked": False, "kpis": {}, "charts": {}}
        dash = get_dashboard_analytics(db, academic_year_id=academic_year_id, semester_id=semester_id, branch_id=st.branch_id, college_id=st.college_id)
        return {"role": "student", "student_linked": True, "student_id": st.id, **dash}
    return {"role": "admin", **get_dashboard_analytics(db, academic_year_id, semester_id, branch_id, college_id)}


@router.get("/subjects")
def subjects_analytics(
    academic_year_id: Optional[int] = Query(default=None),
    semester_id: Optional[int] = Query(default=None),
    branch_id: Optional[int] = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_subject_analytics(db, academic_year_id, semester_id, branch_id)


@router.get("/backlogs")
def backlogs_analytics(
    academic_year_id: Optional[int] = Query(default=None),
    semester_id: Optional[int] = Query(default=None),
    branch_id: Optional[int] = Query(default=None),
    student_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    own_id = _resolve_own_student_id(current_user, db)
    effective_student_id = own_id if own_id is not None else student_id
    return get_backlog_analytics(db, academic_year_id, semester_id, branch_id, effective_student_id)


@router.get("/semesters")
def semesters_analytics(
    branch_id: Optional[int] = Query(default=None),
    student_id: Optional[int] = Query(default=None),
    academic_year_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    own_id = _resolve_own_student_id(current_user, db)
    effective_student_id = own_id if own_id is not None else student_id
    return get_semester_comparison(db, branch_id, effective_student_id, academic_year_id)


@router.get("/toppers")
def toppers_analytics(
    grading_scheme_id: Optional[int] = Query(default=None),
    branch_id: Optional[int] = Query(default=None),
    semester_id: Optional[int] = Query(default=None),
    academic_year_id: Optional[int] = Query(default=None),
    rank_by: str = Query(default="cgpa"),
    exclude_with_backlogs: bool = Query(default=True),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_topper_analytics(db, grading_scheme_id, branch_id, semester_id, academic_year_id, rank_by, exclude_with_backlogs)


@router.get("/colleges")
def colleges_comparison(
    academic_year_id: Optional[int] = Query(default=None),
    semester_id: Optional[int] = Query(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return {"colleges": get_college_comparison(db, academic_year_id, semester_id)}


@router.post("/ml/train")
def train_ml_model(
    payload: MLTrainRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return train_and_evaluate_model(
        db=db,
        algorithm=payload.algorithm,
        branch_id=payload.branch_id,
        grading_scheme_id=payload.grading_scheme_id,
        target_backlog_threshold=payload.target_backlog_threshold,
        test_size=payload.test_size,
    )


@router.get("/ml/insights/{student_id}")
def student_ml_insights(
    student_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")
    if current_user.role != "admin" and student.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Students can only view their own AI insights.")
    return get_student_ai_insight(db, student_id)
