"""v6: permitted job feeds, category/company filters, real logo URLs, featured companies without demo rows."""
from unittest import mock

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from . import ats as A
from . import feeds
from .logos import logo_url
from .models import Company, Job, JobFeed

RSS = """<?xml version="1.0"?><rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/"><channel><title>Jobs</title>
<item><title>Junior Accountant at Acme Foods Ltd</title><link>https://jobs.example.com/1</link><guid>1</guid>
<description>&lt;p&gt;Fresh graduates welcome.&lt;/p&gt;</description><pubDate>Fri, 27 Nov 2026 10:00:00 +0600</pubDate></item>
<item><title>Head of Finance</title><dc:creator>Acme Foods Ltd</dc:creator><link>https://jobs.example.com/2</link><guid>2</guid>
<description>Minimum 10 years of experience.</description></item>
<item><title>Sales Executive</title><dc:creator>Beta Retail</dc:creator><location>Dubai, UAE</location><link>https://jobs.example.com/3</link><guid>3</guid></item>
</channel></rss>"""
JSONFEED = {"version": "https://jsonfeed.org/version/1.1", "items": [
    {"id": "a", "title": "Graduate Trainee", "url": "https://jobs.example.com/a", "content_text": "No experience needed",
     "_job": {"company": "Gamma Bank", "location": "Dhaka"}}]}


@override_settings(ANTHROPIC_API_KEY="")
class FeedTests(TestCase):
    def test_needs_permission(self):
        f = JobFeed.objects.create(name="Bdjobs", url="https://feeds.example.com/rss")
        with mock.patch.object(A, "http") as h:
            s = feeds.import_feed(f)
        h.assert_not_called()
        self.assertIn("permission", s["error"])

    def test_rss_import_rules(self):
        f = JobFeed.objects.create(name="NextJobz", url="https://feeds.example.com/rss", permission_confirmed=True)
        with mock.patch.object(A, "http", return_value=(200, RSS)):
            s = feeds.import_feed(f)
        self.assertEqual((s["created"], s["skipped"]), (2, 1), s)  # non-BD skipped; senior kept
        j = Job.objects.get(title="Junior Accountant")
        self.assertEqual((j.title, j.company.name, j.apply_url), ("Junior Accountant", "Acme Foods Ltd", "https://jobs.example.com/1"))
        # item gone from the feed → job closed
        with mock.patch.object(A, "http", return_value=(200, "<rss><channel></channel></rss>")):
            s2 = feeds.import_feed(f)
        self.assertEqual(s2["closed"], 2)

    def test_json_feed(self):
        f = JobFeed.objects.create(name="Uni", url="https://feeds.example.com/feed.json", permission_confirmed=True)
        with mock.patch.object(A, "http", return_value=(200, JSONFEED)):
            s = feeds.import_feed(f)
        self.assertEqual(s["created"], 1)
        self.assertEqual(Job.objects.get().company.name, "Gamma Bank")


class FilterAndLogoTests(TestCase):
    def setUp(self):
        self.a = Company.objects.create(name="Acme Soft", website="https://www.acme.com.bd", industry="IT")
        self.b = Company.objects.create(name="Shop Co", industry="Retail")
        Company.objects.create(name="Old Co (demo)", website="https://old.example")
        Job.objects.create(company=self.a, title="Junior Software Engineer")
        Job.objects.create(company=self.b, title="Sales Executive")

    def test_category_matches_keywords(self):
        r = APIClient().get("/api/jobs/?cat=it").json()
        self.assertEqual([j["title"] for j in r["jobs"]], ["Junior Software Engineer"])
        r = APIClient().get("/api/jobs/?cat=marketing").json()
        self.assertEqual([j["title"] for j in r["jobs"]], ["Sales Executive"])

    def test_company_filter(self):
        r = APIClient().get(f"/api/jobs/?company={self.b.slug}").json()
        self.assertEqual(r["count"], 1)

    def test_logo_url_uses_real_site_icon(self):
        self.assertEqual(logo_url(self.a), "")  # own site but not downloaded yet → initials, no broken <img>
        self.a.logo_blob = b"\x89PNG"; self.a.save()
        self.assertEqual(logo_url(self.a), "/api/jobs/logo/acme-soft/?v=4")
        self.assertEqual(logo_url(self.b), "")

    def test_featured_lists_real_companies_only(self):
        names = [c["name"] for c in APIClient().get("/api/jobs/companies/featured/").json()]
        self.assertIn("Acme Soft", names)
        self.assertNotIn("Old Co (demo)", names)
