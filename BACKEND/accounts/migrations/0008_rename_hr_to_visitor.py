from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def forwards_rename_hr_role(apps, schema_editor):
    User = apps.get_model('accounts', 'User')
    User.objects.filter(role='hr').update(role='visitor')


def backwards_rename_hr_role(apps, schema_editor):
    User = apps.get_model('accounts', 'User')
    User.objects.filter(role='visitor').update(role='hr')


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0007_boardmemberprofile_single_tpo_principal'),
    ]

    operations = [
        migrations.RunPython(forwards_rename_hr_role, backwards_rename_hr_role),
        migrations.RenameModel(
            old_name='HRProfile',
            new_name='VisitorProfile',
        ),
        migrations.AlterModelOptions(
            name='visitorprofile',
            options={
                'verbose_name': 'Visitor Profile',
                'verbose_name_plural': 'Visitor Profiles',
            },
        ),
        migrations.AlterField(
            model_name='user',
            name='role',
            field=models.CharField(
                choices=[
                    ('student', 'Student'),
                    ('faculty', 'Faculty'),
                    ('board_member', 'Placement Board Member'),
                    ('visitor', 'Visitor'),
                ],
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name='visitorprofile',
            name='user',
            field=models.OneToOneField(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='visitor_profile',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
