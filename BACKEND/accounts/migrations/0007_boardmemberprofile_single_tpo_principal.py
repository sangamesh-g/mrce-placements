from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0006_studentprofile_github_url_and_more'),
    ]

    operations = [
        migrations.AddConstraint(
            model_name='boardmemberprofile',
            constraint=models.UniqueConstraint(
                fields=('designation',),
                condition=Q(designation='tpo'),
                name='unique_tpo_designation',
            ),
        ),
        migrations.AddConstraint(
            model_name='boardmemberprofile',
            constraint=models.UniqueConstraint(
                fields=('designation',),
                condition=Q(designation='principal'),
                name='unique_principal_designation',
            ),
        ),
    ]