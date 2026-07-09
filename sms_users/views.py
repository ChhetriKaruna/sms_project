from datetime import date

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from .models import Student, Program, Semester, Teacher, Qualification, Course, Enrollment, Attendance
from django.db import IntegrityError
from django.db.models import Count, Q
from django.contrib.auth.models import User, Group
from django.contrib import messages
from .models import TeacherAssignment
from .forms import CourseForm, EnrollmentForm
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

    total_assignments = TeacherAssignment.objects.count()
    total_students = Student.objects.count()
    total_teachers = Teacher.objects.count()
    total_courses = Course.objects.count()
    total_enrollments = Enrollment.objects.count()

    return render(request, 'sms_users/admin_dashboard.html', {
        'total_assignments': total_assignments,
        'total_students': total_students,
        'total_teachers': total_teachers,
        'total_courses': total_courses,
        'total_enrollments': total_enrollments,
    })


# TEACHER ASSIGNMENTS (ADMIN)
@login_required
def teacher_assignment_list(request):
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    assignments = TeacherAssignment.objects.select_related(
        'teacher',
        'course__program',
        'course__semester'
    ).all()

    return render(request, 'sms_users/teacher_assignment_list.html', {
        'assignments': assignments
    })


@login_required
def add_teacher_assignment(request):
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    teachers = Teacher.objects.all()
    courses = Course.objects.all()

    if request.method == 'POST':
        teacher_id = request.POST.get('teacher')
        course_id = request.POST.get('course')

        if teacher_id and course_id:
            teacher = get_object_or_404(Teacher, teacher_id=teacher_id)
            course = get_object_or_404(Course, course_id=course_id)

            try:
                TeacherAssignment.objects.create(
                    teacher=teacher,
                    course=course
                )
                messages.success(request, 'Teacher assigned to course successfully.')
                return redirect('teacher_assignment_list')
            except Exception:
                messages.error(request, 'This teacher is already assigned to that course.')

    return render(request, 'sms_users/add_teacher_assignment.html', {
        'teachers': teachers,
        'courses': courses,
    })


@login_required
def delete_teacher_assignment(request, assignment_id):
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    assignment = get_object_or_404(TeacherAssignment, assign_id=assignment_id)

    if request.method == 'POST':
        assignment.delete()
        messages.success(request, 'Teacher assignment removed.')
        return redirect('teacher_assignment_list')

    return render(request, 'sms_users/delete_teacher_assignment.html', {
        'assignment': assignment
    })


@login_required
def enrollment_list(request):
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    enrollments = Enrollment.objects.select_related(
        'student',
        'course__program',
        'course__semester'
    ).all()

    return render(request, 'sms_users/enrollment_list.html', {
        'enrollments': enrollments
    })


@login_required
def add_enrollment(request):
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    form = EnrollmentForm(request.POST or None, initial={'enroll_date': date.today()})

    if request.method == 'POST':
        if form.is_valid():
            try:
                form.save()
                messages.success(request, 'Student enrolled successfully.')
                return redirect('enrollment_list')
            except IntegrityError:
                messages.error(request, 'This student is already enrolled in the selected course.')

    return render(request, 'sms_users/add_enrollment.html', {
        'form': form,
    })


@login_required
def delete_enrollment(request, enrollment_id):
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    enrollment = get_object_or_404(Enrollment, enroll_id=enrollment_id)

    if request.method == 'POST':
        enrollment.delete()
        messages.success(request, 'Enrollment removed successfully.')
        return redirect('enrollment_list')

    return render(request, 'sms_users/delete_enrollment.html', {
        'enrollment': enrollment,
    })


@login_required
def course_list(request):
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    courses = Course.objects.select_related('program', 'semester').all()
    q = request.GET.get('q', '').strip()
    program_id = request.GET.get('program')
    semester_id = request.GET.get('semester')

    if q:
        courses = courses.filter(
            Q(course_code__icontains=q) | Q(course_name__icontains=q)
        )
    if program_id:
        courses = courses.filter(program_id=program_id)
    if semester_id:
        courses = courses.filter(semester_id=semester_id)

    programs = Program.objects.all()
    semesters = Semester.objects.all()

    return render(request, 'sms_users/course_list.html', {
        'courses': courses,
        'programs': programs,
        'semesters': semesters,
        'q': q,
        'selected_program': program_id,
        'selected_semester': semester_id,
    })


@login_required
def add_course(request):
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    form = CourseForm(request.POST or None)

    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, 'Course added successfully.')
            return redirect('course_list')

    return render(request, 'sms_users/add_course.html', {
        'form': form,
    })


@login_required
def edit_course(request, course_id):
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    course = get_object_or_404(Course, course_id=course_id)
    form = CourseForm(request.POST or None, instance=course)

    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, 'Course updated successfully.')
            return redirect('course_list')

    return render(request, 'sms_users/edit_course.html', {
        'form': form,
        'course': course,
    })


@login_required
def delete_course(request, course_id):
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    course = get_object_or_404(Course, course_id=course_id)

    if request.method == 'POST':
        course.delete()
        messages.success(request, 'Course deleted successfully.')
        return redirect('course_list')

    return render(request, 'sms_users/delete_course.html', {
        'course': course,
    })


# TEACHER DASHBOARD
@login_required
def teacher_dashboard(request):

    # OPTIONAL SAFETY CHECK
    if not request.user.groups.filter(name='Teacher').exists():
        return HttpResponse("Access Denied")

    teacher = Teacher.objects.filter(user=request.user).first()
    total_courses = TeacherAssignment.objects.filter(
        teacher=teacher,
        is_active=True
    ).count() if teacher else 0

    return render(request, 'sms_users/teacher_dashboard.html', {
        'total_courses': total_courses
    })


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
    students = Student.objects.all()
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
        'sms_users/delete_teacher.html',
        {'teacher': teacher}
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
def teacher_attendance(request):
    if not request.user.groups.filter(name='Teacher').exists():
        return HttpResponse("Access Denied")

    teacher = Teacher.objects.filter(user=request.user).first()
    assignments = []
    if teacher:
        assignments = TeacherAssignment.objects.filter(
            teacher=teacher,
            is_active=True
        ).select_related('course__program', 'course__semester')

    selected_course = None
    selected_course_id = request.POST.get('course') or request.GET.get('course')
    selected_date = request.POST.get('attendance_date') or request.GET.get('attendance_date') or str(date.today())

    if assignments and not selected_course_id:
        selected_course_id = str(assignments[0].course_id)

    if selected_course_id:
        selected_course = Course.objects.filter(course_id=selected_course_id).first()

    attendance_rows = []
    if selected_course:
        enrollments = Enrollment.objects.filter(course=selected_course).select_related('student')
        for enrollment in enrollments:
            attendance = Attendance.objects.filter(enroll=enrollment, att_date=selected_date).first()
            attendance_rows.append({
                'enrollment': enrollment,
                'status': attendance.status if attendance else '',
                'remarks': attendance.remarks if attendance else '',
            })

    if request.method == 'POST':
        course_id = request.POST.get('course')
        att_date = request.POST.get('attendance_date')
        course = Course.objects.filter(course_id=course_id).first() if course_id else None

        if course:
            enrollments = Enrollment.objects.filter(course=course).select_related('student')
            for enrollment in enrollments:
                status = request.POST.get(f'status_{enrollment.enroll_id}')
                remarks = request.POST.get(f'remarks_{enrollment.enroll_id}', '')
                if status:
                    Attendance.objects.update_or_create(
                        enroll=enrollment,
                        att_date=att_date,
                        defaults={'status': status, 'remarks': remarks}
                    )
            messages.success(request, 'Attendance saved successfully.')
            return redirect('teacher_attendance')

    return render(request, 'sms_users/teacher_attendance.html', {
        'assignments': assignments,
        'selected_course': selected_course,
        'selected_date': selected_date,
        'attendance_rows': attendance_rows,
    })

@login_required
def teacher_marks(request):
    if not request.user.groups.filter(name='Teacher').exists():
        return HttpResponse("Access Denied")

    teacher = Teacher.objects.filter(user=request.user).first()
    assignments = []
    if teacher:
        assignments = TeacherAssignment.objects.filter(
            teacher=teacher,
            is_active=True
        ).select_related('course__program', 'course__semester')

    selected_course = None
    selected_course_id = request.POST.get('course') or request.GET.get('course')
    selected_exam = request.POST.get('exam_type') or request.GET.get('exam_type') or 'MID'

    if assignments and not selected_course_id:
        selected_course_id = str(assignments[0].course_id)

    if selected_course_id:
        selected_course = Course.objects.filter(course_id=selected_course_id).first()

    marks_rows = []
    if selected_course:
        enrollments = Enrollment.objects.filter(course=selected_course).select_related('student')
        for enrollment in enrollments:
            mark = enrollment.marks_set.filter(exam_type=selected_exam).first() if hasattr(enrollment, 'marks_set') else None
            marks_rows.append({
                'enrollment': enrollment,
                'marks_obtained': mark.marks_obtained if mark else '',
                'total_marks': mark.total_marks if mark else '',
            })

    if request.method == 'POST':
        course_id = request.POST.get('course')
        exam_type = request.POST.get('exam_type')
        course = Course.objects.filter(course_id=course_id).first() if course_id else None

        if course:
            enrollments = Enrollment.objects.filter(course=course).select_related('student')
            for enrollment in enrollments:
                obtained = request.POST.get(f'obtained_{enrollment.enroll_id}')
                total = request.POST.get(f'total_{enrollment.enroll_id}')
                if obtained is not None and total is not None:
                    from .models import Marks
                    Marks.objects.update_or_create(
                        enroll=enrollment,
                        exam_type=exam_type,
                        defaults={'exam_date': date.today(), 'marks_obtained': obtained, 'total_marks': total}
                    )
            messages.success(request, 'Marks saved successfully.')
            return redirect('teacher_marks')

    return render(request, 'sms_users/teacher_marks.html', {
        'assignments': assignments,
        'selected_course': selected_course,
        'selected_exam': selected_exam,
        'marks_rows': marks_rows,
    })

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

    assignments = []
    if teacher:
        assignments = TeacherAssignment.objects.filter(
            teacher=teacher,
            is_active=True
        ).select_related('course__program', 'course__semester')

    return render(request, "sms_users/teacher_courses.html", {
        "assignments": assignments
    })


@login_required
def teacher_course_detail(request, assignment_id):
    if not request.user.groups.filter(name='Teacher').exists():
        return HttpResponse("Access Denied")

    assignment = get_object_or_404(
        TeacherAssignment,
        assign_id=assignment_id,
        teacher__user=request.user,
        is_active=True,
    )

    enrollments = Enrollment.objects.filter(course=assignment.course).select_related('student')

    return render(request, "sms_users/teacher_course_detail.html", {
        "assignment": assignment,
        "enrollments": enrollments,
    })