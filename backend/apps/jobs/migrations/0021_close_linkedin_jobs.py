"""Close jobs the removed LinkedIn guest scraper had saved (LinkedIn's User Agreement §8.2 forbids scraping)."""
from django.db import migrations


def close(apps, schema_editor):
    apps.get_model("jobs", "Job").objects.filter(source_url__icontains="linkedin.com/jobs").update(is_active=False)


class Migration(migrations.Migration):
    dependencies = [("jobs", "0020_listed_employer_websites_logos")]
    operations = [migrations.RunPython(close, migrations.RunPython.noop)]
