import type { FaqItem, InternshipTrack, StoryScene, StudentStory } from '../types';

export const STORY_DURATION_MS = 20000;
export const STAGE_DURATION_MS = STORY_DURATION_MS / 7;

export interface VideoStage {
  id: number;
  title: string;
  subtitle: string;
  description: string;
  timeSec: number;
  endSec: number;
}

export const VIDEO_STAGES: VideoStage[] = [
  {
    id: 0,
    title: 'College',
    subtitle: '01 · Starting Out',
    description:
      'Every builder begins on campus—walking forward with a hoodie, a backpack, and big ideas ready for direction.',
    timeSec: 0,
    endSec: 2,
  },
  {
    id: 1,
    title: 'Throw',
    subtitle: '02 · Breaking Through',
    description:
      'Swinging off the college backpack as it dissolves into bright cyan dust particles.',
    timeSec: 2,
    endSec: 3.3,
  },
  {
    id: 2,
    title: 'Switch',
    subtitle: '03 · Ready for Work',
    description:
      'Cyan particles swirl and solidify into a sleek black leather office bag landing right in hand.',
    timeSec: 3.3,
    endSec: 5,
  },
  {
    id: 3,
    title: 'Evolution',
    subtitle: '04 · Becoming a Builder',
    description:
      'A glowing cyan ring transforms the hoodie into tailored office wear with a crisp shirt and ID badge.',
    timeSec: 5,
    endSec: 6.5,
  },
  {
    id: 4,
    title: 'Certificate',
    subtitle: '05 · Proof of Work',
    description:
      'Picking up the earned certificate and golden trophy with genuine pride in completed work.',
    timeSec: 6.5,
    endSec: 9,
  },
  {
    id: 5,
    title: 'Celebration',
    subtitle: '06 · Next Chapter',
    description:
      'Arms raised mid-jump inside a glowing cyan portal ring with cyan and amber confetti.',
    timeSec: 9,
    endSec: 12,
  },
  {
    id: 6,
    title: 'Dream Job',
    subtitle: '07 · At the Desk',
    description:
      'Sitting down at a modern workspace with the trophy beside the screen—focused, smiling, and thriving.',
    timeSec: 12,
    endSec: 20.1,
  },
];

export const STORY_SCENES: StoryScene[] = [
  {
    id: 0,
    title: 'College',
    subtitle: '01 · Starting Out',
    description:
      'Every builder begins on campus—curious, carrying a hoodie, a backpack, and big ideas waiting for real-world direction.',
    image: '/stages/stage1-college.jpg',
    range: [0.0, 0.1667],
  },
  {
    id: 1,
    title: 'The Throw',
    subtitle: '02 · Breaking Through',
    description:
      'Letting go of theory-only routines. The backpack swings forward and dissolves into bright cyan particles of potential.',
    image: '/stages/stage2-throw.jpg',
    range: [0.1667, 0.3333],
  },
  {
    id: 2,
    title: 'The Switch',
    subtitle: '03 · Ready for Work',
    description:
      'Those cyan particles reform into a crisp leather office bag, landing right in hand as mindset turns into execution.',
    image: '/stages/stage3-switch.jpg',
    range: [0.3333, 0.5],
  },
  {
    id: 3,
    title: 'Evolution',
    subtitle: '04 · Becoming a Builder',
    description:
      'A glowing cyan ring sweeps upward—hoodie transforms into sharp office wear as a laptop, code screens, and an ID badge appear.',
    image: '/stages/stage4-evolution.jpg',
    range: [0.5, 0.6667],
  },
  {
    id: 4,
    title: 'Achievement',
    subtitle: '05 · Proof of Work',
    description:
      'A golden trophy and offer letter rise while milestones light up: First Project, Internship, Certificate, and Job Ready.',
    image: '/stages/stage5-achievement.jpg',
    range: [0.6667, 0.8333],
  },
  {
    id: 5,
    title: 'Celebration',
    subtitle: '06 · Next Chapter',
    description:
      'Both arms raised, cyan and amber confetti bursting—stepping through a glowing portal back to the start or into your future career.',
    image: '/stages/stage6-celebration.jpg',
    range: [0.8333, 1.0],
  },
];

export const MILESTONES = [
  'First Project',
  'Internship',
  'Certificate',
  'Job Ready',
] as const;

export const HOW_IT_WORKS = [
  {
    step: '01',
    title: 'Apply',
    description:
      'Choose your preferred track and share your academic background in a quick application form.',
    badge: 'Open Enrollment',
  },
  {
    step: '02',
    title: 'Learn',
    description:
      'Follow structured learning sprints focused on practical workflows, tooling, and guided problem solving.',
    badge: 'Hands-On',
  },
  {
    step: '03',
    title: 'Intern',
    description:
      'Build real project deliverables inside simulated team sprints with clear feedback checkpoints.',
    badge: 'Project Based',
  },
  {
    step: '04',
    title: 'Get Certified',
    description:
      'Graduate with a documented portfolio, project review summary, and an internship completion certificate.',
    badge: 'Verified Output',
  },
];

export interface DomainItem {
  id: string;
  title: string;
  category: 'Software & AI' | 'Core Engineering' | 'Business & Growth' | 'Emerging Tech';
  description: string;
}

export const ALL_DOMAINS: DomainItem[] = [
  { id: 'ai-ml', title: 'Artificial Intelligence & Machine Learning (AI & ML)', category: 'Software & AI', description: 'Supervised/unsupervised learning, deep neural networks, transformers, optimization, and computer vision.' },
  { id: 'ui-ux-design', title: 'UI/UX Design', category: 'Software & AI', description: 'Design thinking, user research, wireframing, WCAG accessibility, design systems, heuristics, and prototyping.' },
  { id: 'full-stack-web-development', title: 'Full Stack Web Development', category: 'Software & AI', description: 'Modern frontend frameworks, REST/GraphQL APIs, database architecture, caching, and web security.' },
  { id: 'mobile-app-development', title: 'Mobile App Development (iOS/Android)', category: 'Software & AI', description: 'Swift/SwiftUI, Kotlin/Jetpack Compose, app lifecycles, memory management, and reactive patterns.' },
  { id: 'cloud-computing', title: 'Cloud Computing', category: 'Software & AI', description: 'AWS, Azure, GCP, container orchestration, serverless, VPC networking, IAM, and cloud security.' },
  { id: 'cyber-security', title: 'Cyber Security', category: 'Software & AI', description: 'Ethical hacking, OWASP Top 10, penetration testing, cryptography, network defenses, and SOC operations.' },
  { id: 'data-science-analytics', title: 'Data Science & Analytics', category: 'Software & AI', description: 'Statistical modeling, EDA, hypothesis testing, Pandas/NumPy, data warehousing, BI, and ETL pipelines.' },
  { id: 'python-data-science', title: 'Python with Data Science', category: 'Software & AI', description: 'Idiomatic Python, NumPy vectorization, Pandas operations, SciPy stats, and data visualization.' },
  { id: 'python-machine-learning', title: 'Python with Machine Learning', category: 'Software & AI', description: 'Scikit-Learn pipelines, model evaluation metrics, hyperparameter tuning, PyTorch/TensorFlow, and deployment.' },
  { id: 'finance-fintech', title: 'Finance & FinTech', category: 'Business & Growth', description: 'Corporate finance, capital markets, valuation, payment gateways, blockchain, and KYC/AML.' },
  { id: 'project-management', title: 'Project Management', category: 'Business & Growth', description: 'Agile, Scrum, Kanban, Waterfall, risk management, EVM, and stakeholder communications.' },
  { id: 'business-management', title: 'Business Management', category: 'Business & Growth', description: 'Corporate strategy, SWOT/PESTLE analysis, Porter’s Five Forces, supply chain, and governance.' },
  { id: 'digital-marketing', title: 'Digital Marketing', category: 'Business & Growth', description: 'Technical SEO, Google Ads/PPC, ROAS/CAC analytics, programmatic display, and email funnels.' },
  { id: 'human-resources', title: 'Human Resources', category: 'Business & Growth', description: 'Talent acquisition, employee lifecycle, HR analytics, appraisal systems, and labor compliance.' },
  { id: 'autocad', title: 'AutoCAD', category: 'Core Engineering', description: '2D drafting, 3D modeling, coordinate systems, layers, dynamic blocks, GD&T, and CAD standards.' },
  { id: 'hybrid-vehicles', title: 'Hybrid Vehicles', category: 'Core Engineering', description: 'Series/parallel powertrains, battery management systems (BMS), regenerative braking, and EV safety.' },
  { id: 'embedded-systems', title: 'Embedded Systems', category: 'Core Engineering', description: 'ARM Cortex/AVR microcontrollers, RTOS, SPI/I2C/UART/CAN buses, timers, interrupts, and firmware.' },
  { id: 'vlsi-design', title: 'VLSI Design', category: 'Core Engineering', description: 'CMOS logic, Verilog/VHDL, static timing analysis (STA), ASIC physical design, and DRC/LVS.' },
  { id: 'iot', title: 'Internet of Things (IoT)', category: 'Emerging Tech', description: 'Sensors, actuators, ESP32/Raspberry Pi, MQTT/CoAP/LoRaWAN protocols, edge computing, and cloud IoT.' },
  { id: 'agriculture-technology', title: 'Agriculture Technology', category: 'Emerging Tech', description: 'Precision farming, IoT crop sensing, NDVI satellite monitoring, drone automation, and hydroponics.' },
  { id: 'medical-coding', title: 'Medical Coding', category: 'Emerging Tech', description: 'ICD-10-CM/PCS, CPT, HCPCS Level II, medical necessity, HIPAA, DRG billing, and modifiers.' },
  { id: 'food-technology', title: 'Food Technology', category: 'Emerging Tech', description: 'Food processing, chemistry, microbiology, HACCP & ISO 22000 safety, FSSAI, and packaging QA.' },
  { id: 'robotics-and-automation', title: 'Robotics and Automation', category: 'Emerging Tech', description: 'Kinematics, SCARA/AMR/cobots, LiDAR/IMU sensors, PID control, PLC/SCADA, and ROS 2 navigation.' },
];

export const INTERNSHIP_TRACKS: InternshipTrack[] = [
  {
    id: 'web',
    title: 'Web Development',
    badge: 'Engineering',
    description:
      'Build responsive interfaces, REST APIs, and full-stack web apps with modern TypeScript and React workflows.',
    skills: ['React', 'TypeScript', 'APIs', 'Databases'],
    duration: '[duration placeholder]',
    iconName: 'code',
  },
  {
    id: 'data',
    title: 'Data Analytics',
    badge: 'Analytics',
    description:
      'Turn messy datasets into clear dashboards, SQL queries, and actionable business recommendations.',
    skills: ['SQL', 'Python', 'Dashboards', 'Statistics'],
    duration: '[duration placeholder]',
    iconName: 'database',
  },
  {
    id: 'ai',
    title: 'AI & Machine Learning',
    badge: 'Applied AI',
    description:
      'Explore model training, evaluation pipelines, prompt engineering, and practical AI integration patterns.',
    skills: ['Python', 'ML Pipelines', 'Evaluation', 'LLMs'],
    duration: '[duration placeholder]',
    iconName: 'sparkles',
  },
  {
    id: 'design',
    title: 'Product Design (UI/UX)',
    badge: 'Design',
    description:
      'Research user needs, design accessible component systems, and prototype crisp digital experiences.',
    skills: ['Research', 'Wireframes', 'Figma', 'Accessibility'],
    duration: '[duration placeholder]',
    iconName: 'palette',
  },
  {
    id: 'marketing',
    title: 'Digital Marketing',
    badge: 'Growth',
    description:
      'Plan content campaigns, analyze funnel metrics, and optimize growth channels using real experiments.',
    skills: ['SEO', 'Analytics', 'Content', 'Campaigns'],
    duration: '[duration placeholder]',
    iconName: 'megaphone',
  },
];

export const PLACEHOLDER_STATS = [
  { value: '[number of students]', label: 'Students enrolled' },
  { value: '[number of projects]', label: 'Projects completed' },
  { value: '[number of mentors]', label: 'Industry mentors' },
  { value: '[number of tracks]', label: 'Active internship tracks' },
];

export const STUDENT_STORIES: StudentStory[] = [
  {
    id: 'story-1',
    name: '[Student Name]',
    role: '[Role / Year, College Name]',
    track: 'Web Development',
    quote:
      '[Placeholder student review: describe how building a real project helped them gain confidence with modern web tools and teamwork.]',
    rating: 5,
  },
  {
    id: 'story-2',
    name: '[Student Name]',
    role: '[Role / Year, College Name]',
    track: 'Data Analytics',
    quote:
      '[Placeholder student review: describe the dashboard or analysis deliverable they completed during their internship sprint.]',
    rating: 5,
  },
  {
    id: 'story-3',
    name: '[Student Name]',
    role: '[Role / Year, College Name]',
    track: 'AI & Machine Learning',
    quote:
      '[Placeholder student review: describe what surprised them most about moving from classroom theory to guided implementation.]',
    rating: 5,
  },
  {
    id: 'story-4',
    name: '[Student Name]',
    role: '[Role / Year, College Name]',
    track: 'Product Design (UI/UX)',
    quote:
      '[Placeholder student review: describe the portfolio case study they created and the feedback received from reviewers.]',
    rating: 5,
  },
];

export const FAQ_ITEMS: FaqItem[] = [
  {
    question: 'Does BLUE ORIGIN guarantee a job after completing an internship?',
    answer:
      'No. BLUE ORIGIN does not promise or guarantee a job. Our goal is to help you build practical skills, real portfolio projects, and verified internship experience so you are better prepared when applying for opportunities.',
  },
  {
    question: 'Who can apply for the internship tracks?',
    answer:
      'College students and recent graduates across engineering, design, analytics, and business disciplines can apply. No prior industry internship is required—bring curiosity and willingness to build.',
  },
  {
    question: 'How much time per week is recommended?',
    answer:
      'Most tracks are designed to fit alongside college classes. Exact schedule expectations and cohort dates are displayed once your backend connects live batch details ([hours/week placeholder]).',
  },
  {
    question: 'Will I receive a certificate?',
    answer:
      'Yes, students who complete the required project milestones and review checkpoints receive an internship completion certificate tied to their submitted work.',
  },
  {
    question: 'How do I connect this frontend to my backend?',
    answer:
      'The Apply and Get Started modals clearly mark their submit handler with a backend integration placeholder so you can wire them directly to your Django API endpoint (POST /api/leads/apply/).',
  },
];
