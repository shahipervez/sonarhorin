"""One small endpoint the dashboard polls every few seconds, so everything shows up live in one place.

GET /api/jobs/live/?since=<iso>   → counts, newest jobs, my applications, network, pitch, and an activity feed.
Cheap queries only (counts + a handful of rows); cached per user for 5 s to absorb bursts.
"""
from datetime import timedelta

from django.core.cache import cache
from django.db.models import Count, Q
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Company, JobApplication

STATUS_LABEL = dict(JobApplication.STATUS)


def _logo(request, c):
    from .logos import logo_url
    return logo_url(c, request)


def _job(request, j):
    return {"id": j.id, "title": j.title, "company": j.company.name, "color": j.company.color, "logo": _logo(request, j.company),
            "location": j.location, "type": j.job_type, "channel": j.effective_channel(), "posted_at": j.posted_at.isoformat(),
            "source": j.source}


def build_live(request):
    u, now = request.user, timezone.now()
    day = now - timedelta(hours=24)
    from .views import open_jobs
    jobs = open_jobs().order_by()
    agg = jobs.aggregate(total=Count("id"), today=Count("id", filter=Q(posted_at__gte=day)),
                         interns=Count("id", filter=Q(job_type="internship")),
                         interns_today=Count("id", filter=Q(job_type="internship", posted_at__gte=day)),
                         remote=Count("id", filter=Q(remote=True)))
    newest = list(jobs.select_related("company").order_by("-posted_at")[:6])

    apps = JobApplication.objects.filter(user=u).select_related("job__company")
    counts = {k: v for k, v in apps.values_list("status").annotate(n=Count("id")).values_list("status", "n")}
    recent_apps = list(apps.order_by("-created_at")[:5])

    out = {
        "now": now.isoformat(),
        "jobs": {**agg, "companies": Company.objects.filter(jobs__is_active=True).distinct().count(),
                 "newest": [_job(request, j) for j in newest]},
        "applications": {"total": sum(counts.values()), "counts": counts,
                         "recent": [{"id": a.id, "job": a.job.title, "company": a.job.company.name, "status": a.status,
                                     "label": STATUS_LABEL.get(a.status, a.status), "at": (a.sent_at or a.created_at).isoformat()}
                                    for a in recent_apps]},
    }

    # other apps — each optional so one missing table never breaks the dashboard
    try:
        from apps.network.models import Connection, Message
        out["network"] = {"connections": Connection.objects.filter(Q(from_user=u) | Q(to_user=u), status="accepted").count(),
                          "incoming": Connection.objects.filter(to_user=u, status="pending").count(),
                          "unread": Message.objects.filter(recipient=u, read_at__isnull=True, hidden=False).count()}
    except Exception:
        out["network"] = None
    try:
        from apps.startups.models import Pitch
        p = Pitch.objects.filter(user=u).order_by("-updated_at").first()
        out["pitch"] = {"name": p.name, "status": p.status, "label": p.get_status_display(), "updated_at": p.updated_at.isoformat()} if p else None
    except Exception:
        out["pitch"] = None
    try:
        from apps.cv.models import CVAnalysis
        cv = CVAnalysis.objects.filter(user=u).first()
        out["cv"] = {"risk": cv.rejection_probability, "at": cv.created_at.isoformat()} if cv else None
    except Exception:
        out["cv"] = None
    try:
        from apps.certifications.models import Certificate
        out["certificates"] = Certificate.objects.filter(user=u).count()
    except Exception:
        out["certificates"] = 0
    try:
        from apps.portfolio.models import Portfolio
        s = Portfolio.objects.filter(user=u).first()
        out["site"] = {"published": s.published, "views": s.views} if s else None
    except Exception:
        out["site"] = None
    try:
        from .scheduler import INTERVAL_MINUTES, get_status
        st = get_status()
        nxt = None
        if st["last_run"]:
            nxt = (parse_datetime(st["last_run"]) + timedelta(minutes=INTERVAL_MINUTES)).isoformat()
        out["import"] = {"running": st["is_running"], "last_run": st["last_run"], "next_run": nxt, "interval_minutes": INTERVAL_MINUTES}
    except Exception:
        out["import"] = None

    # activity feed: newest jobs + my application events, newest first
    feed = [{"kind": "internship" if j.job_type == "internship" else "job", "at": j.posted_at.isoformat(),
             "text": f"{j.company.name} posted “{j.title}”", "to": "/internships" if j.job_type == "internship" else "/jobs"} for j in newest]
    feed += [{"kind": "application", "at": (a.sent_at or a.created_at).isoformat(),
              "text": f"{a.job.company.name}: {STATUS_LABEL.get(a.status, a.status)}", "to": "/applications"} for a in recent_apps]
    if out["pitch"]:
        feed.append({"kind": "pitch", "at": out["pitch"]["updated_at"], "text": f"Pitch “{out['pitch']['name']}”: {out['pitch']['label']}", "to": "/startup#builder"})
    feed.sort(key=lambda e: e["at"], reverse=True)
    out["feed"] = feed[:10]
    return out


class LiveDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        key = f"live-dash:{request.user.pk}"
        data = cache.get(key)
        if data is None:
            data = build_live(request)
            cache.set(key, data, 5)
        since = parse_datetime(request.query_params.get("since") or "")
        if since:
            data = {**data, "fresh": sum(1 for e in data["feed"] if parse_datetime(e["at"]) > since)}
        return Response(data)
