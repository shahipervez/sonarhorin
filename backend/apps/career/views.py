"""/api/career/ — resume vault, CV tailor, interview kits, practice and the streaming coach.

Every object is scoped to request.user (404 for anyone else's). AI-heavy endpoints use the "ai" throttle scope.
"""
import json
import logging

from django.db import transaction
from django.http import FileResponse, HttpResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.renderers import BaseRenderer, JSONRenderer
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core.uploads import UploadError, check_upload
from apps.cv.analyzer import extract_text
from apps.jobs.models import Job

from . import export, services
from .models import CoachMessage, InterviewKit, PracticeAttempt, Resume, TailoredResume
from .serializers import (AttemptSerializer, JobInput, KitListSerializer, KitSerializer, MessageSerializer, ResumeSerializer,
                          TailoredListSerializer, TailoredSerializer)

log = logging.getLogger("apps.career")


class AIThrottled:
    throttle_scope = "ai"

    def get_throttles(self):
        if self.request.method == "POST":
            return [ScopedRateThrottle()]
        return super().get_throttles()


def _job_payload(data, user):
    """Resolve job fields from a job id or the pasted text. Returns (job, title, company, requirements, responsibilities)."""
    s = JobInput(data=data)
    s.is_valid(raise_exception=True)
    v = s.validated_data
    job = None
    title, company = v.get("job_title", "").strip(), v.get("company", "").strip()
    reqs, resp = v.get("requirements", "").strip(), v.get("responsibilities", "").strip()
    if v.get("job_id"):
        job = get_object_or_404(Job.objects.select_related("company"), pk=v["job_id"], is_active=True)
        title = title or job.title
        company = company or job.company.name
        reqs = reqs or "\n".join(f"- {r}" for r in (job.requirements or []))
        resp = resp or job.description
    if not title:
        raise UploadError("Add the job title.")
    if len((reqs + resp).split()) < 5:
        raise UploadError("Paste the job's requirements or responsibilities (a few lines is enough).")
    resume = None
    if v.get("resume_id"):
        resume = get_object_or_404(Resume, pk=v["resume_id"], user=user)
    return job, title, company, reqs, resp, resume, v.get("template", "modern")


# --------------------------------------------------------------------------- resumes
class ResumeListCreate(AIThrottled, generics.ListCreateAPIView):
    """GET → my resumes. POST multipart {file, title?} or JSON {text, title?} → parsed resume."""

    serializer_class = ResumeSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        return Resume.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        f = request.FILES.get("file")
        title = (request.data.get("title") or "").strip()[:80]
        try:
            if f:
                check_upload(f)
                text, _ = extract_text(f, f.name)
                f.seek(0)
            else:
                text = (request.data.get("text") or "").strip()[:30000]
        except UploadError as e:
            return Response({"detail": str(e)}, status=400)
        except Exception:
            return Response({"detail": "Could not read this file. Is it password-protected or corrupted?"}, status=400)
        if len(text.split()) < 25:
            return Response({"detail": "We couldn't read enough text. Use a text-based PDF/DOCX, or paste your CV."}, status=422)
        profile, _ = services.build_profile(text)
        with transaction.atomic():
            first = not Resume.objects.filter(user=request.user).exists()
            r = Resume(user=request.user, title=title or (f.name.rsplit(".", 1)[0][:80] if f else "My CV"), text=text[:50000],
                       profile=profile, is_primary=first, original_name=(f.name[:255] if f else ""))
            if f:
                r.file.save(f.name, f, save=False)
            r.save()
        return Response(ResumeSerializer(r).data, status=201)


class ResumeDetail(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ResumeSerializer

    def get_queryset(self):
        return Resume.objects.filter(user=self.request.user)

    def perform_update(self, s):
        prof = s.validated_data.get("profile")
        extra = {"profile": services.normalize_profile(prof)} if prof is not None else {}
        r = s.save(**extra)
        if s.validated_data.get("is_primary"):
            Resume.objects.filter(user=self.request.user).exclude(pk=r.pk).update(is_primary=False)


class ResumeFile(APIView):
    """Owner-only download of the original upload (files are never publicly served)."""

    def get(self, request, pk):
        r = get_object_or_404(Resume, pk=pk, user=request.user)
        if not r.file:
            return Response({"detail": "No file stored for this CV."}, status=404)
        return FileResponse(r.file.open("rb"), as_attachment=True, filename=r.original_name or "cv")


# --------------------------------------------------------------------------- tailoring
class TailorListCreate(AIThrottled, generics.ListCreateAPIView):
    """POST {resume_id, job_id | job_title+requirements/responsibilities, company?, template?} → tailored CV."""

    def get_serializer_class(self):
        return TailoredListSerializer if self.request.method == "GET" else TailoredSerializer

    def get_queryset(self):
        return TailoredResume.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        try:
            job, title, company, reqs, resp, resume, template = _job_payload(request.data, request.user)
        except UploadError as e:
            return Response({"detail": str(e)}, status=400)
        resume = resume or Resume.objects.filter(user=request.user).first()
        if not resume:
            return Response({"detail": "Upload your CV first."}, status=400)
        job_text = f"REQUIREMENTS:\n{reqs}\n\nRESPONSIBILITIES:\n{resp}".strip()
        content, analysis, used_ai = services.tailor(resume.profile, title, company, job_text)
        t = TailoredResume.objects.create(user=request.user, resume=resume, job=job, job_title=title, company=company,
                                          job_text=job_text, template=template, content=content, analysis=analysis, ai=used_ai)
        return Response(TailoredSerializer(t).data, status=201)


def _rescore(t, content):
    from .match import match_report
    kw = t.analysis.get("keywords", [])
    matched, missing = services.keyword_match(content, kw)
    return {**t.analysis, "matched": [services.pretty(k) for k in matched], "missing": [services.pretty(k) for k in missing],
            "score_after": services.ats_score(content, kw), "report": match_report(content, t.job_title, t.job_text, kw)}


class TailorBullet(AIThrottled, APIView):
    """POST {text} → 2–3 stronger, truthful versions of one bullet + a tip."""

    def post(self, request, pk):
        from .match import improve_bullet
        t = get_object_or_404(TailoredResume, pk=pk, user=request.user)
        text = str(request.data.get("text", "")).strip()
        if len(text.split()) < 3:
            return Response({"detail": "Pick a bullet with a few words."}, status=400)
        return Response(improve_bullet(text, t.job_title, t.analysis.get("keywords", []), t.content))


class TailorGap(APIView):
    """POST {keyword, evidence?, target? ("exp:0"/"proj:1"), save_master?} — the user confirms they really have a
    skill the job asks for. Added to this CV (and the master CV if asked), then everything is re-scored."""

    def post(self, request, pk):
        from .match import apply_gap
        t = get_object_or_404(TailoredResume, pk=pk, user=request.user)
        kw, ev = request.data.get("keyword", ""), request.data.get("evidence", "")
        try:
            content = apply_gap(t.content, kw, ev, request.data.get("target", ""))
        except ValueError as e:
            return Response({"detail": str(e)}, status=400)
        t.content, t.analysis = content, _rescore(t, content)
        t.save(update_fields=["content", "analysis", "updated_at"])
        if request.data.get("save_master") and t.resume_id:
            r = t.resume
            master = apply_gap(r.profile or {}, kw)  # master CV: the skill only (its item order differs)
            master.pop("cover_letter", None)
            r.profile = master
            r.save(update_fields=["profile", "updated_at"])
        return Response(TailoredSerializer(t).data)


class TailorDetail(generics.RetrieveUpdateDestroyAPIView):
    """PATCH {content?, template?} — edits are re-scored against the same job keywords."""

    serializer_class = TailoredSerializer

    def get_queryset(self):
        return TailoredResume.objects.filter(user=self.request.user)

    def perform_update(self, s):
        t = s.instance
        content = s.validated_data.get("content")
        if content is not None:
            cover = str(content.get("cover_letter", t.content.get("cover_letter", "")))[:2500]
            content = services.normalize_profile(content)
            content["cover_letter"] = cover
            s.save(content=content, analysis=_rescore(t, content))
        else:
            s.save()


class TailorExport(APIView):
    """GET ?fmt=pdf|docx&doc=resume|cover  (not `format` — DRF reserves it)"""

    def get(self, request, pk):
        t = get_object_or_404(TailoredResume, pk=pk, user=request.user)
        fmt = request.query_params.get("fmt", "pdf")
        doc = request.query_params.get("doc", "resume")
        if fmt not in ("pdf", "docx") or doc not in ("resume", "cover"):
            return Response({"detail": "fmt must be pdf|docx and doc resume|cover"}, status=400)
        name = (t.content.get("name") or "cv").replace(" ", "_")
        slug = "".join(c for c in t.job_title if c.isalnum() or c in " -").strip().replace(" ", "_")[:40] or "job"
        if fmt == "pdf":
            data = export.resume_pdf(t.content, t.template) if doc == "resume" else export.cover_pdf(t.content, t.job_title, t.company, t.template)
            ctype = "application/pdf"
        else:
            data = export.resume_docx(t.content, t.template) if doc == "resume" else export.cover_docx(t.content, t.job_title, t.company)
            ctype = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        resp = HttpResponse(data, content_type=ctype)
        resp["Content-Disposition"] = f'attachment; filename="{name}_{"CV" if doc == "resume" else "Cover_Letter"}_{slug}.{fmt}"'
        return resp


# --------------------------------------------------------------------------- interview kits
class KitListCreate(AIThrottled, generics.ListCreateAPIView):
    """POST {job_id | job_title + requirements + responsibilities, company?, resume_id?} → interview kit."""

    def get_serializer_class(self):
        return KitListSerializer if self.request.method == "GET" else KitSerializer

    def get_queryset(self):
        return InterviewKit.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        try:
            job, title, company, reqs, resp, resume, _ = _job_payload(request.data, request.user)
        except UploadError as e:
            return Response({"detail": str(e)}, status=400)
        if resume is None and request.data.get("resume_id") is None:
            resume = Resume.objects.filter(user=request.user).first()
        kit, used_ai = services.interview_kit(title, company, reqs, resp, resume.profile if resume else None)
        k = InterviewKit.objects.create(user=request.user, resume=resume, job=job, job_title=title, company=company,
                                        requirements=reqs, responsibilities=resp, kit=kit, ai=used_ai)
        return Response(KitSerializer(k).data, status=201)


class KitDetail(generics.RetrieveDestroyAPIView):
    serializer_class = KitSerializer

    def get_queryset(self):
        return InterviewKit.objects.filter(user=self.request.user)


class Practice(AIThrottled, APIView):
    """GET → my attempts. POST {question_id, answer} → scored feedback + improved answer."""

    def get(self, request, pk):
        k = get_object_or_404(InterviewKit, pk=pk, user=request.user)
        return Response(AttemptSerializer(k.attempts.all()[:50], many=True).data)

    def post(self, request, pk):
        k = get_object_or_404(InterviewKit, pk=pk, user=request.user)
        qid = str(request.data.get("question_id", ""))[:20]
        answer = str(request.data.get("answer", "")).strip()[:5000]
        q = next((x for x in k.kit.get("questions", []) if x["id"] == qid), None)
        if not q:
            return Response({"detail": "Unknown question."}, status=400)
        if len(answer.split()) < 5:
            return Response({"detail": "Write or say a little more — at least a sentence or two."}, status=400)
        keywords = services.job_keywords(f"{k.job_title}\n{k.requirements}\n{k.responsibilities}", 12)
        fb, used_ai = services.answer_feedback(q["question"], answer, k.job_title, keywords,
                                               k.resume.profile if k.resume_id and k.resume else None)
        fb["ai"] = used_ai
        a = PracticeAttempt.objects.create(kit=k, question_id=qid, question=q["question"], answer=answer, feedback=fb)
        return Response(AttemptSerializer(a).data, status=201)


class EventStreamRenderer(BaseRenderer):
    media_type = "text/event-stream"
    format = "sse"

    def render(self, data, accepted_media_type=None, renderer_context=None):
        return json.dumps(data).encode() if data is not None else b""


class CoachChat(AIThrottled, APIView):
    """GET → history. POST {message} → text/event-stream of `data: {"t": "..."}` chunks, then `data: {"done": true}`."""

    renderer_classes = [JSONRenderer, EventStreamRenderer]

    def get(self, request, pk):
        k = get_object_or_404(InterviewKit, pk=pk, user=request.user)
        return Response(MessageSerializer(k.messages.all()[:200], many=True).data)

    def delete(self, request, pk):
        k = get_object_or_404(InterviewKit, pk=pk, user=request.user)
        k.messages.all().delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    def post(self, request, pk):
        k = get_object_or_404(InterviewKit.objects.select_related("resume"), pk=pk, user=request.user)
        message = str(request.data.get("message", "")).strip()[:4000]
        if not message:
            return Response({"detail": "Type a message."}, status=400)
        history = list(k.messages.values("role", "content"))[-12:]
        CoachMessage.objects.create(kit=k, role="user", content=message)

        def events():
            out = []
            try:
                for chunk in services.coach_stream(k, history, message):
                    out.append(chunk)
                    yield f"data: {json.dumps({'t': chunk})}\n\n"
            finally:
                text = "".join(out).strip()
                if text:
                    CoachMessage.objects.create(kit=k, role="assistant", content=text)
            yield f"data: {json.dumps({'done': True})}\n\n"

        resp = StreamingHttpResponse(events(), content_type="text/event-stream")
        resp["Cache-Control"] = "no-cache"
        resp["X-Accel-Buffering"] = "no"
        return resp


class Overview(APIView):
    """Counts for the dashboard."""

    def get(self, request):
        u = request.user
        return Response({
            "resumes": Resume.objects.filter(user=u).count(),
            "tailored": TailoredResume.objects.filter(user=u).count(),
            "kits": InterviewKit.objects.filter(user=u).count(),
            "practice": PracticeAttempt.objects.filter(kit__user=u).count(),
        })


# --------------------------------------------------------------------------- timed mock interview
def _mock_state(m, question=None):
    from . import mock
    out = {"id": m.id, "job_title": m.job_title, "company": m.company, "stage": m.stage, "config": m.config,
           "progress": {"mcq_done": sum(a["kind"] == "mcq" for a in m.answers),
                        "mcq_total": min(m.config.get("mcq_count", 0), len(m.mcq_pool)),
                        "open_done": sum(a["kind"] == "open" for a in m.answers), "open_total": len(m.open_pool)},
           "kit": m.kit_id, "created_at": m.created_at}
    if m.stage == "done":
        out.update(report=m.report, answers=m.answers, score=m.score)
    elif question is None and m.current:
        pool = m.mcq_pool if m.stage == "mcq" else m.open_pool
        q = next((x for x in pool if x["id"] == m.current["id"]), None)
        if q:
            out["question"] = mock.public(q, m.stage)
            out["elapsed"] = round(mock._elapsed(m), 2)
    if question is not None:
        out["question"], out["elapsed"] = question, 0
    return out


class MockListCreate(AIThrottled, APIView):
    """GET → my mock interviews. POST {kit_id} or {job_id | job_title + requirements…, resume_id?} → first question."""

    def get(self, request):
        from .models import MockInterview
        return Response([{"id": m.id, "job_title": m.job_title, "company": m.company, "score": m.score, "stage": m.stage,
                          "created_at": m.created_at} for m in MockInterview.objects.filter(user=request.user)[:30]])

    def post(self, request):
        import random
        from . import mock
        from .models import MockInterview
        kit = None
        if request.data.get("kit_id"):
            kit = get_object_or_404(InterviewKit, pk=request.data["kit_id"], user=request.user)
            job, title, company, reqs, resp, resume = kit.job, kit.job_title, kit.company, kit.requirements, kit.responsibilities, kit.resume
        else:
            try:
                job, title, company, reqs, resp, resume, _ = _job_payload(request.data, request.user)
            except UploadError as e:
                return Response({"detail": str(e)}, status=400)
        cfg = mock.settings_config()
        if cfg["open_count"] and kit is None:
            k, used_ai = services.interview_kit(title, company, reqs, resp, resume.profile if resume else None)
            kit = InterviewKit.objects.create(user=request.user, resume=resume, job=job, job_title=title, company=company,
                                              requirements=reqs, responsibilities=resp, kit=k, ai=used_ai)
        rnd = random.Random()
        m = MockInterview.objects.create(
            user=request.user, kit=kit, resume=resume, job=job, job_title=title, company=company,
            job_text=f"{title}\n{reqs}\n{resp}", config=cfg,
            mcq_pool=mock.build_mcq_pool(title, company, reqs, resp, rnd) if cfg["mcq_count"] else [],
            open_pool=mock.build_open_pool(kit.kit, cfg["open_count"], rnd) if kit and cfg["open_count"] else [])
        if not m.mcq_pool and not m.open_pool:
            m.delete()
            return Response({"detail": "The coach is switched off (0 questions) — ask the admin."}, status=400)
        if not m.mcq_pool:
            m.stage = "open"
            m.save(update_fields=["stage"])
        return Response(_mock_state(m), status=201)  # the clock starts when the candidate asks for the first question


class MockDetail(APIView):
    def get(self, request, pk):
        from .models import MockInterview
        return Response(_mock_state(get_object_or_404(MockInterview, pk=pk, user=request.user)))

    def delete(self, request, pk):
        from .models import MockInterview
        get_object_or_404(MockInterview, pk=pk, user=request.user).delete()
        return Response(status=204)


class MockAnswer(APIView):
    """POST {id, choice} (rapid-fire) or {id, text, start_seconds} (interview) → result + the next question / report."""

    def post(self, request, pk):
        from . import mock
        from .models import MockInterview
        with transaction.atomic():
            m = get_object_or_404(MockInterview.objects.select_for_update(), pk=pk, user=request.user)
            result, err = mock.answer(m, request.data, m.resume.profile if m.resume_id and m.resume else None)
            if err:
                return Response({"detail": err, **_mock_state(m)}, status=409)
            m.save(update_fields=["answers", "current"])
        return Response({"result": result, **_mock_state(m)})


class MockNext(APIView):
    """POST → the current question (same clock if already served) or the next one / the report."""

    def post(self, request, pk):
        from . import mock
        from .models import MockInterview
        with transaction.atomic():
            m = get_object_or_404(MockInterview.objects.select_for_update(), pk=pk, user=request.user)
            if m.stage == "done" or m.current:
                return Response(_mock_state(m))
            q = mock.serve_next(m)
        return Response(_mock_state(m, q))
