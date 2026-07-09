from django.shortcuts import render, redirect,get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User, Group
from django.contrib import messages
from django.http import HttpResponse
from .models import Student, Program, Semester,Teacher,Qualification,Course,Enrollment
from .forms import CreateAccountForm, ResetPasswordForm
from django.db.models import Count

# HOME PAGE
def home(request):
    context = {
        'total_students': Student.objects.count(),
        'total_teachers': Teacher.objects.count(),
        'total_courses': Course.objects.count(),
        'total_programs': Program.objects.count(),
    }
    return render(request, 'sms_users/home.html', context)


# LOGIN VIEW
def login_view(request):

    # Already logged in — send to their dashboard
    if request.user.is_authenticated:
        groups = request.user.groups.values_list('name', flat=True)
        if 'Admin' in groups:
            return redirect('admin_dashboard')
        elif 'Teacher' in groups:
            return redirect('teacher_dashboard')
        elif 'Student' in groups:
            return redirect('student_dashboard')

    # Role passed from the landing page cards (e.g. ?role=Admin)
    role = request.GET.get('role', '').strip()
    valid_roles = ('Admin', 'Teacher', 'Student')
    if role not in valid_roles:
        role = ''   # ignore unknown/tampered values

    if request.method == "POST":

        username = request.POST.get('username')
        password = request.POST.get('password')
        role     = request.POST.get('role', '').strip()
        if role not in valid_roles:
            role = ''

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            groups = list(user.groups.values_list('name', flat=True))

            # Role-specific validation: if a role was selected, the user MUST belong to it
            if role and role not in groups:
                role_icons = {'Admin': '🛡️', 'Teacher': '👨‍🏫', 'Student': '🎓'}
                return render(
                    request,
                    'sms_users/login.html',
                    {
                        'error': f'These credentials are not authorised for {role} login.',
                        'role': role,
                    }
                )

            login(request, user)

            # Role-based redirection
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
                {'error': 'Invalid username or password', 'role': role}
            )

    return render(request, 'sms_users/login.html', {'role': role})


# LOGOUT VIEW
def logout_view(request):
    logout(request)
    return redirect('login')


# SESSION LOGOUT (called automatically when browser was closed without logout)
def session_logout(request):
    logout(request)
    return redirect('home')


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

@login_required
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


@login_required
def student_list(request):
    students = Student.objects.select_related('user').all()
    return render(request, 'sms_users/student_list.html', {'students': students})


@login_required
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



@login_required
def delete_student(request, student_id):
    student = Student.objects.get(student_id=student_id)
    
    if request.method == 'POST':
        student.delete()
        return redirect('student_list')
    
    return render(request, 'sms_users/delete_student.html', {'student': student})

@login_required
def teacher_list(request):
    teachers = Teacher.objects.select_related('user').all()
    return render(
        request,
        'sms_users/teacher_list.html',
        {'teachers': teachers}
    )
@login_required
def add_teacher(request):

    if request.method == 'POST':

        teacher_name = request.POST.get('teacher_name')
        gender = request.POST.get('gender')
        dob = request.POST.get('dob')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        address = request.POST.get('address')

        Teacher.objects.create(
            teacher_name=teacher_name,
            gender=gender,
            dob=dob,
            email=email,
            phone=phone,
            address=address,
        )

        return redirect('teacher_list')

    return render(request, 'sms_users/add_teacher.html')

@login_required
def edit_teacher(request, teacher_id):
    teacher = Teacher.objects.get(teacher_id=teacher_id)

    if request.method == 'POST':
        teacher.teacher_name = request.POST.get('teacher_name')
        teacher.gender = request.POST.get('gender')
        teacher.dob = request.POST.get('dob')
        teacher.email = request.POST.get('email')
        teacher.phone = request.POST.get('phone')
        teacher.address = request.POST.get('address')

        teacher.save()

        return redirect('teacher_list')

    return render(request,'sms_users/edit_teacher.html',{'teacher': teacher})

@login_required
def delete_teacher(request, teacher_id):
    teacher = Teacher.objects.get(teacher_id=teacher_id)

    if request.method == 'POST':
        teacher.delete()
        return redirect('teacher_list')

    return render(
        request,
        'sms_users/delete_teacher.html',
        {'teacher': teacher}
    )
@login_required
def qualification_list(request, teacher_id):
    teacher = Teacher.objects.get(teacher_id=teacher_id)
    qualifications = Qualification.objects.filter(teacher=teacher)

    return render(
        request,
        'sms_users/qualification_list.html',
        {
            'teacher': teacher,
            'qualifications': qualifications,
        }
    )
@login_required
def add_qualification(request, teacher_id):
    teacher = Teacher.objects.get(teacher_id=teacher_id)

    if request.method == 'POST':

        Qualification.objects.create(
            teacher=teacher,
            degree_name=request.POST.get('degree_name'),
            faculty=request.POST.get('faculty'),
            institution=request.POST.get('institution'),
            obtained_year=request.POST.get('obtained_year'),
            gpa=request.POST.get('gpa'),
        )

        return redirect('qualification_list', teacher_id=teacher.teacher_id)

    return render(
        request,
        'sms_users/add_qualification.html',
        {
            'teacher': teacher
        }
    )
@login_required
def edit_qualification(request, qualification_id):

    qualification = Qualification.objects.get(
        qualification_id=qualification_id
    )

    if request.method == "POST":

        qualification.degree_name = request.POST.get("degree_name")
        qualification.faculty = request.POST.get("faculty")
        qualification.institution = request.POST.get("institution")
        qualification.obtained_year = request.POST.get("obtained_year")
        qualification.gpa = request.POST.get("gpa")

        qualification.save()

        return redirect(
            'qualification_list',
            teacher_id=qualification.teacher.teacher_id
        )

    return render(
        request,
        'sms_users/edit_qualification.html',
        {
            'qualification': qualification
        }
    )
@login_required
def delete_qualification(request, qualification_id):

    qualification = Qualification.objects.get(
        qualification_id=qualification_id
    )

    teacher_id = qualification.teacher.teacher_id  # save before delete

    if request.method == "POST":
        qualification.delete()
        return redirect('qualification_list', teacher_id=teacher_id)

    return render(
        request,
        'sms_users/delete_qualification.html',
        {
            'qualification': qualification
        }
    )

@login_required
def report_dashboard(request):

    # 👨‍🏫 Teachers
    total_teachers = Teacher.objects.count()
    male_teachers = Teacher.objects.filter(gender="M").count()
    female_teachers = Teacher.objects.filter(gender="F").count()

    # 🎓 Students
    total_students = Student.objects.count()
    male_students = Student.objects.filter(gender="M").count()
    female_students = Student.objects.filter(gender="F").count()

    # 📚 Qualifications
    total_qualifications = Qualification.objects.count()

    # teachers with at least 1 qualification
    teachers_with_qual = Qualification.objects.values('teacher').distinct().count()
    no_qualification_teachers = total_teachers - teachers_with_qual

    # ================= percentages =================
    male_teacher_percent = (male_teachers / total_teachers * 100) if total_teachers else 0
    female_teacher_percent = (female_teachers / total_teachers * 100) if total_teachers else 0

    male_student_percent = (male_students / total_students * 100) if total_students else 0
    female_student_percent = (female_students / total_students * 100) if total_students else 0

    context = {
        "total_teachers": total_teachers,
        "total_students": total_students,
        "total_qualifications": total_qualifications,

        "male_teachers": male_teachers,
        "female_teachers": female_teachers,
        "male_students": male_students,
        "female_students": female_students,

        "male_teacher_percent": male_teacher_percent,
        "female_teacher_percent": female_teacher_percent,
        "male_student_percent": male_student_percent,
        "female_student_percent": female_student_percent,

        "no_qualification_teachers": no_qualification_teachers,
    }

    return render(request, "sms_users/report_dashboard.html", context)

@login_required
def teacher_profile(request):
    try:
        teacher = Teacher.objects.get(user=request.user)
    except Teacher.DoesNotExist:
        return HttpResponse("Teacher profile not found. Please contact admin.")
    qualifications = Qualification.objects.filter(teacher=teacher)
    return render(request, "sms_users/teacher_profile.html", {
        "teacher": teacher,
        "qualifications": qualifications
    })


# ==============================================================
# STUDENT ACCOUNT MANAGEMENT
# ==============================================================

@login_required
def create_student_account(request, student_id):
    """Admin creates a Django login account for a Student."""
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    student = get_object_or_404(Student, student_id=student_id)

    # Guard: prevent duplicate accounts
    if student.user is not None:
        messages.error(request, f"'{student.student_name}' already has a login account.")
        return redirect('student_list')

    form = CreateAccountForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = User.objects.create_user(
            username=form.cleaned_data['username'],
            password=form.cleaned_data['password'],
            email=student.email,
        )
        student_group, _ = Group.objects.get_or_create(name='Student')
        user.groups.add(student_group)
        student.user = user
        student.save()
        messages.success(request, f"Login account created successfully for {student.student_name}.")
        return redirect('student_list')

    return render(request, 'sms_users/create_account.html', {
        'form': form,
        'person_name': student.student_name,
        'role': 'Student',
    })


@login_required
def reset_student_password(request, student_id):
    """Admin resets the password of a Student's login account."""
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    student = get_object_or_404(Student, student_id=student_id)
    if student.user is None:
        messages.error(request, f"'{student.student_name}' has no login account.")
        return redirect('student_list')

    form = ResetPasswordForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        student.user.set_password(form.cleaned_data['new_password'])
        student.user.save()
        messages.success(request, f"Password reset successfully for {student.student_name}.")
        return redirect('student_list')

    return render(request, 'sms_users/reset_password.html', {
        'form': form,
        'person_name': student.student_name,
        'role': 'Student',
    })


@login_required
def toggle_student_account(request, student_id):
    """Admin enables or disables a Student's login account."""
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    student = get_object_or_404(Student, student_id=student_id)
    if student.user is None:
        messages.error(request, f"'{student.student_name}' has no login account.")
        return redirect('student_list')

    if request.method == 'POST':
        user = student.user
        user.is_active = not user.is_active
        user.save()
        state = "enabled" if user.is_active else "disabled"
        messages.success(request, f"Account for {student.student_name} has been {state}.")

    return redirect('student_list')


# ==============================================================
# TEACHER ACCOUNT MANAGEMENT
# ==============================================================

@login_required
def create_teacher_account(request, teacher_id):
    """Admin creates a Django login account for a Teacher."""
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    teacher = get_object_or_404(Teacher, teacher_id=teacher_id)

    # Guard: prevent duplicate accounts
    if teacher.user is not None:
        messages.error(request, f"'{teacher.teacher_name}' already has a login account.")
        return redirect('teacher_list')

    form = CreateAccountForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = User.objects.create_user(
            username=form.cleaned_data['username'],
            password=form.cleaned_data['password'],
            email=teacher.email,
        )
        teacher_group, _ = Group.objects.get_or_create(name='Teacher')
        user.groups.add(teacher_group)
        teacher.user = user
        teacher.save()
        messages.success(request, f"Login account created successfully for {teacher.teacher_name}.")
        return redirect('teacher_list')

    return render(request, 'sms_users/create_account.html', {
        'form': form,
        'person_name': teacher.teacher_name,
        'role': 'Teacher',
    })


@login_required
def reset_teacher_password(request, teacher_id):
    """Admin resets the password of a Teacher's login account."""
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    teacher = get_object_or_404(Teacher, teacher_id=teacher_id)
    if teacher.user is None:
        messages.error(request, f"'{teacher.teacher_name}' has no login account.")
        return redirect('teacher_list')

    form = ResetPasswordForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        teacher.user.set_password(form.cleaned_data['new_password'])
        teacher.user.save()
        messages.success(request, f"Password reset successfully for {teacher.teacher_name}.")
        return redirect('teacher_list')

    return render(request, 'sms_users/reset_password.html', {
        'form': form,
        'person_name': teacher.teacher_name,
        'role': 'Teacher',
    })


@login_required
def toggle_teacher_account(request, teacher_id):
    """Admin enables or disables a Teacher's login account."""
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    teacher = get_object_or_404(Teacher, teacher_id=teacher_id)
    if teacher.user is None:
        messages.error(request, f"'{teacher.teacher_name}' has no login account.")
        return redirect('teacher_list')

    if request.method == 'POST':
        user = teacher.user
        user.is_active = not user.is_active
        user.save()
        state = "enabled" if user.is_active else "disabled"
        messages.success(request, f"Account for {teacher.teacher_name} has been {state}.")

    return redirect('teacher_list')