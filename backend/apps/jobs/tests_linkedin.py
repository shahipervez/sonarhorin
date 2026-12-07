"""LinkedIn importer + 'apply from Sonarhorin' routing (no network: every request is faked)."""
import os
from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from . import apply_routes as R
from . import linkedin as LI
from .models import Company, Job


def card(jid, title, company, loc="Dhaka, Dhaka, Bangladesh", date="2026-12-06"):
    return f"""<li><div class="base-card job-search-card" data-entity-urn="urn:li:jobPosting:{jid}">
      <a class="base-card__full-link" href="https://bd.linkedin.com/jobs/view/x-at-y-{jid}?position=1&amp;pageNum=0"></a>
      <div class="base-search-card__info">
        <h3 class="base-search-card__title">
              {title}
        </h3>
        <h4 class="base-search-card__subtitle">
            <a class="hidden-nested-link" href="https://bd.linkedin.com/company/y">{company}</a>
        </h4>
        <div class="base-search-card__metadata">
          <span class="job-search-card__location">{loc}</span>
          <time class="job-search-card__listdate" datetime="{date}">1 day ago</time>
        </div></div></div></li>"""


def detail(desc, seniority="Entry level", etype="Full-time", apply_url=None, closed=False):
    code = (f'<code id="applyUrl" style="display: none"><!--"{apply_url}"--></code>' if apply_url else "")
    closed_html = '<figcaption class="closed-job__flavor--closed">No longer accepting applications</figcaption>' if closed else ""
    return f"""<section class="top-card-layout">{code}{closed_html}
      <a class="topcard__org-name-link topcard__flavor--black-link" href="#">Acme</a></section>
      <div class="description__text description__text--rich"><section class="show-more-less-html">
        <div class="show-more-less-html__markup show-more-less-html__markup--clamp-after-5 relative">{desc}</div>
        <button class="show-more-less-html__button">Show more</button></section></div>
      <ul class="description__job-criteria-list">
        <li class="description__job-criteria-item"><h3 class="description__job-criteria-subheader">Seniority level</h3>
          <span class="description__job-criteria-text description__job-criteria-text--criteria">{seniority}</span></li>
        <li class="description__job-criteria-item"><h3 class="description__job-criteria-subheader">Employment type</h3>
          <span class="description__job-criteria-text description__job-criteria-text--criteria">{etype}</span></li>
      </ul>"""


EXT = ("https://www.linkedin.com/jobs/view/externalApply/111?url=https%3A%2F%2Fcareers%2Eacme%2Ecom%2Ebd%2Fjobs%2F42"
       "&amp;urlHash=Ab1")


class FakeLinkedIn:
    """Search pages (first page per search has cards, then empty) + job pages by id."""
    def __init__(self, cards, details, block_after=None):
        self.cards, self.details, self.block_after, self.calls = cards, details, block_after, []

    def __call__(self, url, **kw):
        self.calls.append(url)
        if self.block_after is not None and len(self.calls) > self.block_after:
            return 429, ""
        if "/jobPosting/" in url:
            jid = url.rsplit("/", 1)[-1]
            return (200, self.details[jid]) if jid in self.details else (404, "")
        if "start=0" in url and ("f_WT=2" not in url):
            return 200, "".join(self.cards)
        if "start=0" in url and "f_WT=2" in url:
            return 200, self.cards[-1]  # the last card is also listed as remote
        return 200, ""


class LinkedInParseTests(TestCase):
    def test_parse_search_and_detail(self):
        cards = LI.parse_search(card("111", "Junior Software Engineer", "Acme Ltd"))
        self.assertEqual(cards[0]["id"], "111")
        self.assertEqual(cards[0]["title"], "Junior Software Engineer")
        self.assertEqual(cards[0]["company"], "Acme Ltd")
        self.assertEqual(cards[0]["link"], "https://bd.linkedin.com/jobs/view/x-at-y-111")
        info = LI.parse_detail(detail("<p>We need <b>Python</b>.</p><ul><li>2+ years experience</li></ul>", apply_url=EXT))
        self.assertEqual(info["employer_url"], "https://careers.acme.com.bd/jobs/42")
        self.assertEqual(info["seniority"], "Entry level")
        self.assertIn("Python", info["description"])
        self.assertFalse(info["closed"])
        self.assertTrue(LI.parse_detail(detail("x", closed=True))["closed"])
        self.assertEqual(LI.parse_detail(detail("x"))["employer_url"], "")  # Easy Apply: LinkedIn only

    def test_years_and_location(self):
        self.assertEqual(LI.years_for("Mid-Senior level", "Engineer", "3+ years of experience required"), (3, True))
        self.assertEqual(LI.years_for("Entry level", "Officer", ""), (0, True))
        self.assertEqual(LI.years_for("Not Applicable", "Officer", ""), (0, False))
        self.assertEqual(LI.tidy_location("Dhaka, Dhaka, Bangladesh", False), "Dhaka")
        self.assertEqual(LI.tidy_location("Bangladesh", True), "Remote · Bangladesh")


class LinkedInImportTests(TestCase):
    def run_import(self, fake, **kw):
        with mock.patch.dict(os.environ, {"ENABLE_LINKEDIN_GUEST_SCRAPER": "1"}):
            return LI.import_linkedin(fetch=fake, sleep=lambda s: None, first_fill=False, **kw)

    def test_full_run_routes_every_job_to_the_employer(self):
        fake = FakeLinkedIn(
            [card("111", "Junior Software Engineer", "Acme Ltd"), card("222", "Trainee Officer", "Beta Bank"),
             card("333", "Sales Executive", "Gamma Co"), card("444", "Support Agent", "Delta", loc="Bangladesh")],
            {"111": detail("<p>Python, Django.</p>", apply_url=EXT),
             "222": detail("<p>Send your CV to careers@betabank.com.bd before 30 Dec.</p>", seniority="Internship"),
             "333": detail("<p>Easy apply only.</p>"),
             "444": detail("<p>Remote role.</p>", closed=True)})
        s = self.run_import(fake)
        self.assertEqual(s["created"], 4, s)
        self.assertEqual(s["error"], "")
        se = Job.objects.get(external_id="bd_li_111")
        self.assertEqual((se.apply_channel, se.apply_url), ("portal", "https://careers.acme.com.bd/jobs/42"))
        self.assertTrue(se.experience_stated)
        bank = Job.objects.get(external_id="bd_li_222")
        self.assertEqual(bank.effective_channel(), "email")
        self.assertEqual(bank.inbox, "careers@betabank.com.bd")
        self.assertEqual(bank.job_type, "internship")
        self.assertFalse(Job.objects.get(external_id="bd_li_444").is_active)  # closed on LinkedIn
        self.assertTrue(Job.objects.get(external_id="bd_li_444").remote)
        # the LinkedIn-only job is kept but not listed; the other two are
        titles = {j["title"] for j in APIClient().get("/api/jobs/").json()["jobs"]}
        self.assertEqual(titles, {"Junior Software Engineer", "Trainee Officer"})
        page = APIClient().get(f"/api/jobs/{bank.id}/").json()
        self.assertTrue(page["apply"]["direct"])

    def test_stops_politely_when_rate_limited(self):
        fake = FakeLinkedIn([card("111", "Junior Software Engineer", "Acme Ltd")], {}, block_after=1)
        s = self.run_import(fake)
        self.assertIn("429", s["error"])
        self.assertEqual(len(fake.calls), 2)  # no more requests after the 429
        self.assertEqual(Job.objects.get(external_id="bd_li_111").apply_checked_at, None)  # details next run

    def test_off_switch(self):
        with mock.patch.dict(os.environ, {"ENABLE_LINKEDIN_GUEST_SCRAPER": "0"}):
            s = LI.import_linkedin(fetch=lambda *a, **k: self.fail("no requests when off"))
        self.assertIn("off", s["error"])


class CompanyInboxTests(TestCase):
    def test_recruiting_inbox_on_own_domain_only(self):
        page = ('<a href="mailto:info@acme.com.bd">info</a> hr@gmail.com <a href="mailto:careers@acme.com.bd">Jobs</a>'
                " recruitment@bd.acme.com.bd")
        self.assertEqual(R.recruiting_emails(page, "acme.com.bd"), ["careers@acme.com.bd", "recruitment@bd.acme.com.bd"])

    def test_inbox_found_makes_hidden_jobs_appliable_from_sonarhorin(self):
        c = Company.objects.create(name="Acme Ltd", website="https://www.acme.com.bd")
        j = Job.objects.create(company=c, title="Sales Executive", apply_url="https://www.linkedin.com/jobs/view/333",
                               source_url="https://www.linkedin.com/jobs/view/333", external_id="bd_li_333")
        hm = Job.objects.create(company=c, title="Remote Writer", apply_url="https://himalayas.app/companies/acme/jobs/w",
                                external_id="hm:acme-w", remote=True)
        self.assertEqual(APIClient().get("/api/jobs/").json()["jobs"], [])

        def fetch(url, **kw):
            if url.endswith("robots.txt"):
                return 200, "User-agent: *\nAllow: /"
            return (200, "Write to hr@acme.com.bd with your CV") if url.endswith("/careers") else (200, "<p>Welcome</p>")
        with mock.patch("apps.jobs.ats.http", fetch):
            s = R.fill_company_inboxes(fetch=fetch, sleep=lambda s: None)
        self.assertEqual((s["found"], s["jobs_upgraded"]), (1, 1))
        c.refresh_from_db()
        self.assertEqual((c.apply_email, c.apply_email_source), ("hr@acme.com.bd", "https://www.acme.com.bd/careers"))
        j.refresh_from_db()
        hm.refresh_from_db()
        self.assertEqual(j.effective_channel(), "email")
        self.assertEqual(hm.effective_channel(), "portal")  # Himalayas' terms: Apply keeps their link
        titles = [x["title"] for x in APIClient().get("/api/jobs/").json()["jobs"]]
        self.assertEqual(titles, ["Sales Executive"])

    def test_route_prefers_posting_email_then_employer_page_then_inbox(self):
        c = Company.objects.create(name="Zeta", apply_email="jobs@zeta.com")
        self.assertEqual(R.route(c, "Send CV to hr@zeta.com", "", "")["apply_email"], "hr@zeta.com")
        self.assertEqual(R.route(c, "", "https://zeta.com/apply/1", "")["apply_channel"], "portal")
        self.assertEqual(R.route(c, "", "https://www.linkedin.com/jobs/view/1", "https://www.linkedin.com/jobs/view/1")["apply_channel"], "email")
