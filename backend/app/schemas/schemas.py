"""Pydantic v2 request/response schemas."""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class LoginRequest(BaseModel):
    username_or_email: str = Field(..., min_length=2, max_length=255)
    password: str = Field(..., min_length=4, max_length=128)


class RegisterRequest(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=80)
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=6, max_length=128)
    enrollment_number: str = Field(..., min_length=4, max_length=40)
    branch_code: str = Field(default="CS", min_length=2, max_length=20)
    admission_batch: str = Field(default="2024-28", min_length=4, max_length=20)


class AdminSetupRequest(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=80)
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    college_code: str = Field(..., min_length=2, max_length=20)
    college_name: str = Field(..., min_length=3, max_length=200)
    college_city: Optional[str] = None
    academic_year_label: str = Field(default="2025-26", min_length=4, max_length=20)


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr


class AdminUserCreateRequest(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=80)
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    role: str = Field(default="admin", pattern="^(admin|student)$")
    enrollment_number: Optional[str] = None
    branch_code: Optional[str] = None


class AdminUserUpdateRequest(BaseModel):
    is_active: Optional[bool] = None
    role: Optional[str] = Field(default=None, pattern="^(admin|student)$")


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=4)
    new_password: str = Field(..., min_length=6, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    username: str
    full_name: str
    role: str
    is_active: bool
    student_id: Optional[int] = None
    enrollment_number: Optional[str] = None
    branch_code: Optional[str] = None
    last_login_at: Optional[datetime] = None


class CollegeCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=20)
    name: str = Field(..., min_length=2, max_length=200)
    city: Optional[str] = None
    is_authorized: bool = True


class BranchCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=20)
    name: str = Field(..., min_length=2, max_length=150)
    degree: str = "B.Tech"


class AcademicYearCreate(BaseModel):
    label: str = Field(..., min_length=4, max_length=20)
    start_year: int = Field(..., ge=2000, le=2100)
    end_year: int = Field(..., ge=2000, le=2100)
    is_active: bool = False


class GradeScaleItem(BaseModel):
    grade: str
    min_pct: float
    max_pct: float
    points: float
    is_pass: bool = True


class GradingSchemeCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=40)
    name: str = Field(..., min_length=2, max_length=120)
    batch_range: Optional[str] = None
    description: Optional[str] = None
    grade_scale_json: List[GradeScaleItem]
    pass_min_total_pct: float = Field(default=35.0, ge=0, le=100)
    pass_min_external_pct: float = Field(default=31.43, ge=0, le=100)
    sgpa_rounding_decimals: int = Field(default=2, ge=1, le=4)
    cgpa_method: str = Field(default="credit_weighted", pattern="^(credit_weighted|sgpa_average)$")
    include_backlogs_in_sgpa: bool = True
    is_default: bool = False


class GradingSchemeUpdate(BaseModel):
    name: Optional[str] = None
    batch_range: Optional[str] = None
    description: Optional[str] = None
    grade_scale_json: Optional[List[GradeScaleItem]] = None
    pass_min_total_pct: Optional[float] = Field(default=None, ge=0, le=100)
    pass_min_external_pct: Optional[float] = Field(default=None, ge=0, le=100)
    sgpa_rounding_decimals: Optional[int] = Field(default=None, ge=1, le=4)
    cgpa_method: Optional[str] = Field(default=None, pattern="^(credit_weighted|sgpa_average)$")
    include_backlogs_in_sgpa: Optional[bool] = None
    is_default: Optional[bool] = None


class SubjectCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=30)
    name: str = Field(..., min_length=2, max_length=200)
    branch_id: int
    semester_id: int
    grading_scheme_id: int
    subject_type: str = Field(default="theory", pattern="^(theory|practical|project|audit)$")
    credits: float = Field(default=3.0, ge=0, le=20)
    max_internal_marks: float = Field(default=30.0, ge=0, le=200)
    max_external_marks: float = Field(default=70.0, ge=0, le=200)
    max_total_marks: float = Field(default=100.0, gt=0, le=400)
    min_pass_marks: float = Field(default=35.0, ge=0, le=400)
    min_external_pass: float = Field(default=22.0, ge=0, le=200)


class StudentCreate(BaseModel):
    enrollment_number: str = Field(..., min_length=4, max_length=40)
    full_name: str = Field(..., min_length=2, max_length=150)
    email: Optional[str] = None
    college_id: Optional[int] = None
    branch_id: int
    grading_scheme_id: Optional[int] = None
    admission_batch: str = "2022-26"
    current_semester: int = Field(default=1, ge=1, le=8)
    create_login: bool = False
    password: Optional[str] = None


class StudentUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    email: Optional[str] = None
    college_id: Optional[int] = None
    branch_id: Optional[int] = None
    grading_scheme_id: Optional[int] = None
    admission_batch: Optional[str] = None
    current_semester: Optional[int] = Field(default=None, ge=1, le=8)


class ManualResultCreate(BaseModel):
    student_id: int
    subject_id: int
    academic_year_id: int
    semester_id: int
    exam_type: str = Field(default="regular", pattern="^(regular|supplementary|revaluation)$")
    attempt_number: int = Field(default=1, ge=1)
    internal_marks: float = Field(..., ge=0)
    external_marks: float = Field(..., ge=0)
    max_marks: Optional[float] = None
    grade_override: Optional[str] = None
    status_override: Optional[str] = Field(default=None, pattern="^(PASS|FAIL|ABSENT|GRACE)$")


class UploadConfirmRequest(BaseModel):
    filename: str
    column_mapping: Dict[str, str]
    notes: Optional[str] = None
    update_existing: bool = True


class MLTrainRequest(BaseModel):
    algorithm: str = Field(default="random_forest", pattern="^(random_forest|logistic_regression|decision_tree)$")
    branch_id: Optional[int] = None
    grading_scheme_id: Optional[int] = None
    target_backlog_threshold: int = Field(default=1, ge=1)
    test_size: float = Field(default=0.25, ge=0.15, le=0.4)


class GenericMessage(BaseModel):
    message: str
    details: Optional[Dict[str, Any]] = None


TokenResponse.model_rebuild()
