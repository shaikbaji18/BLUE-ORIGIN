"""
Management command to seed the 20 official KORLANCE domains and 1,000 domain-specific MCQs.
Difficulty breakdown per domain:
- 15 Easy
- 25 Medium
- 10 Hard
Total: 50 per domain * 20 domains = 1,000 Questions.
"""

from django.core.management.base import BaseCommand
from django.db import transaction
from domains.models import Domain
from questions.models import Question

DOMAIN_DEFINITIONS = [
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
    ("Human Resources", "human-resources", "Covers talent acquisition, employee lifecycle, HR analytics, performance appraisal systems, labor laws, and corporate DEI.")
]

class Command(BaseCommand):
    help = "Seeds all 20 KORLANCE domains and 1,000 questions (50 per domain: 15 Easy, 25 Medium, 10 Hard)"

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Starting KORLANCE Question Bank Seeder..."))
        
        # We will import the generator helper to construct questions
        from questions.seed_data import generate_all_questions
        
        with transaction.atomic():
            total_q_created = 0
            for name, slug, desc in DOMAIN_DEFINITIONS:
                domain, created = Domain.objects.get_or_create(
                    slug=slug,
                    defaults={'name': name, 'description': desc, 'is_active': True}
                )
                if not created and domain.name != name:
                    domain.name = name
                    domain.save()
                
                # Check current questions
                existing_count = domain.questions.count()
                if existing_count >= 50:
                    self.stdout.write(self.style.SUCCESS(f"Domain '{name}' already has {existing_count} questions."))
                    continue
                
                # Delete existing if incomplete
                domain.questions.all().delete()
                
                # Generate questions
                questions_data = generate_all_questions(slug)
                q_objs = [
                    Question(
                        domain=domain,
                        question_text=q['text'],
                        option_a=q['a'],
                        option_b=q['b'],
                        option_c=q['c'],
                        option_d=q['d'],
                        correct_option=q['ans'],
                        difficulty=q['diff'],
                        marks=2,
                        is_active=True
                    )
                    for q in questions_data
                ]
                Question.objects.bulk_create(q_objs)
                total_q_created += len(q_objs)
                self.stdout.write(self.style.SUCCESS(f"Created {len(q_objs)} questions for '{name}'."))

        self.stdout.write(self.style.SUCCESS(f"Successfully seeded {total_q_created} questions across 20 domains!"))

