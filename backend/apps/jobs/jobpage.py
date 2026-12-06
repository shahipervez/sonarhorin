"""Reading a company's own job page well.

* html_to_text: keeps the posting's structure (headings, bullet lists) so the job page on Sonarhorin can show
  Responsibilities / Requirements / Qualifications the way the company wrote them.
* find_apply_email: "send your CV to career@company.com" → the job gets direct email apply from Sonarhorin.
* html_posting: many Bangladeshi career sites (WordPress, custom) publish jobs without schema.org data. When a
  company's own careers page links to a job page, we read the posting from that page (title, text, location,
  deadline, the company's apply form). Only the company's own site, only if robots.txt allows (checked by the caller).
* sections: splits a description into titled sections for the job detail page.
"""
import html as htmllib
import re
from datetime import date, datetime

from bs4 import BeautifulSoup

BLOCK_END = re.compile(r"</(p|div|section|article|ul|ol|table|tr|h[1-6]|header|footer|blockquote)>", re.I)


def html_to_text(raw):
    """HTML → readable text with line breaks and • bullets (no tags, no scripts)."""
    if not raw:
        return ""
    t = re.sub(r"<(script|style|noscript|svg)[^>]*>.*?</\1>", "", raw, flags=re.S | re.I)
    t = re.sub(r"<br\s*/?>", "\n", t, flags=re.I)
    t = re.sub(r"<li[^>]*>", "\n• ", t, flags=re.I)
    t = re.sub(r"<h[1-6][^>]*>", "\n\n", t, flags=re.I)
    t = BLOCK_END.sub("\n", t)
    t = re.sub(r"<(p|div|tr)[^>]*>", "\n", t, flags=re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = htmllib.unescape(t).replace("\xa0", " ").replace("​", "")
    t = re.sub(r"[ \t]+", " ", t)
    lines = [ln.strip() for ln in t.split("\n")]
    out, blank = [], 0
    for ln in lines:
        if ln in ("•", "-", "*"):
            continue
        if not ln:
            blank += 1
            if blank == 1 and out:
                out.append("")
            continue
        blank = 0
        out.append(re.sub(r"^[•●▪◦\-*✓✔➤►]\s*", "• ", ln) if re.match(r"^[•●▪◦✓✔➤►]\s*\S|^[-*]\s+\S", ln) else ln)
    text = "\n".join(out).strip()
    return re.sub(r"\n\n(?=• )", "\n", text)  # bullets of one list stay together


# ------------------------------------------------------------------ apply email
EMAIL_RX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
APPLY_WORDS = re.compile(r"\b(apply|applications?|cv|résumé|resume|send|submit|e-?mail|mail|interested|candidates?)\b", re.I)
NOT_APPLY = re.compile(r"^(no-?reply|noreply|donotreply|privacy|abuse|webmaster|support|sales|press|media|example)@|@(example|sentry|domain)\.", re.I)


def find_apply_email(text):
    """The address a posting asks candidates to send their CV to, or ''."""
    for m in EMAIL_RX.finditer(text or ""):
        email = m.group(0).rstrip(".").lower()
        if NOT_APPLY.search(email) or email.endswith((".png", ".jpg", ".webp")):
            continue
        around = text[max(0, m.start() - 160): m.end() + 60]
        if APPLY_WORDS.search(around):
            return email
    return ""


# ------------------------------------------------------------------ job page without JSON-LD
JOB_SIGNALS = re.compile(r"responsibilit|requirements?|qualifications?|experience|skills|job (?:type|location|description|context)"
                         r"|deadline|apply|salary|benefits|educational|what you.ll do|who you are|দায়িত্ব|যোগ্যতা", re.I)
CONTENT_CLASS = re.compile(r"(job|career|vacanc|position|posting|opening)[-_ ]?(description|details?|content|body|single)|entry-content"
                           r"|post-content|single-content|article-content|description", re.I)
LOC_RX = re.compile(r"(?:job\s*)?location\s*[:\-–]\s*([^\n|]{2,80})", re.I)
DEADLINE_RX = re.compile(r"(?:deadline|last date(?: of (?:application|submission))?|apply (?:before|by)|accepting applications (?:till|until)"
                         r"|(?:send|submit|apply)[^\n]{0,100}?\b(?:by|before|within)\b)"
                         r"\s*[:\-–]?\s*([0-9]{1,2}(?:st|nd|rd|th)?[\s\-/.,]*[A-Za-z]{3,9}[\s\-/.,]*[0-9]{4}|[A-Za-z]{3,9}\s+[0-9]{1,2}(?:st|nd|rd|th)?,?\s+[0-9]{4}"
                         r"|[0-9]{4}-[0-9]{2}-[0-9]{2}|[0-9]{1,2}[/.-][0-9]{1,2}[/.-][0-9]{4})", re.I)
TYPE_RX = re.compile(r"(?:job|employment)\s*(?:type|status)\s*[:\-–]\s*([A-Za-z\- ]{4,30})", re.I)
JUNK_LINE = re.compile(r"^(back to (all )?(openings|jobs|careers)|see all (the )?(jobs|openings).*|apply( now| here)?|apply with \w+|share( this job)?"
                       r"|https?://\S+|print|save job|«.*|‹.*)$", re.I)
APPLY_LINK_RX = re.compile(r"apply|application form|আবেদন", re.I)


def parse_date(s):
    s = re.sub(r"(\d)(st|nd|rd|th)", r"\1", (s or "").strip()).replace(",", " ")
    s = re.sub(r"\s+", " ", s)
    for fmt in ("%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y",
                "%d-%B-%Y", "%d-%b-%Y", "%d %B, %Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def _clean_title(t, company_name=""):
    t = re.sub(r"\s+", " ", t or "").strip()
    for sep in (" | ", " – ", " — ", " - "):
        if sep in t:
            parts = [p.strip() for p in t.split(sep) if p.strip()]
            # drop the site / company part ("Senior Engineer - Pathao Careers")
            keep = [p for p in parts if not re.search(r"careers?|jobs?\b|home|official", p, re.I)
                    and (not company_name or company_name.lower() not in p.lower() or len(parts) == 1)]
            t = (keep or parts)[0]
            break
    return t[:160]


def html_posting(url, page, company_name=""):
    """One posting from a company's own job page (no schema.org data). None when it doesn't look like a job."""
    soup = BeautifulSoup(page, "html.parser")
    for bad in soup(["script", "style", "noscript", "nav", "footer", "header", "form", "aside", "iframe", "svg"]):
        bad.decompose()
    title = ""
    og = soup.find("meta", attrs={"property": "og:title"})
    h1 = soup.find("h1")
    if h1 and h1.get_text(strip=True):
        title = h1.get_text(" ", strip=True)
    elif og and og.get("content"):
        title = og["content"]
    elif soup.title:
        title = soup.title.get_text(" ", strip=True)
    title = _clean_title(title, company_name)
    if company_name:  # "Associate Oncall Engineer at Therap (BD) Ltd."
        title = re.sub(r"\s+at\s+" + re.escape(company_name.split()[0]) + r".*$", "", title, flags=re.I)
    if not title or len(title) < 3 or re.fullmatch(r"(careers?|jobs?|open positions|current openings|join us)", title, re.I):
        return None
    box = None
    for el in soup.find_all(["div", "section", "article", "main"]):
        cls = " ".join(el.get("class") or []) + " " + (el.get("id") or "")
        if CONTENT_CLASS.search(cls) and len(el.get_text(" ", strip=True)) > 300:
            box = el
            break
    box = box or soup.find("article") or soup.find("main") or soup.body
    if box is None:
        return None
    text = html_to_text(str(box))
    if len(text) < 250 or len(set(m.group(0).lower()[:8] for m in JOB_SIGNALS.finditer(text))) < 2:
        return None
    if text.lower().startswith(title.lower()):
        text = text[len(title):].lstrip()
    text = "\n".join(ln for ln in text.split("\n") if not JUNK_LINE.match(ln.strip())).strip()
    text = re.sub(r"\n{3,}", "\n\n", text)
    apply_url = ""
    for a in box.find_all("a", href=True):
        if APPLY_LINK_RX.search(a.get_text(" ", strip=True)) and a["href"].startswith("http"):
            apply_url = a["href"]
            break
    loc = LOC_RX.search(text)
    dl = DEADLINE_RX.search(text)
    jt = TYPE_RX.search(text)
    return {"title": title, "description": text[:20000], "location": loc.group(1).strip(" .") if loc else "",
            "deadline": parse_date(dl.group(1)) if dl else None, "apply_url": apply_url or url, "source": url,
            "commitment": jt.group(1).strip() if jt else ""}


# ------------------------------------------------------------------ sections for the job page
HEAD_RX = re.compile(r"^(?:#+\s*)?([A-Za-z&/,'’()\- ]{3,60}|[ঀ-৿ ]{3,40})\s*:?\s*$")
KINDS = [
    ("soft_skills", re.compile(r"soft skills|critical soft|personal attributes|behaviou?ral", re.I)),
    ("qualifications", re.compile(r"qualification|education|academic|degree|eligibility|যোগ্যতা", re.I)),
    ("responsibilities", re.compile(r"responsib|duties|what you.ll do|what you will do|the role|job context|your role|key tasks|দায়িত্ব", re.I)),
    ("requirements", re.compile(r"requirement|what we.re looking for|who you are|what you bring|must have|key skills|technical skills"
                                r"|functional|skills|competenc|you have|you should", re.I)),
    ("experience", re.compile(r"^experience|experience requirements?", re.I)),
    ("benefits", re.compile(r"benefit|perks|what we offer|compensation|salary|why join|you.ll enjoy|we offer", re.I)),
    ("about", re.compile(r"about (us|the company|the team)|who we are|company overview|our story", re.I)),
    ("apply", re.compile(r"how to apply|application (process|procedure)|apply (now|here)", re.I)),
    ("other", re.compile(r"additional|other|nice to have|plus|preferred|bonus", re.I)),
]


def _kind(head):
    for k, rx in KINDS:
        if rx.search(head):
            return k
    return "other"


APPLY_LINE = re.compile(r"(send|submit|e-?mail|mail)\b.{0,80}\b(cv|resume|résumé|application)|\b(cv|resume)\b.{0,40}\b(to|at)\b\s*\S+@"
                        r"|apply (?:by|before|via|through|online|here)|interested candidates|how to apply", re.I)
META_LINE = re.compile(r"^(job title|position|designation)\s*[:\-–]", re.I)


def sections(text, title=""):
    """[{title, kind, bullets:[...], paragraphs:[...]}] — a heading is a short line (optionally ending with ':')
    followed by content; everything before the first heading is the summary."""
    if not text:
        return []
    out = [{"title": "", "kind": "summary", "bullets": [], "paragraphs": []}]
    lines = [ln.strip() for ln in text.split("\n")]
    how = []
    for i, ln in enumerate(lines):
        if not ln:
            continue
        if (title and ln.strip(" .").lower() == title.strip().lower()) or META_LINE.match(ln):
            continue  # the title / "Job Title: … Location: …" header is already shown at the top
        if not ln.startswith("•") and len(ln) < 400 and APPLY_LINE.search(ln) and out[-1]["kind"] != "apply":
            how.append(ln)
            continue
        nxt = next((x for x in lines[i + 1:] if x), "")
        inline = re.match(r"^([A-Z][A-Za-z &/'’()\-]{2,40}):\s+(.{3,})$", ln)
        is_head = (not ln.startswith("•") and len(ln) <= 60 and HEAD_RX.match(ln) and nxt and _kind(ln) != "other"
                   ) or (not ln.startswith("•") and ln.endswith(":") and len(ln) <= 70 and nxt) or (
                   ln.isupper() and 3 <= len(ln) <= 60 and not ln.startswith("•") and nxt)
        if is_head:
            head = ln.rstrip(":").strip()
            out.append({"title": head[:1].upper() + head[1:], "kind": _kind(head), "bullets": [], "paragraphs": []})
            continue
        cur = out[-1]
        if inline and _kind(inline.group(1)) in ("responsibilities", "requirements", "qualifications", "experience", "benefits") and not ln.startswith("•"):
            out.append({"title": inline.group(1), "kind": _kind(inline.group(1)), "bullets": [], "paragraphs": [inline.group(2)]})
            continue
        if ln.startswith("•"):
            cur["bullets"].append(ln[1:].strip())
        elif re.match(r"^\(?\d{1,2}[.)]\s+\S", ln):
            cur["bullets"].append(re.sub(r"^\(?\d{1,2}[.)]\s+", "", ln))
        else:
            cur["paragraphs"].append(ln)
    if how:
        ap = next((x for x in out if x["kind"] == "apply"), None)
        if ap:
            ap["paragraphs"] = how + ap["paragraphs"]
        else:
            out.append({"title": "How to apply", "kind": "apply", "bullets": [], "paragraphs": how})
    for sec in out:  # one item per paragraph (common on career sites) reads as a list
        if sec["kind"] not in ("summary", "about", "apply") and len(sec["paragraphs"]) >= 2 and all(len(p) < 400 for p in sec["paragraphs"]):
            sec["bullets"], sec["paragraphs"] = sec["paragraphs"] + sec["bullets"], []
    return [s for s in out if s["bullets"] or s["paragraphs"]]


def facts(text):
    """Short facts the job page shows at the top, read from the posting text."""
    out = {}
    for key, rx in (("location", LOC_RX), ("job_type", TYPE_RX)):
        m = rx.search(text or "")
        if m:
            out[key] = m.group(1).strip(" .")
    m = DEADLINE_RX.search(text or "")
    if m and parse_date(m.group(1)):
        out["deadline"] = parse_date(m.group(1)).isoformat()
    return out


def today():
    return date.today()
