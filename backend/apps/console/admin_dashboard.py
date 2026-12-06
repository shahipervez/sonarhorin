"""Django admin home (Unfold): live numbers, charts and the things that need an admin today."""
import json
from datetime import timedelta

from django.conf import settings
from django.db.models import Avg, Count
from django.db.models.functions import TruncDate
from django.urls import reverse
from django.utils import timezone


def environment_callback(request):
    return ["Development", "warning"] if settings.DEBUG else ["Live", "success"]


def _daily(qs, field, days=14):
    start = timezone.now().date() - timedelta(days=days - 1)
    rows = dict(qs.filter(**{f"{field}__date__gte": start}).annotate(d=TruncDate(field)).values("d").annotate(n=Count("id"))
                .values_list("d", "n"))
    labels = [start + timedelta(days=i) for i in range(days)]
    return [d.strftime("%d %b") for d in labels], [rows.get(d, 0) for d in labels]


def dashboard_callback(request, context):
    from apps.accounts.models import User
    from apps.career.models import MockInterview
    from apps.jobs.models import Job, JobApplication
    from .models import EmployerProfile

    now = timezone.now()
    week = now - timedelta(days=7)
    jobs = Job.objects.filter(is_active=True)
    bd = jobs.filter(remote=False).count()
    pending_emp = EmployerProfile.objects.filter(status="pending").count()
    pending_jobs = Job.objects.filter(review="pending").count()
    mocks = MockInterview.objects.filter(stage="done", finished_at__gte=week)

    labels, signups = _daily(User.objects.all(), "date_joined")
    _, applications = _daily(JobApplication.objects.all(), "created_at")
    by_source = {}
    for host, name in (("nextjobz", "NextJobz"), ("himalayas", "Himalayas"), ("jobicy", "Jobicy"), ("linkedin", "LinkedIn")):
        by_source[name] = jobs.filter(source_url__icontains=host).count()
    by_source["Employers"] = jobs.filter(source="partner").count()
    by_source["Company boards"] = max(0, jobs.count() - sum(by_source.values()))

    def url(name, query=""):
        return reverse(name) + query

    context.update({
        "kpis": [
            {"title": "Open jobs", "value": f"{jobs.count():,}", "foot": f"{bd:,} in Bangladesh · {jobs.count() - bd:,} remote",
             "icon": "work", "href": url("admin:jobs_job_changelist", "?is_active__exact=1")},
            {"title": "Users", "value": f"{User.objects.count():,}", "foot": f"+{User.objects.filter(date_joined__gte=week).count()} this week",
             "icon": "group", "href": url("admin:accounts_user_changelist")},
            {"title": "Applications", "value": f"{JobApplication.objects.count():,}",
             "foot": f"+{JobApplication.objects.filter(created_at__gte=week).count()} this week", "icon": "send",
             "href": url("admin:jobs_jobapplication_changelist")},
            {"title": "Mock interviews (7 days)", "value": mocks.count(),
             "foot": f"average score {round(mocks.aggregate(a=Avg('score'))['a'] or 0)}", "icon": "timer",
             "href": url("admin:career_mockinterview_changelist")},
        ],
        "todo": [
            {"label": "Employers waiting for verification", "n": pending_emp, "icon": "verified_user",
             "href": url("admin:console_employerprofile_changelist", "?status__exact=pending")},
            {"label": "Employer jobs waiting for review", "n": pending_jobs, "icon": "rule",
             "href": url("admin:jobs_job_changelist", "?review__exact=pending")},
        ],
        "shortcuts": [
            {"label": "Change site colours", "icon": "palette", "href": url("admin:console_sitesettings_changelist")},
            {"label": "Add a job", "icon": "add_box", "href": url("admin:jobs_job_add")},
            {"label": "Add a company", "icon": "domain_add", "href": url("admin:jobs_company_add")},
            {"label": "Add a rapid-fire question", "icon": "quiz", "href": url("admin:career_coachquestion_add")},
            {"label": "Coach timing", "icon": "timer", "href": url("admin:console_sitesettings_changelist")},
            {"label": "Open the website", "icon": "open_in_new", "href": settings.SITE_URL},
        ],
        "chart_activity": json.dumps({"labels": labels, "datasets": [
            {"label": "Sign-ups", "data": signups, "backgroundColor": "#6B4EFF", "borderColor": "#6B4EFF"},
            {"label": "Applications", "data": applications, "backgroundColor": "#FFC23D", "borderColor": "#FFC23D"}]}),
        "sources": sorted(({"name": k, "n": v, "pct": round(100 * v / max(1, jobs.count()))} for k, v in by_source.items()),
                          key=lambda x: -x["n"]),
        "latest_jobs": list(Job.objects.select_related("company").order_by("-posted_at")[:8]),
    })
    return context
