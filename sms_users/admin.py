from django.contrib import admin
from .models import Program, Semester, Course, Student


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ("program_id", "program_name")
    search_fields = ("program_name",)


@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = ("semester_id", "semester_no", "program")
    list_filter = ("program",)
    search_fields = ("program__program_name",)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("course_id", "course_code", "course_name", "program", "semester")
    list_filter = ("program", "semester")
    search_fields = ("course_code", "course_name")


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("student_id", "student_name", "gender", "dob", "email", "phone", "program", "semester","address")
    list_filter = ("program", "semester", "gender")
    search_fields = ("student_name", "email", "phone", "address")
