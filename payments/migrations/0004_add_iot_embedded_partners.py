from django.db import migrations


IOT_EMBEDDED_PARTNERS = [
    ("OLA Electronics", "IoT & Embedded Systems", "embedded-systems", 33),
    ("OLA Motors", "EV & Embedded Systems", "iot", 34),
    ("Ather Energy", "EV & Embedded IoT", "embedded-systems", 35),
    ("Euler Motors", "EV & IoT Systems", "iot", 36),
    ("Altizon", "Industrial IoT", "iot", 37),
    ("Cavli Wireless", "Cellular IoT & Embedded", "iot", 38),
    ("STMicroelectronics", "Embedded Semiconductors", "embedded-systems", 39),
    ("Texas Instruments", "Embedded & Analog ICs", "embedded-systems", 40),
]


def add_iot_embedded_partners(apps, schema_editor):
    PartnerLogo = apps.get_model('payments', 'PartnerLogo')
    Domain = apps.get_model('domains', 'Domain')
    domain_by_slug = {d.slug: d for d in Domain.objects.all()}

    for name, label, slug, order in IOT_EMBEDDED_PARTNERS:
        PartnerLogo.objects.update_or_create(
            name=name,
            defaults={
                'domain': domain_by_slug.get(slug),
                'domain_label': label,
                'display_order': order,
                'is_active': True,
            },
        )


def remove_iot_embedded_partners(apps, schema_editor):
    PartnerLogo = apps.get_model('payments', 'PartnerLogo')
    names = [row[0] for row in IOT_EMBEDDED_PARTNERS]
    PartnerLogo.objects.filter(name__in=names).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('domains', '0005_add_robotics_automation_domain_and_questions'),
        ('payments', '0003_seed_32_partner_companies'),
    ]

    operations = [
        migrations.RunPython(add_iot_embedded_partners, reverse_code=remove_iot_embedded_partners),
    ]
