"""Normalized SQLAlchemy 2.0 ORM models for RGPV Student Result Analysis System."""
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class College(Base):
    __tablename__ = "colleges"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), nullable=False, unique=True)
    name = Column(String(200), nullable=False)
    city = Column(String(100), nullable=True)
    is_authorized = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    students = relationship("Student", back_populates="college")


class Branch(Base):
    __tablename__ = "branches"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), nullable=False, unique=True)
    name = Column(String(150), nullable=False)
    degree = Column(String(50), nullable=False, default="B.Tech")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    students = relationship("Student", back_populates="branch")
    subjects = relationship("Subject", back_populates="branch")


class AcademicYear(Base):
    __tablename__ = "academic_years"

    id = Column(Integer, primary_key=True, index=True)
    label = Column(String(20), nullable=False, unique=True)
    start_year = Column(Integer, nullable=False)
    end_year = Column(Integer, nullable=False)
    is_active = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Semester(Base):
    __tablename__ = "semesters"

    id = Column(Integer, primary_key=True, index=True)
    number = Column(Integer, nullable=False, unique=True)
    name = Column(String(40), nullable=False)

    __table_args__ = (CheckConstraint("number BETWEEN 1 AND 8", name="ck_semester_number"),)


class GradingScheme(Base):
    """Configurable RGPV grading scheme & calculation regulations."""

    __tablename__ = "grading_schemes"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(40), nullable=False, unique=True)
    name = Column(String(120), nullable=False)
    batch_range = Column(String(40), nullable=True)
    description = Column(Text, nullable=True)
    grade_scale_json = Column(JSON, nullable=False)
    pass_min_total_pct = Column(Float, nullable=False, default=35.0)
    pass_min_external_pct = Column(Float, nullable=False, default=31.43)
    sgpa_rounding_decimals = Column(Integer, nullable=False, default=2)
    cgpa_method = Column(String(40), nullable=False, default="credit_weighted")
    include_backlogs_in_sgpa = Column(Boolean, nullable=False, default=True)
    is_default = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    username = Column(String(80), nullable=False, unique=True, index=True)
    full_name = Column(String(150), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, index=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    last_login_at = Column(DateTime(timezone=True), nullable=True)

    student = relationship("Student", back_populates="user", uselist=False)

    __table_args__ = (CheckConstraint("role IN ('admin', 'student')", name="ck_user_role"),)


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), unique=True, nullable=True)
    enrollment_number = Column(String(40), nullable=False, unique=True, index=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(255), nullable=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="RESTRICT"), nullable=False, index=True)
    branch_id = Column(Integer, ForeignKey("branches.id", ondelete="RESTRICT"), nullable=False, index=True)
    grading_scheme_id = Column(Integer, ForeignKey("grading_schemes.id", ondelete="RESTRICT"), nullable=False, index=True)
    admission_batch = Column(String(20), nullable=False)
    current_semester = Column(Integer, nullable=False, default=1)
    is_synthetic = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="student")
    college = relationship("College", back_populates="students")
    branch = relationship("Branch", back_populates="students")
    grading_scheme = relationship("GradingScheme")
    exam_results = relationship("ExaminationResult", back_populates="student", cascade="all, delete-orphan")
    semester_results = relationship("SemesterResult", back_populates="student", cascade="all, delete-orphan")
    backlogs = relationship("BacklogRecord", back_populates="student", cascade="all, delete-orphan")

    __table_args__ = (CheckConstraint("current_semester BETWEEN 1 AND 8", name="ck_student_semester"),)


class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(30), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    branch_id = Column(Integer, ForeignKey("branches.id", ondelete="RESTRICT"), nullable=False)
    semester_id = Column(Integer, ForeignKey("semesters.id", ondelete="RESTRICT"), nullable=False)
    grading_scheme_id = Column(Integer, ForeignKey("grading_schemes.id", ondelete="RESTRICT"), nullable=False)
    subject_type = Column(String(20), nullable=False, default="theory")
    credits = Column(Float, nullable=False, default=3.0)
    max_internal_marks = Column(Float, nullable=False, default=30.0)
    max_external_marks = Column(Float, nullable=False, default=70.0)
    max_total_marks = Column(Float, nullable=False, default=100.0)
    min_pass_marks = Column(Float, nullable=False, default=35.0)
    min_external_pass = Column(Float, nullable=False, default=22.0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    branch = relationship("Branch", back_populates="subjects")
    semester = relationship("Semester")
    grading_scheme = relationship("GradingScheme")

    __table_args__ = (
        UniqueConstraint("code", "branch_id", "grading_scheme_id", name="uq_subject_code_branch_scheme"),
        CheckConstraint("subject_type IN ('theory', 'practical', 'project', 'audit')", name="ck_subject_type"),
        Index("idx_subjects_branch_sem", "branch_id", "semester_id"),
    )


class UploadHistory(Base):
    __tablename__ = "upload_history"

    id = Column(Integer, primary_key=True, index=True)
    uploaded_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    filename = Column(String(255), nullable=False)
    file_format = Column(String(15), nullable=False)
    file_size_bytes = Column(Integer, nullable=False, default=0)
    column_mapping_json = Column(JSON, nullable=True)
    total_rows = Column(Integer, nullable=False, default=0)
    inserted_rows = Column(Integer, nullable=False, default=0)
    updated_rows = Column(Integer, nullable=False, default=0)
    skipped_rows = Column(Integer, nullable=False, default=0)
    error_rows = Column(Integer, nullable=False, default=0)
    status = Column(String(25), nullable=False, default="completed")
    error_report_json = Column(JSON, nullable=True)
    notes = Column(Text, nullable=True)
    is_synthetic = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    uploader = relationship("User")

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'completed', 'completed_with_errors', 'failed')",
            name="ck_upload_status",
        ),
    )


class ExaminationResult(Base):
    __tablename__ = "examination_results"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False)
    academic_year_id = Column(Integer, ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False)
    semester_id = Column(Integer, ForeignKey("semesters.id", ondelete="RESTRICT"), nullable=False)
    grading_scheme_id = Column(Integer, ForeignKey("grading_schemes.id", ondelete="RESTRICT"), nullable=False)
    upload_id = Column(Integer, ForeignKey("upload_history.id", ondelete="SET NULL"), nullable=True)

    exam_type = Column(String(20), nullable=False, default="regular")
    attempt_number = Column(Integer, nullable=False, default=1)
    internal_marks = Column(Float, nullable=False, default=0.0)
    external_marks = Column(Float, nullable=False, default=0.0)
    total_marks = Column(Float, nullable=False, default=0.0)
    max_marks = Column(Float, nullable=False, default=100.0)
    percentage = Column(Float, nullable=False, default=0.0)
    grade = Column(String(10), nullable=False)
    grade_point = Column(Float, nullable=False, default=0.0)
    credits = Column(Float, nullable=False, default=0.0)
    result_status = Column(String(20), nullable=False)
    is_latest_effective = Column(Boolean, nullable=False, default=True, index=True)
    is_synthetic = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    student = relationship("Student", back_populates="exam_results")
    subject = relationship("Subject")
    academic_year = relationship("AcademicYear")
    semester = relationship("Semester")
    grading_scheme = relationship("GradingScheme")

    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "subject_id",
            "academic_year_id",
            "semester_id",
            "exam_type",
            "attempt_number",
            name="uq_exam_result_record",
        ),
        CheckConstraint("exam_type IN ('regular', 'supplementary', 'revaluation')", name="ck_exam_type"),
        CheckConstraint("result_status IN ('PASS', 'FAIL', 'ABSENT', 'GRACE')", name="ck_result_status"),
        Index("idx_exam_results_student_sem", "student_id", "semester_id"),
        Index("idx_exam_results_year_sem", "academic_year_id", "semester_id"),
        Index("idx_exam_results_status", "result_status"),
    )


class SemesterResult(Base):
    __tablename__ = "semester_results"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    academic_year_id = Column(Integer, ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False, index=True)
    semester_id = Column(Integer, ForeignKey("semesters.id", ondelete="RESTRICT"), nullable=False, index=True)
    grading_scheme_id = Column(Integer, ForeignKey("grading_schemes.id", ondelete="RESTRICT"), nullable=False)

    total_subjects = Column(Integer, nullable=False, default=0)
    passed_subjects = Column(Integer, nullable=False, default=0)
    failed_subjects = Column(Integer, nullable=False, default=0)
    total_credits = Column(Float, nullable=False, default=0.0)
    earned_credits = Column(Float, nullable=False, default=0.0)
    total_marks_obtained = Column(Float, nullable=False, default=0.0)
    total_max_marks = Column(Float, nullable=False, default=0.0)
    marks_percentage = Column(Float, nullable=False, default=0.0)
    sgpa = Column(Float, nullable=False, default=0.0)
    cgpa = Column(Float, nullable=False, default=0.0)
    active_backlogs = Column(Integer, nullable=False, default=0)
    overall_status = Column(String(25), nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    student = relationship("Student", back_populates="semester_results")
    academic_year = relationship("AcademicYear")
    semester = relationship("Semester")
    grading_scheme = relationship("GradingScheme")

    __table_args__ = (
        UniqueConstraint("student_id", "semester_id", name="uq_semester_result"),
        CheckConstraint(
            "overall_status IN ('PASS', 'PASS_WITH_GRACE', 'ATKT', 'FAIL')",
            name="ck_semester_overall_status",
        ),
    )


class BacklogRecord(Base):
    """Tracks one unique backlog lifecycle per (student, subject) to prevent duplicates."""

    __tablename__ = "backlog_records"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True)
    semester_id = Column(Integer, ForeignKey("semesters.id", ondelete="RESTRICT"), nullable=False, index=True)
    origin_academic_year_id = Column(Integer, ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False)
    origin_result_id = Column(Integer, ForeignKey("examination_results.id", ondelete="SET NULL"), nullable=True)
    cleared_result_id = Column(Integer, ForeignKey("examination_results.id", ondelete="SET NULL"), nullable=True)
    cleared_academic_year_id = Column(Integer, ForeignKey("academic_years.id", ondelete="SET NULL"), nullable=True)
    attempts_count = Column(Integer, nullable=False, default=1)
    status = Column(String(20), nullable=False, default="PENDING", index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    cleared_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    student = relationship("Student", back_populates="backlogs")
    subject = relationship("Subject")
    semester = relationship("Semester")
    origin_academic_year = relationship("AcademicYear", foreign_keys=[origin_academic_year_id])
    cleared_academic_year = relationship("AcademicYear", foreign_keys=[cleared_academic_year_id])

    __table_args__ = (
        UniqueConstraint("student_id", "subject_id", name="uq_backlog_student_subject"),
        CheckConstraint("status IN ('PENDING', 'CLEARED')", name="ck_backlog_status"),
    )


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    title = Column(String(160), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(20), nullable=False, default="info")
    is_read = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        CheckConstraint("severity IN ('info', 'success', 'warning', 'error')", name="ck_notification_severity"),
    )
