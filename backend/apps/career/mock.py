"""Timed mock interview.

Round 1 — rapid-fire: multiple-choice questions, a few seconds each (admin setting, default 4 s). Questions come from
the job itself ("Know the job": its real requirements and duties), the admin-editable bank filtered by the job's
skills, and interview judgement. The next question adapts: right answer → harder, wrong → easier.
Round 2 — interview: open questions from the job's interview kit; the candidate must START answering within a few
seconds (default 4 s) and has a fixed time to answer by voice or typing.
Questions are served one at a time and the server times them, so a reload never buys extra seconds.
"""
import random

from django.utils import timezone
from django.utils.dateparse import parse_datetime

from . import services

GRACE_MCQ = 1.5  # network latency allowance (seconds)
GRACE_OPEN = 6
SLOW_START_PENALTY = 10

OPEN_AREAS = {"technical": "Technical answers", "role": "Role knowledge", "behavioral": "Behavioral answers",
              "situational": "Situational thinking", "hr": "HR & about you"}
TIPS = {
    "Know the job": "Read the job post twice before the interview; list its top 5 requirements and one example of each from your CV.",
    "Skills": "Revise the tools the job names — do one small hands-on task with each this week.",
    "Communication": "Answer in 3 parts: the point, one example, the next step. Practise out loud for 60 seconds.",
    "Teamwork": "Prepare one story where you helped a team through a problem — what YOU did, and the result.",
    "Problem solving": "Practise thinking aloud: break the problem into parts, say your first step, ask one smart question.",
    "Customer focus": "Use listen → check → clear next step with a time. Practise one complaint scenario.",
    "Time management": "Learn to say: deadline, impact, who decides the order — and warn early when something slips.",
    "Professionalism": "Review workplace basics: confidentiality, being on time, informing early.",
    "HR & about you": "Write and rehearse a 60-second 'Tell me about yourself' and a researched salary range.",
    "Behavioral answers": "Use STAR every time and finish with a result — ideally a number.",
    "Technical answers": "For each skill in the job, prepare one concrete project example: what, how, result.",
    "Role knowledge": "Explain what this role does day to day and how you'd learn it in your first month.",
    "Situational thinking": "Answer 'what would you do' with a plan: learn → do a small part → own it, and ask for feedback.",
    "Speed": "Practise short rounds daily: read the question once, decide, move on. Start talking within a few seconds.",
}
OTHER_SKILLS = ["Photoshop", "AutoCAD", "Tally", "Java", "Figma", "Salesforce", "Kotlin", "SAP", "Illustrator", "C++",
                "Swift", "Laravel", "Premiere Pro", "MATLAB", "SolidWorks", "Tableau", "Power BI", "Excel", "Python",
                "SQL", "Accounting", "Digital marketing", "Negotiation", "Customer service", "Lab safety"]
OTHER_DUTIES = ["Design the company logo and brand guide", "Operate heavy machinery on the factory floor",
                "Prepare patients for surgery", "Pilot the company's delivery drones", "Teach weekend art classes",
                "Repair diesel engines in the workshop", "Cook meals for the staff canteen", "Drive the night delivery van"]


def settings_config():
    from apps.console.models import SiteSettings
    s = SiteSettings.get()
    return {"mcq_seconds": s.coach_mcq_seconds, "mcq_count": s.coach_mcq_count, "think_seconds": s.coach_think_seconds,
            "answer_seconds": s.coach_answer_seconds, "open_count": s.coach_open_count}


def _job_terms(text):
    return services.job_keywords(text, 24)


def _mcq(qid, area, difficulty, text, options, answer, why, rnd):
    """Options shuffled per session; the correct index is kept server-side."""
    order = list(range(len(options)))
    rnd.shuffle(order)
    return {"id": qid, "area": area, "difficulty": difficulty, "text": text, "options": [options[i] for i in order],
            "answer": order.index(answer), "why": why}


def build_mcq_pool(job_title, company, requirements, responsibilities, rnd):
    from .models import CoachQuestion
    text = f"{job_title}\n{requirements}\n{responsibilities}"
    low = text.lower()
    terms = _job_terms(text)
    pool = []
    # 1. Know the job — built from this job post
    real = [services.pretty(t) for t in terms if len(t) > 2][:8]
    if real:
        fake = [s for s in OTHER_SKILLS if not services._has_term(low, s.lower())]
        rnd.shuffle(fake)
        for k in real[:2]:
            if len(fake) >= 3:
                opts = [k] + [fake.pop() for _ in range(3)]
                pool.append(_mcq(f"j{len(pool)}", "Know the job", 1, f"Which of these does the {job_title} job ask for?",
                                 opts, 0, f"The job post lists {k}.", rnd))
    duties = [services.BULLET.sub("", ln).strip() for ln in responsibilities.splitlines() if 25 <= len(ln.strip()) <= 160]
    if duties:
        d = rnd.choice(duties)
        wrong = rnd.sample(OTHER_DUTIES, 3)
        pool.append(_mcq("jd", "Know the job", 2, f"Which of these is one of this role's duties{f' at {company}' if company else ''}?",
                         [services._clip(d, 140)] + wrong, 0, "Straight from the job's responsibilities.", rnd))
    # 2. Bank — skills that match this job, plus interview judgement for any job
    for q in CoachQuestion.objects.filter(active=True):
        skills = [s.strip().lower() for s in q.skills.split(",") if s.strip()]
        if skills and not any(services._has_term(low, s) for s in skills):
            continue
        if not isinstance(q.options, list) or len(q.options) != 4 or q.answer_index > 3:
            continue
        pool.append(_mcq(f"b{q.pk}", q.area, q.difficulty, q.text, q.options, q.answer_index, q.explanation, rnd))
    return pool


def build_open_pool(kit, count, rnd):
    qs = list(kit.get("questions", []))
    by_cat = {}
    for q in qs:
        by_cat.setdefault(q.get("category"), []).append(q)
    picked, order = [], ["hr", "technical", "behavioral", "situational", "role"]
    while len(picked) < count and any(by_cat.values()):
        for c in order:
            if by_cat.get(c) and len(picked) < count:
                picked.append(by_cat[c].pop(rnd.randrange(len(by_cat[c]))))
    return [{"id": f"o{i}", "area": OPEN_AREAS.get(q.get("category"), "Role knowledge"), "question": q["question"],
             "why": q.get("why", ""), "key_points": q.get("key_points", [])[:4], "model": q.get("answer", "")}
            for i, q in enumerate(picked)]


# ------------------------------------------------------------------ serving
def _now():
    return timezone.now()


def public(q, stage):
    if stage == "mcq":
        return {"id": q["id"], "kind": "mcq", "area": q["area"], "text": q["text"], "options": q["options"]}
    return {"id": q["id"], "kind": "open", "area": q["area"], "text": q["question"], "why": q.get("why", "")}


def _asked(m):
    return {a["id"] for a in m.answers}


def _next_mcq(m):
    cfg = m.config
    done = [a for a in m.answers if a["kind"] == "mcq"]
    if len(done) >= cfg["mcq_count"]:
        return None
    left = [q for q in m.mcq_pool if q["id"] not in _asked(m)]
    if not left:
        return None
    target = 1
    for a in done:  # adaptive difficulty
        target = min(3, target + 1) if a["correct"] else max(1, target - 1)
    recent = [a["area"] for a in done[-2:]]
    rnd = random.Random(f"{m.pk}-{len(done)}")
    # first questions: know the job; then closest difficulty, avoid repeating the same area
    if len(done) < 2:
        job_q = [q for q in left if q["area"] == "Know the job"]
        if job_q:
            return rnd.choice(job_q)
    skill_left = [q for q in left if q["area"] == "Skills"]
    asked_skills = sum(1 for a in done if a["area"] == "Skills")
    cands = skill_left if skill_left and asked_skills < max(1, cfg["mcq_count"] // 3) and len(done) % 2 == 0 else left
    cands = [q for q in cands if q["area"] not in recent] or cands
    best = min(abs(q["difficulty"] - target) for q in cands)
    return rnd.choice([q for q in cands if abs(q["difficulty"] - target) == best])


def _next_open(m):
    left = [q for q in m.open_pool if q["id"] not in _asked(m)]
    return left[0] if left else None


def serve_next(m):
    """Move to the next question (or the next round / the report). Saves the model."""
    q = _next_mcq(m) if m.stage == "mcq" else None
    if m.stage == "mcq" and q is None:
        m.stage = "open"
    if m.stage == "open":
        q = _next_open(m)
        if q is None:
            finish(m)
    if q is not None:
        m.current = {"id": q["id"], "served_at": _now().isoformat()}
    m.save(update_fields=["stage", "current", "answers", "report", "score", "finished_at"])
    return public(q, m.stage) if q is not None else None


def _elapsed(m):
    t = parse_datetime(m.current.get("served_at", "")) if m.current else None
    return (_now() - t).total_seconds() if t else 0


def answer(m, data, profile=None):
    """Grade the current question. → (result for the candidate, error or None)."""
    if m.stage == "done":
        return None, "This mock interview is finished."
    qid = str(data.get("id", ""))
    if not m.current or qid != m.current.get("id"):
        return None, "That question is no longer open — load the current one."
    took = round(_elapsed(m), 2)
    cfg = m.config
    if m.stage == "mcq":
        q = next(x for x in m.mcq_pool if x["id"] == qid)
        choice = data.get("choice")
        timeout = took > cfg["mcq_seconds"] + GRACE_MCQ or choice is None
        try:
            choice = None if choice is None else int(choice)
        except (TypeError, ValueError):
            choice = None
        correct = (not timeout) and choice == q["answer"]
        rec = {"id": qid, "kind": "mcq", "area": q["area"], "text": q["text"], "options": q["options"], "choice": choice,
               "answer": q["answer"], "correct": correct, "timeout": timeout, "seconds": took, "why": q["why"]}
        result = {k: rec[k] for k in ("id", "correct", "timeout", "answer", "why", "seconds")}
    else:
        q = next(x for x in m.open_pool if x["id"] == qid)
        text = str(data.get("text", "")).strip()[:5000]
        try:
            start = max(0.0, float(data.get("start_seconds", 0)))
        except (TypeError, ValueError):
            start = cfg["think_seconds"] + 1
        slow = start > cfg["think_seconds"] + 0.5
        over = took > cfg["think_seconds"] + cfg["answer_seconds"] + GRACE_OPEN
        keywords = services.job_keywords(m.job_text, 12)
        if len(text.split()) < 3:
            fb, used_ai = {"score": 0, "verdict": "No answer in time.", "strengths": [],
                           "improve": ["Start talking within the time — even one honest sentence beats silence.",
                                       "Use STAR: situation, task, action, result."], "improved_answer": q.get("model", "")}, False
        else:
            fb, used_ai = services.answer_feedback(q["question"], text, m.job_title, keywords, profile)
        score = fb.get("score", 0) - (SLOW_START_PENALTY if slow and fb.get("score") else 0) - (10 if over and fb.get("score") else 0)
        score = max(0, min(100, score))
        if slow:
            fb.setdefault("improve", []).insert(0, f"Start answering within {cfg['think_seconds']} seconds — you took {start:.1f}s.")
        rec = {"id": qid, "kind": "open", "area": q["area"], "text": q["question"], "answer": text, "score": score,
               "start_seconds": round(start, 1), "slow_start": slow, "overtime": over, "seconds": took,
               "feedback": {k: fb.get(k) for k in ("verdict", "strengths", "improve", "improved_answer")}, "ai": used_ai,
               "model": q.get("model", "")}
        result = {"id": qid, "score": score, "slow_start": slow, "verdict": fb.get("verdict", ""),
                  "improve": (fb.get("improve") or [])[:3]}
    m.answers = m.answers + [rec]
    m.current = {}
    return result, None


def finish(m):
    mcq = [a for a in m.answers if a["kind"] == "mcq"]
    opn = [a for a in m.answers if a["kind"] == "open"]
    mcq_score = round(100 * sum(a["correct"] for a in mcq) / len(mcq)) if mcq else None
    open_score = round(sum(a["score"] for a in opn) / len(opn)) if opn else None
    if mcq_score is not None and open_score is not None:
        overall = round(0.4 * mcq_score + 0.6 * open_score)
    else:
        overall = mcq_score if open_score is None else open_score
    areas = {}
    for a in mcq:
        areas.setdefault(a["area"], []).append(100 if a["correct"] else 0)
    for a in opn:
        areas.setdefault(a["area"], []).append(a["score"])
    timed = [not a["timeout"] for a in mcq] + [not a["slow_start"] for a in opn]
    if timed:
        areas["Speed"] = [100 * sum(timed) / len(timed)]
    area_list = sorted(({"area": k, "score": round(sum(v) / len(v)), "questions": len(v)} for k, v in areas.items()),
                       key=lambda x: x["score"])
    practice = [{"area": a["area"], "score": a["score"], "tip": TIPS.get(a["area"], "Practise this area with the questions above.")}
                for a in area_list if a["score"] < 70][:5]
    for a in sorted(opn, key=lambda x: x["score"])[:2]:  # the weakest spoken answers get their own concrete fixes
        if a["score"] < 70 and a["feedback"].get("improve"):
            practice.append({"area": a["area"], "score": a["score"], "question": a["text"], "tip": a["feedback"]["improve"][0]})
    strong = [a["area"] for a in area_list if a["score"] >= 80]
    level = ("Interview-ready — keep it sharp." if overall >= 80 else "Good base — polish the areas below." if overall >= 60
             else "Keep practising — focus on the areas below first.")
    m.report = {"overall": overall, "mcq_score": mcq_score, "open_score": open_score, "level": level,
                "mcq": {"correct": sum(a["correct"] for a in mcq), "total": len(mcq), "timeouts": sum(a["timeout"] for a in mcq),
                        "avg_seconds": round(sum(a["seconds"] for a in mcq) / len(mcq), 1) if mcq else None},
                "areas": area_list, "practice": practice, "strong": strong}
    m.score = overall
    m.stage = "done"
    m.current = {}
    m.finished_at = _now()

