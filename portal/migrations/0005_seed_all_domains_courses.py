from decimal import Decimal
from django.db import migrations


EXTRA_DOMAIN_DEFAULTS = {
    'agriculture-technology': ('fa-seedling', 'sphere', 'Precision agronomy, drone telemetry, soil analytics & smart farm automation.'),
    'autocad': ('fa-compass-drafting', 'octahedron', '2D/3D parametric CAD drafting, mechanical assemblies & civil blueprint modeling.'),
    'business-management': ('fa-briefcase', 'dodecahedron', 'Strategic operations, unit economics, market expansion & executive leadership.'),
    'digital-marketing': ('fa-bullhorn', 'torus', 'Performance growth funnels, SEO/SEM analytics, brand positioning & attribution.'),
    'embedded-systems': ('fa-microchip', 'icosahedron', 'ARM Cortex firmware, RTOS scheduling, SPI/I2C/CAN buses & hardware validation.'),
    'finance-fintech': ('fa-coins', 'octahedron', 'Financial modeling, payment rails, risk analytics & digital banking architecture.'),
    'human-resources': ('fa-people-group', 'sphere', 'Talent acquisition lifecycles, people analytics, HRIS workflows & culture building.'),
    'hybrid-vehicles': ('fa-car-battery', 'torus_knot', 'EV/HEV powertrains, BMS algorithms, regenerative braking & thermal management.'),
    'medical-coding': ('fa-notes-medical', 'dodecahedron', 'ICD-10-CM, CPT, HCPCS classification, clinical audit & healthcare compliance.'),
    'mobile-app-development': ('fa-mobile-screen-button', 'icosahedron', 'Cross-platform Flutter/Kotlin/Swift apps, offline sync & mobile performance.'),
    'project-management': ('fa-diagram-project', 'torus', 'Agile delivery, sprint forecasting, risk governance & stakeholder execution.'),
    'python-data-science': ('fa-code', 'torus_knot', 'NumPy/Pandas engineering, statistical modeling & reproducible insight pipelines.'),
    'python-machine-learning': ('fa-robot', 'torus_knot', 'Scikit-Learn workflows, ensemble tuning, feature stores & ML evaluation.'),
    'ui-ux-design': ('fa-pen-nib', 'sphere', 'Design systems, Figma prototyping, usability testing & motion choreography.'),
    'vlsi-design': ('fa-memory', 'dodecahedron', 'Verilog/SystemVerilog RTL design, STA timing closure & ASIC verification flows.'),
}


def seed_remaining_domain_courses(apps, schema_editor):
    Course = apps.get_model('portal', 'Course')
    Domain = apps.get_model('domains', 'Domain')

    domains = Domain.objects.filter(is_active=True).exclude(slug='general-aptitude').order_by('name')
    themes = ['torus_knot', 'icosahedron', 'octahedron', 'dodecahedron', 'torus', 'sphere']

    for idx, dom in enumerate(domains, start=1):
        icon, theme, fallback_tagline = EXTRA_DOMAIN_DEFAULTS.get(
            dom.slug,
            ('fa-cube', themes[idx % len(themes)], dom.description or f'Industry-grade practical mastery and capstone sprints in {dom.name}.'),
        )
        badge = 'Technical Track' if getattr(dom, 'is_technical', True) else 'Management Track'

        course = Course.objects.filter(domain=dom).first() or Course.objects.filter(slug=dom.slug).first()
        if course:
            if not course.domain_id:
                course.domain = dom
                course.save(update_fields=['domain'])
            continue

        Course.objects.get_or_create(
            slug=dom.slug,
            defaults={
                'title': dom.name,
                'domain': dom,
                'tagline': fallback_tagline[:260],
                'duration_label': '1 / 2 / 3 / 6 Months',
                'price': Decimal('4999.00'),
                'original_price': Decimal('14999.00'),
                'badge_text': badge,
                'accent_color': '#8B5CF6',
                'icon_class': icon,
                'theme_3d': theme,
                'highlights': f'Core {dom.name} Architecture|Mentored Live Project Sprint|Offer, Joining & Completion Documentation',
                'syllabus_json': [
                    {'week': 'Phase 01', 'title': f'{dom.name} Core Foundations', 'topics': 'Architectural principles, tooling workflows & industry standards'},
                    {'week': 'Phase 02', 'title': 'Applied System Implementation', 'topics': 'Real-world labs, hands-on problem solving & mentor checkpoints'},
                    {'week': 'Phase 03', 'title': 'Collaborative Capstone Sprint', 'topics': 'End-to-end build delivery, peer reviews & metric validation'},
                    {'week': 'Phase 04', 'title': 'Portfolio Defence & Career Prep', 'topics': 'Final technical presentation & placement readiness evaluation'},
                ],
                'usp_json': [
                    {'icon': 'fa-cubes', 'title': 'Applied Capstone Build', 'desc': f'Ship tangible {dom.name} artifacts reviewed by industry mentors.'},
                    {'icon': 'fa-compass', 'title': 'Structured Mentorship', 'desc': 'Weekly architecture guidance and debugging reviews.'},
                    {'icon': 'fa-bolt', 'title': 'Hands-On Workflows', 'desc': 'Practical industry tools rather than passive textbook slides.'},
                    {'icon': 'fa-briefcase', 'title': 'Placement Aligned', 'desc': 'Evaluation deliverables recognized by our startup hiring network.'},
                ],
                'deliverables_json': [
                    'Verified Course Completion Certificate',
                    'Official Internship Offer & Joining Documentation',
                    f'{dom.name} Capstone Project Portfolio',
                    'Dedicated 1:1 Technical Mentorship Sessions',
                    'Performance Assessment Report & Letter of Recommendation',
                ],
                'reviews_json': [
                    {
                        'name': '[STUDENT_NAME_01]',
                        'role': f'{dom.name} Cohort',
                        'rating': 5,
                        'comment': '[REPLACE_WITH_VERIFIED_STUDENT_REVIEW_01]',
                    },
                    {
                        'name': '[STUDENT_NAME_02]',
                        'role': f'{dom.name} Cohort',
                        'rating': 5,
                        'comment': '[REPLACE_WITH_VERIFIED_STUDENT_REVIEW_02]',
                    },
                ],
                'is_active': True,
                'display_order': 20 + idx,
            },
        )


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('portal', '0004_populate_course_details'),
    ]

    operations = [
        migrations.RunPython(seed_remaining_domain_courses, reverse_code=noop_reverse),
    ]
