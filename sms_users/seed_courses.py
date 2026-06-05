"""
Run this script from the Django shell:
    python manage.py shell < sms_users/seed_courses.py
Or paste it directly inside:
    python manage.py shell
"""

import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sms_core.settings")
django.setup()

from sms_users.models import Program, Semester, Course

# ─────────────────────────────────────────────
# PROGRAMS
# ─────────────────────────────────────────────
bicte, _ = Program.objects.get_or_create(program_name="BICTE")
bba, _   = Program.objects.get_or_create(program_name="BBA")

# ─────────────────────────────────────────────
# BICTE COURSES  (8 semesters)
# ─────────────────────────────────────────────
bicte_courses = {
    1: [
        ("Ed. 411", "Fundamental of Education"),
        ("ICT Ed. 415", "Introduction to Information Technology"),
        ("ICT Ed. 416", "Programming Concepts with C"),
        ("Eng. Ed. 411", "English Language-I"),
        ("ने. शि. ४११", "साधारण नेपाली-१"),
        ("Math Ed. 416", "Mathematics-I")
    ],
    2: [
        ("Ed. 422", "Developmental Psychology"),
        ("ICT Ed. 425", "Digital Logics"),
        ("ICT Ed. 426", "Object Oriented Programming with C++"),
        ("Eng. Ed. 421", "English Language-II"),
        ("ने. शि. ४२१", "साधारण नेपाली-२"),
        ("Math Ed. 426", "Mathematics-II")

    ],
    3: [
        ("Ed. 432", "Learning Psychology"),
        ("ICT Ed. 438", "21st Century Skills"),
        ("ICT Ed. 439", "Computer Architecture and Organization"),
        ("ICT Ed. 435", "Data Structure and Algorithm"),
        ("ICT Ed. 437", "Web Technology"),
        ("Math Ed. 436", "Probability and Statistics")

    ],
    4: [
        ("Ed. 442", "Fundamentals of Curriculum"),
        ("ICT Ed. 444", "Educational Leadership in Digital Era "),
        ("ICT Ed. 447", "System Analysis and Design"),
        ("ICT Ed. 445", "Operating System"),
        ("ICT Ed. 446", "Database Management System"),
        ("Math Ed. 442", "Numerical Analysis")

    ],
    5: [
        ("Ed. 452", "Educational Assessment and Evaluation"),
        ("ICT Ed. 455", "Java Programming"),
        ("ICT Ed. 456", "Data Communication and Network"),
        ("ICT Ed. 457", "Software Engineering and Project Management"),
        ("Math Ed. 452", "Discrete Mathematics"),
    ],
    6: [
        ("Ed. 462", "Research Methods in Education"),
        ("ICT Ed. 465", "Visual Programming with C#"),
        ("ICT Ed. 466", "Computer Graphics"),
        ("ICT Ed. 467", "Digital Pedagogy"),
        ("ICT Ed. 468", "Network and Information Security"),
    ],
    7: [
        ("Ed. 472", "Research Project"),
        ("ICT Ed. 477", "Python Programming"),
        ("ICT Ed. 478", "Teaching Method in ICT"),
        ("ICT Ed. 473", "Geographical Information System(GIS)"),
        ("ICT Ed. 474", "Multimedia"),
        ("ICT Ed. 479", "Capstone Project")

    ],
    8: [
        ("ICT Ed. 482", "Artificial Intelligence in Education"),
        ("ICT Ed. 486", "System Administration using Linux"),
        ("ED. 481", "Classroom Pedagogy"),
        ("ICT Ed. 484", "Big Data and Data Analysis"),
        ("ICT Ed. 483", "Cloud Computing"),
        ("ICT Ed. 487", "Teaching Practicum in ICT in Education")
    ],
}

for sem_no, courses in bicte_courses.items():
    semester, _ = Semester.objects.get_or_create(semester_no=sem_no, program=bicte)
    for code, name in courses:
        Course.objects.get_or_create(
            course_code=code,
            defaults={"course_name": name, "program": bicte, "semester": semester},
        )

# ─────────────────────────────────────────────
# BBA COURSES  (8 semesters)
# ─────────────────────────────────────────────
bba_courses = {
    1: [
        ("MTH201", "Business Mathematics I"),
        ("ITC201", "Computer and Information Technology Application"),
        ("ENG201", "English I"),
        ("ECO201", "Microeconomics"),
        ("MGT201", "Principles of Management")
    ],
    2: [
        ("MTH202", "Business Mathematics II"),
        ("ENG202", "English II"),
        ("MGT202", "Human Resource Management"),
        ("IT202", "Introductory Database"),
        ("ECO202", "Macro Economics"),
    ],
    3: [
        ("ENG203", "Business Communication"),
        ("FIN201", "Business Finance"),
        ("STT201", "Business Statistics"),
        ("ACC201", "Financial Accounting"),
        ("ITC203", "Management Information System"),
    ],
    4: [
        ("PSY201", "Basic Psychology"),
        ("MGT206", "Business Environment in Nepal"),
        ("MGT204", "Business Law"),
        ("ACC202", "Cost and Management Accounting"),
        ("MKT201", "Fundamentals of Marketing"),
    ],
    5: [
        ("FIN202", "Basic Financial Management"),
        ("ACC203", "Corporate Taxation in Nepal"),
        ("MGT207", "International Business"),
        ("MGT205", "Operation Management"),
        ("SOC201", "Sociology of Business"),
    ],
    6: [
        ("RCH201", "Business Research Methods"),
        ("ITC206", "E-Commerce"),
        ("MGT210", "Entrepreneurship"),
        ("MGT203", "Organizational Behavior"),
        ("SOC202", "Nepalese Society and Politics"),
    ],
    7: [
        ("MGT209", "Business Ethics and Social Responsibility"),
        ("Elective-I", "Specialization Course I"),
        ("PRJ350", "Summer Project"),
       
    ],
    8: [
        ("MGT208", "Business Strategy"),
        ("MGT350", "Internship"),
        ("Elective-II", "Specialization Course II"),
        
    ],
}

for sem_no, courses in bba_courses.items():
    semester, _ = Semester.objects.get_or_create(semester_no=sem_no, program=bba)
    for code, name in courses:
        Course.objects.get_or_create(
            course_code=code,
            defaults={"course_name": name, "program": bba, "semester": semester},
        )

print("✓ BICTE and BBA courses inserted successfully.")
print(f"  Total courses: {Course.objects.count()}")


