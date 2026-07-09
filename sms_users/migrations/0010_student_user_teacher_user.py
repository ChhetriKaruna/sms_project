# Generated migration — adds nullable user OneToOneField to Student and Teacher.
# null=True, blank=True ensures all existing rows are preserved (no data loss).

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('sms_users', '0009_teacherassignment_assigned_date_and_more'),
    ]

    operations = [
        # Add user link to Student
        migrations.AddField(
            model_name='student',
            name='user',
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='student_profile',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        # Add user link to Teacher
        migrations.AddField(
            model_name='teacher',
            name='user',
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='teacher_profile',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
