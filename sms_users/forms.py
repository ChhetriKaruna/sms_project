from django import forms
from django.contrib.auth.models import User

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
    """
    Validates only 'student' and 'enroll_date'.
    Course selection is multi-valued (checkboxes) and is validated manually
    in the view, so it is intentionally excluded from this form.
    """
    class Meta:
        model = Enrollment
        fields = ['student', 'enroll_date']
        widgets = {
            'student': forms.Select(attrs={
                'id': 'id_student',
                'style': (
                    'width:100%;padding:15px;border:1px solid #DCE4F2;'
                    'border-radius:12px;background:#F8FAFC;font-size:15px;cursor:pointer;'
                ),
            }),
            'enroll_date': forms.DateInput(attrs={
                'type': 'date',
                'style': (
                    'width:100%;padding:15px;border:1px solid #DCE4F2;'
                    'border-radius:12px;background:#F8FAFC;font-size:15px;'
                ),
            }),
        }


class CreateAccountForm(forms.Form):
    """Form for Admin to create a Django login account for a Student or Teacher."""

    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter username',
            'autocomplete': 'off',
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Enter password'})
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Confirm password'})
    )

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username and User.objects.filter(username=username).exists():
            raise forms.ValidationError("This username is already taken. Please choose another.")
        return username

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', "Passwords do not match.")
        return cleaned_data


class ResetPasswordForm(forms.Form):
    """Form for Admin to reset the password of an existing account."""

    new_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Enter new password'})
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Confirm new password'})
    )

    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get('new_password')
        confirm_password = cleaned_data.get('confirm_password')
        if new_password and confirm_password and new_password != confirm_password:
            self.add_error('confirm_password', "Passwords do not match.")
        return cleaned_data
