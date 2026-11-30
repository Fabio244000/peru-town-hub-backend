from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_registration_fields'),
    ]

    operations = [
        # No reverse on purpose: CI must reject it.
        migrations.RunSQL('SELECT 1'),
    ]
