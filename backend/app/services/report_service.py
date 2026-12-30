"""Downloadable PDF (ReportLab + Matplotlib charts) & Excel (OpenPyXL) report generator."""
import io
from datetime import datetime
from typing import Any, Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.analytics.queries import (
    get_backlog_analytics,
    get_dashboard_analytics,
    get_semester_comparison,
    get_subject_analytics,
)
from app.models.entities import (
    AcademicYear,
    BacklogRecord,
    Branch,
    ExaminationResult,
    Semester,
    SemesterResult,
    Student,
    Subject,
)

NAVY = colors.HexColor("#0F1F4B")
INDIGO = colors.HexColor("#4F46E5")
LIGHT_BG = colors.HexColor("#F1F5F9")
GREEN = colors.HexColor("#10B981")
RED = colors.HexColor("#EF4444")
ORANGE = colors.HexColor("#F59E0B")


def _pdf_header_styles():
    styles = getSampleStyleSheet()
    title = ParagraphStyle("AppTitle", parent=styles["Heading1"], fontSize=18, textColor=NAVY, spaceAfter=4)
    subtitle = ParagraphStyle("SubTitle", parent=styles["Heading2"], fontSize=12, textColor=INDIGO, spaceAfter=6)
    body = ParagraphStyle("BodyText2", parent=styles["Normal"], fontSize=9.5, textColor=colors.HexColor("#334155"), leading=13)
    meta = ParagraphStyle("Meta", parent=styles["Normal"], fontSize=8.5, textColor=colors.HexColor("#64748B"), spaceAfter=10)
    return title, subtitle, body, meta


def _make_table(headers: List[str], rows: List[List[Any]], col_widths=None) -> Table:
    data = [headers] + rows
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.5),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 7),
        ("TOPPADDING", (0, 0), (-1, 0), 7),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 1), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 5),
    ]))
    return tbl


def _render_bar_chart(labels: List[str], values: List[float], title: str, ylabel: str, color: str = "#4F46E5") -> io.BytesIO:
    fig, ax = plt.subplots(figsize=(6.8, 2.7))
    bars = ax.bar(labels, values, color=color, width=0.55, edgecolor="none")
    ax.set_title(title, fontsize=10, fontweight="bold", color="#0F1F4B", pad=8)
    ax.set_ylabel(ylabel, fontsize=8, color="#475569")
    ax.tick_params(axis="x", labelsize=7.5, rotation=20 if len(labels) > 5 else 0)
    ax.tick_params(axis="y", labelsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    for bar in bars:
        h = bar.get_height()
        ax.annotate(f"{h:.1f}", xy=(bar.get_x() + bar.get_width() / 2, h), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=7)
    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=140)
    plt.close(fig)
    buf.seek(0)
    return buf


def _render_line_chart(labels: List[str], values: List[float], title: str, ylabel: str, color: str = "#4F46E5") -> io.BytesIO:
    fig, ax = plt.subplots(figsize=(6.8, 2.6))
    ax.plot(labels, values, marker="o", color=color, linewidth=2.2, markersize=6)
    ax.set_title(title, fontsize=10, fontweight="bold", color="#0F1F4B", pad=8)
    ax.set_ylabel(ylabel, fontsize=8, color="#475569")
    ax.set_ylim(0, 10.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    for x, y in zip(labels, values):
        ax.annotate(f"{y:.2f}", (x, y), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=7.5, color="#0F1F4B")
    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=140)
    plt.close(fig)
    buf.seek(0)
    return buf


def _build_excel_bytes(title: str, metadata_rows: List[List[str]], headers: List[str], data_rows: List[List[Any]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Report"
    ws.append(["RGPV Student Result Analysis System"])
    ws["A1"].font = Font(size=14, bold=True, color="0F1F4B")
    ws.append([title])
    ws["A2"].font = Font(size=11, bold=True, color="4F46E5")
    ws.append([f"Generated on: {datetime.now().strftime('%d %b %Y, %I:%M %p')}"])
    for mr in metadata_rows:
        ws.append(mr)
    ws.append([])
    header_row_idx = ws.max_row + 1
    ws.append(headers)
    fill = PatternFill(start_color="0F1F4B", end_color="0F1F4B", fill_type="solid")
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=header_row_idx, column=col_idx)
        cell.font = Font(color="FFFFFF", bold=True)
        cell.fill = fill
        cell.alignment = Alignment(horizontal="center")
    for row in data_rows:
        ws.append(row)
    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(40, max(12, max_len + 3))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def generate_student_report(db: Session, student_id: int, file_format: str = "pdf") -> tuple[bytes, str, str]:
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise ValueError("Student not found")
    branch = db.query(Branch).filter(Branch.id == student.branch_id).first()
    sem_results = (
        db.query(SemesterResult, Semester, AcademicYear)
        .join(Semester, SemesterResult.semester_id == Semester.id)
        .join(AcademicYear, SemesterResult.academic_year_id == AcademicYear.id)
        .filter(SemesterResult.student_id == student_id)
        .order_by(Semester.number.asc())
        .all()
    )
    eff_results = (
        db.query(ExaminationResult, Subject, Semester)
        .join(Subject, ExaminationResult.subject_id == Subject.id)
        .join(Semester, ExaminationResult.semester_id == Semester.id)
        .filter(ExaminationResult.student_id == student_id, ExaminationResult.is_latest_effective.is_(True))
        .order_by(Semester.number.asc(), Subject.code.asc())
        .all()
    )
    backlogs = db.query(BacklogRecord).filter(BacklogRecord.student_id == student_id).all()
    pending_bl = sum(1 for b in backlogs if b.status == "PENDING")

    headers = ["Sem", "Subject Code", "Subject Name", "Cr", "Internal", "External", "Total", "Max", "Grade", "Status"]
    rows = [
        [
            f"Sem {sem.number}", subj.code, subj.name[:34], r.credits,
            r.internal_marks, r.external_marks, r.total_marks, r.max_marks, r.grade, r.result_status
        ]
        for r, subj, sem in eff_results
    ]
    latest_cgpa = sem_results[-1][0].cgpa if sem_results else 0.0
    latest_ay = sem_results[-1][2].label if sem_results else "N/A"
    latest_sem = f"Sem {sem_results[-1][1].number}" if sem_results else "N/A"

    if file_format == "xlsx":
        content = _build_excel_bytes(
            f"Individual Student Result Report — {student.enrollment_number}",
            [
                ["Student Name", student.full_name, "Branch", branch.name if branch else ""],
                ["Enrollment No", student.enrollment_number, "CGPA", latest_cgpa],
                ["Academic Year", latest_ay, "Active Backlogs", pending_bl],
            ],
            headers,
            rows,
        )
        return content, f"student_report_{student.enrollment_number}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    title_s, sub_s, body_s, meta_s = _pdf_header_styles()
    story = [
        Paragraph("RGPV Student Result Analysis System", title_s),
        Paragraph("Individual Student Result Report", sub_s),
        Paragraph(
            f"Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')} &nbsp;|&nbsp; Academic Year: {latest_ay} &nbsp;|&nbsp; Latest Semester: {latest_sem}",
            meta_s,
        ),
        _make_table(
            ["Student Name", "Enrollment No", "Branch", "Batch", "CGPA", "Pending Backlogs"],
            [[student.full_name, student.enrollment_number, branch.code if branch else "", student.admission_batch, f"{latest_cgpa:.2f}", pending_bl]],
        ),
        Spacer(1, 12),
    ]
    if sem_results:
        labels = [f"Sem {sem.number}" for _, sem, _ in sem_results]
        vals = [float(sr.sgpa) for sr, _, _ in sem_results]
        story.append(Image(_render_line_chart(labels, vals, "SGPA Progression Across Semesters", "SGPA"), width=6.6 * inch, height=2.5 * inch))
        story.append(Spacer(1, 8))
        story.append(Paragraph("Semester Summary", sub_s))
        sem_rows = [
            [f"Sem {sem.number}", ay.label, sr.total_subjects, sr.passed_subjects, f"{sr.marks_percentage:.1f}%", f"{sr.sgpa:.2f}", f"{sr.cgpa:.2f}", sr.overall_status]
            for sr, sem, ay in sem_results
        ]
        story.append(_make_table(["Semester", "Year", "Subjects", "Passed", "Marks %", "SGPA", "CGPA", "Status"], sem_rows))
        story.append(Spacer(1, 10))
    story.append(Paragraph("Subject-wise Effective Results", sub_s))
    story.append(_make_table(headers, rows or [["-", "-", "No results available", "-", "-", "-", "-", "-", "-", "-"]]))
    story.append(Spacer(1, 10))
    if student.is_synthetic:
        story.append(Paragraph("<i>Note: This report contains clearly labelled SYNTHETIC sample data generated for testing and demonstration only.</i>", body_s))
    doc.build(story)
    return buf.getvalue(), f"student_report_{student.enrollment_number}.pdf", "application/pdf"


def generate_semester_report(db: Session, semester_num: int, academic_year_id: Optional[int] = None, branch_id: Optional[int] = None, file_format: str = "pdf") -> tuple[bytes, str, str]:
    sem = db.query(Semester).filter(Semester.number == semester_num).first()
    if not sem:
        raise ValueError("Semester not found")
    q = db.query(SemesterResult, Student, Branch, AcademicYear).join(
        Student, SemesterResult.student_id == Student.id
    ).join(
        Branch, Student.branch_id == Branch.id
    ).join(
        AcademicYear, SemesterResult.academic_year_id == AcademicYear.id
    ).filter(SemesterResult.semester_id == sem.id)
    if academic_year_id:
        q = q.filter(SemesterResult.academic_year_id == academic_year_id)
    if branch_id:
        q = q.filter(Student.branch_id == branch_id)
    items = q.order_by(SemesterResult.sgpa.desc()).all()

    headers = ["Enrollment No", "Student Name", "Branch", "Year", "Marks %", "SGPA", "CGPA", "Backlogs", "Status"]
    rows = [
        [st.enrollment_number, st.full_name, br.code, ay.label, f"{sr.marks_percentage:.1f}%", f"{sr.sgpa:.2f}", f"{sr.cgpa:.2f}", sr.active_backlogs, sr.overall_status]
        for sr, st, br, ay in items
    ]
    if file_format == "xlsx":
        return _build_excel_bytes(f"Semester {semester_num} Performance Report", [], headers, rows), f"semester_{semester_num}_report.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    title_s, sub_s, body_s, meta_s = _pdf_header_styles()
    avg_sgpa = round(sum(float(x[0].sgpa) for x in items) / len(items), 2) if items else 0.0
    pass_cnt = sum(1 for x in items if x[0].overall_status in {"PASS", "PASS_WITH_GRACE"})
    pass_pct = round((pass_cnt / len(items)) * 100.0, 2) if items else 0.0
    story = [
        Paragraph("RGPV Student Result Analysis System", title_s),
        Paragraph(f"Semester {semester_num} Performance Report", sub_s),
        Paragraph(f"Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')} | Students: {len(items)} | Avg SGPA: {avg_sgpa:.2f} | Clear Pass Rate: {pass_pct:.1f}%", meta_s),
        _make_table(headers, rows or [["-", "No records found", "-", "-", "-", "-", "-", "-", "-"]]),
    ]
    doc.build(story)
    return buf.getvalue(), f"semester_{semester_num}_report.pdf", "application/pdf"


def generate_branch_report(db: Session, branch_id: int, academic_year_id: Optional[int] = None, semester_id: Optional[int] = None, file_format: str = "pdf") -> tuple[bytes, str, str]:
    branch = db.query(Branch).filter(Branch.id == branch_id).first()
    if not branch:
        raise ValueError("Branch not found")
    dash = get_dashboard_analytics(db, academic_year_id=academic_year_id, semester_id=semester_id, branch_id=branch_id)
    subj_data = get_subject_analytics(db, academic_year_id=academic_year_id, semester_id=semester_id, branch_id=branch_id)
    headers = ["Subject Code", "Subject Name", "Sem", "Students", "Passed", "Failed", "Pass %", "Avg %"]
    rows = [
        [s["code"], s["name"][:32], s["semester"], s["students_count"], s["passed_count"], s["failed_count"], f"{s['pass_percentage']:.1f}%", f"{s['avg_percentage']:.1f}%"]
        for s in subj_data["subjects"]
    ]
    if file_format == "xlsx":
        return _build_excel_bytes(f"Branch Performance Report — {branch.code}", [["Branch", branch.name]], headers, rows), f"branch_{branch.code}_report.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    title_s, sub_s, body_s, meta_s = _pdf_header_styles()
    k = dash["kpis"]
    story = [
        Paragraph("RGPV Student Result Analysis System", title_s),
        Paragraph(f"Branch-wise Performance Report — {branch.name} ({branch.code})", sub_s),
        Paragraph(f"Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')}", meta_s),
        _make_table(
            ["Total Students", "Pass %", "Fail %", "Avg SGPA", "Highest SGPA", "Pending Backlogs"],
            [[k["total_students"], f"{k['pass_percentage']:.1f}%", f"{k['fail_percentage']:.1f}%", f"{k['avg_sgpa']:.2f}", f"{k['highest_sgpa']:.2f}", k["total_backlogs"]]],
        ),
        Spacer(1, 10),
    ]
    if dash["charts"]["semester_sgpa_trend"]:
        trend = dash["charts"]["semester_sgpa_trend"]
        story.append(Image(_render_line_chart([t["semester"] for t in trend], [t["avg_sgpa"] for t in trend], f"{branch.code} Average SGPA by Semester", "Avg SGPA"), width=6.6 * inch, height=2.4 * inch))
        story.append(Spacer(1, 10))
    story.append(_make_table(headers, rows or [["-", "No subjects found", "-", "-", "-", "-", "-", "-"]]))
    doc.build(story)
    return buf.getvalue(), f"branch_{branch.code}_report.pdf", "application/pdf"


def generate_subject_report(db: Session, subject_id: Optional[int] = None, academic_year_id: Optional[int] = None, semester_id: Optional[int] = None, branch_id: Optional[int] = None, file_format: str = "pdf") -> tuple[bytes, str, str]:
    data = get_subject_analytics(db, academic_year_id=academic_year_id, semester_id=semester_id, branch_id=branch_id)
    subjects = [s for s in data["subjects"] if (not subject_id or s["subject_id"] == subject_id)]
    headers = ["Code", "Subject Name", "Branch", "Sem", "Students", "Passed", "Failed", "Pass %", "Fail %", "Avg %", "Min", "Max"]
    rows = [
        [s["code"], s["name"][:28], s["branch_code"], s["semester"], s["students_count"], s["passed_count"], s["failed_count"], f"{s['pass_percentage']:.1f}%", f"{s['fail_percentage']:.1f}%", f"{s['avg_percentage']:.1f}%", s["lowest_marks"], s["highest_marks"]]
        for s in subjects
    ]
    if file_format == "xlsx":
        return _build_excel_bytes("Subject-wise Analysis Report", [], headers, rows), "subject_analysis_report.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), rightMargin=28, leftMargin=28, topMargin=28, bottomMargin=28)
    title_s, sub_s, body_s, meta_s = _pdf_header_styles()
    story = [
        Paragraph("RGPV Student Result Analysis System", title_s),
        Paragraph("Subject-wise Result Analysis Report", sub_s),
        Paragraph(f"Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')} | Total Subjects: {len(subjects)}", meta_s),
    ]
    if subjects:
        top = subjects[:8]
        story.append(Image(_render_bar_chart([s["code"] for s in top], [s["pass_percentage"] for s in top], "Subject Pass Percentage Comparison", "Pass %", "#10B981"), width=7.2 * inch, height=2.5 * inch))
        story.append(Spacer(1, 10))
    story.append(_make_table(headers, rows or [["-", "No subjects", "-", "-", "-", "-", "-", "-", "-", "-", "-", "-"]]))
    doc.build(story)
    return buf.getvalue(), "subject_analysis_report.pdf", "application/pdf"


def generate_backlog_report(db: Session, academic_year_id: Optional[int] = None, semester_id: Optional[int] = None, branch_id: Optional[int] = None, file_format: str = "pdf") -> tuple[bytes, str, str]:
    data = get_backlog_analytics(db, academic_year_id=academic_year_id, semester_id=semester_id, branch_id=branch_id)
    headers = ["Enrollment No", "Student Name", "Branch", "Subject", "Sem", "Origin Year", "Cleared Year", "Attempts", "Status"]
    rows = [
        [h["enrollment_number"], h["student_name"], h["branch_code"], f"{h['subject_code']} ({h['subject_name'][:20]})", h["semester"], h["origin_year"], h["cleared_year"] or "-", h["attempts_count"], h["status"]]
        for h in data["history"]
    ]
    if file_format == "xlsx":
        return _build_excel_bytes("Backlog Analysis Report", [], headers, rows), "backlog_report.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), rightMargin=28, leftMargin=28, topMargin=28, bottomMargin=28)
    title_s, sub_s, body_s, meta_s = _pdf_header_styles()
    sm = data["summary"]
    story = [
        Paragraph("RGPV Student Result Analysis System", title_s),
        Paragraph("Backlog Tracking & Deduplication Report", sub_s),
        Paragraph(f"Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')}", meta_s),
        _make_table(
            ["Unique Backlogs", "Pending", "Cleared", "Students w/ Pending", "Multiple Backlogs (2+)", "Clearance Rate"],
            [[sm["total_unique_backlogs"], sm["pending_backlogs"], sm["cleared_backlogs"], sm["students_with_pending_backlogs"], sm["students_with_multiple_backlogs"], f"{sm['clearance_rate']:.1f}%"]],
        ),
        Spacer(1, 10),
        _make_table(headers, rows or [["-", "No backlogs recorded", "-", "-", "-", "-", "-", "-", "-"]]),
    ]
    doc.build(story)
    return buf.getvalue(), "backlog_report.pdf", "application/pdf"


def generate_college_report(db: Session, academic_year_id: Optional[int] = None, semester_id: Optional[int] = None, file_format: str = "pdf") -> tuple[bytes, str, str]:
    dash = get_dashboard_analytics(db, academic_year_id=academic_year_id, semester_id=semester_id)
    sem_comp = get_semester_comparison(db, academic_year_id=academic_year_id)
    k = dash["kpis"]
    bp = dash["charts"]["branch_performance"]
    headers = ["Branch", "Branch Name", "Total Records", "Pass %", "Avg Marks %", "Avg SGPA"]
    rows = [
        [b["branch_code"], b["branch_name"], b["total_records"], f"{b['pass_percentage']:.1f}%", f"{b['avg_marks_pct']:.1f}%", f"{b['avg_sgpa']:.2f}"]
        for b in bp
    ]
    if file_format == "xlsx":
        return _build_excel_bytes(
            "College-wide Result Analysis Report",
            [["Total Students", k["total_students"], "Pass %", f"{k['pass_percentage']:.1f}%", "Avg SGPA", k["avg_sgpa"]]],
            headers,
            rows,
        ), "college_result_analysis.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    title_s, sub_s, body_s, meta_s = _pdf_header_styles()
    story = [
        Paragraph("RGPV Student Result Analysis System", title_s),
        Paragraph("College-wide Result Analysis Report", sub_s),
        Paragraph(f"Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')}", meta_s),
        _make_table(
            ["Students", "Results Uploaded", "Pass %", "Fail %", "Avg SGPA", "Highest SGPA", "Pending Backlogs"],
            [[k["total_students"], k["total_results_uploaded"], f"{k['pass_percentage']:.1f}%", f"{k['fail_percentage']:.1f}%", f"{k['avg_sgpa']:.2f}", f"{k['highest_sgpa']:.2f}", k["total_backlogs"]]],
        ),
        Spacer(1, 10),
    ]
    if bp:
        story.append(Image(_render_bar_chart([b["branch_code"] for b in bp], [b["pass_percentage"] for b in bp], "Branch-wise Pass Percentage", "Pass %", "#4F46E5"), width=6.6 * inch, height=2.5 * inch))
        story.append(Spacer(1, 8))
    if sem_comp["semesters"]:
        story.append(Image(_render_line_chart([s["semester"] for s in sem_comp["semesters"]], [s["avg_sgpa"] for s in sem_comp["semesters"]], "Semester-wise Average SGPA Trend", "Avg SGPA", "#0F1F4B"), width=6.6 * inch, height=2.4 * inch))
        story.append(Spacer(1, 8))
    story.append(Paragraph("Branch-wise Summary", sub_s))
    story.append(_make_table(headers, rows or [["-", "No data", "-", "-", "-", "-"]]))
    story.append(Spacer(1, 10))
    if dash["contains_synthetic_data"]:
        story.append(Paragraph("<i>Note: Summary includes clearly labelled SYNTHETIC sample data for testing and demonstration.</i>", body_s))
    doc.build(story)
    return buf.getvalue(), "college_result_analysis.pdf", "application/pdf"
