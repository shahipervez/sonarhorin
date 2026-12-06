"""Shared helpers for the job importers: HTML → text, job type, majors, skills, stated salary.

(The old LinkedIn guest scraper was removed: LinkedIn's User Agreement §8.2 forbids scraping. Jobs come from the
companies' own career portals and permitted feeds instead.)"""
import html
import json
import logging
import random
import re
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.jobs.models import Company, Job

log = logging.getLogger("sonarhorin.scraper")

BRAND_COLORS = ["#FFC23D", "#7CC4FF", "#FF8FB1", "#B9A6FF", "#34D399", "#F59E0B", "#6366F1", "#EC4899"]

# Keywords for classifying tracks
INTERN_RX = re.compile(r"\b(intern|internship|interns)\b", re.I)
TRAINEE_RX = re.compile(r"\b(trainee|mto|apprentice|fellow|fellowship|graduate trainee|management trainee)\b", re.I)

# Skill keywords mapping for auto-tagging
SKILL_PATTERNS = [
    ("Python", r"\b(python|django|fastapi|flask)\b"),
    ("JavaScript", r"\b(javascript|js|node|nodejs|express)\b"),
    ("React", r"\b(react|reactjs|nextjs)\b"),
    ("HTML/CSS", r"\b(html|css|tailwind|bootstrap)\b"),
    ("SQL", r"\b(sql|mysql|postgresql|postgres)\b"),
    ("Data Analysis", r"\b(data analysis|analytics|power bi|tableau|excel)\b"),
    ("Machine Learning", r"\b(machine learning|ai|deep learning|nlp|tensorflow|pytorch)\b"),
    ("Quality Assurance", r"\b(qa|software testing|sqa|selenium|manual testing)\b"),
    ("Sales & GTM", r"\b(sales|business development|gtm|client acquisition)\b"),
    ("Digital Marketing", r"\b(digital marketing|seo|sem|social media|content)\b"),
    ("Graphic Design", r"\b(figma|photoshop|illustrator|ui/ux|graphic design)\b"),
    ("Supply Chain", r"\b(supply chain|logistics|procurement|merchandising)\b"),
    ("Finance", r"\b(accounting|finance|audit|financial reporting|tally)\b"),
    ("Communication", r"\b(communication|presentation|english writing)\b"),
]


def clean_html_text(raw_html):
    """HTML → text that keeps headings and bullet lists (see jobpage.html_to_text)."""
    from .jobpage import html_to_text
    return html_to_text(raw_html)


def _old_clean_html_text(raw_html):
    if not raw_html:
        return ""
    text = re.sub(r"<style[^>]*>.*?</style>", "", raw_html, flags=re.S | re.I)
    text = re.sub(r"<script[^>]*>.*?</script>", "", text, flags=re.S | re.I)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"</p>", "\n\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def infer_job_type(title, text=""):
    blob = f"{title} {text}".lower()
    if INTERN_RX.search(blob):
        return "internship"
    if TRAINEE_RX.search(blob):
        return "trainee"
    return "full_time"


def infer_majors(title, text=""):
    blob = f"{title} {text}".lower()
    majors = []
    if any(k in blob for k in ["software", "developer", "frontend", "backend", "full-stack", "ml", "data", "qa", "engineer", "tech", "computer"]):
        majors.extend(["CSE", "EEE"])
    if any(k in blob for k in ["marketing", "sales", "business", "operations", "hr", "human resources", "finance", "mto", "management"]):
        majors.append("BBA")
    if any(k in blob for k in ["content", "writer", "copywriter", "english", "communications", "social media"]):
        majors.extend(["English", "BBA"])
    if any(k in blob for k in ["pharmaceutical", "pharma", "chemist", "qc officer", "clinical", "biotech"]):
        majors.append("Pharmacy")
    if any(k in blob for k in ["textile", "garments", "apparel", "merchandiser", "rmg"]):
        majors.extend(["Textile", "BBA"])
    return ",".join(list(dict.fromkeys(majors)))[:120]


def infer_salary(job_type, title, text=""):
    """BDT salary only when the posting states it — never a guessed "benchmark" (that would be invented information)."""
    blob = f"{title} {text}".lower()
    m = re.search(r"(?:৳|bdt|tk\.?|taka)?\s*(\d{2,3})[,\s]*(\d{3})\s*(?:-|to)?\s*(?:৳|bdt|tk\.?|taka)?\s*(\d{2,3})[,\s]*(\d{3})?", blob)
    if m:
        try:
            s_min = int(m.group(1) + m.group(2))
            s_max = int(m.group(3) + (m.group(4) or "000")) if m.group(3) else s_min + 10000
            if 8000 <= s_min <= 200000:
                return s_min, s_max
        except (ValueError, TypeError):
            pass

    return None, None


def extract_skills(title, text=""):
    blob = f"{title} {text}".lower()
    skills = []
    for skill_name, pattern in SKILL_PATTERNS:
        if re.search(pattern, blob, re.I):
            skills.append(skill_name)
    return skills[:5]  # empty when the posting names none — no made-up skills
