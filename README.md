# Student Result Management System (SRMS)

A full-stack **Student Result Management System** built with **Python, Django, HTML, CSS, JavaScript, and SQL**.

## Tech Stack
- **Backend:** Python, Django (`srms_project`, `results` app)
- **Database / SQL:** SQLite (`db.sqlite3`) by default with parameterized raw SQL analytics queries (`results/sql_queries.py`), plus optional MySQL configuration (`DB_ENGINE=mysql`) and SQL DDL reference (`sql/schema.sql`).
- **Frontend:** Django HTML Templates, custom responsive CSS with print-ready marksheet styles (`static/css/styles.css`), and vanilla JavaScript (`static/js/app.js`) for live marks validation, row totals, table filtering, and Canvas charts.

## Features
- **Public Student Result Portal (`/`):** Search results by roll number, published exam, and optional date of birth; view and print/save PDF official marksheets.
- **JSON API (`/api/result/?roll_number=...&exam_id=...`):** Programmatic lookup for published student marksheets.
- **Admin Dashboard (`/dashboard/`):** KPIs, SQL-aggregated top performers leaderboard, and subject-wise average/pass-rate analytics with Canvas chart.
- **Academic Management:** Full CRUD for Subjects (`/subjects/`), Classes & Subject Mappings (`/classes/`), Students (`/students/`), and Exams (`/exams/`).
- **Batch Marks Entry (`/exams/<id>/marks/`):** Class-wide matrix for entering marks with live JavaScript validation and automatic percentage/pass-fail preview, plus CSV export (`/exams/<id>/export/`).

## Quick Start

```powershell
# 1. Activate virtual environment
.\.venv\Scripts\Activate.ps1

# 2. Apply SQL database migrations
python manage.py migrate

# 3. Seed demo admin, classes, subjects, students, exams, and sample marks
python manage.py seed_data

# 4. Run the development server
python manage.py runserver
```

- **Public Result Portal:** http://127.0.0.1:8000/
- **Admin Dashboard:** http://127.0.0.1:8000/login/ (Demo credentials: `admin` / `admin123`)
- **Sample Roll Numbers:** `STU-2026-001` through `STU-2026-005`
