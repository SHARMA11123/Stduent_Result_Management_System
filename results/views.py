import csv
import json
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import AcademicClassForm, ExamForm, StudentForm, SubjectForm
from .models import (
    AcademicClass,
    Exam,
    Result,
    Student,
    Subject,
    calculate_division,
    calculate_grade,
)
from .sql_queries import (
    fetch_exam_leaderboard,
    fetch_overall_pass_rate,
    fetch_subject_performance,
)


def _build_marksheet(student: Student, exam: Exam) -> dict | None:
    """Assemble marksheet totals, grade, and subject rows for a student and exam."""
    entries = list(
        Result.objects.filter(student=student, exam=exam)
        .select_related("subject")
        .order_by("subject__code")
    )
    if not entries:
        return None

    total_obtained = sum((item.marks_obtained for item in entries), Decimal("0.00"))
    total_max = sum(item.subject.max_marks for item in entries)
    percentage = round((float(total_obtained) / total_max) * 100, 2) if total_max else 0.0
    passed_all = all(item.is_pass for item in entries)

    return {
        "student": student,
        "exam": exam,
        "entries": entries,
        "total_obtained": total_obtained,
        "total_max": total_max,
        "percentage": percentage,
        "grade": calculate_grade(percentage),
        "division": calculate_division(percentage, passed_all),
        "passed_all": passed_all,
        "status": "PASS" if passed_all else "FAIL",
    }


def home(request: HttpRequest) -> HttpResponse:
    """Public student result lookup portal."""
    published_exams = Exam.objects.filter(is_published=True)
    roll_number = request.GET.get("roll_number", "").strip()
    exam_id = request.GET.get("exam_id", "").strip()
    dob = request.GET.get("dob", "").strip()

    marksheet = None
    lookup_error = None

    if roll_number or exam_id:
        if not roll_number or not exam_id:
            lookup_error = "Please enter a roll number and select an examination."
        else:
            student = (
                Student.objects.select_related("academic_class")
                .filter(roll_number__iexact=roll_number)
                .first()
            )
            exam = published_exams.filter(pk=exam_id).first()

            if not student:
                lookup_error = f"No student found with roll number '{roll_number}'."
            elif not exam:
                lookup_error = "Selected examination is not available or not published."
            elif dob and str(student.date_of_birth) != dob:
                lookup_error = "Date of birth does not match our student records."
            else:
                marksheet = _build_marksheet(student, exam)
                if not marksheet:
                    lookup_error = (
                        f"No marks have been recorded yet for {student.full_name} in {exam.title}."
                    )

    context = {
        "published_exams": published_exams,
        "roll_number": roll_number,
        "selected_exam_id": int(exam_id) if exam_id.isdigit() else None,
        "dob": dob,
        "marksheet": marksheet,
        "lookup_error": lookup_error,
        "sample_students": Student.objects.select_related("academic_class")[:4],
    }
    return render(request, "results/home.html", context)


def api_student_result(request: HttpRequest) -> JsonResponse:
    """JSON endpoint returning published marksheet details for a student and exam."""
    roll_number = request.GET.get("roll_number", "").strip()
    exam_id = request.GET.get("exam_id", "").strip()
    if not roll_number or not exam_id.isdigit():
        return JsonResponse(
            {"error": "Both roll_number and numeric exam_id are required."},
            status=400,
        )

    student = (
        Student.objects.select_related("academic_class")
        .filter(roll_number__iexact=roll_number)
        .first()
    )
    exam = Exam.objects.filter(pk=int(exam_id), is_published=True).first()
    if not student or not exam:
        return JsonResponse({"error": "Student or published exam not found."}, status=404)

    marksheet = _build_marksheet(student, exam)
    if not marksheet:
        return JsonResponse({"error": "No results recorded for this exam."}, status=404)

    return JsonResponse(
        {
            "student": {
                "roll_number": student.roll_number,
                "full_name": student.full_name,
                "class": str(student.academic_class),
            },
            "exam": {"id": exam.id, "title": exam.title, "term": exam.term},
            "total_obtained": float(marksheet["total_obtained"]),
            "total_max": marksheet["total_max"],
            "percentage": marksheet["percentage"],
            "grade": marksheet["grade"],
            "division": marksheet["division"],
            "status": marksheet["status"],
            "subjects": [
                {
                    "code": r.subject.code,
                    "name": r.subject.name,
                    "marks_obtained": float(r.marks_obtained),
                    "max_marks": r.subject.max_marks,
                    "pass_marks": r.subject.pass_marks,
                    "percentage": r.percentage,
                    "grade": r.grade,
                    "is_pass": r.is_pass,
                }
                for r in marksheet["entries"]
            ],
        }
    )


def login_view(request: HttpRequest) -> HttpResponse:
    """Admin/faculty sign-in view."""
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            next_url = request.GET.get("next") or "dashboard"
            return redirect(next_url)
        messages.error(request, "Invalid username or password.")

    return render(request, "results/login.html")


@require_POST
def logout_view(request: HttpRequest) -> HttpResponse:
    """Sign out the current user."""
    logout(request)
    messages.info(request, "You have been signed out.")
    return redirect("home")


@login_required
def dashboard(request: HttpRequest) -> HttpResponse:
    """Admin analytics dashboard backed by SQL aggregation queries."""
    exams = Exam.objects.all()
    classes = AcademicClass.objects.all()

    exam_id = request.GET.get("exam_id", "").strip()
    class_id = request.GET.get("class_id", "").strip()
    parsed_exam_id = int(exam_id) if exam_id.isdigit() else None
    parsed_class_id = int(class_id) if class_id.isdigit() else None

    leaderboard = fetch_exam_leaderboard(
        exam_id=parsed_exam_id,
        class_id=parsed_class_id,
        limit=10,
    )
    subject_stats = fetch_subject_performance(exam_id=parsed_exam_id)
    pass_summary = fetch_overall_pass_rate()

    chart_payload = [
        {
            "code": row["code"],
            "name": row["name"],
            "avg_marks": float(row["avg_marks"] or 0),
            "max_marks": row["max_marks"],
            "pass_rate": float(row["pass_rate"] or 0),
        }
        for row in subject_stats
    ]

    context = {
        "total_students": Student.objects.count(),
        "total_classes": classes.count(),
        "total_subjects": Subject.objects.count(),
        "total_exams": exams.count(),
        "pass_summary": pass_summary,
        "leaderboard": leaderboard,
        "subject_stats": subject_stats,
        "exams": exams,
        "classes": classes,
        "selected_exam_id": parsed_exam_id,
        "selected_class_id": parsed_class_id,
        "chart_json": json.dumps(chart_payload),
    }
    return render(request, "results/dashboard.html", context)


@login_required
def subject_list(request: HttpRequest) -> HttpResponse:
    """List and create academic subjects."""
    form = SubjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Subject created successfully.")
        return redirect("subject_list")

    return render(
        request,
        "results/subjects.html",
        {"subjects": Subject.objects.all(), "form": form, "editing": None},
    )


@login_required
def subject_edit(request: HttpRequest, pk: int) -> HttpResponse:
    """Update an existing subject."""
    subject = get_object_or_404(Subject, pk=pk)
    form = SubjectForm(request.POST or None, instance=subject)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Subject '{subject.code}' updated.")
        return redirect("subject_list")

    return render(
        request,
        "results/subjects.html",
        {"subjects": Subject.objects.all(), "form": form, "editing": subject},
    )


@login_required
@require_POST
def subject_delete(request: HttpRequest, pk: int) -> HttpResponse:
    """Delete a subject if no exam results reference it."""
    subject = get_object_or_404(Subject, pk=pk)
    try:
        subject.delete()
        messages.success(request, f"Subject '{subject.code}' deleted.")
    except ProtectedError:
        messages.error(
            request,
            f"Cannot delete '{subject.code}' because exam results already exist for it.",
        )
    return redirect("subject_list")


@login_required
def class_list(request: HttpRequest) -> HttpResponse:
    """List and create classes with subject mappings."""
    form = AcademicClassForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Class created and subjects assigned.")
        return redirect("class_list")

    classes = AcademicClass.objects.prefetch_related("subjects", "students").all()
    return render(
        request,
        "results/classes.html",
        {"classes": classes, "form": form, "editing": None},
    )


@login_required
def class_edit(request: HttpRequest, pk: int) -> HttpResponse:
    """Edit a class and its assigned subjects."""
    academic_class = get_object_or_404(AcademicClass, pk=pk)
    form = AcademicClassForm(request.POST or None, instance=academic_class)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Class '{academic_class}' updated.")
        return redirect("class_list")

    classes = AcademicClass.objects.prefetch_related("subjects", "students").all()
    return render(
        request,
        "results/classes.html",
        {"classes": classes, "form": form, "editing": academic_class},
    )


@login_required
@require_POST
def class_delete(request: HttpRequest, pk: int) -> HttpResponse:
    """Delete a class if no students are enrolled in it."""
    academic_class = get_object_or_404(AcademicClass, pk=pk)
    try:
        academic_class.delete()
        messages.success(request, "Class deleted.")
    except ProtectedError:
        messages.error(
            request,
            "Cannot delete this class while students are enrolled in it.",
        )
    return redirect("class_list")


@login_required
def student_list(request: HttpRequest) -> HttpResponse:
    """List, filter, and enroll students."""
    form = StudentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Student enrolled successfully.")
        return redirect("student_list")

    class_filter = request.GET.get("class_id", "").strip()
    query = request.GET.get("q", "").strip()
    students = Student.objects.select_related("academic_class").all()
    if class_filter.isdigit():
        students = students.filter(academic_class_id=int(class_filter))
    if query:
        students = students.filter(full_name__icontains=query) | students.filter(
            roll_number__icontains=query
        )

    return render(
        request,
        "results/students.html",
        {
            "students": students.distinct(),
            "classes": AcademicClass.objects.all(),
            "exams": Exam.objects.all(),
            "form": form,
            "editing": None,
            "selected_class_id": int(class_filter) if class_filter.isdigit() else None,
            "search_query": query,
        },
    )


@login_required
def student_edit(request: HttpRequest, pk: int) -> HttpResponse:
    """Update student profile details."""
    student = get_object_or_404(Student, pk=pk)
    form = StudentForm(request.POST or None, instance=student)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Updated student '{student.full_name}'.")
        return redirect("student_list")

    return render(
        request,
        "results/students.html",
        {
            "students": Student.objects.select_related("academic_class").all(),
            "classes": AcademicClass.objects.all(),
            "exams": Exam.objects.all(),
            "form": form,
            "editing": student,
            "selected_class_id": None,
            "search_query": "",
        },
    )


@login_required
@require_POST
def student_delete(request: HttpRequest, pk: int) -> HttpResponse:
    """Delete a student record and cascading results."""
    student = get_object_or_404(Student, pk=pk)
    student.delete()
    messages.success(request, f"Student '{student.full_name}' removed.")
    return redirect("student_list")


@login_required
def student_marksheet(request: HttpRequest, pk: int, exam_id: int) -> HttpResponse:
    """Admin preview of any student's marksheet (published or draft)."""
    student = get_object_or_404(Student.objects.select_related("academic_class"), pk=pk)
    exam = get_object_or_404(Exam, pk=exam_id)
    marksheet = _build_marksheet(student, exam)
    if not marksheet:
        messages.warning(request, "No marks entered yet for this student in the selected exam.")
        return redirect("exam_marks_entry", exam_id=exam.id)
    return render(request, "results/marksheet_view.html", {"marksheet": marksheet})


@login_required
def exam_list(request: HttpRequest) -> HttpResponse:
    """List and create exams."""
    form = ExamForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Examination created.")
        return redirect("exam_list")

    return render(
        request,
        "results/exams.html",
        {"exams": Exam.objects.all(), "form": form, "editing": None},
    )


@login_required
def exam_edit(request: HttpRequest, pk: int) -> HttpResponse:
    """Edit an existing exam."""
    exam = get_object_or_404(Exam, pk=pk)
    form = ExamForm(request.POST or None, instance=exam)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Exam '{exam.title}' updated.")
        return redirect("exam_list")

    return render(
        request,
        "results/exams.html",
        {"exams": Exam.objects.all(), "form": form, "editing": exam},
    )


@login_required
@require_POST
def exam_toggle_publish(request: HttpRequest, pk: int) -> HttpResponse:
    """Publish or unpublish an exam for public student lookup."""
    exam = get_object_or_404(Exam, pk=pk)
    exam.is_published = not exam.is_published
    exam.save(update_fields=["is_published"])
    state = "published" if exam.is_published else "unpublished"
    messages.success(request, f"'{exam.title}' is now {state}.")
    return redirect("exam_list")


@login_required
@require_POST
def exam_delete(request: HttpRequest, pk: int) -> HttpResponse:
    """Delete an exam and its associated results."""
    exam = get_object_or_404(Exam, pk=pk)
    exam.delete()
    messages.success(request, f"Exam '{exam.title}' deleted.")
    return redirect("exam_list")


@login_required
def exam_marks_entry(request: HttpRequest, exam_id: int) -> HttpResponse:
    """Batch marks entry grid per class for an examination."""
    exam = get_object_or_404(Exam, pk=exam_id)
    classes = AcademicClass.objects.prefetch_related("subjects").all()
    class_id_raw = request.GET.get("class_id") or request.POST.get("class_id") or ""
    selected_class = None

    if class_id_raw.isdigit():
        selected_class = classes.filter(pk=int(class_id_raw)).first()
    if selected_class is None:
        selected_class = classes.first()

    students = []
    subjects = []
    existing_map: dict[tuple[int, int], Decimal] = {}

    if selected_class:
        students = list(selected_class.students.order_by("roll_number"))
        subjects = list(selected_class.subjects.order_by("code"))

        if request.method == "POST":
            errors: list[str] = []
            saved_count = 0
            try:
                with transaction.atomic():
                    for student in students:
                        for subject in subjects:
                            field_name = f"marks_{student.id}_{subject.id}"
                            raw_val = request.POST.get(field_name, "").strip()
                            if raw_val == "":
                                Result.objects.filter(
                                    student=student, exam=exam, subject=subject
                                ).delete()
                                continue
                            try:
                                marks = Decimal(raw_val)
                            except InvalidOperation:
                                errors.append(
                                    f"Invalid number '{raw_val}' for {student.roll_number} ({subject.code})."
                                )
                                continue

                            if marks < Decimal("0") or marks > Decimal(subject.max_marks):
                                errors.append(
                                    f"{student.roll_number} ({subject.code}): marks must be between 0 and {subject.max_marks}."
                                )
                                continue

                            Result.objects.update_or_create(
                                student=student,
                                exam=exam,
                                subject=subject,
                                defaults={"marks_obtained": marks},
                            )
                            saved_count += 1
                    if errors:
                        raise IntegrityError("Validation failed")
                messages.success(request, f"Saved {saved_count} subject mark entries.")
                return redirect(f"{request.path}?class_id={selected_class.id}")
            except IntegrityError:
                for err in errors[:5]:
                    messages.error(request, err)

        for res in Result.objects.filter(exam=exam, student__in=students):
            existing_map[(res.student_id, res.subject_id)] = res.marks_obtained

    grid_rows = []
    for student in students:
        cells = []
        for subject in subjects:
            val = existing_map.get((student.id, subject.id))
            cells.append(
                {
                    "subject": subject,
                    "field_name": f"marks_{student.id}_{subject.id}",
                    "value": "" if val is None else f"{val:.2f}".rstrip("0").rstrip("."),
                }
            )
        grid_rows.append({"student": student, "cells": cells})

    return render(
        request,
        "results/marks_entry.html",
        {
            "exam": exam,
            "classes": classes,
            "selected_class": selected_class,
            "subjects": subjects,
            "grid_rows": grid_rows,
        },
    )


@login_required
def exam_export_csv(request: HttpRequest, exam_id: int) -> HttpResponse:
    """Export aggregated student results for an exam as a CSV file."""
    exam = get_object_or_404(Exam, pk=exam_id)
    rows = fetch_exam_leaderboard(exam_id=exam.id, limit=1000)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="exam_{exam.id}_results.csv"'
    writer = csv.writer(response)
    writer.writerow(
        ["Rank", "Roll Number", "Student Name", "Class", "Subjects", "Total Obtained", "Total Max", "Percentage", "Status"]
    )
    for row in rows:
        writer.writerow(
            [
                row["rank"],
                row["roll_number"],
                row["full_name"],
                row["class_label"],
                row["subject_count"],
                row["total_obtained"],
                row["total_max"],
                row["percentage"],
                row["status"],
            ]
        )
    return response
