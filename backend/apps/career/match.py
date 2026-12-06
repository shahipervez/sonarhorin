"""Job-match engine for CV Studio (Jobsuit-style, but truthful by construction).

* match_report  — requirement-by-requirement check (met / partial / missing + the CV line that proves it),
                  section scores with concrete fixes, ATS checks, and one "job match" percentage.
* improve_bullet — 2–3 stronger versions of ONE bullet. Never adds numbers, tools, employers or facts that the
                  bullet/CV doesn't already contain; where a number would help we return a tip, not a made-up metric.
* apply_gap     — the user confirms a missing keyword ("yes, I used Excel for …"): it is added to skills (and,
                  if they wrote where, as a bullet on that item). Only the user's own words go in.
"""
import json
import re

from apps.core import ai
from apps.cv.analyzer import ACTION_VERBS, WEAK_PHRASES

from .services import VOCAB, _clip, _has_term, _norm, job_keywords, keyword_match, normalize_profile, pretty, profile_text

BULLET = re.compile(r"^\s*(?:[-*•▪●◦‣·–]|\d{1,2}[.)])\s+")
SOFT = {"communication", "teamwork", "leadership", "problem solving", "time management", "critical thinking",
        "attention to detail", "stakeholder management", "english", "bangla", "presentation"}
STOPWORDS = set("""a an the and or of to in for on with at by from as is are be will you your our we they this that it
must should able ability strong good excellent knowledge experience years year plus preferred required candidate role job
work working team skills skill using use including etc other new well within across into about least minimum relevant
related fresh freshers graduate degree any basic understanding familiarity hands have has can who what such per like
also more most both all their them need needs want looking ideal""".split())
YEARS_RX = re.compile(r"(\d{1,2})\s*\+?\s*(?:-|–|to)?\s*\d{0,2}\s*(?:years?|yrs?)", re.I)
DEGREE_RX = re.compile(r"\b(bachelor|master|b\.?\s?sc|m\.?\s?sc|bba|mba|graduate|diploma|hsc|ph\.?d|degree)\b", re.I)
METRIC_RX = re.compile(r"\d|%|percent|\btk\b|৳|\$")
FIRST_PERSON = re.compile(r"^\s*(i|my|me)\b", re.I)
WEAK_START = re.compile(r"^\s*(worked on|working on|responsible for|helped( to)?|assisted( in| with)?|did|was involved in|"
                        r"participated in|handled|in charge of|tasked with|duties included)\s+", re.I)
VERB_FOR = [  # weak opening → stronger, truthful verb (meaning kept)
    (re.compile(r"^(responsible for|in charge of|handled|tasked with|duties included)\s+", re.I), "Managed "),
    (re.compile(r"^(worked on|working on|did)\s+", re.I), "Built "),
    (re.compile(r"^(helped( to)?|assisted( in| with)?)\s+", re.I), "Supported "),
    (re.compile(r"^(participated in|was involved in)\s+", re.I), "Contributed to "),
]


# --------------------------------------------------------------------------- reading the job
def requirement_lines(job_text: str, limit: int = 14):
    """The job's individual asks — bullet lines first, else sentences — without headings and fluff."""
    lines = []
    for raw in (job_text or "").splitlines():
        s = BULLET.sub("", raw).strip(" -•\t")
        if not s or len(s) < 8 or re.fullmatch(r"[A-Z &/]+:?", s) or s.endswith(":"):
            continue
        lines.extend(x.strip() for x in re.split(r"(?<=[.;])\s+(?=[A-Z])", s) if len(x.strip()) >= 8)
    seen, out = set(), []
    for l in lines:
        k = _norm(l)[:60]
        if k not in seen:
            seen.add(k)
            out.append(_clip(l, 220))
    return out[:limit]


def _content_words(s):
    return [w for w in re.findall(r"[a-z][a-z0-9+#./-]{2,}", _norm(s)) if w not in STOPWORDS]


def _cv_lines(p):
    out = [("Summary", p["summary"]), ("Skills", ", ".join(p["skills"]))]
    for e in p["experience"]:
        out += [(f'{e["role"]} — {e["org"]}'.strip(" —"), b) for b in e["bullets"]] or [(e["role"], f'{e["role"]} {e["org"]}')]
    for pr in p["projects"]:
        out += [(pr["name"], f'{pr["tech"]}')] + [(pr["name"], b) for b in pr["bullets"]]
    for ed in p["education"]:
        out.append(("Education", " ".join(v for v in ed.values() if v)))
    out += [("Certifications", c) for c in p["certifications"]] + [("Achievements", a) for a in p["achievements"]]
    return [(w, t) for w, t in out if t and t.strip()]


def _requirement(req, p, cv_lines, cv_low, keywords):
    low = _norm(req)
    kws = [k for k in keywords if _has_term(low, k)] or [t for t in VOCAB if len(t) > 2 and _has_term(low, t)][:4]
    years = YEARS_RX.search(req)
    if years and "experience" in low:
        need = int(years.group(1))
        have = len(p["experience"])
        if need == 0:
            return {"text": req, "status": "met", "evidence": "", "keywords": [], "kind": "experience"}
        status = "partial" if have else "missing"
        return {"text": req, "status": status, "kind": "experience", "keywords": [],
                "evidence": (f'{have} role(s) listed — show how long and what you did' if have else ""),
                "fix": "Count internships, part-time work, freelancing and big projects — with dates." if not have else ""}
    if DEGREE_RX.search(req) and not kws:
        ok = bool(p["education"])
        ed = p["education"][0] if ok else {}
        return {"text": req, "status": "met" if ok else "missing", "kind": "education", "keywords": [],
                "evidence": " ".join(v for v in (ed.get("degree"), ed.get("institution")) if v)}
    if kws:
        hit = [k for k in kws if _has_term(cv_low, k)]
        status = "met" if len(hit) == len(kws) else "partial" if hit else "missing"
        ev = next(((w, t) for w, t in cv_lines if any(_has_term(_norm(t), k) for k in (hit or kws))), None)
        return {"text": req, "status": status, "kind": "skill", "keywords": [pretty(k) for k in kws],
                "missing": [pretty(k) for k in kws if k not in hit],
                "evidence": f"{ev[0]}: {_clip(ev[1], 140)}" if ev and hit else ""}
    words = set(_content_words(req))
    if not words:
        return None
    best, best_line = 0.0, None
    for w, t in cv_lines:
        ov = len(words & set(_content_words(t))) / len(words)
        if ov > best:
            best, best_line = ov, (w, t)
    status = "met" if best >= 0.5 else "partial" if best >= 0.25 else "missing"
    return {"text": req, "status": status, "kind": "duty", "keywords": [],
            "evidence": f"{best_line[0]}: {_clip(best_line[1], 140)}" if best_line and status != "missing" else ""}


# --------------------------------------------------------------------------- sections + ATS
def _bullets(p):
    return [b for e in p["experience"] for b in e["bullets"]] + [b for pr in p["projects"] for b in pr["bullets"]]


def section_scores(p, keywords):
    top = keywords[:8]
    out = []
    s_words = len(p["summary"].split())
    s_fix = []
    if not p["summary"]:
        s_fix.append("Add a 2–3 line summary that names the role and your strongest proof.")
    elif s_words < 25:
        s_fix.append("Summary is very short — add your best project or result.")
    elif s_words > 90:
        s_fix.append("Summary is long — keep it under 80 words.")
    s_hits = [k for k in top if _has_term(_norm(p["summary"] + " " + p["headline"]), k)]
    if p["summary"] and len(s_hits) < 2 and top:
        s_fix.append("Mention 2–3 of the job's key skills in the summary (only ones you have).")
    out.append({"section": "Summary", "score": max(10, 100 - 30 * len(s_fix)), "fixes": s_fix})

    k_fix = []
    if len(p["skills"]) < 6:
        k_fix.append("List at least 6–8 real skills.")
    matched_top = [k for k in top if any(_has_term(_norm(s), k) for s in p["skills"][:8])]
    if top and len(matched_top) < min(3, len(top)):
        k_fix.append("Put the skills this job asks for (that you have) in the first row.")
    if len(p["skills"]) > 20:
        k_fix.append("Too many skills — keep the 12–16 most relevant.")
    out.append({"section": "Skills", "score": max(10, 100 - 30 * len(k_fix)), "fixes": k_fix})

    bl = _bullets(p)
    b_fix = []
    if not bl:
        b_fix.append("Add experience or project bullets — what you did and what changed because of it.")
    else:
        weak = [b for b in bl if WEAK_START.match(b)]
        no_verb = [b for b in bl if not any(b.lower().startswith(v[:-2]) for v in ACTION_VERBS) and not WEAK_START.match(b)]
        metric = [b for b in bl if METRIC_RX.search(b)]
        long = [b for b in bl if len(b.split()) > 32]
        fp = [b for b in bl if FIRST_PERSON.match(b)]
        if weak:
            b_fix.append(f"{len(weak)} bullet(s) start weakly (“{_clip(weak[0], 40)}”) — use ✨ Improve.")
        if len(metric) < max(1, len(bl) // 3):
            b_fix.append(f"Only {len(metric)} of {len(bl)} bullets have a number — add real counts (users, %, time saved).")
        if long:
            b_fix.append(f"{len(long)} bullet(s) are over 32 words — split or trim.")
        if fp:
            b_fix.append("Drop “I/My” at the start of bullets.")
        if len(no_verb) > len(bl) // 2:
            b_fix.append("Start bullets with an action verb (Built, Led, Analyzed…).")
    out.append({"section": "Experience & projects", "score": max(10, 100 - 18 * len(b_fix)), "fixes": b_fix})

    e_fix = []
    if not p["education"]:
        e_fix.append("Add your degree, university and year.")
    elif not any(ed.get("result") for ed in p["education"]):
        e_fix.append("Add your CGPA/result if it's 3.0+ — Bangladeshi recruiters filter on it.")
    out.append({"section": "Education", "score": max(10, 100 - 35 * len(e_fix)), "fixes": e_fix})
    return out


def ats_checks(p):
    c = p["contact"]
    text = profile_text(p)
    words = len(text.split())
    low = _norm(text)
    checks = [
        (bool(c["email"]), "Email address", "Add a professional email."),
        (bool(c["phone"]), "Phone number", "Add a phone number (+880…)."),
        (bool(c["linkedin"] or c["github"] or c["website"]), "LinkedIn / GitHub / portfolio link", "Add your LinkedIn (and GitHub for tech roles)."),
        (bool(p["headline"]), "Headline under your name", "Add a one-line headline aimed at the role."),
        (180 <= words <= 900, f"Length ({words} words)", "Aim for 1 page: about 250–700 words." if words < 180 else "Over 2 pages — trim older or unrelated items."),
        (all(e["period"] for e in p["experience"]) if p["experience"] else True, "Dates on every role", "Add month/year dates to each role."),
        (not any(re.search(k, low) for k in WEAK_PHRASES), "No filler phrases", "Remove phrases like “hardworking”, “responsible for”."),
        (not re.search(r"father'?s name|mother'?s name|religion|marital status|blood group|\bnid\b", low), "No unnecessary personal info",
         "Remove father's/mother's name, religion, NID, marital status — ATS and recruiters don't need them."),
    ]
    return [{"ok": ok, "label": label, "fix": "" if ok else fix} for ok, label, fix in checks]


def match_report(profile, job_title, job_text, keywords=None):
    p = normalize_profile(profile)
    keywords = keywords if keywords is not None else job_keywords(f"{job_title}\n{job_text}")
    cv_lines = _cv_lines(p)
    cv_low = _norm(profile_text(p))
    reqs = [r for r in (_requirement(x, p, cv_lines, cv_low, keywords) for x in requirement_lines(job_text)) if r]
    weight = {"met": 1.0, "partial": 0.5, "missing": 0.0}
    req_score = sum(weight[r["status"]] for r in reqs) / len(reqs) if reqs else None
    matched, missing = keyword_match(p, keywords)
    kw_score = len(matched) / len(keywords) if keywords else None
    parts = [(req_score, 0.6), (kw_score, 0.4)]
    total = sum(v * w for v, w in parts if v is not None) / max(1e-9, sum(w for v, w in parts if v is not None)) if any(v is not None for v, _ in parts) else 0
    hard = [pretty(k) for k in missing if k not in SOFT]
    soft = [pretty(k) for k in missing if k in SOFT]
    return {
        "match": round(total * 100),
        "requirements": reqs,
        "counts": {s: sum(1 for r in reqs if r["status"] == s) for s in ("met", "partial", "missing")},
        "sections": section_scores(p, keywords),
        "ats": ats_checks(p),
        "gaps": {"hard": hard[:10], "soft": soft[:6]},
    }


# --------------------------------------------------------------------------- bullet improver
BULLET_SYSTEM = """You improve ONE bullet from a fresh graduate's CV for a specific job. Give 3 alternatives:
1) concise (<= 18 words), 2) impact-first (lead with the result already stated), 3) job-language (mirror the job's
keywords ONLY where the bullet already shows that skill). Start each with a strong past-tense action verb.
NEVER add numbers, percentages, tools, technologies, employers or outcomes that are not in the original bullet or CV.
If a number would make it stronger, say so in "tip" (e.g. "How many users? Add the real number."), do not invent it.
Return JSON: {"options": ["", "", ""], "tip": ""}"""


def _rule_options(bullet, keywords, cv_low):
    b = BULLET.sub("", bullet).strip().rstrip(".")
    opts = []
    strong = b
    for rx, verb in VERB_FOR:
        if rx.match(strong):
            strong = rx.sub(verb, strong, count=1)
            break
    strong = re.sub(r"^\s*(i|we)\s+", "", strong, flags=re.I)
    strong = strong[:1].upper() + strong[1:]
    opts.append(strong + ".")
    short = re.sub(r"\b(successfully|effectively|various|different|several|in order to|that was|which was)\b\s*", "", strong, flags=re.I)
    short = re.sub(r"\s{2,}", " ", short).strip()
    if short != strong:
        opts.append(short + ".")
    seen, out = set(), []
    for o in opts:
        if o.lower() not in seen and o.lower().rstrip(".") != bullet.lower().rstrip("."):
            seen.add(o.lower())
            out.append(_clip(o, 240))
    return out or [b[:1].upper() + b[1:] + "."]


def _safe(option, bullet, cv_low):
    """Reject AI options that introduce digits or known tools absent from the bullet/CV."""
    src = _norm(bullet) + " " + cv_low
    for n in re.findall(r"\d+(?:[.,]\d+)?%?", option):
        if n.rstrip("%") not in src:
            return False
    for t in VOCAB:
        if len(t) > 2 and _has_term(_norm(option), t) and not _has_term(src, t):
            return False
    return True


def improve_bullet(bullet, job_title, keywords, profile):
    p = normalize_profile(profile)
    cv_low = _norm(profile_text(p))
    bullet = _clip(str(bullet or ""), 300)
    tip = "" if METRIC_RX.search(bullet) else "Add a real number if you have one — how many users, items, % faster, Tk saved."
    data = ai.complete_json(BULLET_SYSTEM, "\n\n".join([
        f"Job: {job_title}", "Job keywords: " + ", ".join(keywords[:20]),
        ai.untrusted("bullet", bullet, 400), ai.untrusted("resume", profile_text(p), 6000)]), max_tokens=500)
    if isinstance(data, dict) and isinstance(data.get("options"), list):
        opts = [_clip(str(o), 240) for o in data["options"] if str(o).strip() and _safe(str(o), bullet, cv_low)][:3]
        if opts:
            return {"options": opts, "tip": _clip(str(data.get("tip") or tip), 200), "ai": True}
    return {"options": _rule_options(bullet, keywords, cv_low)[:3], "tip": tip, "ai": False}


# --------------------------------------------------------------------------- gap fixer
def apply_gap(content, keyword, evidence="", target=""):
    """User says they really have `keyword`. Add it to skills (front) and, with their own words, as a bullet."""
    c = normalize_profile(content)
    cover = content.get("cover_letter", "") if isinstance(content, dict) else ""
    kw = _clip(re.sub(r"\s+", " ", str(keyword or "")).strip(), 40)
    if not kw:
        raise ValueError("keyword missing")
    if not any(_norm(s) == _norm(kw) for s in c["skills"]):
        c["skills"] = [pretty(kw)] + c["skills"]
    ev = _clip(re.sub(r"\s+", " ", str(evidence or "")).strip(), 220)
    if ev:
        m = re.fullmatch(r"(exp|proj):(\d{1,2})", str(target or ""))
        key = {"exp": "experience", "proj": "projects"}[m.group(1)] if m else None
        idx = int(m.group(2)) if m else 0
        if key and idx < len(c[key]):
            c[key][idx]["bullets"] = (c[key][idx]["bullets"] + [ev[:1].upper() + ev[1:]])[:8]
        elif c["projects"]:
            c["projects"][0]["bullets"] = (c["projects"][0]["bullets"] + [ev[:1].upper() + ev[1:]])[:6]
        elif c["experience"]:
            c["experience"][0]["bullets"] = (c["experience"][0]["bullets"] + [ev[:1].upper() + ev[1:]])[:8]
        else:
            c["achievements"] = (c["achievements"] + [ev])[:12]
    c["cover_letter"] = cover
    return c
