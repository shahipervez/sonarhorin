"""“Design it for me”: the user describes the site they want (English, Bangla or Banglish) → template + colour + why.
Claude picks when an API key is set and the user is signed in; a keyword engine does it otherwise."""
import re

from apps.core import ai

TEMPLATES = {
    "editorial": "big serif type, calm, premium, elegant, minimal writer/researcher",
    "developer": "dark terminal, code, programmer, hacker, github",
    "bold": "bright colour block hero, playful cards, marquee",
    "bangla": "bilingual Bangla + English, warm, local",
    "cosmos": "dark starfield, skills orbit the initials, glowing — space, galaxy, AI, futuristic",
    "bento": "Apple-style bento tiles, clean modern light, product/designer",
    "magazine": "newspaper front page, vintage paper, writer, journalist, research",
    "neo": "neo-brutalism: thick borders, stickers, loud colours, fun, creative",
    "story": "dark, chapters of your journey revealed as you scroll, cinematic serif",
    "nakshi": "Nakshi Kantha stitched borders and alpana — traditional Bangladeshi culture",
}
WORDS = {
    "cosmos": r"space|galax|cosmo|star|planet|universe|futur|neon|glow|ai\b|machine learning|মহাকাশ|তারা|গ্যালাক্সি|গ্রহ|mohakash|tara",
    "bento": r"bento|apple|tile|grid|clean|modern|product|ui|ux|সাদা|পরিষ্কার|clean",
    "magazine": r"news|magazine|paper|journal|editor|vintage|retro|classic|পত্রিকা|ম্যাগাজিন|potrika",
    "neo": r"brutal|fun|playful|loud|sticker|quirky|colorful|colourful|cartoon|মজা|রঙিন|moja|rongin",
    "story": r"story|journey|chapter|cinema|movie|narrat|book|scroll|গল্প|যাত্রা|golpo|jatra",
    "nakshi": r"nakshi|kantha|folk|tradition|heritage|culture|desh|deshi|bangladesh|alpana|নকশি|কাঁথা|ঐতিহ্য|দেশি|আলপনা|সংস্কৃতি",
    "developer": r"terminal|code|coder|program|hacker|developer|github|dev\b|কোড|প্রোগ্রাম",
    "editorial": r"elegant|premium|serif|calm|luxury|minimalist|research|academic|গবেষ",
    "bold": r"bold|vibrant|bright|energetic|pop",
    "bangla": r"bilingual|bangla|বাংলা|দ্বিভাষ",
}
COLORS = {
    "#6B4EFF": r"purple|violet|বেগুনি|begun", "#3DA5FF": r"\bblue|sky|নীল|nil\b|akashi|আকাশি", "#16A34A": r"green|সবুজ|sobuj|nature|eco",
    "#E11D48": r"\bred\b|লাল|lal\b|crimson", "#FF4F9A": r"pink|গোলাপি|golapi", "#FF6B4A": r"orange|কমলা|komola|coral",
    "#E8A317": r"gold|golden|yellow|হলুদ|সোনালি|holud|shonali", "#0D9488": r"teal|cyan|aqua|ফিরোজা", "#12101C": r"black|কালো|kalo|monochrome",
    "#C2410C": r"maroon|terracotta|brown|মাটি|খয়েরি|khoyeri", "#4B2FD6": r"indigo|navy|deep blue",
}
NAMES = {"editorial": "Editorial", "developer": "Developer", "bold": "Bold", "bangla": "Bilingual", "cosmos": "Galaxy", "bento": "Bento",
         "magazine": "Magazine", "neo": "Neo-brutal", "story": "Story", "nakshi": "Nakshi Kantha"}
DEFAULT_ACCENT = {"cosmos": "#8B5CF6", "bento": "#2563EB", "magazine": "#B91C1C", "neo": "#FF5A36", "story": "#E8A317", "nakshi": "#BE123C",
                  "developer": "#A78BFA", "editorial": "#4B2FD6", "bold": "#FF5A36", "bangla": "#4B2FD6"}
SYSTEM = f"""You pick a portfolio website design for a fresh graduate in Bangladesh from their description (English, Bangla or Banglish).
Templates: {"; ".join(f"{k} = {v}" for k, v in TEMPLATES.items())}.
Return JSON: {{"template": one of the ids, "accent": "#RRGGBB" (readable on that template), "why": "one short friendly sentence in the user's language"}}"""


def _rules(text, profile=None):
    low = (text or "").lower()
    scores = {k: len(re.findall(rx, low)) for k, rx in WORDS.items()}
    tpl = max(scores, key=lambda k: scores[k]) if any(scores.values()) else None
    if not tpl:  # nothing recognisable → infer from who they are
        blob = " ".join(str(x) for x in (profile or {}).get("skills", [])).lower() + " " + str((profile or {}).get("headline", "")).lower()
        tpl = "cosmos" if re.search(r"machine learning|deep learning|\bai\b|nlp|data", blob) else "developer" if re.search(r"react|django|python|javascript|developer", blob) \
            else "bento" if re.search(r"figma|ui|ux|design", blob) else "editorial"
    accent = next((c for c, rx in COLORS.items() if re.search(rx, low)), DEFAULT_ACCENT[tpl])
    name = NAMES[tpl]
    return {"template": tpl, "accent": accent, "why": f"✨ {name} — it matches what you described" + (" and your colour." if accent != DEFAULT_ACCENT[tpl] else "."), "ai": False}


def design(text, profile=None, use_ai=False):
    text = (text or "").strip()[:500]
    if use_ai and text:
        data = ai.complete_json(SYSTEM, ai.untrusted("description", text, 500), max_tokens=200)
        if isinstance(data, dict) and data.get("template") in TEMPLATES and re.fullmatch(r"#[0-9A-Fa-f]{6}", str(data.get("accent", ""))):
            return {"template": data["template"], "accent": data["accent"].upper(), "why": str(data.get("why", ""))[:200], "ai": True}
    return _rules(text, profile)
