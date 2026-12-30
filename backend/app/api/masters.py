"""Master data, configurable grading schemes, subjects, and notification APIs."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import (
    AcademicYear,
    Branch,
    College,
    GradingScheme,
    Notification,
    Semester,
    Student,
    Subject,
    User,
)
from app.schemas.schemas import (
    AcademicYearCreate,
    BranchCreate,
    CollegeCreate,
    GradingSchemeCreate,
    GradingSchemeUpdate,
    SubjectCreate,
)
from app.services.calculation_service import recalculate_student_academics
from app.utils.security import get_current_user, require_admin

router = APIRouter(prefix="/masters", tags=["Master Data & Settings"])


@router.get("/overview")
def get_masters_overview(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {
        "colleges": [
            {"id": c.id, "code": c.code, "name": c.name, "city": c.city, "is_authorized": c.is_authorized}
            for c in db.query(College).order_by(College.code.asc()).all()
        ],
        "branches": [
            {"id": b.id, "code": b.code, "name": b.name, "degree": b.degree}
            for b in db.query(Branch).order_by(Branch.code.asc()).all()
        ],
        "academic_years": [
            {"id": a.id, "label": a.label, "start_year": a.start_year, "end_year": a.end_year, "is_active": a.is_active}
            for a in db.query(AcademicYear).order_by(AcademicYear.start_year.desc()).all()
        ],
        "semesters": [
            {"id": s.id, "number": s.number, "name": s.name}
            for s in db.query(Semester).order_by(Semester.number.asc()).all()
        ],
        "grading_schemes": [
            {
                "id": g.id,
                "code": g.code,
                "name": g.name,
                "batch_range": g.batch_range,
                "description": g.description,
                "grade_scale_json": g.grade_scale_json,
                "pass_min_total_pct": g.pass_min_total_pct,
                "pass_min_external_pct": g.pass_min_external_pct,
                "sgpa_rounding_decimals": g.sgpa_rounding_decimals,
                "cgpa_method": g.cgpa_method,
                "include_backlogs_in_sgpa": g.include_backlogs_in_sgpa,
                "is_default": g.is_default,
            }
            for g in db.query(GradingScheme).order_by(GradingScheme.id.asc()).all()
        ],
    }


@router.get("/subjects")
def list_subjects(
    branch_id: int | None = None,
    semester_id: int | None = None,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Subject, Branch, Semester).join(Branch, Subject.branch_id == Branch.id).join(Semester, Subject.semester_id == Semester.id)
    if branch_id:
        q = q.filter(Subject.branch_id == branch_id)
    if semester_id:
        q = q.filter(Subject.semester_id == semester_id)
    return [
        {
            "id": s.id,
            "code": s.code,
            "name": s.name,
            "branch_id": s.branch_id,
            "branch_code": b.code,
            "semester_id": s.semester_id,
            "semester_number": sem.number,
            "grading_scheme_id": s.grading_scheme_id,
            "subject_type": s.subject_type,
            "credits": s.credits,
            "max_internal_marks": s.max_internal_marks,
            "max_external_marks": s.max_external_marks,
            "max_total_marks": s.max_total_marks,
            "min_pass_marks": s.min_pass_marks,
            "min_external_pass": s.min_external_pass,
        }
        for s, b, sem in q.order_by(Branch.code.asc(), Semester.number.asc(), Subject.code.asc()).all()
    ]


@router.post("/colleges", status_code=status.HTTP_201_CREATED)
def create_college(payload: CollegeCreate, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.query(College).filter(College.code.ilike(payload.code)).first():
        raise HTTPException(status_code=409, detail="College code already exists.")
    c = College(code=payload.code.upper(), name=payload.name, city=payload.city, is_authorized=payload.is_authorized)
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@router.post("/branches", status_code=status.HTTP_201_CREATED)
def create_branch(payload: BranchCreate, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.query(Branch).filter(Branch.code.ilike(payload.code)).first():
        raise HTTPException(status_code=409, detail="Branch code already exists.")
    b = Branch(code=payload.code.upper(), name=payload.name, degree=payload.degree)
    db.add(b)
    db.commit()
    db.refresh(b)
    return b


@router.post("/academic-years", status_code=status.HTTP_201_CREATED)
def create_academic_year(payload: AcademicYearCreate, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.query(AcademicYear).filter(AcademicYear.label == payload.label).first():
        raise HTTPException(status_code=409, detail="Academic year already exists.")
    if payload.is_active:
        db.query(AcademicYear).update({AcademicYear.is_active: False})
    ay = AcademicYear(label=payload.label, start_year=payload.start_year, end_year=payload.end_year, is_active=payload.is_active)
    db.add(ay)
    db.commit()
    db.refresh(ay)
    return ay


@router.post("/subjects", status_code=status.HTTP_201_CREATED)
def create_subject(payload: SubjectCreate, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    subj = Subject(**payload.model_dump())
    subj.code = subj.code.upper().strip()
    db.add(subj)
    db.commit()
    db.refresh(subj)
    return subj


@router.post("/grading-schemes", status_code=status.HTTP_201_CREATED)
def create_grading_scheme(payload: GradingSchemeCreate, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.query(GradingScheme).filter(GradingScheme.code.ilike(payload.code)).first():
        raise HTTPException(status_code=409, detail="Grading scheme code already exists.")
    if payload.is_default:
        db.query(GradingScheme).update({GradingScheme.is_default: False})
    data = payload.model_dump()
    data["code"] = data["code"].upper().strip()
    data["grade_scale_json"] = [item.model_dump() for item in payload.grade_scale_json]
    scheme = GradingScheme(**data)
    db.add(scheme)
    db.commit()
    db.refresh(scheme)
    return scheme


@router.put("/grading-schemes/{scheme_id}")
def update_grading_scheme(
    scheme_id: int,
    payload: GradingSchemeUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    scheme = db.query(GradingScheme).filter(GradingScheme.id == scheme_id).first()
    if not scheme:
        raise HTTPException(status_code=404, detail="Grading scheme not found.")
    if payload.is_default is True:
        db.query(GradingScheme).filter(GradingScheme.id != scheme_id).update({GradingScheme.is_default: False})
    for field, val in payload.model_dump(exclude_unset=True).items():
        if field == "grade_scale_json" and val is not None:
            setattr(scheme, field, [x if isinstance(x, dict) else x.model_dump() for x in val])
        else:
            setattr(scheme, field, val)
    db.flush()
    # Recalculate students using this scheme so updates stay accurate
    for st in db.query(Student).filter(Student.grading_scheme_id == scheme_id).all():
        recalculate_student_academics(db, st.id)
    db.commit()
    db.refresh(scheme)
    return scheme


@router.get("/notifications")
def list_notifications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Notification)
    if current_user.role == "admin":
        q = q.filter((Notification.user_id.is_(None)) | (Notification.user_id == current_user.id))
    else:
        q = q.filter(Notification.user_id == current_user.id)
    items = q.order_by(Notification.created_at.desc()).limit(25).all()
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "severity": n.severity,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in items
    ]


@router.post("/notifications/read-all")
def mark_all_notifications_read(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Notification).filter(Notification.is_read.is_(False))
    if current_user.role == "admin":
        q = q.filter((Notification.user_id.is_(None)) | (Notification.user_id == current_user.id))
    else:
        q = q.filter(Notification.user_id == current_user.id)
    q.update({Notification.is_read: True}, synchronize_session=False)
    db.commit()
    return {"message": "All notifications marked as read."}


@router.delete("/branches/{branch_id}")
def delete_branch(branch_id: int, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    b = db.query(Branch).filter(Branch.id == branch_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Branch not found.")
    if db.query(Student).filter(Student.branch_id == branch_id).first() or db.query(Subject).filter(Subject.branch_id == branch_id).first():
        raise HTTPException(status_code=409, detail="Cannot delete a branch that has students or subjects attached.")
    db.delete(b)
    db.commit()
    return {"message": f"Branch '{b.code}' deleted."}


@router.delete("/colleges/{college_id}")
def delete_college(college_id: int, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    c = db.query(College).filter(College.id == college_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="College not found.")
    if db.query(Student).filter(Student.college_id == college_id).first():
        raise HTTPException(status_code=409, detail="Cannot delete a college that has students attached.")
    db.delete(c)
    db.commit()
    return {"message": f"College '{c.code}' deleted."}


@router.delete("/academic-years/{ay_id}")
def delete_academic_year(ay_id: int, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    ay = db.query(AcademicYear).filter(AcademicYear.id == ay_id).first()
    if not ay:
        raise HTTPException(status_code=404, detail="Academic year not found.")
    from app.models.entities import ExaminationResult
    if db.query(ExaminationResult).filter(ExaminationResult.academic_year_id == ay_id).first():
        raise HTTPException(status_code=409, detail="Cannot delete an academic year that has examination results.")
    db.delete(ay)
    db.commit()
    return {"message": f"Academic year '{ay.label}' deleted."}


@router.post("/academic-years/{ay_id}/activate")
def activate_academic_year(ay_id: int, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    ay = db.query(AcademicYear).filter(AcademicYear.id == ay_id).first()
    if not ay:
        raise HTTPException(status_code=404, detail="Academic year not found.")
    db.query(AcademicYear).update({AcademicYear.is_active: False})
    ay.is_active = True
    db.commit()
    return {"message": f"Academic year '{ay.label}' is now active."}


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notif_id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"message": "Marked as read"}
