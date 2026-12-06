import base64

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.cv.models import CVAnalysis

from .models import Company, Job, JobApplication


@override_settings(ANTHROPIC_API_KEY="")
class AutofillPacketTests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.u = U.objects.create_user(email="rafi@example.com", password="Str0ng!pass-word", full_name="Rafi Ahmed Khan",
                                       phone="01711000000", university="IUBAT", graduation_year=2026, cgpa="3.52",
                                       linkedin="https://linkedin.com/in/rafi")
        self.other = U.objects.create_user(email="x@example.com", password="Str0ng!pass-word", full_name="X")
        c = Company.objects.create(name="Portal Co", careers_url="https://portal.example/careers")
        self.job = Job.objects.create(company=c, title="Junior Engineer", apply_url="https://portal.example/jobs/1/apply",
                                      apply_channel="portal")
        cv = CVAnalysis(user=self.u, original_name="Rafi_CV.pdf", score=70)
        cv.file.save("Rafi_CV.pdf", ContentFile(b"%PDF-1.4 test"), save=False)
        cv.save()
        self.app = JobApplication.objects.create(user=self.u, job=self.job, channel="portal", status="needs_action",
                                                 cv=cv, cover_letter="Dear Hiring Team,")
        self.c = APIClient()

    def test_owner_gets_packet_with_cv(self):
        self.c.force_authenticate(self.u)
        r = self.c.get(f"/api/jobs/applications/{self.app.id}/autofill/")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual((d["fields"]["first_name"], d["fields"]["last_name"]), ("Rafi", "Ahmed Khan"))
        self.assertEqual(d["fields"]["cgpa"], "3.52")
        self.assertEqual(d["apply_url"], "https://portal.example/jobs/1/apply")
        self.assertEqual(base64.b64decode(d["cv"]["b64"]), b"%PDF-1.4 test")
        self.assertEqual(d["cv"]["type"], "application/pdf")
        self.assertNotIn("location", d["fields"])  # nothing we don't actually know about the candidate
        self.assertEqual(r["Cache-Control"], "no-store")

    def test_others_and_finished_apps_refused(self):
        self.c.force_authenticate(self.other)
        self.assertEqual(self.c.get(f"/api/jobs/applications/{self.app.id}/autofill/").status_code, 404)
        self.c.force_authenticate(self.u)
        self.app.status = "done"
        self.app.save()
        self.assertEqual(self.c.get(f"/api/jobs/applications/{self.app.id}/autofill/").status_code, 400)
        self.assertEqual(APIClient().get(f"/api/jobs/applications/{self.app.id}/autofill/").status_code, 401)
