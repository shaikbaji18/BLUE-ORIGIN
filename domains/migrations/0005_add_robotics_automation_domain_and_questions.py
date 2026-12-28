from django.db import migrations


def add_robotics_automation_domain_and_questions(apps, schema_editor):
    Domain = apps.get_model('domains', 'Domain')
    Question = apps.get_model('questions', 'Question')
    from questions.robotics_domain_questions import get_robotics_questions

    domain, _ = Domain.objects.get_or_create(
        slug='robotics-and-automation',
        defaults={
            'name': 'Robotics and Automation',
            'description': 'Covers robot kinematics (DOF, DH parameters, Jacobian), SCARA/Delta/AMR/cobots, sensors (LiDAR, encoders, IMU), actuators & PID control, PLC/SCADA automation, ROS 2 navigation, and ISO safety.',
            'is_active': True,
        }
    )

    for q_data in get_robotics_questions():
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
                'is_active': True,
            }
        )


def remove_robotics_automation_domain(apps, schema_editor):
    Domain = apps.get_model('domains', 'Domain')
    Domain.objects.filter(slug='robotics-and-automation').delete()


class Migration(migrations.Migration):

    dependencies = [
        ('domains', '0004_add_food_technology_domain_and_questions'),
    ]

    operations = [
        migrations.RunPython(
            add_robotics_automation_domain_and_questions,
            reverse_code=remove_robotics_automation_domain,
        ),
    ]

