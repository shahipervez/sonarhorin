"""Find a company's OFFICIAL website from Wikidata (open data, property P856), so we can fetch its real logo
from that site. Only accepted when the Wikidata item is clearly the Bangladeshi company (country = Bangladesh,
or 'Bangladesh' in its description) — a wrong website would mean a wrong logo, so when in doubt we keep nothing."""
import logging
import re
import urllib.parse

from django.utils import timezone

from . import ats as A

log = logging.getLogger(__name__)
API = "https://www.wikidata.org/w/api.php"
BANGLADESH = "Q902"
NOISE = re.compile(r"\b(group|of|industries|limited|ltd|plc|bangladesh|company|co|the|family|sangstha)\b|[^a-z0-9 ]", re.I)


def _norm(s):
    return " ".join(NOISE.sub(" ", s.lower()).split())


def _claim_values(ent, prop):
    out = []
    for c in ent.get("claims", {}).get(prop, []):
        v = (c.get("mainsnak", {}).get("datavalue") or {}).get("value")
        if isinstance(v, dict) and "id" in v:
            out.append(v["id"])
        elif isinstance(v, str):
            out.append(v)
    return out


def find_official_site(name):
    q = urllib.parse.urlencode({"action": "wbsearchentities", "search": name, "language": "en", "type": "item", "limit": 7, "format": "json"})
    st, d = A.http(f"{API}?{q}")
    if st != 200 or not isinstance(d, dict) or not d.get("search"):
        return ""
    want = _norm(name)
    hits = [h for h in d["search"] if _norm(h.get("label", "")) == want or want in _norm(h.get("label", ""))]
    if not hits:
        return ""
    ids = "|".join(h["id"] for h in hits[:5])
    st, e = A.http(f"{API}?" + urllib.parse.urlencode({"action": "wbgetentities", "ids": ids, "props": "claims|descriptions", "languages": "en", "format": "json"}))
    if st != 200 or not isinstance(e, dict):
        return ""
    for h in hits[:5]:
        ent = e.get("entities", {}).get(h["id"], {})
        desc = ((ent.get("descriptions") or {}).get("en") or {}).get("value", "")
        in_bd = BANGLADESH in _claim_values(ent, "P17") or "bangladesh" in desc.lower()
        from .logos import own_site
        sites = [s for s in _claim_values(ent, "P856") if s.startswith("http") and own_site(s)]
        if in_bd and sites:
            return sites[0]
    return ""


def fill_missing_websites(limit=20, stale_days=30):
    """Look up official websites for companies that have none (each company at most once a month)."""
    from datetime import timedelta
    from django.db.models import Q
    from .models import Company
    cutoff = timezone.now() - timedelta(days=stale_days)
    from .logos import own_site
    stale = Company.objects.filter(Q(website_lookup_at__isnull=True) | Q(website_lookup_at__lt=cutoff)).order_by("website_lookup_at", "name")
    qs = [c for c in stale if not own_site(c.website)][:limit]  # none, or only a LinkedIn/Facebook page
    found = []
    for c in qs:
        try:
            site = find_official_site(c.name)
        except Exception as exc:
            log.info("wikidata lookup failed for %s: %s", c, exc)
            site = ""
        c.website_lookup_at = timezone.now()
        fields = ["website_lookup_at"]
        if site:
            if c.website and not c.careers_url:
                c.careers_url = c.website[:200]  # keep the LinkedIn/Facebook page as a careers link
                fields.append("careers_url")
            c.website = site[:200]
            fields.append("website")
            found.append((c.name, site))
        c.save(update_fields=fields)
    return found


def fetch_missing_logos(limit=25):
    """Download real logos from the company's own website for companies that don't have one yet."""
    from .logos import fetch_real_logo
    from .models import Company
    done = 0
    from .logos import own_site
    from django.core.cache import cache
    # Bangladeshi employers we import from first; a company that failed is retried after a day, so the queue moves on
    qs = Company.objects.filter(logo_blob__isnull=True).exclude(website="").order_by("-featured", "-auto_import", "name")
    todo = [x for x in qs if own_site(x.website) and not cache.get(f"logo-try:{x.pk}")]
    for c in todo[:limit]:
        cache.set(f"logo-try:{c.pk}", 1, 60 * 60 * 24)
        try:
            done += bool(fetch_real_logo(c))
        except Exception as exc:
            log.info("logo fetch failed for %s: %s", c, exc)
    return done
