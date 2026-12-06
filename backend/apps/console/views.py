"""Control panels.

/api/console/site/          public  — colours + announcement for the whole site
/api/console/employer/...   verified employers — company profile, brand colour, logo, jobs, applicants
/api/console/admin/...      staff only — stats, users, employer verification, job review, site settings, imports
"""
import io
import re
from datetime import timedelta

from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify
from rest_framework import permissions, serializers
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.jobs.models import JOB_TYPES, Company, Job, JobApplication

from .models import HEX, EmployerProfile, SiteSettings
from .permissions import IsStaff, IsVerifiedEmployer, employer_company


# --------------------------------------------------------------------------- site settings (public)
def merged_theme(s):
    return {"primary": s.primary_color, "secondary": s.secondary_color, "accent": s.accent_color, **(s.theme or {})}


def site_payload(s):
    return {"primary_color": s.primary_color, "secondary_color": s.secondary_color, "accent_color": s.accent_color,
            "theme": merged_theme(s),
            "coach": {"mcq_seconds": s.coach_mcq_seconds, "mcq_count": s.coach_mcq_count, "think_seconds": s.coach_think_seconds,
                      "answer_seconds": s.coach_answer_seconds, "open_count": s.coach_open_count},
            "announcement": s.announcement, "announcement_link": s.announcement_link,
            "allow_employer_signup": s.allow_employer_signup}


class SiteView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response(site_payload(SiteSettings.get()))


# --------------------------------------------------------------------------- employer
def _logo_url(c):
    from apps.jobs.logos import logo_url
    return logo_url(c)


def company_payload(c):
    return {"id": c.id, "name": c.name, "slug": c.slug, "website": c.website, "careers_url": c.careers_url, "industry": c.industry,
            "city": c.city, "color": c.color, "about": c.about, "apply_email": c.apply_email, "logo": _logo_url(c),
            "verified": c.verified}


class JobForm(serializers.ModelSerializer):
    requirements = serializers.ListField(child=serializers.CharField(max_length=120), max_length=20, required=False)

    class Meta:
        model = Job
        fields = ["title", "location", "job_type", "remote", "majors", "experience_max_years", "salary_min", "salary_max",
                  "description", "requirements", "apply_channel", "apply_url", "apply_email", "deadline"]
        extra_kwargs = {"description": {"required": True, "allow_blank": False}}

    def validate_apply_channel(self, v):
        if v not in ("partner", "email", "portal"):
            raise serializers.ValidationError("Choose 1-click on Sonarhorin, email or your careers page.")
        return v

    def validate(self, a):
        ch = a.get("apply_channel", getattr(self.instance, "apply_channel", "partner"))
        if ch == "portal" and not a.get("apply_url", getattr(self.instance, "apply_url", "")):
            raise serializers.ValidationError({"apply_url": "Add the link to the job on your careers page."})
        if ch == "email" and not (a.get("apply_email") or getattr(self.instance, "apply_email", "")):
            raise serializers.ValidationError({"apply_email": "Add the HR email that should receive CVs."})
        lo, hi = a.get("salary_min"), a.get("salary_max")
        if lo and hi and lo > hi:
            raise serializers.ValidationError({"salary_max": "Max salary is lower than min."})
        if a.get("deadline") and a["deadline"] < timezone.localdate():
            raise serializers.ValidationError({"deadline": "Deadline is in the past."})
        return a


def job_row(j):
    return {"id": j.id, "title": j.title, "location": j.location, "job_type": j.job_type, "remote": j.remote, "majors": j.majors,
            "experience_max_years": j.experience_max_years, "salary_min": j.salary_min, "salary_max": j.salary_max,
            "description": j.description, "requirements": j.requirements, "apply_channel": j.apply_channel, "apply_url": j.apply_url,
            "apply_email": j.apply_email, "deadline": j.deadline, "is_active": j.is_active, "review": j.review,
            "review_note": j.review_note, "posted_at": j.posted_at, "applicants": getattr(j, "n_apps", None)}


class EmployerMe(APIView):
    """GET → my employer status (+ company and numbers once verified). Any signed-in employer can call it."""

    def get(self, request):
        u = request.user
        p = getattr(u, "employer_profile", None)
        if not u.is_employer or not p:
            return Response({"status": "none"})
        out = {"status": p.status, "note": p.note, "company_name": p.company_name, "designation": p.designation}
        c = employer_company(u)
        if c:
            jobs = Job.objects.filter(company=c)
            apps = JobApplication.objects.filter(job__company=c).exclude(status="withdrawn")
            week = timezone.now() - timedelta(days=7)
            out["company"] = company_payload(c)
            out["stats"] = {"live_jobs": jobs.filter(is_active=True, review="approved").count(),
                            "pending_jobs": jobs.filter(review="pending").count(), "applicants": apps.count(),
                            "new_applicants": apps.filter(created_at__gte=week).count(),
                            "shortlisted": apps.filter(status__in=["shortlisted", "interview", "hired"]).count()}
        return Response(out)


class EmployerCompany(APIView):
    permission_classes = [IsVerifiedEmployer]
    EDITABLE = {"website": 200, "careers_url": 200, "industry": 80, "city": 60, "about": 1500, "apply_email": 254}

    def patch(self, request):
        c = employer_company(request.user)
        d = request.data
        if "color" in d:
            if not HEX.match(str(d["color"])):
                return Response({"color": ["Use a colour like #4B2FD6."]}, status=400)
            c.color = d["color"]
        for k, n in self.EDITABLE.items():
            if k in d:
                setattr(c, k, str(d[k] or "").strip()[:n])
        try:
            c.full_clean(exclude=["slug", "logo", "name"])
        except Exception as e:
            return Response(getattr(e, "message_dict", {"detail": str(e)}), status=400)
        c.save()
        return Response(company_payload(c))


class EmployerLogo(APIView):
    """POST multipart {file}: the company's own logo (PNG/JPG/WebP, ≤ 1 MB). Re-encoded as PNG — no SVG, no scripts."""

    permission_classes = [IsVerifiedEmployer]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        from PIL import Image
        f = request.FILES.get("file")
        if not f or f.size > 1_000_000:
            return Response({"detail": "Choose a PNG, JPG or WebP up to 1 MB."}, status=400)
        try:
            img = Image.open(f)
            if img.format not in ("PNG", "JPEG", "WEBP"):
                raise ValueError
            img.load()
            img.thumbnail((512, 512))
            buf = io.BytesIO()
            img.convert("RGBA").save(buf, "PNG", optimize=True)
        except Exception:
            return Response({"detail": "That file isn't a valid PNG, JPG or WebP image."}, status=400)
        c = employer_company(request.user)
        c.logo_blob, c.logo_mime, c.logo_source = buf.getvalue(), "image/png", ""
        c.save(update_fields=["logo_blob", "logo_mime", "logo_source"])
        return Response(company_payload(c))


class EmployerJobs(APIView):
    permission_classes = [IsVerifiedEmployer]

    def get(self, request):
        c = employer_company(request.user)
        jobs = Job.objects.filter(company=c).annotate(n_apps=Count("applications", filter=~Q(applications__status="withdrawn"))).order_by("-posted_at")
        return Response([job_row(j) for j in jobs])

    def post(self, request):
        c = employer_company(request.user)
        s = JobForm(data=request.data)
        s.is_valid(raise_exception=True)
        review = SiteSettings.get().review_employer_jobs
        with transaction.atomic():
            if s.validated_data.get("apply_channel", "partner") == "partner" and not c.is_partner:
                c.is_partner = True
                c.save(update_fields=["is_partner"])
            j = s.save(company=c, source="partner", posted_by=request.user, review="pending" if review else "approved",
                       is_active=not review, posted_at=timezone.now())
        return Response(job_row(j), status=201)


class EmployerJob(APIView):
    permission_classes = [IsVerifiedEmployer]

    def _job(self, request, pk):
        return get_object_or_404(Job, pk=pk, company=employer_company(request.user))

    def patch(self, request, pk):
        j = self._job(request, pk)
        d = request.data
        if set(d) == {"is_active"}:  # close / reopen
            if j.review != "approved" and d["is_active"]:
                return Response({"detail": "This job is still waiting for review."}, status=400)
            j.is_active = bool(d["is_active"])
            j.save(update_fields=["is_active", "updated_at"])
            return Response(job_row(j))
        s = JobForm(j, data=d, partial=True)
        s.is_valid(raise_exception=True)
        extra = {}
        if j.review == "rejected":  # fixed after a rejection → back to the queue
            extra = {"review": "pending", "review_note": "", "is_active": False}
        s.save(**extra)
        return Response(job_row(j))

    def delete(self, request, pk):
        self._job(request, pk).delete()
        return Response(status=204)


class EmployerApplicants(APIView):
    permission_classes = [IsVerifiedEmployer]
    MOVES = {"shortlisted", "interview", "rejected", "hired"}

    def get(self, request):
        c = employer_company(request.user)
        qs = (JobApplication.objects.filter(job__company=c).exclude(status="withdrawn")
              .select_related("user", "job", "cv").order_by("-created_at"))
        if (jid := request.query_params.get("job")):
            qs = qs.filter(job_id=jid)
        return Response([{"id": a.id, "job_id": a.job_id, "job": a.job.title, "candidate": a.user.full_name, "email": a.user.email,
                          "phone": a.user.phone, "major": a.user.major, "university": a.user.university, "cgpa": a.user.cgpa,
                          "skills": a.user.skills, "linkedin": a.user.linkedin, "github": a.user.github,
                          "cv_score": a.cv.score if a.cv else None, "cover_letter": a.cover_letter, "status": a.status,
                          "channel": a.channel, "applied": a.created_at} for a in qs[:500]])

    def patch(self, request, pk=None):
        c = employer_company(request.user)
        a = get_object_or_404(JobApplication, pk=pk, job__company=c)
        st = request.data.get("status")
        if st not in self.MOVES:
            return Response({"status": ["Choose shortlisted, interview, rejected or hired."]}, status=400)
        a.status = st
        a.save(update_fields=["status"])
        return Response({"id": a.id, "status": a.status})


# --------------------------------------------------------------------------- admin
class AdminStats(APIView):
    permission_classes = [IsStaff]

    def get(self, request):
        from apps.jobs import scheduler
        now = timezone.now()
        week = now - timedelta(days=7)
        users = User.objects.all()
        jobs = Job.objects.filter(is_active=True)
        by_source = {}
        for host, name in (("nextjobz", "NextJobz"), ("himalayas", "Himalayas"), ("jobicy", "Jobicy"), ("linkedin", "LinkedIn")):
            by_source[name] = jobs.filter(source_url__icontains=host).count()
        by_source["Posted by employers"] = jobs.filter(source="partner").count()
        by_source["Company career pages"] = jobs.count() - sum(by_source.values())
        try:
            from apps.portfolio.models import Portfolio
            portfolios = Portfolio.objects.filter(published=True).count()
        except Exception:
            portfolios = 0
        days = []
        for i in range(13, -1, -1):
            d0 = (now - timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            days.append({"day": d0.date().isoformat(), "signups": users.filter(date_joined__gte=d0, date_joined__lt=d0 + timedelta(days=1)).count(),
                         "applications": JobApplication.objects.filter(created_at__gte=d0, created_at__lt=d0 + timedelta(days=1)).count()})
        return Response({
            "users": {"total": users.count(), "seekers": users.filter(is_employer=False, is_staff=False).count(),
                      "employers": users.filter(is_employer=True).count(), "admins": users.filter(is_staff=True).count(),
                      "new_7d": users.filter(date_joined__gte=week).count(), "active_7d": users.filter(last_login__gte=week).count()},
            "jobs": {"live": jobs.count(), "internships": jobs.filter(job_type="internship").count(),
                     "new_7d": jobs.filter(posted_at__gte=week).count(), "pending_review": Job.objects.filter(review="pending").count(),
                     "by_source": by_source},
            "companies": Company.objects.count(), "verified_companies": Company.objects.filter(verified=True).count(),
            "pending_employers": EmployerProfile.objects.filter(status="pending").count(),
            "applications": {"total": JobApplication.objects.count(), "new_7d": JobApplication.objects.filter(created_at__gte=week).count()},
            "portfolios": portfolios, "daily": days, "imports": scheduler.get_status(),
        })


def user_row(u):
    p = getattr(u, "employer_profile", None)
    return {"id": u.id, "name": u.full_name, "email": u.email, "phone": u.phone, "role": u.role, "is_active": u.is_active,
            "major": u.major, "university": u.university, "joined": u.date_joined, "last_login": u.last_login,
            "company": p.company_name if p else ""}


class AdminUsers(APIView):
    permission_classes = [IsStaff]

    def get(self, request):
        q = request.query_params.get("q", "").strip()
        role = request.query_params.get("role", "")
        qs = User.objects.select_related("employer_profile").order_by("-date_joined")
        if q:
            qs = qs.filter(Q(full_name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q))
        if role == "employer":
            qs = qs.filter(is_employer=True)
        elif role == "admin":
            qs = qs.filter(is_staff=True)
        elif role == "seeker":
            qs = qs.filter(is_employer=False, is_staff=False)
        page = max(1, int(request.query_params.get("page", 1) or 1))
        total = qs.count()
        return Response({"total": total, "page": page, "results": [user_row(u) for u in qs[(page - 1) * 50: page * 50]]})


class AdminUser(APIView):
    """PATCH {is_active} — block / unblock. Admin accounts are managed in Django admin by a superuser."""

    permission_classes = [IsStaff]

    def patch(self, request, pk):
        u = get_object_or_404(User, pk=pk)
        if u == request.user or u.is_staff or u.is_superuser:
            return Response({"detail": "Admin accounts can't be blocked here."}, status=400)
        if "is_active" in request.data:
            u.is_active = bool(request.data["is_active"])
            u.save(update_fields=["is_active"])
        return Response(user_row(u))


class AdminEmployers(APIView):
    permission_classes = [IsStaff]

    def get(self, request):
        st = request.query_params.get("status", "pending")
        qs = EmployerProfile.objects.select_related("user", "company").filter(status=st) if st != "all" else EmployerProfile.objects.select_related("user", "company")
        return Response([{"id": p.id, "company_name": p.company_name, "designation": p.designation, "website": p.company_website,
                          "user": p.user.full_name, "email": p.user.email, "phone": p.user.phone, "status": p.status, "note": p.note,
                          "company": p.company.name if p.company else "", "created_at": p.created_at,
                          "existing_company": Company.objects.filter(name__iexact=p.company_name).values_list("name", flat=True).first() or ""}
                         for p in qs[:200]])


def approve_employer(p, c=None):
    """Verify an employer: link the account to its company (found by name or created). Used by the API and Django admin."""
    if c is None:
        c = Company.objects.filter(name__iexact=p.company_name).first()
        if not c:
            base = slugify(p.company_name)[:150] or "company"
            slug, n = base, 2
            while Company.objects.filter(slug=slug).exists():
                slug, n = f"{base}-{n}", n + 1
            c = Company.objects.create(name=p.company_name, slug=slug, website=p.company_website)
    c.verified = True
    c.save(update_fields=["verified"])
    c.employer_users.add(p.user)
    p.company, p.status, p.note, p.reviewed_at = c, "approved", "", timezone.now()
    p.save()
    if not p.user.is_employer:
        p.user.is_employer = True
        p.user.save(update_fields=["is_employer"])
    return c


class AdminEmployerAction(APIView):
    """POST approve {company_id?} → links the account to that company (or creates it) · reject {note}."""

    permission_classes = [IsStaff]

    @transaction.atomic
    def post(self, request, pk, action):
        p = get_object_or_404(EmployerProfile.objects.select_related("user"), pk=pk)
        if action == "reject":
            p.status, p.note, p.reviewed_at = "rejected", str(request.data.get("note", ""))[:300], timezone.now()
            p.save()
            return Response({"id": p.id, "status": p.status})
        if action != "approve":
            return Response({"detail": "Unknown action."}, status=400)
        c = get_object_or_404(Company, pk=request.data["company_id"]) if request.data.get("company_id") else None
        c = approve_employer(p, c)
        return Response({"id": p.id, "status": p.status, "company": c.name})


class AdminReviewJobs(APIView):
    permission_classes = [IsStaff]

    def get(self, request):
        qs = Job.objects.filter(review="pending").select_related("company", "posted_by").order_by("posted_at")
        return Response([{**job_row(j), "company": j.company.name, "posted_by": j.posted_by.email if j.posted_by else ""} for j in qs[:200]])


class AdminReviewJob(APIView):
    permission_classes = [IsStaff]

    def post(self, request, pk, action):
        j = get_object_or_404(Job, pk=pk)
        if action == "approve":
            j.review, j.review_note, j.is_active, j.posted_at = "approved", "", True, timezone.now()
        elif action == "reject":
            j.review, j.review_note, j.is_active = "rejected", str(request.data.get("note", ""))[:300], False
        else:
            return Response({"detail": "Unknown action."}, status=400)
        j.save()
        return Response(job_row(j))


class AdminSettings(APIView):
    permission_classes = [IsStaff]
    FIELDS = ["primary_color", "secondary_color", "accent_color", "announcement", "announcement_link", "allow_employer_signup", "review_employer_jobs",
              "coach_mcq_seconds", "coach_mcq_count", "coach_think_seconds", "coach_answer_seconds", "coach_open_count"]

    def _out(self, s):
        return {**{k: getattr(s, k) for k in self.FIELDS}, "theme": merged_theme(s)}

    def get(self, request):
        return Response(self._out(SiteSettings.get()))

    def patch(self, request):
        from .theme import clean_theme
        s = SiteSettings.get()
        if "theme" in request.data:
            theme, errors = clean_theme(request.data["theme"])
            if errors:
                return Response({"theme": errors}, status=400)
            # the three brand colours also live in their own fields (older clients read those)
            for key, field, default in (("primary", "primary_color", "#4B2FD6"), ("secondary", "secondary_color", "#6B4EFF"),
                                        ("accent", "accent_color", "#FFC23D")):
                setattr(s, field, theme.pop(key, default))
            s.theme = theme
        for k in self.FIELDS:
            if k in request.data:
                v = request.data[k]
                cur = getattr(s, k)
                if isinstance(cur, bool):
                    setattr(s, k, bool(v))
                elif isinstance(cur, int):
                    try:
                        setattr(s, k, int(v))
                    except (TypeError, ValueError):
                        return Response({k: ["Enter a whole number."]}, status=400)
                else:
                    setattr(s, k, str(v or "").strip())
        try:
            s.full_clean()
        except Exception as e:
            return Response(getattr(e, "message_dict", {"detail": str(e)}), status=400)
        s.save()
        return Response(self._out(s))


class AdminRunImport(APIView):
    """Admins can start a job import by hand (it used to be open to everyone)."""

    permission_classes = [IsStaff]

    def post(self, request):
        from apps.jobs import scheduler
        return Response(scheduler.trigger_immediate_scrape(queries=request.data.get("queries"), limit=int(request.data.get("limit", 8))))


class AdminResetLink(APIView):
    """A one-time password-reset link the admin can send by SMS / WhatsApp (phone-only accounts have no inbox)."""
    permission_classes = [IsStaff]

    def post(self, request, pk):
        from apps.accounts.password_reset import reset_link
        from django.contrib.auth import get_user_model
        import logging
        u = get_user_model().objects.filter(pk=pk).first()
        if not u:
            return Response({"detail": "User not found."}, status=404)
        if u.is_staff and u.pk != request.user.pk:
            return Response({"detail": "Admins reset their own password."}, status=403)
        logging.getLogger("security").info("admin reset link admin=%s user=%s", request.user.pk, u.pk)
        return Response({"link": reset_link(u)})
