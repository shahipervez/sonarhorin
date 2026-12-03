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


class CoachSettingsTests(APITestCase):
    def test_admin_sets_coach_timing_within_limits(self):
        admin = User.objects.create_user(email="a2@x.com", password="Adm1n!pass#", full_name="A", is_staff=True)
        self.client.force_authenticate(admin)
        ok = self.client.patch("/api/console/admin/settings/", {"coach_mcq_seconds": 6, "coach_answer_seconds": 90}, format="json")
        self.assertEqual((ok.status_code, ok.json()["coach_mcq_seconds"]), (200, 6))
        self.assertEqual(self.client.patch("/api/console/admin/settings/", {"coach_mcq_seconds": 0}, format="json").status_code, 400)


class DjangoAdminTests(APITestCase):
    def test_every_admin_page_opens_and_colours_save(self):
        from django.urls import reverse
        from django.contrib import admin as dj_admin
        from .models import SiteSettings
        admin = User.objects.create_superuser(email="root@x.com", password="Adm1n!pass#", full_name="Root")
        self.client.force_login(admin)
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        for model in dj_admin.site._registry:
            url = reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_changelist")
            r = self.client.get(url, follow=True)
            self.assertEqual(r.status_code, 200, url)
        s = SiteSettings.get()
        url = reverse("admin:console_sitesettings_change", args=[s.pk])
        data = {"primary_color": "#006A4E", "secondary_color": "#6B4EFF", "accent_color": "#FFC23D", "t_background": "#F6FAF7",
                "announcement": "", "announcement_link": "", "allow_employer_signup": "on", "review_employer_jobs": "on",
                "coach_mcq_seconds": 5, "coach_mcq_count": 8, "coach_think_seconds": 4, "coach_answer_seconds": 60, "coach_open_count": 3}
        r = self.client.post(url, data)
        self.assertEqual(r.status_code, 302, r.content[:3000])
        s.refresh_from_db()
        self.assertEqual((s.primary_color, s.theme.get("background"), s.coach_mcq_seconds), ("#006A4E", "#F6FAF7", 5))
        bad = self.client.post(url, {**data, "t_background": "red;}"})
        self.assertEqual(bad.status_code, 200)  # form error, nothing saved
