"""
50 Standardized Technical MCQs for Internet of Things (IoT) Domain
Includes:
- 20 Easy level questions
- 20 Medium level questions
- 10 Hard level questions
All tagged with balanced, uniform-length answer options, correct key, and technical explanation.
"""

def get_iot_questions():
    return [
        # ==================== EASY QUESTIONS (1-20) ====================
        {
            "question_text": "What does the acronym 'IoT' stand for?",
            "option_a": "Interconnection of Telemetry",
            "option_b": "Internet of Things",
            "option_c": "Integration of Technology",
            "option_d": "Internal Optical Transport",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "IoT stands for Internet of Things, referring to physical devices connected to the internet collecting and sharing data."
        },
        {
            "question_text": "Which layer of the standard IoT architecture is primarily responsible for data collection via sensors and actuators?",
            "option_a": "Application Service Layer",
            "option_b": "Network Transport Layer",
            "option_c": "Perception (Sensing) Layer",
            "option_d": "Business Analytics Layer",
            "correct_option": "C",
            "difficulty": "Easy",
            "explanation": "The Perception (Sensing) layer consists of physical sensors, actuators, and transducers that capture environmental data."
        },
        {
            "question_text": "Which communication protocol is a lightweight publish/subscribe network protocol widely used in IoT for low-bandwidth, high-latency environments?",
            "option_a": "FTP",
            "option_b": "MQTT",
            "option_c": "SMTP",
            "option_d": "SNMP",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "MQTT (Message Queuing Telemetry Transport) is a lightweight messaging protocol designed specifically for constrained devices."
        },
        {
            "question_text": "Which popular microcontroller development board is based on the ATmega328P and is standard for beginners in IoT prototyping?",
            "option_a": "Arduino Uno",
            "option_b": "Raspberry Pi 4",
            "option_c": "NVIDIA Jetson Nano",
            "option_d": "BeagleBone Black",
            "correct_option": "A",
            "difficulty": "Easy",
            "explanation": "Arduino Uno is powered by the ATmega328P 8-bit AVR microcontroller and is widely used for hardware interfacing."
        },
        {
            "question_text": "Which Wi-Fi enabled system-on-a-chip (SoC) series developed by Espressif Systems is popular for low-cost IoT devices?",
            "option_a": "STM8 / STM32F",
            "option_b": "ESP8266 / ESP32",
            "option_c": "PIC16F877A / PIC18",
            "option_d": "ATtiny85 / ATmega8",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "ESP8266 and ESP32 are dual-mode Wi-Fi/Bluetooth enabled microcontrollers manufactured by Espressif for IoT systems."
        },
        {
            "question_text": "What type of sensor is typically used in IoT systems to detect human presence by sensing infrared radiation?",
            "option_a": "Thermocouple Type-K Probe",
            "option_b": "PIR (Passive Infrared) Sensor",
            "option_c": "LDR (Light Dependent Resistor)",
            "option_d": "Wheatstone Bridge Strain Gauge",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "PIR sensors measure infrared light radiating from objects in their field of view, commonly detecting motion and presence."
        },
        {
            "question_text": "Which device converts an electrical signal into physical mechanical motion in an IoT deployment?",
            "option_a": "Sensor",
            "option_b": "Actuator",
            "option_c": "Transceiver",
            "option_d": "Inverter",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Actuators (such as motors, solenoids, and valves) convert electronic control commands into mechanical movement."
        },
        {
            "question_text": "Which serial communication protocol uses two wires named SDA (Serial Data) and SCL (Serial Clock)?",
            "option_a": "SPI (Serial Peripheral Bus)",
            "option_b": "UART (Universal Asynchronous)",
            "option_c": "I2C (Inter-Integrated Circuit)",
            "option_d": "CAN (Controller Area Network)",
            "correct_option": "C",
            "difficulty": "Easy",
            "explanation": "I2C is a synchronous, multi-master, multi-slave two-wire serial interface using SDA for data and SCL for clock."
        },
        {
            "question_text": "What default port is assigned to unencrypted MQTT broker connections?",
            "option_a": "80",
            "option_b": "443",
            "option_c": "1883",
            "option_d": "8080",
            "correct_option": "C",
            "difficulty": "Easy",
            "explanation": "Standard unencrypted MQTT traffic utilizes TCP port 1883, while encrypted MQTT over TLS/SSL uses port 8883."
        },
        {
            "question_text": "Which wireless technology operates at 2.4 GHz and is optimized specifically for ultra-low power consumption in IoT peripherals?",
            "option_a": "Classic Bluetooth BR/EDR",
            "option_b": "Bluetooth Low Energy (BLE)",
            "option_c": "Satellite UHF Transponder",
            "option_d": "High-Power Optical Li-Fi",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "BLE (Bluetooth Low Energy / Bluetooth Smart) is optimized for periodic, bursty, low-duty-cycle wireless transmission."
        },
        {
            "question_text": "What does 'GPIO' stand for on single-board computers and microcontrollers?",
            "option_a": "General Purpose Input/Output",
            "option_b": "Global Protocol Interface Order",
            "option_c": "Graphical Processing Input Output",
            "option_d": "Gated Phase Induction Oscillator",
            "correct_option": "A",
            "difficulty": "Easy",
            "explanation": "GPIO stands for General Purpose Input/Output pins whose behavior is controlled dynamically via software."
        },
        {
            "question_text": "Which digital sensor is widely used in hobbyist and smart home IoT systems for measuring both temperature and relative humidity?",
            "option_a": "DHT11 / DHT22",
            "option_b": "MQ-2 / MQ-135",
            "option_c": "HC-SR04 / Ping",
            "option_d": "BMP180 / BMP280",
            "correct_option": "A",
            "difficulty": "Easy",
            "explanation": "The DHT11/DHT22 sensors feature a calibrated digital signal output combining humidity and NTC temperature measurement."
        },
        {
            "question_text": "What role does an 'IoT Gateway' play between field sensor nodes and the remote cloud server?",
            "option_a": "It strictly manages battery charging and physical power distribution for nodes",
            "option_b": "It provides protocol translation, data aggregation, and secure network bridging",
            "option_c": "It directly manufactures hardware firmware images inside silicon field modules",
            "option_d": "It completely eliminates the requirement for persistent cloud servers or storage",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "Gateways bridge local edge networks (Zigbee, BLE, LoRa) to IP networks, performing protocol conversion and filtering."
        },
        {
            "question_text": "Which data serialization format is most frequently used to transmit sensor telemetry via REST and MQTT in modern IoT architectures?",
            "option_a": "YAML",
            "option_b": "JSON",
            "option_c": "XML",
            "option_d": "BSON",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "JSON (JavaScript Object Notation) is human-readable, lightweight, and universally supported across edge gateways and cloud platforms."
        },
        {
            "question_text": "In an MQTT system, which entity acts as the central hub receiving all messages and routing them to subscribed clients?",
            "option_a": "Publisher",
            "option_b": "Subscriber",
            "option_c": "Broker",
            "option_d": "Actuator",
            "correct_option": "C",
            "difficulty": "Easy",
            "explanation": "The MQTT Broker is the central message router that coordinates incoming published topics and dispatches them to matching subscribers."
        },
        {
            "question_text": "Which sensor uses acoustic sound waves to calculate distance to an obstacle?",
            "option_a": "HC-SR04 Ultrasonic Sensor",
            "option_b": "Infrared Thermopile Array",
            "option_c": "Piezo Ceramic Vibration Pad",
            "option_d": "Capacitive Touch Plate Module",
            "correct_option": "A",
            "difficulty": "Easy",
            "explanation": "Ultrasonic sensors like HC-SR04 emit a 40 kHz ultrasonic burst and measure echo transit time to calculate physical distance."
        },
        {
            "question_text": "What is the primary benefit of IPv6 in Internet of Things deployments compared to IPv4?",
            "option_a": "Lower hardware manufacturing cost per silicon logic gate across microcontrollers",
            "option_b": "Massive 128-bit address space allowing direct addressing for billions of devices",
            "option_c": "Complete mathematical immunity from wireless packet sniffing and eavesdropping",
            "option_d": "Total elimination of external RF antennas on all constrained edge sensor boards",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "IPv6 provides 3.4 x 10^38 addresses, solving IPv4 exhaustion and enabling end-to-end device routability."
        },
        {
            "question_text": "What is 'Over-The-Air' (OTA) programming in IoT ecosystems?",
            "option_a": "Streaming live FM audio broadcasts through embedded device piezo speakers",
            "option_b": "Remotely updating device firmware and software wirelessly without tethering",
            "option_c": "Continuously measuring outdoor barometric pressure across weather buoys",
            "option_d": "Recharging remote Li-Po node batteries using focused microwave energy",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "OTA updates allow deployed embedded nodes to receive, verify, and flash firmware updates remotely over wireless networks."
        },
        {
            "question_text": "Which communication protocol utilizes Master Out Slave In (MOSI) and Master In Slave Out (MISO) lines?",
            "option_a": "I2C (Inter-Integrated Circuit)",
            "option_b": "SPI (Serial Peripheral Interface)",
            "option_c": "RS-485 Differential Serial Bus",
            "option_d": "Modbus RTU Serial Framing Bus",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "SPI is a synchronous, full-duplex serial protocol using 4 lines: MOSI, MISO, SCK (clock), and SS/CS (slave select)."
        },
        {
            "question_text": "Which cloud service is Amazon Web Services' dedicated managed cloud platform for scaling IoT device connections?",
            "option_a": "AWS S3 Glacier",
            "option_b": "AWS IoT Core",
            "option_c": "Amazon Redshift",
            "option_d": "AWS Route 53",
            "correct_option": "B",
            "difficulty": "Easy",
            "explanation": "AWS IoT Core lets connected devices easily and securely interact with cloud applications and other devices."
        },

        # ==================== MEDIUM QUESTIONS (21-40) ====================
        {
            "question_text": "In MQTT, what guarantee does Quality of Service Level 1 (QoS 1) provide?",
            "option_a": "At most once delivery with no confirmation packet",
            "option_b": "At least once delivery confirmed by a PUBACK packet",
            "option_c": "Exactly once delivery using a four-step handshake",
            "option_d": "Zero packet drops via automatic asymmetric key sync",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "QoS 1 guarantees the message arrives at least once, confirmed by the receiver sending back a PUBACK packet."
        },
        {
            "question_text": "Which specialized application-layer protocol is designed by the IETF for constrained nodes, functioning as a lightweight RESTful equivalent over UDP?",
            "option_a": "XMPP (Extensible Messaging Presence)",
            "option_b": "CoAP (Constrained Application Protocol)",
            "option_c": "AMQP (Advanced Message Queuing)",
            "option_d": "DDS (Data Distribution Service Bus)",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "CoAP (RFC 7252) provides a RESTful GET/POST/PUT/DELETE model with small header overhead over UDP for constrained devices."
        },
        {
            "question_text": "What adaptation layer protocol enables standard IPv6 packets to be transmitted over constrained IEEE 802.15.4 low-power wireless personal area networks?",
            "option_a": "6LoWPAN",
            "option_b": "Zigbee",
            "option_c": "Z-Wave",
            "option_d": "EtherCAT",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "6LoWPAN provides header compression, fragmentation, and address autoconfiguration to carry 1280-byte IPv6 MTUs over 127-byte 802.15.4 frames."
        },
        {
            "question_text": "What modulation technique is the physical layer of LoRa (Long Range) wireless communication based upon?",
            "option_a": "Direct Sequence Spread Spectrum (DSSS)",
            "option_b": "Chirp Spread Spectrum (CSS)",
            "option_c": "Orthogonal Frequency Multiplexing (OFDM)",
            "option_d": "Quadrature Amplitude Modulation (QAM)",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "LoRa physical layer uses Chirp Spread Spectrum (CSS) modulation, which provides extreme sensitivity and robustness against multipath interference."
        },
        {
            "question_text": "What is the primary function of an ADC (Analog-to-Digital Converter) inside an IoT microcontroller?",
            "option_a": "Converting continuous analog voltage signals into discrete binary numbers",
            "option_b": "Stepping down 230V AC mains electricity into regulated 5V DC supply",
            "option_c": "Generating synchronized clock pulses for external SDRAM memory chips",
            "option_d": "Modulating variable pulse width duty cycles for DC servo control",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "ADCs sample continuous analog voltages from physical sensors (e.g. thermistors, photodiodes) into digital values for CPU processing."
        },
        {
            "question_text": "In Bluetooth Low Energy (BLE), which architectural profile defines how devices discover services, characteristics, and exchange formatted data attributes?",
            "option_a": "GAP (Generic Access Profile)",
            "option_b": "GATT (Generic Attribute Profile)",
            "option_c": "L2CAP (Logical Link Control)",
            "option_d": "HCI (Host Controller Interface)",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "GATT establishes how attributes (Services, Characteristics, and Descriptors) are grouped, structured, and read/written in BLE."
        },
        {
            "question_text": "What is the key advantage of 'Edge Computing' compared to traditional centralized cloud computing in industrial IoT?",
            "option_a": "It removes the hardware requirement for any physical edge field sensors",
            "option_b": "It processes telemetry near sources, reducing latency and WAN bandwidth",
            "option_c": "It guarantees unlimited RAM storage across all constrained field nodes",
            "option_d": "It operates securely without requiring network firewalls or encryption",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Edge computing processes data on local gateways/nodes, offering near-zero latency, offline resilience, and reduced cloud bandwidth expenses."
        },
        {
            "question_text": "In an MQTT broker, what is the 'Last Will and Testament' (LWT) feature utilized for?",
            "option_a": "Permanently erasing internal flash storage whenever firmware crashes",
            "option_b": "Publishing a preset message automatically if a client drops abruptly",
            "option_c": "Replicating raw telemetry packets into an external archival database",
            "option_d": "Rotating private TLS session keys automatically upon low battery",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "LWT enables clients to provide a notification message to the broker that is automatically published to a topic if the client disconnects abruptly."
        },
        {
            "question_text": "Which mesh networking technology designed for IoT is governed by the Zigbee Alliance (now Connectivity Standards Alliance) under IEEE 802.15.4?",
            "option_a": "Zigbee",
            "option_b": "NFC",
            "option_c": "UWB",
            "option_d": "Wi-Fi",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "Zigbee creates low-power, self-healing mesh networks operating at 2.4 GHz based on the IEEE 802.15.4 standard."
        },
        {
            "question_text": "Which cellular IoT standard operates within existing LTE carrier spectrum, providing deep indoor penetration and ultra-low power consumption for stationary sensors?",
            "option_a": "5G Enhanced Broadband (eMBB)",
            "option_b": "Narrowband IoT (NB-IoT)",
            "option_c": "2G Legacy GPRS / EDGE",
            "option_d": "3G CDMA EV-DO Rev A",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "NB-IoT (Narrowband IoT) provides 20 dB link budget improvement over conventional GSM, extended battery life, and high connection density."
        },
        {
            "question_text": "Why do engineers configure microcontroller 'Deep Sleep' states in battery-powered IoT field deployments?",
            "option_a": "To boost wireless Wi-Fi transmitters to maximum RF transmission gain",
            "option_b": "To shut down CPU cores and oscillators, cutting current draw to uA",
            "option_c": "To execute garbage collection background tasks across dual threads",
            "option_d": "To continuously recalibrate analog sensor amplifiers in real time",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Deep Sleep disables the primary CPU and high-frequency oscillators, reducing power consumption to microamps until awakened by a timer or interrupt."
        },
        {
            "question_text": "What security mechanism prevents an attacker from executing unauthorized modified firmware code on an IoT microcontroller during startup?",
            "option_a": "Dynamic Host Configuration Protocol (DHCP)",
            "option_b": "Secure Boot with Cryptographic Verification",
            "option_c": "Adaptive Bitrate Telemetry Streaming (ABR)",
            "option_d": "Hardware Watchdog Timer Overflow Reset",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Secure Boot verifies the digital RSA/ECDSA signature of the bootloader and application binary against hardware-fused public keys before execution."
        },
        {
            "question_text": "What is the fundamental difference between an analog sensor (e.g. LM35) and a digital sensor (e.g. DS18B20)?",
            "option_a": "Analog sensors depend on DC battery cells while digital sensors do not",
            "option_b": "Analog sensors output continuous voltage; digital sensors send binary data",
            "option_c": "Digital sensors only measure temperature strictly indoors at ambient air",
            "option_d": "Analog sensors stream encrypted JSON payloads directly to Wi-Fi routers",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Analog sensors produce a continuous voltage signal requiring an ADC, whereas digital sensors contain an onboard ADC and output serial data packets."
        },
        {
            "question_text": "What is the primary role of a 'Watchdog Timer' (WDT) in mission-critical IoT embedded systems?",
            "option_a": "Syncing local device wall-clock time periodically with NTP servers",
            "option_b": "Resetting the processor automatically if firmware hangs and stops refreshing",
            "option_c": "Counting concurrent client HTTP connections to an embedded web UI",
            "option_d": "Measuring peak Li-Ion battery discharge currents during radio bursts",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "A Watchdog Timer counts down continuously; if the main firmware freezes and fails to 'kick' the watchdog, it triggers a hardware system reset."
        },
        {
            "question_text": "Which protocol is commonly utilized to securely encrypt CoAP message payloads over UDP?",
            "option_a": "TLS (Transport Layer Security)",
            "option_b": "DTLS (Datagram Transport Layer)",
            "option_c": "IPsec AH (Authentication Header)",
            "option_d": "SSH (Secure Shell Port Forward)",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "CoAP runs over UDP, where standard TLS cannot function; DTLS provides equivalent cryptographic security guarantees over datagram transports."
        },
        {
            "question_text": "In IoT telemetry systems, what is 'Time Series Data'?",
            "option_a": "Random token strings generated dynamically by cryptographic hash functions",
            "option_b": "A chronological sequence of timestamped measurements from field sensors",
            "option_c": "Static relational schema snapshots archived on cold optical tape drives",
            "option_d": "Compiled firmware binary hex files targeted for ARM Cortex processors",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Time series data consists of timestamped metric sequences (e.g., temperature every 5 seconds), typically managed via InfluxDB or TimescaleDB."
        },
        {
            "question_text": "What is a 'Device Shadow' (or Digital Twin) in platforms like AWS IoT and Microsoft Azure IoT Hub?",
            "option_a": "A physical hardware duplicate stored inside regional spare-parts warehouses",
            "option_b": "A cloud JSON state document accessible even when the device is offline",
            "option_c": "A standby virtual machine mirror running an identical Linux OS kernel",
            "option_d": "An optical shading enclosure mounted above solar-powered outdoor stations",
            "correct_option": "B",
            "difficulty": "Medium",
            "explanation": "Device Shadows maintain a virtual cloud representation of device state (reported vs. desired), enabling apps to interact even when the edge device is sleeping."
        },
        {
            "question_text": "What type of sensor uses the Hall Effect principle to detect magnetic fields and shaft rotations?",
            "option_a": "Hall Effect Sensor",
            "option_b": "Photoelectric Cell",
            "option_c": "PZT Ceramic Strip",
            "option_d": "Barometric Sensor",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "Hall Effect sensors produce a measurable potential difference across an electrical conductor transverse to an electric current and magnetic field."
        },
        {
            "question_text": "Which LoRaWAN device class is completely battery-optimized and only opens short downlink receive windows immediately following an uplink transmission?",
            "option_a": "Class A",
            "option_b": "Class B",
            "option_c": "Class C",
            "option_d": "Class D",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "Class A devices are the most energy-efficient; downlink communication from the server is only permitted in two short receive slots following an uplink."
        },
        {
            "question_text": "Which pulse-width control method allows microcontrollers with only digital output pins to simulate variable analog voltage output (e.g. dimming an LED)?",
            "option_a": "PWM (Pulse Width Modulation)",
            "option_b": "PCM (Pulse Code Modulation)",
            "option_c": "PAM (Pulse Amplitude Modulation)",
            "option_d": "PPM (Pulse Position Modulation)",
            "correct_option": "A",
            "difficulty": "Medium",
            "explanation": "PWM rapidly toggles a digital output pin between HIGH and LOW, modulating the duty cycle to vary the effective average voltage supplied."
        },

        # ==================== HARD QUESTIONS (41-50) ====================
        {
            "question_text": "In MQTT Quality of Service Level 2 (QoS 2), which sequence of packet control messages correctly represents the complete delivery handshake?",
            "option_a": "PUBLISH -> PUBACK -> PUBFIN",
            "option_b": "PUBLISH -> PUBREC -> PUBREL -> PUBCOMP",
            "option_c": "PUBLISH -> PINGREQ -> PINGRESP -> DONE",
            "option_d": "SUBSCRIBE -> SUBACK -> PUBLISH -> ACK",
            "correct_option": "B",
            "difficulty": "Hard",
            "explanation": "QoS 2 ensures exactly once delivery through a 4-packet exchange: Sender transmits PUBLISH, receiver replies PUBREC, sender sends PUBREL, receiver finishes with PUBCOMP."
        },
        {
            "question_text": "In 6LoWPAN mesh routing protocols, what does the 'RPL' protocol stand for, and what topological structure does it construct?",
            "option_a": "Routing Protocol for Low-Power Lossy Networks; constructs a DODAG graph",
            "option_b": "Remote Packet Locator Protocol; constructs a strict Spanning Tree ring",
            "option_c": "Recursive Packet Link Layer; constructs a symmetric bipartite mesh",
            "option_d": "Reconfigurable Protocol Layer; builds redundant dual-bus topologies",
            "correct_option": "A",
            "difficulty": "Hard",
            "explanation": "RPL (RFC 6550) is distance-vector routing for LLNs that builds a DODAG rooted at a sink/gateway using objective functions to optimize routing paths."
        },
        {
            "question_text": "How does LoRaWAN's Adaptive Data Rate (ADR) algorithm optimize transmission efficiency and network capacity for fixed sensor nodes?",
            "option_a": "It dynamically migrates sub-GHz radio transceivers onto unlicensed 5 GHz Wi-Fi bands",
            "option_b": "It analyzes link SNR/RSSI and lowers Spreading Factor and RF power when strong",
            "option_c": "It commands field nodes to cold-reboot radio transceivers every ten minutes",
            "option_d": "It compresses outbound JSON telemetry payloads using Huffman coding beforehand",
            "correct_option": "B",
            "difficulty": "Hard",
            "explanation": "ADR optimizes battery life and overall gateway capacity by lowering Spreading Factor and transmission power when signal-to-noise ratio is consistently strong."
        },
        {
            "question_text": "In low-power hardware design, what parasitic electrical phenomenon causes CMOS digital logic circuits to consume power even when clock lines are completely halted?",
            "option_a": "Dynamic capacitive switching drain",
            "option_b": "Sub-threshold and gate oxide leakage",
            "option_c": "Thermal inductive flyback current",
            "option_d": "High-frequency skin eddy current",
            "correct_option": "B",
            "difficulty": "Hard",
            "explanation": "At nanoscale silicon geometries, sub-threshold leakage and gate-oxide tunneling currents flow even when transistors are turned off, draining quiescent sleep current."
        },
        {
            "question_text": "In a secure IoT public-key infrastructure (PKI), how does X.509 Mutual Authentication (mTLS) protect against Man-In-The-Middle (MITM) attacks during device provisioning?",
            "option_a": "The server alone proves its identity to the client using a static shared password",
            "option_b": "Both device and server verify each other's CA-signed cryptographic certificates",
            "option_c": "It encrypts traffic with pre-shared symmetric keys stored in unencrypted RAM",
            "option_d": "It obfuscates DNS queries by rotating packet payloads across random UDP ports",
            "correct_option": "B",
            "difficulty": "Hard",
            "explanation": "mTLS enforces bidirectional identity verification: the device validates the server's certificate, and the server validates the device's client certificate signed by the Root CA."
        },
        {
            "question_text": "Which hardware subsystem inside modern IoT microcontrollers (like Microchip SAM L11 or ESP32-S3) provides hardware-isolated key storage, secure cryptographic accelerators, and anti-tamper sensing?",
            "option_a": "Direct Memory Access (DMA) Bus",
            "option_b": "Secure Element / Root of Trust",
            "option_c": "Programmable Real-Time Unit",
            "option_d": "System Brown-Out Detector",
            "correct_option": "B",
            "difficulty": "Hard",
            "explanation": "A Hardware Root of Trust and technologies like ARM TrustZone isolate cryptographic keys, boot logic, and sensitive memory from general application code."
        },
        {
            "question_text": "When interfacing an analog sensor with high output impedance to a microcontroller ADC, why is an operational amplifier configured as an 'impedance buffer' (voltage follower) required?",
            "option_a": "To amplify tiny sensor output voltages by a fixed gain factor of one hundred",
            "option_b": "To stop the ADC sampling capacitor from loading down and distorting source voltage",
            "option_c": "To convert continuous analog millivolts into a square-wave frequency stream",
            "option_d": "To invert negative ground voltage references into positive CMOS rail levels",
            "correct_option": "B",
            "difficulty": "Hard",
            "explanation": "Microcontroller sample-and-hold capacitors demand transient charging currents; high impedance sources cannot supply this without severe voltage drops unless buffered."
        },
        {
            "question_text": "In industrial IoT edge setups running real-time tasks, what problem does Priority Inversion present in preemptive embedded RTOS kernels, and how is it resolved?",
            "option_a": "High-priority tasks stall on a low-priority mutex; solved by Priority Inheritance",
            "option_b": "Worker tasks overflow the static CPU stack frame; solved by dynamic malloc heaps",
            "option_c": "Interrupt routines execute slower than idle threads; solved by software polling",
            "option_d": "System tasks lose microsecond clock sync; solved via external GPS PPS timing pins",
            "correct_option": "A",
            "difficulty": "Hard",
            "explanation": "Priority Inversion occurs when a high priority task waits on a resource held by low priority task that is preempted by medium tasks; Priority Inheritance elevates the holder's priority."
        },
        {
            "question_text": "In a distributed MQTT edge infrastructure, what is 'MQTT Broker Bridging'?",
            "option_a": "Translating binary MQTT frames directly into analog AM/FM radio signals",
            "option_b": "Linking an edge broker to forward topics bidirectionally to a cloud broker",
            "option_c": "Joining two physical Ethernet cables together via a passive RJ45 coupler",
            "option_d": "Streaming raw MQTT JSON payloads straight into hardware shift registers",
            "correct_option": "B",
            "difficulty": "Hard",
            "explanation": "MQTT bridging connects local edge brokers (e.g. Mosquitto on a factory floor) to central cloud brokers (AWS/Azure), forwarding selective topics with offline caching."
        },
        {
            "question_text": "Which communication protocol widely deployed in automotive and industrial robotics IoT applications features differential signaling, non-destructive bitwise arbitration, and robust error frames?",
            "option_a": "I2C (Inter-Integrated Bus)",
            "option_b": "CAN (Controller Area Network)",
            "option_c": "1-Wire (Dallas Single Line)",
            "option_d": "IEEE 1284 (Parallel Port)",
            "correct_option": "B",
            "difficulty": "Hard",
            "explanation": "CAN bus (ISO 11898) uses differential signaling (CAN_H / CAN_L) and dominant/recessive bitwise arbitration to provide fault-tolerant, deterministic communication without collision loss."
        }
    ]
