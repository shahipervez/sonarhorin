"""Sample employers + jobs for the TEST SUITE only (never seeded on the real site)."""
from datetime import timedelta

from django.utils import timezone

from .models import Company, Job


def make_sample_jobs():
    today = timezone.localdate()
    # Sample companies + jobs (all marked "(demo)") covering the three apply channels
    comps = [
        ("Nodi Labs (demo)", dict(industry="Software", color="#FFC23D", is_partner=True)),
        ("Padma Pay (demo)", dict(industry="Fintech", color="#7CC4FF", is_partner=True)),
        ("Shapla Systems (demo)", dict(industry="Software", color="#FFB86B", apply_email="careers@shapla-systems.example")),
        ("Kolom Media (demo)", dict(industry="Media", color="#FF8FB1", apply_email="hr@kolom-media.example")),
        ("Doyel Apparels (demo)", dict(industry="RMG / Textile", color="#B9A6FF", city="Gazipur", careers_url="https://doyel-apparels.example/careers")),
        ("Megh Pharma (demo)", dict(industry="Pharmaceuticals", color="#B9A6FF", city="Chattogram", careers_url="https://megh-pharma.example/careers")),
        ("Shapla Power (demo)", dict(industry="Power & Energy", color="#E8B634", careers_url="https://shapla-power.example/jobs")),
    ]
    C = {}
    for name, extra in comps:
        C[name], _ = Company.objects.update_or_create(name=name, defaults=extra)
    J = [
        ("Nodi Labs (demo)", "Junior Software Engineer", "CSE", "full_time", "Dhaka (Banani)", 30000, 38000, "partner", ["Python or JavaScript", "Git", "REST APIs"], False),
        ("Nodi Labs (demo)", "Frontend Developer Intern", "CSE", "internship", "Remote", 15000, 20000, "partner", ["React", "HTML/CSS"], True),
        ("Padma Pay (demo)", "Management Trainee Officer", "BBA", "trainee", "Dhaka (Gulshan)", 40000, 45000, "partner", ["Excel", "Communication", "Analytical thinking"], False),
        ("Padma Pay (demo)", "QA Engineer (Fresher)", "CSE", "full_time", "Dhaka (Gulshan)", 27000, 33000, "partner", ["Testing basics", "SQL"], False),
        ("Shapla Systems (demo)", "Trainee ML Engineer", "CSE,EEE", "trainee", "Dhaka", 28000, 35000, "email", ["Python", "Machine learning", "Statistics"], False),
        ("Shapla Systems (demo)", "Data Analyst Trainee", "CSE,BBA,Other", "trainee", "Hybrid · Dhaka", 25000, 30000, "email", ["Excel", "SQL", "Power BI"], False),
        ("Kolom Media (demo)", "Content Writer (Bangla & English)", "English,Other", "full_time", "Dhaka", 20000, 26000, "email", ["Writing", "SEO basics"], False),
        ("Kolom Media (demo)", "Social Media Executive", "BBA,English", "full_time", "Dhaka", 22000, 28000, "email", ["Canva", "Copywriting", "Analytics"], False),
        ("Doyel Apparels (demo)", "Merchandiser Trainee", "Textile,BBA", "trainee", "Gazipur", 24000, 30000, "portal", ["Merchandising", "Buyer communication"], False),
        ("Megh Pharma (demo)", "QC Officer Trainee", "Pharmacy", "trainee", "Chattogram", 26000, 32000, "portal", ["GMP", "HPLC basics"], False),
        ("Shapla Power (demo)", "Graduate Engineer Trainee — Electrical", "EEE", "trainee", "Dhaka & site", 32000, 40000, "portal", ["Power systems", "AutoCAD", "Safety"], False),
    ]
    for comp, title, majors, jt, loc, smin, smax, ch, reqs, remote in J:
        c = C[comp]
        Job.objects.update_or_create(company=c, title=title, defaults=dict(
            majors=majors, job_type=jt, location=loc, salary_min=smin, salary_max=smax, apply_channel=ch, requirements=reqs,
            remote=remote, experience_max_years=0, source="partner" if ch == "partner" else "admin", is_active=True,
            description=f"{c.name} is hiring a {title}. Fresh graduates welcome — no experience required. You'll get training, a mentor and real work from week one.",
            apply_url=(c.careers_url + "/" + title.lower().replace(" ", "-")[:40]) if ch == "portal" else "",
            deadline=today + timedelta(days=14 + len(title) % 20)))
