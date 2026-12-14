from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("api/result/", views.api_student_result, name="api_student_result"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("subjects/", views.subject_list, name="subject_list"),
    path("subjects/<int:pk>/edit/", views.subject_edit, name="subject_edit"),
    path("subjects/<int:pk>/delete/", views.subject_delete, name="subject_delete"),
    path("classes/", views.class_list, name="class_list"),
    path("classes/<int:pk>/edit/", views.class_edit, name="class_edit"),
    path("classes/<int:pk>/delete/", views.class_delete, name="class_delete"),
    path("students/", views.student_list, name="student_list"),
    path("students/<int:pk>/edit/", views.student_edit, name="student_edit"),
    path("students/<int:pk>/delete/", views.student_delete, name="student_delete"),
    path(
        "students/<int:pk>/marksheet/<int:exam_id>/",
        views.student_marksheet,
        name="student_marksheet",
    ),
    path("exams/", views.exam_list, name="exam_list"),
    path("exams/<int:pk>/edit/", views.exam_edit, name="exam_edit"),
    path("exams/<int:pk>/toggle/", views.exam_toggle_publish, name="exam_toggle_publish"),
    path("exams/<int:pk>/delete/", views.exam_delete, name="exam_delete"),
    path("exams/<int:exam_id>/marks/", views.exam_marks_entry, name="exam_marks_entry"),
    path("exams/<int:exam_id>/export/", views.exam_export_csv, name="exam_export_csv"),
]
