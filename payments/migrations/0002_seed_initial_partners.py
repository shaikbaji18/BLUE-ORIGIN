from django.db import migrations


def seed_initial_partners(apps, schema_editor):
    PartnerLogo = apps.get_model('payments', 'PartnerLogo')
    Domain = apps.get_model('domains', 'Domain')

    ds_domain = Domain.objects.filter(slug='data-science-analytics').first()
    ai_domain = Domain.objects.filter(slug='ai-ml').first()

    PartnerLogo.objects.get_or_create(
        name='Databricks',
        defaults={
            'domain': ds_domain,
            'domain_label': 'Data Science & Analytics',
            'display_order': 1,
            'is_active': True,
        },
    )
    PartnerLogo.objects.get_or_create(
        name='Analyze.ai',
        defaults={
            'domain': ai_domain,
            'domain_label': 'AI & Machine Learning',
            'display_order': 2,
            'is_active': True,
        },
    )


def remove_initial_partners(apps, schema_editor):
    PartnerLogo = apps.get_model('payments', 'PartnerLogo')
    PartnerLogo.objects.filter(name__in=['Databricks', 'Analyze.ai']).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('domains', '0005_add_robotics_automation_domain_and_questions'),
        ('payments', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(
            seed_initial_partners,
            reverse_code=remove_initial_partners,
        ),
    ]
