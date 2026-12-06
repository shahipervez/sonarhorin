from datetime import date
from unittest import mock

from django.test import TestCase

from . import ats
from .jobpage import find_apply_email, html_posting, html_to_text, sections
from .models import Company, Job

AES = """<div class="entry-content"><h1>Process Improvement Analyst</h1>
<p><b>Job Title:</b> Process Improvement Analyst &nbsp; <b>Location:</b> Dhaka</p>
<h2>JOB RESPONSIBILITY</h2><ul>
<li><b>Collaborative Assessment:</b> Partner with department leads to pinpoint areas of improvement in existing SOPs.</li>
<li><b>Workflow Analysis:</b> Scrutinize current procedures to identify inefficiencies.</li></ul>
<h2>REQUIRED CRITICAL SOFT SKILLS</h2><ul><li>Analytical &amp; Organizational Skill</li><li>Confidentiality</li></ul>
<h2>REQUIRED KEY SKILLS (FUNCTIONAL/TECHNICAL)</h2><ul><li>Proven experience (2-3 years) as a Process Improvement Analyst.</li>
<li>Proficiency in data analysis tools (e.g., Excel, Minitab, Power BI).</li></ul>
<h2>REQUIRED QUALIFICATIONS</h2><ul><li>Bachelor's degree in Business, Engineering, Operations Management, or a related field.</li></ul>
<p>Interested candidates may send their CV to career@aes.com.bd by 30 December 2026.</p></div>"""


class JobPageTests(TestCase):
    def test_text_keeps_headings_and_bullets(self):
        t = html_to_text(AES)
        self.assertIn("JOB RESPONSIBILITY\n• Collaborative Assessment: Partner", t)
        self.assertIn("• Confidentiality", t)

    def test_sections_like_the_posting(self):
        s = {x["title"]: x for x in sections(html_to_text(AES))}
        self.assertEqual(s["JOB RESPONSIBILITY"]["kind"], "responsibilities")
        self.assertEqual(len(s["JOB RESPONSIBILITY"]["bullets"]), 2)
        self.assertEqual(s["REQUIRED CRITICAL SOFT SKILLS"]["kind"], "soft_skills")
        self.assertEqual(s["REQUIRED KEY SKILLS (FUNCTIONAL/TECHNICAL)"]["kind"], "requirements")
        self.assertEqual(s["REQUIRED QUALIFICATIONS"]["kind"], "qualifications")
        self.assertEqual(s["REQUIRED QUALIFICATIONS"]["bullets"], ["Bachelor's degree in Business, Engineering, Operations Management, or a related field."])
        self.assertIn("career@aes.com.bd", s["How to apply"]["paragraphs"][0])
        t = {x["title"]: x for x in sections(html_to_text(AES), "Process Improvement Analyst")}
        self.assertNotIn("", t)  # title + "Job Title: … Location: …" header removed

    def test_apply_email_only_when_the_post_asks_for_it(self):
        self.assertEqual(find_apply_email("Interested candidates may send their CV to career@aes.com.bd"), "career@aes.com.bd")
        self.assertEqual(find_apply_email("Questions? noreply@aes.com.bd"), "")
        self.assertEqual(find_apply_email("Our office: 27 Dilkusha. info@x.com"), "")

    def test_html_job_page_is_read(self):
        page = f"<html><head><title>Process Improvement Analyst - AES Careers</title></head><body><nav>Home Jobs</nav>{AES}</body></html>"
        p = html_posting("https://careers.aes.com.bd/?p=12", page, "Anwar Enterprise Systems")
        self.assertEqual(p["title"], "Process Improvement Analyst")
        self.assertEqual(p["location"], "Dhaka")
        self.assertEqual(p["deadline"], date(2026, 12, 30))
        self.assertNotIn("Home Jobs", p["description"])
        self.assertIsNone(html_posting("https://x.com/careers", "<html><body><h1>Careers</h1><p>Join us</p></body></html>"))

    def test_careers_site_without_schema_imports_with_direct_email_apply(self):
        c = Company.objects.create(name="Anwar Enterprise Systems", ats="careerpage", careers_url="https://careers.aes.com.bd/",
                                   last_imported_at=None, auto_import=True)
        listing = '<a href="/about-us">About</a><a href="https://careers.aes.com.bd/?p=12">Process Improvement Analyst</a>'
        job = f"<html><body>{AES}</body></html>"

        def http(url, **kw):
            if url.endswith("robots.txt"):
                return 404, ""
            return 200, (job if "?p=12" in url else listing)
        with mock.patch.object(ats, "http", side_effect=http), mock.patch.object(ats, "discover", return_value=None), \
                mock.patch("apps.jobs.logos.fetch_real_logo", return_value=None):
            stats = ats.import_company(c)
        self.assertEqual(stats["created"], 1, stats)
        j = Job.objects.get(company=c)
        self.assertEqual((j.title, j.apply_channel, j.apply_email), ("Process Improvement Analyst", "email", "career@aes.com.bd"))
        self.assertEqual(j.effective_channel(), "email")
        self.assertEqual(j.deadline, date(2026, 12, 30))
        first = j.posted_at
        with mock.patch.object(ats, "http", side_effect=http), mock.patch.object(ats, "discover", return_value=None), \
                mock.patch("apps.jobs.logos.fetch_real_logo", return_value=None):
            ats.import_company(c)
        j.refresh_from_db()
        self.assertEqual(j.posted_at, first)  # a re-import doesn't make it look new

    def test_hosted_board_is_found(self):
        self.assertEqual(ats.board_url('<a href="https://ollyo.factorialhr.com/">Jobs</a>'), "https://ollyo.factorialhr.com/")
        self.assertEqual(ats.board_url('see therap.recruiterbox.com https://therap.recruiterbox.com/jobs'), "https://therap.hire.trakstar.com/")


class RealPageTests(TestCase):
    def test_therap_trakstar_page_with_raw_newlines_in_json_ld(self):
        """Saved from therap.hire.trakstar.com (6 Dec 2026): JSON-LD with line breaks inside strings."""
        import os
        page = open(os.path.join(os.path.dirname(__file__), "fixtures", "therap_trakstar_job.html")).read()
        p = ats._ld_postings(page)
        self.assertEqual(p[0]["title"], "Associate Oncall Engineer")
        self.assertEqual(ats._ld_location(p[0]), "Dhaka, Dhaka Division, Bangladesh")
        kinds = [s["kind"] for s in sections(ats._text(p[0]["description"]))]
        self.assertIn("responsibilities", kinds)
        self.assertIn("requirements", kinds)


class JobDetailApiTests(TestCase):
    def test_detail_has_sections_and_direct_apply(self):
        from rest_framework.test import APIClient
        c = Company.objects.create(name="Anwar Enterprise Systems", slug="aes")
        j = Job.objects.create(company=c, title="Process Improvement Analyst", location="Dhaka", description=html_to_text(AES),
                               apply_channel="email", apply_email="career@aes.com.bd")
        other = Job.objects.create(company=c, title="Officer", location="Dhaka", apply_channel="portal", apply_url="https://aes.com.bd/jobs/1")
        d = APIClient().get(f"/api/jobs/{j.id}/").json()
        self.assertEqual(d["apply"], {"channel": "email", "direct": True, "to": "career@aes.com.bd", "company_page": ""})
        self.assertIn("responsibilities", [s["kind"] for s in d["sections"]])
        self.assertEqual(d["company_info"]["open_jobs"], 2)
        self.assertEqual([x["id"] for x in d["similar"]], [other.id])
        ids = [x["id"] for x in APIClient().get("/api/jobs/?direct=1").json()["jobs"]]
        self.assertEqual(ids, [j.id])


class OldNextJobzJobsTests(TestCase):
    def test_recheck_finds_email_and_company_page_beats_nextjobz(self):
        from rest_framework.test import APIClient
        from .nextjobz import PREFIX, recheck_apply
        g = Company.objects.get_or_create(name="Genex Infosys", defaults={"slug": "genex"})[0]
        Company.objects.filter(pk=g.pk).update(careers_url="https://www.genexinfosys.com/career")
        g.refresh_from_db()
        old = Job.objects.create(company=g, title="Customer Service Officer", location="Chattogram", external_id=PREFIX + "1",
                                 source="import", source_url="https://nextjobz.com.bd/job/1", apply_url="https://nextjobz.com.bd/job/1")
        other = Job.objects.create(company=Company.objects.get_or_create(name="Chaity Group", defaults={"slug": "chaity"})[0], title="Officer",
                                   external_id=PREFIX + "2", source="import", source_url="https://nextjobz.com.bd/job/2",
                                   apply_url="https://nextjobz.com.bd/job/2")
        page = ('<script type="application/ld+json">{"@type":"JobPosting","title":"Customer Service Officer","hiringOrganization":'
                '{"name":"Genex Infosys"},"description":"Interested candidates please send CV to hr@genexinfosys.com"}</script>')
        pages = {"https://nextjobz.com.bd/job/1": page, "https://nextjobz.com.bd/job/2": "<html>no email</html>"}
        fetch = lambda url, **k: (200, pages.get(url, ""))
        s = recheck_apply(fetch=fetch, sleep=lambda x: None)
        self.assertEqual((s["checked"], s["email"]), (2, 1))
        old.refresh_from_db(); other.refresh_from_db()
        self.assertEqual((old.effective_channel(), old.inbox), ("email", "hr@genexinfosys.com"))
        self.assertIsNotNone(other.apply_checked_at)
        self.assertEqual(recheck_apply(fetch=fetch, sleep=lambda x: None)["checked"], 0)  # each job read once
        # no e-mail: finish on the company's own careers page, not on NextJobz, when we know it
        Job.objects.filter(pk=old.pk).update(apply_channel="portal", apply_email="")
        old.refresh_from_db()
        self.assertEqual(old.best_apply_url, "https://www.genexinfosys.com/career")
        self.assertEqual(other.best_apply_url, "https://nextjobz.com.bd/job/2")
        # direct-apply jobs are listed first
        self.assertFalse(other.is_active)  # no way to apply from Sonarhorin → hidden
        Job.objects.filter(pk=other.pk).update(apply_channel="email", apply_email="hr@chaity.com", is_active=True)
        ids = [j["id"] for j in APIClient().get("/api/jobs/").json()["jobs"]]
        self.assertEqual(ids[0], other.id)


class LogoQueueTests(TestCase):
    def test_failed_logo_is_not_retried_every_run(self):
        from unittest import mock
        from django.core.cache import cache
        from .wikidata import fetch_missing_logos
        cache.clear()
        Company.objects.all().update(website="")
        a = Company.objects.create(name="AAA Fail Co", slug="aaa", website="https://aaa.com.bd")
        b = Company.objects.create(name="BBB Good Co", slug="bbb", website="https://bbb.com.bd")
        tried = []
        with mock.patch("apps.jobs.logos.fetch_real_logo", side_effect=lambda c: tried.append(c.name) or False):
            fetch_missing_logos(limit=1)
            fetch_missing_logos(limit=1)
        self.assertEqual(tried, ["AAA Fail Co", "BBB Good Co"])


class RealLogoTests(TestCase):
    def test_listed_employers_have_websites_and_logos(self):
        from rest_framework.test import APIClient
        from .logos import logo_fallbacks, logo_url
        ollyo = Company.objects.get(name="Ollyo")
        self.assertTrue(bytes(ollyo.logo_blob).startswith(b"<svg"))  # official SVG from ollyo.com's header
        bjit = Company.objects.get(name="BJIT")
        self.assertEqual(logo_url(bjit), "https://bjitgroup.com/static/svg/common/bjit-logo2.svg")
        arogga = Company.objects.get(name="Arogga")
        self.assertEqual(logo_fallbacks(arogga)[0], "https://www.arogga.com/apple-touch-icon.png")
        names = {c["name"]: c for c in APIClient().get("/api/jobs/companies/featured/").json()}
        self.assertIn("Ollyo", names)
        self.assertTrue(names["Ollyo"]["logo"].startswith("/api/jobs/logo/ollyo/"))
        self.assertNotIn("Datavant", names)
