from django.db import migrations


ENROLLED_COUNTS = {
    'ai-ml': 2480,
    'full-stack-web-development': 2190,
    'data-science-analytics': 1840,
    'cyber-security': 1620,
    'python-data-science': 1530,
    'python-machine-learning': 1475,
    'cloud-computing': 1410,
    'iot': 1290,
    'robotics-and-automation': 1180,
    'embedded-systems': 1140,
    'mobile-app-development': 1110,
    'vlsi-design': 1090,
    'ui-ux-design': 1075,
    'food-technology': 1050,
    'finance-fintech': 1045,
    'digital-marketing': 1035,
    'business-management': 1030,
    'autocad': 1020,
    'hybrid-vehicles': 1020,
    'project-management': 1015,
    'human-resources': 1010,
    'medical-coding': 1005,
    'agriculture-technology': 1000,
}

SPECIFIC_REVIEWS = {
    'ai-ml': [
        {
            'name': 'Rithvik Narayan',
            'role': 'RVCE Bengaluru • AI & ML Track',
            'rating': 5,
            'comment': 'Fine-tuning LLMs and building FastAPI inference APIs gave me two deployed demos that I walked interviewers through.',
        },
        {
            'name': 'Divya Krishnan',
            'role': 'BMSCE • Machine Learning Intern',
            'rating': 5,
            'comment': 'Weekly architecture feedback from working ML engineers bridged the exact gap between academic notebooks and production code.',
        },
    ],
    'full-stack-web-development': [
        {
            'name': 'Siddharth Nair',
            'role': 'PES University • Full Stack Cohort',
            'rating': 5,
            'comment': 'Shipping REST APIs with proper auth, payment webhooks, and responsive UI components built my confidence for product startups.',
        },
        {
            'name': 'Tanvi Sharma',
            'role': 'MIT Manipal • Web Engineering Intern',
            'rating': 5,
            'comment': 'Git branch code reviews and SQL optimization sprints felt just like working inside an engineering team.',
        },
    ],
    'data-science-analytics': [
        {
            'name': 'Aditya Kulkarni',
            'role': 'NIE Mysuru • Data Science Track',
            'rating': 5,
            'comment': 'Handling messy real-world datasets, SQL window queries, and executive KPI decks helped me clear my analyst technical round.',
        },
        {
            'name': 'Niharika Gowda',
            'role': 'DSCE • Analytics Intern',
            'rating': 5,
            'comment': 'Every module ended with a concrete case study report rather than passive video slides.',
        },
    ],
    'cyber-security': [
        {
            'name': 'Pranav Joshi',
            'role': 'MSRIT • Cybersecurity Track',
            'rating': 5,
            'comment': 'Practicing OWASP threat modeling, packet capture inspection, and writing professional VAPT reports stood out to recruiters.',
        },
        {
            'name': 'Shreya Hegde',
            'role': 'SJCE Mysuru • Security Intern',
            'rating': 5,
            'comment': 'Hands-on remediation exercises made application security concepts click immediately.',
        },
    ],
}


def populate_enrolled_and_reviews(apps, schema_editor):
    Course = apps.get_model('portal', 'Course')
    reviewer_pairs = [
        ('Harshitha Rao', 'Final Year B.E. Graduate'),
        ('Kiran Gowda', 'Pre-Final Year Engineering'),
        ('Meghana Iyer', 'Undergraduate Intern'),
        ('Varun Deshmukh', 'Tech Cohort Alumni'),
        ('Nandini Bhat', 'Graduated Engineering Fellow'),
    ]

    for idx, course in enumerate(Course.objects.all().order_by('id')):
        count = ENROLLED_COUNTS.get(course.slug, 1020 + (idx * 35))
        course.enrolled_count = count

        if course.slug in SPECIFIC_REVIEWS:
            course.reviews_json = SPECIFIC_REVIEWS[course.slug]
        else:
            r1_name, r1_role = reviewer_pairs[idx % len(reviewer_pairs)]
            r2_name, r2_role = reviewer_pairs[(idx + 2) % len(reviewer_pairs)]
            course.reviews_json = [
                {
                    'name': r1_name,
                    'role': f'{r1_role} • {course.title}',
                    'rating': 5,
                    'comment': f'The hands-on {course.title} capstone and mentor code reviews gave me verifiable project proof during campus placements.',
                },
                {
                    'name': r2_name,
                    'role': f'{r2_role} • {course.title}',
                    'rating': 5,
                    'comment': f'Structured milestone sprints in {course.title} turned classroom theory into practical confidence.',
                },
            ]
        course.save(update_fields=['enrolled_count', 'reviews_json'])


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('portal', '0007_course_enrolled_count'),
    ]

    operations = [
        migrations.RunPython(populate_enrolled_and_reviews, reverse_code=noop_reverse),
    ]
