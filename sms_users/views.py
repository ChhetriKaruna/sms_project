from django.shortcuts import render, redirect

from django.contrib.auth import authenticate
from django.contrib.auth import login
from django.contrib.auth import logout
from django.http import HttpResponse

def home(request):
    return HttpResponse("Home Page")
from django.contrib.auth.decorators import login_required
def login_view(request):

    if request.method == "POST":

        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            # ROLE CHECKING
            if user.groups.filter(name='Admin').exists():
                return redirect('admin_dashboard')

            elif user.groups.filter(name='Teacher').exists():
                return redirect('teacher_dashboard')

            elif user.groups.filter(name='Student').exists():
                return redirect('student_dashboard')

            else:
                return redirect('login')

        else:
            return render(request, 'sms_users/login.html', {
                'error': 'Invalid username or password'
            })

    return render(request, 'sms_users/login.html')
#logout 

def logout_view(request):
    logout(request)
    return redirect('login')

#Admin Dashboard 
@login_required
def admin_dashboard(request):
    return render(request, 'sms_users/admin_dashboard.html')

#Teacher Dashboard
@login_required
def teacher_dashboard(request):
    return render(request, 'sms_users/teacher_dashboard.html')

#Student Dashboard
@login_required
def student_dashboard(request):
    return render(request, 'sms_users/student_dashboard.html')



