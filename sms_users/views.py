from datetime import date
import re

from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User, Group
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.db import IntegrityError
from django.db.models import Count, Q, Avg

from .models import (
    Student,
    Program,
    Semester,
    Teacher,
    Qualification,
    Course,
    Enrollment,
    Attendance,
    TeacherAssignment,
    Marks,
    Promotion,
)
from .forms import CourseForm, EnrollmentForm, CreateAccountForm, ResetPasswordForm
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

    search = request.GET.get('teacher', '').strip()
    assignments = TeacherAssignment.objects.select_related(
        'teacher',
        'course__program',
        'course__semester'
    ).all()

    if search:
        assignments = assignments.filter(teacher__teacher_name__icontains=search)

    all_teachers = Teacher.objects.order_by('teacher_name')

    return render(request, 'sms_users/teacher_assignment_list.html', {
        'assignments': assignments,
        'all_teachers': all_teachers,
        'search': search,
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
def ajax_get_program_semesters(request):
    """
    AJAX endpoint — GET /ajax/get-program-semesters/?student_id=<id>

    Returns the program name and all semesters that belong to the given
    student's program.  The frontend uses this to:
      1. Display the student's program in a read-only field.
      2. Populate the Semester dropdown.
    """
    if not request.user.groups.filter(name='Admin').exists():
        return JsonResponse({'error': 'Access denied'}, status=403)

    student_id = request.GET.get('student_id')
    if not student_id:
        return JsonResponse({'error': 'Missing student_id'}, status=400)

    student = get_object_or_404(Student, pk=student_id)
    semesters = (
        Semester.objects
        .filter(program=student.program)
        .order_by('semester_no')
    )

    return JsonResponse({
        'program_id': student.program.program_id,
        'program_name': student.program.program_name,
        'semesters': [
            {'id': s.semester_id, 'name': f'Semester {s.semester_no}'}
            for s in semesters
        ],
    })


@login_required
def ajax_get_semester_courses(request):
    """
    AJAX endpoint — GET /ajax/get-semester-courses/?semester_id=<id>

    Returns all courses that belong to the given semester.  The frontend
    uses this to populate the Course dropdown after a semester is chosen.
    """
    if not request.user.groups.filter(name='Admin').exists():
        return JsonResponse({'error': 'Access denied'}, status=403)

    semester_id = request.GET.get('semester_id')
    if not semester_id:
        return JsonResponse({'error': 'Missing semester_id'}, status=400)

    courses = (
        Course.objects
        .filter(semester_id=semester_id)
        .order_by('course_code')
    )

    return JsonResponse({
        'courses': [
            {'id': c.course_id, 'name': str(c)}
            for c in courses
        ],
    })


@login_required
def add_enrollment(request):
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    form = EnrollmentForm(request.POST or None, initial={'enroll_date': date.today()})

    # Used to re-populate AJAX-driven fields when the form is re-shown after an error.
    selected_student_id = None
    selected_semester_id = None
    selected_course_ids = []   # list — multiple courses can be submitted

    if request.method == 'POST':
        # Collect all checked course checkboxes (multiple values, same field name).
        course_ids = request.POST.getlist('course')

        if form.is_valid():
            student = form.cleaned_data['student']
            enroll_date = form.cleaned_data['enroll_date']

            if not course_ids:
                messages.error(request, 'Please select at least one course.')
            else:
                # Server-side guard: fetch only courses that actually belong to the
                # student's program.  If the count differs, someone tampered with
                # the request and we reject it entirely.
                valid_courses = Course.objects.filter(
                    pk__in=course_ids,
                    program=student.program
                )
                if valid_courses.count() != len(course_ids):
                    messages.error(
                        request,
                        "One or more selected courses do not belong to the "
                        "student's program. Enrollment rejected."
                    )
                else:
                    enrolled_count = 0
                    skipped_count = 0
                    for course in valid_courses:
                        # get_or_create avoids IntegrityError on duplicates.
                        _, created = Enrollment.objects.get_or_create(
                            student=student,
                            course=course,
                            defaults={'enroll_date': enroll_date},
                        )
                        if created:
                            enrolled_count += 1
                        else:
                            skipped_count += 1

                    if enrolled_count:
                        messages.success(
                            request,
                            f'Successfully enrolled in {enrolled_count} course(s).'
                        )
                    if skipped_count:
                        messages.warning(
                            request,
                            f'{skipped_count} course(s) skipped — already enrolled.'
                        )
                    return redirect('enrollment_list')

        # Preserve submitted values so JavaScript can restore the dropdowns.
        selected_student_id = request.POST.get('student')
        selected_course_ids = course_ids
        if selected_course_ids:
            try:
                selected_semester_id = Course.objects.get(
                    pk=selected_course_ids[0]
                ).semester_id
            except Course.DoesNotExist:
                selected_semester_id = None

    return render(request, 'sms_users/add_enrollment.html', {
        'form': form,
        'selected_student_id': selected_student_id,
        'selected_semester_id': selected_semester_id,
        'selected_course_ids': selected_course_ids,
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


def get_or_create_teacher_profile(user):
    teacher = Teacher.objects.filter(user=user).first()
    if teacher:
        return teacher

    if not user.groups.filter(name='Teacher').exists():
        teacher_group, _ = Group.objects.get_or_create(name='Teacher')
        user.groups.add(teacher_group)

    candidate_teacher = None
    if user.email:
        candidate_teacher = Teacher.objects.filter(email=user.email).first()
    if candidate_teacher is None and user.get_full_name():
        candidate_teacher = Teacher.objects.filter(teacher_name__iexact=user.get_full_name()).first()
    if candidate_teacher is None:
        candidate_teacher = Teacher.objects.filter(teacher_name__iexact=user.username).first()

    if candidate_teacher is not None:
        if candidate_teacher.user_id is None:
            candidate_teacher.user = user
            candidate_teacher.save(update_fields=['user'])
        return candidate_teacher

    base_email = user.email or f"{user.username}@example.com"
    candidate_email = base_email
    counter = 1
    while Teacher.objects.filter(email=candidate_email).exists() or User.objects.filter(email=candidate_email).exclude(pk=user.pk).exists():
        candidate_email = f"{user.username}{counter}@example.com"
        counter += 1

    return Teacher.objects.create(
        user=user,
        teacher_name=user.get_full_name() or user.username,
        gender='O',
        dob=date(2000, 1, 1),
        email=candidate_email,
        phone='',
        address='',
    )


# TEACHER DASHBOARD
@login_required
def teacher_dashboard(request):

    # OPTIONAL SAFETY CHECK
    if not request.user.groups.filter(name='Teacher').exists():
        return HttpResponse("Access Denied")

    teacher = get_or_create_teacher_profile(request.user)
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

    if not request.user.groups.filter(name='Student').exists():
        return HttpResponse("Access Denied")

    student = Student.objects.filter(user=request.user).select_related('program', 'semester').first()
    if student is None:
        student = Student.objects.filter(email=request.user.email).select_related('program', 'semester').first()

    enrollments = []
    attendance_percent = 0
    attendance_percent_display = '0%'
    recent_marks = []

    if student is not None:
        enrollments = Enrollment.objects.filter(student=student).select_related('course__program', 'course__semester')
        attendance_records = Attendance.objects.filter(enroll__student=student)
        total_records = attendance_records.count()
        present_records = attendance_records.filter(status='P').count()
        attendance_percent = round((present_records / total_records) * 100, 2) if total_records else 0
        attendance_percent_display = f"{int(attendance_percent)}%" if attendance_percent.is_integer() else f"{attendance_percent:.2f}%"
        recent_marks = Marks.objects.filter(enroll__student=student).select_related('enroll__course').order_by('-exam_date', '-mark_id')[:5]

    context = {
        'student': student,
        'student_name': student.student_name if student else request.user.get_full_name() or request.user.username,
        'enrollments': enrollments,
        'attendance_percent': attendance_percent,
        'attendance_percent_display': attendance_percent_display,
        'recent_marks': recent_marks,
    }
    return render(request, 'sms_users/student_dashboard.html', context)

@login_required
def student_profile_page(request):
    if not request.user.groups.filter(name='Student').exists():
        return HttpResponse("Access Denied")
    student = Student.objects.filter(user=request.user).select_related('program', 'semester').first()
    if student is None:
        student = Student.objects.filter(email=request.user.email).select_related('program', 'semester').first()
    return render(request, 'sms_users/student_profile_page.html', {'student': student})


@login_required
def student_courses_page(request):
    if not request.user.groups.filter(name='Student').exists():
        return HttpResponse("Access Denied")
    student = Student.objects.filter(user=request.user).select_related('program', 'semester').first()
    if student is None:
        student = Student.objects.filter(email=request.user.email).select_related('program', 'semester').first()
    enrollments = Enrollment.objects.filter(student=student).select_related('course__program', 'course__semester') if student else []
    return render(request, 'sms_users/student_courses_page.html', {'student': student, 'enrollments': enrollments})


@login_required
def student_attendance_page(request):
    if not request.user.groups.filter(name='Student').exists():
        return HttpResponse("Access Denied")
    student = Student.objects.filter(user=request.user).select_related('program', 'semester').first()
    if student is None:
        student = Student.objects.filter(email=request.user.email).select_related('program', 'semester').first()

    attendance_by_course = []
    overall_percent = 0
    overall_display = '0%'

    if student:
        enrollments = Enrollment.objects.filter(student=student).select_related('course')
        total_all = 0
        present_all = 0
        for enroll in enrollments:
            records = Attendance.objects.filter(enroll=enroll).order_by('-att_date')
            total = records.count()
            present = records.filter(status='P').count()
            total_all += total
            present_all += present
            pct = round((present / total) * 100, 2) if total else 0
            attendance_by_course.append({
                'course': enroll.course,
                'total': total,
                'present': present,
                'absent': records.filter(status='A').count(),
                'late': records.filter(status='LT').count(),
                'leave': records.filter(status='L').count(),
                'percent': f"{int(pct)}%" if pct == int(pct) else f"{pct:.2f}%",
                'records': records,
            })
        if total_all:
            p = round((present_all / total_all) * 100, 2)
            overall_display = f"{int(p)}%" if p == int(p) else f"{p:.2f}%"
            overall_percent = p

    return render(request, 'sms_users/student_attendance_page.html', {
        'student': student,
        'attendance_by_course': attendance_by_course,
        'overall_percent': overall_percent,
        'overall_display': overall_display,
    })


@login_required
def student_marks_page(request):
    if not request.user.groups.filter(name='Student').exists():
        return HttpResponse("Access Denied")
    student = Student.objects.filter(user=request.user).select_related('program', 'semester').first()
    if student is None:
        student = Student.objects.filter(email=request.user.email).select_related('program', 'semester').first()

    marks_by_course = []
    grand_total_obtained = 0
    grand_total_marks = 0

    # Per-exam-type accumulators
    exam_type_data = {key: {'label': label, 'obtained': 0, 'total': 0}
                      for key, label in Marks.EXAM_TYPE_CHOICES}

    if student:
        enrollments = Enrollment.objects.filter(student=student).select_related('course')
        for enroll in enrollments:
            marks = Marks.objects.filter(enroll=enroll).order_by('exam_date')
            for m in marks:
                if m.total_marks is not None:
                    et = exam_type_data[m.exam_type]
                    if m.status == 'PRESENT' and m.marks_obtained is not None:
                        et['obtained'] += m.marks_obtained
                        et['total']    += m.total_marks
                        grand_total_obtained += m.marks_obtained
                        grand_total_marks    += m.total_marks
                    elif m.status == 'ABSENT':
                        et['total']       += m.total_marks
                        grand_total_marks += m.total_marks
            marks_by_course.append({
                'course': enroll.course,
                'marks': marks,
                'has_marks': marks.exists(),
            })

    # Build summary list only for exam types that have at least one mark entered
    exam_type_summary = []
    for key, d in exam_type_data.items():
        if d['total'] > 0:
            pct = round((d['obtained'] / d['total']) * 100, 2) if d['total'] > 0 else None
            exam_type_summary.append({
                'key': key,
                'label': d['label'],
                'obtained': d['obtained'],
                'total': d['total'],
                'percentage': pct,
            })

    grand_percentage = (
        round((grand_total_obtained / grand_total_marks) * 100, 2)
        if grand_total_marks > 0 else None
    )

    return render(request, 'sms_users/student_marks_page.html', {
        'student': student,
        'marks_by_course': marks_by_course,
        'exam_type_summary': exam_type_summary,
        'grand_total_obtained': grand_total_obtained,
        'grand_total_marks': grand_total_marks,
        'grand_percentage': grand_percentage,
    })


@login_required
def add_student(request):
    programs = Program.objects.all()
    semesters = Semester.objects.all()

    if request.method == 'POST':
        student_name = request.POST.get('student_name', '').strip()
        gender       = request.POST.get('gender', '')
        dob          = request.POST.get('dob', '')
        email        = request.POST.get('email', '').strip()
        phone        = request.POST.get('phone', '').strip()
        address      = request.POST.get('address', '').strip()
        program_id   = request.POST.get('program')
        semester_id  = request.POST.get('semester')

        errors = []

        # Name: letters, spaces, dots, hyphens only; min 2 chars
        if not student_name or len(student_name) < 2:
            errors.append("Full name must be at least 2 characters.")
        elif not re.match(r"^[A-Za-z][A-Za-z\s.\-']{1,}$", student_name):
            errors.append("Name must contain letters only (spaces, dots, hyphens allowed).")

        # Date of birth: must be in the past; age 10–60
        if not dob:
            errors.append("Date of birth is required.")
        else:
            try:
                dob_date = date.fromisoformat(dob)
                today    = date.today()
                age      = today.year - dob_date.year - ((today.month, today.day) < (dob_date.month, dob_date.day))
                if dob_date >= today:
                    errors.append("Date of birth must be in the past.")
                elif age < 10:
                    errors.append("Student must be at least 10 years old.")
                elif age > 60:
                    errors.append("Please enter a valid date of birth.")
            except ValueError:
                errors.append("Invalid date of birth.")

        # Email: unique in Student table
        if not email:
            errors.append("Email is required.")
        elif Student.objects.filter(email=email).exists():
            errors.append("A student with this email already exists.")

        # Phone: exactly 10 digits
        if phone and not re.match(r"^\d{10}$", phone):
            errors.append("Phone number must be exactly 10 digits.")

        # Address: min 5 chars
        if address and len(address) < 5:
            errors.append("Address must be at least 5 characters.")

        if errors:
            for e in errors:
                messages.error(request, e)
            return render(request, 'sms_users/add_student.html', {
                'programs': programs, 'semesters': semesters, 'post': request.POST,
            })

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
        messages.success(request, "Student added successfully.")
        return redirect('admin_dashboard')

    return render(request, 'sms_users/add_student.html', {'programs': programs, 'semesters': semesters})


@login_required
def student_list(request):
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    students = Student.objects.select_related('user', 'program', 'semester').all()

    q       = request.GET.get('q', '').strip()
    program = request.GET.get('program', '')
    gender  = request.GET.get('gender', '')

    if q:
        students = students.filter(student_name__icontains=q)
    if program:
        students = students.filter(program_id=program)
    if gender:
        students = students.filter(gender=gender)

    programs = Program.objects.all()
    return render(request, 'sms_users/student_list.html', {
        'students': students,
        'programs': programs,
        'q': q,
        'selected_program': program,
        'selected_gender': gender,
    })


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

    q      = request.GET.get('q', '').strip()
    gender = request.GET.get('gender', '')

    if q:
        teachers = teachers.filter(teacher_name__icontains=q)
    if gender:
        teachers = teachers.filter(gender=gender)

    return render(request, 'sms_users/teacher_list.html', {
        'teachers': teachers,
        'q': q,
        'selected_gender': gender,
    })

@login_required
def add_teacher(request):

    if request.method == "POST":

        teacher_name = request.POST.get("teacher_name", "").strip()
        gender       = request.POST.get("gender", "")
        dob          = request.POST.get("dob", "")
        email        = request.POST.get("email", "").strip()
        phone        = request.POST.get("phone", "").strip()
        address      = request.POST.get("address", "").strip()

        errors = []

        # Name: letters, spaces, dots, hyphens only; min 2 chars
        if not teacher_name or len(teacher_name) < 2:
            errors.append("Full name must be at least 2 characters.")
        elif not re.match(r"^[A-Za-z][A-Za-z\s.\-']{1,}$", teacher_name):
            errors.append("Name must contain letters only (spaces, dots, hyphens allowed).")

        # Date of birth: must be in the past; age 21–70
        if not dob:
            errors.append("Date of birth is required.")
        else:
            try:
                dob_date = date.fromisoformat(dob)
                today    = date.today()
                age      = today.year - dob_date.year - ((today.month, today.day) < (dob_date.month, dob_date.day))
                if dob_date >= today:
                    errors.append("Date of birth must be in the past.")
                elif age < 21:
                    errors.append("Teacher must be at least 21 years old.")
                elif age > 70:
                    errors.append("Please enter a valid date of birth.")
            except ValueError:
                errors.append("Invalid date of birth.")

        # Email: unique in Teacher table
        if not email:
            errors.append("Email is required.")
        elif Teacher.objects.filter(email=email).exists():
            errors.append("A teacher with this email already exists.")

        # Phone: exactly 10 digits
        if phone and not re.match(r"^\d{10}$", phone):
            errors.append("Phone number must be exactly 10 digits.")

        # Address: min 5 chars
        if address and len(address) < 5:
            errors.append("Address must be at least 5 characters.")

        if errors:
            for e in errors:
                messages.error(request, e)
            return render(request, "sms_users/add_teacher.html", {'post': request.POST})

        Teacher.objects.create(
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

    teacher = get_or_create_teacher_profile(request.user)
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

    teacher = get_or_create_teacher_profile(request.user)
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
    existing_exam_date = ''
    if selected_course:
        enrollments = Enrollment.objects.filter(course=selected_course).select_related('student')
        for enrollment in enrollments:
            mark = enrollment.marks_set.filter(exam_type=selected_exam).first() if hasattr(enrollment, 'marks_set') else None
            if mark and mark.exam_date and not existing_exam_date:
                existing_exam_date = mark.exam_date.strftime('%Y-%m-%d')
            marks_rows.append({
                'enrollment': enrollment,
                'status': mark.status if mark else 'PRESENT',
                'marks_obtained': mark.marks_obtained if mark else '',
                'total_marks': mark.total_marks if mark else '',
                'has_mark': mark is not None,
            })

    if request.method == 'POST':
        course_id = request.POST.get('course')
        exam_type = request.POST.get('exam_type')
        course = Course.objects.filter(course_id=course_id).first() if course_id else None

        if course:
            exam_date_str = request.POST.get('exam_date')
            try:
                from datetime import datetime
                exam_date = datetime.strptime(exam_date_str, '%Y-%m-%d').date() if exam_date_str else date.today()
            except ValueError:
                exam_date = date.today()
            enrollments = Enrollment.objects.filter(course=course).select_related('student')
            for enrollment in enrollments:
                obtained = request.POST.get(f'obtained_{enrollment.enroll_id}')
                total = request.POST.get(f'total_{enrollment.enroll_id}')
                status = request.POST.get(f'status_{enrollment.enroll_id}', 'PRESENT')
                if status == 'ABSENT':
                    total_val = request.POST.get(f'total_{enrollment.enroll_id}')
                    from .models import Marks
                    Marks.objects.update_or_create(
                        enroll=enrollment,
                        exam_type=exam_type,
                        defaults={
                            'exam_date': exam_date,
                            'status': 'ABSENT',
                            'marks_obtained': None,
                            'total_marks': total_val if total_val and total_val != '' else None,
                        }
                    )
                elif obtained is not None and total is not None and obtained != '' and total != '':
                    from .models import Marks
                    Marks.objects.update_or_create(
                        enroll=enrollment,
                        exam_type=exam_type,
                        defaults={'exam_date': exam_date, 'status': 'PRESENT', 'marks_obtained': obtained, 'total_marks': total}
                    )
            messages.success(request, 'Marks saved successfully.')
            return redirect(f"{reverse('teacher_marks')}?course={course_id}&exam_type={exam_type}")

    return render(request, 'sms_users/teacher_marks.html', {
        'assignments': assignments,
        'selected_course': selected_course,
        'selected_exam': selected_exam,
        'marks_rows': marks_rows,
        'existing_exam_date': existing_exam_date,
    })

@login_required
def teacher_profile(request):
    if not request.user.groups.filter(name='Teacher').exists():
        return HttpResponse("Access Denied")

    teacher = get_or_create_teacher_profile(request.user)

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
    if not request.user.groups.filter(name='Teacher').exists():
        return HttpResponse("Access Denied")

    teacher = get_or_create_teacher_profile(request.user)

    assignments = []
    if teacher:
        assignments = TeacherAssignment.objects.filter(
            teacher=teacher,
            is_active=True
        ).select_related('course__program', 'course__semester')

    return render(request, "sms_users/teacher_courses.html", {
        "assignments": assignments,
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


@login_required
def promote_student(request, student_id):
    """Admin promotes a student to the next semester within the same program."""
    if not request.user.groups.filter(name='Admin').exists():
        return HttpResponse("Access Denied")

    student = get_object_or_404(Student, student_id=student_id)
    current_sem = student.semester

    # Find the next semester: same program, next semester number
    next_sem = (
        Semester.objects
        .filter(program=student.program, semester_no=current_sem.semester_no + 1)
        .first()
    )

    if next_sem is None:
        messages.error(
            request,
            f"{student.student_name} is already in the final semester "
            f"(Semester {current_sem.semester_no}) of {student.program.program_name}. "
            "No further promotion is possible."
        )
        return redirect('student_list')

    # All courses available in the next semester for this program
    new_courses = Course.objects.filter(program=student.program, semester=next_sem)

    if request.method == 'POST':
        remarks = request.POST.get('remarks', '').strip()
        selected_course_ids = request.POST.getlist('courses')

        if not selected_course_ids:
            messages.error(request, 'Please select at least one course to enroll in.')
            return render(request, 'sms_users/promote_student.html', {
                'student':     student,
                'current_sem': current_sem,
                'next_sem':    next_sem,
                'new_courses': new_courses,
            })

        # Server-side guard: only allow courses that belong to this program & semester
        valid_courses = Course.objects.filter(
            pk__in=selected_course_ids,
            program=student.program,
            semester=next_sem,
        )
        if valid_courses.count() != len(selected_course_ids):
            messages.error(request, 'One or more selected courses are invalid. Promotion rejected.')
            return render(request, 'sms_users/promote_student.html', {
                'student':     student,
                'current_sem': current_sem,
                'next_sem':    next_sem,
                'new_courses': new_courses,
            })

        # 1. Record promotion history
        Promotion.objects.create(
            student=student,
            from_sem=current_sem,
            to_sem=next_sem,
            remarks=remarks or None,
        )

        # 2. Advance student's current semester
        student.semester = next_sem
        student.save()

        # 3. Enroll only in the admin-selected courses
        enrolled_count = 0
        for course in valid_courses:
            _, created = Enrollment.objects.get_or_create(
                student=student,
                course=course,
                defaults={'enroll_date': date.today()},
            )
            if created:
                enrolled_count += 1

        messages.success(
            request,
            f"{student.student_name} promoted to Semester {next_sem.semester_no} "
            f"and enrolled in {enrolled_count} course(s)."
        )
        return redirect('student_list')

    return render(request, 'sms_users/promote_student.html', {
        'student':     student,
        'current_sem': current_sem,
        'next_sem':    next_sem,
        'new_courses': new_courses,
    })
