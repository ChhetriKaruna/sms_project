from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse


# HOME PAGE
def home(request):
    return HttpResponse("Home Page")


# LOGIN VIEW
def login_view(request):

    if request.method == "POST":

        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            login(request, user)

            # GET USER GROUPS (IMPORTANT DEBUG STEP)
            groups = user.groups.values_list('name', flat=True)
            print("USER:", user.username)
            print("GROUPS:", list(groups))

            # ROLE BASED REDIRECTION
            if 'Admin' in groups:
                return redirect('admin_dashboard')

            elif 'Teacher' in groups:
                return redirect('teacher_dashboard')

            elif 'Student' in groups:
                return redirect('student_dashboard')

            else:
                return HttpResponse("No role assigned to this user. Please contact admin.")

        else:
            return render(
                request,
                'sms_users/login.html',
                {'error': 'Invalid username or password'}
            )

    return render(request, 'sms_users/login.html')


# LOGOUT VIEW
def logout_view(request):
    logout(request)
    return redirect('login')


# ADMIN DASHBOARD
@login_required
def admin_dashboard(request):

    # OPTIONAL SAFETY CHECK
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    return render(request, 'sms_users/admin_dashboard.html')


# TEACHER DASHBOARD
@login_required
def teacher_dashboard(request):

    # OPTIONAL SAFETY CHECK
    if not request.user.groups.filter(name='Teacher').exists():
        return HttpResponse("Access Denied")

    return render(request, 'sms_users/teacher_dashboard.html')


# STUDENT DASHBOARD
@login_required
def student_dashboard(request):

    # OPTIONAL SAFETY CHECK
    if not request.user.groups.filter(name='Student').exists():
        return HttpResponse("Access Denied")

    return render(request, 'sms_users/student_dashboard.html')