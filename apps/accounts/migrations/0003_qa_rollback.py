from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_registration_fields'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='qa_rollback_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
