from django.db import migrations


def update_settings(apps, schema_editor):
    SystemSetting = apps.get_model('core', 'SystemSetting')
    SystemSetting.objects.update_or_create(
        key='EXAM_DURATION_MINUTES',
        defaults={'value': '30', 'description': 'Official exam duration in minutes'}
    )
    SystemSetting.objects.update_or_create(
        key='QUESTIONS_PER_EXAM',
        defaults={'value': '30', 'description': 'Number of questions presented per exam'}
    )


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(update_settings, reverse_code=migrations.RunPython.noop),
    ]
