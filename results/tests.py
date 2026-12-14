from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from results.models import AcademicClass, ClassSubject, Exam, Result, Student, Subject, calculate_grade
from results.sql_queries import (
    fetch_exam_leaderboard,
    fetch_overall_pass_rate,
    fetch_subject_performance,
)


class SRMSTestSuite(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_superuser("admin", "admin@test.local", "pass1234")
        self.math = Subject.objects.create(code="MATH101", name="Mathematics", max_marks=100, pass_marks=35)
        self.sci = Subject.objects.create(code="SCI102", name="Science", max_marks=100, pass_marks=35)
        self.cls = AcademicClass.objects.create(name="Grade 10", section="A", academic_year="2026-27")
        ClassSubject.objects.create(academic_class=self.cls, subject=self.math)
        ClassSubject.objects.create(academic_class=self.cls, subject=self.sci)

        self.student_pass = Student.objects.create(
            roll_number="R-101",
            full_name="Aarav Sharma",
            date_of_birth=date(2010, 5, 1),
            academic_class=self.cls,
        )
        self.student_fail = Student.objects.create(
            roll_number="R-102",
            full_name="Rohan Verma",
            date_of_birth=date(2010, 6, 10),
            academic_class=self.cls,
        )
        self.exam = Exam.objects.create(
            title="Mid-Term",
            term="Term 1",
            exam_date=date(2026, 9, 15),
            is_published=True,
        )
        Result.objects.create(student=self.student_pass, exam=self.exam, subject=self.math, marks_obtained=Decimal("92"))
        Result.objects.create(student=self.student_pass, exam=self.exam, subject=self.sci, marks_obtained=Decimal("88"))
        Result.objects.create(student=self.student_fail, exam=self.exam, subject=self.math, marks_obtained=Decimal("25"))
        Result.objects.create(student=self.student_fail, exam=self.exam, subject=self.sci, marks_obtained=Decimal("70"))

    def test_grade_calculation_and_validation(self):
        self.assertEqual(calculate_grade(95), "A+")
        self.assertEqual(calculate_grade(65), "B")
        self.assertEqual(calculate_grade(20), "F")

        invalid_result = Result(
            student=self.student_pass,
            exam=self.exam,
            subject=self.math,
            marks_obtained=Decimal("105"),
        )
        with self.assertRaises(ValidationError):
            invalid_result.clean()

    def test_sql_analytics_queries(self):
        leaderboard = fetch_exam_leaderboard(exam_id=self.exam.id)
        self.assertEqual(len(leaderboard), 2)
        self.assertEqual(leaderboard[0]["roll_number"], "R-101")
        self.assertEqual(leaderboard[0]["status"], "PASS")
        self.assertEqual(leaderboard[1]["roll_number"], "R-102")
        self.assertEqual(leaderboard[1]["status"], "FAIL")

        subject_stats = fetch_subject_performance(exam_id=self.exam.id)
        self.assertEqual(len(subject_stats), 2)
        self.assertEqual(subject_stats[0]["code"], "MATH101")
        self.assertEqual(subject_stats[0]["pass_count"], 1)

        pass_summary = fetch_overall_pass_rate()
        self.assertEqual(pass_summary["total_marksheets"], 2)
        self.assertEqual(pass_summary["passed_marksheets"], 1)
        self.assertEqual(pass_summary["pass_rate"], 50.0)

    def test_public_lookup_and_api(self):
        res = self.client.get(reverse("home"), {"roll_number": "R-101", "exam_id": self.exam.id})
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Aarav Sharma")
        self.assertContains(res, "180.00 / 200")
        self.assertContains(res, "90.0%")

        api_res = self.client.get(
            reverse("api_student_result"),
            {"roll_number": "R-101", "exam_id": self.exam.id},
        )
        self.assertEqual(api_res.status_code, 200)
        payload = api_res.json()
        self.assertEqual(payload["status"], "PASS")
        self.assertEqual(payload["grade"], "A+")

    def test_authenticated_marks_entry_and_dashboard(self):
        self.assertRedirects(
            self.client.get(reverse("dashboard")),
            f"{reverse('login')}?next={reverse('dashboard')}",
        )
        self.client.force_login(self.admin)
        dash = self.client.get(reverse("dashboard"))
        self.assertEqual(dash.status_code, 200)
        self.assertContains(dash, "Aarav Sharma")

        post_res = self.client.post(
            reverse("exam_marks_entry", args=[self.exam.id]),
            {
                "class_id": self.cls.id,
                f"marks_{self.student_pass.id}_{self.math.id}": "95",
                f"marks_{self.student_pass.id}_{self.sci.id}": "90",
                f"marks_{self.student_fail.id}_{self.math.id}": "40",
                f"marks_{self.student_fail.id}_{self.sci.id}": "75",
            },
        )
        self.assertEqual(post_res.status_code, 302)
        updated = Result.objects.get(student=self.student_fail, exam=self.exam, subject=self.math)
        self.assertEqual(updated.marks_obtained, Decimal("40.00"))

    def test_all_admin_pages_and_csv_export(self):
        self.client.force_login(self.admin)
        urls = [
            reverse("subject_list"),
            reverse("subject_edit", args=[self.math.id]),
            reverse("class_list"),
            reverse("class_edit", args=[self.cls.id]),
            reverse("student_list"),
            reverse("student_edit", args=[self.student_pass.id]),
            reverse("student_marksheet", args=[self.student_pass.id, self.exam.id]),
            reverse("exam_list"),
            reverse("exam_edit", args=[self.exam.id]),
            reverse("exam_marks_entry", args=[self.exam.id]),
        ]
        for url in urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, msg=f"Failed rendering {url}")

        csv_res = self.client.get(reverse("exam_export_csv", args=[self.exam.id]))
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn("text/csv", csv_res["Content-Type"])
        self.assertIn(b"R-101", csv_res.content)
