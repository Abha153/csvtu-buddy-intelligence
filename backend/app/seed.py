"""
CSVTU Buddy demo-data seeder.

Creates:
- 1 admin
- 6 faculty members (one per branch)
- 12 students (2 per branch)
- Branch-specific subjects
- Student enrollments
- Attendance and marks for the additional students

Safe to run repeatedly:
- Existing users are not duplicated
- Existing subjects are not duplicated
- Existing enrollments are not duplicated
"""

from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import (
    AttendanceRecord,
    AttendanceStatus,
    CareerMilestone,
    CareerTrack,
    ChallengeAttempt,
    ChallengeStatus,
    Enrollment,
    GithubSkillSignal,
    Mark,
    ExamType,
    JDGapSignal,
    Notice,
    NoticeCategory,
    NoticeSource,
    InterviewAnswer,
    InterviewAttempt,
    InterviewAttemptStatus,
    InterviewCategory,
    InterviewQuestion,
    Opportunity,
    OpportunityType,
    QuizQuestion,
    Resume,
    ResumeProject,
    SkillNode,
    StudentProfile,
    StudentSkillProficiency,
    Subject,
    User,
    UserRole,
)
from app.services.skill_graph_engine import slugify
from app.services import interview_engine as ie


# ============================================================
# BRANCH DATA
# ============================================================

BRANCHES = {
    "CSE": "Computer Science & Engineering",
    "IT": "Information Technology",
    "ECE": "Electronics & Communication Engineering",
    "EEE": "Electrical & Electronics Engineering",
    "ME": "Mechanical Engineering",
    "CE": "Civil Engineering",
}


# ============================================================
# SUBJECT DATA
# ============================================================

SUBJECT_DATA = {
    "CSE": [
        {
            "code": "CS501",
            "name": "Database Management Systems",
            "credits": 4,
            "topics": [
                ("Normalization (1NF-BCNF)", 2, 6),
                ("Transactions & ACID", 4, 5),
                ("ER to Relational Mapping", 1, 4),
                ("Indexing & B+ Trees", 3, 3),
                ("SQL Joins & Subqueries", 2, 5),
            ],
        },
        {
            "code": "CS502",
            "name": "Operating Systems",
            "credits": 4,
            "topics": [
                ("CPU Scheduling Algorithms", 2, 6),
                ("Deadlock Detection & Avoidance", 3, 4),
                ("Memory Paging & Segmentation", 4, 5),
                ("Process Synchronization", 2, 5),
            ],
        },
        {
            "code": "CS503",
            "name": "Computer Networks",
            "credits": 3,
            "topics": [
                ("TCP/IP Layer Model", 1, 5),
                ("Routing Algorithms", 3, 4),
                ("Congestion Control", 4, 3),
                ("OSI Model", 1, 5),
            ],
        },
        {
            "code": "CS504",
            "name": "Design and Analysis of Algorithms",
            "credits": 4,
            "topics": [
                ("Asymptotic Complexity", 1, 6),
                ("Divide and Conquer", 2, 5),
                ("Greedy Algorithms", 3, 5),
                ("Dynamic Programming", 4, 6),
            ],
        },
    ],

    "IT": [
        {
            "code": "IT501",
            "name": "Database Management Systems",
            "credits": 4,
            "topics": [
                ("ER Model", 1, 5),
                ("Normalization", 2, 6),
                ("SQL Queries", 2, 6),
                ("Transactions", 4, 5),
            ],
        },
        {
            "code": "IT502",
            "name": "Operating Systems",
            "credits": 4,
            "topics": [
                ("Process Management", 1, 5),
                ("CPU Scheduling", 2, 6),
                ("Deadlocks", 3, 5),
                ("Virtual Memory", 4, 6),
            ],
        },
        {
            "code": "IT503",
            "name": "Web Technology",
            "credits": 3,
            "topics": [
                ("HTML & CSS", 1, 4),
                ("JavaScript", 2, 6),
                ("HTTP", 3, 5),
                ("Web Security", 4, 5),
            ],
        },
        {
            "code": "IT504",
            "name": "Software Engineering",
            "credits": 3,
            "topics": [
                ("SDLC Models", 1, 5),
                ("Requirement Engineering", 2, 4),
                ("Software Testing", 3, 6),
                ("Agile Development", 4, 5),
            ],
        },
    ],

    "ECE": [
        {
            "code": "EC501",
            "name": "Digital Electronics",
            "credits": 4,
            "topics": [
                ("Logic Gates", 1, 5),
                ("Boolean Algebra", 2, 6),
                ("Flip Flops", 3, 5),
                ("Counters", 4, 4),
            ],
        },
        {
            "code": "EC502",
            "name": "Signals and Systems",
            "credits": 4,
            "topics": [
                ("Continuous Signals", 1, 4),
                ("Fourier Series", 2, 6),
                ("Laplace Transform", 3, 5),
                ("Z Transform", 4, 5),
            ],
        },
        {
            "code": "EC503",
            "name": "Communication Systems",
            "credits": 3,
            "topics": [
                ("AM Modulation", 1, 5),
                ("FM Modulation", 2, 5),
                ("Digital Communication", 3, 6),
                ("Noise", 4, 4),
            ],
        },
        {
            "code": "EC504",
            "name": "Microprocessors",
            "credits": 3,
            "topics": [
                ("8085 Architecture", 1, 6),
                ("Instruction Set", 2, 5),
                ("Interrupts", 3, 4),
                ("Interfacing", 4, 5),
            ],
        },
    ],

    "EEE": [
        {
            "code": "EE501",
            "name": "Power Systems",
            "credits": 4,
            "topics": [
                ("Power Generation", 1, 5),
                ("Transmission Lines", 2, 6),
                ("Load Flow", 3, 5),
                ("Fault Analysis", 4, 6),
            ],
        },
        {
            "code": "EE502",
            "name": "Electrical Machines",
            "credits": 4,
            "topics": [
                ("Transformers", 1, 6),
                ("DC Machines", 2, 5),
                ("Induction Motors", 3, 6),
                ("Synchronous Machines", 4, 5),
            ],
        },
        {
            "code": "EE503",
            "name": "Power Electronics",
            "credits": 3,
            "topics": [
                ("Power Diodes", 1, 4),
                ("SCR", 2, 5),
                ("Rectifiers", 3, 6),
                ("Inverters", 4, 5),
            ],
        },
        {
            "code": "EE504",
            "name": "Control Systems",
            "credits": 3,
            "topics": [
                ("Transfer Functions", 1, 5),
                ("Block Diagrams", 2, 5),
                ("Stability", 3, 6),
                ("PID Controllers", 4, 5),
            ],
        },
    ],

    "ME": [
        {
            "code": "ME501",
            "name": "Thermodynamics",
            "credits": 4,
            "topics": [
                ("First Law", 1, 6),
                ("Second Law", 2, 6),
                ("Entropy", 3, 5),
                ("Power Cycles", 4, 5),
            ],
        },
        {
            "code": "ME502",
            "name": "Fluid Mechanics",
            "credits": 4,
            "topics": [
                ("Fluid Properties", 1, 4),
                ("Bernoulli Equation", 2, 6),
                ("Pipe Flow", 3, 5),
                ("Boundary Layer", 4, 5),
            ],
        },
        {
            "code": "ME503",
            "name": "Manufacturing Processes",
            "credits": 3,
            "topics": [
                ("Casting", 1, 5),
                ("Welding", 2, 5),
                ("Machining", 3, 6),
                ("CNC", 4, 5),
            ],
        },
        {
            "code": "ME504",
            "name": "Machine Design",
            "credits": 3,
            "topics": [
                ("Design Principles", 1, 5),
                ("Shaft Design", 2, 6),
                ("Bearings", 3, 5),
                ("Gears", 4, 5),
            ],
        },
    ],

    "CE": [
        {
            "code": "CE501",
            "name": "Structural Analysis",
            "credits": 4,
            "topics": [
                ("Trusses", 1, 5),
                ("Shear Force & Bending Moment", 2, 6),
                ("Deflection", 3, 5),
                ("Indeterminate Structures", 4, 5),
            ],
        },
        {
            "code": "CE502",
            "name": "Geotechnical Engineering",
            "credits": 4,
            "topics": [
                ("Soil Properties", 1, 5),
                ("Compaction", 2, 4),
                ("Consolidation", 3, 6),
                ("Shear Strength", 4, 5),
            ],
        },
        {
            "code": "CE503",
            "name": "Transportation Engineering",
            "credits": 3,
            "topics": [
                ("Highway Planning", 1, 5),
                ("Traffic Engineering", 2, 6),
                ("Pavement Design", 3, 5),
                ("Railway Engineering", 4, 4),
            ],
        },
        {
            "code": "CE504",
            "name": "Environmental Engineering",
            "credits": 3,
            "topics": [
                ("Water Treatment", 1, 6),
                ("Wastewater Treatment", 2, 6),
                ("Air Pollution", 3, 5),
                ("Solid Waste Management", 4, 5),
            ],
        },
    ],
}


# ============================================================
# CAREER SKILL TREES (Skill Graph engine data)
#
# One entry per CareerTrack.name. Each category becomes a top-level
# SkillNode (parent_id=None); each leaf becomes a child SkillNode with its
# own tracked proficiency; "roles" become terminal is_role=True nodes under
# a "Career Roles" category. See app/services/skill_graph_engine.py for how
# these roll up into the graph/gap/next-best-action views.
# ============================================================

CAREER_TRACK_DEFS = [
    {"name": "Cybersecurity", "description": "Protect systems, networks, and data from attacks."},
    {"name": "AI/ML", "description": "Build and deploy machine learning and AI systems."},
    {"name": "Cloud Computing", "description": "Design, deploy, and secure infrastructure in the cloud."},
    {"name": "DevOps", "description": "Automate build, release, and infrastructure pipelines."},
    {"name": "Software Development", "description": "Design and build full-stack software products."},
    {"name": "Data Science", "description": "Turn raw data into decisions through analysis and modeling."},
]

SKILL_TREES = {
    "Cybersecurity": [
        {"category": "Networking", "required": 75, "leaves": [("TCP/IP", 80), ("DNS", 75), ("HTTP/HTTPS", 75), ("Subnetting", 70)]},
        {"category": "Linux", "required": 75, "leaves": [("CLI", 75), ("Permissions", 80), ("Processes", 70)]},
        {"category": "Security Fundamentals", "required": 70, "leaves": [("CIA Triad", 70), ("Authentication", 70), ("Cryptography", 65), ("Vulnerabilities", 70)]},
        {"category": "SOC", "required": 70, "leaves": [("SIEM", 80), ("Log Analysis", 75), ("Incident Response", 75), ("Threat Detection", 70)]},
        {"category": "Advanced", "required": 55, "leaves": [("Cloud Security", 60), ("Threat Hunting", 55), ("Malware Analysis", 55), ("Digital Forensics", 50)]},
        {"category": "Career Roles", "roles": ["SOC Analyst", "Security Analyst", "Cloud Security Engineer", "Security Engineer", "Penetration Tester"]},
    ],
    "AI/ML": [
        {"category": "Programming", "required": 70, "leaves": [("Python", 75), ("Data Structures", 65), ("NumPy & Pandas", 70)]},
        {"category": "Mathematics", "required": 65, "leaves": [("Linear Algebra", 65), ("Probability & Statistics", 65), ("Calculus", 60)]},
        {"category": "Machine Learning", "required": 70, "leaves": [("Supervised Learning", 70), ("Model Evaluation", 70), ("Feature Engineering", 65)]},
        {"category": "Deep Learning", "required": 55, "leaves": [("Neural Networks", 60), ("NLP Basics", 55), ("Computer Vision Basics", 50)]},
        {"category": "Career Roles", "roles": ["ML Engineer", "Data Scientist", "AI Research Intern"]},
    ],
    "Cloud Computing": [
        {"category": "Networking", "required": 70, "leaves": [("TCP/IP", 70), ("DNS", 65), ("Load Balancing", 60)]},
        {"category": "Linux", "required": 70, "leaves": [("CLI", 70), ("Shell Scripting", 65), ("Permissions", 65)]},
        {"category": "Cloud Platforms", "required": 70, "leaves": [("AWS Fundamentals", 75), ("IAM", 70), ("Cloud Storage", 65)]},
        {"category": "Containers & Security", "required": 60, "leaves": [("Docker", 65), ("Kubernetes Basics", 55), ("Cloud Security Monitoring", 55)]},
        {"category": "Career Roles", "roles": ["Cloud Engineer", "Cloud Security Engineer", "Solutions Architect"]},
    ],
    "DevOps": [
        {"category": "Version Control", "required": 70, "leaves": [("Git", 75), ("Branching Strategies", 65), ("Code Review", 60)]},
        {"category": "Linux & Scripting", "required": 70, "leaves": [("CLI", 70), ("Bash Scripting", 65), ("Cron & Automation", 60)]},
        {"category": "CI/CD", "required": 65, "leaves": [("Pipelines", 70), ("Testing Automation", 60), ("Build Tools", 60)]},
        {"category": "Containers & Orchestration", "required": 60, "leaves": [("Docker", 65), ("Kubernetes", 55), ("Infrastructure as Code", 55)]},
        {"category": "Career Roles", "roles": ["DevOps Engineer", "Site Reliability Engineer", "Platform Engineer"]},
    ],
    "Software Development": [
        {"category": "Programming Fundamentals", "required": 75, "leaves": [("Data Structures & Algorithms", 75), ("OOP", 70), ("Problem Solving", 70)]},
        {"category": "Web Development", "required": 65, "leaves": [("HTML/CSS/JS", 70), ("REST APIs", 65), ("React", 60)]},
        {"category": "Backend & Databases", "required": 65, "leaves": [("Backend Framework", 65), ("SQL", 65), ("System Design Basics", 55)]},
        {"category": "Engineering Practice", "required": 60, "leaves": [("Git", 70), ("Unit Testing", 60), ("Debugging", 65)]},
        {"category": "Career Roles", "roles": ["Software Engineer", "Full-Stack Developer", "Backend Developer"]},
    ],
    "Data Science": [
        {"category": "Programming", "required": 70, "leaves": [("Python", 70), ("SQL", 70), ("Pandas", 65)]},
        {"category": "Statistics", "required": 65, "leaves": [("Descriptive Statistics", 65), ("Probability", 60), ("Hypothesis Testing", 60)]},
        {"category": "Data Analysis & Viz", "required": 65, "leaves": [("Exploratory Data Analysis", 65), ("Matplotlib & Seaborn", 60), ("Storytelling with Data", 55)]},
        {"category": "Machine Learning", "required": 60, "leaves": [("Regression & Classification", 65), ("Model Evaluation", 60), ("Feature Engineering", 55)]},
        {"category": "Career Roles", "roles": ["Data Analyst", "Data Scientist", "Business Analyst"]},
    ],
}

# Demo proficiency for the primary demo student (Preeti Tiwari, Cybersecurity
# track). Networking is fully mastered, Linux is nearly done except
# Permissions — so the Next Best Action engine has something meaningful and
# realistic to recommend out of the box.
DEMO_CYBER_PROFICIENCY = {
    "TCP/IP": 85, "DNS": 80, "HTTP/HTTPS": 82, "Subnetting": 75,
    "CLI": 85, "Permissions": 58, "Processes": 78,
    "CIA Triad": 50, "Authentication": 45, "Cryptography": 30, "Vulnerabilities": 40,
    "SIEM": 35, "Log Analysis": 40, "Incident Response": 35, "Threat Detection": 30,
    "Cloud Security": 15, "Threat Hunting": 10, "Malware Analysis": 10, "Digital Forensics": 5,
}


# ============================================================
# 15-MINUTE CHALLENGE — QUESTION BANK
#
# Keyed by leaf-node name (must match a `leaf_name` in SKILL_TREES above).
# Each entry is a tuple:
#   (question_text, option_a, option_b, option_c, option_d, correct_option, explanation, difficulty)
#
# Covers every Cybersecurity leaf node (Preeti's demo track, so the
# challenge is fully playable out of the box for the seeded demo student)
# plus a couple of sample leaves from AI/ML and Cloud Computing to show the
# pattern extends to other tracks. Faculty/admin can add more at any time
# via POST /api/challenges/questions — this seed data is a starting bank,
# not a ceiling.
# ============================================================

QUIZ_QUESTIONS_SEED = {
    "TCP/IP": [
        ("Which layer of the TCP/IP model is responsible for routing packets between networks?", "Application", "Transport", "Internet", "Network Access", "C", "The Internet layer (IP) handles logical addressing and routing between networks.", "easy"),
        ("What does the three-way handshake (SYN, SYN-ACK, ACK) establish?", "A UDP session", "A TCP connection", "A DNS lookup", "An ARP mapping", "B", "TCP uses the three-way handshake to reliably establish a connection before data transfer.", "medium"),
        ("Which protocol is connectionless and does not guarantee delivery?", "TCP", "UDP", "FTP", "HTTP", "B", "UDP is a connectionless protocol with no delivery guarantee, used where speed matters more than reliability.", "easy"),
    ],
    "DNS": [
        ("What is the default port used by DNS?", "21", "53", "80", "443", "B", "DNS listens on port 53 for both UDP and TCP traffic.", "easy"),
        ("Which DNS record type maps a domain name to an IPv4 address?", "MX", "CNAME", "A", "TXT", "C", "An 'A' record maps a hostname directly to an IPv4 address.", "easy"),
        ("A DNS cache poisoning attack primarily aims to do what?", "Encrypt DNS traffic", "Redirect users to malicious IPs by corrupting cached records", "Slow down the DNS server", "Register new domains", "B", "Cache poisoning injects false records so users are silently redirected to attacker-controlled addresses.", "medium"),
    ],
    "HTTP/HTTPS": [
        ("Which port does HTTPS use by default?", "80", "8080", "443", "22", "C", "HTTPS defaults to TCP port 443.", "easy"),
        ("What does the 'S' in HTTPS add to plain HTTP?", "Speed", "TLS/SSL encryption", "Session persistence", "Static caching", "B", "HTTPS wraps HTTP in TLS/SSL to encrypt traffic between client and server.", "easy"),
        ("Which HTTP status code indicates the client must authenticate?", "200", "301", "401", "500", "C", "401 Unauthorized means the request needs valid authentication credentials.", "medium"),
    ],
    "Subnetting": [
        ("A /24 subnet mask corresponds to how many usable host addresses (typically)?", "254", "256", "128", "512", "A", "A /24 gives 256 addresses total; 2 are reserved (network + broadcast), leaving 254 usable.", "medium"),
        ("What is the subnet mask for a /26 network?", "255.255.255.0", "255.255.255.192", "255.255.255.224", "255.255.0.0", "B", "/26 borrows 2 extra bits from the host portion, giving 255.255.255.192.", "hard"),
        ("Why do organizations subnet a large network into smaller ones?", "To increase broadcast traffic", "To improve security and manage traffic more efficiently", "To disable routing", "To remove the need for IP addresses", "B", "Subnetting isolates traffic, reduces broadcast domains, and improves manageability and security.", "easy"),
    ],
    "CLI": [
        ("Which Linux command lists files including hidden ones?", "ls", "ls -a", "cd", "pwd", "B", "The -a flag shows all files, including those starting with a dot (hidden files).", "easy"),
        ("Which command shows currently running processes in real time?", "ps", "top", "cat", "grep", "B", "'top' gives a live, continuously updating view of running processes and resource usage.", "easy"),
        ("What does 'grep -r \"error\" /var/log' do?", "Deletes error logs", "Recursively searches for 'error' in files under /var/log", "Renames log files", "Compresses the log directory", "B", "grep -r searches recursively through a directory for the given pattern.", "medium"),
    ],
    "Permissions": [
        ("In Linux, what does chmod 755 grant to the file owner?", "Read only", "Read, write, execute", "Write only", "No access", "B", "755 = rwx for owner (7), r-x for group and others (5 each).", "medium"),
        ("Which command changes the owner of a file?", "chmod", "chown", "chgrp", "ls -l", "B", "chown changes the user (and optionally group) that owns a file.", "easy"),
        ("What does the 'sticky bit' on a directory typically restrict?", "Who can read files", "Who can delete/rename files owned by others", "File execution", "File compression", "B", "The sticky bit (e.g. on /tmp) prevents users from deleting files they don't own, even with write access to the directory.", "hard"),
    ],
    "Processes": [
        ("Which signal is sent by 'kill -9 <pid>'?", "SIGTERM", "SIGKILL", "SIGSTOP", "SIGHUP", "B", "Signal 9 is SIGKILL, which forcibly terminates a process without cleanup.", "medium"),
        ("What is a zombie process?", "A process consuming 100% CPU", "A terminated process whose exit status hasn't been read by its parent", "A process running as root", "A process with no PID", "B", "A zombie has finished executing but still has an entry in the process table until the parent reads its exit status.", "hard"),
        ("Which command shows a process tree of parent/child relationships?", "ps aux", "pstree", "df -h", "free -m", "B", "pstree visualizes running processes as a hierarchical tree.", "easy"),
    ],
    "CIA Triad": [
        ("What does the 'I' in the CIA triad stand for?", "Identity", "Integrity", "Isolation", "Interoperability", "B", "The CIA triad is Confidentiality, Integrity, and Availability.", "easy"),
        ("A ransomware attack that encrypts files primarily violates which CIA principle?", "Confidentiality", "Integrity", "Availability", "Authentication", "C", "By blocking legitimate access to data, ransomware primarily attacks Availability.", "medium"),
        ("Hashing a file to detect tampering is an example of protecting which property?", "Confidentiality", "Integrity", "Availability", "Non-repudiation", "B", "Hash checks verify that data hasn't been altered, which is the definition of Integrity.", "medium"),
    ],
    "Authentication": [
        ("What does MFA stand for?", "Multiple File Access", "Multi-Factor Authentication", "Managed Firewall Access", "Mandatory Firewall Authorization", "B", "MFA requires two or more independent credentials to verify identity.", "easy"),
        ("Which of these is 'something you are' as an authentication factor?", "Password", "Security token", "Fingerprint", "PIN", "C", "Biometrics like fingerprints are the 'something you are' factor.", "easy"),
        ("What is the main weakness of relying solely on password-based authentication?", "It's too fast", "Passwords can be phished, guessed, or reused across sites", "It requires hardware", "It's too expensive", "B", "Single-factor password auth is vulnerable to phishing, credential stuffing, and weak/reused passwords.", "medium"),
    ],
    "Cryptography": [
        ("Which type of encryption uses the same key for encryption and decryption?", "Asymmetric", "Symmetric", "Hashing", "Digital signature", "B", "Symmetric encryption (e.g. AES) uses one shared key for both operations.", "easy"),
        ("What is the primary purpose of a digital signature?", "Encrypt the entire message", "Verify authenticity and integrity of a message", "Compress data", "Generate session keys", "B", "Digital signatures let a recipient verify who sent a message and that it wasn't altered.", "medium"),
        ("Which algorithm is a widely used asymmetric encryption scheme?", "AES", "RSA", "DES", "MD5", "B", "RSA is a classic public-key (asymmetric) cryptosystem using a public/private key pair.", "medium"),
    ],
    "Vulnerabilities": [
        ("What does CVE stand for?", "Cyber Vulnerability Engine", "Common Vulnerabilities and Exposures", "Critical Vendor Escalation", "Certified Vulnerability Evaluation", "B", "CVE is a standardized public list of known cybersecurity vulnerabilities.", "easy"),
        ("A SQL injection vulnerability typically arises from what root cause?", "Weak passwords", "Unsanitized user input concatenated into database queries", "Outdated CSS", "Slow network speed", "B", "SQLi happens when untrusted input is inserted into a query without proper sanitization/parameterization.", "medium"),
        ("What is a 'zero-day' vulnerability?", "A bug fixed on day zero of release", "A flaw unknown to the vendor with no patch available yet", "A vulnerability with zero severity", "A test environment issue", "B", "A zero-day is a vulnerability that's exploitable before the vendor has released (or even knows about) a fix.", "medium"),
    ],
    "SIEM": [
        ("What does SIEM stand for?", "Security Information and Event Management", "System Integrity and Encryption Model", "Secure Internet Email Monitoring", "Server Incident Escalation Method", "A", "SIEM tools aggregate and correlate security logs/events for detection and response.", "easy"),
        ("What is the primary benefit of correlating logs across multiple sources in a SIEM?", "Reducing storage costs", "Detecting attack patterns invisible in any single log source alone", "Automatically patching systems", "Encrypting all traffic", "B", "Correlation surfaces multi-stage attacks that wouldn't be obvious from one log source in isolation.", "medium"),
        ("Which of these is a common SIEM platform?", "Splunk", "Photoshop", "Excel", "Figma", "A", "Splunk is a widely used SIEM/log-analysis platform in SOC environments.", "easy"),
    ],
    "Log Analysis": [
        ("What is the main purpose of centralized log analysis?", "To reduce disk usage", "To detect anomalies and reconstruct incident timelines across systems", "To speed up application code", "To design UI layouts", "B", "Centralized logs let analysts spot anomalies and piece together what happened during an incident.", "easy"),
        ("Repeated failed login attempts followed by one success in a log most likely indicates?", "Normal user behavior", "A possible brute-force attack that succeeded", "A software bug", "A scheduled backup job", "B", "That pattern is a classic brute-force / credential-guessing signature worth investigating.", "medium"),
        ("What does log 'normalization' mean in a SIEM context?", "Deleting old logs", "Converting logs from different sources into a consistent format for analysis", "Compressing logs", "Encrypting logs at rest", "B", "Normalization maps varied log formats into a common schema so they can be searched and correlated together.", "hard"),
    ],
    "Incident Response": [
        ("Which is the correct general order of the incident response lifecycle?", "Eradication, Detection, Preparation, Recovery", "Preparation, Detection & Analysis, Containment, Eradication, Recovery, Lessons Learned", "Recovery, Containment, Preparation", "Detection, Recovery, Preparation", "B", "This is the standard NIST-aligned IR lifecycle order.", "medium"),
        ("What is the first priority immediately after detecting an active breach?", "Public announcement", "Containment to limit further damage", "Deleting all logs", "Rebuilding all servers immediately", "B", "Containment comes first to stop the attacker from causing further damage while investigation continues.", "easy"),
        ("Why is a post-incident 'lessons learned' review important?", "It's a legal formality with no real value", "It improves defenses and response process for future incidents", "It replaces the need for monitoring", "It's only for insurance purposes", "B", "Lessons-learned reviews turn an incident into concrete improvements to prevent or better handle the next one.", "easy"),
    ],
    "Threat Detection": [
        ("What is the difference between signature-based and behavior-based detection?", "There is no difference", "Signature-based matches known patterns; behavior-based flags anomalous activity", "Signature-based is always faster", "Behavior-based only works offline", "B", "Signature detection matches known indicators; behavioral/anomaly detection flags deviations from normal activity, catching novel threats.", "medium"),
        ("What is a false positive in threat detection?", "A real attack that was missed", "A benign event incorrectly flagged as malicious", "A confirmed breach", "A patched vulnerability", "B", "A false positive wastes analyst time by flagging legitimate activity as a threat.", "easy"),
        ("What does IOC stand for in threat detection?", "Internet of Computers", "Indicator of Compromise", "Incident Operations Center", "Internal Object Cache", "B", "IOCs are forensic artifacts (IPs, hashes, domains) that suggest a system has been compromised.", "easy"),
    ],
    "Cloud Security": [
        ("Under the shared responsibility model, who is typically responsible for securing data 'in' the cloud (not the infrastructure)?", "The cloud provider only", "The customer", "No one — it's automatic", "A third-party auditor", "B", "In most cloud models, the customer is responsible for securing their data, identities, and configurations, even though the provider secures the underlying infrastructure.", "medium"),
        ("What is the most common cause of cloud data breaches?", "Hardware failure", "Misconfigured storage/access permissions", "Slow internet speed", "Too much encryption", "B", "Misconfigurations (e.g. publicly exposed storage buckets) are the leading cause of cloud breaches.", "medium"),
        ("What does IAM stand for in a cloud context?", "Internet Access Monitor", "Identity and Access Management", "Infrastructure Automation Module", "Internal Application Manager", "B", "IAM controls who (identity) can do what (access) within a cloud environment.", "easy"),
    ],
    "Threat Hunting": [
        ("How does proactive threat hunting differ from typical SOC monitoring?", "It only reviews closed tickets", "It actively searches for hidden threats rather than waiting for alerts", "It replaces the need for logs", "It focuses only on physical security", "B", "Threat hunting is hypothesis-driven, proactive searching for attackers who evaded existing detections, rather than passively waiting for alerts.", "medium"),
        ("What is a common starting point ('hypothesis') for a threat hunt?", "A random guess with no data", "Known TTPs (tactics, techniques, procedures) from threat intelligence", "The company's marketing plan", "The office floor plan", "B", "Hunters often start from known attacker TTPs (e.g. MITRE ATT&CK) to search for matching activity in their environment.", "medium"),
        ("Why is baseline knowledge of 'normal' network behavior important for threat hunting?", "It isn't important", "It's the only way to spot subtle deviations that indicate hidden threats", "It slows down the hunt unnecessarily", "It's only useful for compliance reports", "B", "Without a normal baseline, hunters can't reliably distinguish subtle malicious activity from everyday noise.", "hard"),
    ],
    "Malware Analysis": [
        ("What is the key difference between static and dynamic malware analysis?", "Static runs the malware; dynamic doesn't", "Static examines the file without executing it; dynamic observes it running in a sandbox", "There is no difference", "Static only works on Windows", "B", "Static analysis inspects code/structure without execution; dynamic analysis runs the sample in an isolated environment to observe behavior.", "medium"),
        ("Why do analysts use an isolated sandbox to run suspected malware?", "To make it run faster", "To observe its behavior safely without risking the production environment", "Sandboxes are required by law", "To automatically delete the malware", "B", "A sandbox contains any damage while letting analysts observe what the malware actually does.", "easy"),
        ("What is a 'hash' used for when sharing malware samples with the security community?", "To encrypt the sample", "To uniquely identify/fingerprint the sample without sharing the actual file", "To compress the file", "To translate it to another language", "B", "A hash (e.g. SHA-256) acts as a unique fingerprint so analysts can reference/match a sample without transmitting the file itself.", "medium"),
    ],
    "Digital Forensics": [
        ("What is the primary goal of maintaining a 'chain of custody' for digital evidence?", "To make the investigation faster", "To prove evidence wasn't tampered with, for legal admissibility", "To reduce storage costs", "To encrypt the evidence", "B", "Chain of custody documents who handled evidence and when, which is essential for it to hold up legally.", "medium"),
        ("Why do forensic investigators work from a disk image rather than the original drive?", "Images are smaller", "To preserve the original evidence unmodified while analyzing a copy", "Images run faster", "It's required only for cloud systems", "B", "Working from a forensic copy prevents accidental modification of the original evidence.", "easy"),
        ("What is 'volatile' data in the context of digital forensics?", "Data on a hard drive", "Data that is lost when a system loses power, e.g. RAM contents", "Encrypted backups", "Data stored in the cloud", "B", "Volatile data (RAM, running processes, network connections) disappears on power-off, so it must be captured first during live response.", "medium"),
    ],
    # Sample extensibility beyond Cybersecurity — same pattern applies to
    # every other track's leaves; add more via POST /api/challenges/questions.
    "Python": [
        ("What data type does `type([])` return in Python?", "tuple", "list", "dict", "set", "B", "Square brackets `[]` create an empty list.", "easy"),
        ("Which keyword defines a function in Python?", "func", "def", "function", "lambda", "B", "Functions are defined with the `def` keyword.", "easy"),
        ("What does a list comprehension like `[x*2 for x in range(5)]` produce?", "A generator object only", "[0, 2, 4, 6, 8]", "An error", "A tuple", "B", "It builds a new list by doubling each value from range(5).", "medium"),
    ],
    "IAM": [
        ("What is the 'principle of least privilege' in IAM?", "Give every user admin access by default", "Grant users only the permissions they need to do their job, nothing more", "Disable all permissions", "Allow unlimited API keys", "B", "Least privilege minimizes the blast radius if an identity is compromised by limiting unnecessary access.", "easy"),
        ("What is an IAM 'role' typically used for in cloud environments?", "Storing passwords in plaintext", "Granting temporary, scoped permissions to a service or user without long-lived credentials", "Encrypting network traffic", "Managing DNS records", "B", "Roles let services/users assume temporary permissions, avoiding long-lived embedded credentials.", "medium"),
        ("Why is enabling MFA on privileged cloud accounts considered a baseline security practice?", "It's optional and rarely useful", "It significantly reduces the risk of account takeover from stolen passwords alone", "It slows down legitimate logins with no benefit", "It replaces the need for IAM policies entirely", "B", "MFA blocks most credential-based takeover attempts even if a password is leaked or guessed.", "easy"),
    ],

    # --- AI/ML ---
    "Data Structures": [
        ("Which data structure uses LIFO (Last In, First Out) ordering?", "Queue", "Stack", "Array", "Linked List", "B", "A stack pops the most recently pushed element first, i.e. Last In, First Out.", "easy"),
        ("What is the average-case time complexity of a hash table lookup?", "O(n)", "O(log n)", "O(1)", "O(n^2)", "C", "A well-distributed hash table gives O(1) average-case lookup.", "medium"),
        ("Which data structure would you use to implement a breadth-first search?", "Stack", "Queue", "Priority Queue", "Binary Tree", "B", "BFS explores level by level using a FIFO queue to track the next nodes to visit.", "medium"),
    ],
    "NumPy & Pandas": [
        ("What does `df.head()` do in Pandas?", "Deletes the first row", "Returns the first 5 rows by default", "Sorts the DataFrame", "Returns column names", "B", "`head()` previews the first n rows (default 5) of a DataFrame.", "easy"),
        ("What is a key advantage of a NumPy array over a Python list for numerical computation?", "It can hold mixed types more easily", "Vectorized operations are much faster due to contiguous memory and compiled loops", "It has no size limit", "It's always mutable", "B", "NumPy arrays store homogeneous data contiguously, letting vectorized operations run at compiled speed instead of Python-level loops.", "medium"),
        ("What does `df.groupby('col').mean()` compute?", "The mean of the entire DataFrame", "The mean of each group formed by unique values in 'col'", "The mean of only 'col'", "An error, since groupby needs two columns", "B", "groupby splits the DataFrame by unique values of 'col', then mean() aggregates each group separately.", "medium"),
    ],
    "Linear Algebra": [
        ("What does the dot product of two orthogonal vectors equal?", "1", "0", "The sum of their magnitudes", "Undefined", "B", "Orthogonal vectors are perpendicular, and their dot product is always zero.", "easy"),
        ("In the context of ML, what does a matrix's 'transpose' operation do?", "Multiplies each element by -1", "Flips rows and columns", "Computes the inverse", "Normalizes the values", "B", "Transposing a matrix swaps its rows and columns.", "easy"),
        ("Why are eigenvalues and eigenvectors relevant to techniques like PCA?", "They are unrelated to PCA", "They identify the directions (components) of maximum variance in the data", "They only matter for neural networks", "They are used to normalize data", "B", "PCA finds the eigenvectors of the covariance matrix, which point along directions of maximum variance, with eigenvalues indicating how much.", "hard"),
    ],
    "Probability & Statistics": [
        ("What does the standard deviation measure?", "The average value", "The spread/dispersion of data around the mean", "The most frequent value", "The total count of data points", "B", "Standard deviation quantifies how spread out values are from the mean.", "easy"),
        ("If two events are independent, how do you compute the probability that both occur?", "Add their probabilities", "Multiply their probabilities", "Subtract one from the other", "Divide one by the other", "B", "For independent events, P(A and B) = P(A) * P(B).", "medium"),
        ("What does a normal distribution's bell curve represent?", "Data is always increasing", "Most values cluster around the mean with symmetric tails", "All values are equally likely", "There is no variance", "B", "A normal distribution is symmetric with most values near the mean and progressively fewer further away.", "easy"),
    ],
    "Calculus": [
        ("In gradient descent, what does the gradient of the loss function represent?", "The current loss value", "The direction of steepest increase of the loss function", "A random search direction", "The learning rate", "B", "The gradient points in the direction of steepest increase, so gradient descent moves in the opposite direction to reduce loss.", "medium"),
        ("What is a partial derivative used for in multivariable functions?", "Finding the average of all variables", "Measuring how the function changes with respect to one variable, holding others constant", "Simplifying the function", "Removing variables from the equation", "B", "A partial derivative isolates the rate of change with respect to a single variable while others are held fixed.", "medium"),
        ("Why does the chain rule matter for training neural networks?", "It doesn't relate to neural networks", "It enables backpropagation by composing derivatives through layers", "It only applies to convolutional layers", "It replaces the need for a loss function", "B", "Backpropagation uses the chain rule to compute gradients of the loss with respect to weights across composed layer functions.", "hard"),
    ],
    "Supervised Learning": [
        ("Which of these is a supervised learning task?", "Clustering customers into segments", "Predicting house prices from labeled training data", "Reducing dimensionality of a dataset", "Finding association rules in transactions", "B", "Predicting a labeled target (price) from features is a classic supervised regression task.", "easy"),
        ("What is the difference between classification and regression?", "There is no difference", "Classification predicts discrete categories; regression predicts continuous values", "Regression is only for images", "Classification always uses neural networks", "B", "Classification outputs a category label, while regression outputs a continuous numeric value.", "easy"),
        ("Why is splitting data into train and test sets important in supervised learning?", "It's not necessary if the model is good", "To evaluate how well the model generalizes to unseen data", "To make training faster", "To reduce the number of features", "B", "A held-out test set estimates how the model performs on data it hasn't seen, revealing overfitting.", "medium"),
    ],
    "Model Evaluation": [
        ("In a confusion matrix, what does a 'false positive' represent?", "The model correctly predicted the negative class", "The model predicted positive but the actual label was negative", "The model predicted negative but the actual label was positive", "The model made no prediction", "B", "A false positive is an incorrect positive prediction where the true label was actually negative.", "medium"),
        ("What does the F1 score balance?", "Training speed and accuracy", "Precision and recall", "Bias and variance", "Learning rate and epochs", "B", "The F1 score is the harmonic mean of precision and recall, balancing both.", "medium"),
        ("Why might accuracy be a misleading metric on an imbalanced dataset?", "Accuracy is always correct regardless of class balance", "A model can score high accuracy just by always predicting the majority class", "Accuracy can't be computed on imbalanced data", "Accuracy only works for regression", "B", "With a heavily skewed class distribution, predicting only the majority class can yield high accuracy while being useless.", "medium"),
    ],
    "Feature Engineering": [
        ("What is 'one-hot encoding' used for?", "Scaling numeric features", "Converting categorical variables into binary columns a model can use", "Removing outliers", "Reducing the number of rows", "B", "One-hot encoding represents each category as a separate binary column so models can process categorical data.", "easy"),
        ("Why might you normalize or scale numeric features before training some models?", "It's purely cosmetic", "Some algorithms (e.g. gradient descent, distance-based models) are sensitive to feature scale", "It changes the number of features", "It's only needed for images", "B", "Unscaled features with very different ranges can dominate distance calculations or slow/destabilize gradient-based optimization.", "medium"),
        ("What is feature selection?", "Adding as many features as possible", "Choosing the most relevant features to improve model performance and reduce complexity", "Renaming columns in a dataset", "A step only used in deep learning", "B", "Feature selection narrows down to the most useful features, which can reduce overfitting and improve interpretability/speed.", "medium"),
    ],
    "Neural Networks": [
        ("What is the role of an activation function in a neural network?", "It initializes the weights", "It introduces non-linearity, letting the network learn complex patterns", "It only affects the output layer", "It replaces the need for training data", "B", "Without a non-linear activation function, stacked layers would collapse into a single linear transformation.", "medium"),
        ("What does 'backpropagation' compute?", "The forward pass output", "The gradients of the loss with respect to each weight, used to update them", "The number of layers needed", "The learning rate schedule", "B", "Backpropagation applies the chain rule to compute how much each weight contributed to the error, enabling weight updates.", "medium"),
        ("What problem does the ReLU activation function help address compared to sigmoid, in deep networks?", "It makes training slower", "It reduces the vanishing gradient problem for positive inputs", "It removes the need for a loss function", "It only works for classification", "B", "ReLU's constant gradient for positive inputs helps gradients flow better through deep networks compared to sigmoid's saturating gradients.", "hard"),
    ],
    "NLP Basics": [
        ("What is 'tokenization' in NLP?", "Encrypting text data", "Splitting text into smaller units like words or subwords", "Translating text to another language", "Removing all punctuation permanently", "B", "Tokenization breaks raw text into tokens (words, subwords, or characters) for further processing.", "easy"),
        ("What does TF-IDF measure?", "The total number of documents", "How important a word is to a document relative to a collection of documents", "The grammatical structure of a sentence", "The sentiment of a document", "B", "TF-IDF weighs term frequency in a document against how common the term is across all documents, highlighting distinctive words.", "medium"),
        ("Why are word embeddings (e.g. Word2Vec) useful compared to one-hot word representations?", "They use more memory with no benefit", "They capture semantic similarity between words in a dense vector space", "They eliminate the need for any training data", "They only work for single-character tokens", "B", "Embeddings place semantically similar words close together in vector space, unlike sparse, meaning-less one-hot vectors.", "medium"),
    ],
    "Computer Vision Basics": [
        ("What is a 'convolution' operation used for in CNNs?", "Randomly shuffling pixels", "Sliding a filter over an image to detect local patterns like edges", "Compressing the image file size", "Converting images to grayscale only", "B", "A convolutional filter slides across the image, detecting local spatial patterns such as edges or textures.", "medium"),
        ("What does 'pooling' (e.g. max pooling) do in a CNN?", "Increases the image resolution", "Downsamples feature maps, reducing spatial size while retaining key information", "Adds color channels", "Removes the need for convolution layers", "B", "Pooling reduces the spatial dimensions of feature maps, lowering computation and adding some translation invariance.", "medium"),
        ("Why is data augmentation (e.g. flips, rotations) commonly used in image classification training?", "To make the dataset smaller", "To artificially increase training data diversity and reduce overfitting", "To remove the need for labels", "It has no effect on model performance", "B", "Augmentation creates varied versions of training images, helping the model generalize better and overfit less.", "medium"),
    ],

    # --- Cloud Computing ---
    "Load Balancing": [
        ("What is a common load balancing algorithm that distributes requests evenly in turn?", "Round robin", "Random deletion", "Binary search", "Depth-first routing", "A", "Round robin cycles through servers in order, distributing requests evenly.", "easy"),
        ("Why use health checks with a load balancer?", "To slow down traffic intentionally", "To detect and stop routing traffic to unhealthy/unresponsive servers", "To encrypt traffic", "To reduce the number of servers automatically", "B", "Health checks let the load balancer route only to servers confirmed to be responding correctly.", "medium"),
        ("What is the difference between Layer 4 and Layer 7 load balancing?", "There is no difference", "Layer 4 routes based on IP/port; Layer 7 routes based on application-level data like HTTP headers/URL", "Layer 7 is slower and never used in production", "Layer 4 only works with HTTPS", "B", "Layer 4 operates at the transport layer (IP/TCP/UDP), while Layer 7 makes routing decisions based on application content.", "hard"),
    ],
    "Shell Scripting": [
        ("What does the shebang line `#!/bin/bash` at the top of a script do?", "It's a comment with no effect", "It tells the system which interpreter to use to run the script", "It imports a bash library", "It sets file permissions", "B", "The shebang specifies the interpreter that should execute the script.", "easy"),
        ("In a bash script, what does `$1` refer to?", "The script's exit code", "The first argument passed to the script", "The current working directory", "The script's process ID", "B", "`$1` is the first positional argument passed when the script is invoked.", "easy"),
        ("What is the purpose of `set -e` at the start of a bash script?", "It enables debug mode only", "It causes the script to exit immediately if any command fails", "It sets an environment variable named e", "It disables error messages", "B", "`set -e` makes the script exit as soon as a command returns a non-zero (failure) exit status.", "medium"),
    ],
    "AWS Fundamentals": [
        ("What AWS service provides scalable object storage?", "EC2", "S3", "IAM", "VPC", "B", "Amazon S3 (Simple Storage Service) is AWS's object storage service.", "easy"),
        ("What is Amazon EC2 primarily used for?", "Object storage", "Resizable virtual compute instances", "DNS management", "Identity management", "B", "EC2 provides resizable virtual servers (instances) for compute workloads.", "easy"),
        ("What is the purpose of an AWS VPC?", "To store files", "To provide an isolated virtual network for your cloud resources", "To manage billing", "To run serverless functions", "B", "A VPC (Virtual Private Cloud) lets you provision a logically isolated network section for your AWS resources.", "medium"),
    ],
    "Cloud Storage": [
        ("What is the difference between block storage and object storage?", "There is no difference", "Block storage is low-level, disk-like storage; object storage manages data as discrete objects with metadata, accessed via API", "Object storage is always faster for databases", "Block storage can't be used in the cloud", "B", "Block storage behaves like a raw disk (good for databases/VMs), while object storage stores whole objects with metadata, typically accessed over HTTP APIs.", "medium"),
        ("Why might you configure a storage lifecycle policy in the cloud?", "To permanently disable storage", "To automatically move or delete data based on age to reduce cost", "To encrypt data automatically with no other effect", "To increase storage latency", "B", "Lifecycle policies automate transitioning older data to cheaper storage tiers or deleting it, controlling cost.", "medium"),
        ("What does 'durability' mean for cloud storage (e.g. '99.999999999%')?", "How fast data can be retrieved", "The probability that stored data will not be lost over time", "How many users can access it simultaneously", "The maximum file size allowed", "B", "Durability measures the likelihood that data remains intact and isn't lost, independent of retrieval speed.", "medium"),
    ],
    "Docker": [
        ("What is the purpose of a Dockerfile?", "To store container logs", "To define the steps for building a Docker image", "To monitor running containers", "To manage cloud billing", "B", "A Dockerfile contains instructions that Docker uses to build an image layer by layer.", "easy"),
        ("Why are Docker containers considered lightweight compared to virtual machines?", "They don't run any code", "They share the host OS kernel instead of virtualizing an entire OS", "They can only run one process ever", "They require no CPU or memory", "B", "Containers share the host kernel rather than emulating a full guest OS, making them faster to start and less resource-heavy than VMs.", "medium"),
        ("What does `docker-compose` help you do?", "Write Dockerfiles automatically", "Define and run multi-container applications from a single config file", "Replace the need for Docker entirely", "Compile source code", "B", "docker-compose lets you define multiple services/containers and their relationships in one YAML file and run them together.", "medium"),
    ],
    "Kubernetes Basics": [
        ("What is a 'pod' in Kubernetes?", "A physical server", "The smallest deployable unit, usually wrapping one or more containers", "A type of load balancer", "A storage volume", "B", "A pod is Kubernetes' smallest deployable unit, typically running one or more tightly coupled containers.", "easy"),
        ("What does a Kubernetes 'Deployment' manage?", "DNS records", "The desired state and rollout of a set of replica pods", "Billing for the cluster", "Physical node hardware", "B", "A Deployment manages replica pods, handling scaling and rolling updates to reach a desired state.", "medium"),
        ("Why does Kubernetes use a 'Service' object?", "To store container images", "To provide a stable network endpoint to a dynamic set of pods", "To compile application code", "To back up cluster data", "B", "Pods are ephemeral with changing IPs; a Service gives a stable address/DNS name that routes to the current healthy pods.", "medium"),
    ],
    "Cloud Security Monitoring": [
        ("What is the purpose of cloud audit logs (e.g. AWS CloudTrail)?", "To store application data", "To record who did what, when, across your cloud account for security/compliance", "To speed up network traffic", "To manage user passwords", "B", "Audit logs capture API calls and actions taken in the account, essential for detecting and investigating suspicious activity.", "medium"),
        ("Why is it risky to leave a cloud storage bucket publicly accessible by default?", "It isn't risky if the data is small", "It can expose sensitive data to anyone on the internet", "Public buckets are always free", "It only affects billing, not security", "B", "A publicly accessible bucket can leak sensitive data to any unauthenticated user who finds or guesses the URL.", "easy"),
        ("What is a cloud security posture management (CSPM) tool primarily used for?", "Writing application code", "Continuously scanning cloud configurations for misconfigurations and compliance violations", "Managing employee payroll", "Replacing firewalls entirely", "B", "CSPM tools continuously assess cloud resource configurations against security best practices and compliance standards.", "hard"),
    ],

    # --- DevOps ---
    "Git": [
        ("What command creates a new branch and switches to it in one step?", "git branch", "git checkout -b", "git merge", "git clone", "B", "`git checkout -b <name>` creates a new branch and switches to it immediately.", "easy"),
        ("What is the purpose of `git rebase`?", "To delete a branch", "To reapply commits on top of another base branch, creating a linear history", "To permanently delete commit history", "To clone a repository", "B", "Rebase moves/replays a branch's commits onto another base, producing a cleaner, linear history compared to a merge commit.", "medium"),
        ("What does `git merge` do differently from `git rebase` when combining branches?", "They are identical in every way", "Merge preserves both histories with a merge commit; rebase rewrites commits onto a new base", "Rebase deletes the target branch", "Merge only works on the main branch", "B", "A merge creates a new commit joining two histories, while rebase rewrites one branch's commits so history appears linear.", "medium"),
    ],
    "Branching Strategies": [
        ("In Git Flow, what is the purpose of the 'develop' branch?", "It's where production hotfixes are made directly", "It serves as the integration branch for ongoing feature work before release", "It's automatically deleted after each commit", "It replaces the need for feature branches", "B", "The develop branch integrates completed features and serves as the base for release branches in Git Flow.", "medium"),
        ("What is 'trunk-based development'?", "Never merging code until the project ends", "A strategy where developers frequently merge small changes into a single main branch", "Creating a new branch per developer that is never merged", "Using only tags instead of branches", "B", "Trunk-based development emphasizes small, frequent commits merged directly (or via short-lived branches) into a shared main branch.", "medium"),
        ("Why use a 'feature branch' workflow?", "To avoid using version control", "To isolate in-progress work so it doesn't affect the stable main branch until it's ready", "It's required by all version control systems", "To make code review impossible", "B", "Feature branches let developers work in isolation, keeping unfinished/unstable code out of the main branch until merged.", "easy"),
    ],
    "Code Review": [
        ("What is a primary goal of code review beyond catching bugs?", "Slowing down development for no reason", "Sharing knowledge across the team and maintaining consistent code quality", "Replacing the need for testing", "Assigning blame for mistakes", "B", "Code review spreads knowledge, catches issues early, and helps maintain consistent standards across a codebase.", "easy"),
        ("What makes a pull request easier to review effectively?", "Making it as large as possible", "Keeping it small and focused on a single change with a clear description", "Removing all comments and context", "Combining unrelated changes together", "B", "Small, focused PRs with clear context are easier for reviewers to understand deeply and review carefully.", "medium"),
        ("What is a constructive way to give feedback in a code review?", "Point out the mistake without explanation", "Explain the reasoning behind a suggestion and offer an alternative", "Avoid giving feedback to keep peace", "Only comment on style, never logic", "B", "Explaining the 'why' behind feedback, along with an alternative, helps the author learn and improves collaboration.", "easy"),
    ],
    "Bash Scripting": [
        ("What does the `&&` operator do between two bash commands?", "Runs both commands regardless of success", "Runs the second command only if the first succeeds", "Runs commands in parallel", "Pipes output from the first command to the second", "B", "`&&` chains commands so the second only executes if the first exits successfully (exit code 0).", "easy"),
        ("What is the purpose of a bash `for` loop like `for f in *.txt; do ... done`?", "To define a function", "To iterate over each matching file and run commands on it", "To check if a file exists", "To compare two variables", "B", "This loop iterates over each file matching `*.txt` in the current directory, running the loop body for each.", "easy"),
        ("How do you capture the output of a command into a bash variable?", "var = $(command)", "var=$(command)", "var := command", "$var = command", "B", "Bash requires no spaces around `=`, and `$(command)` performs command substitution, e.g. `var=$(command)`.", "medium"),
    ],
    "Cron & Automation": [
        ("In a crontab entry `0 2 * * * backup.sh`, when does the job run?", "Every 2 minutes", "Every day at 2:00 AM", "Every 2 hours", "Only on the 2nd of the month", "B", "The fields are minute hour day month weekday, so `0 2 * * *` means minute 0, hour 2 — daily at 2:00 AM.", "medium"),
        ("Why is automating routine operational tasks (backups, cleanups) considered a DevOps best practice?", "It removes all need for monitoring", "It reduces human error and frees engineers for higher-value work", "It's only useful for very small teams", "It eliminates the need for logging", "B", "Automation makes repetitive tasks consistent and reliable, reducing manual error and saving engineering time.", "easy"),
        ("What's a risk of scheduling automated jobs without proper monitoring or alerting?", "There is no risk if the script is well written", "Failures can go unnoticed until they cause a larger problem", "Automation always self-corrects failures", "Cron jobs cannot fail", "B", "Without monitoring, a silently failing scheduled job (e.g. a broken backup) may go undetected until data or service impact occurs.", "medium"),
    ],
    "Pipelines": [
        ("What is the typical first stage of a CI/CD pipeline?", "Deploy to production", "Build/compile the code and run automated tests", "Send a marketing email", "Delete the repository", "B", "Pipelines usually start by building the code and running tests to catch issues before anything is deployed.", "easy"),
        ("What is a 'pipeline as code' approach (e.g. a Jenkinsfile or GitHub Actions YAML)?", "Manually clicking through a UI to configure builds", "Defining the CI/CD pipeline configuration in a version-controlled file", "Writing pipeline documentation only", "A pipeline that requires no configuration", "B", "Pipeline as code stores the build/deploy steps in a file tracked in version control, making it reviewable and reproducible.", "medium"),
        ("Why is it valuable for a pipeline to fail fast on the earliest failing stage?", "It wastes more compute resources", "It gives developers quicker feedback and avoids wasting time on doomed later stages", "Fast failure means the code is always broken", "It has no practical benefit", "B", "Failing at the earliest possible stage (e.g. unit tests before deployment) gives quick feedback and saves time/resources.", "medium"),
    ],
    "Testing Automation": [
        ("What is the main difference between a unit test and an integration test?", "There is no difference", "A unit test checks a small isolated piece of code; an integration test checks how components work together", "Integration tests never use assertions", "Unit tests only run in production", "B", "Unit tests isolate a single function/module, while integration tests verify multiple components interact correctly.", "easy"),
        ("Why automate tests in a CI/CD pipeline rather than testing manually before each release?", "Manual testing is always more thorough", "Automated tests run consistently and quickly on every change, catching regressions early", "Automation removes the need for any testing", "It has no impact on release speed or quality", "B", "Automated tests execute the same checks reliably on every commit, catching regressions far earlier and faster than manual testing.", "medium"),
        ("What does 'test coverage' measure?", "How fast the test suite runs", "The proportion of code executed by the test suite", "The number of developers on a project", "How many bugs exist in production", "B", "Test coverage measures how much of the codebase is exercised when the test suite runs.", "medium"),
    ],
    "Build Tools": [
        ("What is the primary purpose of a build tool like Maven, Gradle, or Make?", "To write source code automatically", "To automate compiling, dependency management, and packaging of a project", "To manage cloud infrastructure", "To monitor production servers", "B", "Build tools automate steps like compiling code, resolving dependencies, running tests, and packaging artifacts.", "easy"),
        ("Why is dependency version pinning (e.g. exact versions in a lockfile) important in builds?", "It has no real benefit", "It ensures reproducible builds across environments and prevents unexpected breaking changes", "It makes builds slower on purpose", "It's only relevant for frontend projects", "B", "Pinned versions ensure everyone (and CI) builds with the exact same dependency versions, avoiding 'works on my machine' issues.", "medium"),
        ("What is a build artifact?", "A bug found during testing", "The packaged output of a build process, such as a compiled binary or container image", "A code review comment", "A cron job", "B", "A build artifact is the deployable output produced by the build, e.g. a JAR file, binary, or Docker image.", "easy"),
    ],
    "Kubernetes": [
        ("What is the role of the Kubernetes control plane's scheduler?", "To store secrets", "To decide which node a new pod should run on based on resource requirements", "To handle DNS resolution only", "To build container images", "B", "The scheduler assigns newly created pods to suitable nodes based on resource availability and constraints.", "medium"),
        ("What is a Kubernetes 'ConfigMap' used for?", "Storing container images", "Storing non-sensitive configuration data that pods can consume", "Encrypting secrets", "Scaling deployments automatically", "B", "ConfigMaps hold configuration data (like environment variables or config files) separately from application code.", "medium"),
        ("Why might you use a Kubernetes 'Horizontal Pod Autoscaler'?", "To manually restart failed pods", "To automatically scale the number of pod replicas based on observed metrics like CPU usage", "To reduce the cluster to a single node", "To delete unused ConfigMaps", "B", "The HPA automatically adjusts replica counts based on metrics (e.g. CPU/memory), matching capacity to demand.", "medium"),
    ],
    "Infrastructure as Code": [
        ("What is a key benefit of managing infrastructure with tools like Terraform?", "It eliminates the need for cloud providers", "Infrastructure changes become version-controlled, repeatable, and reviewable like application code", "It only works for on-premise servers", "It removes the need for testing", "B", "IaC tools let you define infrastructure declaratively in files tracked by version control, enabling review, repeatability, and automation.", "medium"),
        ("What does it mean for infrastructure provisioning to be 'idempotent'?", "It can only be run once ever", "Applying the same configuration multiple times results in the same end state without unintended side effects", "It always creates new resources on each run", "It requires manual intervention every time", "B", "Idempotent provisioning means re-applying the same config converges to the same state rather than duplicating or breaking resources.", "medium"),
        ("Why is a 'plan' or 'dry-run' step (e.g. `terraform plan`) valuable before applying infrastructure changes?", "It has no real value and can be skipped", "It shows exactly what will change before committing, reducing the risk of unintended modifications", "It automatically fixes all errors", "It replaces the need for version control", "B", "A plan/dry-run previews the exact changes that would be made, letting engineers catch mistakes before they affect real infrastructure.", "medium"),
    ],

    # --- Software Development ---
    "Data Structures & Algorithms": [
        ("What is the time complexity of binary search on a sorted array?", "O(n)", "O(log n)", "O(n log n)", "O(1)", "B", "Binary search halves the search space each step, giving O(log n) time complexity.", "easy"),
        ("Which data structure is best suited for implementing a 'undo' feature?", "Queue", "Stack", "Hash Map", "Graph", "B", "A stack naturally supports undo, since the most recent action (last pushed) is the first to be undone.", "easy"),
        ("What is the worst-case time complexity of quicksort?", "O(n log n)", "O(n)", "O(n^2)", "O(log n)", "C", "Quicksort's worst case (e.g. already-sorted input with a poor pivot choice) degrades to O(n^2).", "medium"),
    ],
    "OOP": [
        ("What does 'encapsulation' mean in object-oriented programming?", "Allowing all fields to be publicly accessible", "Bundling data and methods together while restricting direct access to internal state", "Creating multiple classes with the same name", "Removing the need for classes entirely", "B", "Encapsulation bundles an object's data with the methods operating on it, hiding internal state behind a controlled interface.", "easy"),
        ("What is polymorphism in OOP?", "Having only one class in a program", "The ability for different classes to be treated through a common interface, each responding in its own way", "Deleting unused classes automatically", "Storing multiple values in one variable", "B", "Polymorphism lets objects of different classes be used interchangeably through a shared interface, each implementing behavior differently.", "medium"),
        ("What is the difference between composition and inheritance?", "They are the same concept", "Composition builds objects from other objects ('has-a'); inheritance extends a class ('is-a')", "Inheritance is always preferred over composition", "Composition requires no classes", "B", "Inheritance models an 'is-a' relationship by extending a base class, while composition models a 'has-a' relationship by including other objects.", "medium"),
    ],
    "Problem Solving": [
        ("When approaching an unfamiliar coding problem, what is generally the best first step?", "Start coding immediately without a plan", "Clarify the requirements and think through examples/edge cases before coding", "Skip to looking at the solution", "Assume the simplest possible interpretation without checking", "B", "Understanding requirements and edge cases before coding avoids wasted effort solving the wrong problem.", "easy"),
        ("What is the benefit of breaking a large problem into smaller subproblems?", "It always makes the code slower", "It makes the problem easier to reason about, test, and solve incrementally", "It removes the need for testing", "It only works for math problems", "B", "Decomposing a problem into smaller, manageable pieces makes each part easier to design, implement, and verify.", "easy"),
        ("What is a 'brute-force' approach to solving a problem?", "The most optimized possible solution", "Trying all possible solutions/combinations without optimization", "A solution that uses no loops", "A solution requiring a database", "B", "Brute-force solves a problem by exhaustively trying possibilities, often useful as a correct-but-slow starting point.", "easy"),
    ],
    "HTML/CSS/JS": [
        ("What does the CSS `box-sizing: border-box` property change?", "It removes borders entirely", "Width/height calculations include padding and border, not just content", "It disables margins", "It converts the element to flex layout", "B", "With border-box, padding and border are included within the specified width/height, rather than added on top.", "medium"),
        ("What is the difference between `let` and `var` in JavaScript?", "There is no difference", "`let` is block-scoped while `var` is function-scoped", "`var` cannot be reassigned", "`let` only works in loops", "B", "`let` declarations are scoped to the nearest enclosing block, while `var` is scoped to the enclosing function (or global scope).", "medium"),
        ("What does semantic HTML (e.g. using `<nav>`, `<article>`) improve?", "Only visual styling", "Accessibility and machine-readability of page structure (e.g. for screen readers, SEO)", "JavaScript execution speed", "CSS specificity", "B", "Semantic tags describe the meaning/role of content, helping assistive technologies and search engines understand page structure.", "medium"),
    ],
    "REST APIs": [
        ("Which HTTP method is typically used to update an existing resource?", "GET", "PUT", "DELETE", "OPTIONS", "B", "PUT (or PATCH for partial updates) is conventionally used to update an existing resource.", "easy"),
        ("What does a 404 HTTP status code indicate?", "Server error", "The requested resource was not found", "Success", "Unauthorized access", "B", "A 404 means the server couldn't find a resource matching the requested URL.", "easy"),
        ("What does it mean for a REST API to be 'stateless'?", "The server stores no data ever", "Each request contains all the information needed; the server doesn't rely on stored client session state between requests", "The API cannot use authentication", "Responses are always identical", "B", "Statelessness means each request is self-contained — the server doesn't need to remember previous requests from that client.", "medium"),
    ],
    "React": [
        ("What is the purpose of React's `useState` hook?", "To fetch data from an API", "To add local state to a functional component", "To define CSS styles", "To route between pages", "B", "`useState` lets a functional component hold and update its own local state across renders.", "easy"),
        ("What is a 'key' prop used for when rendering a list in React?", "Styling list items", "Helping React efficiently identify which items changed, were added, or removed", "Encrypting list data", "Setting the list's initial value", "B", "Keys give React a stable identity for each list item, enabling efficient re-rendering/diffing.", "medium"),
        ("What does `useEffect` allow a component to do?", "Define reusable CSS classes", "Perform side effects (like data fetching) in response to renders or dependency changes", "Create new React components dynamically", "Replace the need for props", "B", "`useEffect` runs side-effect code (e.g. API calls, subscriptions) after render, optionally re-running when dependencies change.", "medium"),
    ],
    "Backend Framework": [
        ("What is 'middleware' in a backend web framework?", "A database table", "Code that runs between receiving a request and producing a response, e.g. for auth or logging", "A frontend styling library", "A type of HTTP status code", "B", "Middleware intercepts requests/responses to perform cross-cutting tasks like authentication, logging, or validation.", "medium"),
        ("Why use an ORM (Object-Relational Mapper) in a backend application?", "It removes the need for a database", "It lets you interact with the database using objects/code instead of writing raw SQL by hand", "It only works with NoSQL databases", "It automatically scales the server", "B", "An ORM maps database rows/tables to application objects, letting developers query and manipulate data via code rather than raw SQL.", "medium"),
        ("What is the purpose of routing in a backend framework?", "To style the frontend", "To map incoming request URLs/methods to the corresponding handler functions", "To manage database backups", "To compress images", "B", "Routing directs an incoming request (URL + HTTP method) to the appropriate handler that processes it.", "easy"),
    ],
    "SQL": [
        ("Which SQL clause is used to filter rows before aggregation?", "HAVING", "WHERE", "GROUP BY", "ORDER BY", "B", "WHERE filters individual rows before any grouping/aggregation happens; HAVING filters after aggregation.", "easy"),
        ("What is a primary key in a relational database?", "Any column with numeric data", "A column (or set of columns) that uniquely identifies each row in a table", "A column that must always be null", "A backup copy of the table", "B", "A primary key uniquely identifies each row and cannot contain duplicate or null values.", "easy"),
        ("What does a JOIN operation do in SQL?", "Deletes matching rows from two tables", "Combines rows from two or more tables based on a related column", "Creates a new empty table", "Encrypts table data", "B", "A JOIN combines rows from multiple tables based on a related column, like a foreign key relationship.", "medium"),
        ("Which SQL clause filters aggregated groups after a GROUP BY?", "WHERE", "HAVING", "ORDER BY", "LIMIT", "B", "HAVING filters groups after aggregation, unlike WHERE which filters rows before grouping.", "medium"),
        ("What is a foreign key used for?", "To encrypt a column", "To create a link between rows in two tables by referencing another table's primary key", "To automatically delete rows", "To rename a table", "B", "A foreign key references a primary key in another table, enforcing relational integrity between the two.", "medium"),
    ],
    "System Design Basics": [
        ("What is the purpose of caching in a system design?", "To permanently store all data", "To reduce latency and load by storing frequently accessed data closer to where it's needed", "To replace the primary database", "To encrypt data at rest", "B", "Caching speeds up repeated access to the same data by avoiding recomputation or slow round-trips to the primary data source.", "medium"),
        ("What does 'horizontal scaling' mean in system design?", "Upgrading a single server's CPU/RAM", "Adding more servers/instances to handle increased load", "Reducing the number of servers", "Rewriting the application in a faster language", "B", "Horizontal scaling adds more machines to distribute load, as opposed to vertical scaling which upgrades a single machine.", "easy"),
        ("Why might a system use a message queue between services?", "To make services tightly coupled", "To decouple producers and consumers, allowing asynchronous, resilient communication", "To store user passwords", "To replace the need for a database", "B", "Message queues let services communicate asynchronously and independently, improving resilience and decoupling.", "medium"),
    ],
    "Unit Testing": [
        ("What is the purpose of a 'mock' object in unit testing?", "To make tests run slower", "To simulate a dependency's behavior so a unit can be tested in isolation", "To permanently replace the real implementation in production", "To generate documentation", "B", "Mocks stand in for real dependencies (like a database or API), letting you test a unit's logic in isolation and control test conditions.", "medium"),
        ("What does the 'Arrange-Act-Assert' pattern describe in a unit test?", "A database migration strategy", "A structure for organizing a test: set up data, perform the action, then check the result", "A deployment pipeline stage", "A type of code review", "B", "Arrange-Act-Assert structures a test into setting up preconditions, performing the action under test, then verifying the outcome.", "easy"),
        ("Why should unit tests generally avoid depending on external services like a live database or network call?", "External services are always faster", "It keeps tests fast, reliable, and independent of external state/availability", "Unit tests are not allowed to use assertions otherwise", "It has no real benefit", "B", "Avoiding external dependencies keeps unit tests fast, deterministic, and unaffected by network/service issues.", "medium"),
    ],
    "Debugging": [
        ("What is the first step typically recommended when debugging an unexpected error?", "Immediately rewrite the entire function", "Reliably reproduce the issue", "Ignore it if it seems minor", "Restart the computer", "B", "Being able to consistently reproduce an issue is usually the foundation for diagnosing and fixing it.", "easy"),
        ("What is the benefit of using a debugger with breakpoints over scattering print statements?", "Debuggers are always slower", "You can pause execution and inspect the exact program state at any point without modifying code", "Print statements are more accurate", "There's no real difference", "B", "A debugger lets you pause at a specific line and inspect variables/call stack directly, without needing to add/remove print statements.", "medium"),
        ("What does 'binary search debugging' (bisecting) mean, e.g. with `git bisect`?", "Searching an array for a bug", "Narrowing down the source of a regression by testing midpoints between a known-good and known-bad state", "Rewriting code using binary numbers", "A type of unit test", "B", "Bisecting repeatedly halves the range between a known-good and known-bad commit/state to quickly isolate what introduced a bug.", "medium"),
    ],

    # --- Data Science ---
    "Pandas": [
        ("What does `df.dropna()` do by default?", "Fills missing values with 0", "Removes rows containing any missing (NaN) values", "Deletes all columns", "Sorts the DataFrame", "B", "By default, `dropna()` removes any row that contains at least one NaN value.", "easy"),
        ("How would you select all rows where a column 'age' is greater than 30?", "df.age > 30", "df[df['age'] > 30]", "df.select(age > 30)", "df.filter('age > 30')", "B", "Boolean indexing with `df[df['age'] > 30]` returns only the rows satisfying the condition.", "medium"),
        ("What does `df.merge(df2, on='id')` do?", "Deletes df2", "Joins df and df2 on the shared 'id' column, similar to a SQL join", "Appends df2's rows to df without matching", "Sorts df by 'id'", "B", "`merge` performs a database-style join between two DataFrames based on the specified key column.", "medium"),
    ],
    "Descriptive Statistics": [
        ("What is the difference between mean and median?", "They are always equal", "Mean is the average of all values; median is the middle value when sorted", "Median is always larger than mean", "Mean only applies to categorical data", "B", "Mean sums all values and divides by count; median is the middle value, which is more robust to outliers.", "easy"),
        ("Why might median be preferred over mean for describing income data?", "Median is always easier to calculate", "Income data often has outliers/skew, and median is less affected by extreme values", "Mean cannot be computed for income", "There's no meaningful difference", "B", "Highly skewed data (like income, with a few very high earners) can distort the mean, while median stays robust to outliers.", "medium"),
        ("What does 'variance' quantify?", "The most common value in a dataset", "The average squared deviation of values from the mean", "The total number of data points", "The range between min and max only", "B", "Variance measures how much values deviate from the mean, computed as the average of squared deviations.", "medium"),
    ],
    "Probability": [
        ("What is the probability of rolling a 4 on a fair six-sided die?", "1/2", "1/6", "1/4", "1/3", "B", "A fair six-sided die has 6 equally likely outcomes, so P(rolling a 4) = 1/6.", "easy"),
        ("What is a 'conditional probability' P(A|B)?", "The probability of A and B both never happening", "The probability of A occurring given that B has already occurred", "The probability of A happening before B", "Always equal to P(A) * P(B)", "B", "Conditional probability P(A|B) is the probability of A occurring given that B is known to have occurred.", "medium"),
        ("What does the law of large numbers describe?", "Small samples are always accurate", "As sample size increases, the sample average converges to the true population mean", "Probability decreases as sample size grows", "It only applies to normal distributions", "B", "The law of large numbers states that as you collect more samples, the sample mean gets closer to the true expected value.", "medium"),
    ],
    "Hypothesis Testing": [
        ("What does the null hypothesis typically represent?", "The effect or difference the researcher hopes to find", "The default assumption of no effect or no difference", "A hypothesis that is always proven true", "A biased sampling method", "B", "The null hypothesis is the default 'no effect/no difference' assumption that a statistical test tries to find evidence against.", "medium"),
        ("If a p-value is below the chosen significance level (e.g. 0.05), what do you typically conclude?", "The null hypothesis is definitely true", "There is statistically significant evidence to reject the null hypothesis", "The sample size was too small", "The test was performed incorrectly", "B", "A p-value below the significance threshold indicates the observed result would be unlikely under the null hypothesis, so it's rejected.", "medium"),
        ("What is a Type I error in hypothesis testing?", "Failing to reject a false null hypothesis", "Incorrectly rejecting a true null hypothesis (a false positive)", "Using the wrong sample size", "Choosing the wrong statistical test entirely", "B", "A Type I error occurs when you reject the null hypothesis even though it was actually true — a false positive.", "hard"),
    ],
    "Exploratory Data Analysis": [
        ("What is a primary goal of exploratory data analysis (EDA)?", "To finalize the model architecture", "To understand the data's structure, patterns, and potential issues before modeling", "To deploy the model to production", "To write unit tests", "B", "EDA helps you understand distributions, relationships, and data quality issues before committing to a modeling approach.", "easy"),
        ("Why check for outliers during EDA?", "Outliers should always be deleted immediately", "Outliers can indicate data errors or meaningful rare events, and can skew statistics/models if not handled thoughtfully", "Outliers never affect analysis", "It's only relevant for image data", "B", "Outliers can be genuine signals or data errors, and can distort summary statistics or model training if ignored.", "medium"),
        ("What does a correlation matrix help identify during EDA?", "The exact causal relationships between variables", "Which pairs of variables tend to move together (linearly)", "The number of missing values", "The file format of the dataset", "B", "A correlation matrix shows the strength and direction of linear relationships between pairs of variables (not causation).", "medium"),
    ],
    "Matplotlib & Seaborn": [
        ("Which chart type is generally best for showing the distribution of a single numeric variable?", "Scatter plot", "Histogram", "Bar chart of categories", "Pie chart", "B", "A histogram bins numeric values and shows their frequency distribution.", "easy"),
        ("What is a box plot particularly useful for visualizing?", "Exact individual data values only", "The median, quartiles, and potential outliers of a distribution", "Time-series trends", "Categorical proportions", "B", "A box plot summarizes a distribution's median, interquartile range, and flags points that may be outliers.", "medium"),
        ("Why might you use a scatter plot with a regression line (e.g. seaborn's `regplot`)?", "To show a single category's count", "To visualize the relationship between two continuous variables and a fitted trend", "To display missing data patterns", "To show only categorical data", "B", "A scatter plot with a regression line shows both the raw relationship between two variables and the fitted linear trend.", "medium"),
    ],
    "Storytelling with Data": [
        ("What is a key principle of effective data storytelling?", "Include as many charts as possible on one slide", "Focus each visualization on a single clear message relevant to the audience", "Always use 3D charts for impact", "Avoid using titles or labels", "B", "Effective data storytelling centers each visual around one clear takeaway tailored to what the audience needs to know.", "easy"),
        ("Why is choosing the right chart type important when presenting findings to stakeholders?", "Chart choice doesn't affect understanding", "The wrong chart type can obscure or misrepresent the actual pattern in the data", "All chart types convey the same information equally well", "It only matters for printed reports", "B", "An inappropriate chart type can hide the real pattern or mislead the audience, even if the underlying data is correct.", "medium"),
        ("What is the risk of a misleading y-axis (e.g. not starting at zero) in a bar chart?", "There is no risk, it's just a style choice", "It can visually exaggerate differences between values, misleading the viewer", "It always makes the chart more accurate", "It only affects line charts", "B", "A truncated y-axis on a bar chart can make small differences look dramatically larger than they really are.", "medium"),
    ],
    "Regression & Classification": [
        ("What does linear regression predict?", "A discrete class label", "A continuous numeric output based on a linear combination of features", "Only binary outcomes", "Cluster assignments", "B", "Linear regression models a continuous target as a linear combination of input features.", "easy"),
        ("What does logistic regression output, despite its name suggesting regression?", "A continuous unbounded value", "A probability used for binary (or multi-class) classification", "Cluster centroids", "Only integer counts", "B", "Despite the name, logistic regression is used for classification — it outputs a probability (via the sigmoid function) for class membership.", "medium"),
        ("Why might you choose a decision tree over linear regression for a dataset with complex non-linear relationships?", "Decision trees can never model non-linear patterns", "Decision trees can naturally capture non-linear splits without requiring manual feature transformation", "Linear regression is always more accurate on non-linear data", "There's no difference between them", "B", "Decision trees split the feature space into regions, letting them capture non-linear relationships that linear regression can't represent directly.", "medium"),
    ],
}


# ============================================================
# MOCK INTERVIEW — QUESTION BANK
#
# Keyed by CareerTrack name. Each entry: (category, question_text,
# key_points, model_answer_notes). key_points are the deterministic scoring
# basis (see interview_engine.score_answer) — phrases/concepts a strong
# answer should mention, checked as case-insensitive substrings.
# ============================================================
INTERVIEW_QUESTIONS_SEED = {
    "Cybersecurity": [
        (
            "technical",
            "What is the difference between IDS and IPS?",
            ["detect", "prevent", "inline", "monitor"],
            "A strong answer distinguishes that an IDS monitors and alerts (detective) while an IPS sits inline and can actively block traffic (preventive).",
        ),
        (
            "technical",
            "Walk me through how you would triage a SIEM alert for suspicious login activity.",
            ["source ip", "correlate", "timeline", "false positive", "escalate"],
            "Strong answers mention checking the source IP/geolocation, correlating with other logs, building a timeline, ruling out false positives, and escalation criteria.",
        ),
        (
            "technical",
            "Explain the CIA triad and give an example of an attack that violates each part.",
            ["confidentiality", "integrity", "availability"],
            "Should name all three and map at least one real example per property (e.g. data breach = confidentiality, tampering = integrity, DDoS = availability).",
        ),
        (
            "technical",
            "What steps would you take immediately after confirming a ransomware infection on a workstation?",
            ["isolate", "contain", "preserve evidence", "notify"],
            "Strong answers lead with containment/isolation before anything else, then preserving evidence and notifying the incident response team.",
        ),
        (
            "behavioral",
            "Tell me about a time you had to learn a new security tool or concept quickly. How did you approach it?",
            ["documentation", "practice", "hands-on", "asked for help"],
            "Look for a concrete example, a clear learning approach, and what the outcome was.",
        ),
        (
            "behavioral",
            "Describe a situation where you found a problem that wasn't part of your assigned task. What did you do?",
            ["reported", "took initiative", "followed up"],
            "Strong answers show initiative and follow-through, not just noticing the issue.",
        ),
        (
            "technical",
            "How would you explain what a firewall does to someone with no technical background?",
            ["filter", "traffic", "rules", "block"],
            "Clarity matters here — the answer should avoid jargon while still being accurate about filtering traffic based on rules.",
        ),
        (
            "behavioral",
            "How do you stay updated on new vulnerabilities and security threats?",
            ["cve", "blog", "twitter", "newsletter", "community"],
            "Look for genuine ongoing habits (specific sources), not a vague 'I read the news' answer.",
        ),
    ],
    "AI/ML": [
        (
            "technical",
            "What is the difference between supervised and unsupervised learning?",
            ["labeled", "unlabeled", "predict", "patterns"],
            "Strong answers explain that supervised learning trains on labeled data to predict an output, while unsupervised learning finds patterns/structure in unlabeled data.",
        ),
        (
            "technical",
            "Explain overfitting and name two ways to reduce it.",
            ["training data", "generalize", "regularization", "cross-validation", "more data"],
            "Look for a clear definition (model memorizes training data and fails to generalize) plus concrete mitigations like regularization, cross-validation, or more data.",
        ),
        (
            "technical",
            "What is the bias-variance tradeoff?",
            ["bias", "variance", "underfit", "overfit"],
            "Strong answers connect high bias to underfitting and high variance to overfitting, and note the goal is balancing both.",
        ),
        (
            "technical",
            "How would you evaluate a classification model beyond accuracy?",
            ["precision", "recall", "f1", "confusion matrix", "roc"],
            "Look for precision/recall/F1, confusion matrix, or ROC-AUC, especially reasoning about class imbalance.",
        ),
        (
            "behavioral",
            "Tell me about a machine learning project you worked on. What was the biggest challenge?",
            ["data cleaning", "feature engineering", "debugging", "results"],
            "Look for a concrete project with a specific technical challenge and how it was resolved.",
        ),
        (
            "behavioral",
            "Describe a time your model didn't perform as expected. What did you do?",
            ["diagnosed", "investigated", "iterated", "root cause"],
            "Strong answers show a systematic debugging process rather than guesswork.",
        ),
    ],
    "Cloud Computing": [
        (
            "technical",
            "What is the principle of least privilege and why does it matter in cloud IAM?",
            ["minimum", "permissions", "blast radius", "access"],
            "Strong answers explain granting only the access needed for a task, reducing the impact if credentials are compromised.",
        ),
        (
            "technical",
            "Explain the difference between horizontal and vertical scaling in the cloud.",
            ["add servers", "add resources", "instances", "capacity"],
            "Look for horizontal scaling meaning adding more instances versus vertical scaling meaning increasing the resources of an existing instance.",
        ),
        (
            "technical",
            "What is the purpose of a load balancer?",
            ["distribute", "traffic", "availability", "servers"],
            "Should mention distributing incoming traffic across multiple servers/instances to improve availability and performance.",
        ),
        (
            "technical",
            "How would you secure data at rest and in transit in a cloud environment?",
            ["encryption", "tls", "https", "kms"],
            "Look for encryption at rest (e.g. KMS-managed keys) and encryption in transit (TLS/HTTPS).",
        ),
        (
            "behavioral",
            "Describe a time you had to troubleshoot a production cloud outage. What was your approach?",
            ["logs", "monitoring", "root cause", "rollback"],
            "Look for a structured approach: checking logs/monitoring, isolating the root cause, and a mitigation or rollback step.",
        ),
        (
            "behavioral",
            "Tell me about a time you optimized cloud costs. What did you change?",
            ["right-sizing", "unused resources", "reserved instances", "monitoring"],
            "Strong answers describe identifying waste (idle resources, over-provisioning) and a concrete fix.",
        ),
    ],
    "DevOps": [
        (
            "technical",
            "What is CI/CD and why is it valuable?",
            ["continuous integration", "continuous delivery", "automate", "faster"],
            "Strong answers define continuous integration (frequent automated builds/tests) and continuous delivery/deployment (automated, reliable releases).",
        ),
        (
            "technical",
            "What is Infrastructure as Code and what problem does it solve?",
            ["version control", "reproducible", "automation", "manual"],
            "Look for the idea of defining infrastructure in version-controlled, reproducible config instead of manual/ad-hoc setup.",
        ),
        (
            "technical",
            "Explain the difference between a Docker image and a Docker container.",
            ["image", "template", "container", "running instance"],
            "Should explain an image is a static, immutable template and a container is a running instance of that image.",
        ),
        (
            "technical",
            "How would you approach setting up monitoring and alerting for a production service?",
            ["metrics", "logs", "alerts", "thresholds"],
            "Look for a plan covering metrics/logs collection, dashboards, and threshold-based alerting tied to actionable incidents.",
        ),
        (
            "behavioral",
            "Tell me about a time a deployment went wrong. What did you do and what did you learn?",
            ["rollback", "root cause", "postmortem", "prevent"],
            "Strong answers show calm incident handling (rollback/mitigation), a root-cause investigation, and a concrete process change afterward.",
        ),
        (
            "behavioral",
            "Describe how you've automated a manual, repetitive task in a previous project or coursework.",
            ["script", "pipeline", "time saved", "reliability"],
            "Look for a specific example of automation and the measurable benefit (time saved, fewer errors).",
        ),
    ],
    "Software Development": [
        (
            "technical",
            "What is the difference between an abstract class and an interface?",
            ["implementation", "contract", "inheritance", "multiple"],
            "Strong answers note an abstract class can provide partial implementation while an interface defines a contract with no implementation, and languages differ on multiple inheritance rules.",
        ),
        (
            "technical",
            "How would you design a REST API for a simple to-do list application?",
            ["endpoints", "http methods", "resources", "status codes"],
            "Look for resource-based endpoints (e.g. /todos), correct HTTP verbs (GET/POST/PUT/DELETE), and appropriate status codes.",
        ),
        (
            "technical",
            "What is the time complexity of searching in a balanced binary search tree, and why?",
            ["log n", "height", "balanced"],
            "Should state O(log n) and explain it follows from the tree's height being logarithmic in a balanced tree.",
        ),
        (
            "technical",
            "Explain the difference between SQL and NoSQL databases and when you'd choose each.",
            ["schema", "relational", "scale", "flexible"],
            "Look for structured/relational with fixed schema (SQL) versus flexible schema and horizontal scale (NoSQL), tied to concrete use cases.",
        ),
        (
            "behavioral",
            "Tell me about a bug that was especially hard to track down. How did you find it?",
            ["reproduced", "isolated", "debugger", "logs"],
            "Look for a systematic debugging process: reproducing the issue, narrowing scope, and using tools like logs or a debugger.",
        ),
        (
            "behavioral",
            "Describe a time you disagreed with a teammate about a technical approach. How was it resolved?",
            ["discussed", "trade-offs", "compromise", "data"],
            "Strong answers show respectful technical discussion focused on trade-offs/evidence rather than personal disagreement.",
        ),
    ],
    "Data Science": [
        (
            "technical",
            "Walk through the typical steps of a data science project from raw data to a final model.",
            ["cleaning", "exploration", "feature engineering", "modeling", "evaluation"],
            "Strong answers cover data cleaning, exploratory analysis, feature engineering, modeling, and evaluation in a logical order.",
        ),
        (
            "technical",
            "How do you handle missing data in a dataset?",
            ["imputation", "drop", "mean", "context"],
            "Look for context-aware handling: dropping when appropriate, imputing (mean/median/model-based), and understanding why data is missing.",
        ),
        (
            "technical",
            "Explain the difference between correlation and causation, with an example.",
            ["correlation", "causation", "confounding", "example"],
            "Should clearly distinguish that correlation doesn't imply causation and give a concrete example involving a confounding variable.",
        ),
        (
            "technical",
            "What is p-value and how do you interpret it in hypothesis testing?",
            ["probability", "null hypothesis", "significance", "threshold"],
            "Strong answers explain the p-value as the probability of observing the data (or more extreme) under the null hypothesis, compared against a significance threshold.",
        ),
        (
            "behavioral",
            "Tell me about a time your data analysis led to a decision or recommendation. What was the impact?",
            ["insight", "recommendation", "stakeholder", "outcome"],
            "Look for a concrete analysis, a clear recommendation derived from it, and a communicated outcome or impact.",
        ),
        (
            "behavioral",
            "Describe a time you had to explain a technical finding to a non-technical audience.",
            ["simplified", "visualization", "clarity", "understood"],
            "Strong answers show simplifying without losing accuracy, often using visualization or analogy.",
        ),
    ],
}


def _seed_interview_questions(db: Session, tracks_by_name: dict) -> None:
    """Idempotent: skips a track that already has interview questions."""
    for track_name, questions in INTERVIEW_QUESTIONS_SEED.items():
        track = tracks_by_name.get(track_name)
        if not track:
            continue
        if db.query(InterviewQuestion).filter(InterviewQuestion.track_id == track.id).count() > 0:
            continue
        for category, question_text, key_points, notes in questions:
            db.add(
                InterviewQuestion(
                    track_id=track.id,
                    category=InterviewCategory(category),
                    question_text=question_text,
                    key_points=key_points,
                    model_answer_notes=notes,
                )
            )
    db.commit()


def _seed_quiz_questions(db: Session, tracks_by_name: dict) -> None:
    """Idempotent: skips any leaf node that already has questions.

    The same leaf name (e.g. "CLI", "Docker", "Model Evaluation") can exist
    on more than one track's skill tree, each as its own distinct SkillNode
    row. Question retrieval (challenge_engine._pick_questions) filters
    strictly by node_id, so every track-specific node needs its own seeded
    questions — seeding only the first node found by name left other
    tracks' nodes (e.g. DevOps's "CLI"/"Docker") with zero questions and
    broke the 15-minute challenge for those tracks. Seed every matching
    node, not just the first.
    """
    all_nodes = db.query(SkillNode).filter(SkillNode.parent_id.isnot(None), SkillNode.is_role == False).all()  # noqa: E712
    nodes_by_name = {}
    for n in all_nodes:
        nodes_by_name.setdefault(n.name, []).append(n)

    for leaf_name, questions in QUIZ_QUESTIONS_SEED.items():
        for node in nodes_by_name.get(leaf_name, []):
            if db.query(QuizQuestion).filter(QuizQuestion.node_id == node.id).count() > 0:
                continue
            for q_text, opt_a, opt_b, opt_c, opt_d, correct, explanation, difficulty in questions:
                db.add(
                    QuizQuestion(
                        node_id=node.id,
                        question_text=q_text,
                        option_a=opt_a,
                        option_b=opt_b,
                        option_c=opt_c,
                        option_d=opt_d,
                        correct_option=correct,
                        explanation=explanation,
                        difficulty=difficulty,
                    )
                )
    db.commit()


def _seed_skill_tree(db: Session, track: CareerTrack, tree_spec: list) -> None:
    """Idempotent: does nothing if this track already has skill nodes."""
    if db.query(SkillNode).filter(SkillNode.track_id == track.id).count() > 0:
        return

    order = 0
    for cat_spec in tree_spec:
        order += 1
        category = SkillNode(
            track_id=track.id,
            parent_id=None,
            slug=slugify(cat_spec["category"]),
            name=cat_spec["category"],
            category=cat_spec["category"],
            required_level=cat_spec.get("required", 70),
            order_index=order,
            is_role=False,
        )
        db.add(category)
        db.commit()
        db.refresh(category)

        for leaf_name, leaf_required in cat_spec.get("leaves", []):
            order += 1
            db.add(
                SkillNode(
                    track_id=track.id,
                    parent_id=category.id,
                    slug=slugify(leaf_name),
                    name=leaf_name,
                    category=cat_spec["category"],
                    required_level=leaf_required,
                    order_index=order,
                    is_role=False,
                )
            )

        for role_name in cat_spec.get("roles", []):
            order += 1
            db.add(
                SkillNode(
                    track_id=track.id,
                    parent_id=category.id,
                    slug=slugify(role_name),
                    name=role_name,
                    category=cat_spec["category"],
                    required_level=100,
                    order_index=order,
                    is_role=True,
                )
            )

        db.commit()


# ============================================================
# MAIN SEED FUNCTION
# ============================================================

def run_seed(db: Session) -> None:

    # --------------------------------------------------------
    # ADMIN
    # --------------------------------------------------------

    admin = db.query(User).filter(
        User.email == "admin@csvtu.demo"
    ).first()

    if not admin:
        admin = User(
            email="admin@csvtu.demo",
            hashed_password=hash_password("Admin@123"),
            full_name="CSVTU Admin",
            role=UserRole.admin,
            branch="ADMIN",
        )

        db.add(admin)
        db.commit()
        db.refresh(admin)

    # --------------------------------------------------------
    # FACULTY
    # One faculty member per branch
    # --------------------------------------------------------

    faculty_data = {
        "CSE": ("cse.faculty@csvtu.demo", "Dr. Anita Sharma"),
        "IT": ("it.faculty@csvtu.demo", "Dr. Rahul Verma"),
        "ECE": ("ece.faculty@csvtu.demo", "Dr. Priya Singh"),
        "EEE": ("eee.faculty@csvtu.demo", "Dr. Amit Patel"),
        "ME": ("me.faculty@csvtu.demo", "Dr. Suresh Kumar"),
        "CE": ("ce.faculty@csvtu.demo", "Dr. Neha Gupta"),
    }

    faculty_by_branch = {}

    for branch, (email, name) in faculty_data.items():

        faculty = db.query(User).filter(
            User.email == email
        ).first()

        if not faculty:
            faculty = User(
                email=email,
                hashed_password=hash_password("Faculty@123"),
                full_name=name,
                role=UserRole.faculty,
                branch=branch,
            )

            db.add(faculty)
            db.commit()
            db.refresh(faculty)

        faculty_by_branch[branch] = faculty

    # --------------------------------------------------------
    # STUDENTS
    # 2 students per branch
    # --------------------------------------------------------

    students_by_branch = {}

    student_names = {
        "CSE": [
            ("cse.student1@csvtu.demo", "aditya Verma"),
            ("cse.student2@csvtu.demo", "Preeti Tiwari"),
        ],
        "IT": [
            ("it.student1@csvtu.demo", "Arjun Sharma"),
            ("it.student2@csvtu.demo", "Sneha Singh"),
        ],
        "ECE": [
            ("ece.student1@csvtu.demo", "Aakanksha Singh"),
            ("ece.student2@csvtu.demo", "Anjan Kumar"),
        ],
        "EEE": [
            ("eee.student1@csvtu.demo", "Vivek Agrawal"),
            ("eee.student2@csvtu.demo", "Kavya Mishra"),
        ],
        "ME": [
            ("me.student1@csvtu.demo", "Rohan Yadav"),
            ("me.student2@csvtu.demo", "Nisha Verma"),
        ],
        "CE": [
            ("ce.student1@csvtu.demo", "Aman mehta"),
            ("ce.student2@csvtu.demo", "Pooja Sharma"),
        ],
    }

    for branch, student_list in student_names.items():

        students_by_branch[branch] = []

        for index, (email, name) in enumerate(student_list, start=1):

            student = db.query(User).filter(
                User.email == email
            ).first()

            if not student:
                student = User(
                    email=email,
                    hashed_password=hash_password("Student@123"),
                    full_name=name,
                    role=UserRole.student,
                    branch=branch,
                )

                db.add(student)
                db.commit()
                db.refresh(student)

            students_by_branch[branch].append(student)

            # ----------------------------------------------
            # Student profile
            # ----------------------------------------------

            profile = db.query(StudentProfile).filter(
                StudentProfile.user_id == student.id
            ).first()

            if not profile:
                profile = StudentProfile(
                    user_id=student.id,
                    enrollment_no=f"CSVTU2023{branch}{index:03d}",
                    branch=branch,
                    semester=5,

                    # Deterministic demo phone number
                    phone=f"987650{index:04d}",

                    skills=["Python", "Git"],
                    bio=f"Semester 5 {BRANCHES[branch]} student.",
                )

                db.add(profile)

        db.commit()

    # --------------------------------------------------------
    # SUBJECTS
    # --------------------------------------------------------

    subjects_by_branch = {}

    for branch, subject_list in SUBJECT_DATA.items():

        subjects_by_branch[branch] = []

        for subject_info in subject_list:

            subject = db.query(Subject).filter(
                Subject.code == subject_info["code"]
            ).first()

            if not subject:

                syllabus_topics = [
                    {
                        "topic": topic,
                        "unit": unit,
                        "pyq_frequency": frequency,
                    }
                    for topic, unit, frequency in subject_info["topics"]
                ]

                subject = Subject(
                    code=subject_info["code"],
                    name=subject_info["name"],
                    branch=branch,
                    semester=5,
                    credits=subject_info["credits"],
                    syllabus_topics=syllabus_topics,
                )

                db.add(subject)
                db.commit()
                db.refresh(subject)

            subjects_by_branch[branch].append(subject)

    # --------------------------------------------------------
    # ENROLLMENTS
    # --------------------------------------------------------

    for branch, students in students_by_branch.items():

        subjects = subjects_by_branch[branch]

        for student in students:

            for subject in subjects:

                existing = db.query(Enrollment).filter(
                    Enrollment.student_id == student.id,
                    Enrollment.subject_id == subject.id,
                    Enrollment.semester == 5,
                ).first()

                if not existing:

                    db.add(
                        Enrollment(
                            student_id=student.id,
                            subject_id=subject.id,
                            semester=5,
                        )
                    )

    db.commit()

    # --------------------------------------------------------
    # ATTENDANCE
    # --------------------------------------------------------

    today = date.today()

    for branch, students in students_by_branch.items():

        faculty = faculty_by_branch[branch]
        subjects = subjects_by_branch[branch]

        for student in students:

            # Don't create attendance twice
            existing_attendance = db.query(AttendanceRecord).filter(
                AttendanceRecord.student_id == student.id
            ).first()

            if existing_attendance:
                continue

            day = today - timedelta(days=45)
            day_counter = 0

            while day <= today:

                if day.weekday() < 5:

                    for subject in subjects:

                        # Different attendance levels
                        miss_chance = (
                            5 if day_counter % 5 == 0
                            else 8
                        )

                        status = (
                            AttendanceStatus.absent
                            if day_counter % miss_chance == 0
                            else AttendanceStatus.present
                        )

                        db.add(
                            AttendanceRecord(
                                student_id=student.id,
                                subject_id=subject.id,
                                date=day,
                                status=status,
                                marked_by=faculty.id,
                            )
                        )

                    day_counter += 1

                day += timedelta(days=1)

            db.commit()

    # --------------------------------------------------------
    # MARKS
    # --------------------------------------------------------

    for branch, students in students_by_branch.items():

        subjects = subjects_by_branch[branch]

        for student in students:

            existing_mark = db.query(Mark).filter(
                Mark.student_id == student.id
            ).first()

            if existing_mark:
                continue

            for index, subject in enumerate(subjects):

                # Generate deterministic demo scores between 65 and 89.
                # Do NOT use student.id because it is a string UUID.
                score = 65 + ((index * 7) % 25)

                db.add(
                    Mark(
                        student_id=student.id,
                        subject_id=subject.id,
                        exam_type=ExamType.midterm,
                        score=score,
                        max_score=100,
                    )
                )

            db.commit()

    # ========================================================
    # NOTICES
    # ========================================================

    if db.query(Notice).count() == 0:

        db.add_all(
            [
                Notice(
                    title="Mid-Semester Exam Datesheet Released",
                    description=(
                        "Mid-sem exams for all branches begin from next Monday. "
                        "Check the portal for your slot."
                    ),
                    category=NoticeCategory.exam,
                    source=NoticeSource.website,
                    branch_tags=[],
                    semester_tags=[],
                    created_by=admin.id,
                ),

                Notice(
                    title="Semester Fee Payment Deadline Extended",
                    description=(
                        "Fee payment deadline extended to the 28th "
                        "due to gateway maintenance."
                    ),
                    category=NoticeCategory.fee,
                    source=NoticeSource.website,
                    created_by=admin.id,
                ),

                Notice(
                    title="4th Semester Results Declared",
                    description=(
                        "Results for 4th semester B.Tech are now "
                        "available on the student portal."
                    ),
                    category=NoticeCategory.result,
                    source=NoticeSource.drive,
                    created_by=admin.id,
                ),

                Notice(
                    title="Holiday Circular — Founders Day",
                    description=(
                        "The institute will remain closed on account "
                        "of Founders Day."
                    ),
                    category=NoticeCategory.circular,
                    source=NoticeSource.website,
                    created_by=admin.id,
                ),
            ]
        )

        db.commit()

    # ========================================================
    # CAREER TRACKS  (6 tracks, matching the persistent career switcher:
    # Cybersecurity / AI/ML / Cloud Computing / DevOps /
    # Software Development / Data Science — no track is left without a
    # roadmap or a skill tree, so switching never dead-ends.)
    # ========================================================

    tracks_by_name = {}

    if db.query(CareerTrack).count() == 0:
        for t in CAREER_TRACK_DEFS:
            track = CareerTrack(name=t["name"], description=t["description"])
            db.add(track)
            tracks_by_name[t["name"]] = track
        db.commit()
        for track in tracks_by_name.values():
            db.refresh(track)

        aiml_track = tracks_by_name["AI/ML"]
        cyber_track = tracks_by_name["Cybersecurity"]
        cloud_track = tracks_by_name["Cloud Computing"]
        devops_track = tracks_by_name["DevOps"]
        swe_track = tracks_by_name["Software Development"]
        ds_track = tracks_by_name["Data Science"]

        db.add_all(
            [
                # --- AI/ML ---
                CareerMilestone(track_id=aiml_track.id, semester=3, title="Python & Data Structures Foundations", required_skills=["Python", "Data Structures"]),
                CareerMilestone(track_id=aiml_track.id, semester=4, title="Statistics & SQL for ML", required_skills=["SQL", "Statistics", "Pandas"]),
                CareerMilestone(track_id=aiml_track.id, semester=5, title="Core ML Algorithms", required_skills=["Scikit-learn", "Python", "SQL"]),
                CareerMilestone(track_id=aiml_track.id, semester=6, title="Deep Learning & Deployment", required_skills=["PyTorch", "Docker", "Python"]),

                # --- Cybersecurity ---
                CareerMilestone(track_id=cyber_track.id, semester=3, title="Networking & Linux Foundations", required_skills=["Networking", "Linux"]),
                CareerMilestone(track_id=cyber_track.id, semester=4, title="Security Fundamentals", required_skills=["Security Fundamentals", "Python"]),
                CareerMilestone(track_id=cyber_track.id, semester=5, title="SOC Tooling", required_skills=["SIEM", "Log Analysis"]),
                CareerMilestone(track_id=cyber_track.id, semester=6, title="Incident Response & Advanced Topics", required_skills=["Incident Response", "Cloud Security"]),

                # --- Cloud Computing ---
                CareerMilestone(track_id=cloud_track.id, semester=3, title="Networking & Linux Foundations", required_skills=["Networking", "Linux"]),
                CareerMilestone(track_id=cloud_track.id, semester=4, title="Core Cloud Platform Skills", required_skills=["AWS Fundamentals", "IAM"]),
                CareerMilestone(track_id=cloud_track.id, semester=5, title="Containers", required_skills=["Docker", "Kubernetes Basics"]),
                CareerMilestone(track_id=cloud_track.id, semester=6, title="Cloud Security & Scale", required_skills=["Cloud Security Monitoring", "Cloud Storage"]),

                # --- DevOps ---
                CareerMilestone(track_id=devops_track.id, semester=3, title="Version Control & Linux", required_skills=["Git", "CLI"]),
                CareerMilestone(track_id=devops_track.id, semester=4, title="Scripting & Automation", required_skills=["Bash Scripting", "Cron & Automation"]),
                CareerMilestone(track_id=devops_track.id, semester=5, title="CI/CD Pipelines", required_skills=["Pipelines", "Testing Automation"]),
                CareerMilestone(track_id=devops_track.id, semester=6, title="Containers & Orchestration", required_skills=["Docker", "Kubernetes"]),

                # --- Software Development ---
                CareerMilestone(track_id=swe_track.id, semester=3, title="Programming Fundamentals", required_skills=["Data Structures & Algorithms", "OOP"]),
                CareerMilestone(track_id=swe_track.id, semester=4, title="Web Development Basics", required_skills=["HTML/CSS/JS", "REST APIs"]),
                CareerMilestone(track_id=swe_track.id, semester=5, title="Backend & Databases", required_skills=["Backend Framework", "SQL"]),
                CareerMilestone(track_id=swe_track.id, semester=6, title="Engineering Practice", required_skills=["Git", "Unit Testing"]),

                # --- Data Science ---
                CareerMilestone(track_id=ds_track.id, semester=3, title="Programming & SQL", required_skills=["Python", "SQL"]),
                CareerMilestone(track_id=ds_track.id, semester=4, title="Statistics Foundations", required_skills=["Descriptive Statistics", "Probability"]),
                CareerMilestone(track_id=ds_track.id, semester=5, title="Data Analysis & Visualization", required_skills=["Exploratory Data Analysis", "Matplotlib & Seaborn"]),
                CareerMilestone(track_id=ds_track.id, semester=6, title="Applied Machine Learning", required_skills=["Regression & Classification", "Model Evaluation"]),
            ]
        )

        db.commit()

    # Re-fetch regardless of whether tracks were just created above or
    # already existed, so the skill-tree seeding below always has them.
    if not tracks_by_name:
        tracks_by_name = {t.name: t for t in db.query(CareerTrack).all()}

    # ========================================================
    # SKILL GRAPH  (SkillNode DAG + demo proficiency)
    # ========================================================

    for track_name, tree_spec in SKILL_TREES.items():
        track = tracks_by_name.get(track_name)
        if track:
            _seed_skill_tree(db, track, tree_spec)

    # 15-Minute Challenge question bank (see QUIZ_QUESTIONS_SEED above).
    _seed_quiz_questions(db, tracks_by_name)

    # Mock Interview question bank (see INTERVIEW_QUESTIONS_SEED above).
    _seed_interview_questions(db, tracks_by_name)

    # Give the primary demo student (Preeti Tiwari) a selected career +
    # realistic proficiency data so the Skill Graph / Skill Gap / Next Best
    # Action views are meaningful out of the box. aditya Verma (the other
    # CSE demo student) is deliberately left with no career selected, to
    # exercise the "pick a career" empty state too.
    preeti = next((s for s in students_by_branch.get("CSE", []) if s.email == "cse.student2@csvtu.demo"), None)
    if preeti:
        preeti_profile = db.query(StudentProfile).filter(StudentProfile.user_id == preeti.id).first()
        cyber_track = tracks_by_name.get("Cybersecurity")
        if preeti_profile and cyber_track and not preeti_profile.career_goal_track_id:
            preeti_profile.career_goal_track_id = cyber_track.id
            db.commit()

        if cyber_track and db.query(StudentSkillProficiency).filter(StudentSkillProficiency.student_id == preeti.id).count() == 0:
            leaf_nodes = (
                db.query(SkillNode)
                .filter(SkillNode.track_id == cyber_track.id, SkillNode.is_role == False)  # noqa: E712
                .all()
            )
            leaf_by_name = {n.name: n for n in leaf_nodes if n.parent_id is not None}
            for name, pct in DEMO_CYBER_PROFICIENCY.items():
                node = leaf_by_name.get(name)
                if node:
                    db.add(StudentSkillProficiency(student_id=preeti.id, node_id=node.id, proficiency_pct=float(pct)))
            db.commit()

        # ----------------------------------------------------
        # SKILL PASSPORT — demo evidence (Preeti, Cybersecurity)
        #
        # StudentSkillProficiency above feeds the OLDER Skill Graph view;
        # Skill Passport is intentionally evidence-based (see
        # services/skill_passport_engine.py) and reads ChallengeAttempt /
        # InterviewAnswer / Resume / GithubSkillSignal directly, so it
        # needs its own seed rows to be non-empty. Deliberately spans every
        # status the engine can produce: strong (verified), developing
        # (supported), weak (needs_improvement), inferred (resume/GitHub
        # only), and missing (no evidence), plus multi-source aggregation.
        #
        # Each evidence source below is gated independently (not by one
        # global "does Preeti have ANY evidence yet" check) so the seed can
        # recover from partial state: e.g. if only the GitHub row was
        # deleted, rerunning the seed re-creates just that row without
        # touching or duplicating the challenge/interview/resume data.
        #
        # Challenge attempts reuse the REAL seeded QuizQuestion ids for
        # each node (3 per leaf — see QUIZ_QUESTIONS_SEED / MIN_QUESTIONS_
        # TO_START in challenge_engine.py) rather than inventing question
        # counts or fake ids; a real attempt on this seed data can only
        # ever be a 3-question attempt, so that's what's seeded here too.
        # Interview scores come from the real deterministic
        # interview_engine.score_answer(), not hand-picked numbers, so the
        # seeded matched_key_points/score_pct are exactly what a live
        # submission of that answer text would produce.
        # ----------------------------------------------------
        if cyber_track:
            leaf_nodes = (
                db.query(SkillNode)
                .filter(SkillNode.track_id == cyber_track.id, SkillNode.is_role == False)  # noqa: E712
                .all()
            )
            leaf_by_name = {n.name: n for n in leaf_nodes if n.parent_id is not None}

            def _add_completed_attempt(node_name: str, correct: int, days_ago: int) -> None:
                """Idempotent per node: does nothing if this node already
                has a completed attempt for Preeti, so partial reruns never
                duplicate or pile up extra attempts."""
                node = leaf_by_name.get(node_name)
                if not node:
                    return
                already = (
                    db.query(ChallengeAttempt)
                    .filter(
                        ChallengeAttempt.student_id == preeti.id,
                        ChallengeAttempt.node_id == node.id,
                        ChallengeAttempt.status == ChallengeStatus.completed,
                    )
                    .count()
                )
                if already:
                    return
                qids = [q.id for q in db.query(QuizQuestion).filter(QuizQuestion.node_id == node.id).all()]
                if not qids:
                    return  # quiz bank not seeded for this node yet — nothing valid to reference
                total = len(qids)
                correct = min(correct, total)
                when = datetime.utcnow() - timedelta(days=days_ago)
                db.add(
                    ChallengeAttempt(
                        student_id=preeti.id,
                        node_id=node.id,
                        track_id=cyber_track.id,
                        question_ids=qids,
                        status=ChallengeStatus.completed,
                        correct_count=correct,
                        xp_earned=correct * 10,
                        proficiency_before=0.0,
                        proficiency_after=round((correct / total) * 100, 1),
                        started_at=when - timedelta(minutes=12),
                        completed_at=when,
                    )
                )
                db.commit()

            # TCP/IP — strong; a second independent attempt is added further
            # below via _add_second_attempt so it has two distinct pieces of
            # challenge evidence -> "verified".
            _add_completed_attempt("TCP/IP", correct=3, days_ago=5)
            # CLI — strong, single attempt.
            _add_completed_attempt("CLI", correct=3, days_ago=10)
            # CIA Triad — medium challenge score; interview evidence added
            # below too -> ends up "supported" via two objective sources.
            _add_completed_attempt("CIA Triad", correct=1, days_ago=15)
            # Vulnerabilities — strong challenge score; interview evidence
            # added below too -> "verified" via two objective sources.
            _add_completed_attempt("Vulnerabilities", correct=3, days_ago=8)
            # Cryptography — weak challenge score alone; GitHub evidence
            # below adds a second (weaker-weighted) source but isn't
            # enough to lift a 0/3 objective score out of "needs_improvement".
            _add_completed_attempt("Cryptography", correct=0, days_ago=25)
            # Authentication — exactly one weak attempt -> demonstrates the
            # "insufficient evidence" gap bucket (evidence_count < 2).
            _add_completed_attempt("Authentication", correct=1, days_ago=60)

            def _add_second_attempt(node_name: str, correct: int, days_ago: int, min_existing: int = 1) -> None:
                """Adds a 2nd completed attempt for a node that already has
                exactly `min_existing` — used only for TCP/IP so it has two
                independent pieces of challenge evidence. Idempotent: no-ops
                once 2+ attempts already exist for the node."""
                node = leaf_by_name.get(node_name)
                if not node:
                    return
                existing = (
                    db.query(ChallengeAttempt)
                    .filter(
                        ChallengeAttempt.student_id == preeti.id,
                        ChallengeAttempt.node_id == node.id,
                        ChallengeAttempt.status == ChallengeStatus.completed,
                    )
                    .count()
                )
                if existing != min_existing:
                    return
                qids = [q.id for q in db.query(QuizQuestion).filter(QuizQuestion.node_id == node.id).all()]
                if not qids:
                    return
                total = len(qids)
                correct = min(correct, total)
                when = datetime.utcnow() - timedelta(days=days_ago)
                db.add(
                    ChallengeAttempt(
                        student_id=preeti.id,
                        node_id=node.id,
                        track_id=cyber_track.id,
                        question_ids=qids,
                        status=ChallengeStatus.completed,
                        correct_count=correct,
                        xp_earned=correct * 10,
                        proficiency_before=0.0,
                        proficiency_after=round((correct / total) * 100, 1),
                        started_at=when - timedelta(minutes=12),
                        completed_at=when,
                    )
                )
                db.commit()

            _add_second_attempt("TCP/IP", correct=2, days_ago=20)

            # --- Mock Interview evidence -------------------------------
            # Idempotent: skipped if Preeti already has a completed
            # interview attempt on this track. Reuses the real seeded
            # Cybersecurity interview questions (INTERVIEW_QUESTIONS_SEED)
            # whose text naturally mentions "CIA triad", "SIEM", and
            # "vulnerabilities" — the same word-boundary match the engine
            # uses for a live student attempt. Scores/matched_key_points
            # come from the real interview_engine.score_answer(), not
            # hand-picked numbers.
            has_interview = (
                db.query(InterviewAttempt)
                .filter(InterviewAttempt.student_id == preeti.id, InterviewAttempt.status == InterviewAttemptStatus.completed)
                .count()
                > 0
            )
            if not has_interview:
                interview_questions = list(
                    db.query(InterviewQuestion).filter(InterviewQuestion.track_id == cyber_track.id).all()
                )
                cia_q = next((q for q in interview_questions if "CIA triad" in q.question_text), None)
                siem_q = next((q for q in interview_questions if "SIEM alert" in q.question_text), None)
                vuln_q = next((q for q in interview_questions if "vulnerabilities" in q.question_text.lower()), None)
                picked = [q for q in (cia_q, siem_q, vuln_q) if q]

                if picked:
                    attempt = InterviewAttempt(
                        student_id=preeti.id,
                        track_id=cyber_track.id,
                        question_ids=[q.id for q in picked],
                        status=InterviewAttemptStatus.completed,
                        started_at=datetime.utcnow() - timedelta(days=12, minutes=20),
                        completed_at=datetime.utcnow() - timedelta(days=12),
                    )
                    db.add(attempt)
                    db.commit()
                    db.refresh(attempt)

                    # Answer text deliberately mentions ~2/3 of CIA Triad's
                    # key points, ~1/5 of SIEM's, and ~4/5 of
                    # Vulnerabilities' — real deterministic scoring, not
                    # asserted numbers.
                    answer_specs = [
                        (
                            cia_q,
                            "Confidentiality means only authorized people can see sensitive data, and integrity means "
                            "that data can't be silently tampered with or corrupted while it's stored or in transit "
                            "across the network.",
                        ),
                        (
                            siem_q,
                            "I would look at the alert and decide if it needs to escalate to someone more senior on "
                            "the team.",
                        ),
                        (
                            vuln_q,
                            "I track new CVEs regularly, follow a few security researchers on Twitter, read a couple "
                            "of security blogs, and stay active in the broader security community for real-world "
                            "context.",
                        ),
                    ]
                    overall_scores = []
                    for q, answer_text in answer_specs:
                        if not q:
                            continue
                        result = ie.score_answer(q, answer_text)
                        db.add(
                            InterviewAnswer(
                                attempt_id=attempt.id,
                                question_id=q.id,
                                answer_text=answer_text,
                                score_pct=result["score_pct"],
                                matched_key_points=result["matched_key_points"],
                                strengths=result["strengths"],
                                improvements=result["improvements"],
                                ai_used=result["ai_used"],
                                answered_at=attempt.completed_at,
                            )
                        )
                        overall_scores.append(result["score_pct"])
                    if overall_scores:
                        attempt.overall_score_pct = round(sum(overall_scores) / len(overall_scores), 1)
                    db.commit()

            # --- Resume evidence ----------------------------------------
            # Idempotent: skipped if Preeti already has a resume. Claims
            # "Malware Analysis" in a project's tech_stack with no
            # challenge/interview evidence -> demonstrates "inferred"
            # status (self-reported only). Field names match
            # ResumeProject exactly (title, tech_stack, bullets, sort_order).
            if db.query(Resume).filter(Resume.student_id == preeti.id).count() == 0:
                resume = Resume(
                    student_id=preeti.id,
                    headline="Aspiring SOC Analyst | CSE, CSVTU",
                    summary="CSE student building toward a SOC Analyst role through hands-on security projects.",
                )
                db.add(resume)
                db.commit()
                db.refresh(resume)
                db.add(
                    ResumeProject(
                        resume_id=resume.id,
                        title="Home Lab Malware Sandbox",
                        tech_stack=["Malware Analysis", "Linux", "Python"],
                        bullets=["Built an isolated VM sandbox to safely run and observe sample malware behavior."],
                        sort_order=1,
                    )
                )
                db.commit()

            # --- GitHub evidence -----------------------------------------
            # Idempotent per (student, node, repo) via the model's own
            # unique constraint — checked explicitly here too so reruns
            # never hit an IntegrityError. Receipts only (see
            # GithubSkillSignal docstring), as if the student had already
            # run the GitHub analyzer on a repo. Gives Cryptography a
            # second, different-source signal (challenge + GitHub) and
            # gives Threat Hunting its only evidence (GitHub alone ->
            # "inferred").
            def _add_github_signal(node_name: str, repo_full_name: str, detail: str) -> None:
                node = leaf_by_name.get(node_name)
                if not node:
                    return
                exists = (
                    db.query(GithubSkillSignal)
                    .filter(
                        GithubSkillSignal.student_id == preeti.id,
                        GithubSkillSignal.node_id == node.id,
                        GithubSkillSignal.repo_full_name == repo_full_name,
                    )
                    .first()
                )
                if exists:
                    return
                db.add(
                    GithubSkillSignal(
                        student_id=preeti.id, node_id=node.id, repo_full_name=repo_full_name, detail=detail
                    )
                )
                db.commit()

            _add_github_signal("Cryptography", "preeti-tiwari/cyber-toolkit", "Repository topic tag on GitHub.")
            _add_github_signal("Threat Hunting", "preeti-tiwari/threat-hunt-notes", "Mentioned in the README.")

            # --- JD gap evidence -------------------------------------------
            # Idempotent per (student, node) via the model's own unique
            # constraint — checked explicitly here too. Receipts only (see
            # JDGapSignal docstring), as if the student had already run the
            # JD analyzer against a real posting that asked for these skills.
            def _add_jd_gap(node_name: str, status_at_analysis: str) -> None:
                node = leaf_by_name.get(node_name)
                if not node:
                    return
                exists = (
                    db.query(JDGapSignal)
                    .filter(JDGapSignal.student_id == preeti.id, JDGapSignal.node_id == node.id)
                    .first()
                )
                if exists:
                    return
                db.add(
                    JDGapSignal(
                        student_id=preeti.id,
                        node_id=node.id,
                        node_name=node.name,
                        status_at_analysis=status_at_analysis,
                        required_level=node.required_level,
                    )
                )
                db.commit()

            _add_jd_gap("Digital Forensics", "missing")
            _add_jd_gap("Threat Hunting", "partial")

    # ========================================================
    # OPPORTUNITIES
    # ========================================================

    if db.query(Opportunity).count() == 0:

        db.add_all(
            [
                Opportunity(
                    title="Summer AI/ML Internship — TechCorp",
                    type=OpportunityType.internship,
                    description=(
                        "6-week remote internship building "
                        "recommendation systems."
                    ),
                    branch_tags=["CSE", "IT"],
                    semester_min=4,
                    semester_max=7,
                    required_skills=["Python", "SQL"],
                    deadline=today + timedelta(days=20),
                    link="https://example.com/techcorp-internship",
                    posted_by=admin.id,
                ),

                Opportunity(
                    title="Smart India Hackathon 2026",
                    type=OpportunityType.hackathon,
                    description=(
                        "National-level hackathon across "
                        "all engineering branches."
                    ),
                    branch_tags=[],
                    semester_min=3,
                    semester_max=8,
                    required_skills=[],
                    deadline=today + timedelta(days=45),
                    link="https://sih.gov.in",
                    posted_by=admin.id,
                ),

                Opportunity(
                    title="Merit Scholarship for Academic Excellence",
                    type=OpportunityType.scholarship,
                    description="For students with CGPA above 8.5.",
                    branch_tags=[],
                    semester_min=1,
                    semester_max=8,
                    required_skills=[],
                    deadline=today + timedelta(days=10),
                    link="https://example.com/scholarship",
                    posted_by=admin.id,
                ),
            ]
        )

        db.commit()

    # ========================================================
    # SUMMARY
    # ========================================================

    print("")
    print("=" * 60)
    print("CSVTU Buddy demo data ready")
    print("=" * 60)

    print("")
    print("FACULTY")
    print("-" * 60)

    for branch, (email, name) in faculty_data.items():
        print(f"{branch:5} | {name:20} | {email}")

    print("")
    print("STUDENTS")
    print("-" * 60)

    for branch, student_list in student_names.items():
        for email, name in student_list:
            print(f"{branch:5} | {name:20} | {email}")

    print("")
    print("Passwords")
    print("Faculty : Faculty@123")
    print("Student : Student@123")
    print("Admin   : Admin@123")
    print("=" * 60)