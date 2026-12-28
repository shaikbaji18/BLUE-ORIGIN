from django.db import migrations


def add_iot_domain_and_questions(apps, schema_editor):
    Domain = apps.get_model('domains', 'Domain')
    Question = apps.get_model('questions', 'Question')
    from questions.iot_domain_questions import get_iot_questions

    domain, _ = Domain.objects.get_or_create(
        slug='iot',
        defaults={
            'name': 'Internet of Things (IoT)',
            'description': 'Covers IoT architecture, sensors, actuators, microcontrollers (Arduino, ESP32, Raspberry Pi), protocols (MQTT, CoAP, BLE, LoRaWAN), edge computing, and cloud IoT integration.',
            'is_active': True
        }
    )

    iot_questions = get_iot_questions()
    for q_data in iot_questions:
        Question.objects.get_or_create(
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
                'is_active': True
            }
        )


def remove_iot_domain(apps, schema_editor):
    Domain = apps.get_model('domains', 'Domain')
    Domain.objects.filter(slug='iot').delete()


class Migration(migrations.Migration):

    dependencies = [
        ('domains', '0001_initial'),
        ('questions', '0002_question_question_type'),
    ]

    operations = [
        migrations.RunPython(add_iot_domain_and_questions, reverse_code=remove_iot_domain),
    ]
