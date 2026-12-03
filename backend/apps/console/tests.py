import io

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.jobs.models import Company, Job, JobApplication

from .models import EmployerProfile, SiteSettings


def png():
    from PIL import Image
    b = io.BytesIO(); Image.new("RGB", (64, 64), "blue").save(b, "PNG")
    return SimpleUploadedFile("logo.png", b.getvalue(), content_type="image/png")


class RolesAndPanelsTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(email="admin@x.com", password="Adm1n!pass#", full_name="Admin", is_staff=True)
        self.seeker = User.objects.create_user(email="s@x.com", password="Seek3r!pass#", full_name="Seeker", phone="01711111111")

    def register_employer(self):
        r = self.client.post("/api/auth/register/", {"account_type": "employer", "full_name": "Hira HR", "email": "hr@acme.com.bd",
                                                     "phone": "01722222222", "password": "Empl0yer!pass#", "company_name": "Acme Foods Ltd",
                                                     "designation": "HR Manager", "company_website": "https://acme.com.bd"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual((r.json()["user"]["role"], r.json()["user"]["employer_status"]), ("employer", "pending"))
        return User.objects.get(email="hr@acme.com.bd")

    def test_full_employer_flow_with_admin_review(self):
        emp = self.register_employer()
        self.client.force_authenticate(emp)
        self.assertEqual(self.client.get("/api/console/employer/me/").json()["status"], "pending")
        self.assertEqual(self.client.get("/api/console/employer/jobs/").status_code, 403)  # not verified yet
        self.assertEqual(self.client.get("/api/console/admin/stats/").status_code, 403)    # never admin

        self.client.force_authenticate(self.admin)
        pend = self.client.get("/api/console/admin/employers/").json()
        self.assertEqual(pend[0]["company_name"], "Acme Foods Ltd")
        self.assertEqual(self.client.post(f"/api/console/admin/employers/{pend[0]['id']}/approve/").json()["status"], "approved")
        c = Company.objects.get(name="Acme Foods Ltd")
        self.assertTrue(c.verified and c.employer_users.filter(pk=emp.pk).exists())

        emp = User.objects.get(pk=emp.pk)  # fresh, as on a real request
        self.client.force_authenticate(emp)
        r = self.client.patch("/api/console/employer/company/", {"color": "#0A66C2", "about": "Food company", "city": "Dhaka"}, format="json")
        self.assertEqual(r.json().get("color"), "#0A66C2", r.content)
        self.assertEqual(self.client.patch("/api/console/employer/company/", {"color": "red"}, format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/console/employer/company/logo/", {"file": png()}, format="multipart").status_code, 200)
        bad = SimpleUploadedFile("x.png", b"<svg onload=alert(1)>", content_type="image/png")
        self.assertEqual(self.client.post("/api/console/employer/company/logo/", {"file": bad}, format="multipart").status_code, 400)

        r = self.client.post("/api/console/employer/jobs/", {"title": "Management Trainee", "location": "Dhaka", "job_type": "trainee",
                                                             "description": "Join our MTO programme.", "apply_channel": "partner"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        jid = r.json()["id"]
        self.assertEqual(r.json()["review"], "pending")
        self.assertNotIn(jid, [j["id"] for j in self.client.get("/api/jobs/").json()["jobs"]])  # hidden until approved

        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get("/api/console/admin/jobs/").json()[0]["id"], jid)
        self.assertEqual(self.client.post(f"/api/console/admin/jobs/{jid}/approve/").json()["review"], "approved")
        self.assertIn(jid, [j["id"] for j in self.client.get("/api/jobs/").json()["jobs"]])

        JobApplication.objects.create(user=self.seeker, job_id=jid, channel="partner", status="submitted")
        self.client.force_authenticate(emp)
        apps = self.client.get("/api/console/employer/applicants/").json()
        self.assertEqual(apps[0]["candidate"], "Seeker")
        self.assertEqual(self.client.patch(f"/api/console/employer/applicants/{apps[0]['id']}/", {"status": "shortlisted"}, format="json").json()["status"], "shortlisted")
        self.assertEqual(self.client.get("/api/console/employer/me/").json()["stats"]["shortlisted"], 1)
        # another company's job is invisible
        other = Job.objects.create(company=Company.objects.create(name="Other Co"), title="X")
        self.assertEqual(self.client.patch(f"/api/console/employer/jobs/{other.id}/", {"title": "Hacked"}, format="json").status_code, 404)

    def test_seekers_and_employers_cannot_use_admin(self):
        for u in (self.seeker, self.register_employer()):
            self.client.force_authenticate(u)
            for url in ("/api/console/admin/stats/", "/api/console/admin/users/", "/api/console/admin/settings/"):
                self.assertEqual(self.client.get(url).status_code, 403, url)
            self.assertEqual(self.client.post("/api/jobs/scraper/run/", {}, format="json").status_code, 403)
        self.client.force_authenticate(None)
        self.assertIn(self.client.get("/api/console/admin/stats/").status_code, (401, 403))
        self.client.force_login(self.seeker)
        self.assertEqual(self.client.get("/admin/").status_code, 302)  # Django admin: staff only

    def test_admin_settings_users_and_site(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.patch("/api/console/admin/settings/", {"primary_color": "#123456", "announcement": "Job fair Friday"}, format="json").status_code, 200)
        self.assertEqual(self.client.patch("/api/console/admin/settings/", {"accent_color": "yellow"}, format="json").status_code, 400)
        self.client.force_authenticate(None)
        site = self.client.get("/api/console/site/").json()
        self.assertEqual((site["primary_color"], site["announcement"]), ("#123456", "Job fair Friday"))
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get("/api/console/admin/users/?role=seeker").json()["total"], 1)
        self.assertFalse(self.client.patch(f"/api/console/admin/users/{self.seeker.id}/", {"is_active": False}, format="json").json()["is_active"])
        self.assertEqual(self.client.patch(f"/api/console/admin/users/{self.admin.id}/", {"is_active": False}, format="json").status_code, 400)
        s = self.client.get("/api/console/admin/stats/").json()
        self.assertEqual(s["users"]["admins"], 1)
        self.assertEqual(len(s["daily"]), 14)

    def test_employer_signup_can_be_closed(self):
        SiteSettings.objects.update_or_create(pk=1, defaults={"allow_employer_signup": False})
        r = self.client.post("/api/auth/register/", {"account_type": "employer", "full_name": "X", "email": "x@y.com", "phone": "01733333333",
                                                     "password": "Empl0yer!pass#", "company_name": "Y"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertFalse(EmployerProfile.objects.exists())


class ThemeTests(APITestCase):
    def test_admin_sets_any_colour_and_bad_values_are_refused(self):
        admin = User.objects.create_user(email="a@x.com", password="Adm1n!pass#", full_name="A", is_staff=True)
        self.client.force_authenticate(admin)
        r = self.client.patch("/api/console/admin/settings/", {"theme": {"primary": "#0a66c2", "background": "#F4F8FB", "scPink": "#123456"}}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["primary_color"], "#0A66C2")
        bad = self.client.patch("/api/console/admin/settings/", {"theme": {"background": "red;}body{display:none"}}, format="json")
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(self.client.patch("/api/console/admin/settings/", {"theme": {"evil": "#000000"}}, format="json").status_code, 400)
        self.client.force_authenticate(None)
        t = self.client.get("/api/console/site/").json()["theme"]
        self.assertEqual((t["primary"], t["background"], t["scPink"]), ("#0A66C2", "#F4F8FB", "#123456"))
