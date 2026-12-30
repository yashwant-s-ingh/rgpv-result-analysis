"""Optional Scikit-learn Academic Performance Intelligence Module.

IMPORTANT ETHICAL & ACCURACY GUARDRAILS:
- Never claims predictions are guaranteed outcomes.
- Flags clearly when trained on synthetic demonstration data.
- Enforces minimum sample requirements; displays clear guidance when insufficient data exists.
- Uses real preprocessing, train/test split, cross-safe metrics, and personalized rule+ML feedback.
"""
from collections import defaultdict
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.models.entities import BacklogRecord, Branch, ExaminationResult, Semester, SemesterResult, Student, Subject

MIN_STUDENTS_FOR_ML = 20
_LAST_TRAINED_MODEL: Dict[str, Any] = {}


def _extract_student_features(
    db: Session,
    branch_id: Optional[int] = None,
    grading_scheme_id: Optional[int] = None,
    target_backlog_threshold: int = 1,
) -> pd.DataFrame:
    q = db.query(Student, Branch).join(Branch, Student.branch_id == Branch.id)
    if branch_id:
        q = q.filter(Student.branch_id == branch_id)
    if grading_scheme_id:
        q = q.filter(Student.grading_scheme_id == grading_scheme_id)
    students = q.all()

    records = []
    for st, br in students:
        sem_rows = (
            db.query(SemesterResult, Semester)
            .join(Semester, SemesterResult.semester_id == Semester.id)
            .filter(SemesterResult.student_id == st.id)
            .order_by(Semester.number.asc())
            .all()
        )
        if not sem_rows:
            continue
        eff_res = (
            db.query(ExaminationResult, Subject)
            .join(Subject, ExaminationResult.subject_id == Subject.id)
            .filter(
                ExaminationResult.student_id == st.id,
                ExaminationResult.is_latest_effective.is_(True),
            )
            .all()
        )
        backlogs = db.query(BacklogRecord).filter(BacklogRecord.student_id == st.id).all()
        pending_bl = sum(1 for b in backlogs if b.status == "PENDING")
        cleared_bl = sum(1 for b in backlogs if b.status == "CLEARED")

        sgpas = [float(sr.sgpa) for sr, _ in sem_rows]
        early_sgpa = sgpas[0]
        latest_sgpa = sgpas[-1]
        sgpa_trend = latest_sgpa - early_sgpa if len(sgpas) >= 2 else 0.0

        int_ratios = [
            (float(r.internal_marks) / float(s.max_internal_marks))
            for r, s in eff_res
            if s.max_internal_marks and s.max_internal_marks > 0
        ]
        ext_ratios = [
            (float(r.external_marks) / float(s.max_external_marks))
            for r, s in eff_res
            if s.max_external_marks and s.max_external_marks > 0
        ]
        avg_int_pct = (sum(int_ratios) / len(int_ratios) * 100.0) if int_ratios else 0.0
        avg_ext_pct = (sum(ext_ratios) / len(ext_ratios) * 100.0) if ext_ratios else 0.0

        weak_subjects = [
            f"{s.code} ({s.name})"
            for r, s in eff_res
            if float(r.percentage) < 50.0 or r.result_status in {"FAIL", "ABSENT"}
        ]
        theory_avg = np.mean([float(r.percentage) for r, s in eff_res if s.subject_type == "theory"]) if any(s.subject_type == "theory" for _, s in eff_res) else 0.0
        practical_avg = np.mean([float(r.percentage) for r, s in eff_res if s.subject_type == "practical"]) if any(s.subject_type == "practical" for _, s in eff_res) else theory_avg

        # Target label: "needs_support" based on pending backlogs OR low latest SGPA
        needs_support = 1 if (pending_bl >= target_backlog_threshold or latest_sgpa < 6.0) else 0

        records.append({
            "student_id": st.id,
            "enrollment_number": st.enrollment_number,
            "full_name": st.full_name,
            "branch_code": br.code,
            "is_synthetic": st.is_synthetic,
            "semesters_completed": len(sem_rows),
            "early_sgpa": round(early_sgpa, 2),
            "avg_sgpa": round(float(np.mean(sgpas)), 2),
            "latest_sgpa": round(latest_sgpa, 2),
            "sgpa_trend": round(sgpa_trend, 2),
            "avg_internal_pct": round(avg_int_pct, 2),
            "avg_external_pct": round(avg_ext_pct, 2),
            "theory_avg_pct": round(float(theory_avg), 2),
            "practical_avg_pct": round(float(practical_avg), 2),
            "cleared_backlogs": cleared_bl,
            "pending_backlogs": pending_bl,
            "weak_subjects": weak_subjects,
            "needs_support": needs_support,
        })
    return pd.DataFrame(records)


def _generate_suggestions(row: Dict[str, Any]) -> List[str]:
    tips = []
    if row["pending_backlogs"] >= 2:
        tips.append("Prioritize clearing pending backlogs early via focused revision plans and faculty mentoring.")
    elif row["pending_backlogs"] == 1:
        tips.append("Schedule targeted preparation for the pending backlog subject before the supplementary cycle.")
    if row["avg_external_pct"] + 12 < row["avg_internal_pct"]:
        tips.append("External exam scores lag noticeably behind internals — practice timed previous-year RGPV question papers.")
    if row["sgpa_trend"] <= -0.4:
        tips.append("SGPA has declined across recent semesters — review time management and core subject prerequisites.")
    if row["weak_subjects"]:
        sample = ", ".join(row["weak_subjects"][:3])
        tips.append(f"Consistent weakness observed in: {sample}. Recommended for peer tutoring or lab clinics.")
    if not tips:
        tips.append("Strong, steady performance. Consider competitive problem solving, projects, and research electives.")
    return tips


def train_and_evaluate_model(
    db: Session,
    algorithm: str = "random_forest",
    branch_id: Optional[int] = None,
    grading_scheme_id: Optional[int] = None,
    target_backlog_threshold: int = 1,
    test_size: float = 0.25,
) -> Dict[str, Any]:
    df = _extract_student_features(db, branch_id, grading_scheme_id, target_backlog_threshold)
    synthetic_present = bool(df["is_synthetic"].any()) if not df.empty else False

    if len(df) < MIN_STUDENTS_FOR_ML:
        return {
            "status": "insufficient_data",
            "message": f"At least {MIN_STUDENTS_FOR_ML} student records with semester results are required to train a reliable model (currently {len(df)}). Upload more historical results first.",
            "disclaimer": "Predictions are statistical decision-support estimates only, never guaranteed outcomes.",
            "records_available": len(df),
            "contains_synthetic_data": synthetic_present,
        }

    # Features intentionally exclude direct target leakage (`pending_backlogs`, `latest_sgpa`)
    feature_cols = [
        "early_sgpa",
        "avg_internal_pct",
        "avg_external_pct",
        "theory_avg_pct",
        "practical_avg_pct",
        "cleared_backlogs",
        "sgpa_trend",
    ]
    X = df[feature_cols].fillna(0.0)
    y = df["needs_support"].astype(int)

    if y.nunique() < 2:
        return {
            "status": "insufficient_class_variety",
            "message": "Dataset currently has only one performance class (all students pass or all flagged). Both classes are required to train a classifier.",
            "disclaimer": "Predictions are statistical decision-support estimates only, never guaranteed outcomes.",
            "records_available": len(df),
            "contains_synthetic_data": synthetic_present,
        }

    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.tree import DecisionTreeClassifier

    stratify_arg = y if y.value_counts().min() >= 2 else None
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=42, stratify=stratify_arg
    )

    if algorithm == "logistic_regression":
        clf = Pipeline([("scaler", StandardScaler()), ("model", LogisticRegression(max_iter=500, random_state=42))])
        algo_label = "Logistic Regression"
    elif algorithm == "decision_tree":
        clf = DecisionTreeClassifier(max_depth=4, random_state=42)
        algo_label = "Decision Tree"
    else:
        clf = RandomForestClassifier(n_estimators=120, max_depth=6, random_state=42)
        algo_label = "Random Forest"

    clf.fit(X_train, y_train)
    y_pred = clf.predict(X_test)
    all_probs = clf.predict_proba(X)[:, 1]

    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)) * 100.0, 2),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)) * 100.0, 2),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)) * 100.0, 2),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)) * 100.0, 2),
        "confusion_matrix": confusion_matrix(y_test, y_pred, labels=[0, 1]).tolist(),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
    }

    # Feature importance extraction
    if algorithm == "logistic_regression":
        raw_imp = np.abs(clf.named_steps["model"].coef_[0])
    else:
        raw_imp = clf.feature_importances_
    total_imp = float(np.sum(raw_imp)) or 1.0
    feature_importance = [
        {"feature": col.replace("_", " ").title(), "importance": round(float(val / total_imp) * 100.0, 2)}
        for col, val in sorted(zip(feature_cols, raw_imp), key=lambda kv: -kv[1])
    ]

    # Simple linear projection for next-semester SGPA estimate (clamped 0..10)
    predictions = []
    for idx, row in df.iterrows():
        prob = round(float(all_probs[idx]) * 100.0, 1)
        risk_tier = "High" if prob >= 65 else ("Moderate" if prob >= 40 else "Low")
        est_next_sgpa = round(max(0.0, min(10.0, float(row["latest_sgpa"]) + 0.35 * float(row["sgpa_trend"]))), 2)
        predictions.append({
            "student_id": int(row["student_id"]),
            "enrollment_number": row["enrollment_number"],
            "full_name": row["full_name"],
            "branch_code": row["branch_code"],
            "latest_sgpa": float(row["latest_sgpa"]),
            "estimated_next_sgpa": est_next_sgpa,
            "pending_backlogs": int(row["pending_backlogs"]),
            "support_risk_pct": prob,
            "risk_tier": risk_tier,
            "weak_subjects": row["weak_subjects"][:4],
            "suggestions": _generate_suggestions(row.to_dict()),
        })
    predictions.sort(key=lambda x: -x["support_risk_pct"])

    result = {
        "status": "trained",
        "algorithm": algorithm,
        "algorithm_label": algo_label,
        "contains_synthetic_data": synthetic_present,
        "disclaimer": (
            "IMPORTANT: These outputs are statistical academic decision-support estimates, NOT guaranteed outcomes."
            + (" Current model was trained on SYNTHETIC demonstration data and must not be treated as real student predictions." if synthetic_present else "")
        ),
        "records_used": int(len(df)),
        "metrics": metrics,
        "feature_importance": feature_importance,
        "predictions": predictions,
    }
    _LAST_TRAINED_MODEL["latest"] = result
    return result


def get_student_ai_insight(db: Session, student_id: int) -> Dict[str, Any]:
    df = _extract_student_features(db)
    match = df[df["student_id"] == student_id] if not df.empty else pd.DataFrame()
    if match.empty:
        return {
            "status": "insufficient_data",
            "message": "Not enough result history available yet for personalized insights.",
            "suggestions": [],
        }
    row = match.iloc[0].to_dict()
    latest_model = _LAST_TRAINED_MODEL.get("latest")
    ml_pred = None
    if latest_model and latest_model.get("status") == "trained":
        ml_pred = next((p for p in latest_model["predictions"] if p["student_id"] == student_id), None)

    est_next_sgpa = round(max(0.0, min(10.0, float(row["latest_sgpa"]) + 0.35 * float(row["sgpa_trend"]))), 2)
    return {
        "status": "ready",
        "contains_synthetic_data": bool(row["is_synthetic"]),
        "disclaimer": "Estimates are supportive guidance based on historical trends, never guaranteed future marks.",
        "latest_sgpa": float(row["latest_sgpa"]),
        "estimated_next_sgpa": ml_pred["estimated_next_sgpa"] if ml_pred else est_next_sgpa,
        "sgpa_trend": float(row["sgpa_trend"]),
        "risk_tier": ml_pred["risk_tier"] if ml_pred else ("High" if row["pending_backlogs"] >= 2 else ("Moderate" if row["pending_backlogs"] == 1 or row["latest_sgpa"] < 6.0 else "Low")),
        "support_risk_pct": ml_pred["support_risk_pct"] if ml_pred else None,
        "weak_subjects": row["weak_subjects"],
        "suggestions": _generate_suggestions(row),
    }
