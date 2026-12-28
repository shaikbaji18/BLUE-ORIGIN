from django.db import migrations


def seed_32_partner_companies(apps, schema_editor):
    PartnerLogo = apps.get_model('payments', 'PartnerLogo')
    Domain = apps.get_model('domains', 'Domain')
    from payments.services import PARTNER_CATALOG_32

    domain_by_slug = {d.slug: d for d in Domain.objects.all()}
    for idx, (name, label, slug, _web, _color) in enumerate(PARTNER_CATALOG_32, start=1):
        dom = domain_by_slug.get(slug)
        PartnerLogo.objects.update_or_create(
            name=name,
            defaults={
                'domain': dom,
                'domain_label': label,
                'display_order': idx,
                'is_active': True,
            },
        )


def unseed_extra_partners(apps, schema_editor):
    PartnerLogo = apps.get_model('payments', 'PartnerLogo')
    PartnerLogo.objects.exclude(name__in=['Databricks', 'Analyze.ai']).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('payments', '0002_seed_initial_partners'),
    ]

    operations = [
        migrations.RunPython(
            seed_32_partner_companies,
            reverse_code=unseed_extra_partners,
        ),
    ]
