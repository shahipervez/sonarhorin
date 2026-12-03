"""Two Bangladeshi employers that publish their openings on public SmartRecruiters boards (found 3 Dec 2026)."""
from django.db import migrations
from django.utils.text import slugify

BOARDS = [
    ("Bondstein Technologies Ltd", "BondsteinTechnologiesLtd", "IT & IoT", "https://bondstein.com"),
    ("Bolstar", "BolstarCareer", "Retail", ""),
]


def add(apps, schema_editor):
    Company = apps.get_model("jobs", "Company")
    for name, slug, industry, site in BOARDS:
        c = Company.objects.filter(name__iexact=name).first()
        if c is None:
            base, n = slugify(name)[:150], 2
            s = base
            while Company.objects.filter(slug=s).exists():
                s, n = f"{base}-{n}", n + 1
            c = Company.objects.create(name=name, slug=s, industry=industry, website=site)
        if not c.ats_slug:
            c.ats, c.ats_slug, c.auto_import = "smartrecruiters", slug, True
            c.save(update_fields=["ats", "ats_slug", "auto_import"])


class Migration(migrations.Migration):
    dependencies = [("jobs", "0015_company_about_company_verified_job_posted_by_and_more")]
    operations = [migrations.RunPython(add, migrations.RunPython.noop)]
