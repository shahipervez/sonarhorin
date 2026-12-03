"""Add Bangladesh IT firms / tech startups and government employers (data/it_and_govt.csv).
Same rules as 0010: existing companies (normalised name) are left alone; logos come from each organisation's own site."""
import csv
import re
from pathlib import Path

from django.db import migrations
from django.utils.text import slugify

DATA = Path(__file__).resolve().parent.parent / "data" / "it_and_govt.csv"
PALETTE = ["#2563EB", "#16A34A", "#DC2626", "#9333EA", "#EA580C", "#0891B2", "#DB2777", "#CA8A04", "#4F46E5", "#059669"]
NOISE = re.compile(r"\b(limited|ltd|plc|bangladesh|group|of|industries|the|technologies|technology)\b|[^a-z0-9]", re.I)


def key(name):
    return NOISE.sub("", name.lower())


def seed(apps, schema_editor):
    Company = apps.get_model("jobs", "Company")
    have = {key(n): pk for pk, n in Company.objects.values_list("pk", "name")}
    with DATA.open(encoding="utf-8") as f:
        for i, row in enumerate(csv.DictReader(f)):
            k = key(row["name"])
            if k in have:
                c = Company.objects.get(pk=have[k])
                if row["category"].startswith("Government") and "Government" not in (c.industry or ""):
                    c.industry = row["category"]
                    c.save(update_fields=["industry"])
                continue
            base = slugify(row["name"])[:150] or f"company-{i}"
            slug, n = base, 2
            while Company.objects.filter(slug=slug).exists():
                slug, n = f"{base}-{n}", n + 1
            c = Company.objects.create(name=row["name"], slug=slug, industry=row["category"], website=row["website"],
                                       color=PALETTE[i % len(PALETTE)], city="Dhaka", ats="careerpage", auto_import=True)
            have[k] = c.pk


class Migration(migrations.Migration):
    dependencies = [("jobs", "0012_remove_invented_jobs_and_drawn_logos")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
