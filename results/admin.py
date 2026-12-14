from django.contrib import admin
from .models import AcademicClass, ClassSubject, Exam, Result, Student, Subject


class ClassSubjectInline(admin.TabularInline):
    model = ClassSubject
    extra = 1


@admin.register(AcademicClass)
class AcademicClassAdmin(admin.ModelAdmin):
    list_display = ("name", "section", "academic_year", "created_at")
    search_fields = ("name", "section", "academic_year")
    inlines = [ClassSubjectInline]


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "max_marks", "pass_marks")
    search_fields = ("code", "name")


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("roll_number", "full_name", "academic_class", "date_of_birth")
    list_filter = ("academic_class",)
    search_fields = ("roll_number", "full_name", "email")


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ("title", "term", "exam_date", "is_published")
    list_filter = ("is_published", "term")


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ("student", "exam", "subject", "marks_obtained", "updated_at")
    list_filter = ("exam", "subject")
    search_fields = ("student__roll_number", "student__full_name")
