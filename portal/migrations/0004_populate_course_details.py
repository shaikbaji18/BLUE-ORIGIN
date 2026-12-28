from django.db import migrations


COURSE_METADATA = {
    'ai-ml': {
        'icon': 'fa-brain',
        'theme_3d': 'torus_knot',
        'syllabus': [
            {'week': 'Phase 01', 'title': 'Neural Foundations & PyTorch Tensor Ops', 'topics': 'Autograd mechanics, optimization landscapes, modern regularization'},
            {'week': 'Phase 02', 'title': 'Transformers, Attention & LLM Fine-Tuning', 'topics': 'Multi-head attention, LoRA/PEFT tuning, RAG pipelines & vector search'},
            {'week': 'Phase 03', 'title': 'Computer Vision & Multimodal Inference', 'topics': 'CNN backbones, spatial embeddings, real-time object evaluation'},
            {'week': 'Phase 04', 'title': 'Production Deployment & Capstone Defence', 'topics': 'FastAPI model serving, containerization, latency benchmarking & demo'},
        ],
        'usp': [
            {'icon': 'fa-microchip', 'title': 'Live Architecture Sprints', 'desc': 'Build real inference pipelines instead of passive notebook tutorials.'},
            {'icon': 'fa-code-branch', 'title': 'Mentor Code Audits', 'desc': 'Weekly architecture reviews from practicing ML engineers.'},
            {'icon': 'fa-cubes', 'title': 'Deployable AI Artifacts', 'desc': 'Graduate with hosted demos and benchmarked evaluation reports.'},
            {'icon': 'fa-compass', 'title': 'Career Readiness Track', 'desc': 'Structured technical interview prep focused on ML system design.'},
        ],
    },
    'full-stack-web-development': {
        'icon': 'fa-layer-group',
        'theme_3d': 'icosahedron',
        'syllabus': [
            {'week': 'Phase 01', 'title': 'Frontend Architecture & Component Systems', 'topics': 'Accessible UI state, responsive design tokens, interactive client workflows'},
            {'week': 'Phase 02', 'title': 'Backend APIs, Auth & Relational Data', 'topics': 'RESTful & webhook security, relational modeling, query optimization'},
            {'week': 'Phase 03', 'title': 'Payments, Queues & Real-Time UI', 'topics': 'Idempotent transactions, async background dispatches, state synchronization'},
            {'week': 'Phase 04', 'title': 'Cloud Delivery & Portfolio Launch', 'topics': 'CI/CD pipelines, monitoring checks, production capstone defense'},
        ],
        'usp': [
            {'icon': 'fa-server', 'title': 'End-to-End Ownership', 'desc': 'Design both pixel-sharp interfaces and resilient API schemas.'},
            {'icon': 'fa-shield-halved', 'title': 'Production Security Habits', 'desc': 'Master CSRF, HMAC webhook signing, and parameterized queries.'},
            {'icon': 'fa-bolt', 'title': 'Performance Optimization', 'desc': 'Audit bundle size, Core Web Vitals, and SQL query plans.'},
            {'icon': 'fa-users-gear', 'title': 'Team Git Workflows', 'desc': 'Collaborate using PR reviews, branches, and staging environments.'},
        ],
    },
    'data-science-analytics': {
        'icon': 'fa-chart-line',
        'theme_3d': 'octahedron',
        'syllabus': [
            {'week': 'Phase 01', 'title': 'Statistical Reasoning & Exploratory Analysis', 'topics': 'Hypothesis testing, distributions, clean data wrangling pipelines'},
            {'week': 'Phase 02', 'title': 'SQL Analytics & Feature Engineering', 'topics': 'Window functions, CTEs, cohort retention modeling'},
            {'week': 'Phase 03', 'title': 'Predictive Modeling & BI Dashboards', 'topics': 'Tree ensembles, forecast calibration, executive visual storytelling'},
            {'week': 'Phase 04', 'title': 'Decision Case Study & Capstone', 'topics': 'Presenting measurable business ROI to panel mentors'},
        ],
        'usp': [
            {'icon': 'fa-database', 'title': 'Messy Real Datasets', 'desc': 'Solve noise, missingness, and schema drift like an industry analyst.'},
            {'icon': 'fa-magnifying-glass-chart', 'title': 'Executive Storyboards', 'desc': 'Translate raw metrics into sharp decision briefs.'},
            {'icon': 'fa-flask', 'title': 'Experiment Design', 'desc': 'Master A/B testing guardrails and statistical significance.'},
            {'icon': 'fa-award', 'title': 'Verifiable Case Portfolio', 'desc': 'Publish repeatable notebooks and interactive executive dashboards.'},
        ],
    },
    'cyber-security': {
        'icon': 'fa-shield-halved',
        'theme_3d': 'dodecahedron',
        'syllabus': [
            {'week': 'Phase 01', 'title': 'Network Footprinting & Threat Modeling', 'topics': 'Packet capture inspection, attack surface mapping, hardening checklists'},
            {'week': 'Phase 02', 'title': 'Web Application & OWASP Assessments', 'topics': 'Auth bypass triage, injection vectors, secure header audits'},
            {'week': 'Phase 03', 'title': 'SOC Telemetry & Incident Response', 'topics': 'Log correlation, anomaly triage, containment playbooks'},
            {'week': 'Phase 04', 'title': 'VAPT Report Writing & Remediation', 'topics': 'Executive severity scoring and patch verification labs'},
        ],
        'usp': [
            {'icon': 'fa-user-secret', 'title': 'Offensive & Defensive Lens', 'desc': 'Simulate findings ethically and architect concrete remediations.'},
            {'icon': 'fa-terminal', 'title': 'Hands-On Sandbox Labs', 'desc': 'Practice packet analysis, web recon, and log triage directly.'},
            {'icon': 'fa-file-shield', 'title': 'Industry VAPT Templates', 'desc': 'Deliver professional audit reports expected by security teams.'},
            {'icon': 'fa-lock', 'title': 'AppSec Engineering', 'desc': 'Learn how developers close vulnerabilities at code level.'},
        ],
    },
}

DEFAULT_DELIVERABLES = [
    'Verified Course Completion Certificate',
    'Official Internship Offer & Joining Documentation',
    'Industry Capstone Project Artifacts',
    'Dedicated 1:1 Technical Mentorship Sessions',
    'Performance Assessment Report & Letter of Recommendation',
]

DEFAULT_REVIEWS = [
    {
        'name': '[REVIEW_STUDENT_NAME_01]',
        'role': '[STUDENT_COLLEGE_OR_ROLE_01]',
        'rating': 5,
        'comment': '[REPLACE_WITH_VERIFIED_COURSE_REVIEW_01]',
    },
    {
        'name': '[REVIEW_STUDENT_NAME_02]',
        'role': '[STUDENT_COLLEGE_OR_ROLE_02]',
        'rating': 5,
        'comment': '[REPLACE_WITH_VERIFIED_COURSE_REVIEW_02]',
    },
]

FALLBACK_SYLLABUS = [
    {'week': 'Phase 01', 'title': 'Core Engineering Foundations', 'topics': 'System workflows, tooling setup & architecture fundamentals'},
    {'week': 'Phase 02', 'title': 'Applied Domain Specialization', 'topics': 'Industry protocols, hands-on simulation & guided lab modules'},
    {'week': 'Phase 03', 'title': 'Live Team Project Sprint', 'topics': 'Iterative delivery, peer code review & telemetry benchmarks'},
    {'week': 'Phase 04', 'title': 'Capstone Defence & Documentation', 'topics': 'Final jury review, portfolio packaging & interview prep'},
]

FALLBACK_USP = [
    {'icon': 'fa-cubes', 'title': 'Project-First Pedagogy', 'desc': 'Every concept culminates in a tangible build artifact.'},
    {'icon': 'fa-compass', 'title': 'Practitioner Mentorship', 'desc': 'Learn debugging habits directly from working engineers.'},
    {'icon': 'fa-bolt', 'title': 'Rapid Skill Feedback', 'desc': 'Actionable weekly rubrics keep progress measurable.'},
    {'icon': 'fa-briefcase', 'title': 'Hiring Ecosystem Ready', 'desc': 'Showcase verified skills across startup partner tracks.'},
]


def populate_course_details(apps, schema_editor):
    Course = apps.get_model('portal', 'Course')
    themes = ['torus_knot', 'icosahedron', 'octahedron', 'dodecahedron', 'torus', 'sphere']
    icons = ['fa-cloud', 'fa-microchip', 'fa-robot', 'fa-flask']
    for idx, course in enumerate(Course.objects.all()):
        meta = COURSE_METADATA.get(course.slug, {})
        course.badge_text = 'Industry Track'
        course.duration_label = '1 / 2 / 3 / 6 Months'
        course.icon_class = meta.get('icon', icons[idx % len(icons)])
        course.theme_3d = meta.get('theme_3d', themes[idx % len(themes)])
        if not course.syllabus_json:
            course.syllabus_json = meta.get('syllabus', FALLBACK_SYLLABUS)
        if not course.usp_json:
            course.usp_json = meta.get('usp', FALLBACK_USP)
        if not course.deliverables_json:
            course.deliverables_json = DEFAULT_DELIVERABLES
        if not course.reviews_json:
            course.reviews_json = DEFAULT_REVIEWS
        course.save()


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('portal', '0003_course_deliverables_json_course_icon_class_and_more'),
    ]

    operations = [
        migrations.RunPython(populate_course_details, reverse_code=noop_reverse),
    ]
