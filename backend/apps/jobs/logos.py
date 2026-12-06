"""Real company logos only — downloaded from the company's own website, never drawn by us.

Order tried:
  1. extra URLs given by an admin (e.g. the logo file on Wikipedia/Wikimedia Commons)
  2. icons the company's homepage declares: apple-touch-icon, <link rel=icon> (largest), og:logo
  3. <origin>/favicon.ico
  4. Google's favicon service for that domain (it serves the company's own favicon)
If nothing usable is found the company simply has no logo and the UI shows its name.
"""
import sys
import io
import logging
import re
import urllib.parse
import urllib.request

from django.core.files.base import ContentFile

log = logging.getLogger("sonarhorin.logos")
UA = "Mozilla/5.0 (compatible; SonarhorinLogoBot/1.0; +https://sonarhorin.com)"
LINK_RX = re.compile(r"<link\b[^>]*>", re.I)
IMG_RX = re.compile(r"<img\b[^>]*>", re.I)
META_RX = re.compile(r"<meta\b[^>]*(?:property|name)=[\"']og:logo[\"'][^>]*>", re.I)
ATTR_RX = re.compile(r"""(\w[\w-]*)\s*=\s*["']([^"']*)["']""")
MIN_PX = 48
MIME = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp", ".ico": "image/x-icon"}


def fetch_bytes(url, timeout=12, limit=2_000_000):
    """Patched in tests."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,image/*,*/*;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(limit), r.headers.get("Content-Type", "")


def icon_candidates(page_url, html):
    """Icon URLs a homepage declares, best first."""
    found = []
    for tag in LINK_RX.findall(html or ""):
        a = {k.lower(): v for k, v in ATTR_RX.findall(tag)}
        rel = a.get("rel", "").lower()
        href = a.get("href")
        if not href or "icon" not in rel:
            continue
        size = max([int(x) for x in re.findall(r"(\d+)x\d+", a.get("sizes", ""))] or [0])
        if "apple-touch-icon" in rel:
            score = 10_000 + size
        elif href.lower().endswith(".svg") or "svg" in a.get("type", ""):
            score = 9_000
        else:
            score = size or 16
        found.append((score, urllib.parse.urljoin(page_url, href)))
    for tag in META_RX.findall(html or ""):
        a = {k.lower(): v for k, v in ATTR_RX.findall(tag)}
        if a.get("content"):
            found.append((9_600, urllib.parse.urljoin(page_url, a["content"])))
    # the logo image the site itself shows in its header (first <img> whose src/alt/class/id says "logo")
    for n, tag in enumerate(IMG_RX.findall(html or "")[:40]):
        a = {k.lower(): v for k, v in ATTR_RX.findall(tag)}
        src = a.get("src") or a.get("data-src")
        hay = " ".join(a.get(k, "") for k in ("src", "alt", "class", "id")).lower()
        if src and "logo" in hay and not src.startswith("data:") and not re.search(r"(partner|client|footer|sponsor|award)", hay):
            found.append((9_700 - n, urllib.parse.urljoin(page_url, src)))
            break
    return [u for _, u in sorted(found, key=lambda x: -x[0])]


def _usable(blob, ctype):
    """Return file extension if blob is a real image big enough to show, else None."""
    head = blob[:400].lstrip().lower()
    if b"<svg" in head or "svg" in ctype:
        return ".svg" if b"<svg" in blob[:2000].lower() else None
    try:
        from PIL import Image
        img = Image.open(io.BytesIO(blob))
        if min(img.size) < MIN_PX:
            return None
        return {"PNG": ".png", "JPEG": ".jpg", "GIF": ".gif", "WEBP": ".webp", "ICO": ".ico"}.get(img.format, ".png")
    except Exception:
        return None


# Sites that are NOT the company's own: their icon would be LinkedIn's / Facebook's logo, not the company's.
NOT_COMPANY_HOSTS = ("linkedin.com", "facebook.com", "fb.com", "fb.me", "bdjobs.com", "nextjobz.com.bd", "google.com", "youtube.com",
                     "twitter.com", "x.com", "instagram.com", "glassdoor.com", "indeed.com", "wikipedia.org", "skill.jobs")


def own_site(url):
    """The URL if it is the company's own website, else ''."""
    host = urllib.parse.urlsplit(url or "").netloc.lower().split(":")[0]
    if not host or any(host == h or host.endswith("." + h) for h in NOT_COMPANY_HOSTS):
        return ""
    return url


def fetch_real_logo(company, extra_urls=(), fetch=None):
    """Find and store a real logo on company.logo. Returns True when one was saved."""
    fetch = fetch or fetch_bytes
    urls = [u for u in (*extra_urls, company.logo_source) if u and own_site(u) and u.startswith("http")]
    site = own_site((company.website or "").strip())
    if site:
        try:
            html, _ = fetch(site)
            urls += icon_candidates(site, html.decode("utf-8", "replace"))
        except Exception as exc:
            log.info("homepage fetch failed for %s: %s", company, exc)
        parts = urllib.parse.urlsplit(site)
        if parts.netloc:
            urls.append(f"{parts.scheme or 'https'}://{parts.netloc}/favicon.ico")
            urls.append(f"https://www.google.com/s2/favicons?domain={parts.netloc}&sz=256")
    for url in dict.fromkeys(urls):
        try:
            blob, ctype = fetch(url)
        except Exception:
            continue
        ext = _usable(blob, ctype or "")
        if not ext:
            continue
        try:
            company.logo.save(f"{company.slug}{ext}", ContentFile(blob), save=False)
        except Exception as exc:  # read-only / ephemeral disk — the DB copy below is what we serve
            log.info("could not write logo file for %s: %s", company, exc)
        company.logo_blob = blob
        company.logo_mime = MIME.get(ext, "image/png")
        company.logo_source = url[:500]
        company.save(update_fields=["logo", "logo_blob", "logo_mime", "logo_source"])
        return True
    return False


def logo_url(company, request=None):
    """URL of the company's REAL logo — the one downloaded from the company's own website and stored in our DB — as a
    same-origin path (/api/jobs/logo/<slug>/?v=..), so it works behind the Vercel /api proxy too. Not downloaded yet →
    "" (the UI shows the company's initials, no broken image) and, when called for a visitor, the download starts in
    the background. Never a drawn copy, never another site's icon (LinkedIn, Facebook…)."""
    if company.logo_blob:
        return f"/api/jobs/logo/{company.slug}/?v={len(company.logo_blob)}"
    if request is not None and own_site(company.website) and "test" not in sys.argv:
        fetch_in_background(company)
    if company.logo_source and own_site(company.logo_source) and company.logo_source.startswith("https://"):
        return company.logo_source  # the logo in the company's own site header, until our copy is downloaded
    return ""


def logo_fallbacks(company):
    """The company's own site icons, tried by the browser in order when there's no stored logo yet."""
    site = own_site(company.website or "")
    if company.logo_blob or not site:
        return []
    p = urllib.parse.urlsplit(site)
    base = f"https://{p.netloc}"
    return [f"{base}/apple-touch-icon.png", f"{base}/favicon.ico"]


# ---- on-demand download (non-blocking): the first visitor triggers it, failures are remembered for a day ----
_POOL = None
_BUSY = set()


def fetch_in_background(company):
    from concurrent.futures import ThreadPoolExecutor
    from django.core.cache import cache
    global _POOL
    key = f"logo-try:{company.pk}"
    if company.pk in _BUSY or cache.get(key) or not own_site(company.website):
        return False
    cache.set(key, 1, 60 * 60 * 24)
    _BUSY.add(company.pk)
    if _POOL is None:
        _POOL = ThreadPoolExecutor(max_workers=3, thread_name_prefix="logo")

    def run(pk):
        from django.db import close_old_connections
        from .models import Company
        try:
            c = Company.objects.get(pk=pk)
            if not c.logo_blob:
                fetch_real_logo(c)
        except Exception as exc:
            log.info("background logo fetch failed for %s: %s", pk, exc)
        finally:
            _BUSY.discard(pk)
            close_old_connections()
    _POOL.submit(run, company.pk)
    return True
