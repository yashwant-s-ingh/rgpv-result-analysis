"""Database schema initialization and minimal universal reference metadata.

No fake users, students, colleges, marks, results, backlogs, or upload records
are ever created automatically. Only universal structural reference tables
(Semesters 1-8, standard B.Tech branch codes, and editable RGPV grading scheme
templates) are ensured so a fresh production deployment works immediately.
"""
from sqlalchemy.orm import Session

from app.database.session import Base, engine
from app.models.entities import Branch, GradingScheme, Semester
from app.services.calculation_service import DEFAULT_RGPV_CBCS_SCALE, DEFAULT_RGPV_GRACE_SCALE


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def bootstrap_reference_data(db: Session) -> None:
    """Idempotently populate universal RGPV structural reference metadata only."""
    # Semesters 1..8
    existing_sems = {s.number for s in db.query(Semester).all()}
    for i in range(1, 9):
        if i not in existing_sems:
            db.add(Semester(number=i, name=f"Semester {i}"))

    # Standard B.Tech branch catalog (admins can add, rename, or remove freely)
    if db.query(Branch).count() == 0:
        db.add_all([
            Branch(code="CS", name="Computer Science & Engineering", degree="B.Tech"),
            Branch(code="IT", name="Information Technology", degree="B.Tech"),
            Branch(code="EC", name="Electronics & Communication", degree="B.Tech"),
            Branch(code="ME", name="Mechanical Engineering", degree="B.Tech"),
            Branch(code="CE", name="Civil Engineering", degree="B.Tech"),
        ])

    # Default configurable grading scheme templates (editable in Settings)
    if db.query(GradingScheme).count() == 0:
        db.add_all([
            GradingScheme(
                code="RGPV-CBCS",
                name="RGPV CBCS 10-Point Scheme",
                batch_range="2020-2024",
                description="Configurable 10-point grading scheme. Verify grade boundaries and passing marks against your institution's official RGPV ordinance.",
                grade_scale_json=DEFAULT_RGPV_CBCS_SCALE,
                pass_min_total_pct=35.0,
                pass_min_external_pct=31.43,
                sgpa_rounding_decimals=2,
                cgpa_method="credit_weighted",
                include_backlogs_in_sgpa=True,
                is_default=True,
            ),
            GradingScheme(
                code="RGPV-CBGS",
                name="RGPV CBGS Grading Scheme",
                batch_range="2023-2027",
                description="Alternate configurable grading scheme so batches under different ordinances are never mixed in rankings.",
                grade_scale_json=DEFAULT_RGPV_GRACE_SCALE,
                pass_min_total_pct=35.0,
                pass_min_external_pct=31.43,
                sgpa_rounding_decimals=2,
                cgpa_method="credit_weighted",
                include_backlogs_in_sgpa=True,
                is_default=False,
            ),
        ])

    db.commit()
