from decimal import Decimal
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


def calculate_grade(percentage: float) -> str:
    """Return letter grade for a given percentage score."""
    if percentage >= 90:
        return "A+"
    if percentage >= 80:
        return "A"
    if percentage >= 70:
        return "B+"
    if percentage >= 60:
        return "B"
    if percentage >= 50:
        return "C"
    if percentage >= 35:
        return "D"
    return "F"


def calculate_division(percentage: float, passed_all: bool) -> str:
    """Return academic division label based on pass status and percentage."""
    if not passed_all:
        return "Needs Improvement"
    if percentage >= 75:
        return "Distinction"
    if percentage >= 60:
        return "First Division"
    if percentage >= 50:
        return "Second Division"
    return "Pass"


class Subject(models.Model):
    """Academic subject with configurable maximum and passing marks."""

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=120)
    max_marks = models.PositiveIntegerField(default=100, validators=[MinValueValidator(1)])
    pass_marks = models.PositiveIntegerField(default=35, validators=[MinValueValidator(1)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["code"]

    def clean(self) -> None:
        if self.pass_marks > self.max_marks:
            raise ValidationError("Pass marks cannot exceed maximum marks.")

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class AcademicClass(models.Model):
    """Class or cohort grouping students and assigned subjects."""

    name = models.CharField(max_length=80)
    section = models.CharField(max_length=20, default="A")
    academic_year = models.CharField(max_length=20, default="2026-27")
    subjects = models.ManyToManyField(Subject, through="ClassSubject", related_name="classes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name", "section"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "section", "academic_year"],
                name="unique_class_section_year",
            )
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.section}) - {self.academic_year}"


class ClassSubject(models.Model):
    """Join table mapping subjects taught in a specific class."""

    academic_class = models.ForeignKey(AcademicClass, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["academic_class", "subject"],
                name="unique_class_subject",
            )
        ]

    def __str__(self) -> str:
        return f"{self.academic_class} -> {self.subject.code}"


class Student(models.Model):
    """Enrolled student belonging to an academic class."""

    roll_number = models.CharField(max_length=30, unique=True, db_index=True)
    full_name = models.CharField(max_length=120)
    email = models.EmailField(blank=True)
    date_of_birth = models.DateField()
    academic_class = models.ForeignKey(
        AcademicClass,
        on_delete=models.PROTECT,
        related_name="students",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["roll_number"]

    def __str__(self) -> str:
        return f"{self.roll_number} - {self.full_name}"


class Exam(models.Model):
    """Examination session that can be published for student lookup."""

    title = models.CharField(max_length=120)
    term = models.CharField(max_length=60, default="Regular")
    exam_date = models.DateField()
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-exam_date", "title"]

    def __str__(self) -> str:
        return f"{self.title} ({self.term})"


class Result(models.Model):
    """Marks scored by a student in a subject for a specific exam."""

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="results")
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="results")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="results")
    marks_obtained = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    remarks = models.CharField(max_length=150, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["subject__code"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "exam", "subject"],
                name="unique_student_exam_subject",
            )
        ]

    def clean(self) -> None:
        if self.subject_id and self.marks_obtained is not None:
            if self.marks_obtained > Decimal(self.subject.max_marks):
                raise ValidationError(
                    f"Marks ({self.marks_obtained}) cannot exceed max marks ({self.subject.max_marks})."
                )

    @property
    def percentage(self) -> float:
        if not self.subject.max_marks:
            return 0.0
        return round((float(self.marks_obtained) / self.subject.max_marks) * 100, 2)

    @property
    def grade(self) -> str:
        return calculate_grade(self.percentage)

    @property
    def is_pass(self) -> bool:
        return float(self.marks_obtained) >= self.subject.pass_marks

    def __str__(self) -> str:
        return f"{self.student.roll_number} | {self.exam.title} | {self.subject.code}: {self.marks_obtained}"
