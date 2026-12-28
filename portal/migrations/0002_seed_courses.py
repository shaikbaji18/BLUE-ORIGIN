from decimal import Decimal
from django.db import migrations


def seed_initial_courses(apps, schema_editor):
    Course = apps.get_model('portal', 'Course')
    Domain = apps.get_model('domains', 'Domain')

    featured = [
        ('ai-ml', 'AI & Machine Learning Internship', 'Deep learning, transformers, LLMs, computer vision & real-world model deployment.', '8 / 12 Weeks', Decimal('4999.00'), Decimal('14999.00'), '#A100FF', 'Live AI Labs|Capstone Deployment|Offer & Credit Certificates'),
        ('full-stack-web-development', 'Full Stack Web Engineering', 'Modern React, Node/Django APIs, scalable SQL/NoSQL systems & cloud CI/CD.', '8 / 12 Weeks', Decimal('4999.00'), Decimal('14999.00'), '#38BDF8', 'Production Web Apps|API & DB Design|Pre-Placement Readiness'),
        ('data-science-analytics', 'Data Science & Analytics', 'Statistical inference, Python EDA, Power BI dashboards & business storytelling.', '8 / 12 Weeks', Decimal('4499.00'), Decimal('13999.00'), '#10B981', 'Real Industry Datasets|BI Visualizations|Performance Report & LOR'),
        ('cyber-security', 'Cyber Security & Ethical Hacking', 'OWASP Top 10, network defense, SOC workflows & penetration testing labs.', '8 / 12 Weeks', Decimal('4999.00'), Decimal('14999.00'), '#F43F5E', 'Red/Blue Team Labs|Security Audits|Verified Internship Certificate'),
        ('cloud-computing', 'Cloud Computing & DevOps', 'AWS/Azure architecture, Docker, Kubernetes & automated cloud infrastructure.', '8 / 12 Weeks', Decimal('4999.00'), Decimal('14999.00'), '#6366F1', 'Cloud Sandbox Labs|CI/CD Automation|Startup Interview Connects'),
        ('iot', 'Internet of Things (IoT)', 'ESP32/ARM firmware, MQTT/CoAP telemetry, sensor fusion & cloud dashboards.', '8 / 12 Weeks', Decimal('4499.00'), Decimal('13999.00'), '#F59E0B', 'Hardware Protocols|Edge Telemetry|Offer & Joining Documentation'),
        ('robotics-and-automation', 'Robotics & Automation', 'Kinematics, PID/PLC/SCADA control, ROS 2 navigation, SLAM & industrial safety.', '8 / 12 Weeks', Decimal('5499.00'), Decimal('15999.00'), '#EC4899', 'Motion Kinematics|ROS 2 & PLC Control|Pre-Placement Assurance'),
        ('food-technology', 'Food Technology & Quality', 'HACCP, ISO 22000, FSSAI compliance, thermal processing & QA validation.', '8 / 12 Weeks', Decimal('4499.00'), Decimal('12999.00'), '#22C55E', 'HACCP & ISO 22000|Quality Assurance Labs|Credit & Internship Docs'),
    ]

    for order, (slug, title, tagline, dur, price, orig, color, highlights) in enumerate(featured, start=1):
        dom = Domain.objects.filter(slug=slug).first()
        Course.objects.get_or_create(
            slug=slug,
            defaults={
                'title': title,
                'domain': dom,
                'tagline': tagline,
                'duration_label': dur,
                'price': price,
                'original_price': orig,
                'badge_text': 'AICTE & VTU Aligned',
                'accent_color': color,
                'highlights': highlights,
                'is_active': True,
                'display_order': order,
            },
        )


def unseed_courses(apps, schema_editor):
    Course = apps.get_model('portal', 'Course')
    Course.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('domains', '0005_add_robotics_automation_domain_and_questions'),
        ('portal', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_initial_courses, reverse_code=unseed_courses),
    ]
