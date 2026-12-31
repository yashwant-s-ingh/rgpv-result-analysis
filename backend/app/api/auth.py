"""Authentication, first-run Admin setup, profile, and admin user management APIs."""
from datetime import datetime, timezone
import re

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import (
    AcademicYear,
    Branch,
    College,
    GradingScheme,
    Notification,
    Student,
    User,
)
from app.schemas.schemas import (
    AdminSetupRequest,
    AdminUserCreateRequest,
    AdminUserUpdateRequest,
    GenericMessage,
    LoginRequest,
    PasswordChangeRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)
from app.utils.config import get_settings
from app.utils.security import create_access_token, get_current_user, hash_password, require_admin, verify_password

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _serialize_user(user: User, db: Session) -> UserOut:
    student = db.query(Student).filter(Student.user_id == user.id).first()
    branch_code = None
    if student:
        br = db.query(Branch).filter(Branch.id == student.branch_id).first()
        branch_code = br.code if br else None
    return UserOut(
        id=user.id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        student_id=student.id if student else None,
        enrollment_number=student.enrollment_number if student else None,
        branch_code=branch_code,
        last_login_at=user.last_login_at,
    )


def _parse_ay_label(label: str) -> tuple[str, int, int]:
    s = label.strip()
    m = re.match(r"^(20\d{2})\s*[-/]\s*(\d{2,4})$", s)
    if not m:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Academic year must follow format YYYY-YY (for example, 2025-26).",
        )
    sy = int(m.group(1))
    ey_raw = m.group(2)
    ey = int(ey_raw) if len(ey_raw) == 4 else (sy // 100) * 100 + int(ey_raw)
    if ey <= sy:
        raise HTTPException(status_code=400, detail="Academic year end must be after start year.")
    return f"{sy}-{str(ey)[-2:]}", sy, ey


@router.get("/setup-status")
def setup_status(db: Session = Depends(get_db)):
    """Check whether the deployment still needs its first administrator account."""
    settings = get_settings()
    admin_exists = db.query(User).filter(User.role == "admin").first() is not None
    college_exists = db.query(College).first() is not None
    return {
        "needs_admin_setup": not admin_exists,
        "has_college": college_exists,
        "total_users": db.query(User).count(),
        "database_engine": settings.database_engine,
        "ephemeral_storage_warning": settings.ephemeral_storage_warning,
    }


@router.post("/setup-admin", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def setup_first_admin(payload: AdminSetupRequest, db: Session = Depends(get_db)):
    """One-time onboarding endpoint to create the first real administrator and institution profile.

    Permanently locks itself (HTTP 403) as soon as an admin account exists.
    """
    if db.query(User).filter(User.role == "admin").first():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Initial administrator setup has already been completed. Please sign in instead.",
        )

    username = payload.username.strip().lower()
    email = payload.email.strip().lower()
    if not re.match(r"^[a-z0-9._-]{3,80}$", username):
        raise HTTPException(
            status_code=400,
            detail="Username must be 3-80 characters using letters, numbers, dots, underscores, or hyphens.",
        )
    if db.query(User).filter(or_(func.lower(User.email) == email, func.lower(User.username) == username)).first():
        raise HTTPException(status_code=409, detail="An account with that email or username already exists.")

    ay_label, sy, ey = _parse_ay_label(payload.academic_year_label)

    # Create college profile
    ccode = payload.college_code.strip().upper()
    if not db.query(College).filter(College.code == ccode).first():
        db.add(
            College(
                code=ccode,
                name=payload.college_name.strip(),
                city=payload.college_city.strip() if payload.college_city else None,
                is_authorized=True,
            )
        )

    # Create initial active academic year
    if not db.query(AcademicYear).filter(AcademicYear.label == ay_label).first():
        db.query(AcademicYear).update({AcademicYear.is_active: False})
        db.add(AcademicYear(label=ay_label, start_year=sy, end_year=ey, is_active=True))

    admin = User(
        email=email,
        username=username,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role="admin",
        is_active=True,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(admin)
    db.flush()

    db.add(
        Notification(
            user_id=admin.id,
            title="Institution Workspace Initialized",
            message=f"{payload.college_name.strip()} ({ccode}) is ready. Upload your first CSV/Excel result sheet or add students to populate analytics.",
            severity="success",
        )
    )
    db.commit()
    db.refresh(admin)

    token = create_access_token(subject=admin.username, role=admin.role, user_id=admin.id)
    return TokenResponse(access_token=token, user=_serialize_user(admin, db))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    identifier = payload.username_or_email.strip().lower()
    user = (
        db.query(User)
        .filter(or_(func.lower(User.username) == identifier, func.lower(User.email) == identifier))
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated. Contact your administrator.",
        )
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.username, role=user.role, user_id=user.id)
    return TokenResponse(access_token=token, user=_serialize_user(user, db))


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    """Public student self-registration. Links to existing uploaded student record if enrollment matches."""
    if not db.query(User).filter(User.role == "admin").first():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="System administrator setup must be completed before student registration opens.",
        )

    college = db.query(College).first()
    if not college:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No college profile is configured yet. Please contact the administrator.",
        )

    username = payload.username.strip().lower()
    email = payload.email.strip().lower()
    enr = payload.enrollment_number.strip().upper()

    if not re.match(r"^[a-z0-9._-]{3,80}$", username):
        raise HTTPException(
            status_code=400,
            detail="Username must be 3-80 characters using letters, numbers, dots, underscores, or hyphens.",
        )
    if db.query(User).filter(or_(func.lower(User.email) == email, func.lower(User.username) == username)).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with that email or username already exists.",
        )

    existing_student = db.query(Student).filter(Student.enrollment_number == enr).first()
    if existing_student and existing_student.user_id is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This enrollment number is already registered with an account.",
        )

    user = User(
        email=email,
        username=username,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role="student",
        is_active=True,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    if existing_student:
        existing_student.user_id = user.id
        if not existing_student.email:
            existing_student.email = email
    else:
        branch = (
            db.query(Branch).filter(Branch.code.ilike(payload.branch_code.strip())).first()
            or db.query(Branch).first()
        )
        scheme = (
            db.query(GradingScheme).filter(GradingScheme.is_default.is_(True)).first()
            or db.query(GradingScheme).first()
        )
        if not branch or not scheme:
            raise HTTPException(status_code=400, detail="Branches and grading scheme must be configured first.")
        db.add(
            Student(
                user_id=user.id,
                enrollment_number=enr,
                full_name=user.full_name,
                email=email,
                college_id=college.id,
                branch_id=branch.id,
                grading_scheme_id=scheme.id,
                admission_batch=payload.admission_batch.strip(),
                current_semester=1,
                is_synthetic=False,
            )
        )

    db.add(
        Notification(
            user_id=None,
            title="New Student Account Registered",
            message=f"{user.full_name} ({enr}) created a student portal account.",
            severity="info",
        )
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.username, role=user.role, user_id=user.id)
    return TokenResponse(access_token=token, user=_serialize_user(user, db))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _serialize_user(current_user, db)


@router.put("/profile", response_model=UserOut)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    new_email = payload.email.strip().lower()
    dup = db.query(User).filter(func.lower(User.email) == new_email, User.id != current_user.id).first()
    if dup:
        raise HTTPException(status_code=409, detail="That email address is already in use.")
    current_user.full_name = payload.full_name.strip()
    current_user.email = new_email
    st = db.query(Student).filter(Student.user_id == current_user.id).first()
    if st:
        st.full_name = current_user.full_name
        st.email = new_email
    db.commit()
    db.refresh(current_user)
    return _serialize_user(current_user, db)


@router.post("/change-password", response_model=GenericMessage)
def change_password(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    if payload.new_password == payload.current_password:
        raise HTTPException(status_code=400, detail="New password must be different from your current password.")
    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    return GenericMessage(message="Password updated successfully.")


# ---------------------- Admin User Management ----------------------
@router.get("/users")
def list_users(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [_serialize_user(u, db) for u in users]


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def admin_create_user(
    payload: AdminUserCreateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    email = payload.email.strip().lower()
    username = payload.username.strip().lower()
    if db.query(User).filter(or_(func.lower(User.email) == email, func.lower(User.username) == username)).first():
        raise HTTPException(status_code=409, detail="Email or username already exists.")
    user = User(
        email=email,
        username=username,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    if payload.role == "student" and payload.enrollment_number:
        enr = payload.enrollment_number.strip().upper()
        st = db.query(Student).filter(Student.enrollment_number == enr).first()
        if st and st.user_id is None:
            st.user_id = user.id
    db.commit()
    db.refresh(user)
    return _serialize_user(user, db)


@router.patch("/users/{user_id}", response_model=UserOut)
def admin_update_user(
    user_id: int,
    payload: AdminUserUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.id == admin.id:
        if payload.is_active is False:
            raise HTTPException(status_code=400, detail="You cannot deactivate your own account.")
        if payload.role and payload.role != "admin":
            raise HTTPException(status_code=400, detail="You cannot remove your own admin role.")
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.role is not None:
        user.role = payload.role
    db.commit()
    db.refresh(user)
    return _serialize_user(user, db)


@router.delete("/users/{user_id}")
def admin_delete_user(
    user_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="You cannot delete your own account.")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    db.delete(user)
    db.commit()
    return {"message": f"User '{user.username}' deleted."}
