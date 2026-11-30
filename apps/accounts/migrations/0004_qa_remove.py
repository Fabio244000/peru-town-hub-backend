from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0003_qa_add'),
    ]

    operations = [
        # Not marked as contract on purpose: CI must reject it.
        migrations.RemoveField(model_name='user', name='qa_added_at'),
    ]
