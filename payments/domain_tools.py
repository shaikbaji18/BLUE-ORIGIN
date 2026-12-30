"""
Enterprise Paid Tools Catalog (10 cutting-edge, trending industry tools per domain, 23 domains)
focusing on modern production tools that companies actively use today beyond common student kits,
with rough Monthly & Yearly INR subscription pricing and offer-letter role mapping.
"""

from datetime import date


def _add_six_months(start_d):
    """Return exact calendar date +6 months cleanly without external dependencies."""
    month = start_d.month - 1 + 6
    year = start_d.year + month // 12
    month = month % 12 + 1
    day = min(
        start_d.day,
        [31, 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1],
    )
    return date(year, month, day)


# Each entry: (Tool Name, Enterprise Use Case, Monthly INR approx, Yearly INR approx)
DOMAIN_PAID_TOOLS = {
    "ai-ml": {
        "position": "AIML Intern",
        "domain_short": "AIML",
        "tools": [
            ("LangSmith Enterprise", "LLM trace debugging & agent evaluation", 1650, 18000),
            ("Arize Phoenix Pro", "Embedding drift & RAG hallucination ops", 1900, 20600),
            ("Braintrust Eval Suite", "Automated LLM regression & scoring CI", 1750, 19000),
            ("Modal Serverless GPU", "Autoscaling H100/A100 Python inference", 2200, 24000),
            ("Qdrant Enterprise Cloud", "Hybrid sparse+dense vector search scale", 1450, 15800),
            ("Anyscale Ray Cluster", "Distributed RLHF & multi-node training", 2400, 26000),
            ("Scale AI Nucleus", "Gold-standard dataset curation & QA", 2100, 22800),
            ("Weights & Biases Weave", "Experiment lineage & prompt versioning", 1500, 16500),
            ("BentoML Cloud", "Containerized vLLM & model routing mesh", 1600, 17400),
            ("Helicone LLM Gateway", "Semantic prompt caching & cost telemetry", 1250, 13600),
        ],
    },
    "ui-ux-design": {
        "position": "UI/UX Design Intern",
        "domain_short": "UI/UX Design",
        "tools": [
            ("Rive State Machine Team", "Interactive runtime vector animations", 1350, 14600),
            ("ProtoPie Connect", "Multi-device & sensor-driven prototypes", 1800, 19500),
            ("Chromatic Visual CI", "Automated Storybook UI regression tests", 1550, 16800),
            ("Tokens Studio Enterprise", "Multi-brand Git-synced W3C design tokens", 1200, 13000),
            ("Spline Enterprise 3D", "Interactive real-time WebGL UI scenes", 1450, 15800),
            ("Maze Continuous Discovery", "Task-completion & tree-testing metrics", 1650, 18000),
            ("PostHog Session Replays", "Frustration clicks & UX funnel diagnostics", 1400, 15200),
            ("Supernova DesignOps", "Automated Figma-to-React token handoff", 1700, 18500),
            ("UserTesting Enterprise", "Moderated usability study workflows", 2200, 24000),
            ("LottieFiles Creator Pro", "Compressed dotLottie motion pipelines", 900, 9800),
        ],
    },
    "full-stack-web-development": {
        "position": "Full Stack Web Intern",
        "domain_short": "Full Stack Web",
        "tools": [
            ("Temporal Cloud Workflows", "Durable microservice & saga orchestration", 1900, 20600),
            ("PostHog Product OS", "Feature flags, A/B tests & telemetry", 1500, 16200),
            ("Trigger.dev Cloud", "Long-running typed async background jobs", 1250, 13600),
            ("Turso LibSQL Edge", "Multi-region embedded SQLite at edge", 1350, 14600),
            ("Axiom Event Streaming", "High-cardinality trace & log queries", 1450, 15800),
            ("Clerk Enterprise Auth", "Organization SSO, passkeys & RBAC", 1650, 18000),
            ("Upstash Serverless Redis", "Per-request rate limiting & Kafka queues", 1100, 12000),
            ("Playwright Cloud Runner", "Sharded cross-browser E2E CI suites", 1400, 15200),
            ("Sentry Performance APM", "Distributed trace waterfalls & Web Vitals", 1600, 17400),
            ("Convex Realtime Backend", "Reactive transactional TypeScript DB", 1550, 16800),
        ],
    },
    "mobile-app-development": {
        "position": "Mobile App Development Intern",
        "domain_short": "Mobile App Development",
        "tools": [
            ("Shorebird Code Push", "Over-the-air binary patches for Flutter", 1450, 15800),
            ("Embrace Mobile APM", "Full mobile session & cold-start traces", 1950, 21200),
            ("RevenueCat Paywalls Pro", "Cross-store receipt & experiment server", 1500, 16200),
            ("Marathon Cloud Runner", "Sharded parallel Android/iOS UI suites", 1750, 19000),
            ("AppsFlyer Attribution", "Mobile deep-linking & install SKAdNet", 2100, 22800),
            ("Instabug Performance", "Real-device ANR & frame-drop profiling", 1600, 17400),
            ("Expo EAS Enterprise", "Automated Store submission & OTA rollouts", 1650, 18000),
            ("Bitrise Mobile DevOps", "Managed M-series macOS iOS build runners", 1850, 20000),
            ("OneSignal Journeys", "Segmented live-activity push workflows", 1300, 14000),
            ("Appetize.io Cloud", "Instant in-browser ARM mobile emulators", 1400, 15200),
        ],
    },
    "cloud-computing": {
        "position": "Cloud Engineering Intern",
        "domain_short": "Cloud Computing",
        "tools": [
            ("Pulumi Cloud IaC", "Typed TypeScript/Python cloud provisioning", 1750, 19000),
            ("Cast AI K8s FinOps", "Automated Kubernetes spot node autoscaling", 2100, 22800),
            ("Teleport Identity Access", "Passwordless SSH & short-lived K8s certs", 1950, 21200),
            ("Spacelift GitOps", "Policy-as-code OpenTofu & drift detection", 1800, 19500),
            ("Cilium Hubble Cloud", "eBPF kernel networking & L7 observability", 1650, 18000),
            ("Honeycomb OpenTelemetry", "BubbleUp high-cardinality trace queries", 1700, 18500),
            ("Crossplane Control Plane", "Kubernetes-native multi-cloud APIs", 1600, 17400),
            ("LocalStack Pro Cloud", "Full local AWS cloud parity CI sandbox", 1400, 15200),
            ("Kubecost Enterprise", "Real-time namespace & GPU cost allocation", 1550, 16800),
            ("HashiCorp Vault HCP", "Dynamic short-lived database credentials", 1850, 20000),
        ],
    },
    "cyber-security": {
        "position": "Cyber Security Intern",
        "domain_short": "Cyber Security",
        "tools": [
            ("Wiz Cloud Security", "Agentless CNAPP cloud attack-path graphs", 2800, 30500),
            ("ProjectDiscovery Cloud", "Continuous Nuclei CVE & recon automation", 1750, 19000),
            ("BloodHound Enterprise", "Active Directory & Azure attack path audit", 2400, 26000),
            ("Tines SOAR Automation", "No-code SOC phishing & incident triage", 2100, 22800),
            ("Semgrep AppSec Pro", "Custom AST code scanning on every PR", 1850, 20000),
            ("Sysdig Falco Secure", "eBPF container runtime anomaly blocking", 2200, 24000),
            ("Recorded Future Intel", "Real-time dark-web & IOC threat feeds", 2600, 28200),
            ("Burp Suite Enterprise", "Automated CI/CD DAST API vulnerability scan", 2900, 31500),
            ("Immersive Labs Range", "Live cloud breach & malware forensics labs", 1650, 18000),
            ("Traceable API Security", "Schema anomaly & BOLA/IDOR API defense", 2050, 22200),
        ],
    },
    "data-science-analytics": {
        "position": "Data Science Intern",
        "domain_short": "Data Science & Analytics",
        "tools": [
            ("Dagster+ Orchestrator", "Software-defined data asset pipelines", 1750, 19000),
            ("MotherDuck DuckDB Cloud", "Hybrid serverless columnar OLAP analytics", 1450, 15800),
            ("Monte Carlo Observability", "Automated schema & freshness lineage alerts", 2300, 25000),
            ("Hex Collaborative Studio", "Polyglot SQL+Python notebooks as web apps", 1550, 16800),
            ("Airbyte Cloud Enterprise", "350+ CDC Postgres/Kafka data connectors", 1850, 20000),
            ("Soda Core Cloud", "Automated contract & anomaly data checks", 1400, 15200),
            ("Lightdash BI Cloud", "Git-versioned dbt semantic metrics layer", 1300, 14000),
            ("Databricks Unity Catalog", "Governed Delta Lakehouse feature tables", 2200, 24000),
            ("Preset Superset Cloud", "Embedded enterprise SQL charts at scale", 1500, 16200),
            ("dbt Cloud Explorer", "Column-level lineage & semantic SQL CI", 1600, 17400),
        ],
    },
    "finance-fintech": {
        "position": "Finance & FinTech Intern",
        "domain_short": "Finance & FinTech",
        "tools": [
            ("Kyriba Liquidity Cloud", "Real-time multi-bank FX & treasury API", 2900, 31500),
            ("Juspay HyperSwitch Pro", "Smart multi-gateway payment orchestration", 1850, 20000),
            ("Pigment Business Plan", "Multi-dimensional real-time FP&A modeling", 2400, 26000),
            ("Perfios Bank Analytics", "Automated bank-statement & GST underwriting", 1750, 19000),
            ("S&P Capital IQ Pro", "Live corporate M&A comps & debt modeling", 2600, 28200),
            ("Setu Account Aggregator", "RBI-regulated consent financial data API", 1450, 15800),
            ("RazorpayX Payroll & API", "Automated escrow, TDS & ledger payouts", 1500, 16200),
            ("Sardine Fraud & AML", "Device intelligence & real-time risk score", 2100, 22800),
            ("Causal Financial Studio", "Driver-based Monte Carlo SaaS models", 1350, 14600),
            ("Stripe Sigma Analytics", "SQL revenue recognition & churn cohorts", 1600, 17400),
        ],
    },
    "project-management": {
        "position": "Project Management Intern",
        "domain_short": "Project Management",
        "tools": [
            ("Linear Method Enterprise", "Automated cycle velocity & triage queues", 1250, 13600),
            ("Shortcut Agile Suite", "Git-linked epic roadmaps & sprint health", 1150, 12500),
            ("Jira Align Portfolio", "SAFe OKR alignment from team to exec level", 2100, 22800),
            ("Swarmia EngineeringOps", "DORA metrics & PR bottleneck telemetry", 1600, 17400),
            ("Coda Enterprise Docs", "Programmable Packs syncing Jira & Slack", 1200, 13000),
            ("Productboard Enterprise", "Weighted RICE prioritization & portals", 1750, 19000),
            ("Lattice Goals & OKRs", "Quarterly cross-functional goal cascading", 1400, 15200),
            ("Height Autonomous PM", "AI backlog grooming & status standups", 1300, 14000),
            ("Smartsheet Control Center", "Automated multi-program PMO rollups", 1550, 16800),
            ("Shortcut / Plane Pro", "Self-hosted engineering sprint cycles", 1050, 11400),
        ],
    },
    "business-management": {
        "position": "Business Management Intern",
        "domain_short": "Business Management",
        "tools": [
            ("Gong Revenue Intelligence", "Deal-risk call AI & pipeline forecasting", 2400, 26000),
            ("Clari Revenue Operations", "Automated quarter-end slippage prediction", 2200, 24000),
            ("Amplitude Experiment", "Product growth funnels & retention loops", 1900, 20600),
            ("Gainsight Customer OS", "Enterprise net-retention & health scoring", 2100, 22800),
            ("Sigma Computing Cloud", "Spreadsheet-interface Snowflake analytics", 1750, 19000),
            ("Retool Business Ops", "Rapid internal admin & ERP workflows", 1550, 16800),
            ("Zapier Enterprise Router", "SOC2 multi-app enterprise webhooks", 1450, 15800),
            ("Chargebee RevOps Pro", "B2B quote-to-cash & usage metering", 1800, 19500),
            ("Dovetail Research Hub", "Customer interview insight synthesis", 1350, 14600),
            ("DocSend Deal Rooms", "Trackable investor & enterprise decks", 1200, 13000),
        ],
    },
    "autocad": {
        "position": "AutoCAD Engineering Intern",
        "domain_short": "AutoCAD & CAD Design",
        "tools": [
            ("Onshape Enterprise CAD", "Git-style cloud parametric PDM versioning", 2100, 22800),
            ("nTop Generative Design", "Implicit lattice & lightweighting CAD", 2800, 30500),
            ("Autodesk Forma AI", "Real-time wind, solar & BIM site optimization", 2300, 25000),
            ("SimScale Cloud CAE", "Browser-native parallel CFD & FEA stress", 2500, 27000),
            ("Autodesk Fusion Manage", "Cloud PLM revisioning & ECO workflows", 1950, 21200),
            ("Shapr3D Pro Workspace", "Direct-modeling NURBS CAD across devices", 1600, 17400),
            ("KeyShot Studio Pro", "GPU ray-traced CMF industrial visualization", 1900, 20600),
            ("Speckle BIM Data Hub", "Open geometry streaming across Revit/Rhino", 1350, 14600),
            ("Autodesk AutoCAD Specialized", "Toolsets for MEP, Electrical & Plant 3D", 2600, 28200),
            ("Bluebeam Cloud Revu", "Live field markup & digital punchlists", 1250, 13600),
        ],
    },
    "agriculture-technology": {
        "position": "AgriTech Intern",
        "domain_short": "Agriculture Technology",
        "tools": [
            ("Pix4Dfields Pro", "Multispectral drone NDVI & prescription maps", 2100, 22800),
            ("PlanetScope Satellite API", "Daily 3m resolution crop stress imagery", 2200, 24000),
            ("Cropin Cloud Intelligence", "Plot digitization & yield predictive ML", 1950, 21200),
            ("ArcGIS Image Server", "Raster time-series irrigation modeling", 2300, 25000),
            ("AWS IoT SiteWise", "LoRaWAN soil moisture & cold-room OPC-UA", 1650, 18000),
            ("DroneDeploy Ag Enterprise", "Automated stand-count & canopy volumes", 2400, 26000),
            ("Agribotix Telemetry Cloud", "Variable-rate sprayer flight telemetry", 1750, 19000),
            ("Edge Impulse Enterprise", "TinyML leaf-disease inference on edge cameras", 1500, 16200),
            ("SourceTrace ESEAP Pro", "Traceable smallholder FPO supply ledgers", 1400, 15200),
            ("Climate FieldView Pro", "Automated soil-zone seeding prescriptions", 1600, 17400),
        ],
    },
    "medical-coding": {
        "position": "Medical Coding Intern",
        "domain_short": "Medical Coding",
        "tools": [
            ("3M 360 Encompass Pro", "AI-assisted ICD-10-CM/PCS & MS-DRG coding", 2500, 27000),
            ("Solventum CDI Engage", "Real-time physician clinical query workflow", 2100, 22800),
            ("Fathom Autonomous Coding", "NLP medical chart coding & audit engine", 2300, 25000),
            ("Optum EncoderPro Expert", "Live NCCI edits, LCD/NCD & CPT crosswalk", 2200, 24000),
            ("Waystar Claim Scrubber", "Automated denial prevention & X12 837 checks", 1800, 19500),
            ("Nym Clinical Language", "Zero-touch outpatient ED coding audit", 2000, 21800),
            ("TruCode Enterprise Pro", "Concurrent inpatient DRG validation suite", 1850, 20000),
            ("AAPC Codify Optimizer", "RVU fee schedules & compliance scorecards", 1650, 18000),
            ("Epic EHR Chart Sandbox", "Realistic HL7/FHIR clinical note review", 2250, 24400),
            ("CodaHealth Audit Guard", "HIPAA & RAC audit readiness telemetry", 1350, 14600),
        ],
    },
    "hybrid-vehicles": {
        "position": "EV & Hybrid Vehicles Intern",
        "domain_short": "Hybrid & Electric Vehicles",
        "tools": [
            ("Vector CANalyzer Pro", "CAN-FD, Automotive Ethernet & UDS diagnostics", 2850, 31000),
            ("ANSYS Motor-CAD", "PMSM/IM traction motor EM & thermal FEA", 2500, 27000),
            ("dSPACE ControlDesk", "Real-time BMS Hardware-in-Loop (HIL) runs", 2700, 29200),
            ("ETAS INCA Calibration", "Live inverter & MCU torque-map tuning", 2300, 25000),
            ("GT-SUITE Powertrain", "WLTP/IDC drive-cycle battery & HVAC sim", 2400, 26000),
            ("Altium 365 EV Workspace", "High-voltage BMS & 800V inverter PCB PLM", 2350, 25500),
            ("COMSOL Battery Design", "Lithium-ion cell thermal runaway modeling", 2100, 22800),
            ("MathWorks Simscape Battery", "Digital twin SoC/SoH Kalman state estimators", 2600, 28200),
            ("NI VeriStand HIL", "Automated EV charger OCPP & fault benches", 1950, 21200),
            ("Peak PCAN-Explorer Pro", "DBC signal logging for LFP/NMC packs", 1450, 15800),
        ],
    },
    "embedded-systems": {
        "position": "Embedded Systems Intern",
        "domain_short": "Embedded Systems",
        "tools": [
            ("Memfault Firmware Cloud", "Fleet OTA core-dump crash analytics", 1950, 21200),
            ("Percepio Tracealyzer", "RTOS task scheduling & ISR latency profiler", 1600, 17400),
            ("Segger Ozone + SystemView", "Real-time J-Trace execution & DMA views", 1700, 18500),
            ("Altium 365 Enterprise", "High-speed DDR/RF PCB git versioned ECAD", 2400, 26000),
            ("Edge Impulse Embedded", "Quantized TinyML C++ libraries for MCUs", 1500, 16200),
            ("Renode Cloud Simulator", "CI hardware simulation without physical boards", 1450, 15800),
            ("Saleae Logic Pro Cloud", "Multi-channel SPI/I2C/CAN-FD trace decode", 1350, 14600),
            ("VectorCAST Embedded", "ISO 26262 / MISRA-C automated unit tests", 2100, 22800),
            ("Golioth IoT Firmware Ops", "Zephyr RTOS OTA fleet updates & logs", 1400, 15200),
            ("IAR Build Tools Cloud", "Deterministic ARM safety-certified builds", 2200, 23800),
        ],
    },
    "vlsi-design": {
        "position": "VLSI Design Intern",
        "domain_short": "VLSI Design",
        "tools": [
            ("Synopsys VCS + Verdi", "SystemVerilog UVM coverage & waveform debug", 3200, 35000),
            ("Cadence JasperGold", "Formal property & X-propagation verification", 2800, 30500),
            ("Synopsys Fusion Compiler", "RTL-to-GDSII unified PPA closure engine", 3100, 33800),
            ("Cadence Virtuoso Studio", "FinFET custom analog & SerDes layout", 2950, 32000),
            ("Siemens Calibre nmPlatform", "Sub-5nm DRC/LVS/PEX physical signoff", 2900, 31500),
            ("Synopsys PrimeTime PX", "Dynamic power & multi-corner STA signoff", 2650, 28800),
            ("AMD Vivado ML Enterprise", "Versal adaptive SoC timing & bitstream", 2250, 24400),
            ("Axiomise Formal Pro", "RISC-V formal ISA compliance proof suites", 2100, 22800),
            ("Cadence Genus iSpatial", "Physically aware low-power logic synthesis", 2700, 29200),
            ("Metrics DSim Cloud", "Scalable cloud SystemVerilog regressions", 1950, 21200),
        ],
    },
    "digital-marketing": {
        "position": "Digital Marketing Intern",
        "domain_short": "Digital Marketing",
        "tools": [
            ("Clay Data Enrichment", "Waterfall B2B enrichment & AI outreach", 1850, 20000),
            ("SparkToro Audience Intel", "Zero-guesswork hidden audience discovery", 1450, 15800),
            ("Triple Whale Attribution", "Server-side D2C ROAS & cohort MER ops", 2100, 22800),
            ("HockeyStack B2B Funnel", "Multi-touch dark-social revenue attribution", 2200, 24000),
            ("Mutiny ABM Experience", "No-code account-based landing personalization", 1950, 21200),
            ("Clearscope Content AI", "NLP topical authority & SERP grading", 1600, 17400),
            ("Klaviyo CDP Enterprise", "Predictive churn & SMS flow automation", 1750, 19000),
            ("VWO Experimentation", "Bayesian split testing & funnel heatmaps", 1500, 16200),
            ("Apollo.io Sequence Pro", "Intent-triggered outbound sales playbooks", 1350, 14600),
            ("SEMrush Trends Enterprise", "Market share & traffic-gap intelligence", 1950, 21200),
        ],
    },
    "python-data-science": {
        "position": "Python Data Science Intern",
        "domain_short": "Python Data Science",
        "tools": [
            ("Polars Cloud Engine", "Multi-threaded Rust-backed DataFrame scale", 1350, 14600),
            ("Marimo Reactive Cloud", "Reproducible git-native Python notebooks", 1200, 13000),
            ("Snowflake Snowpark Pro", "In-warehouse Python ML feature UDFs", 2200, 24000),
            ("Prefect Cloud Control", "Typed Python dataflow retries & observability", 1500, 16200),
            ("Great Expectations GX", "Automated Python data contract assertions", 1450, 15800),
            ("Dagster+ Asset Graph", "Partitioned Python ETL asset lineage", 1750, 19000),
            ("Modal Compute Clusters", "Ephemeral distributed pandas/dask workers", 1800, 19500),
            ("Plotly Dash Enterprise", "Authenticated Python analytic web portals", 1850, 20000),
            ("Delta Lakehouse Cloud", "ACID Python time-travel tables on S3", 1950, 21200),
            ("Ruff + Pyright Cloud CI", "Ultra-fast AST static analysis pipelines", 950, 10400),
        ],
    },
    "python-machine-learning": {
        "position": "Python ML Engineering Intern",
        "domain_short": "Python Machine Learning",
        "tools": [
            ("Comet Opik & Eval", "LLM & classical model drift telemetry", 1600, 17400),
            ("ClearML Orchestration", "Automated GPU queue & pipeline cloning", 1500, 16200),
            ("ZenML MLOps Cloud", "Portable stack-agnostic ML pipelines", 1450, 15800),
            ("Modal Serverless GPU", "On-demand A10G/H100 Python batch jobs", 1900, 20600),
            ("Evidently AI Enterprise", "Real-time data drift & classification audit", 1550, 16800),
            ("DVC Studio Pro", "Git-linked large tensor dataset versioning", 1250, 13600),
            ("Feast Feature Store Pro", "Low-latency online Redis+BigQuery features", 1650, 18000),
            ("Weights & Biases Sweeps", "Bayesian hyperparameter optimization", 1500, 16200),
            ("Lightning AI Studios", "Multi-GPU PyTorch Lightning training pods", 1850, 20000),
            ("BentoML Enterprise", "Adaptive micro-batching inference APIs", 1700, 18500),
        ],
    },
    "human-resources": {
        "position": "Human Resources Intern",
        "domain_short": "Human Resources",
        "tools": [
            ("Gem Talent Engagement", "Automated outbound candidate CRM & diversity", 1950, 21200),
            ("Ashby All-in-One ATS", "Automated scheduling & funnel conversion BI", 1850, 20000),
            ("Darwinbox AI HCM", "Enterprise attendance, OKR & skills graph", 1800, 19500),
            ("Metaview Interview AI", "Structured AI interview scorecards & notes", 1600, 17400),
            ("Keka Enterprise Payroll", "Automated statutory TDS, PF & appraisals", 1500, 16200),
            ("Eightfold Talent Intel", "Skill-adjacency matching & internal mobility", 2200, 24000),
            ("CultureAmp People Lab", "Predictive attrition & eNPS pulse drivers", 1450, 15800),
            ("Deel Global Compliance", "Cross-border contractor & EOR onboarding", 2100, 22800),
            ("CoderPad Live Suite", "Collaborative live pair-programming rounds", 1750, 19000),
            ("Pave Compensation Plan", "Real-time market salary & ESOP bands", 1650, 18000),
        ],
    },
    "iot": {
        "position": "IoT Engineering Intern",
        "domain_short": "Internet of Things (IoT)",
        "tools": [
            ("HiveMQ Enterprise Cluster", "High-throughput MQTT 5.0 edge brokering", 1850, 20000),
            ("Golioth IoT Platform", "Zephyr OTA firmware & LightDB cloud sync", 1500, 16200),
            ("BalenaCloud Fleet Ops", "Containerized ARM Linux gateway orchestration", 1750, 19000),
            ("ChirpStack + Loriot", "Enterprise LoRaWAN network server & keys", 1450, 15800),
            ("ThingsBoard Trendz ML", "Predictive anomaly dashboards for telemetry", 1650, 18000),
            ("Particle Edge Cloud", "Cellular LTE-M diagnostics & remote flash", 1900, 20600),
            ("QuestDB Cloud TimeSeries", "Sub-millisecond millions/sec sensor ingest", 1550, 16800),
            ("Memfault IoT Diagnostics", "Remote reboot reasons & battery curves", 1800, 19500),
            ("AWS IoT TwinMaker", "3D factory digital twins with live sensors", 2200, 24000),
            ("EMQX Enterprise Broker", "Rules-engine SQL routing for 1M+ devices", 1700, 18500),
        ],
    },
    "food-technology": {
        "position": "Food Technology Intern",
        "domain_short": "Food Technology",
        "tools": [
            ("TraceGains Networked QA", "Automated COI/COA & allergen compliance", 2200, 24000),
            ("Genesis R&D Formulation", "FSSAI/FDA nutrition & clean-label modeling", 2400, 26000),
            ("SafetyChain Plant QMS", "Real-time HACCP & CCP deviation alerts", 2100, 22800),
            ("Esko WebCenter Pack", "3D packaging regulatory artwork proofing", 1850, 20000),
            ("LabWare LIMS Saas", "Microbial shelf-life & stability workflows", 1950, 21200),
            ("Albert Invent R&D Cloud", "AI-accelerated food ingredient formulation", 2050, 22200),
            ("FoodChain ID Regulatory", "Global additive & export compliance checks", 1750, 19000),
            ("Minitab Workspace DOE", "Thermal retort & texture response surface", 1800, 19500),
            ("Senzar / Controlant IoT", "Real-time pharma/food cold-chain loggers", 1600, 17400),
            ("Trustwell FoodLogiQ", "FSMA 204 lot-level supply traceability", 1650, 18000),
        ],
    },
    "robotics-and-automation": {
        "position": "Robotics & Automation Intern",
        "domain_short": "Robotics & Automation",
        "tools": [
            ("Foxglove Studio Pro", "MCAP ROS2 LiDAR, TF tree & pointcloud debug", 1650, 18000),
            ("NVIDIA Isaac Sim Pro", "Photorealistic USD GPU robot physics sim", 2600, 28200),
            ("Formant Fleet Ops", "Low-latency WebRTC teleop & fleet telemetry", 1950, 21200),
            ("Viam Robotics Cloud", "Modular vision, SLAM & hardware driver SDK", 1550, 16800),
            ("MoveIt Studio Pro", "Behavior-tree manipulation & grasp planning", 2200, 24000),
            ("InOrbit RobotOps", "Multi-vendor AMR fleet traffic & KPI ops", 1850, 20000),
            ("Siemens TIA Portal Cloud", "PROFINET PLC, Safety & digital twin HMI", 2500, 27000),
            ("RoboDK Enterprise", "Collision-free 6-axis industrial cell paths", 1950, 21200),
            ("Scale Nucleus Sensor", "3D LiDAR+camera sensor fusion annotation", 2100, 22800),
            ("Cognex ViDi Deep Vision", "Edge defect inspection on factory conveyors", 2300, 25000),
        ],
    },
}

DEFAULT_DOMAIN_PROFILE = DOMAIN_PAID_TOOLS["ai-ml"]


def get_domain_tools_bundle(domain_obj_or_slug):
    """
    Return the 10 trending organization paid tools, top 5 featured tools, rough monthly/yearly totals,
    and offer-letter position metadata for any Domain object, slug, or name.
    """
    slug = ""
    domain_name = ""
    if domain_obj_or_slug is not None:
        if hasattr(domain_obj_or_slug, "slug"):
            slug = (domain_obj_or_slug.slug or "").strip().lower()
            domain_name = (domain_obj_or_slug.name or "").strip()
        else:
            slug = str(domain_obj_or_slug).strip().lower()

    profile = DOMAIN_PAID_TOOLS.get(slug)
    if not profile and domain_name:
        clean_name = domain_name.split("(")[0].strip()
        profile = {
            "position": f"{clean_name} Intern",
            "domain_short": clean_name,
            "tools": DEFAULT_DOMAIN_PROFILE["tools"],
        }
    if not profile:
        profile = DEFAULT_DOMAIN_PROFILE

    tools_list = [
        {
            "index": idx + 1,
            "name": name,
            "use_case": use_case,
            "monthly_inr": int(m_inr),
            "yearly_inr": int(y_inr),
        }
        for idx, (name, use_case, m_inr, y_inr) in enumerate(profile["tools"])
    ]
    featured_5 = tools_list[:5]
    return {
        "position": profile["position"],
        "domain_short": profile["domain_short"],
        "tools_all_10": tools_list,
        "tools_featured_5": featured_5,
        "featured_monthly_total": sum(t["monthly_inr"] for t in featured_5),
        "featured_yearly_total": sum(t["yearly_inr"] for t in featured_5),
        "all_10_monthly_total": sum(t["monthly_inr"] for t in tools_list),
        "all_10_yearly_total": sum(t["yearly_inr"] for t in tools_list),
    }


def build_offer_letter_defaults(offer=None):
    """Return consistent default dates, offer ID, stipend (15000/-), and 6-month (45-day training) metadata."""
    today = date.today()
    start_d = getattr(offer, "internship_start_date", None) or today
    end_d = getattr(offer, "internship_end_date", None) or _add_six_months(start_d)
    issue_d = getattr(offer, "offer_issue_date", None) or today
    offer_id_num = getattr(offer, "id", None) or 1
    offer_code = (getattr(offer, "offer_code", "") or "").strip() or f"KL-ES-{issue_d.year}-{offer_id_num:04d}"

    domain_obj = getattr(getattr(offer, "student", None), "domain", None)
    tools_bundle = get_domain_tools_bundle(domain_obj)
    position = (getattr(offer, "offer_position", "") or "").strip() or tools_bundle["position"]
    stipend = int(getattr(offer, "stipend_monthly", None) or 15000)

    return {
        "offer_code": offer_code,
        "position": position,
        "domain_short": tools_bundle["domain_short"],
        "start_date": start_d,
        "end_date": end_d,
        "issue_date": issue_d,
        "start_date_str": start_d.strftime("%d %B %Y"),
        "end_date_str": end_d.strftime("%d %B %Y"),
        "issue_date_str": issue_d.strftime("%d %B %Y"),
        "stipend_monthly": stipend,
        "tools_bundle": tools_bundle,
    }
