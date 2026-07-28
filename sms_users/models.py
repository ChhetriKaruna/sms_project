from django.db import models
from django.contrib.auth.models import User

class Program(models.Model):
    program_id = models.AutoField(primary_key=True)
    program_name = models.CharField(max_length=100)

    def __str__(self):
        return self.program_name


class Semester(models.Model):
    semester_id = models.AutoField(primary_key=True)
    semester_no = models.IntegerField()
    program = models.ForeignKey(Program, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.program.program_name}-Semester {self.semester_no}"

class Course(models.Model):
    course_id = models.AutoField(primary_key=True)
    course_code = models.CharField(max_length=20, unique=True)
    course_name = models.CharField(max_length=200)
    program = models.ForeignKey(Program, on_delete=models.CASCADE)
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.course_code} - {self.course_name}"


class Student(models.Model):
    GENDER_CHOICES = [
        ("M", "Male"),
        ("F", "Female"),
        ("O", "Other"),
    ]

    student_id = models.AutoField(primary_key=True)
    student_name = models.CharField(max_length=100)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    dob = models.DateField()
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15)
    address = models.TextField()
    program = models.ForeignKey(Program, on_delete=models.CASCADE)
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE)
    # Login account — null means no account created yet (two-step process)
    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='student_profile'
    )

    def __str__(self):
        return f"{self.student_id} - {self.student_name}"

from django.contrib.auth.models import User

class Teacher(models.Model):

    GENDER_CHOICES = [
        ("M", "Male"),
        ("F", "Female"),
        ("O", "Other"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    teacher_id = models.AutoField(primary_key=True)
    teacher_name = models.CharField(max_length=100)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    dob = models.DateField()
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15)
    address = models.TextField()
    # Login account — null means no account created yet (two-step process)
    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='teacher_profile'
    )

    def __str__(self):
        return self.teacher_name


class Qualification(models.Model):
    qualification_id = models.AutoField(primary_key=True)
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE)
    degree_name = models.CharField(max_length=100)
    faculty = models.CharField(max_length=100)
    institution = models.CharField(max_length=200)
    obtained_year = models.PositiveIntegerField()
    gpa = models.DecimalField(max_digits=4, decimal_places=2)

    def __str__(self):
        return f"{self.qualification_id} - {self.teacher.teacher_name} - {self.degree_name}"


class TeacherAssignment(models.Model):
    assign_id = models.AutoField(primary_key=True)
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)

    assigned_date = models.DateField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['teacher', 'course'],
                name='unique_teacher_course_assignment'
            )
        ]

    def __str__(self):
        return f"{self.assign_id} - {self.teacher.teacher_name} - {self.course.course_name}"


class Enrollment(models.Model):
    enroll_id = models.AutoField(primary_key=True)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    enroll_date = models.DateField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'course'],
                name='unique_student_course_enrollment'
            )
        ]

    def __str__(self):
        return f"{self.enroll_id} - {self.student} - {self.course}"


class Promotion(models.Model):
    promotion_id = models.AutoField(primary_key=True)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    from_sem = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name='promotions_from')
    to_sem = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name='promotions_to')
    promotion_date = models.DateField(auto_now_add=True)
    remarks = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.promotion_id} - {self.student.student_name} ({self.from_sem} -> {self.to_sem})"


class Attendance(models.Model):
    STATUS_CHOICES = [
        ("P", "Present"),
        ("A", "Absent"),
        ("L", "Leave"),
        ("LT", "Late"),
    ]

    attendance_id = models.AutoField(primary_key=True)
    enroll = models.ForeignKey(Enrollment, on_delete=models.CASCADE)
    att_date = models.DateField()
    status = models.CharField(max_length=2, choices=STATUS_CHOICES)
    remarks = models.TextField(blank=True, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['enroll', 'att_date'],
                name='unique_enrollment_attendance_per_day'
            )
        ]
        ordering = ['-att_date']

    def __str__(self):
        return f"{self.attendance_id} - {self.enroll} - {self.att_date} - {self.status}"


class Marks(models.Model):
    EXAM_TYPE_CHOICES = [
        ("MID", "Midterm"),
        ("FIN", "Final"),
        ("QUIZ", "Quiz"),
        ("ASSIGN", "Assignment"),
        ("PRAC", "Practical"),
    ]

    STATUS_CHOICES = [
        ("PRESENT", "Present"),
        ("ABSENT", "Absent"),
    ]

    mark_id = models.AutoField(primary_key=True)
    enroll = models.ForeignKey(Enrollment, on_delete=models.CASCADE)
    exam_type = models.CharField(max_length=6, choices=EXAM_TYPE_CHOICES)
    exam_date = models.DateField()
    status = models.CharField(max_length=7, choices=STATUS_CHOICES, default="PRESENT")
    marks_obtained = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    total_marks = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['enroll', 'exam_type'],
                name='unique_enrollment_exam_type'
            )
        ]

    def __str__(self):
        return f"{self.mark_id} - {self.enroll} - {self.exam_type} - {self.marks_obtained}/{self.total_marks}"

