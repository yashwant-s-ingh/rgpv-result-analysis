-- =============================================================================
-- RGPV Student Result Analysis System - Normalized PostgreSQL Schema
-- All seed/demo records loaded by the application are strictly SYNTHETIC.
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. Colleges (supports authorized multi-college comparison)
CREATE TABLE IF NOT EXISTS colleges (
    id SERIAL PRIMARY KEY,
    code VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    city VARCHAR(100),
    is_authorized BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- 2. Branches
CREATE TABLE IF NOT EXISTS branches (
    id SERIAL PRIMARY KEY,
    code VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL,
    degree VARCHAR(50) NOT NULL DEFAULT 'B.Tech',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- 3. Academic Years
CREATE TABLE IF NOT EXISTS academic_years (
    id SERIAL PRIMARY KEY,
    label VARCHAR(20) NOT NULL UNIQUE, -- e.g. '2024-25'
    start_year INTEGER NOT NULL,
    end_year INTEGER NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- 4. Semesters
CREATE TABLE IF NOT EXISTS semesters (
    id SERIAL PRIMARY KEY,
    number INTEGER NOT NULL UNIQUE CHECK (number BETWEEN 1 AND 8),
    name VARCHAR(40) NOT NULL
);

-- 5. Grading Schemes (configurable RGPV CBCS/CBGS/custom regulations)
CREATE TABLE IF NOT EXISTS grading_schemes (
    id SERIAL PRIMARY KEY,
    code VARCHAR(40) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    batch_range VARCHAR(40),
    description TEXT,
    grade_scale_json JSONB NOT NULL,      -- list of {grade, min_pct, max_pct, points, is_pass}
    pass_min_total_pct NUMERIC(5,2) NOT NULL DEFAULT 35.00,
    pass_min_external_pct NUMERIC(5,2) NOT NULL DEFAULT 31.43,
    sgpa_rounding_decimals INTEGER NOT NULL DEFAULT 2,
    cgpa_method VARCHAR(40) NOT NULL DEFAULT 'credit_weighted', -- 'credit_weighted' or 'sgpa_average'
    include_backlogs_in_sgpa BOOLEAN NOT NULL DEFAULT TRUE,
    is_default BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- 6. Users (RBAC: admin / student)
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    username VARCHAR(80) NOT NULL UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'student')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    last_login_at TIMESTAMP WITH TIME ZONE
);
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);

-- 7. Students
CREATE TABLE IF NOT EXISTS students (
    id SERIAL PRIMARY KEY,
    user_id INTEGER UNIQUE REFERENCES users(id) ON DELETE SET NULL,
    enrollment_number VARCHAR(40) NOT NULL UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255),
    college_id INTEGER NOT NULL REFERENCES colleges(id) ON DELETE RESTRICT,
    branch_id INTEGER NOT NULL REFERENCES branches(id) ON DELETE RESTRICT,
    grading_scheme_id INTEGER NOT NULL REFERENCES grading_schemes(id) ON DELETE RESTRICT,
    admission_batch VARCHAR(20) NOT NULL, -- e.g. '2022-26'
    current_semester INTEGER NOT NULL DEFAULT 1 CHECK (current_semester BETWEEN 1 AND 8),
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_students_enrollment ON students(enrollment_number);
CREATE INDEX IF NOT EXISTS idx_students_branch ON students(branch_id);
CREATE INDEX IF NOT EXISTS idx_students_college ON students(college_id);
CREATE INDEX IF NOT EXISTS idx_students_scheme ON students(grading_scheme_id);

-- 8. Subjects
CREATE TABLE IF NOT EXISTS subjects (
    id SERIAL PRIMARY KEY,
    code VARCHAR(30) NOT NULL,
    name VARCHAR(200) NOT NULL,
    branch_id INTEGER NOT NULL REFERENCES branches(id) ON DELETE RESTRICT,
    semester_id INTEGER NOT NULL REFERENCES semesters(id) ON DELETE RESTRICT,
    grading_scheme_id INTEGER NOT NULL REFERENCES grading_schemes(id) ON DELETE RESTRICT,
    subject_type VARCHAR(20) NOT NULL DEFAULT 'theory' CHECK (subject_type IN ('theory', 'practical', 'project', 'audit')),
    credits NUMERIC(4,2) NOT NULL DEFAULT 3.00 CHECK (credits >= 0),
    max_internal_marks NUMERIC(6,2) NOT NULL DEFAULT 30.00,
    max_external_marks NUMERIC(6,2) NOT NULL DEFAULT 70.00,
    max_total_marks NUMERIC(6,2) NOT NULL DEFAULT 100.00,
    min_pass_marks NUMERIC(6,2) NOT NULL DEFAULT 35.00,
    min_external_pass NUMERIC(6,2) NOT NULL DEFAULT 22.00,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    UNIQUE (code, branch_id, grading_scheme_id)
);
CREATE INDEX IF NOT EXISTS idx_subjects_code ON subjects(code);
CREATE INDEX IF NOT EXISTS idx_subjects_branch_sem ON subjects(branch_id, semester_id);

-- 9. Upload History
CREATE TABLE IF NOT EXISTS upload_history (
    id SERIAL PRIMARY KEY,
    uploaded_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    filename VARCHAR(255) NOT NULL,
    file_format VARCHAR(15) NOT NULL,
    file_size_bytes INTEGER NOT NULL DEFAULT 0,
    column_mapping_json JSONB,
    total_rows INTEGER NOT NULL DEFAULT 0,
    inserted_rows INTEGER NOT NULL DEFAULT 0,
    updated_rows INTEGER NOT NULL DEFAULT 0,
    skipped_rows INTEGER NOT NULL DEFAULT 0,
    error_rows INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(25) NOT NULL DEFAULT 'completed' CHECK (status IN ('pending', 'completed', 'completed_with_errors', 'failed')),
    error_report_json JSONB,
    notes TEXT,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- 10. Examination Results (Regular / Supplementary / Revaluation)
CREATE TABLE IF NOT EXISTS examination_results (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE RESTRICT,
    academic_year_id INTEGER NOT NULL REFERENCES academic_years(id) ON DELETE RESTRICT,
    semester_id INTEGER NOT NULL REFERENCES semesters(id) ON DELETE RESTRICT,
    grading_scheme_id INTEGER NOT NULL REFERENCES grading_schemes(id) ON DELETE RESTRICT,
    upload_id INTEGER REFERENCES upload_history(id) ON DELETE SET NULL,
    exam_type VARCHAR(20) NOT NULL DEFAULT 'regular' CHECK (exam_type IN ('regular', 'supplementary', 'revaluation')),
    attempt_number INTEGER NOT NULL DEFAULT 1 CHECK (attempt_number >= 1),
    internal_marks NUMERIC(6,2) NOT NULL DEFAULT 0.00,
    external_marks NUMERIC(6,2) NOT NULL DEFAULT 0.00,
    total_marks NUMERIC(6,2) NOT NULL DEFAULT 0.00,
    max_marks NUMERIC(6,2) NOT NULL DEFAULT 100.00,
    percentage NUMERIC(5,2) NOT NULL DEFAULT 0.00,
    grade VARCHAR(10) NOT NULL,
    grade_point NUMERIC(4,2) NOT NULL DEFAULT 0.00,
    credits NUMERIC(4,2) NOT NULL DEFAULT 0.00,
    result_status VARCHAR(20) NOT NULL CHECK (result_status IN ('PASS', 'FAIL', 'ABSENT', 'GRACE')),
    is_latest_effective BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_exam_result_record UNIQUE (student_id, subject_id, academic_year_id, semester_id, exam_type, attempt_number)
);
CREATE INDEX IF NOT EXISTS idx_exam_results_student_sem ON examination_results(student_id, semester_id);
CREATE INDEX IF NOT EXISTS idx_exam_results_subject ON examination_results(subject_id);
CREATE INDEX IF NOT EXISTS idx_exam_results_year_sem ON examination_results(academic_year_id, semester_id);
CREATE INDEX IF NOT EXISTS idx_exam_results_status ON examination_results(result_status);
CREATE INDEX IF NOT EXISTS idx_exam_results_effective ON examination_results(is_latest_effective);

-- 11. Semester Results (Aggregated SGPA / CGPA snapshots)
CREATE TABLE IF NOT EXISTS semester_results (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    academic_year_id INTEGER NOT NULL REFERENCES academic_years(id) ON DELETE RESTRICT,
    semester_id INTEGER NOT NULL REFERENCES semesters(id) ON DELETE RESTRICT,
    grading_scheme_id INTEGER NOT NULL REFERENCES grading_schemes(id) ON DELETE RESTRICT,
    total_subjects INTEGER NOT NULL DEFAULT 0,
    passed_subjects INTEGER NOT NULL DEFAULT 0,
    failed_subjects INTEGER NOT NULL DEFAULT 0,
    total_credits NUMERIC(6,2) NOT NULL DEFAULT 0.00,
    earned_credits NUMERIC(6,2) NOT NULL DEFAULT 0.00,
    total_marks_obtained NUMERIC(8,2) NOT NULL DEFAULT 0.00,
    total_max_marks NUMERIC(8,2) NOT NULL DEFAULT 0.00,
    marks_percentage NUMERIC(5,2) NOT NULL DEFAULT 0.00,
    sgpa NUMERIC(4,2) NOT NULL DEFAULT 0.00,
    cgpa NUMERIC(4,2) NOT NULL DEFAULT 0.00,
    active_backlogs INTEGER NOT NULL DEFAULT 0,
    overall_status VARCHAR(25) NOT NULL CHECK (overall_status IN ('PASS', 'PASS_WITH_GRACE', 'ATKT', 'FAIL')),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_semester_result UNIQUE (student_id, semester_id)
);
CREATE INDEX IF NOT EXISTS idx_sem_results_student ON semester_results(student_id);
CREATE INDEX IF NOT EXISTS idx_sem_results_sem ON semester_results(semester_id);
CREATE INDEX IF NOT EXISTS idx_sem_results_year ON semester_results(academic_year_id);

-- 12. Backlog Records (One unique row per student + subject backlog lifecycle)
CREATE TABLE IF NOT EXISTS backlog_records (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE RESTRICT,
    semester_id INTEGER NOT NULL REFERENCES semesters(id) ON DELETE RESTRICT,
    origin_academic_year_id INTEGER NOT NULL REFERENCES academic_years(id) ON DELETE RESTRICT,
    origin_result_id INTEGER REFERENCES examination_results(id) ON DELETE SET NULL,
    cleared_result_id INTEGER REFERENCES examination_results(id) ON DELETE SET NULL,
    cleared_academic_year_id INTEGER REFERENCES academic_years(id) ON DELETE SET NULL,
    attempts_count INTEGER NOT NULL DEFAULT 1,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'CLEARED')),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    cleared_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_backlog_student_subject UNIQUE (student_id, subject_id)
);
CREATE INDEX IF NOT EXISTS idx_backlog_status ON backlog_records(status);
CREATE INDEX IF NOT EXISTS idx_backlog_student ON backlog_records(student_id);
CREATE INDEX IF NOT EXISTS idx_backlog_subject ON backlog_records(subject_id);
CREATE INDEX IF NOT EXISTS idx_backlog_sem ON backlog_records(semester_id);

-- 13. Notifications
CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, -- NULL = broadcast to admins
    title VARCHAR(160) NOT NULL,
    message TEXT NOT NULL,
    severity VARCHAR(20) NOT NULL DEFAULT 'info' CHECK (severity IN ('info', 'success', 'warning', 'error')),
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
