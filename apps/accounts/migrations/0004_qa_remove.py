from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0003_qa_add'),
    ]

    operations = [
        migrations.RemoveField(model_name='user', name='qa_added_at'),
    ]
