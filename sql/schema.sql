-- Student Result Management System (SRMS) - SQL Schema Reference
-- Note: Django migrations automatically create and manage these tables in SQLite / MySQL.

CREATE TABLE IF NOT EXISTS results_subject (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    max_marks INTEGER NOT NULL CHECK (max_marks >= 1),
    pass_marks INTEGER NOT NULL CHECK (pass_marks >= 1),
    created_at DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS results_academicclass (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(80) NOT NULL,
    section VARCHAR(20) NOT NULL,
    academic_year VARCHAR(20) NOT NULL,
    created_at DATETIME NOT NULL,
    UNIQUE (name, section, academic_year)
);

CREATE TABLE IF NOT EXISTS results_classsubject (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    academic_class_id INTEGER NOT NULL REFERENCES results_academicclass(id) ON DELETE CASCADE,
    subject_id INTEGER NOT NULL REFERENCES results_subject(id) ON DELETE CASCADE,
    UNIQUE (academic_class_id, subject_id)
);

CREATE TABLE IF NOT EXISTS results_student (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    roll_number VARCHAR(30) NOT NULL UNIQUE,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(254) NOT NULL,
    date_of_birth DATE NOT NULL,
    academic_class_id INTEGER NOT NULL REFERENCES results_academicclass(id) ON DELETE RESTRICT,
    created_at DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS results_exam (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title VARCHAR(120) NOT NULL,
    term VARCHAR(60) NOT NULL,
    exam_date DATE NOT NULL,
    is_published BOOLEAN NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS results_result (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES results_student(id) ON DELETE CASCADE,
    exam_id INTEGER NOT NULL REFERENCES results_exam(id) ON DELETE CASCADE,
    subject_id INTEGER NOT NULL REFERENCES results_subject(id) ON DELETE RESTRICT,
    marks_obtained DECIMAL(5, 2) NOT NULL CHECK (marks_obtained >= 0),
    remarks VARCHAR(150) NOT NULL DEFAULT '',
    updated_at DATETIME NOT NULL,
    UNIQUE (student_id, exam_id, subject_id)
);
