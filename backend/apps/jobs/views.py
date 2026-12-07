from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .models import AutoApplySettings, Company, Job, JobApplication
from .serializers import ApplicationSerializer, AutoApplySerializer, JobSerializer


def _my_apps(user):
    if not user.is_authenticated:
        return {}
    return dict(JobApplication.objects.filter(user=user).values_list("job_id", "status"))


from .categories import CATEGORIES  # noqa: E402


def direct_apply_q():
    """Jobs whose application is delivered from Sonarhorin (same rule as Job.effective_channel, in SQL)."""
    inbox = ~Q(apply_email="") | ~Q(company__apply_email="")
    return (Q(apply_channel="partner", company__is_partner=True)
            | (Q(apply_channel="ats", company__ats__in=("greenhouse", "lever")) & ~Q(company__ats_api_key="") & ~Q(external_id=""))
            | (Q(apply_channel__in=("partner", "email")) & inbox))


def open_jobs(exp=""):
    """Open jobs (deadline not passed). exp=fresher → only postings that say 0–1 year experience is enough."""
    qs = (Job.objects.filter(is_active=True).filter(Q(deadline__isnull=True) | Q(deadline__gte=timezone.localdate()))
          .select_related("company"))
    # job-board copies (NextJobz) are only shown when the employer takes CVs by e-mail → direct apply from Sonarhorin
    qs = qs.exclude(Q(external_id__startswith="nj:") & ~(Q(apply_channel="email") & ~Q(apply_email="")))
    qs = qs.exclude(source_url__icontains="linkedin.com/jobs")  # never shown: LinkedIn forbids scraping (old imports)
    if exp == "fresher":
        qs = qs.filter(experience_stated=True, experience_max_years__lte=services.FRESHER_MAX_YEARS)
    # Bangladesh first: on-site jobs in Bangladesh, then remote jobs open to Bangladesh, then other remote jobs
    from django.db.models import Case, IntegerField, Value, When
    # …and within that, jobs you can apply to directly from Sonarhorin first
    return qs.annotate(_where=Case(When(remote=False, then=Value(0)), When(location__icontains=" only", then=Value(2)),
                                   default=Value(1), output_field=IntegerField()),
                       _direct=Case(When(direct_apply_q(), then=Value(0)), default=Value(1), output_field=IntegerField())
                       ).order_by("_where", "_direct", "-posted_at")


class JobListView(APIView):
    """GET ?q=&kw=&major=&cat=&company=&channel=&location=&division=&type=&exp=fresher — open jobs.
    kw = space-separated, any word matches. cat = a category id (CATEGORIES): its major OR any of its keywords.
    company = company slug."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        p = request.query_params
        qs = open_jobs(p.get("exp", ""))
        if (q := p.get("q", "").strip()):
            qs = qs.filter(Q(title__icontains=q) | Q(company__name__icontains=q) | Q(description__icontains=q))
        if (kw := p.get("kw", "").split()):
            # category keywords (driver, chef…): any one word in the title or description
            any_word = Q()
            for w in kw[:8]:
                any_word |= Q(title__icontains=w) | Q(description__icontains=w)
            qs = qs.filter(any_word)
        if (m := p.get("major")):
            qs = qs.filter(Q(majors="") | Q(majors__icontains=m))
        if (slug := p.get("company")):
            qs = qs.filter(company__slug=slug)
        if (loc := p.get("location")):
            qs = qs.filter(Q(location__icontains=loc) | Q(remote=True))
        if p.get("division") == "Remote":
            qs = qs.filter(remote=True)
        elif (div := p.get("division")):
            from .categories import DIVISIONS
            words = dict(DIVISIONS).get(div, ())
            hit = Q(pk__in=[])
            for w in words:
                hit |= Q(location__icontains=w)
            qs = qs.filter(hit)
        if (t := p.get("type")):
            qs = qs.filter(job_type=t)
        if p.get("direct") in ("1", "true"):
            qs = qs.filter(direct_apply_q())
        size = 60
        try:
            page = max(1, int(p.get("page", 1)))
        except ValueError:
            page = 1
        lo = (page - 1) * size
        cat = p.get("cat", "")
        if cat in CATEGORIES or cat == "other":
            # same rule as each job's label and the directory counts: the job's best category must be this one
            from .categories import categorize
            light = qs.select_related("company").only("id", "title", "majors", "remote", "company__name", "company__industry")
            all_ids = [j.id for j in light.iterator(chunk_size=2000) if categorize(j) == cat]
            total, ids = len(all_ids), all_ids[lo:lo + size]
            order = {pk: i for i, pk in enumerate(ids)}
            jobs = sorted(qs.filter(id__in=ids), key=lambda j: order[j.id])
        else:
            total = qs.count()
            jobs = list(qs[lo:lo + size])
        if (ch := p.get("channel")):
            jobs = [j for j in jobs if j.effective_channel() == ch]
        counts = {c: 0 for c in ("partner", "ats", "email", "portal")}
        for j in jobs:
            counts[j.effective_channel()] += 1
        data = JobSerializer(jobs, many=True, context={"my_apps": _my_apps(request.user), "request": request}).data
        out = {"count": len(jobs), "total": total, "page": page, "has_more": lo + size < total,
               "by_channel": counts, "jobs": data}
        if (slug := p.get("company")) and (co := Company.objects.filter(slug=slug).first()):
            # the company itself, also when it has no open job here (its careers page / LinkedIn link still shows)
            from .serializers import CompanyMini
            out["company"] = CompanyMini(co, context={"request": request}).data
        return Response(out)


class JobDetailView(APIView):
    """The full job page: the posting split into sections, the company, how applying works, similar jobs."""
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        from .jobpage import facts, sections
        job = get_object_or_404(Job.objects.select_related("company"), pk=pk)
        ctx = {"my_apps": _my_apps(request.user), "request": request}
        data = JobSerializer(job, context=ctx).data
        ch = job.effective_channel()
        data["sections"] = sections(job.description, job.title)
        data["facts"] = facts(job.description)
        data["is_open"] = job.is_open
        data["apply"] = {
            "channel": ch,
            "direct": ch in ("partner", "ats", "email"),
            "to": job.inbox if ch == "email" else "",
            "company_page": job.best_apply_url,
        }
        c = job.company
        data["company_info"] = {"about": c.about, "website": c.website, "industry": c.industry, "city": c.city,
                                "open_jobs": c.jobs.filter(is_active=True).count(), "verified": c.verified}
        same = open_jobs().filter(company=c).exclude(pk=job.pk)[:4]
        like = open_jobs().filter(title__icontains=job.title.split()[0]).exclude(company=c).exclude(pk=job.pk)[:4] if job.title else []
        data["similar"] = JobSerializer(list(same) + list(like), many=True, context=ctx).data
        return Response(data)


class PreviewView(APIView):
    """GET → the cover letter + portal packet we'd send, so the user can review/edit first."""

    def get(self, request, pk):
        job = get_object_or_404(Job, pk=pk)
        cv = services.latest_cv(request.user)
        return Response({"channel": job.effective_channel(), "cover_letter": services.cover_letter(request.user, job),
                         "packet": services.apply_packet(request.user, job), "to": job.inbox if job.effective_channel() == "email" else None,
                         "cv": {"id": cv.id, "name": cv.original_name, "score": cv.score} if cv else None})


class ApplyView(APIView):
    def post(self, request, pk):
        job = get_object_or_404(Job.objects.select_related("company"), pk=pk)
        try:
            app = services.apply(request.user, job, note=request.data.get("note", ""),
                                 letter=(request.data.get("cover_letter") or "").strip()[:5000] or None)
        except services.ApplyError as e:
            return Response({"detail": str(e)}, status=400)
        out = ApplicationSerializer(app).data
        if app.channel == "portal" or app.status == "needs_action":  # incl. a one-click ATS submit that fell back
            out["packet"] = services.apply_packet(request.user, job)
        return Response(out, status=201)


class BulkApplyView(APIView):
    """POST {job_ids: [...]} → apply to up to 20 jobs at once (partner + email only)."""

    def post(self, request):
        ids = [int(i) for i in (request.data.get("job_ids") or []) if str(i).isdigit()][:20]
        results = []
        for job in Job.objects.filter(id__in=ids).select_related("company"):
            if job.effective_channel() == "portal":
                results.append({"job_id": job.id, "ok": False, "detail": "Company portal — finish this one yourself."})
                continue
            try:
                app = services.apply(request.user, job)
                results.append({"job_id": job.id, "ok": app.status != "failed", "status": app.status})
            except services.ApplyError as e:
                results.append({"job_id": job.id, "ok": False, "detail": str(e)})
        return Response({"results": results, "applied": sum(r["ok"] for r in results)})


class MatchesView(APIView):
    def get(self, request):
        prefs = getattr(request.user, "auto_apply", None)
        jobs = services.matching_jobs(request.user, prefs)
        auto = [j.id for j in jobs if j.effective_channel() in ("partner", "ats", "email")]
        return Response({"count": len(jobs), "auto_eligible": auto, "jobs": JobSerializer(jobs[:60], many=True, context={"request": request}).data,
                         "has_cv": bool(services.latest_cv(request.user))})


class AutoApplyView(APIView):
    def get(self, request):
        prefs, _ = AutoApplySettings.objects.get_or_create(user=request.user)
        return Response(AutoApplySerializer(prefs).data)

    def put(self, request):
        prefs, _ = AutoApplySettings.objects.get_or_create(user=request.user)
        s = AutoApplySerializer(prefs, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
        return Response(s.data)


class AutoApplyRunView(APIView):
    """Run auto-apply now (same rules + daily cap as the scheduled run)."""

    def post(self, request):
        prefs = getattr(request.user, "auto_apply", None)
        if not prefs or not prefs.enabled:
            return Response({"detail": "Turn auto-apply on first."}, status=400)
        if not services.latest_cv(request.user):
            return Response({"detail": "Upload your CV first — we attach it to every application."}, status=400)
        res = services.run_auto_apply(request.user)
        return Response({"applied": sum(1 for _, r in res if not isinstance(r, str) and r.status != "failed"),
                         "results": [{"job": j.title, "company": j.company.name, "status": r if isinstance(r, str) else r.status} for j, r in res]})


class MyApplicationsView(APIView):
    def get(self, request):
        apps = JobApplication.objects.filter(user=request.user).select_related("job__company")
        data = ApplicationSerializer(apps, many=True).data
        counts = {}
        for a in apps:
            counts[a.status] = counts.get(a.status, 0) + 1
        return Response({"counts": counts, "applications": data})


class AutofillPacketView(APIView):
    """GET /applications/<id>/autofill/ — profile + cover letter + CV for the Sonarhorin browser extension.
    Only the owner, only for company-portal applications that are not finished yet."""

    def get(self, request, pk):
        app = get_object_or_404(JobApplication.objects.select_related("job__company", "cv", "user"), pk=pk, user=request.user)
        if app.channel != "portal" or app.status != "needs_action":
            return Response({"detail": "This application doesn't need the company form."}, status=400)
        resp = Response(services.autofill_packet(app))
        resp["Cache-Control"] = "no-store"
        return resp


class ApplicationActionView(APIView):
    """POST /applications/<id>/<action>/ — action: done (portal submitted) | withdraw."""

    def post(self, request, pk, action):
        app = get_object_or_404(JobApplication, pk=pk, user=request.user)
        if action == "done" and app.status == "needs_action":
            app.status, app.sent_at = "done", timezone.now()
        elif action == "withdraw" and app.status in ("needs_action", "submitted", "sent", "done"):
            app.status = "withdrawn"
        else:
            return Response({"detail": "Not allowed."}, status=400)
        app.save(update_fields=["status", "sent_at"])
        return Response(ApplicationSerializer(app).data)


class EmployerApplicantsView(APIView):
    """Employers (company.employer_users) see 1-click applicants for their jobs."""

    def get(self, request):
        apps = (JobApplication.objects.filter(job__company__employer_users=request.user, channel="partner")
                .exclude(status="withdrawn").select_related("user", "job", "cv"))
        return Response([{"id": a.id, "job": a.job.title, "candidate": a.user.full_name, "email": a.user.email, "phone": a.user.phone,
                          "major": a.user.major, "university": a.user.university, "cgpa": a.user.cgpa, "cv_score": a.cv.score if a.cv else None,
                          "cover_letter": a.cover_letter, "status": a.status, "applied": a.created_at} for a in apps])


class ScraperTriggerView(APIView):
    """POST /api/jobs/scraper/run/ or /api/jobs/scrape/ — start an import by hand. Admins only (it hits other sites)."""

    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        queries = request.data.get("queries")
        limit = int(request.data.get("limit", 8))
        fetch_details = bool(request.data.get("fetch_details", False))
        from . import scheduler
        res = scheduler.trigger_immediate_scrape(queries=queries, limit=limit, fetch_details=fetch_details)
        return Response(res)


class ScraperStatusView(APIView):
    """GET /api/jobs/scraper/status/ — Check automation runner status."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        from . import scheduler
        return Response(scheduler.get_status())




class FeaturedCompaniesView(APIView):
    """Top Bangladesh Corporate Offices and Companies with live openings and official career portal links."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        import os
        from django.conf import settings
        from django.db.models import Count, Q
        from django.utils import timezone

        today = timezone.localdate()
        live = Q(jobs__is_active=True) & (Q(jobs__deadline__isnull=True) | Q(jobs__deadline__gte=today))
        from .logos import logo_fallbacks, logo_url
        from .models import linkedin_jobs_link
        from django.db.models import Case, IntegerField, Value, When
        shown = live & ~(Q(jobs__external_id__startswith="nj:") & ~Q(jobs__apply_channel="email"))
        # Bangladeshi employers only (remote-board companies abroad stay out), real logos first
        qs = (Company.objects.annotate(open_jobs=Count("jobs", filter=shown & Q(jobs__remote=False), distinct=True),
                                       remote_jobs=Count("jobs", filter=live & Q(jobs__remote=True), distinct=True),
                                       has_logo=Case(When(logo_blob__isnull=False, then=Value(0)), default=Value(1), output_field=IntegerField()))
              .exclude(name__iendswith="(demo)")
              .filter(Q(open_jobs__gt=0) | Q(featured=True) | Q(auto_import=True, remote_jobs=0) | Q(is_partner=True))
              .order_by("-featured", "has_logo", "-open_jobs", "name")[:150])
        out = [{"id": c.id, "name": c.name, "slug": c.slug, "color": c.color, "industry": c.industry, "city": c.city,
                "website": c.website, "careers_url": c.careers_url, "linkedin_jobs_url": linkedin_jobs_link(c), "logo": logo_url(c, request), "logo_fallbacks": logo_fallbacks(c),
                "open_jobs": c.open_jobs,
                "is_partner": c.is_partner, "featured": c.featured} for c in qs]
        return Response(out)


def company_logo(request, slug):
    """Serve a company's real logo from the database (public, cacheable). SVGs are sandboxed."""
    from django.http import Http404, HttpResponse
    c = Company.objects.filter(slug=slug).first()
    if not c:
        raise Http404
    if not c.logo_blob:
        from .logos import fetch_in_background
        fetch_in_background(c)  # the next visit gets the real logo
        r = HttpResponse(status=404)
        r["Cross-Origin-Resource-Policy"] = "cross-origin"
        r["Cache-Control"] = "no-store"
        return r
    r = HttpResponse(bytes(c.logo_blob), content_type=c.logo_mime or "image/png")
    r["Cache-Control"] = "public, max-age=604800"
    r["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
    r["X-Content-Type-Options"] = "nosniff"
    r["Cross-Origin-Resource-Policy"] = "cross-origin"
    return r


class CategoryDirectoryView(APIView):
    """GET /api/jobs/categories/?type=job|internship — every category with its real number of open jobs, job counts per
    division, and headline numbers (live jobs, companies hiring, new in 24 h). Cached for 5 minutes."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        from datetime import timedelta
        from django.core.cache import cache
        from django.utils import timezone
        from .categories import CATEGORY_LIST, DIVISIONS, categorize, division_of
        kind = request.query_params.get("type", "")
        exp = request.query_params.get("exp", "")
        key = f"cat-dir:{kind}:{exp}"
        data = cache.get(key)
        if data is None:
            qs = open_jobs(exp)
            if kind == "internship":
                qs = qs.filter(job_type="internship")
            elif kind == "job":
                qs = qs.exclude(job_type="internship")
            counts, divs, companies, new, remote = {}, {}, set(), 0, 0
            since = timezone.now() - timedelta(hours=24)
            for j in qs.only("title", "majors", "location", "remote", "posted_at", "company__name", "company__industry", "company_id").iterator(chunk_size=2000):
                c = categorize(j)
                counts[c] = counts.get(c, 0) + 1
                remote += j.remote
                d = division_of(j.location)
                if d:
                    divs[d] = divs.get(d, 0) + 1
                companies.add(j.company_id)
                new += j.posted_at >= since
            data = {
                "stats": {"live_jobs": sum(counts.values()), "companies": len(companies), "new_jobs": new},
                "categories": [{"id": cid, "en": en, "bn": bn, "icon": icon, "count": counts.get(cid, 0)} for cid, en, bn, icon, _, _ in CATEGORY_LIST]
                + ([{"id": "other", "en": "Other roles", "bn": "অন্যান্য", "icon": "✨", "count": counts["other"]}] if counts.get("other") else []),
                "divisions": [{"name": n, "count": divs.get(n, 0)} for n, _ in DIVISIONS] + [{"name": "Remote", "count": remote}],
            }
            cache.set(key, data, 300)
        from . import scheduler
        prog = dict(scheduler.PROGRESS)
        return Response({**data, "importing": prog or None})
