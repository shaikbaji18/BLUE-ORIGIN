"""
Master Database Seeder for BLUE ORIGIN Internship & Recruitment Platform
Populates all 23 domains and 1,150 domain-specific items (50 per domain).
Also creates initial system settings and superuser.
"""

import os
import sys
import django

# Setup Django
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(BASE_DIR)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'korlance_portal.settings')
django.setup()

from django.db import transaction
from django.contrib.auth.models import User
from core.models import SystemSetting
from domains.models import Domain
from questions.models import Question

from questions.bank_definitions_1 import get_domain_questions_part1
from questions.bank_definitions_2 import build_domain_questions_part2
from questions.bank_definitions_3 import get_additional_domains_data
from questions.bank_definitions_4 import get_domain_questions_part4
from questions.bank_definitions_5 import get_domain_questions_part5
from questions.bank_definitions_6 import get_domain_questions_part6
from questions.bank_definitions_7 import get_domain_questions_part7
from questions.iot_domain_questions import get_iot_questions
from questions.food_tech_domain_questions import get_food_tech_questions
from questions.robotics_domain_questions import get_robotics_questions

DOMAIN_METADATA = [
    ("Artificial Intelligence & Machine Learning (AI & ML)", "ai-ml", "Covers supervised/unsupervised learning, deep neural networks, transformers, optimization, and computer vision."),
    ("UI/UX Design", "ui-ux-design", "Covers design thinking, user research, wireframing, WCAG accessibility, design systems, heuristics, and prototyping."),
    ("Full Stack Web Development", "full-stack-web-development", "Covers frontend modern frameworks, backend REST/GraphQL APIs, database architecture, caching, and web security."),
    ("Mobile App Development (iOS/Android)", "mobile-app-development", "Covers Swift/SwiftUI, Kotlin/Jetpack Compose, app lifecycles, memory management, and reactive patterns."),
    ("Cloud Computing", "cloud-computing", "Covers AWS, Azure, GCP, container orchestration, serverless, VPC networking, IAM, and cloud security architectures."),
    ("Cyber Security", "cyber-security", "Covers ethical hacking, OWASP Top 10, penetration testing, cryptography, network defenses, SIEM, and SOC operations."),
    ("Data Science & Analytics", "data-science-analytics", "Covers statistical modeling, EDA, hypothesis testing, Pandas/NumPy, data warehousing, BI, and ETL pipelines."),
    ("Finance & FinTech", "finance-fintech", "Covers corporate finance, capital markets, valuation, payments gateways, blockchain, algorithmic trading, and KYC/AML."),
    ("Project Management", "project-management", "Covers Agile, Scrum, Kanban, Waterfall, risk management, Earned Value Management (EVM), and stakeholder communications."),
    ("Business Management", "business-management", "Covers corporate strategy, SWOT/PESTLE analysis, Porter's Five Forces, supply chain, financial analysis, and governance."),
    ("AutoCAD", "autocad", "Covers 2D drafting, 3D modeling, coordinate systems, layers, dynamic blocks, GD&T, viewports, and CAD standards."),
    ("Agriculture Technology", "agriculture-technology", "Covers precision farming, IoT crop sensing, NDVI satellite monitoring, drone automation, hydroponics, and soil telemetry."),
    ("Medical Coding", "medical-coding", "Covers ICD-10-CM/PCS, CPT, HCPCS Level II, medical necessity, HIPAA, DRG billing, and modifier applications."),
    ("Hybrid Vehicles", "hybrid-vehicles", "Covers series/parallel powertrains, battery management systems (BMS), regenerative braking, motor inverters, and EV safety."),
    ("Embedded Systems", "embedded-systems", "Covers microcontrollers (ARM Cortex, AVR), RTOS, SPI/I2C/UART/CAN buses, timers, interrupts, and bare-metal firmware."),
    ("VLSI Design", "vlsi-design", "Covers CMOS logic, Verilog/VHDL, static timing analysis (STA), clock tree synthesis, ASIC physical design, and DRC/LVS."),
    ("Digital Marketing", "digital-marketing", "Covers technical SEO, Google Ads/PPC, ROAS/CAC analytics, programmatic display, email funnels, and social performance."),
    ("Python with Data Science", "python-data-science", "Covers Python idiomatic programming, NumPy vectorization, Pandas operations, SciPy stats, and Matplotlib/Seaborn visualization."),
    ("Python with Machine Learning", "python-machine-learning", "Covers Scikit-Learn pipelines, model evaluation metrics, hyperparameter tuning, PyTorch/TensorFlow, and model deployment."),
    ("Human Resources", "human-resources", "Covers talent acquisition, employee lifecycle, HR analytics, performance appraisal systems, labor laws, and corporate DEI."),
    ("Internet of Things (IoT)", "iot", "Covers IoT architecture, sensors, actuators, microcontrollers (Arduino, ESP32, Raspberry Pi), protocols (MQTT, CoAP, BLE, LoRaWAN), edge computing, and cloud IoT integration."),
    ("Food Technology", "food-technology", "Covers food processing, food chemistry, microbiology, HACCP & ISO 22000 food safety, FSSAI regulations, thermal/non-thermal preservation, packaging barriers, and quality assurance."),
    ("Robotics and Automation", "robotics-and-automation", "Covers robot kinematics (DOF, DH parameters, Jacobian), SCARA/Delta/AMR/cobots, sensors (LiDAR, encoders, IMU), actuators & PID control, PLC/SCADA automation, ROS 2 navigation, and ISO safety.")
]

def seed_all():
    print("=" * 70)
    print("BLUE ORIGIN PRIVATE LIMITED - PLATFORM DATABASE SEEDER")
    print("=" * 70)

    # Combine all question sources
    all_questions_bank = {}
    all_questions_bank.update(get_domain_questions_part1())
    all_questions_bank.update(build_domain_questions_part2())
    all_questions_bank.update(get_additional_domains_data())
    all_questions_bank.update(get_domain_questions_part4())
    all_questions_bank.update(get_domain_questions_part5())
    all_questions_bank.update(get_domain_questions_part6())
    all_questions_bank.update(get_domain_questions_part7())

    # Load IoT, Food Technology & Robotics and Automation Domain Questions
    for slug_key, loader_fn in [
        ('iot', get_iot_questions),
        ('food-technology', get_food_tech_questions),
        ('robotics-and-automation', get_robotics_questions),
    ]:
        raw_qs = loader_fn()
        all_questions_bank[slug_key] = {
            'easy': [q for q in raw_qs if q.get('difficulty') == 'Easy'],
            'medium': [q for q in raw_qs if q.get('difficulty') == 'Medium'],
            'hard': [q for q in raw_qs if q.get('difficulty') == 'Hard'],
        }

    print(f"Total domains loaded in definitions: {len(all_questions_bank)}")

    with transaction.atomic():
        # 1. Initialize System Settings
        admin_default = os.environ.get('ADMIN_DEFAULT_EMAIL', 'blueoriginhr@gmail.com')
        SystemSetting.set_value('ADMIN_NOTIFICATION_EMAIL', admin_default, 'Admin email for consolidated Excel reports')
        SystemSetting.set_value('EXAM_DURATION_MINUTES', '30', 'Official exam duration in minutes')
        SystemSetting.set_value('QUESTIONS_PER_EXAM', '30', 'Number of questions presented per exam')
        SystemSetting.set_value('MARKS_PER_QUESTION', '2', 'Marks awarded for each correct answer')
        SystemSetting.set_value('SMTP_HOST', 'smtp.gmail.com', 'SMTP Host')
        SystemSetting.set_value('SMTP_PORT', '587', 'SMTP Port')
        SystemSetting.set_value('SMTP_USER', os.environ.get('EMAIL_HOST_USER', 'blueoriginhr@gmail.com'), 'SMTP Username/Email')
        SystemSetting.set_value('SMTP_PASSWORD', os.environ.get('EMAIL_HOST_PASSWORD', ''), 'SMTP App Password')
        SystemSetting.set_value('SMTP_USE_TLS', 'True', 'Use TLS for SMTP')
        SystemSetting.set_value('DEFAULT_FROM_EMAIL', os.environ.get('DEFAULT_FROM_EMAIL', 'BLUE ORIGIN Recruitment <blueoriginhr@gmail.com>'), 'From Email')
        print("[OK] System Settings initialized.")

        # 2. Create Default Admin User (never hardcode fallback passwords in production)
        admin_initial_pw = os.environ.get('ADMIN_INITIAL_PASSWORD', '').strip()
        admin_user, created = User.objects.get_or_create(username='admin')
        if created:
            if not admin_initial_pw:
                raise RuntimeError('Set ADMIN_INITIAL_PASSWORD in .env before creating the initial admin user.')
            admin_user.set_password(admin_initial_pw)
            admin_user.email = admin_default
            admin_user.is_staff = True
            admin_user.is_superuser = True
            admin_user.save()
            print("[OK] Default Admin User created: username='admin'")
        else:
            if admin_initial_pw:
                admin_user.set_password(admin_initial_pw)
            admin_user.email = admin_default
            admin_user.is_staff = True
            admin_user.is_superuser = True
            admin_user.save()
            print("[OK] Default Admin User verified: username='admin'")

        # 3. Seed Domains and 1,000 Questions
        total_seeded_questions = 0

        for name, slug, desc in DOMAIN_METADATA:
            domain, d_created = Domain.objects.get_or_create(
                slug=slug,
                defaults={'name': name, 'description': desc, 'is_active': True}
            )
            if not d_created and domain.name != name:
                domain.name = name
                domain.save()

            domain_data = all_questions_bank.get(slug)
            if not domain_data:
                print(f"[ERROR] Missing question data for domain slug: {slug}")
                continue

            easy_list = domain_data.get('easy', [])
            med_list = domain_data.get('medium', [])
            hard_list = domain_data.get('hard', [])

            print(f"Domain: {name} (Slug: {slug}) -> Easy: {len(easy_list)}, Med: {len(med_list)}, Hard: {len(hard_list)} -> Total: {len(easy_list)+len(med_list)+len(hard_list)}")

            # Prepare all 50 target items: list of (item, difficulty)
            target_items = (
                [(it, 'Easy') for it in easy_list] +
                [(it, 'Medium') for it in med_list] +
                [(it, 'Hard') for it in hard_list]
            )

            existing_qs = list(domain.questions.all().order_by('id'))

            # Update existing questions in-place (preserving FKs from StudentAnswer)
            for idx, (item, diff) in enumerate(target_items):
                if isinstance(item, dict):
                    q_text = item['question_text']
                    opt_a = item['option_a']
                    opt_b = item['option_b']
                    opt_c = item['option_c']
                    opt_d = item['option_d']
                    corr = item['correct_option']
                else:
                    q_text, opt_a, opt_b, opt_c, opt_d, corr = item[0], item[1], item[2], item[3], item[4], item[5]

                if idx < len(existing_qs):
                    q_obj = existing_qs[idx]
                    q_obj.question_text = q_text
                    q_obj.option_a = opt_a
                    q_obj.option_b = opt_b
                    q_obj.option_c = opt_c
                    q_obj.option_d = opt_d
                    q_obj.correct_option = corr
                    q_obj.difficulty = diff
                    q_obj.marks = 2
                    q_obj.is_active = True
                    q_obj.save()
                else:
                    Question.objects.create(
                        domain=domain,
                        question_text=q_text,
                        option_a=opt_a,
                        option_b=opt_b,
                        option_c=opt_c,
                        option_d=opt_d,
                        correct_option=corr,
                        difficulty=diff,
                        marks=2,
                        is_active=True
                    )

            count = len(target_items)
            total_seeded_questions += count
            print(f"  --> Seeded {count} questions for '{domain.name}'")

    print("=" * 70)
    print(f"SUCCESS: Seeded {total_seeded_questions} questions across {len(DOMAIN_METADATA)} domains!")
    print("=" * 70)

if __name__ == '__main__':
    seed_all()

