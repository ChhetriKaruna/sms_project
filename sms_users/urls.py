from django.urls import path
from . import views

urlpatterns = [


    path('login/', views.login_view, name='login'),

    path('logout/', views.logout_view, name='logout'),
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
]