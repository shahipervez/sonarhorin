// Sonarhorin Apply — decides which packet field belongs in which form control. Pure DOM reading, no side effects.
(() => {
  const SKIP_TYPES = /^(hidden|password|submit|button|reset|image|checkbox|radio|range|color|search)$/i;
  const NEVER = /captcha|salary|expected|ctc|compensation|notice period|password|referr|ssn|nid|national id|passport|date of birth|dob|gender|religion|race|ethnic|veteran|disability|sponsor|visa|coupon|search/i;

  // order matters: first match wins
  const RULES = [
    ["email", /e-?mail/i, (el) => el.type === "email"],
    ["first_name", /first.?name|given.?name|\bfname\b|forename|name\[first\]|first_name/i],
    ["last_name", /last.?name|sur.?name|family.?name|\blname\b|name\[last\]|last_name/i],
    ["linkedin", /linked.?in/i],
    ["github", /git.?hub/i],
    ["website", /portfolio|personal (web)?site|website|personal url|blog/i],
    ["phone", /phone|mobile|cell|contact (no|number)|whats.?app|telephone/i, (el) => el.type === "tel"],
    ["graduation_year", /graduat\w* (year|date)|passing year|year of (graduation|passing)|completion year/i],
    ["cgpa", /\bc?gpa\b|grade point|cgpa/i],
    ["university", /university|college|school|institut|alma mater/i],
    ["major", /major|discipline|field of study|subject|department|specialization|concentration/i],
    ["cover_letter", /cover.?letter|motivation|why (do )?you|why .*(join|work|interested)|tell us about yourself|additional (info|information)|message to|summary|introduce yourself/i],
    ["full_name", /full.?name|your name|candidate name|applicant name|^name\b|^name$|\bname\s*\*?$/i],
  ];

  function textOf(node) { return (node && (node.innerText || node.textContent) || "").replace(/\s+/g, " ").trim(); }

  function labelText(el) {
    const parts = [];
    if (el.labels) for (const l of el.labels) parts.push(textOf(l));
    const lb = el.getAttribute("aria-labelledby");
    if (lb) for (const id of lb.split(/\s+/)) parts.push(textOf(el.ownerDocument.getElementById(id)));
    if (!parts.join("").trim()) {
      // label-less forms: a label inside the field's own wrapper (a wrapper holding just this one control)
      let p = el.parentElement;
      for (let i = 0; i < 3 && p && !parts.join("").trim(); i++, p = p.parentElement) {
        if (p.querySelectorAll("input, textarea, select").length > 1) break;
        const lab = p.querySelector("label, legend, .label, [class*='label'], [class*='Label']");
        if (lab && !lab.contains(el)) parts.push(textOf(lab));
      }
    }
    return parts.join(" ").slice(0, 200);
  }

  function describe(el) {
    return [labelText(el), el.getAttribute("aria-label"), el.placeholder, el.name, el.id, el.getAttribute("autocomplete"),
      el.getAttribute("data-qa"), el.getAttribute("data-automation-id")].filter(Boolean).join(" | ");
  }

  function visible(el) {
    if (el.type === "file") return true; // file inputs are often hidden behind a styled drop zone
    const r = el.getBoundingClientRect();
    const st = el.ownerDocument.defaultView.getComputedStyle(el);
    return r.width > 0 && r.height > 0 && st.visibility !== "hidden" && st.display !== "none";
  }

  const AC = { "given-name": "first_name", "family-name": "last_name", name: "full_name", email: "email", tel: "phone", url: "website" };

  function classify(el) {
    if (el.disabled || el.readOnly) return null;
    const tag = el.tagName.toLowerCase();
    if (tag === "input" && el.type === "file") {
      const d = describe(el);
      if (/cover/i.test(d) && !/resume|cv\b/i.test(d)) return null;
      if (/photo|picture|avatar|image|transcript|certificate/i.test(d) || /^image\//.test(el.accept || "")) return null;
      return "cv";
    }
    if (tag === "input" && SKIP_TYPES.test(el.type || "text")) return null;
    if (!["input", "textarea", "select"].includes(tag)) return null;
    const d = describe(el);
    if (NEVER.test(d)) return null;
    const ac = (el.getAttribute("autocomplete") || "").toLowerCase();
    if (AC[ac]) return AC[ac];
    for (const [field, rx, extra] of RULES) {
      if ((extra && extra(el)) || rx.test(d)) {
        if (field === "cover_letter" && tag !== "textarea") continue;
        if (field === "full_name" && /company|employer|school|university|reference|emergency|user.?name|referrer/i.test(d)) continue;
        if (field === "university" && /high school|secondary|hsc|ssc/i.test(d)) continue;
        return field;
      }
    }
    return null;
  }

  /** [{el, field}] for every control we know how to fill, in document order. */
  function scan(doc) {
    const out = [];
    for (const el of doc.querySelectorAll("input, textarea, select")) {
      if (!visible(el)) continue;
      const f = classify(el);
      if (f) out.push({ el, field: f });
    }
    // a form that has first + last name boxes never gets the full name in a third "name" box
    const split = new Set(out.filter((x) => x.field === "first_name").map((x) => x.el.form)
      .filter((f) => out.some((y) => y.field === "last_name" && y.el.form === f)));
    return out.filter((x) => !(x.field === "full_name" && split.has(x.el.form)));
  }

  globalThis.SonarhorinMatch = { classify, describe, scan };
})();
