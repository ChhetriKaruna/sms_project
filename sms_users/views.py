from django.shortcuts import render, redirect,get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from .models import Student, Program, Semester,Teacher,Qualification,Course,Enrollment
from django.db.models import Count
from django.contrib.auth.models import User, Group
from django.contrib import messages
from .models import TeacherAssignment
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

def teacher_list(request):
    teachers = Teacher.objects.select_related("user").all()
    return render(
        request,
        'sms_users/teacher_list.html',
        {'teachers': teachers}
    )

@login_required
def add_teacher(request):

    if request.method == "POST":

        teacher_name = request.POST.get("teacher_name")
        username = request.POST.get("username")
        password = request.POST.get("password")
        gender = request.POST.get("gender")
        dob = request.POST.get("dob")
        email = request.POST.get("email")
        phone = request.POST.get("phone")
        address = request.POST.get("address")

        # Check if username already exists
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return render(request, "sms_users/add_teacher.html")

        # Check if email already exists
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists.")
            return render(request, "sms_users/add_teacher.html")

        # Create Django User
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        # Add user to Teacher group
        teacher_group, created = Group.objects.get_or_create(name="Teacher")
        user.groups.add(teacher_group)

        # Create Teacher record
        Teacher.objects.create(
            user=user,
            teacher_name=teacher_name,
            gender=gender,
            dob=dob,
            email=email,
            phone=phone,
            address=address,
        )

        messages.success(request, "Teacher added successfully.")

        return redirect("teacher_list")

    return render(request, "sms_users/add_teacher.html")

@login_required
def edit_teacher(request, teacher_id):

    teacher = Teacher.objects.get(teacher_id=teacher_id)
    user = teacher.user

    if request.method == "POST":

        teacher_name = request.POST.get("teacher_name")
        username = request.POST.get("username")
        password = request.POST.get("password")
        gender = request.POST.get("gender")
        dob = request.POST.get("dob")
        email = request.POST.get("email")
        phone = request.POST.get("phone")
        address = request.POST.get("address")

        # Check username
        if User.objects.exclude(id=user.id).filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return render(request, "sms_users/edit_teacher.html", {
                "teacher": teacher
            })

        # Check email
        if User.objects.exclude(id=user.id).filter(email=email).exists():
            messages.error(request, "Email already exists.")
            return render(request, "sms_users/edit_teacher.html", {
                "teacher": teacher
            })

        # Update Teacher table
        teacher.teacher_name = teacher_name
        teacher.gender = gender
        teacher.dob = dob
        teacher.email = email
        teacher.phone = phone
        teacher.address = address
        teacher.save()

        # Update Django User
        user.username = username
        user.email = email

        # Update password only if entered
        if password.strip():
            user.set_password(password)

        user.save()

        messages.success(request, "Teacher updated successfully.")

        return redirect("teacher_list")

    return render(request, "sms_users/edit_teacher.html", {
        "teacher": teacher
    })
@login_required
def delete_teacher(request, teacher_id):

    teacher = get_object_or_404(Teacher, teacher_id=teacher_id)

    if request.method == "POST":

        user = teacher.user

        teacher.delete()

        if user:
            user.delete()

        messages.success(request, "Teacher deleted successfully.")

        return redirect("teacher_list")

    return render(
        request,
        "sms_users/delete_teacher.html",
        {
            "teacher": teacher
        }
    )

@login_required
def qualification_list(request, teacher_id):

    teacher = get_object_or_404(
        Teacher,
        teacher_id=teacher_id
    )

    qualifications = Qualification.objects.filter(
        teacher=teacher
    )

    return render(
        request,
        "sms_users/qualification_list.html",
        {
            "teacher": teacher,
            "qualifications": qualifications,
        }
    )
@login_required
def add_qualification(request, teacher_id):

    teacher = get_object_or_404(
        Teacher,
        teacher_id=teacher_id
    )

    if request.method == "POST":

        Qualification.objects.create(
            teacher=teacher,
            degree_name=request.POST.get("degree_name"),
            faculty=request.POST.get("faculty"),
            institution=request.POST.get("institution"),
            obtained_year=request.POST.get("obtained_year"),
            gpa=request.POST.get("gpa"),
        )

        messages.success(request, "Qualification added successfully.")

        return redirect(
            "qualification_list",
            teacher_id=teacher.teacher_id
        )

    return render(
        request,
        "sms_users/add_qualification.html",
        {
            "teacher": teacher
        }
    )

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

    print("Logged in user:", request.user)

    teacher = Teacher.objects.filter(user=request.user).first()

    print("Teacher:", teacher)

    if teacher is None:
        return HttpResponse("Teacher profile not found")

    qualifications = Qualification.objects.filter(teacher=teacher)

    return render(
        request,
        "sms_users/teacher_profile.html",
        {
            "teacher": teacher,
            "qualifications": qualifications,
        },
    )

@login_required
def teacher_courses(request):
    teacher = Teacher.objects.filter(user=request.user).first()

    courses = Course.objects.filter(teacher=teacher)  # if relation exists

    return render(request, "sms_users/teacher_courses.html", {
        "courses": courses
    })