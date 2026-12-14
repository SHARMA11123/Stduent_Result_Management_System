from typing import Any
from django.db import connection


def _dict_fetchall(cursor) -> list[dict[str, Any]]:
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def fetch_exam_leaderboard(
    exam_id: int | None = None,
    class_id: int | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Return top student performances computed via parameterized SQL aggregation."""
    filters = ["1=1"]
    params: list[Any] = []

    if exam_id:
        filters.append("e.id = %s")
        params.append(exam_id)
    if class_id:
        filters.append("c.id = %s")
        params.append(class_id)

    where_clause = " AND ".join(filters)
    params.append(limit)

    sql = f"""
        SELECT
            st.id AS student_id,
            st.roll_number,
            st.full_name,
            c.name AS class_name,
            c.section AS class_section,
            e.id AS exam_id,
            e.title AS exam_title,
            COUNT(r.id) AS subject_count,
            ROUND(SUM(r.marks_obtained), 2) AS total_obtained,
            SUM(sub.max_marks) AS total_max,
            ROUND((SUM(r.marks_obtained) * 100.0) / NULLIF(SUM(sub.max_marks), 0), 2) AS percentage,
            SUM(CASE WHEN r.marks_obtained < sub.pass_marks THEN 1 ELSE 0 END) AS failed_subjects
        FROM results_result r
        INNER JOIN results_student st ON st.id = r.student_id
        INNER JOIN results_academicclass c ON c.id = st.academic_class_id
        INNER JOIN results_exam e ON e.id = r.exam_id
        INNER JOIN results_subject sub ON sub.id = r.subject_id
        WHERE {where_clause}
        GROUP BY st.id, st.roll_number, st.full_name, c.name, c.section, e.id, e.title
        HAVING COUNT(r.id) > 0
        ORDER BY failed_subjects ASC, percentage DESC, total_obtained DESC
        LIMIT %s
    """
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        rows = _dict_fetchall(cursor)

    for idx, row in enumerate(rows, start=1):
        row["rank"] = idx
        row["class_label"] = f"{row['class_name']} ({row['class_section']})"
        row["failed_subjects"] = int(row["failed_subjects"] or 0)
        row["status"] = "PASS" if row["failed_subjects"] == 0 else "FAIL"
    return rows


def fetch_subject_performance(exam_id: int | None = None) -> list[dict[str, Any]]:
    """Return per-subject average, min, max, and pass rate via SQL aggregation."""
    join_filter = "AND r.exam_id = %s" if exam_id else ""
    params: list[Any] = [exam_id] if exam_id else []

    sql = f"""
        SELECT
            sub.id AS subject_id,
            sub.code,
            sub.name,
            sub.max_marks,
            sub.pass_marks,
            COUNT(r.id) AS total_entries,
            ROUND(AVG(r.marks_obtained), 2) AS avg_marks,
            ROUND(MIN(r.marks_obtained), 2) AS min_marks,
            ROUND(MAX(r.marks_obtained), 2) AS max_marks_scored,
            SUM(CASE WHEN r.marks_obtained >= sub.pass_marks THEN 1 ELSE 0 END) AS pass_count,
            ROUND(
                (SUM(CASE WHEN r.marks_obtained >= sub.pass_marks THEN 1 ELSE 0 END) * 100.0)
                / NULLIF(COUNT(r.id), 0),
                1
            ) AS pass_rate
        FROM results_subject sub
        LEFT JOIN results_result r ON r.subject_id = sub.id {join_filter}
        GROUP BY sub.id, sub.code, sub.name, sub.max_marks, sub.pass_marks
        ORDER BY sub.code ASC
    """
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        rows = _dict_fetchall(cursor)
    for row in rows:
        row["pass_count"] = int(row["pass_count"] or 0)
        if row["pass_rate"] is not None:
            row["pass_rate"] = float(row["pass_rate"])
    return rows


def fetch_overall_pass_rate() -> dict[str, Any]:
    """Compute overall student-exam pass rate using SQL subquery aggregation."""
    sql = """
        SELECT
            COUNT(*) AS total_marksheets,
            SUM(CASE WHEN failed_count = 0 THEN 1 ELSE 0 END) AS passed_marksheets
        FROM (
            SELECT
                r.student_id,
                r.exam_id,
                SUM(CASE WHEN r.marks_obtained < sub.pass_marks THEN 1 ELSE 0 END) AS failed_count
            FROM results_result r
            INNER JOIN results_subject sub ON sub.id = r.subject_id
            GROUP BY r.student_id, r.exam_id
        ) AS summary
    """
    with connection.cursor() as cursor:
        cursor.execute(sql)
        row = cursor.fetchone()
    total = int(row[0] or 0)
    passed = int(row[1] or 0)
    rate = round((passed * 100.0) / total, 1) if total else 0.0
    return {"total_marksheets": total, "passed_marksheets": passed, "pass_rate": rate}
