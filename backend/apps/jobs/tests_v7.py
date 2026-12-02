"""v7: official website via Wikidata (Bangladesh only), header-logo detection, 100 groups seeded."""
from unittest import mock

from django.test import TestCase

from . import ats as A
from . import wikidata
from .logos import icon_candidates
from .models import Company

SEARCH = {"search": [{"id": "Q1", "label": "Square Group"}, {"id": "Q2", "label": "Square Group"}]}
ENTS = {"entities": {
    "Q1": {"descriptions": {"en": {"value": "American tech company"}}, "claims": {"P856": [{"mainsnak": {"datavalue": {"value": "https://square.example"}}}]}},
    "Q2": {"descriptions": {"en": {"value": "conglomerate"}}, "claims": {
        "P17": [{"mainsnak": {"datavalue": {"value": {"id": "Q902"}}}}],
        "P856": [{"mainsnak": {"datavalue": {"value": "https://www.squaregroup.com"}}}]}},
}}


def fake_http(url, *a, **k):
    return (200, ENTS) if "wbgetentities" in url else (200, SEARCH)


class WikidataTests(TestCase):
    def test_picks_the_bangladeshi_entity(self):
        with mock.patch.object(A, "http", side_effect=fake_http):
            self.assertEqual(wikidata.find_official_site("Square Group"), "https://www.squaregroup.com")

    def test_no_bangladesh_match_returns_nothing(self):
        ents = {"entities": {"Q1": ENTS["entities"]["Q1"], "Q2": {"claims": {}}}}
        with mock.patch.object(A, "http", side_effect=lambda u, *a, **k: (200, ents) if "wbgetentities" in u else (200, SEARCH)):
            self.assertEqual(wikidata.find_official_site("Square Group"), "")

    def test_fill_missing_websites_marks_lookup(self):
        c = Company.objects.create(name="Square Group Test")
        with mock.patch.object(wikidata, "find_official_site", return_value="https://www.squaregroup.com"):
            found = wikidata.fill_missing_websites(limit=500)
        c.refresh_from_db()
        self.assertEqual(c.website, "https://www.squaregroup.com")
        self.assertIsNotNone(c.website_lookup_at)
        self.assertTrue(found)


class LogoAndSeedTests(TestCase):
    def test_header_logo_img_is_a_candidate_but_not_partner_logos(self):
        html = '<img src="/img/partners/logo-x.png" class="partner"><img class="site-logo" src="/assets/logo.svg" alt="Acme">'
        self.assertEqual(icon_candidates("https://acme.com.bd/", html)[0], "https://acme.com.bd/assets/logo.svg")

    def test_groups_seeded(self):
        names = set(Company.objects.values_list("name", flat=True))
        for n in ("Bashundhara Group", "Meghna Group of Industries", "Robintex Group", "Mir Group"):
            self.assertIn(n, names)
        self.assertEqual(Company.objects.get(name="Square Group").website, "https://www.squaregroup.com")


class CategoryLabelTests(TestCase):
    def test_job_category_label(self):
        from rest_framework.test import APIClient
        from .models import Job
        c = Company.objects.create(name="Cat Co", industry="Retail")
        Job.objects.create(company=c, title="Delivery Rider")
        Job.objects.create(company=c, title="Junior Python Developer")
        Job.objects.create(company=c, title="Store Assistant")
        got = {j["title"]: j["category"]["id"] for j in APIClient().get(f"/api/jobs/?company={c.slug}").json()["jobs"]}
        self.assertEqual(got, {"Delivery Rider": "delivery", "Junior Python Developer": "it", "Store Assistant": "business"})


class LogoServingTests(TestCase):
    def test_logo_saved_in_db_and_served(self):
        import io
        from PIL import Image
        from rest_framework.test import APIClient
        from .logos import fetch_real_logo, logo_url
        buf = io.BytesIO(); Image.new("RGB", (180, 180), "red").save(buf, "PNG")
        c = Company.objects.create(name="Logo Co", website="https://logo.example.com")
        fake = lambda url: (b"<html><link rel='apple-touch-icon' href='/a.png'></html>", "text/html") if url.endswith(".com") else (buf.getvalue(), "image/png")
        self.assertTrue(fetch_real_logo(c, fetch=fake))
        c.refresh_from_db()
        self.assertEqual(c.logo_mime, "image/png")
        self.assertTrue(logo_url(c).startswith("/api/jobs/logo/logo-co/"))
        r = APIClient().get("/api/jobs/logo/logo-co/")
        self.assertEqual((r.status_code, r["Content-Type"]), (200, "image/png"))
        self.assertIn("sandbox", r["Content-Security-Policy"])
        self.assertEqual(APIClient().get("/api/jobs/logo/nope/").status_code, 404)


class V9Tests(TestCase):
    def test_social_sites_never_used_for_logos(self):
        from .logos import logo_url, own_site
        c = Company.objects.create(name="Li Only", website="https://www.linkedin.com/company/li-only")
        self.assertEqual(own_site(c.website), "")
        self.assertEqual(logo_url(c), "")
        c2 = Company.objects.create(name="Own Site", website="https://own.com.bd")
        self.assertEqual(own_site(c2.website), "https://own.com.bd")
        self.assertEqual(logo_url(c2), "")  # nothing downloaded yet → initials
        c2.logo_blob = b"x"; c2.save()
        self.assertEqual(logo_url(c2), "/api/jobs/logo/own-site/?v=1")

    def test_missing_logo_404_starts_background_fetch(self):
        from rest_framework.test import APIClient
        Company.objects.create(name="Bg Co", website="https://bg.com.bd")
        with mock.patch("apps.jobs.logos.fetch_in_background") as bg:
            r = APIClient().get("/api/jobs/logo/bg-co/")
        self.assertEqual(r.status_code, 404)
        bg.assert_called_once()

    def test_govt_category(self):
        from rest_framework.test import APIClient
        from .models import Job
        gov = Company.objects.get(name="Bangladesh Bank")
        Job.objects.create(company=gov, title="Assistant Director")
        r = APIClient().get("/api/jobs/?cat=govt").json()
        self.assertEqual([j["category"]["id"] for j in r["jobs"]], ["govt"])
        self.assertTrue(Company.objects.filter(name="Nascenia").exists())


class DirectoryTests(TestCase):
    def test_directory_counts_match_filter(self):
        from django.core.cache import cache
        from rest_framework.test import APIClient
        from .models import Job
        cache.clear()
        c = Company.objects.create(name="Dir Co", industry="Retail")
        Job.objects.create(company=c, title="Junior Software Engineer", location="Dhaka")
        Job.objects.create(company=c, title="Delivery Rider", location="Chittagong")
        Job.objects.create(company=c, title="Data Entry Operator", location="Sylhet")
        d = APIClient().get("/api/jobs/categories/").json()
        by = {x["id"]: x["count"] for x in d["categories"]}
        self.assertEqual((by["it"], by["delivery"], by["data_entry"]), (1, 1, 1))
        self.assertGreaterEqual(d["stats"]["live_jobs"], 3)
        divs = {x["name"]: x["count"] for x in d["divisions"]}
        self.assertEqual((divs["Chattogram"], divs["Sylhet"]), (1, 1))
        r = APIClient().get("/api/jobs/?cat=it").json()
        self.assertEqual([j["title"] for j in r["jobs"]], ["Junior Software Engineer"])
        r = APIClient().get("/api/jobs/?division=Chattogram").json()
        self.assertEqual([j["title"] for j in r["jobs"]], ["Delivery Rider"])


class GarmentsAgroTests(TestCase):
    def test_industry_beats_general_titles(self):
        from .categories import categorize, LABELS
        from .models import Job
        g = Company.objects.create(name="Ha-Meem Knit Composite", industry="Garments")
        a = Company.objects.create(name="Kazi Farms Poultry", industry="Agro")
        i = Company.objects.create(name="Some Software Ltd", industry="IT")
        j = lambda c, t: Job(company=c, title=t)
        self.assertEqual(categorize(j(g, "Production Officer")), "textile")
        self.assertEqual(categorize(j(g, "Executive")), "textile")
        self.assertEqual(categorize(j(g, "Accounts Officer")), "accounting")  # a real function stays itself
        self.assertEqual(categorize(j(a, "Sales Officer")), "agriculture")
        self.assertEqual(categorize(j(i, "Sewing Machine Operator")), "textile")
        self.assertEqual(categorize(j(i, "Hatchery Technician")), "agriculture")
        self.assertEqual(categorize(j(i, "Veterinary Doctor (DVM)")), "agriculture")
        self.assertEqual(LABELS["textile"][0], "Garments Industry")
