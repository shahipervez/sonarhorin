"""Theme tokens the admin may set (mirror of frontend/src/theme.js). Values must be #RRGGBB — nothing else is stored."""
import re

TOKENS = {"primary", "secondary", "accent", "gold", "violet", "pink", "coral", "sky", "danger", "background", "card", "heading",
          "text", "muted", "border", "navBg", "navPill", "signin", "scBg", "scCard", "scNavy", "scPink", "scCoral", "cxBg", "cxFg",
          "cxGold", "cxVio"}
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


def clean_theme(value):
    """Returns (theme, errors). Unknown keys and non-hex values are errors; empty values remove a token."""
    if not isinstance(value, dict):
        return {}, ["Theme must be an object of colours."]
    out, errors = {}, []
    for k, v in value.items():
        if k not in TOKENS:
            errors.append(f"Unknown colour '{k}'.")
        elif v in ("", None):
            continue
        elif not isinstance(v, str) or not HEX.match(v):
            errors.append(f"{k}: use a colour like #4B2FD6.")
        else:
            out[k] = v.upper()
    return out, errors
