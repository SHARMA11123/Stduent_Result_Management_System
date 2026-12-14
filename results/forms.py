from django import forms
from .models import AcademicClass, Exam, Student, Subject


class SubjectForm(forms.ModelForm):
    """Form for creating and updating academic subjects."""

    class Meta:
        model = Subject
        fields = ["code", "name", "max_marks", "pass_marks"]
        widgets = {
            "code": forms.TextInput(attrs={"placeholder": "e.g., CS101", "class": "form-input"}),
            "name": forms.TextInput(attrs={"placeholder": "e.g., Computer Science", "class": "form-input"}),
            "max_marks": forms.NumberInput(attrs={"min": 1, "class": "form-input"}),
            "pass_marks": forms.NumberInput(attrs={"min": 1, "class": "form-input"}),
        }


class AcademicClassForm(forms.ModelForm):
    """Form for creating a class and assigning subjects to it."""

    subjects = forms.ModelMultipleChoiceField(
        queryset=Subject.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )

    class Meta:
        model = AcademicClass
        fields = ["name", "section", "academic_year", "subjects"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g., Grade 10", "class": "form-input"}),
            "section": forms.TextInput(attrs={"placeholder": "e.g., A", "class": "form-input"}),
            "academic_year": forms.TextInput(attrs={"placeholder": "e.g., 2026-27", "class": "form-input"}),
        }


class StudentForm(forms.ModelForm):
    """Form for enrolling and editing students."""

    class Meta:
        model = Student
        fields = ["roll_number", "full_name", "email", "date_of_birth", "academic_class"]
        widgets = {
            "roll_number": forms.TextInput(attrs={"placeholder": "e.g., STU-2026-001", "class": "form-input"}),
            "full_name": forms.TextInput(attrs={"placeholder": "Full name", "class": "form-input"}),
            "email": forms.EmailInput(attrs={"placeholder": "student@example.edu", "class": "form-input"}),
            "date_of_birth": forms.DateInput(attrs={"type": "date", "class": "form-input"}),
            "academic_class": forms.Select(attrs={"class": "form-input"}),
        }


class ExamForm(forms.ModelForm):
    """Form for creating and managing examination sessions."""

    class Meta:
        model = Exam
        fields = ["title", "term", "exam_date", "is_published"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g., Final Examination", "class": "form-input"}),
            "term": forms.TextInput(attrs={"placeholder": "e.g., Term 2", "class": "form-input"}),
            "exam_date": forms.DateInput(attrs={"type": "date", "class": "form-input"}),
            "is_published": forms.CheckboxInput(attrs={"class": "form-checkbox"}),
        }
