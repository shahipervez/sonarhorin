// Professional portfolio templates — print-friendly, recruiter-first. Pure HTML + CSS, all text escaped.

const card = (h, p, cls, inner) => {
  const u = h.url(p.link);
  return u ? `<a class="${cls}" href="${u}" target="_blank" rel="noopener">${inner}</a>` : `<div class="${cls}">${inner}</div>`;
};

// ------------------------------------------------------------------ Harvard (academic / OCS-style CV as a website)
export function harvard(d, v, o, h) {
  const css = `body{background:#fff;color:#1b1b1b;font:16.5px/1.6 'EB Garamond',Garamond,Georgia,serif}
.w{max-width:820px;margin:0 auto;padding:56px 28px 20px}
.top{height:6px;background:var(--ac)}
header{text-align:center;padding-bottom:18px;border-bottom:1.5px solid #1b1b1b}
h1{font:600 clamp(34px,5.4vw,52px)/1.1 'EB Garamond',serif;letter-spacing:.02em}
.hl{font-style:italic;font-size:19px;color:#3a3a3a;margin-top:4px}
.ci{display:flex;justify-content:center;flex-wrap:wrap;gap:4px 14px;margin-top:10px;font:14px 'Inter',sans-serif;color:#444}
.ci a{text-decoration:none;border-bottom:1px solid #bbb}.ci a:hover{color:var(--ac);border-color:var(--ac)}.ci span+span::before,.ci a+a::before,.ci span+a::before,.ci a+span::before{content:""}
section{padding-top:22px}
h2{font:700 15px 'Inter',sans-serif;letter-spacing:.14em;text-transform:uppercase;color:var(--ac);border-bottom:1px solid #cfcfcf;padding-bottom:4px;margin-bottom:10px}
.it{display:grid;grid-template-columns:1fr auto;gap:0 16px;margin-bottom:12px}
.it b{font-weight:700}.it .r{text-align:right;font:14px 'Inter',sans-serif;color:#555;white-space:nowrap}.it i{grid-column:1/-1;color:#333}
.it ul{grid-column:1/-1;margin:4px 0 0 20px}.it li{margin:2px 0}
.it a{color:inherit;text-decoration:none;border-bottom:1px solid #bbb}.it a:hover{color:var(--ac)}
.sm{font:13px 'Inter',sans-serif;color:#666}
.ab{text-align:justify}
.sk{display:grid;grid-template-columns:150px 1fr;gap:4px 16px}.sk b{font-weight:700}
.vf{display:flex;gap:10px;align-items:baseline;text-decoration:none;margin-bottom:6px}.vf .seal{color:var(--ac);font-weight:700}.vf b{font-weight:700}.vf small{font:13px 'Inter';color:#666;margin-left:6px}.vf em{margin-left:auto;font:13px 'Inter';font-style:normal;color:var(--ac)}
.ft{padding:30px 20px 50px;text-align:center;font:12px 'Inter',sans-serif;color:#888}.ft a{color:var(--ac)}
@media print{.top,.ft{display:none}.w{padding:0}a{border:0!important}}
@media(max-width:600px){.it{grid-template-columns:1fr}.it .r{text-align:left}.sk{grid-template-columns:1fr}}`;
  const bullets = (t) => {
    const parts = String(t || "").split(/\n|(?<=\.)\s+(?=[A-Z])/).map((x) => x.trim()).filter(Boolean);
    return parts.length > 1 ? `<ul>${parts.map((x) => `<li>${h.esc(x)}</li>`).join("")}</ul>` : t ? `<i>${h.esc(t)}</i>` : "";
  };
  const contact = [d.location && `<span>${h.esc(d.location)}</span>`, d.email && `<a href="mailto:${h.esc(d.email)}">${h.esc(d.email)}</a>`,
    d.phone && `<span>${h.esc(d.phone)}</span>`, ...Object.entries(d.links || {}).filter(([, u]) => h.url(u)).map(([k, u]) => `<a href="${h.url(u)}" target="_blank" rel="noopener">${h.LINKS[k] || h.esc(k)}</a>`)].filter(Boolean);
  const S = {
    about: d.about && `<section id="about"><h2>Profile</h2><p class="ab">${h.esc(d.about)}</p></section>`,
    education: d.education?.length && `<section id="education"><h2>Education</h2>${d.education.map((e) => `<div class="it"><span><b>${h.esc(e.school)}</b></span><span class="r">${h.esc(e.year)}</span><i>${h.esc(e.degree)}${e.detail ? `. ${h.esc(e.detail)}` : ""}</i></div>`).join("")}</section>`,
    experience: d.experience?.length && `<section id="experience"><h2>Experience</h2>${d.experience.map((e) => `<div class="it"><span><b>${h.esc(e.org || e.role)}</b></span><span class="r">${h.esc(e.period)}</span><i>${h.esc(e.org ? e.role : "")}</i>${bullets(e.desc)}</div>`).join("")}</section>`,
    projects: d.projects?.length && `<section id="projects"><h2>Projects</h2>${d.projects.map((p) => `<div class="it"><span><b>${h.url(p.link) ? `<a href="${h.url(p.link)}" target="_blank" rel="noopener">${h.esc(p.title)}</a>` : h.esc(p.title)}</b></span><span class="r">${p.tags?.length ? h.esc(p.tags.slice(0, 3).join(", ")) : ""}</span>${bullets(p.desc)}</div>`).join("")}</section>`,
    skills: d.skills?.length && `<section id="skills"><h2>Skills</h2><div class="sk"><b>Technical</b><span>${d.skills.map(h.esc).join(", ")}</span></div></section>`,
    certificates: v.length && `<section id="verified"><h2>Verified Certifications</h2>${v.map((c) => `<a class="vf" href="${h.url(c.verify_url)}" target="_blank" rel="noopener"><span class="seal">✓</span><b>${h.esc(c.title)}</b><small>${h.esc(c.kind)}${c.score != null ? ` · ${h.esc(c.score)}/100` : ""} · ${h.esc(c.code)}</small><em>Verify</em></a>`).join("")}</section>`,
    contact: "",
  };
  // academic order: profile, education, experience, projects, skills, certifications (only kept sections)
  const keep = new Set(h.order(d));
  const flow = ["about", "education", "experience", "projects", "skills", "certificates"].filter((k) => keep.has(k));
  return { fonts: "family=EB+Garamond:ital,wght@0,400;0,600;0,700;1,400&family=Inter:wght@400;600;700", css, body: `<div class="top"></div><main class="w"><header>
<h1>${h.esc(d.name)}</h1>${d.headline ? `<p class="hl">${h.esc(d.headline)}</p>` : ""}<div class="ci">${contact.join('<span aria-hidden="true">·</span>')}</div>
${d.open_to ? `<p class="sm" style="margin-top:8px">Open to: ${h.esc(d.open_to)}</p>` : ""}</header>
${flow.map((k) => S[k] || "").join("")}</main>${h.footer(o)}` };
}

// ------------------------------------------------------------------ Corporate (company staff profile)
export function corporate(d, v, o, h) {
  const css = `body{background:#F3F4F6;color:#111827;font:15.5px/1.6 'Inter',system-ui,sans-serif}
.cover{height:190px;background:linear-gradient(120deg,var(--ac),color-mix(in srgb,var(--ac) 55%,#0F172A))}
.w{max-width:1100px;margin:-90px auto 0;padding:0 22px;display:grid;grid-template-columns:320px 1fr;gap:22px;align-items:start}
.pane{background:#fff;border:1px solid #E5E7EB;border-radius:14px;padding:24px}
.id{text-align:center;position:sticky;top:20px}
.av{width:124px;height:124px;margin:-86px auto 12px;border-radius:50%;border:5px solid #fff;background:var(--ac);color:#fff;display:grid;place-items:center;font:700 40px 'Inter';box-shadow:0 6px 20px rgba(0,0,0,.12)}
h1{font:700 24px/1.25 'Inter'}.hl{color:#4B5563;margin-top:4px}
.loc{font-size:14px;color:#6B7280;margin-top:6px}
.op{display:inline-block;margin-top:12px;font:600 13px 'Inter';color:#065F46;background:#D1FAE5;border-radius:99px;padding:5px 12px}
.btns{display:flex;flex-direction:column;gap:8px;margin-top:16px}
.btn{display:block;text-decoration:none;font:600 14px 'Inter';padding:10px;border-radius:10px;border:1px solid #D1D5DB;color:#111827}.btn.p{background:var(--ac);border-color:var(--ac);color:#fff}.btn:hover{filter:brightness(.96)}
.side h3{font:600 12px 'Inter';letter-spacing:.08em;text-transform:uppercase;color:#6B7280;margin:20px 0 8px;text-align:left}
.chips{display:flex;flex-wrap:wrap;gap:6px}.chips span{font-size:13px;padding:4px 10px;border-radius:8px;background:#F3F4F6;border:1px solid #E5E7EB}
.edu{text-align:left;font-size:14px}.edu b{display:block}.edu small{color:#6B7280}
.main{display:flex;flex-direction:column;gap:18px;margin-top:100px}
h2{font:700 18px 'Inter';margin-bottom:14px}
.ab{color:#374151}
.role{display:grid;grid-template-columns:48px 1fr;gap:14px;padding:14px 0;border-top:1px solid #F3F4F6}.role:first-of-type{border:0;padding-top:0}
.lg{width:48px;height:48px;border-radius:10px;background:color-mix(in srgb,var(--ac) 12%,#fff);color:var(--ac);display:grid;place-items:center;font:700 16px 'Inter'}
.role b{display:block}.role .o{color:#374151;font-size:14.5px}.role small{color:#6B7280;font-size:13px}.role p{color:#4B5563;margin-top:6px;font-size:14.5px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.pc{border:1px solid #E5E7EB;border-radius:12px;padding:16px;text-decoration:none;display:flex;flex-direction:column;gap:6px;transition:border-color .2s,box-shadow .2s}a.pc:hover{border-color:var(--ac);box-shadow:0 4px 16px rgba(0,0,0,.06)}
.pc b{font-size:15.5px}.pc p{color:#4B5563;font-size:14px}.tg{margin-top:auto;display:flex;gap:6px;flex-wrap:wrap}.tg span{font-size:12px;color:var(--ac);font-weight:600}
.vf{display:flex;gap:12px;align-items:center;padding:12px 0;border-top:1px solid #F3F4F6;text-decoration:none}.vf:first-of-type{border:0}.vf b{display:block}.vf small{color:#6B7280}.vf em{margin-left:auto;font-style:normal;font-weight:600;color:var(--ac);font-size:14px}
.seal{width:36px;height:36px;border-radius:50%;background:var(--ac);color:#fff;display:grid;place-items:center;font-weight:700;flex:none}
.ft{padding:30px 20px 50px;text-align:center;font-size:12px;color:#9CA3AF}.ft a{color:var(--ac)}
@media(max-width:860px){.w{grid-template-columns:1fr}.id{position:static}.main{margin-top:0}}`;
  const ini = (s) => h.esc((s || "?").split(/\s+/).slice(0, 2).map((w) => w[0]).join("").toUpperCase());
  const keep = new Set(h.order(d));
  const links = Object.entries(d.links || {}).filter(([, u]) => h.url(u));
  const S = {
    about: d.about && `<div class="pane" id="about"><h2>About</h2><p class="ab">${h.esc(d.about)}</p></div>`,
    experience: d.experience?.length && `<div class="pane" id="experience"><h2>Experience</h2>${d.experience.map((e) => `<div class="role"><span class="lg">${ini(e.org || e.role)}</span><span><b>${h.esc(e.role)}</b><span class="o">${h.esc(e.org)}</span><br><small>${h.esc(e.period)}</small><p>${h.esc(e.desc)}</p></span></div>`).join("")}</div>`,
    projects: d.projects?.length && `<div class="pane" id="projects"><h2>Featured projects</h2><div class="grid">${d.projects.map((p) => card(h, p, "pc", `<b>${h.esc(p.title)}${h.url(p.link) ? " ↗" : ""}</b><p>${h.esc(p.desc)}</p>${p.tags?.length ? `<div class="tg">${p.tags.map((t) => `<span>${h.esc(t)}</span>`).join("")}</div>` : ""}`)).join("")}</div></div>`,
    certificates: v.length && `<div class="pane" id="verified"><h2>Licenses & certifications</h2>${h.verifiedHtml(v)}</div>`,
  };
  const side = `<aside class="pane id"><div class="av">${h.initials(d.name)}</div><h1>${h.esc(d.name)}</h1><p class="hl">${h.esc(d.headline)}</p>
${d.location ? `<p class="loc">${h.esc(d.location)}</p>` : ""}${d.open_to ? `<span class="op">Open to ${h.esc(d.open_to)}</span>` : ""}
<div class="btns">${d.email && keep.has("contact") ? `<a class="btn p" href="mailto:${h.esc(d.email)}">Contact</a>` : ""}${links.map(([k, u]) => `<a class="btn" href="${h.url(u)}" target="_blank" rel="noopener">${h.LINKS[k] || h.esc(k)}</a>`).join("")}</div>
<div class="side">${keep.has("skills") && d.skills?.length ? `<h3>Skills</h3><div class="chips">${d.skills.map((s) => `<span>${h.esc(s)}</span>`).join("")}</div>` : ""}
${keep.has("education") && d.education?.length ? `<h3>Education</h3>${d.education.map((e) => `<div class="edu"><b>${h.esc(e.school)}</b><span>${h.esc(e.degree)}</span><br><small>${h.esc(e.year)}${e.detail ? ` · ${h.esc(e.detail)}` : ""}</small></div>`).join("")}` : ""}
${keep.has("contact") && d.phone ? `<h3>Phone</h3><div class="edu">${h.esc(d.phone)}</div>` : ""}</div></aside>`;
  return { fonts: "family=Inter:wght@400;500;600;700", css, body: `<div class="cover"></div><main class="w">${side}<div class="main">${["about", "experience", "projects", "certificates"].filter((k) => keep.has(k)).map((k) => S[k] || "").join("")}</div></main>${h.footer(o)}` };
}

export const PROFESSIONAL = [
  { id: "harvard", name: "Harvard CV", d: "Classic academic CV, print-ready — the style career offices recommend.", sw: ["#FFFFFF", "#A51C30"], group: "Professional" },
  { id: "corporate", name: "Corporate", d: "A company staff profile: photo card, experience timeline, projects.", sw: ["#F3F4F6", "#0A66C2"], group: "Professional" },
];
