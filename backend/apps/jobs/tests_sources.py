"""v5: more public job sources (SmartRecruiters, Ashby, Recruitee, own careers page JSON-LD) + live dashboard. HTTP mocked."""
import json
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from . import ats, scheduler
from .models import Company, Job, JobApplication


def router(routes):
    def fake(url, *a, **kw):
        for key, val in routes.items():
            if key in url:
                return val
        return (404, "")
    return fake


ASHBY = {"jobs": [
    {"id": "a1", "title": "Graduate Data Analyst", "location": "Remote", "secondaryLocations": [{"location": "Dhaka, Bangladesh"}],
     "isRemote": True, "descriptionPlain": "New graduates welcome.", "publishedAt": "2026-11-25T08:00:00Z",
     "employmentType": "FullTime", "jobUrl": "https://jobs.ashbyhq.com/acme/a1", "applyUrl": "https://jobs.ashbyhq.com/acme/a1/application"},
    {"id": "a2", "title": "Hidden role", "location": "Dhaka", "isListed": False},
]}
RECRUITEE = {"offers": [
    {"id": 7, "title": "QA Intern", "city": "Dhaka", "country": "Bangladesh", "status": "published", "description": "<p>Learn testing</p>",
     "requirements": "", "careers_apply_url": "https://acme.recruitee.com/o/qa-intern/c/new", "published_at": "2026-11-26 10:00:00 UTC",
     "employment_type_code": "internship"},
    {"id": 8, "title": "Head of Sales", "city": "Dhaka", "country": "Bangladesh", "status": "published",
     "description": "<p>Minimum 8 years of experience.</p>", "careers_apply_url": "https://acme.recruitee.com/o/hos"},
]}
SR_LIST = {"content": [
    {"id": "111", "name": "Trainee Engineer", "releasedDate": "2026-11-24T00:00:00Z", "location": {"city": "Dhaka", "country": "bd", "fullLocation": "Dhaka, Bangladesh"},
     "experienceLevel": {"id": "entry_level"}, "typeOfEmployment": {"label": "Full-time"}},
    {"id": "222", "name": "Director", "location": {"fullLocation": "Dhaka, Bangladesh"}, "experienceLevel": {"id": "director"}},
]}
SR_DETAIL = {"jobAd": {"sections": {"jobDescription": {"text": "<p>Fresh graduates.</p>"}}}, "applyUrl": "https://jobs.smartrecruiters.com/acme/111"}
LD = {"@context": "https://schema.org", "@type": "JobPosting", "title": "Junior Accountant", "datePosted": "2026-11-27",
      "validThrough": "2099-01-01", "employmentType": "FULL_TIME", "description": "<p>For fresh graduates.</p>",
      "identifier": {"@type": "PropertyValue", "value": "ACC-1"},
      "jobLocation": {"@type": "Place", "address": {"addressLocality": "Dhaka", "addressCountry": "BD Bangladesh"}},
      "url": "https://acme.com.bd/careers/junior-accountant"}
EXPIRED = {**LD, "title": "Old job", "validThrough": "2020-01-01", "identifier": "OLD"}
CAREERS = "<html><a href='/careers/junior-accountant'>Junior Accountant</a></html>"
DETAIL = f"<html><script type='application/ld+json'>{json.dumps({'@graph': [LD, EXPIRED]})}</script></html>"


@override_settings(ANTHROPIC_API_KEY="")
class MoreSourcesTests(TestCase):
    def test_ashby(self):
        c = Company.objects.create(name="Ashby Co", ats="ashby", ats_slug="acme", auto_import=True)
        with mock.patch.object(ats, "http", side_effect=router({"ashbyhq": (200, ASHBY)})):
            s = ats.import_company(c)
        self.assertEqual(s["created"], 1)
        j = Job.objects.get(company=c)
        self.assertEqual((j.external_id, j.location), ("ab:a1", "Dhaka, Bangladesh"))

    def test_recruitee_skips_senior(self):
        c = Company.objects.create(name="Rec Co", ats="recruitee", ats_slug="acme", auto_import=True)
        with mock.patch.object(ats, "http", side_effect=router({"recruitee": (200, RECRUITEE)})):
            s = ats.import_company(c)
        self.assertEqual((s["created"], s["skipped"]), (2, 0))  # senior kept; the Fresher-only filter hides it
        self.assertIn("internship", list(Job.objects.filter(company=c).values_list("job_type", flat=True)))
        self.assertEqual(Job.objects.filter(company=c, experience_max_years__gt=1).count(), 1)

    def test_smartrecruiters_detail_and_levels(self):
        c = Company.objects.create(name="SR Co", ats="smartrecruiters", ats_slug="acme", auto_import=True)
        with mock.patch.object(ats, "http", side_effect=router({"postings/111": (200, SR_DETAIL), "postings?": (200, SR_LIST)})):
            s = ats.import_company(c)
        self.assertEqual(s["created"], 1)
        j = Job.objects.get(company=c)
        self.assertIn("Fresh graduates", j.description)
        self.assertEqual(j.apply_url, "https://jobs.smartrecruiters.com/acme/111")

    def test_careers_page_jsonld_follows_links_and_drops_expired(self):
        c = Company.objects.create(name="Page Co", ats="careerpage", careers_url="https://acme.com.bd/careers", auto_import=True)
        routes = {"robots.txt": (200, "User-agent: *\nDisallow: /admin"), "/careers/junior-accountant": (200, DETAIL), "/careers": (200, CAREERS)}
        with mock.patch.object(ats, "http", side_effect=router(routes)):
            s = ats.import_company(c)
        self.assertEqual(s["created"], 1, s)
        j = Job.objects.get(company=c)
        self.assertEqual(j.title, "Junior Accountant")
        self.assertTrue(j.external_id.startswith("cp:"))
        self.assertEqual(c.__class__.objects.get(pk=c.pk).import_error, "")

    def test_careers_page_respects_robots(self):
        c = Company.objects.create(name="Blocked Co", ats="careerpage", careers_url="https://acme.com.bd/careers", auto_import=True)
        routes = {"robots.txt": (200, "User-agent: *\nDisallow: /"), "/careers": (200, DETAIL)}
        with mock.patch.object(ats, "http", side_effect=router(routes)):
            s = ats.import_company(c)
        self.assertEqual(s["created"], 0)
        self.assertIn("robots.txt", s["error"])

    def test_import_all_picks_careerpage_without_slug(self):
        Company.objects.create(name="Page Co", ats="careerpage", careers_url="https://acme.com.bd/careers", auto_import=True)
        Company.objects.create(name="No slug", ats="lever", auto_import=True)
        with mock.patch.object(ats, "import_company", side_effect=lambda c: {"company": c.name}) as m:
            names = [x["company"] for x in ats.import_all()]
        self.assertIn("Page Co", names)
        self.assertNotIn("No slug", names)

    @mock.patch.dict("os.environ", {"ENABLE_LINKEDIN_GUEST_SCRAPER": "0"})
    def test_linkedin_can_be_switched_off(self):
        stats = {"created": 0, "updated": 0}
        scheduler._maybe_linkedin(stats)
        self.assertEqual(stats["linkedin"], "off")


@override_settings(ANTHROPIC_API_KEY="")
class LiveDashboardTests(TestCase):
    def test_live_payload(self):
        u = get_user_model().objects.create_user(email="live@example.com", password="Str0ng!pass-word", full_name="Live User")
        co = Company.objects.create(name="Live Co")
        j = Job.objects.create(company=co, title="Fresh Dev", job_type="internship")
        JobApplication.objects.create(user=u, job=j, channel="portal", status="needs_action")
        c = APIClient()
        self.assertEqual(c.get("/api/jobs/live/").status_code, 401)
        c.force_authenticate(u)
        r = c.get("/api/jobs/live/?since=2000-01-01T00:00:00Z").json()
        self.assertGreaterEqual(r["jobs"]["interns"], 1)
        self.assertEqual(r["applications"]["counts"], {"needs_action": 1})
        self.assertTrue(any(e["kind"] == "application" for e in r["feed"]))
        self.assertGreaterEqual(r["fresh"], 2)


WD_LIST = {"total": 2, "jobPostings": [
    {"title": "Graduate Trainee", "externalPath": "/job/Dhaka/Graduate-Trainee_R1", "locationsText": "Dhaka, Bangladesh", "bulletFields": ["R1"]},
    {"title": "Sales Lead", "externalPath": "/job/London/Sales_R2", "locationsText": "London", "bulletFields": ["R2"]}]}
WD_DETAIL = {"jobPostingInfo": {"jobDescription": "<p>Fresh graduates welcome.</p>", "location": "Dhaka, Bangladesh",
                                "startDate": "2026-11-20", "externalUrl": "https://acme.wd3.myworkdayjobs.com/Careers/job/Dhaka/Graduate-Trainee_R1"}}


@override_settings(ANTHROPIC_API_KEY="")
class DiscoveryTests(TestCase):
    def test_discovers_workday_from_careers_page_then_imports(self):
        c = Company.objects.create(name="Acme MNC", website="https://acme.com", careers_url="https://acme.com/careers", ats="careerpage", auto_import=True)
        routes = {"robots.txt": (200, "User-agent: *\nAllow: /"),
                  "/wday/cxs/acme/Careers/job/": (200, WD_DETAIL), "/wday/cxs/acme/Careers/jobs": (200, WD_LIST),
                  "acme.com/careers": (200, '<a href="https://acme.wd3.myworkdayjobs.com/en-US/Careers">Open roles</a>')}
        with mock.patch.object(ats, "http", side_effect=router(routes)):
            s = ats.import_company(c)
        c.refresh_from_db()
        self.assertEqual((c.ats, c.ats_slug), ("workday", "acme/wd3/Careers"))
        self.assertEqual(s["created"], 1, s)
        j = Job.objects.get(company=c)
        self.assertTrue(j.external_id.startswith("wd:"))
        self.assertIn("myworkdayjobs.com", j.apply_url)

    def test_discovers_greenhouse_link_on_homepage(self):
        c = Company(name="Tech BD", website="https://techbd.com")
        page = '<nav><a href="/about">About</a><a href="https://job-boards.greenhouse.io/techbd">Careers</a></nav>'
        with mock.patch.object(ats, "http", side_effect=router({"robots.txt": (404, ""), "techbd.com": (200, page)})):
            c.save()
            self.assertEqual(ats.discover(c), ("greenhouse", "techbd"))

    @mock.patch.dict("os.environ", {"RELIEFWEB_APPNAME": "sonarhorin-test"})
    def test_reliefweb_ngo_jobs(self):
        data = {"data": [
            {"id": 1, "fields": {"title": "Programme Officer (Entry)", "body": "Fresh graduates", "source": [{"name": "Save the Children"}],
                                 "experience": [{"name": "0-2 years"}], "city": [{"name": "Cox's Bazar"}], "date": {"created": "2026-11-25T00:00:00+00:00", "closing": "2099-01-01T00:00:00+00:00"},
                                 "url_alias": "https://reliefweb.int/job/1/programme-officer"}},
            {"id": 2, "fields": {"title": "Country Director", "source": [{"name": "Save the Children"}], "experience": [{"name": "10+ years"}]}}]}
        with mock.patch.object(ats, "http", return_value=(200, data)):
            s = ats.import_reliefweb()
        self.assertEqual((s["created"], s["skipped"]), (1, 1))
        j = Job.objects.get(external_id="rw:1")
        self.assertEqual((j.company.name, j.location), ("Save the Children", "Cox's Bazar"))


class NoDemoTests(TestCase):
    def test_real_site_has_100_employers_and_no_demo(self):
        self.assertFalse(Company.objects.filter(name__endswith="(demo)").exists())
        self.assertGreaterEqual(Company.objects.filter(auto_import=True).count(), 100)
        self.assertTrue(Company.objects.filter(name="Unilever Bangladesh", ats="careerpage", bd_only=True).exists())


class NextJobzTests(TestCase):
    SITEMAP = """<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
    <url><loc>https://nextjobz.com.bd/jobs/territory-sales-manager-dhaka-IJOB202680815</loc><lastmod>2026-11-30T07:32:34.457Z</lastmod></url>
    <url><loc>https://nextjobz.com.bd/jobs/junior-accounts-officer-chattogram-IJOB202680900</loc><lastmod>2026-11-30T07:32:34.457Z</lastmod></url>
    <url><loc>https://nextjobz.com.bd/about</loc></url></urlset>"""
    PAGE1 = """<html><head><title>Territory Sales Manager at Akij Food &amp; Beverage ltd – Dhaka | NextJobz</title></head>
    <body><h1>Territory Sales Manager</h1><p>Experience: 3 to 5 years in FMCG sales.</p><p>Application Deadline: 6 Dec, 2099</p></body></html>"""
    PAGE2 = """<html><head><script type="application/ld+json">{"@type":"JobPosting","title":"Junior Accounts Officer",
    "hiringOrganization":{"name":"Abul Khair Group"},"jobLocation":{"address":{"addressLocality":"Chattogram","addressCountry":"BD"}},
    "validThrough":"2099-01-10","datePosted":"2026-11-29"}</script><title>x</title></head><body>Freshers are welcome. Excel, Tally.</body></html>"""

    def fake(self, robots="User-agent: *\nAllow: /\nDisallow: /search\nDisallow: /api/\n"):
        calls = []
        def fetch(url, **kw):
            calls.append(url)
            if url.endswith("/robots.txt"):
                return 200, robots
            if url.endswith("sitemap-job-details.xml"):
                return 200, self.SITEMAP
            if "IJOB202680815" in url:
                return 200, self.PAGE1
            if "IJOB202680900" in url:
                return 200, self.PAGE2
            return 404, ""
        return fetch, calls

    def test_imports_facts_only_and_links_back(self):
        from .nextjobz import import_nextjobz
        from .models import Job
        from unittest import mock
        fetch, calls = self.fake()
        with mock.patch("apps.jobs.jobpage.find_apply_email", return_value=""):
            s = import_nextjobz(fetch=fetch, sleep=lambda s: None)
        self.assertEqual((s["listed"], s["created"]), (2, 0))  # no "send your CV to …" → not on Sonarhorin
        fetch, calls = self.fake()
        from .models import Job as J
        J.objects.filter(external_id__startswith="nj:").delete()
        with mock.patch("apps.jobs.jobpage.find_apply_email", return_value="hr@employer.com.bd"):
            s = import_nextjobz(fetch=fetch, sleep=lambda s: None)
        self.assertEqual((s["listed"], s["created"]), (2, 2))
        a = Job.objects.get(external_id="nj:IJOB202680815")
        self.assertEqual((a.title, a.company.name, a.location), ("Territory Sales Manager", "Akij Food & Beverage ltd", "Dhaka"))
        self.assertEqual((a.experience_max_years, a.experience_stated, a.description), (3, True, ""))
        self.assertEqual(str(a.deadline), "2099-12-06")
        self.assertTrue(a.apply_url.startswith("https://nextjobz.com.bd/jobs/"))
        self.assertEqual(a.effective_channel(), "email")
        b = Job.objects.get(external_id="nj:IJOB202680900")
        self.assertEqual((b.company.name, b.experience_max_years, b.experience_stated), ("Abul Khair Group", 0, True))
        self.assertIn("Chattogram", b.location)
        # second run: nothing new fetched, job that left the sitemap is closed
        self.SITEMAP = self.SITEMAP.replace("IJOB202680900", "IJOB000000001")
        fetch, calls = self.fake()
        s = import_nextjobz(fetch=fetch, sleep=lambda s: None)
        self.assertEqual(s["closed"], 1)
        self.assertFalse(Job.objects.get(external_id="nj:IJOB202680900").is_active)

    def test_respects_robots_and_switch(self):
        import os
        from unittest import mock
        from .nextjobz import import_nextjobz
        fetch, calls = self.fake(robots="User-agent: *\nDisallow: /\n")
        s = import_nextjobz(fetch=fetch, sleep=lambda s: None)
        self.assertIn("robots", s["error"])
        self.assertFalse(any("IJOB" in c for c in calls))
        with mock.patch.dict(os.environ, {"ENABLE_NEXTJOBZ": "0"}):
            self.assertIn("off", import_nextjobz(fetch=fetch)["error"])

    def test_unstated_experience_is_not_claimed(self):
        from .nextjobz import parse_job_page
        info = parse_job_page("<title>Sous Chef at Zen Restaurant – Dhaka | NextJobz</title><body>Cook great food.</body>")
        self.assertEqual((info["title"], info["company"], info["stated"]), ("Sous Chef", "Zen Restaurant", False))


class RemoteBoardsTests(TestCase):
    def feed(self, cursor=""):
        jobs = [
            {"title": "Junior Frontend Developer", "companyName": "Acme Remote", "locationRestrictions": [], "seniority": ["Entry-level"],
             "applicationLink": "https://himalayas.app/companies/acme/jobs/junior-frontend?utm_source=api", "guid": "https://himalayas.app/companies/acme/jobs/junior-frontend",
             "pubDate": 1764547200, "expiryDate": 4102444800, "excerpt": "React, TypeScript", "employmentType": "Full Time"},
            {"title": "Senior Data Engineer", "companyName": "US Only Co", "locationRestrictions": [{"alpha2": "US", "name": "United States"}],
             "seniority": ["Senior"], "applicationLink": "https://himalayas.app/companies/usonly/jobs/sde", "guid": "https://himalayas.app/companies/usonly/jobs/sde",
             "pubDate": 1764547200, "expiryDate": 4102444800, "excerpt": "Spark", "employmentType": "Full Time"},
            {"title": "Support Agent", "companyName": "BD Friendly", "locationRestrictions": [{"alpha2": "BD", "name": "Bangladesh"}, {"alpha2": "IN", "name": "India"}],
             "applicationLink": "https://himalayas.app/companies/bdf/jobs/support", "guid": "https://himalayas.app/companies/bdf/jobs/support",
             "pubDate": 1764547200, "expiryDate": 1000000000, "excerpt": "", "employmentType": "Full Time"},
        ]
        return {"jobs": jobs, "nextCursor": ""}

    def test_himalayas_keeps_bd_open_jobs_with_link_back(self):
        from unittest import mock
        import os
        from .models import Job
        from .remote_boards import import_himalayas
        fetch = lambda url, **kw: (200, self.feed())
        with mock.patch.dict(os.environ, {"MIN_OPEN_JOBS": "0"}):
            s = import_himalayas(fetch=fetch, sleep=lambda s: None)
        self.assertEqual(s["created"], 1)  # US-only skipped (enough jobs), expired BD job skipped
        j = Job.objects.get()
        self.assertEqual((j.title, j.location, j.experience_max_years, j.experience_stated), ("Junior Frontend Developer", "Remote · Worldwide", 0, True))
        self.assertTrue(j.apply_url.startswith("https://himalayas.app/companies/acme/jobs/junior-frontend"))
        from .serializers import JobSerializer
        self.assertEqual(JobSerializer(j, context={"my_apps": {}}).data["source_site"], "")

    def test_fills_up_to_minimum_with_labelled_other_remote_jobs(self):
        from unittest import mock
        import os
        from .models import Job
        from .remote_boards import import_himalayas
        fetch = lambda url, **kw: (200, self.feed())
        with mock.patch.dict(os.environ, {"MIN_OPEN_JOBS": "10000", "REMOTE_FILL_FOREIGN": "1"}):
            import_himalayas(fetch=fetch, sleep=lambda s: None)
        us = Job.objects.get(title="Senior Data Engineer")
        self.assertEqual(us.location, "Remote · United States only")
        self.assertEqual((us.experience_max_years, us.experience_stated), (5, True))

    def test_rate_limit_stops_cleanly(self):
        from .remote_boards import import_himalayas
        s = import_himalayas(fetch=lambda url, **kw: (429, ""), sleep=lambda s: None)
        self.assertIn("429", s["error"])


class RealDataShapeTests(TestCase):
    """Shapes taken from the live sites on 3 Dec 2026 (title + JSON-LD of a real NextJobz page, a Himalayas API row)."""

    def test_real_nextjobz_page(self):
        import os
        from .nextjobz import parse_job_page
        page = open(os.path.join(os.path.dirname(__file__), "fixtures", "nextjobz_job_page.html")).read()
        i = parse_job_page(page)
        self.assertEqual((i["title"], i["company"], i["location"]), ("Assistant Manager (Production- Biscuit)", "Akij Bakers Ltd", "Gazipur (Tongi)"))
        self.assertEqual((i["years"], i["stated"], i["job_type"], str(i["deadline"])), (7, True, "full_time", "2026-12-11"))
        self.assertIn("Bakery", i["skills"])
        self.assertEqual(i["majors"], "")  # nothing invented from the long description

    def test_himalayas_string_location_restrictions(self):
        import os
        from unittest import mock
        from .models import Job
        from .remote_boards import import_himalayas
        row = {"title": "Art Director", "companyName": "Precision Medicine Group", "locationRestrictions": ["United States"],
               "seniority": ["Director"], "applicationLink": "https://himalayas.app/companies/p/jobs/art?utm_source=api",
               "guid": "https://himalayas.app/companies/p/jobs/art", "pubDate": 1796266336, "expiryDate": 1801450332,
               "excerpt": "Art Director", "employmentType": "Full Time"}
        bd = {**row, "title": "Support Agent", "locationRestrictions": ["Bangladesh", "India"], "guid": "https://himalayas.app/companies/p/jobs/sa",
              "applicationLink": "https://himalayas.app/companies/p/jobs/sa?utm_source=api", "seniority": ["Entry-level"]}
        with mock.patch.dict(os.environ, {"MIN_OPEN_JOBS": "0"}):
            s = import_himalayas(fetch=lambda u, **k: (200, {"jobs": [row, bd], "nextCursor": ""}), sleep=lambda s: None)
        self.assertEqual(s["created"], 1)
        j = Job.objects.get()
        self.assertEqual((j.title, j.location), ("Support Agent", "Remote · Bangladesh, India"))

    def test_first_fill_and_stale_close(self):
        from datetime import timedelta
        from django.utils import timezone
        from . import scheduler
        from .models import Job
        self.assertTrue(scheduler._first_fill_needed())
        c = Company.objects.create(name="LI Co")
        old = Job.objects.create(company=c, title="Old", source_url="https://www.linkedin.com/jobs/view/1", posted_at=timezone.now() - timedelta(days=40))
        new = Job.objects.create(company=c, title="New", source_url="https://www.linkedin.com/jobs/view/2")
        self.assertEqual(scheduler._close_stale()["closed"], 1)
        old.refresh_from_db(); new.refresh_from_db()
        self.assertEqual((old.is_active, new.is_active), (False, True))


class BangladeshFirstTests(TestCase):
    def test_bd_jobs_listed_first_and_foreign_remote_off_by_default(self):
        import os
        from unittest import mock
        from rest_framework.test import APIClient
        from .models import Job
        from .remote_boards import import_himalayas
        c = Company.objects.create(name="Dhaka Co")
        row = {"title": "US Data Engineer", "companyName": "US Co", "locationRestrictions": ["United States"], "seniority": ["Senior"],
               "applicationLink": "https://himalayas.app/x?utm_source=api", "guid": "https://himalayas.app/x", "pubDate": 1796266336, "expiryDate": 4102444800}
        ww = {**row, "title": "Worldwide Support", "locationRestrictions": [], "guid": "https://himalayas.app/y", "applicationLink": "https://himalayas.app/y"}
        s = import_himalayas(fetch=lambda u, **k: (200, {"jobs": [row, ww], "nextCursor": ""}), sleep=lambda s: None)
        self.assertEqual(s["created"], 1)  # US-only skipped even though the site has < 10,000 jobs
        Job.objects.create(company=c, title="Officer, Dhaka", location="Dhaka")
        titles = [j["title"] for j in APIClient().get("/api/jobs/").json()["jobs"]]
        self.assertEqual(titles, ["Officer, Dhaka", "Worldwide Support"])
