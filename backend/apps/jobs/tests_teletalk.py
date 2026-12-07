from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from .models import Job
from .teletalk import import_teletalk


def fake_site(jobs):
    org = {"id": 7, "name": "DC Office Feni (DCFENI)", "website": "www.feni.gov.bd"}

    def fetch(url, **kw):
        if "org-list" in url:
            return 200, {"count": 1, "govtOrgJobs": [org]}
        return 200, {"count": len(jobs), "govtJobs": jobs}
    return fetch


class TeletalkTests(TestCase):
    def _job(self, i, days=10):
        end = (timezone.now() + timedelta(days=days)).isoformat()
        return {"id": i, "job_title": "Office Support Staff", "job_title_bn": "অফিস সহায়ক", "vacancy": "05",
                "application_site": "http://dcfeni.teletalk.com.bd/x/", "published_date": timezone.now().isoformat(),
                "deadline_date": end}

    def test_imports_govt_circulars_and_closes_gone_ones(self):
        s = import_teletalk(fetch=fake_site([self._job(1), self._job(2, days=-1)]), sleep=lambda *_: None)
        self.assertEqual((s["created"], s["skipped"]), (1, 1))  # past deadline skipped
        j = Job.objects.get(external_id="tt:1")
        self.assertEqual(j.company.industry, "Government")
        self.assertEqual(j.apply_url, "http://dcfeni.teletalk.com.bd/x/")
        self.assertIn("অফিস সহায়ক", j.title)
        from .categories import categorize
        self.assertEqual(categorize(j), "govt")
        s = import_teletalk(fetch=fake_site([]), sleep=lambda *_: None)
        self.assertEqual(s["closed"], 1)
        self.assertFalse(Job.objects.get(external_id="tt:1").is_active)
