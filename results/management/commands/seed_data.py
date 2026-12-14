from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from results.models import AcademicClass, ClassSubject, Exam, Result, Student, Subject


class Command(BaseCommand):
    help = "Seed demo admin account, classes, subjects, students, exams, and sample marks."

    def handle(self, *args, **options):
        user_model = get_user_model()
        if not user_model.objects.filter(username="admin").exists():
            user_model.objects.create_superuser("admin", "admin@example.edu", "admin123")
            self.stdout.write(self.style.SUCCESS("Created demo superuser: admin / admin123"))

        subjects_data = [
            ("MATH101", "Mathematics", 100, 35),
            ("SCI102", "Science", 100, 35),
            ("ENG103", "English Literature", 100, 35),
            ("CS104", "Computer Science", 100, 35),
            ("HIST105", "World History", 100, 35),
        ]
        subjects = {}
        for code, name, max_m, pass_m in subjects_data:
            sub, _ = Subject.objects.get_or_create(
                code=code,
                defaults={"name": name, "max_marks": max_m, "pass_marks": pass_m},
            )
            subjects[code] = sub

        cls_a, _ = AcademicClass.objects.get_or_create(
            name="Grade 10", section="A", academic_year="2026-27"
        )
        cls_b, _ = AcademicClass.objects.get_or_create(
            name="Grade 10", section="B", academic_year="2026-27"
        )

        for cls in (cls_a, cls_b):
            for sub in subjects.values():
                ClassSubject.objects.get_or_create(academic_class=cls, subject=sub)

        students_data = [
            ("STU-2026-001", "Aarav Sharma", "aarav@example.edu", date(2010, 4, 12), cls_a),
            ("STU-2026-002", "Priya Nair", "priya@example.edu", date(2010, 7, 25), cls_a),
            ("STU-2026-003", "Rohan Verma", "rohan@example.edu", date(2010, 2, 19), cls_a),
            ("STU-2026-004", "Ananya Patel", "ananya@example.edu", date(2010, 11, 3), cls_b),
            ("STU-2026-005", "Kabir Mehta", "kabir@example.edu", date(2010, 9, 14), cls_b),
        ]
        students = {}
        for roll, full_name, email, dob, cls in students_data:
            st, _ = Student.objects.get_or_create(
                roll_number=roll,
                defaults={
                    "full_name": full_name,
                    "email": email,
                    "date_of_birth": dob,
                    "academic_class": cls,
                },
            )
            students[roll] = st

        midterm, _ = Exam.objects.get_or_create(
            title="Mid-Term Examination",
            term="Term 1",
            defaults={"exam_date": date(2026, 9, 15), "is_published": True},
        )
        final_exam, _ = Exam.objects.get_or_create(
            title="Annual Examination",
            term="Term 2",
            defaults={"exam_date": date(2026, 12, 1), "is_published": True},
        )

        sample_marks = {
            "STU-2026-001": {"MATH101": 94, "SCI102": 89, "ENG103": 85, "CS104": 97, "HIST105": 82},
            "STU-2026-002": {"MATH101": 88, "SCI102": 92, "ENG103": 90, "CS104": 91, "HIST105": 86},
            "STU-2026-003": {"MATH101": 28, "SCI102": 54, "ENG103": 62, "CS104": 71, "HIST105": 48},
            "STU-2026-004": {"MATH101": 79, "SCI102": 84, "ENG103": 88, "CS104": 83, "HIST105": 77},
            "STU-2026-005": {"MATH101": 65, "SCI102": 59, "ENG103": 70, "CS104": 68, "HIST105": 61},
        }

        for roll, marks_by_code in sample_marks.items():
            st = students[roll]
            for code, score in marks_by_code.items():
                Result.objects.get_or_create(
                    student=st,
                    exam=midterm,
                    subject=subjects[code],
                    defaults={"marks_obtained": Decimal(str(score))},
                )
                Result.objects.get_or_create(
                    student=st,
                    exam=final_exam,
                    subject=subjects[code],
                    defaults={"marks_obtained": Decimal(str(min(100, score + 2)))},
                )

        self.stdout.write(self.style.SUCCESS("Seeded classes, subjects, students, exams, and sample results."))
