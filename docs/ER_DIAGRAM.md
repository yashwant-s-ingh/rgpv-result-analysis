# Database Entity-Relationship Diagram

See full PostgreSQL DDL at [`database/schema/schema.sql`](../database/schema/schema.sql).

```mermaid
erDiagram
    COLLEGES ||--o{ STUDENTS : enrolls
    BRANCHES ||--o{ STUDENTS : contains
    BRANCHES ||--o{ SUBJECTS : offers
    GRADING_SCHEMES ||--o{ STUDENTS : governs
    GRADING_SCHEMES ||--o{ SUBJECTS : defines
    USERS ||--o| STUDENTS : authenticates
    SEMESTERS ||--o{ SUBJECTS : schedules
    STUDENTS ||--o{ EXAMINATION_RESULTS : earns
    SUBJECTS ||--o{ EXAMINATION_RESULTS : evaluated_in
    ACADEMIC_YEARS ||--o{ EXAMINATION_RESULTS : session
    SEMESTERS ||--o{ EXAMINATION_RESULTS : semester
    UPLOAD_HISTORY ||--o{ EXAMINATION_RESULTS : imports
    STUDENTS ||--o{ SEMESTER_RESULTS : summarizes
    STUDENTS ||--o{ BACKLOG_RECORDS : tracks
    SUBJECTS ||--o{ BACKLOG_RECORDS : backlog_for
    USERS ||--o{ NOTIFICATIONS : receives
    USERS ||--o{ UPLOAD_HISTORY : uploads
```

## Core Uniqueness Constraints
- `examination_results`: UNIQUE `(student_id, subject_id, academic_year_id, semester_id, exam_type, attempt_number)` — stops duplicate imports while allowing supplementary & revaluation history.
- `semester_results`: UNIQUE `(student_id, semester_id)` — single up-to-date SGPA/CGPA snapshot per semester.
- `backlog_records`: UNIQUE `(student_id, subject_id)` — guarantees **one** backlog record per failed subject regardless of how many supplementary attempts occur.
- `subjects`: UNIQUE `(code, branch_id, grading_scheme_id)`.
- `students`: UNIQUE `enrollment_number`.
