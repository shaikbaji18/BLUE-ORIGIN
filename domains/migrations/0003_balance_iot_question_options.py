from django.db import migrations


def balance_iot_question_options(apps, schema_editor):
    Domain = apps.get_model('domains', 'Domain')
    Question = apps.get_model('questions', 'Question')
    from questions.iot_domain_questions import get_iot_questions

    domain = Domain.objects.filter(slug='iot').first()
    if not domain:
        return

    for q_data in get_iot_questions():
        Question.objects.update_or_create(
            domain=domain,
            question_text=q_data['question_text'],
            defaults={
                'question_type': 'domain',
                'option_a': q_data['option_a'],
                'option_b': q_data['option_b'],
                'option_c': q_data['option_c'],
                'option_d': q_data['option_d'],
                'correct_option': q_data['correct_option'],
                'difficulty': q_data['difficulty'],
                'marks': 2,
                'is_active': True,
            }
        )


class Migration(migrations.Migration):

    dependencies = [
        ('domains', '0002_add_iot_domain_and_questions'),
    ]

    operations = [
        migrations.RunPython(balance_iot_question_options, reverse_code=migrations.RunPython.noop),
    ]
