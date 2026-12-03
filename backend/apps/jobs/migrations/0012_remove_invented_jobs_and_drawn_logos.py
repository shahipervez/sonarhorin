"""Authentic data only.

* Jobs created by the old `seed_real_corporate_openings` command (external_id "corp_…") were written by hand:
  their salaries, deadlines and descriptions were not taken from the companies. They are deleted.
* Company.logo values that point at drawn look-alike SVGs (or at files that no longer exist on an ephemeral disk) are
  cleared. Real logos are downloaded again from each company's own website into the database (logo_blob).
"""
from django.db import migrations


def clean(apps, schema_editor):
    Job = apps.get_model("jobs", "Job")
    Company = apps.get_model("jobs", "Company")
    Job.objects.filter(external_id__startswith="corp_").delete()
    Company.objects.filter(logo_blob__isnull=True).exclude(logo="").update(logo="", logo_source="")


class Migration(migrations.Migration):
    dependencies = [("jobs", "0011_company_logo_blob")]
    operations = [migrations.RunPython(clean, migrations.RunPython.noop)]
