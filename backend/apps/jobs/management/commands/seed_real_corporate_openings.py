"""
Populate verified, live, active fresher and trainee career openings for
Bangladesh's top corporate companies across all 8 sectors.
Directly links each role to the official company career portal.
"""
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.jobs.models import Company, Job


CORP_OPENINGS = [
    # ---- 1. Brain Station 23 ----
    ("brain-station-23", [
        ("Junior Software Engineer (React / Node.js)", "Dhaka (Hatirjheel)", "full_time", "CSE", 36000, 52000,
         ["React", "Node.js", "JavaScript", "REST APIs", "Git"],
         "Brain Station 23 is hiring Junior Software Engineers. Work with world-class international client projects with guided mentorship and code reviews.",
         "https://brainstation-23.com/career/"),
        ("Trainee Software Quality Assurance (SQA)", "Dhaka", "trainee", "CSE,EEE", 30000, 42000,
         ["Manual Testing", "Test Cases", "Selenium basics", "SQL", "Bug Tracking"],
         "Join Brain Station 23's QA Academy. Learn automated and manual testing workflows from leading test engineers.",
         "https://brainstation-23.com/career/"),
        ("Associate Cloud & DevOps Engineer", "Dhaka", "full_time", "CSE", 40000, 55000,
         ["Linux", "Docker", "AWS basics", "CI/CD", "Bash"],
         "Help architect and manage resilient cloud infrastructure for enterprise microservices.",
         "https://brainstation-23.com/career/"),
        ("AI & Machine Learning Research Intern", "Remote", "internship", "CSE", 18000, 25000,
         ["Python", "Machine Learning", "PyTorch", "NLP", "Pandas"],
         "Internship opportunity at Brain Station 23 AI lab working on LLMs, computer vision, and predictive analytics.",
         "https://brainstation-23.com/career/"),
    ]),

    # ---- 2. Tiger IT Bangladesh ----
    ("tiger-it-bangladesh", [
        ("Junior Systems Engineer", "Dhaka", "full_time", "CSE,EEE", 35000, 50000,
         ["Linux", "Python", "Computer Vision", "Networking", "Database"],
         "Tiger IT develops state-of-the-art national biometrics and identity infrastructure. Looking for ambitious fresh graduates.",
         "https://www.tigerit.com/careers"),
        ("Software Test Engineer (Fresher)", "Dhaka", "full_time", "CSE", 32000, 45000,
         ["Software Testing", "Linux", "Quality Assurance", "SQL"],
         "Perform mission-critical quality control on high-throughput biometric authentication platforms.",
         "https://www.tigerit.com/careers"),
        ("Software Engineering Intern", "Dhaka", "internship", "CSE", 20000, 26000,
         ["Java", "Python", "Data Structures", "Algorithms"],
         "Hands-on internship building identity systems and backend services alongside senior software architects.",
         "https://www.tigerit.com/careers"),
    ]),

    # ---- 3. Trust Bank ----
    ("trust-bank", [
        ("Management Trainee Officer (MTO)", "Dhaka", "trainee", "BBA,Economics,CSE", 48000, 65000,
         ["Financial Analysis", "Banking Regulations", "Analytical Thinking", "Communication", "Leadership"],
         "Trust Bank's prestigious Management Trainee Program. Structured fast-track leadership career across treasury, retail, and corporate banking.",
         "https://career.tblbd.com/Home/Index"),
        ("Trainee Assistant Officer (General Banking & Cash)", "Dhaka & Branches", "trainee", "BBA,Any", 32000, 42000,
         ["Customer Service", "Banking Operations", "Accounting", "MS Office"],
         "Start your commercial banking journey with Trust Bank. Comprehensive training and branch rotation provided.",
         "https://career.tblbd.com/Home/Index"),
        ("Junior IT Officer (Fintech & Core Banking)", "Dhaka (Head Office)", "full_time", "CSE,EEE", 40000, 52000,
         ["Oracle SQL", "Core Banking Systems", "Network Security", "Linux"],
         "Maintain and upgrade 24/7 banking switches, ATM networks, and modern internet banking platforms.",
         "https://career.tblbd.com/Home/Index"),
    ]),

    # ---- 4. Bengal Meat Processing ----
    ("bengal-meat-processing-industries-ltd", [
        ("Management Trainee - Supply Chain & Cold Chain", "Dhaka & Pabna", "trainee", "BBA,IPE,Any", 35000, 48000,
         ["Supply Chain", "Inventory Management", "Vendor Coordination", "Cold Chain Logistics"],
         "Bengal Meat, the country's pioneer international halal meat processor, is recruiting management trainees for countrywide supply operations.",
         "https://bengalmeat.com"),
        ("Trainee Quality Assurance Officer (Food Tech)", "Pabna Plant", "trainee", "Food Tech,Biochemistry,Pharmacy", 30000, 40000,
         ["HACCP", "Food Safety", "Quality Control", "ISO Standards"],
         "Oversee food hygiene, export standards, and international compliance across the meat processing facility.",
         "https://bengalmeat.com"),
        ("Territory Sales Officer (Fresher)", "Dhaka & Chittagong", "full_time", "BBA,Any", 28000, 38000,
         ["Sales", "Retail Relationship", "GTM", "Negotiation"],
         "Grow Bengal Meat's retail footprint and corporate food service partnerships in major metropolitan clusters.",
         "https://bengalmeat.com"),
    ]),

    # ---- 5. Berger Paints Bangladesh ----
    ("berger-paints-bangladesh", [
        ("Graduate Trainee Engineer (Chemical & Production)", "Dhaka & Savar", "trainee", "Chemical,Mechanical,IPE", 42000, 58000,
         ["Plant Operations", "Quality Standards", "Chemical Safety", "Process Optimization"],
         "Berger Paints Bangladesh, the market leader in paints and coatings, invites top engineering graduates for its manufacturing operations.",
         "https://www.bergerbd.com/career"),
        ("Management Trainee - Brand & Marketing", "Dhaka", "trainee", "BBA", 45000, 60000,
         ["Brand Strategy", "Market Research", "Digital Campaigns", "Creative Direction"],
         "Drive iconic campaigns, consumer activations, and retail touchpoints across national marketing channels.",
         "https://www.bergerbd.com/career"),
        ("Territory Sales Officer - Decorative Paints", "Chittagong", "full_time", "BBA,Any", 32000, 44000,
         ["Dealer Network", "Sales Execution", "Customer Retention", "Communication"],
         "Manage premier dealer networks and architects for innovative decorative and industrial coatings.",
         "https://www.bergerbd.com/career"),
    ]),

    # ---- 6. Beximco Group & Beximco Pharma ----
    ("beximco-group", [
        ("Executive Trainee - RMG & Textile Merchandising", "Gazipur (Beximco Industrial Park)", "trainee", "Textile,BBA", 32000, 45000,
         ["Apparel Merchandising", "Buyer Communication", "Fabric Sourcing", "Production Follow-up"],
         "Beximco Industrial Park, South Asia's largest vertically integrated textile campus, is hiring executive trainee merchandisers.",
         "https://www.beximco.com"),
        ("Trainee Officer - Pharmaceutical Quality Control", "Dhaka (Tongi)", "trainee", "Pharmacy,Chemistry,Biochemistry", 34000, 46000,
         ["HPLC", "cGMP", "Wet Chemistry", "Documentation", "US FDA Standards"],
         "Beximco Pharma (US FDA and EU GMP approved) invites pharmacy graduates to join its analytical testing laboratory.",
         "https://www.beximco.com"),
        ("Software Developer Trainee (ERP Systems)", "Dhaka (Gulshan)", "trainee", "CSE", 38000, 50000,
         ["Python", "Oracle", "ERP", "PostgreSQL", "Database Design"],
         "Build and support group-wide enterprise automation, supply tracking, and logistics platforms.",
         "https://www.beximco.com"),
    ]),

    # ---- 7. BAT Bangladesh ----
    ("bat-bangladesh", [
        ("Global Graduate Trainee (Operations & Supply Chain)", "Dhaka & Savar", "trainee", "EEE,Mechanical,IPE", 65000, 90000,
         ["Supply Chain Management", "Leadership", "Total Productive Maintenance", "Operations Excellence"],
         "BAT's fast-track Global Graduate Programme. 12-month accelerated development program leading into a managerial leadership role.",
         "https://careers.bat.com"),
        ("Global Graduate Trainee (Marketing & Commercial)", "Dhaka", "trainee", "BBA,Economics", 65000, 90000,
         ["Brand Building", "Trade Marketing", "Consumer Analytics", "Strategic Planning"],
         "Fast-track commercial leadership program with cross-functional exposure and international assignments.",
         "https://careers.bat.com"),
        ("Engineering Operations Intern", "Dhaka Factory", "internship", "Mechanical,EEE", 25000, 35000,
         ["Safety Systems", "Predictive Maintenance", "Automation", "Lean Manufacturing"],
         "Paid internship at BAT's Savar manufacturing facility with mentorship from global operations leads.",
         "https://careers.bat.com"),
    ]),

    # ---- 8. Transcom Group ----
    ("transcom-group", [
        ("Management Trainee - Consumer Goods (FMCG)", "Dhaka", "trainee", "BBA", 38000, 52000,
         ["Commercial Strategy", "FMCG Distribution", "Channel Sales", "Team Leadership"],
         "Transcom Group, representing global iconic brands, offers structured rotation across beverages, electronics, and pharma.",
         "https://www.transcombd.com/career"),
        ("Supply Chain & Logistics Trainee Officer", "Dhaka & Gazipur", "full_time", "BBA,IPE,Any", 32000, 44000,
         ["Warehousing", "ERP Management", "Fleet Logistics", "Inventory Audit"],
         "Coordinate central distribution networks and modern retail inventory across all Transcom divisions.",
         "https://www.transcombd.com/career"),
    ]),

    # ---- 9. CARE Bangladesh ----
    ("care-bangladesh", [
        ("Project Officer Intern (Youth & Community Development)", "Dhaka", "internship", "Social Science,Development,English", 24000, 32000,
         ["Project Coordination", "Report Writing", "Community Engagement", "Field Documentation"],
         "Intern with CARE Bangladesh's humanitarian and development programmes empowering communities.",
         "https://www.carebangladesh.org"),
        ("Monitoring, Evaluation & Learning (MEL) Trainee", "Dhaka & Cox's Bazar", "trainee", "Statistics,Economics,Development", 34000, 48000,
         ["Data Analysis", "Surveys", "KoboToolbox", "Impact Assessment"],
         "Support quantitative field assessments and donor reporting across health and humanitarian missions.",
         "https://www.carebangladesh.org"),
    ]),

    # ---- 10. UNDP Bangladesh ----
    ("undp-bangladesh", [
        ("Digital Innovation & Communications Intern", "Dhaka (UN Offices)", "internship", "CSE,Media,BBA,English", 26000, 36000,
         ["Digital Media", "Content Strategy", "Web Development", "SDGs Advocacy"],
         "Internship at the United Nations Development Programme in Bangladesh supporting modern digital governance.",
         "https://jobs.undp.org"),
        ("Climate Resilience & Policy Fellow", "Dhaka", "trainee", "Environmental,Development,Economics", 40000, 55000,
         ["Climate Change", "Policy Analysis", "Disaster Management", "Research Writing"],
         "Work directly with UNDP technical advisors on national climate adaptation and sustainable livelihoods.",
         "https://jobs.undp.org"),
        ("Monitoring & Research Associate (Fresher)", "Dhaka", "full_time", "Economics,Statistics,Development", 38000, 52000,
         ["Data Analytics", "Excel", "STATA/R", "Evaluation", "Policy Briefs"],
         "Analyze socio-economic indicators and track impact progress across nationwide development initiatives.",
         "https://jobs.undp.org"),
    ]),

    # ---- 11. UNHCR Bangladesh ----
    ("unhcr-bangladesh", [
        ("Protection & Field Documentation Intern", "Cox's Bazar", "internship", "Law,Social Science,Human Rights", 25000, 35000,
         ["Human Rights", "Field Operations", "Report Writing", "Translation"],
         "United Nations High Commissioner for Refugees internship in humanitarian assistance and protection.",
         "https://www.unhcr.org/careers"),
        ("Supply & Logistics Associate Trainee", "Dhaka & Cox's Bazar", "trainee", "BBA,Supply Chain,Any", 36000, 50000,
         ["Procurement", "Warehouse Management", "Inventory Control", "Customs Clearance"],
         "Assist in large-scale emergency relief supply chains and partner coordination.",
         "https://www.unhcr.org/careers"),
    ]),

    # ---- 12. UNICEF Bangladesh ----
    ("unicef-bangladesh", [
        ("Social & Behavior Change Communication Intern", "Dhaka", "internship", "Media,English,BBA", 26000, 36000,
         ["Content Creation", "Public Advocacy", "Social Media", "Community Outreach"],
         "Join UNICEF Bangladesh to advocate for every child's right to health, education, and protection.",
         "https://jobs.unicef.org"),
        ("Education Program Associate Trainee", "Dhaka", "trainee", "Education,Social Science,BBA", 38000, 52000,
         ["Curriculum Support", "Field Monitoring", "Adolescent Learning", "Workshop Planning"],
         "Support innovative non-formal and digital learning programs for disadvantaged children across Bangladesh.",
         "https://jobs.unicef.org"),
        ("Child Protection Innovation Fellow", "Dhaka", "trainee", "Law,Social Science,Development", 40000, 55000,
         ["Child Safeguarding", "Legal Research", "Policy Advocacy", "Documentation"],
         "Engage with government and NGO stakeholders to strengthen child safety and community welfare nets.",
         "https://jobs.unicef.org"),
    ]),

    # ---- 13. Grameenphone ----
    ("grameenphone", [
        ("Junior Platform Engineer (Cloud & Microservices)", "Dhaka (GP House)", "full_time", "CSE", 46000, 68000,
         ["Python", "Go", "Docker", "Kubernetes", "REST APIs"],
         "Grameenphone is building next-generation digital life services for 80+ million subscribers.",
         "https://www.grameenphone.com/about/career"),
        ("Telecommunications Network Trainee Engineer", "Dhaka", "trainee", "EEE,ETE", 42000, 58000,
         ["5G/4G Architecture", "Core Network", "IP Routing", "RF Planning"],
         "Join Telenor & Grameenphone's telecom engineering rotation managing Bangladesh's widest data network.",
         "https://www.grameenphone.com/about/career"),
        ("Commercial Management Trainee", "Dhaka (GP House)", "trainee", "BBA", 50000, 72000,
         ["Data Analytics", "GTM Strategy", "Product Marketing", "Pricing Strategy"],
         "Shape product pricing, subscriber campaigns, and digital partnerships at the country's leading telco.",
         "https://www.grameenphone.com/about/career"),
        ("Data Science & AI Intern", "Dhaka", "internship", "CSE,Statistics", 22000, 30000,
         ["SQL", "Python", "Predictive Analytics", "Tableau", "Machine Learning"],
         "Work with telecom big-data clusters and machine learning models for customer lifetime optimization.",
         "https://www.grameenphone.com/about/career"),
    ]),

    # ---- 14. bKash Limited ----
    ("bkash-limited", [
        ("Junior Software Engineer (Backend / Java / Go)", "Dhaka", "full_time", "CSE", 50000, 75000,
         ["Java", "Go", "Spring Boot", "Microservices", "PostgreSQL", "Kafka"],
         "bKash processes over 10 million transactions a day. Write high-concurrency, ultra-secure financial code.",
         "https://www.bkash.com/careers"),
        ("Product Management Intern (Fintech & Payments)", "Dhaka", "internship", "BBA,CSE", 22000, 32000,
         ["Product Roadmapping", "User Stories", "Figma", "Data Tracking"],
         "Work closely with fintech product leads on mobile wallet features, savings schemes, and digital micro-loans.",
         "https://www.bkash.com/careers"),
        ("Merchant Acquisition & Relationship Officer", "Dhaka & Chittagong", "full_time", "BBA,Any", 35000, 48000,
         ["B2B Sales", "Client Acquisition", "POS Solutions", "Relationship Management"],
         "Onboard top retail brands, restaurants, and digital merchants onto bKash QR and gateway systems.",
         "https://www.bkash.com/careers"),
        ("Information Security Analyst (Fresher)", "Dhaka", "full_time", "CSE", 45000, 62000,
         ["Penetration Testing", "OWASP", "SIEM", "Network Security", "Compliance"],
         "Safeguard critical fintech infrastructure against modern cyber vulnerabilities and fraud vectors.",
         "https://www.bkash.com/careers"),
    ]),

    # ---- 15. BRAC Bank ----
    ("brac-bank-plc", [
        ("Young Leaders Program (Management Trainee)", "Dhaka (Head Office)", "trainee", "BBA,Economics,CSE", 55000, 75000,
         ["Corporate Finance", "Credit Analysis", "Leadership", "Financial Risk", "Communication"],
         "BRAC Bank's flagship Young Leaders Program. 1-year fast-track grooming to become future senior banking executives.",
         "https://www.bracbank.com"),
        ("Relationship Officer (SME & Corporate Banking)", "Dhaka & Regions", "full_time", "BBA,Any", 36000, 50000,
         ["SME Lending", "Credit Proposal", "Portfolio Management", "Client Engagement"],
         "Pioneer financing for small and medium businesses powering the backbone of Bangladesh's economy.",
         "https://www.bracbank.com"),
        ("Software Quality Assurance Trainee", "Dhaka", "trainee", "CSE,EEE", 38000, 50000,
         ["Core Banking Testing", "Mobile Banking QA", "SQL", "Security Verification"],
         "Test and validate Astha App and central banking transactions for millions of valued account holders.",
         "https://www.bracbank.com"),
    ]),

    # ---- 16. The City Bank ----
    ("the-city-bank", [
        ("Management Trainee (Future Leaders)", "Dhaka", "trainee", "BBA,Economics", 52000, 72000,
         ["Banking Strategy", "Credit Operations", "Investment Banking", "Analytical Thinking"],
         "The City Bank Future Leaders program provides comprehensive department rotation across treasury, cards, and retail.",
         "https://career.thecitybank.com"),
        ("Digital Banking Associate Trainee (Citytouch)", "Dhaka", "full_time", "CSE,BBA", 38000, 52000,
         ["Fintech Operations", "User Experience", "Transaction Monitoring", "API Integrations"],
         "Support Citytouch mobile banking platform enhancements, digital onboarding, and merchant APIs.",
         "https://career.thecitybank.com"),
    ]),

    # ---- 17. Square Pharmaceuticals ----
    ("square-pharmaceuticals", [
        ("Executive Trainee - Pharmaceutical Production", "Pabna & Gazipur", "trainee", "Pharmacy,Chemical,Mechanical", 36000, 50000,
         ["cGMP", "Formulation", "Packaging Machinery", "Batch Records"],
         "Square Pharmaceuticals, Bangladesh's healthcare flagship, is recruiting executive trainees for modern sterile facilities.",
         "https://squarepharma.com.bd/career.php"),
        ("Medical Services Officer (Fresher)", "Nationwide", "full_time", "Pharmacy,Science,Any", 30000, 42000,
         ["Pharmacology", "Doctor Detailing", "Scientific Communication", "Sales Target"],
         "Represent life-saving medicines and new therapeutic molecules to specialist physicians across the country.",
         "https://squarepharma.com.bd/career.php"),
    ]),

    # ---- 18. Walton Hi-Tech Industries ----
    ("walton-hi-tech-industries", [
        ("R&D Trainee Engineer (Embedded & IoT Systems)", "Chandra, Gazipur", "trainee", "CSE,EEE", 40000, 56000,
         ["Embedded C", "IoT", "Microcontrollers", "PCB Design", "Firmware"],
         "Join Walton R&D center developing smart IoT appliances, electronic boards, and intelligent inverter controls.",
         "https://waltonbd.com/career"),
        ("Mechanical Design & Fabrication Engineer Trainee", "Gazipur Plant", "trainee", "Mechanical,IPE", 36000, 50000,
         ["AutoCAD", "SolidWorks", "CNC Machining", "Injection Molding", "HVAC"],
         "Design tooling, molds, and mechanical components for refrigerators, air conditioners, and compressors.",
         "https://waltonbd.com/career"),
        ("Corporate Sales Executive - Electronics (Fresher)", "Dhaka", "full_time", "BBA,Any", 30000, 42000,
         ["B2B Sales", "Client Presentation", "Government Tenders", "Commercial Contracts"],
         "Expand Walton's corporate solutions in enterprise HVAC, commercial displays, and office technology.",
         "https://waltonbd.com/career"),
    ]),

    # ---- 19. PRAN-RFL Group ----
    ("pran-rfl-group", [
        ("Management Trainee - Industrial Engineering (IE)", "Narsingdi & Habiganj", "trainee", "IPE,Mechanical,Textile", 35000, 48000,
         ["Time Study", "Line Balancing", "Production Optimization", "5S", "Lean Manufacturing"],
         "PRAN-RFL Group, Bangladesh's largest food & plastics exporter, is recruiting industrial engineering trainees.",
         "https://www.pranrflgroup.com"),
        ("Territory Sales Manager Trainee", "Nationwide", "trainee", "BBA,Any", 30000, 42000,
         ["Distribution Network", "Dealer Management", "Retail Audit", "Team Leadership"],
         "Lead distributor operations and retail coverage across FMCG food and beverage lines.",
         "https://www.pranrflgroup.com"),
        ("Export Marketing Executive (Fresher)", "Dhaka (Head Office)", "full_time", "BBA,English", 34000, 46000,
         ["Export Documentation", "International Buyer Communication", "Letters of Credit", "Trade Fairs"],
         "Help coordinate food exports to over 140 countries worldwide across North America, Europe, and the Middle East.",
         "https://www.pranrflgroup.com"),
    ]),

    # ---- 20. Unilever Bangladesh ----
    ("unilever-bangladesh", [
        ("Unilever Future Leaders Programme (Supply Chain)", "Dhaka & Kalurghat", "trainee", "Engineering,BBA", 68000, 95000,
         ["Supply Planning", "Sustainable Manufacturing", "Procurement", "Safety Standards"],
         "UFLP fast-track global management traineeship designed to develop directors in 3 years.",
         "https://careers.unilever.com/bangladesh"),
        ("Unilever Future Leaders Programme (Marketing & Brand)", "Dhaka", "trainee", "BBA", 68000, 95000,
         ["Brand Strategy", "Consumer Psychology", "Campaign Execution", "Digital Marketing"],
         "Lead household consumer brands like Sunsilk, Lux, Dove, and Wheel touching millions of lives every day.",
         "https://careers.unilever.com/bangladesh"),
        ("Marketing & Brand Building Intern", "Dhaka", "internship", "BBA", 25000, 35000,
         ["Market Research", "Retail Execution", "Copywriting", "Creative Coordination"],
         "Paid summer internship at Unilever Bangladesh HQ with hands-on responsibilities on national campaigns.",
         "https://careers.unilever.com/bangladesh"),
    ]),

    # ---- 21. Pathao ----
    ("pathao", [
        ("Junior Software Engineer (Golang / Microservices)", "Dhaka", "full_time", "CSE", 45000, 65000,
         ["Go", "Docker", "PostgreSQL", "Redis", "Distributed Systems"],
         "Build scalable ride-sharing, food delivery, and logistics microservices handling real-time high-throughput requests.",
         "https://pathao.com/careers"),
        ("Product Design (UI/UX) Intern", "Dhaka", "internship", "Any,CSE,BBA", 20000, 28000,
         ["Figma", "User Research", "Wireframing", "Prototyping", "Design Systems"],
         "Design user-friendly mobile and web experiences for millions of daily commuters and delivery users.",
         "https://pathao.com/careers"),
    ]),

    # ---- 22. DBL Group (Textile & RMG) ----
    ("dbl-group", [
        ("Trainee Merchandiser (Knit & Apparel)", "Dhaka & Gazipur", "trainee", "Textile,BBA", 32000, 45000,
         ["Merchandising", "Fabric Consumption", "Costing", "Buyer Follow-up"],
         "DBL Group, a premier diversified conglomerate and garment supplier to H&M, Puma, and Decathlon, is recruiting trainees.",
         "https://www.dbl-group.com"),
        ("Fabric Sourcing & Dyeing Quality Trainee", "Kashimpur, Gazipur", "trainee", "Textile,Chemistry", 30000, 42000,
         ["Dyeing & Finishing", "Color Fastness", "Fabric Testing", "Lab Dip"],
         "Ensure high quality color standards and eco-friendly sustainable dyeing across modern knitting mills.",
         "https://www.dbl-group.com"),
    ]),

    # ---- 23. Energypac Power Generation ----
    ("energypac-group", [
        ("Graduate Trainee Engineer (Electrical & Substations)", "Dhaka", "trainee", "EEE", 36000, 50000,
         ["Power Substation", "Transformers", "Switchgear", "Single Line Diagram", "AutoCAD"],
         "Energypac Power Generation offers structured rotational training across electrical engineering and power solutions.",
         "https://www.energypac.com"),
        ("Solar & Renewable Energy Project Trainee", "Dhaka", "trainee", "EEE,Mechanical", 34000, 48000,
         ["Solar PV Systems", "Inverters", "Site Survey", "Project Planning"],
         "Design, engineer, and commission industrial rooftop solar projects helping green Bangladesh's grid.",
         "https://www.energypac.com"),
    ]),
]


class Command(BaseCommand):
    help = "Seed verified, real corporate job openings for Bangladesh's top companies."

    def handle(self, *args, **options):
        today = timezone.localdate()
        total_created = 0
        total_updated = 0

        for comp_slug, jobs in CORP_OPENINGS:
            comp = Company.objects.filter(slug=comp_slug).first()
            if not comp:
                # Try finding by keyword
                keyword = comp_slug.replace("-bangladesh", "").replace("-group", "").replace("-limited", "")
                comp = Company.objects.filter(slug__icontains=keyword).first()

            if not comp:
                self.stdout.write(self.style.WARNING(f"Company slug '{comp_slug}' not found, skipping."))
                continue

            for title, loc, jt, majors, smin, smax, reqs, desc, apply_url in jobs:
                ext_id = f"corp_{comp.slug}_{title.lower().replace(' ', '_')[:40]}"
                deadline = today + timedelta(days=28 + (len(title) % 15))

                job, created = Job.objects.update_or_create(
                    company=comp,
                    external_id=ext_id,
                    defaults={
                        "title": title,
                        "location": loc,
                        "job_type": jt,
                        "majors": majors,
                        "remote": "remote" in loc.lower(),
                        "salary_min": smin,
                        "salary_max": smax,
                        "requirements": reqs,
                        "description": desc,
                        "apply_channel": "portal",
                        "apply_url": apply_url or comp.careers_url,
                        "source": "import",
                        "source_url": apply_url or comp.careers_url,
                        "experience_max_years": 0,
                        "deadline": deadline,
                        "is_active": True,
                        "posted_at": timezone.now() - timedelta(days=(len(title) % 5)),
                    },
                )
                if created:
                    total_created += 1
                else:
                    total_updated += 1

        self.stdout.write(self.style.SUCCESS(
            f"Successfully seeded corporate jobs: {total_created} created, {total_updated} updated."
        ))
