"""Employers hiring in Bangladesh through public ATS boards (found and checked 3 Dec 2026). Only their Bangladesh /
remote-from-Bangladesh jobs are imported (bd_only)."""
from django.db import migrations
from django.utils.text import slugify

# (match existing name, display name, ats, board slug, industry, website)
BOARDS = [
    ("Polygon Technology", "Polygon Technology", "smartrecruiters", "PolygonTechnology", "IT & Software", "https://polygontech.xyz"),
    ("Flyte Solutions", "Flyte Solutions Ltd", "smartrecruiters", "FlyteSolutionsLtd", "IT & Software", ""),
    ("Gotipath", "Gotipath", "smartrecruiters", "Gotipath", "Cloud & CDN", "https://gotipath.com"),
    ("Optimizely", "Optimizely Bangladesh", "smartrecruiters", "Optimizely", "IT & Software", "https://www.optimizely.com"),
    ("foodpanda", "foodpanda Bangladesh", "smartrecruiters", "DeliveryHero", "E-commerce & Delivery", "https://www.foodpanda.com.bd"),
    ("SNV", "SNV Bangladesh", "smartrecruiters", "SNV", "NGO / Development", "https://www.snv.org"),
    ("H&M", "H&M Group (Bangladesh production office)", "smartrecruiters", "HMGroup", "Garments / Apparel sourcing", "https://hmgroup.com"),
    ("Primark", "Primark (Bangladesh sourcing)", "smartrecruiters", "Primark", "Garments / Apparel sourcing", "https://www.primark.com"),
    ("Lesaffre", "Lesaffre Bangladesh", "smartrecruiters", "Lesaffre", "Food ingredients", "https://www.lesaffre.com"),
    ("Avery Dennison", "Avery Dennison Bangladesh", "smartrecruiters", "AveryDennison", "Garments trims & labels", "https://www.averydennison.com"),
    ("Field Nation", "Field Nation Bangladesh", "lever", "fieldnation", "IT & Software", "https://fieldnation.com"),
    ("Lalamove", "Lalamove", "lever", "lalamove", "Logistics", "https://www.lalamove.com"),
    ("Wing Assistant", "Wing Assistant", "lever", "getwingapp", "BPO / Remote staffing", "https://wingassistant.com"),
    ("Aleph", "Aleph Group (Bangladesh)", "lever", "aleph", "Digital advertising", "https://alephholding.com"),
    ("CIMMYT", "CIMMYT Bangladesh", "workable", "cimmyt-1", "Agriculture research", "https://www.cimmyt.org"),
    ("WaterAid", "WaterAid Bangladesh", "workable", "wateraid", "NGO / Development", "https://www.wateraid.org"),
    ("DFDL", "DFDL Bangladesh", "workable", "dfdl", "Law", "https://www.dfdl.com"),
]


def add(apps, schema_editor):
    Company = apps.get_model("jobs", "Company")
    for match, name, ats, slug, industry, site in BOARDS:
        c = Company.objects.filter(name__icontains=match).first()
        if c is None:
            base, n = slugify(name)[:150] or "company", 2
            s = base
            while Company.objects.filter(slug=s).exists():
                s, n = f"{base}-{n}", n + 1
            c = Company.objects.create(name=name, slug=s, industry=industry, website=site)
        c.ats, c.ats_slug, c.auto_import, c.bd_only = ats, slug, True, True
        if not c.industry:
            c.industry = industry
        if site and not c.website:
            c.website = site
        c.save()


class Migration(migrations.Migration):
    dependencies = [("jobs", "0016_bd_smartrecruiters_boards")]
    operations = [migrations.RunPython(add, migrations.RunPython.noop)]
