from django.contrib import admin
from .models import Program, Semester, Course, Student, Teacher, Qualification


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


class QualificationInline(admin.TabularInline):
    model = Qualification
    extra = 0
    fields = ("degree_name", "faculty", "institution", "obtained_year", "gpa")


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ("teacher_id", "teacher_name", "gender", "dob", "email", "phone", "address")
    list_filter = ("gender",)
    search_fields = ("teacher_name", "email", "phone")
    inlines = [QualificationInline]


@admin.register(Qualification)
class QualificationAdmin(admin.ModelAdmin):
    list_display = ("qualification_id", "teacher", "degree_name", "faculty", "institution", "obtained_year", "gpa")
    list_filter = ("faculty", "obtained_year")
    search_fields = ("teacher__teacher_name", "degree_name", "institution")
