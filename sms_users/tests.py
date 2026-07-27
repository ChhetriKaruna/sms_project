from django.test import TestCase
from django.contrib.auth.models import User, Group
from .models import Teacher, Course, Program, Semester, Enrollment, Student, Attendance, Marks


class TeacherAttendanceTests(TestCase):
    def setUp(self):
        self.group = Group.objects.create(name='Teacher')
        self.user = User.objects.create_user(username='teacher1', password='secret123')
        self.user.groups.add(self.group)
        self.teacher = Teacher.objects.create(
            user=self.user,
            teacher_name='Test Teacher',
            gender='M',
            dob='1990-01-01',
            email='teacher@example.com',
            phone='1234567890',
            address='Test Address'
        )

    def test_teacher_dashboard_creates_profile_for_teacher_without_profile(self):
        user = User.objects.create_user(username='teacher_without_profile', password='secret123')
        user.groups.add(self.group)

        self.client.login(username='teacher_without_profile', password='secret123')
        response = self.client.get('/teacher-dashboard/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Teacher Dashboard')
        self.assertTrue(Teacher.objects.filter(user=user).exists())

    def test_teacher_dashboard_reuses_existing_teacher_profile_by_email(self):
        existing_teacher = Teacher.objects.create(
            teacher_name='Legacy Teacher',
            gender='M',
            dob='1990-01-01',
            email='legacy@example.com',
            phone='1234567890',
            address='Legacy Address'
        )
        user = User.objects.create_user(username='legacyteacher', password='secret123', email='legacy@example.com')
        user.groups.add(self.group)

        self.client.login(username='legacyteacher', password='secret123')
        response = self.client.get('/teacher-dashboard/')

        self.assertEqual(response.status_code, 200)
        existing_teacher.refresh_from_db()
        self.assertEqual(existing_teacher.user, user)

    def test_teacher_attendance_page_loads(self):
        self.client.login(username='teacher1', password='secret123')
        response = self.client.get('/teacher-attendance/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Attendance')

    def test_teacher_marks_page_loads(self):
        self.client.login(username='teacher1', password='secret123')
        response = self.client.get('/teacher-marks/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Marks')


class StudentDashboardTests(TestCase):
    def setUp(self):
        self.group = Group.objects.create(name='Student')
        self.user = User.objects.create_user(username='student1', password='secret123')
        self.user.groups.add(self.group)
        self.program = Program.objects.create(program_name='Test Program')
        self.semester = Semester.objects.create(semester_no=1, program=self.program)
        self.student = Student.objects.create(
            user=self.user,
            student_name='Test Student',
            gender='M',
            dob='2000-01-01',
            email='student@example.com',
            phone='1234567890',
            address='Test Address',
            program=self.program,
            semester=self.semester,
        )
        self.course = Course.objects.create(
            course_code='TEST201',
            course_name='Test Course',
            program=self.program,
            semester=self.semester,
        )
        self.enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            enroll_date='2026-01-01',
        )
        Attendance.objects.create(
            enroll=self.enrollment,
            att_date='2026-01-02',
            status='P',
        )
        Attendance.objects.create(
            enroll=self.enrollment,
            att_date='2026-01-03',
            status='A',
        )
        Marks.objects.create(
            enroll=self.enrollment,
            exam_type='MID',
            exam_date='2026-01-04',
            marks_obtained=80,
            total_marks=100,
        )

    def test_student_dashboard_shows_profile_attendance_and_marks(self):
        self.client.login(username='student1', password='secret123')
        response = self.client.get('/student-dashboard/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Student')
        self.assertContains(response, 'Test Course')
        self.assertContains(response, '50%')
        self.assertContains(response, '80.00')


class LoginTemplateTests(TestCase):
    def test_login_page_renders_without_merge_conflict_markers(self):
        response = self.client.get('/login/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Role Based Login')
        self.assertNotContains(response, '<<<<<<<')
        self.assertNotContains(response, '>>>>>>>')


class CourseAdminTests(TestCase):
    def setUp(self):
        admin_group = Group.objects.create(name='Admin')
        self.user = User.objects.create_user(username='admin1', password='secret123')
        self.user.groups.add(admin_group)
        self.program = Program.objects.create(program_name='Test Program')
        self.semester = Semester.objects.create(semester_no=1, program=self.program)

    def test_course_list_page_loads(self):
        self.client.login(username='admin1', password='secret123')
        response = self.client.get('/courses/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'All Courses')

    def test_add_course(self):
        self.client.login(username='admin1', password='secret123')
        response = self.client.post('/courses/add/', {
            'course_code': 'TEST101',
            'course_name': 'Test Course',
            'program': self.program.program_id,
            'semester': self.semester.semester_id,
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Course.objects.filter(course_code='TEST101').exists())

    def test_enrollment_list_page_loads(self):
        self.client.login(username='admin1', password='secret123')
        response = self.client.get('/enrollments/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Student Enrollment')

    def test_add_enrollment(self):
        self.client.login(username='admin1', password='secret123')
        student = Student.objects.create(
            student_name='Student One',
            gender='M',
            dob='2000-01-01',
            email='student@example.com',
            phone='2223334444',
            address='Test Address',
            program=self.program,
            semester=self.semester,
        )
        response = self.client.post('/enrollments/add/', {
            'student': student.student_id,
            'course': Course.objects.create(
                course_code='TEST104',
                course_name='Enrollment Course',
                program=self.program,
                semester=self.semester,
            ).course_id,
            'enroll_date': '2026-01-01',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Enrollment.objects.filter(student=student).exists())

    def test_edit_course(self):
        self.client.login(username='admin1', password='secret123')
        course = Course.objects.create(
            course_code='TEST102',
            course_name='Original Course',
            program=self.program,
            semester=self.semester,
        )
        response = self.client.post(f'/courses/edit/{course.course_id}/', {
            'course_code': 'TEST102A',
            'course_name': 'Updated Course',
            'program': self.program.program_id,
            'semester': self.semester.semester_id,
        })
        self.assertEqual(response.status_code, 302)
        course.refresh_from_db()
        self.assertEqual(course.course_code, 'TEST102A')
        self.assertEqual(course.course_name, 'Updated Course')

    def test_delete_course(self):
        self.client.login(username='admin1', password='secret123')
        course = Course.objects.create(
            course_code='TEST103',
            course_name='Delete Course',
            program=self.program,
            semester=self.semester,
        )
        response = self.client.post(f'/courses/delete/{course.course_id}/')
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Course.objects.filter(course_code='TEST103').exists())
