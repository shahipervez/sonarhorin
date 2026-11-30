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
        self.assertEqual((s["created"], s["skipped"]), (1, 1))
        self.assertEqual(Job.objects.get(company=c).job_type, "internship")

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
