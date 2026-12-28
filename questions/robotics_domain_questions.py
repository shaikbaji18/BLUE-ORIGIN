"""
50 Standardized Technical MCQs for Robotics and Automation Domain
Includes:
- 20 Easy level questions
- 20 Medium level questions
- 10 Hard level questions
All tagged with balanced, uniform-length answer options, correct key, and technical explanation.
"""


def get_robotics_questions():
    return [
        # ==================== EASY QUESTIONS (1-20) ====================
        {
            "question_text": "In robotics, what does the term 'Degrees of Freedom (DOF)' refer to?",
            "option_a": "Independent joints or axes of motion",
            "option_b": "Maximum battery operating voltage limit",
            "option_c": "Rated static payload weight capacity",
            "option_d": "Maximum wireless telemetry frequency",
            "correct_option": "A",
            "difficulty": "Easy",
            "explanation": "Degrees of Freedom (DOF) defines the number of independent parameters or axes along which a robot joint/mechanism can move."
        },
        {
            "question_text": "What does the industrial robot acronym 'SCARA' stand for?",
            "option_a": "Simple Cartesian Robotic Actuator",
            "option_b": "Selective Compliance Articulated Arm",
            "option_c": "Synchronized Control Axis Robot Arm",
            "option_d": "Standard Compliant Automated Rail",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "SCARA stands for Selective Compliance Articulated Robot Arm (or Assembly Robot Arm), rigid vertically and compliant horizontally."
        },
        {
            "question_text": "Which industrial controller is primarily designed to run real-time factory automation sequences?",
            "option_a": "GPU (Graphics Processor)",
            "option_b": "PLC (Programmable Logic)",
            "option_c": "BIOS (Boot Firmware Chip)",
            "option_d": "NIC (Network Interface Card)",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "A Programmable Logic Controller (PLC) is ruggedized for deterministic, real-time control of industrial machinery and automation lines."
        },
        {
            "question_text": "Which programming language visually mimics electrical relay circuits in PLC systems?",
            "option_a": "HTML Markup Sheet",
            "option_b": "Cascading Style Code",
            "option_c": "Ladder Logic Diagram",
            "option_d": "Relational Query SQL",
            "correct_option": "C",
            "difficulty": "Easy",
            "explanation": "Ladder Logic (LD) uses graphical rungs resembling relay logic schematics to program industrial PLCs."
        },
        {
            "question_text": "Which sensor measures the angular position and rotational speed of a robot joint shaft?",
            "option_a": "Barometric Sensor",
            "option_b": "Rotary Encoder",
            "option_c": "Thermocouple Probe",
            "option_d": "Capacitive Humidity",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Rotary encoders convert shaft rotation into digital pulses or absolute angles for closed-loop motor position and velocity feedback."
        },
        {
            "question_text": "What is the primary purpose of an 'End-Effector' mounted on a robotic arm wrist?",
            "option_a": "Store main lithium traction energy",
            "option_b": "Interact with parts or hold tools",
            "option_c": "Cool high-voltage stepper drivers",
            "option_d": "Route Ethernet packets to SCADA",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "An end-effector (gripper, welding torch, vacuum cup, or spindle) is attached to the robot wrist to interact directly with the workpiece."
        },
        {
            "question_text": "Which motor moves in discrete fixed angular steps without needing an encoder in open-loop mode?",
            "option_a": "Squirrel-Cage Induction",
            "option_b": "Three-Phase Universal",
            "option_c": "Hybrid Stepper Motor",
            "option_d": "Single-Phase Shaded",
            "correct_option": "C",
            "difficulty": "Easy",
            "explanation": "Stepper motors divide a full rotation into fixed step increments, allowing open-loop positioning under rated torque."
        },
        {
            "question_text": "What is the key advantage of a 'Closed-Loop' servo system over an 'Open-Loop' control system?",
            "option_a": "Removes all wiring inside control cabinets",
            "option_b": "Uses sensor feedback to correct errors",
            "option_c": "Doubles supply AC voltage automatically",
            "option_d": "Eliminates mechanical gearboxes completely",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Closed-loop systems continuously compare actual output via sensors against the setpoint to reduce steady-state and disturbance error."
        },
        {
            "question_text": "In control engineering, what does the acronym 'PID' stand for?",
            "option_a": "Pulse Inductive Drive Unit",
            "option_b": "Proportional Integral Derivative",
            "option_c": "Primary Interface Driver Module",
            "option_d": "Passive Integrated Detector Loop",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "A PID controller combines Proportional, Integral, and Derivative error terms to compute an accurate control output."
        },
        {
            "question_text": "Which sensor emits laser pulses to measure distances and build 2D or 3D environment maps?",
            "option_a": "LiDAR Scanner",
            "option_b": "Piezo Buzzer",
            "option_c": "Strain Gauge",
            "option_d": "Hall Latch IC",
            "correct_option": "A",
            "difficulty": "Easy",
            "explanation": "LiDAR (Light Detection and Ranging) measures laser time-of-flight to generate accurate 2D/3D range scans for robot navigation."
        },
        {
            "question_text": "How does an AMR (Autonomous Mobile Robot) differ from a traditional AGV (Automated Guided Vehicle)?",
            "option_a": "AMRs navigate dynamically without fixed tracks",
            "option_b": "AMRs operate only on overhead steel rails",
            "option_c": "AMRs cannot carry payloads exceeding 1 kg",
            "option_d": "AMRs require permanent floor copper wires",
            "correct_option": "A",
            "difficulty": "Easy",
            "explanation": "AGVs follow fixed magnetic strips, wires, or beacons, while AMRs use onboard sensors and SLAM to navigate dynamically."
        },
        {
            "question_text": "What does 'Cobots' refer to in modern manufacturing cells?",
            "option_a": "Heavy caged gantry welding robots",
            "option_b": "Safe human-collaborative robot arms",
            "option_c": "Underwater oilfield inspection ROVs",
            "option_d": "High-altitude autonomous cargo drones",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Collaborative robots (cobots) include force/torque limiting and rounded designs so they can safely share workspace with humans."
        },
        {
            "question_text": "Which actuator fluid medium is compressible and typically delivers fast, clean linear strokes?",
            "option_a": "Hydraulic Mineral Oil",
            "option_b": "Compressed Pneumatic Air",
            "option_c": "Liquid Nitrogen Coolant",
            "option_d": "Molten Solder Alloy Gel",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Pneumatic actuators use compressed air for rapid, clean pick-and-place gripping and linear actuation in factory automation."
        },
        {
            "question_text": "In automation plants, what is the role of an 'HMI' (Human-Machine Interface)?",
            "option_a": "Measure shaft torque on drive belts",
            "option_b": "Display process status to operators",
            "option_c": "Convert 480V three-phase line power",
            "option_d": "Lubricate linear bearing carriages",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "An HMI provides operators with touchscreens and dashboards to monitor alarms, setpoints, and PLC machine states."
        },
        {
            "question_text": "Which physical robot configuration uses three mutually perpendicular linear axes (X, Y, Z)?",
            "option_a": "Cylindrical Wrist Arm",
            "option_b": "Cartesian Gantry Robot",
            "option_c": "Spherical Polar Link",
            "option_d": "Six-Axis Articulated",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Cartesian (or gantry) robots use three orthogonal prismatic joints aligned with the X, Y, and Z axes."
        },
        {
            "question_text": "What is a 'Work Envelope' (Workspace) of an industrial robotic manipulator?",
            "option_a": "Total power consumed in 24 hours",
            "option_b": "3D volume reachable by wrist center",
            "option_c": "Safety fence perimeter color standard",
            "option_d": "Weight of control cabinet enclosure",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "The work envelope defines the three-dimensional space encompassing every point the robot's wrist/end-effector can reach."
        },
        {
            "question_text": "Which safety device uses infrared beams across a cell opening to stop machines when crossed?",
            "option_a": "Thermistor Relay",
            "option_b": "Optical Light Curtain",
            "option_c": "Inductive Proximity",
            "option_d": "Tachometer Generator",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Safety light curtains emit a grid of infrared beams; interrupting any beam sends a fail-safe stop signal to the safety controller."
        },
        {
            "question_text": "What does 'PWM' (Pulse Width Modulation) adjust to control DC robot motor speed?",
            "option_a": "Signal carrier cable insulation grade",
            "option_b": "Duty cycle of switched supply voltage",
            "option_c": "Winding magnetic wire core gauge",
            "option_d": "Bearing grease thermal viscosity",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "PWM varies the on-time percentage (duty cycle) of a rapid square wave to regulate average voltage and motor speed efficiently."
        },
        {
            "question_text": "Which circuit topology allows a DC motor to rotate both forward and reverse under microcontroller control?",
            "option_a": "Voltage Divider Bridge",
            "option_b": "Full-Wave H-Bridge",
            "option_c": "Low-Pass RC Filter",
            "option_d": "Zener Clamp Stage",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "An H-Bridge arranges four switches in an H configuration to reverse voltage polarity across a DC motor."
        },
        {
            "question_text": "What does 'ROS' stand for in robotics software engineering?",
            "option_a": "Robotic Operating System",
            "option_b": "Real-Time Optical Solver",
            "option_c": "Relay Output Sequencer",
            "option_d": "Rotary Offset Sensor",
            "correct_option": "A",
            "difficulty": "Easy",
            "explanation": "ROS (Robot Operating System) provides middleware, drivers, tools, and pub/sub communication libraries for robot software."
        },

        # ==================== MEDIUM QUESTIONS (21-40) ====================
        {
            "question_text": "What does 'Forward Kinematics' compute for a serial robotic manipulator?",
            "option_a": "Joint torques from target speed",
            "option_b": "End-effector pose from joint angles",
            "option_c": "Motor current from thermal load",
            "option_d": "Joint angles from Cartesian pose",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Forward kinematics maps known joint variables (angles/displacements) to the resulting 3D position and orientation of the end-effector."
        },
        {
            "question_text": "Why is 'Inverse Kinematics' (IK) generally more complex to solve than Forward Kinematics?",
            "option_a": "IK equations are nonlinear with multiple solutions",
            "option_b": "IK requires only linear scaling of input voltage",
            "option_c": "IK prohibits using rotary encoders on wrist axes",
            "option_d": "IK runs exclusively on 8-bit microcontrollers",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "Inverse kinematics solves nonlinear trigonometric equations that may yield multiple elbow-up/down solutions, no solution, or singularities."
        },
        {
            "question_text": "What is a 'Kinematic Singularity' in a 6-axis articulated robot arm?",
            "option_a": "Moment when battery capacity reaches zero percent",
            "option_b": "Configuration where two joints align and lose DOF",
            "option_c": "Condition where PLC scan time equals zero seconds",
            "option_d": "State where encoder channels stay shorted to ground",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "At a singularity (e.g., wrist axes aligning), the Jacobian loses rank, causing loss of directional DOF and extreme joint speeds."
        },
        {
            "question_text": "Which convention defines 4 parameters (d, theta, a, alpha) to attach coordinate frames to robot links?",
            "option_a": "Shannon-Nyquist Rule",
            "option_b": "Denavit-Hartenberg Form",
            "option_c": "Kirchhoff Mesh Method",
            "option_d": "Fourier Series Basis",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "The Denavit-Hartenberg (DH) convention systematically assigns link frames using four parameters to derive homogeneous transforms."
        },
        {
            "question_text": "What happens in a PID control loop if the Proportional gain (Kp) is increased excessively?",
            "option_a": "System slows down with infinite settling time",
            "option_b": "System develops large overshoot and oscillation",
            "option_c": "Steady-state error doubles in constant magnitude",
            "option_d": "Integrator windup resets automatically to zero",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Excessive proportional gain reacts aggressively to error, causing rapid overshoot, ringing, or sustained instability."
        },
        {
            "question_text": "Which PID term specifically eliminates persistent steady-state offset under constant load disturbance?",
            "option_a": "Integral Action (Ki)",
            "option_b": "Proportional Gain (Kp)",
            "option_c": "Derivative Rate (Kd)",
            "option_d": "Feedforward Bias (Kf)",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "The Integral term accumulates residual error over time, driving steady-state offset to zero under constant disturbance."
        },
        {
            "question_text": "What does 'Repeatability' measure compared to 'Accuracy' in an industrial robot specification?",
            "option_a": "Return closeness to a taught point",
            "option_b": "Total energy saved per shift cycle",
            "option_c": "Maximum torque at wrist extension",
            "option_d": "Closeness to true CAD coordinates",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "Repeatability is the precision with which a robot returns to the exact same previously taught point over repeated cycles."
        },
        {
            "question_text": "Why are 'Harmonic Drives' (strain wave gears) widely used inside articulated robot joints?",
            "option_a": "Zero backlash with high compact reduction ratio",
            "option_b": "Lower friction than direct magnetic levitation",
            "option_c": "Ability to convert AC grid voltage into DC bus",
            "option_d": "Supports 10,000 RPM spindle cutting speeds",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "Harmonic drives offer near-zero backlash, high torque density, and large single-stage gear ratios in a compact joint footprint."
        },
        {
            "question_text": "Which Industrial Ethernet protocol provides sub-millisecond deterministic cycle times for synchronized multi-axis motion?",
            "option_a": "Standard SMTP Mail",
            "option_b": "EtherCAT Fieldbus",
            "option_c": "HTTP REST Polling",
            "option_d": "FTP File Transfer",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "EtherCAT processes frames on the fly in hardware, achieving microsecond-level jitter for synchronized multi-axis servo drives."
        },
        {
            "question_text": "What does 'SLAM' enable an autonomous mobile robot to perform simultaneously in an unknown room?",
            "option_a": "Build a map while tracking its pose",
            "option_b": "Tune PID gains using cloud GPUs",
            "option_c": "Balance three-phase factory power",
            "option_d": "Weld sheet metal without tooling",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "Simultaneous Localization and Mapping (SLAM) builds a spatial map of an unknown environment while estimating the robot's trajectory."
        },
        {
            "question_text": "Why does an industrial Delta (parallel) robot excel at high-speed packaging and sorting lines?",
            "option_a": "Base-mounted motors keep arms ultra-light",
            "option_b": "Hydraulics enable lifting 2-ton steel coils",
            "option_c": "Open-loop cables remove servo encoders",
            "option_d": "Flexible rubber links absorb all shocks",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "Delta robots keep heavy actuators fixed on the overhead base frame so light parallelogram links can accelerate rapidly."
        },
        {
            "question_text": "What is the role of 'Quadrature Decoding' (Channels A and B shifted by 90 degrees) on an incremental encoder?",
            "option_a": "Double voltage output to 48V DC",
            "option_b": "Detect both speed and turn sense",
            "option_c": "Eliminate shield grounding cables",
            "option_d": "Supply backup power to the motor",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Comparing which of the 90-degree phase-shifted A/B channels leads reveals clockwise vs. counterclockwise direction plus higher resolution."
        },
        {
            "question_text": "In PLC architecture, what happens during the standard sequential 'PLC Scan Cycle'?",
            "option_a": "Read inputs, solve logic, update outputs",
            "option_b": "Compile Python code to machine kernels",
            "option_c": "Reset EEPROM counters on every rung run",
            "option_d": "Transmit HMI video over analog buses",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "A cyclic PLC scans physical inputs into image memory, executes user logic, performs housekeeping/comms, and writes physical outputs."
        },
        {
            "question_text": "What does a 'VFD' (Variable Frequency Drive) modulate to control the speed of an AC induction motor?",
            "option_a": "Supply frequency and voltage ratio",
            "option_b": "Rotor copper bar physical thickness",
            "option_c": "Gearbox lubricating oil viscosity",
            "option_d": "Frame thermal heatsink capacitance",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "VFDs maintain a controlled Volts-per-Hertz (V/f) ratio (or vector control) to adjust AC induction motor synchronous speed smoothly."
        },
        {
            "question_text": "In ROS 2, which communication pattern uses a one-to-many asynchronous publish/subscribe stream for sensor data?",
            "option_a": "ROS Action Server",
            "option_b": "ROS Service Call",
            "option_c": "ROS Topic Channel",
            "option_d": "YAML Launch File",
            "correct_option": "C",
            "difficulty": "Medium",
            "explanation": "ROS Topics implement asynchronous many-to-many pub/sub messaging ideal for continuous sensor feeds like LiDAR or IMU streams."
        },
        {
            "question_text": "Which sensor fusion algorithm is widely used to combine noisy IMU orientation with wheel odometry?",
            "option_a": "Extended Kalman Filter",
            "option_b": "Bubble Sort Pass",
            "option_c": "Huffman Tree Code",
            "option_d": "CRC-32 Checksum",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "An Extended Kalman Filter (EKF) fuses nonlinear motion models and noisy multi-sensor measurements to track optimal pose estimates."
        },
        {
            "question_text": "What does an 'Absolute Encoder' retain immediately after a complete power cycle without homing?",
            "option_a": "Total motor hours logged",
            "option_b": "Exact shaft angular pose",
            "option_c": "Previous PID loop gains",
            "option_d": "Peak ambient temperature",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Absolute encoders output a unique multi-bit code (often Gray code) per shaft angle, knowing position immediately at power-on."
        },
        {
            "question_text": "Which safety standard specifically governs Power and Force Limiting (PFL) requirements for collaborative robots?",
            "option_a": "ISO/TS 15066 Guide",
            "option_b": "IEEE 802.11ax WiFi",
            "option_c": "USB 3.2 Gen Spec",
            "option_d": "PCIe 5.0 Bus Spec",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "ISO/TS 15066 supplements ISO 10218 by defining biomechanical force/pressure thresholds and safety modes for human-robot collaboration."
        },
        {
            "question_text": "In industrial automation, what is the primary difference between 'SCADA' and a local 'PLC'?",
            "option_a": "SCADA supervises plant telemetry; PLC executes I/O",
            "option_b": "SCADA drives steppers; PLC renders 3D CAD meshes",
            "option_c": "SCADA stores local flash; PLC handles cloud billing",
            "option_d": "SCADA runs on 5V relays; PLC uses fiber switches",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "PLCs provide deterministic local machine control, while SCADA aggregates telemetry, alarms, and historian logs plant-wide."
        },
        {
            "question_text": "Why is 'Dead-Reckoning' using wheel odometry alone insufficient for long-distance indoor robot navigation?",
            "option_a": "Wheel slip accumulates drift without bound",
            "option_b": "Encoders fail to run past 50 meters total",
            "option_c": "Odometry cannot detect forward wheel motion",
            "option_d": "DC motors reverse polarity automatically",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "Tiny wheel slippage, carpet compression, and quantization errors integrate continuously over distance, causing unbounded pose drift."
        },

        # ==================== HARD QUESTIONS (41-50) ====================
        {
            "question_text": "What mathematical matrix J relates joint velocities (q_dot) to end-effector linear/angular velocities (v = J * q_dot)?",
            "option_a": "Controllability Matrix",
            "option_b": "Manipulator Jacobian Matrix",
            "option_c": "Hessian Cost Matrix",
            "option_d": "Covariance Matrix",
            "correct_option": "B",
            "difficulty": "Hard",
            "explanation": "The Manipulator Jacobian maps joint-space velocities to task-space twists, and its transpose maps end-effector wrenches to joint torques."
        },
        {
            "question_text": "Which static relationship uses the Jacobian transpose (J^T) to compute joint torques from an external end-effector force F?",
            "option_a": "tau = J^T * F",
            "option_b": "tau = J^-1 * F",
            "option_c": "tau = det(J) * F",
            "option_d": "tau = trace(J) * F",
            "correct_option": "A",
            "difficulty": "Hard",
            "explanation": "By the principle of virtual work, joint torque vector tau equals J^T multiplied by the applied Cartesian force/moment wrench F."
        },
        {
            "question_text": "Which differential-drive mobile robot motion constraint prevents instantaneous lateral sliding perpendicular to the wheel axis?",
            "option_a": "Holonomic Smooth Constraint",
            "option_b": "Non-Holonomic Rolling Constraint",
            "option_c": "Orthogonal Kinematic Null",
            "option_d": "Isotropic Workspace Limit",
            "correct_option": "B",
            "difficulty": "Hard",
            "explanation": "Pure rolling without sideways slip imposes a non-integrable velocity constraint, making differential-drive vehicles non-holonomic."
        },
        {
            "question_text": "How does 'Damped Least Squares' (Levenberg-Marquardt) improve numerical Inverse Kinematics near singularities?",
            "option_a": "Adds damping lambda^2*I to stabilize inverse",
            "option_b": "Drops last three wrist joints from solver",
            "option_c": "Forces infinite joint velocity limits",
            "option_d": "Switches automatically to open-loop timing",
            "correct_option": "A",
            "difficulty": "Hard",
            "explanation": "Damped Least Squares replaces J^+ with J^T (J J^T + lambda^2 I)^-1, trading exact tracking near singularities for bounded velocities."
        },
        {
            "question_text": "In 3D robot pose representation, why are 'Unit Quaternions' preferred over Euler Angles for interpolation?",
            "option_a": "Quaternions avoid Gimbal Lock entirely",
            "option_b": "Quaternions require only two scalar floats",
            "option_c": "Quaternions enforce fixed 90-degree steps",
            "option_d": "Quaternions eliminate matrix multiplications",
            "correct_option": "A",
            "difficulty": "Hard",
            "explanation": "Unit quaternions (4D) represent SO(3) cleanly without Gimbal Lock singularities and support smooth SLERP orientation interpolation."
        },
        {
            "question_text": "What problem does 'Anti-Windup' logic prevent in a saturated PID servo motor velocity loop?",
            "option_a": "Integral term accumulating during saturation",
            "option_b": "Derivative gain dropping to zero at rest",
            "option_c": "Encoder resolution halving at high RPM",
            "option_d": "Proportional band exceeding supply rail",
            "correct_option": "A",
            "difficulty": "Hard",
            "explanation": "When an actuator hits its torque/voltage limit, the integrator continues winding up unless anti-windup clamps or back-calculates it."
        },
        {
            "question_text": "How does the 'A* (A-Star)' grid planner improve search efficiency compared to standard Dijkstra's algorithm?",
            "option_a": "Adds an admissible goal heuristic h(n)",
            "option_b": "Ignores obstacle cells along all rows",
            "option_c": "Samples configurations completely randomly",
            "option_d": "Expands nodes strictly in LIFO order",
            "correct_option": "A",
            "difficulty": "Hard",
            "explanation": "A* prioritizes nodes by f(n) = g(n) + h(n); an admissible heuristic guides expansion toward the goal while remaining optimal."
        },
        {
            "question_text": "In multi-DOF arm motion planning, what is the primary advantage of sampling-based 'RRT*' over grid search?",
            "option_a": "Scales cleanly to high-DOF spaces asymptotically",
            "option_b": "Stores an explicit uniform 6D voxel grid",
            "option_c": "Requires zero collision checking queries",
            "option_d": "Runs only inside 2D planar costmaps",
            "correct_option": "A",
            "difficulty": "Hard",
            "explanation": "Rapidly-exploring Random Tree Star (RRT*) explores high-dimensional C-spaces without grid explosion and rewires paths toward optimality."
        },
        {
            "question_text": "In ROS 2 middleware, what underlies real-time QoS policies (like Reliable vs. Best-Effort) between nodes?",
            "option_a": "DDS (Data Distribution Service) layer",
            "option_b": "CGI (Common Gateway Interface) fork",
            "option_c": "SMB (Server Message Block) file share",
            "option_d": "SOAP (XML Remote Procedure Call)",
            "correct_option": "A",
            "difficulty": "Hard",
            "explanation": "ROS 2 builds on DDS (Data Distribution Service), providing decentralized discovery and fine-grained QoS transport profiles."
        },
        {
            "question_text": "In industrial functional safety (IEC 61508 / ISO 13849), what does 'PLe / SIL 3' indicate for an E-Stop circuit?",
            "option_a": "High fault tolerance with lowest failure rate",
            "option_b": "Optional indicator LED without redundancy",
            "option_c": "Software-only UI button on a Windows PC",
            "option_d": "Single-channel relay lacking diagnostics",
            "correct_option": "A",
            "difficulty": "Hard",
            "explanation": "Performance Level e (PLe) and SIL 3 represent stringent dual-channel, diagnostic-monitored hardware architectures for critical stops."
        },
    ]

