from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from .models import Student, Program, Semester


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

def add_student(request):
    programs = Program.objects.all()
    semesters = Semester.objects.all()
    
    if request.method == 'POST':
        student_name = request.POST.get('student_name')
        gender = request.POST.get('gender')
        dob = request.POST.get('dob')  
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        program_id = request.POST.get('program')
        semester_id = request.POST.get('semester')

        Student.objects.create(
            student_name=student_name,
            gender=gender,
            dob=dob,
            email=email,
            phone=phone,
            address=address,
            program_id=program_id,
            semester_id=semester_id,
        )
        return redirect('admin_dashboard')
    
    return render (request, 'sms_users/add_student.html', {'programs': programs, 'semesters': semesters})


def student_list(request):
    students = Student.objects.all()
    return render(request, 'sms_users/student_list.html', {'students': students})


def edit_student(request, student_id):
    student = Student.objects.get(student_id=student_id)
    programs = Program.objects.all()
    semesters = Semester.objects.all()

    if request.method == 'POST':
        student.student_name = request.POST.get('student_name')
        student.gender = request.POST.get('gender')
        student.dob = request.POST.get('dob')
        student.email = request.POST.get('email')
        student.phone = request.POST.get('phone')
        student.address = request.POST.get('address')
        student.program_id = request.POST.get('program')
        student.semester_id = request.POST.get('semester')
        student.save()
        return redirect('student_list')
    
    return render(request, 'sms_users/edit_student.html', {'student': student, 'programs': programs, 'semesters': semesters})



def delete_student(request, student_id):
    student = Student.objects.get(student_id=student_id)
    
    if request.method == 'POST':
        student.delete()
        return redirect('student_list')
    
    return render(request, 'sms_users/delete_student.html', {'student': student})