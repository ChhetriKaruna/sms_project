from django.urls import path
from . import views

urlpatterns = [


    path('login/', views.login_view, name='login'),

    path('logout/', views.logout_view, name='logout'),
    path('session-logout/', views.session_logout, name='session_logout'),
    path('', views.home, name='home'),
    path(
        'admin-dashboard/',
        views.admin_dashboard,
        name='admin_dashboard'
    ),

    path(
        'teacher-dashboard/',
        views.teacher_dashboard,
        name='teacher_dashboard'
    ),

    path(
        'student-dashboard/',
        views.student_dashboard,
        name='student_dashboard'
    ),
    path('student/profile/', views.student_profile_page, name='student_profile_page'),
    path('student/my-courses/', views.student_courses_page, name='student_courses_page'),
    path('student/attendance/', views.student_attendance_page, name='student_attendance_page'),
    path('student/marks/', views.student_marks_page, name='student_marks_page'),
    path(
        'students/add/', 
        views.add_student,
        name='add_student'
    ),
    path(
        'students/',
        views.student_list,
        name='student_list'
    ),
    path(
        'students/edit/<int:student_id>/',
        views.edit_student,
        name='edit_student'
    ),
    path(
        'students/delete/<int:student_id>/',
        views.delete_student,
        name='delete_student'
 
    ),
    path('teachers/', views.teacher_list, name='teacher_list'),
path('teachers/add/', views.add_teacher, name='add_teacher'),
path('teachers/edit/<int:teacher_id>/', views.edit_teacher, name='edit_teacher'),
path('teachers/delete/<int:teacher_id>/', views.delete_teacher, name='delete_teacher'),

path(
    'teachers/<int:teacher_id>/qualifications/',
    views.qualification_list,
    name='qualification_list'
),

path(
    'teachers/<int:teacher_id>/qualifications/add/',
    views.add_qualification,
    name='add_qualification'
),

path(
    'qualifications/edit/<int:qualification_id>/',
    views.edit_qualification,
    name='edit_qualification'
),

path(
    'qualifications/delete/<int:qualification_id>/',
    views.delete_qualification,
    name='delete_qualification'
),
path('report/', views.report_dashboard, name='report_dashboard'),
path('courses/', views.course_list, name='course_list'),
path('courses/add/', views.add_course, name='add_course'),
path('courses/edit/<int:course_id>/', views.edit_course, name='edit_course'),
path('courses/delete/<int:course_id>/', views.delete_course, name='delete_course'),
path('enrollments/', views.enrollment_list, name='enrollment_list'),
path('enrollments/add/', views.add_enrollment, name='add_enrollment'),
path('enrollments/delete/<int:enrollment_id>/', views.delete_enrollment, name='delete_enrollment'),
# AJAX endpoints for dependent dropdowns on the enrollment form
path('ajax/get-program-semesters/', views.ajax_get_program_semesters, name='ajax_get_program_semesters'),
path('ajax/get-semester-courses/', views.ajax_get_semester_courses, name='ajax_get_semester_courses'),
path("teacher-profile/", views.teacher_profile, name="teacher_profile"),
path("teacher-courses/", views.teacher_courses, name="teacher_courses"),
path("teacher-courses/<int:assignment_id>/", views.teacher_course_detail, name="teacher_course_detail"),
path("teacher-attendance/", views.teacher_attendance, name="teacher_attendance"),
path("teacher-marks/", views.teacher_marks, name="teacher_marks"),
path('assignments/', views.teacher_assignment_list, name='teacher_assignment_list'),
path('assignments/add/', views.add_teacher_assignment, name='add_teacher_assignment'),
path('assignments/delete/<int:assignment_id>/', views.delete_teacher_assignment, name='delete_teacher_assignment'),
# ------ STUDENT ACCOUNT MANAGEMENT ------
path('students/<int:student_id>/promote/', views.promote_student, name='promote_student'),
    path('students/<int:student_id>/create-account/', views.create_student_account, name='create_student_account'),
path('students/<int:student_id>/reset-password/', views.reset_student_password, name='reset_student_password'),
path('students/<int:student_id>/toggle-account/', views.toggle_student_account, name='toggle_student_account'),

# ------ TEACHER ACCOUNT MANAGEMENT ------
path('teachers/<int:teacher_id>/create-account/', views.create_teacher_account, name='create_teacher_account'),
path('teachers/<int:teacher_id>/reset-password/', views.reset_teacher_password, name='reset_teacher_password'),
path('teachers/<int:teacher_id>/toggle-account/', views.toggle_teacher_account, name='toggle_teacher_account'),]
