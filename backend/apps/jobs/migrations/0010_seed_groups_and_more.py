"""Add Bangladesh's 100 business groups + more employers (data/*.csv). Existing companies (same name, ignoring
'Ltd', 'PLC', 'Group'…) are left alone; a website is only filled where it was known for certain. The rest get
their official website from Wikidata and their real logo from that site via the scheduler (wikidata.py)."""
import csv
import re
from pathlib import Path

from django.db import migrations
from django.utils.text import slugify

DATA = Path(__file__).resolve().parent.parent / "data"
PALETTE = ["#2563EB", "#16A34A", "#DC2626", "#9333EA", "#EA580C", "#0891B2", "#DB2777", "#CA8A04", "#4F46E5", "#059669"]
NOISE = re.compile(r"\b(limited|ltd|plc|bangladesh|group|of|industries|the)\b|[^a-z0-9]", re.I)


def key(name):
    return NOISE.sub("", name.lower())


def seed(apps, schema_editor):
    Company = apps.get_model("jobs", "Company")
    have = {key(n): pk for pk, n in Company.objects.values_list("pk", "name")}
    i = 0
    for fname in ("groups_100.csv", "companies_more.csv"):
        with (DATA / fname).open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                k = key(row["name"])
                if k in have:
                    c = Company.objects.get(pk=have[k])
                    if not c.website and row["website"]:
                        c.website = row["website"]
                        c.save(update_fields=["website"])
                    continue
                base = slugify(row["name"])[:150] or f"company-{i}"
                slug, n = base, 2
                while Company.objects.filter(slug=slug).exists():
                    slug, n = f"{base}-{n}", n + 1
                c = Company.objects.create(name=row["name"], slug=slug, industry=row["category"], website=row["website"] or "",
                                           color=PALETTE[i % len(PALETTE)], city="Dhaka", ats="careerpage", auto_import=True)
                have[k] = c.pk
                i += 1


class Migration(migrations.Migration):
    dependencies = [("jobs", "0009_company_website_lookup")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
