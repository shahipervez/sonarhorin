from django.db import migrations


def _remove(apps, schema_editor):
    """'Citibank N.A. Bangladesh' (companies_more.csv) duplicated 'Citi Bangladesh': same Workday site, so every Citi job
    was listed twice. Keep 'Citi Bangladesh'; drop the duplicate only while nobody applied through it."""
    Company = apps.get_model("jobs", "Company")
    JobApplication = apps.get_model("jobs", "JobApplication")
    dup = Company.objects.filter(slug="citibank-na-bangladesh").first()
    if dup and Company.objects.filter(slug="citi-bangladesh").exists() and not JobApplication.objects.filter(job__company=dup).exists():
        dup.jobs.all().delete()
        dup.delete()


class Migration(migrations.Migration):
    dependencies = [("jobs", "0023_company_linkedin_jobs_url")]
    operations = [migrations.RunPython(_remove, migrations.RunPython.noop)]
