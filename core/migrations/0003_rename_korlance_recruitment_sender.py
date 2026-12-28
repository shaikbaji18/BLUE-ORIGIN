from django.db import migrations


def rename_sender_to_korlance_recruitment(apps, schema_editor):
    SystemSetting = apps.get_model('core', 'SystemSetting')
    for obj in SystemSetting.objects.filter(key='DEFAULT_FROM_EMAIL'):
        if 'KORLANCE Assessments' in (obj.value or ''):
            obj.value = obj.value.replace('KORLANCE Assessments', 'KORLANCE Recruitment')
            obj.save(update_fields=['value'])


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0002_update_system_settings_to_30_questions'),
    ]

    operations = [
        migrations.RunPython(rename_sender_to_korlance_recruitment, migrations.RunPython.noop),
    ]
