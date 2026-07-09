from django import forms
from .models import Course, Enrollment


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ['course_code', 'course_name', 'program', 'semester']
        widgets = {
            'course_code': forms.TextInput(attrs={'class': 'form-input'}),
            'course_name': forms.TextInput(attrs={'class': 'form-input'}),
            'program': forms.Select(attrs={'class': 'form-input'}),
            'semester': forms.Select(attrs={'class': 'form-input'}),
        }


class EnrollmentForm(forms.ModelForm):
    class Meta:
        model = Enrollment
        fields = ['student', 'course', 'enroll_date']
        widgets = {
            'student': forms.Select(attrs={'class': 'form-input'}),
            'course': forms.Select(attrs={'class': 'form-input'}),
            'enroll_date': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
        }
