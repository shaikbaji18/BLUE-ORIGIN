from django.db import migrations


def add_food_technology_domain_and_questions(apps, schema_editor):
    Domain = apps.get_model('domains', 'Domain')
    Question = apps.get_model('questions', 'Question')
    from questions.food_tech_domain_questions import get_food_tech_questions

    domain, _ = Domain.objects.get_or_create(
        slug='food-technology',
        defaults={
            'name': 'Food Technology',
            'description': 'Covers food processing, food chemistry, microbiology, HACCP & ISO 22000 food safety, FSSAI regulations, thermal/non-thermal preservation, packaging barriers, and quality assurance.',
            'is_active': True,
        }
    )

    for q_data in get_food_tech_questions():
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


def remove_food_technology_domain(apps, schema_editor):
    Domain = apps.get_model('domains', 'Domain')
    Domain.objects.filter(slug='food-technology').delete()


class Migration(migrations.Migration):

    dependencies = [
        ('domains', '0003_balance_iot_question_options'),
    ]

    operations = [
        migrations.RunPython(
            add_food_technology_domain_and_questions,
            reverse_code=remove_food_technology_domain,
        ),
    ]
