import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sms_core.settings')
import django
django.setup()
from django.contrib.auth.models import User, Group

user = User.objects.filter(username='admin1').first()
print('admin_user_exists', bool(user))
