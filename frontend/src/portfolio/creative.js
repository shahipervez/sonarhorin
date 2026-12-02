// Creative portfolio templates — pure HTML + CSS (the preview iframe runs no scripts), all user text escaped.
// Each builder: (d, verified, origin, h) → { css, fonts, body }. `h` = shared helpers from templates.js.

const yr = () => new Date().getFullYear();
const first = (d) => (d.name || "").split(" ")[0] || "me";
const tags = (h, p, cls = "tg") => (p.tags?.length ? `<div class="${cls}">${p.tags.map((t) => `<span>${h.esc(t)}</span>`).join("")}</div>` : "");
const card = (h, p, cls, inner) => {
  const u = h.url(p.link);
  return u ? `<a class="${cls}" href="${u}" target="_blank" rel="noopener">${inner}</a>` : `<div class="${cls}">${inner}</div>`;
};
const secId = (k) => (k === "certificates" ? "verified" : k);

// ------------------------------------------------------------------ 1. Galaxy (cosmos)
export function cosmos(d, v, o, h) {
  const sk = (d.skills || []).slice(0, 12);
  const css = `html,body{overflow-x:clip}body{background:#05040B;color:#E9E6F5;font:16px/1.7 'Sora',Inter,system-ui,sans-serif}
.sky{position:fixed;inset:0;z-index:-1;background:
radial-gradient(1px 1px at 10% 20%,#fff 50%,transparent 51%),radial-gradient(1px 1px at 30% 70%,#fff 50%,transparent 51%),
radial-gradient(1.5px 1.5px at 55% 35%,#fff 50%,transparent 51%),radial-gradient(1px 1px at 75% 80%,#fff 50%,transparent 51%),
radial-gradient(1px 1px at 88% 15%,#fff 50%,transparent 51%),radial-gradient(1.5px 1.5px at 42% 90%,#fff 50%,transparent 51%),
radial-gradient(60vmax 40vmax at 80% 0%,color-mix(in srgb,var(--ac) 30%,transparent),transparent 70%),
radial-gradient(50vmax 40vmax at 0% 100%,color-mix(in srgb,var(--ac) 18%,#1a0b3a),transparent 70%),#05040B;background-size:200px 200px,260px 260px,300px 300px,230px 230px,280px 280px,320px 320px,auto,auto,auto;animation:tw 9s ease-in-out infinite alternate}
@keyframes tw{to{background-position:20px 10px,-15px 20px,10px -20px,25px 15px,-20px -10px,15px 25px,0 0,0 0,0 0}}
.w{max-width:1100px;margin:0 auto;padding:0 24px}
.hero{min-height:92vh;display:grid;grid-template-columns:1.1fr .9fr;align-items:center;gap:30px;padding:60px 0}
.kick{font:600 12px/1 'Sora';letter-spacing:.3em;text-transform:uppercase;color:var(--ac)}
h1{font:700 clamp(48px,8vw,104px)/.95 'Sora';letter-spacing:-.04em;margin:18px 0;background:linear-gradient(120deg,#fff 30%,var(--ac));-webkit-background-clip:text;background-clip:text;color:transparent}
.hl{font-size:clamp(18px,2vw,22px);color:#B9B3D6;max-width:560px}
.op{display:inline-flex;gap:8px;align-items:center;margin-top:20px;padding:7px 14px;border-radius:99px;border:1px solid color-mix(in srgb,var(--ac) 50%,transparent);font-size:14px}.op i{width:8px;height:8px;border-radius:50%;background:#4ADE80;box-shadow:0 0 10px #4ADE80}
.lks{display:flex;gap:10px;flex-wrap:wrap;margin-top:24px}.lk{text-decoration:none;padding:9px 16px;border-radius:99px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);font-size:14px;transition:.25s}.lk:hover{background:var(--ac);border-color:var(--ac)}
.orbit{position:relative;aspect-ratio:1;max-width:440px;width:100%;margin:auto}
.sun{position:absolute;inset:37%;border-radius:50%;display:grid;place-items:center;font:700 clamp(26px,4vw,40px) 'Sora';color:#fff;background:radial-gradient(circle at 35% 30%,#fff,var(--ac) 45%,color-mix(in srgb,var(--ac) 40%,#000));box-shadow:0 0 60px var(--ac),0 0 140px color-mix(in srgb,var(--ac) 50%,transparent)}
.ring{position:absolute;border-radius:50%;border:1px dashed rgba(255,255,255,.14);animation:spin linear infinite}
.ring.r1{inset:24%;animation-duration:26s}.ring.r2{inset:12%;animation-duration:42s;animation-direction:reverse}.ring.r3{inset:3%;animation-duration:60s}
.ring b{position:absolute;left:50%;top:0;transform:translate(-50%,-50%);white-space:nowrap;font:600 12.5px 'Sora';padding:5px 11px;border-radius:99px;background:#120f24;border:1px solid color-mix(in srgb,var(--ac) 55%,transparent);color:#fff;box-shadow:0 0 18px color-mix(in srgb,var(--ac) 35%,transparent)}
.ring b:nth-of-type(2){top:auto;bottom:0;transform:translate(-50%,50%)}.ring b:nth-of-type(3){left:0;top:50%;transform:translate(-50%,-50%)}.ring b:nth-of-type(4){left:auto;right:0;top:50%;transform:translate(50%,-50%)}
@keyframes spin{to{transform:rotate(360deg)}}.ring b{animation:inherit;animation-direction:reverse}
section{padding:70px 0}h2{font:700 clamp(30px,4vw,48px)/1.05 'Sora';letter-spacing:-.03em;margin-bottom:26px}h2 small{display:block;font:600 12px 'Sora';letter-spacing:.3em;color:var(--ac);text-transform:uppercase;margin-bottom:10px}
.ab{font-size:clamp(19px,2vw,24px);color:#D8D3EE;max-width:820px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:18px}
.pl{position:relative;padding:26px;border-radius:24px;background:linear-gradient(160deg,rgba(255,255,255,.07),rgba(255,255,255,.02));border:1px solid rgba(255,255,255,.1);text-decoration:none;overflow:hidden;transition:transform .3s,border-color .3s;display:flex;flex-direction:column;gap:10px;min-height:220px}
.pl::before{content:"";position:absolute;width:160px;height:160px;right:-50px;top:-50px;border-radius:50%;background:radial-gradient(circle at 35% 35%,color-mix(in srgb,var(--ac) 80%,#fff),var(--ac) 40%,transparent 70%);opacity:.55;transition:transform .5s}
.pl:hover{transform:translateY(-6px);border-color:var(--ac)}.pl:hover::before{transform:scale(1.3)}
.pl h3{font:700 22px/1.2 'Sora';color:#fff;position:relative}.pl p{color:#B9B3D6;position:relative}
.tg{margin-top:auto;display:flex;gap:6px;flex-wrap:wrap;position:relative}.tg span{font-size:12px;padding:3px 10px;border-radius:99px;background:rgba(255,255,255,.08)}
.tl{position:relative;padding-left:30px}.tl::before{content:"";position:absolute;left:8px;top:8px;bottom:8px;width:2px;background:linear-gradient(var(--ac),transparent)}
.tl div{position:relative;margin-bottom:26px}.tl div::before{content:"";position:absolute;left:-28px;top:8px;width:14px;height:14px;border-radius:50%;background:var(--ac);box-shadow:0 0 14px var(--ac)}
.tl small{color:var(--ac);font-weight:600}.tl b{display:block;font-size:20px;color:#fff}.tl p{color:#B9B3D6}
.vf{display:flex;gap:14px;align-items:center;padding:16px 18px;border-radius:18px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.1);text-decoration:none;margin-bottom:10px}.vf b{display:block;color:#fff}.vf small{color:#B9B3D6}.vf em{margin-left:auto;font-style:normal;color:var(--ac);font-weight:600}
.seal{width:38px;height:38px;border-radius:50%;background:var(--ac);display:grid;place-items:center;color:#fff;font-weight:800;flex:none;box-shadow:0 0 18px var(--ac)}
.ct{text-align:center;padding:60px 20px;border-radius:32px;background:radial-gradient(circle at 50% 0%,color-mix(in srgb,var(--ac) 35%,transparent),transparent 70%),rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.08)}
.ct a{display:block;font:700 clamp(24px,4.5vw,48px)/1.25 'Sora';color:#fff;text-decoration:none;overflow-wrap:anywhere}.ct a:hover{color:var(--ac)}
.ft{padding:40px 20px 60px;text-align:center;font-size:13px;color:#7d7799}.ft a{color:var(--ac)}
@media(max-width:820px){.hero{grid-template-columns:1fr;min-height:auto}.orbit{max-width:min(300px,78vw)}}`;
  const rings = [sk.slice(0, 2), sk.slice(2, 5), sk.slice(5, 9)];
  const S = {
    about: d.about && `<section id="about"><h2><small>01 · About</small>Hello from ${h.esc(first(d))}'s universe.</h2><p class="ab">${h.esc(d.about)}</p></section>`,
    skills: sk.length > 9 && `<section id="skills"><h2><small>02 · More skills</small>Also in orbit</h2><div class="tg">${sk.slice(9).map((s) => `<span>${h.esc(s)}</span>`).join("")}</div></section>`,
    projects: d.projects?.length && `<section id="projects"><h2><small>03 · Projects</small>Planets I've built</h2><div class="grid">${d.projects.map((p) => card(h, p, "pl", `<h3>${h.esc(p.title)}</h3><p>${h.esc(p.desc)}</p>${tags(h, p)}`)).join("")}</div></section>`,
    experience: d.experience?.length && `<section id="experience"><h2><small>04 · Experience</small>Mission log</h2><div class="tl">${d.experience.map((e) => `<div><small>${h.esc(e.period)}</small><b>${h.esc(e.role)}${e.org ? ` · ${h.esc(e.org)}` : ""}</b><p>${h.esc(e.desc)}</p></div>`).join("")}</div></section>`,
    education: d.education?.length && `<section id="education"><h2><small>05 · Education</small>Launch pad</h2><div class="tl">${d.education.map((e) => `<div><small>${h.esc(e.year)}</small><b>${h.esc(e.degree)}</b><p>${h.esc(e.school)}${e.detail ? ` · ${h.esc(e.detail)}` : ""}</p></div>`).join("")}</div></section>`,
    certificates: v.length && `<section id="verified"><h2><small>06 · Verified</small>Signals you can check</h2>${h.verifiedHtml(v)}</section>`,
    contact: h.contactHtml(d) && `<section id="contact"><div class="ct"><h2><small>07 · Contact</small>Let's launch something.</h2>${h.contactHtml(d)}</div></section>`,
  };
  return { fonts: "family=Sora:wght@400;600;700", css, body: `<div class="sky"></div><main class="w"><header class="hero"><div>
<span class="kick">${d.location ? h.esc(d.location) : "Portfolio"} · ${yr()}</span><h1>${h.esc(d.name)}</h1><p class="hl">${h.esc(d.headline)}</p>
${d.open_to ? `<span class="op"><i></i>Open to ${h.esc(d.open_to)}</span>` : ""}<div class="lks">${h.linksHtml(d)}</div></div>
<div class="orbit" aria-hidden="true">${rings.map((r, i) => `<div class="ring r${i + 1}">${r.map((s) => `<b>${h.esc(s)}</b>`).join("")}</div>`).join("")}<div class="sun">${h.initials(d.name)}</div></div></header>
${h.order(d).map((k) => S[k] || "").join("")}</main>${h.footer(o)}` };
}

// ------------------------------------------------------------------ 2. Bento grid
export function bento(d, v, o, h) {
  const css = `body{background:#F2F1EE;color:#111;font:15.5px/1.6 'Manrope',Inter,system-ui,sans-serif}
.w{max-width:1180px;margin:0 auto;padding:28px 20px 10px}
.bx{display:grid;grid-template-columns:repeat(4,1fr);grid-auto-rows:minmax(150px,auto);gap:14px}
.t{background:#fff;border-radius:28px;padding:26px;border:1px solid #e6e3dc;position:relative;overflow:hidden;text-decoration:none;transition:transform .3s cubic-bezier(.2,.8,.2,1),box-shadow .3s}
a.t:hover,.t.p:hover{transform:translateY(-4px);box-shadow:0 20px 40px rgba(0,0,0,.08)}
.me{grid-column:span 2;grid-row:span 2;background:#111;color:#fff;display:flex;flex-direction:column;justify-content:space-between}
.me .av{width:64px;height:64px;border-radius:20px;background:var(--ac);display:grid;place-items:center;font:800 24px 'Manrope'}
.me h1{font:800 clamp(38px,5vw,64px)/1 'Manrope';letter-spacing:-.04em;margin-top:24px}.me p{color:#bbb;font-size:17px;margin-top:10px}
.op{position:absolute;top:26px;right:26px;font-size:13px;padding:6px 12px;border-radius:99px;background:rgba(255,255,255,.1)}.op::before{content:"●";color:#4ADE80;margin-right:6px}
.k{font:700 11px 'Manrope';letter-spacing:.18em;text-transform:uppercase;color:#8a877f;margin-bottom:10px;display:block}
.ab{grid-column:span 2;grid-row:span 2;font-size:17px}.ab p{font-size:clamp(17px,1.6vw,20px);line-height:1.55}
.loc{background:var(--ac);color:#fff}.loc b{display:block;font:800 26px/1.1 'Manrope';margin-top:4px}.loc .k{color:rgba(255,255,255,.75)}
.lk2{display:flex;flex-direction:column;gap:8px}.lk2 .lk{text-decoration:none;font-weight:700;display:flex;justify-content:space-between;border-bottom:1px solid #eee;padding:6px 0}.lk2 .lk:hover{color:var(--ac)}
.sk{grid-column:span 2}.sk div{display:flex;flex-wrap:wrap;gap:8px}.sk div span{padding:7px 13px;border-radius:12px;background:#F2F1EE;font-weight:600;font-size:14px}
.p{display:flex;flex-direction:column;gap:8px}.p.big{grid-column:span 2;background:color-mix(in srgb,var(--ac) 10%,#fff)}
.p h3{font:800 22px/1.15 'Manrope';letter-spacing:-.02em}.p p{color:#555;font-size:15px}.p .go{position:absolute;top:22px;right:22px;width:36px;height:36px;border-radius:50%;background:#111;color:#fff;display:grid;place-items:center;transition:transform .3s}.p:hover .go{transform:rotate(45deg)}
.tg{margin-top:auto;display:flex;gap:6px;flex-wrap:wrap}.tg span{font-size:12px;font-weight:700;color:var(--ac)}
.ex{grid-column:span 2}.ex div{padding:10px 0;border-top:1px solid #eee}.ex div:first-of-type{border:0}.ex b{display:block}.ex small{color:#8a877f}.ex p{color:#555;font-size:14.5px}
.vfw{grid-column:span 2}.vf{display:flex;gap:12px;align-items:center;text-decoration:none;padding:10px 0;border-top:1px solid #eee}.vf b{display:block}.vf small{color:#8a877f}.vf em{margin-left:auto;font-style:normal;color:var(--ac);font-weight:800}
.seal{width:34px;height:34px;border-radius:10px;background:var(--ac);color:#fff;display:grid;place-items:center;font-weight:800;flex:none}
.ct{grid-column:span 4;background:#111;color:#fff;text-align:center;padding:48px 20px}.ct a{display:inline-block;margin:6px 14px;font:800 clamp(20px,3.4vw,40px) 'Manrope';text-decoration:none;overflow-wrap:anywhere}.ct a:hover{color:var(--ac)}
.ft{padding:30px 20px 50px;text-align:center;font-size:13px;color:#8a877f}.ft a{color:var(--ac)}
@media(max-width:900px){.bx{grid-template-columns:repeat(2,1fr)}.ct{grid-column:span 2}}
@media(max-width:560px){.bx{grid-template-columns:1fr}.me,.ab,.sk,.p.big,.ex,.vfw,.ct{grid-column:span 1}}`;
  const sec = h.order(d);
  const T = {
    about: d.about && `<div class="t ab" id="about"><span class="k">About</span><p>${h.esc(d.about)}</p></div>`,
    skills: d.skills?.length && `<div class="t sk" id="skills"><span class="k">Toolbox</span><div>${d.skills.map((s) => `<span>${h.esc(s)}</span>`).join("")}</div></div>`,
    projects: (d.projects || []).map((p, i) => card(h, p, `t p${i === 0 ? " big" : ""}`, `<span class="k">Project 0${i + 1}</span>${h.url(p.link) ? `<span class="go">↗</span>` : ""}<h3>${h.esc(p.title)}</h3><p>${h.esc(p.desc)}</p>${tags(h, p)}`)).join(""),
    experience: d.experience?.length && `<div class="t ex" id="experience"><span class="k">Experience</span>${d.experience.map((e) => `<div><b>${h.esc(e.role)}${e.org ? ` · ${h.esc(e.org)}` : ""}</b><small>${h.esc(e.period)}</small><p>${h.esc(e.desc)}</p></div>`).join("")}</div>`,
    education: d.education?.length && `<div class="t ex" id="education"><span class="k">Education</span>${d.education.map((e) => `<div><b>${h.esc(e.degree)}</b><small>${h.esc(e.school)} · ${h.esc(e.year)}${e.detail ? ` · ${h.esc(e.detail)}` : ""}</small></div>`).join("")}</div>`,
    certificates: v.length && `<div class="t vfw" id="verified"><span class="k">Verified by সোনারহরিণ</span>${h.verifiedHtml(v)}</div>`,
    contact: h.contactHtml(d) && `<div class="t ct" id="contact"><span class="k" style="color:#999">Say hello</span>${h.contactHtml(d)}</div>`,
  };
  const links = h.linksHtml(d);
  return { fonts: "family=Manrope:wght@400;600;700;800", css, body: `<main class="w"><div class="bx">
<div class="t me"><div class="av">${h.initials(d.name)}</div>${d.open_to ? `<span class="op">${h.esc(d.open_to)}</span>` : ""}<div><h1>${h.esc(d.name)}</h1><p>${h.esc(d.headline)}</p></div></div>
${sec.includes("about") ? T.about || "" : ""}
${d.location ? `<div class="t loc"><span class="k">Based in</span><b>${h.esc(d.location)}</b></div>` : ""}
${links ? `<div class="t lk2"><span class="k">Find me</span>${links}</div>` : ""}
${sec.filter((k) => k !== "about").map((k) => T[k] || "").join("")}</div></main>${h.footer(o)}` };
}

// ------------------------------------------------------------------ 3. Magazine front page
export function magazine(d, v, o, h) {
  const [lead, ...rest] = d.projects || [];
  const css = `body{background:#F4EFE4;color:#1a1814;font:16px/1.6 'Source Serif 4',Georgia,serif}
.w{max-width:1120px;margin:0 auto;padding:24px 22px}
.mast{text-align:center;border-bottom:4px double #1a1814;padding-bottom:14px}
.meta{display:flex;justify-content:space-between;font:600 12px 'Inter';letter-spacing:.12em;text-transform:uppercase;border-bottom:1px solid #1a1814;padding-bottom:8px;margin-bottom:12px;gap:10px;flex-wrap:wrap}
.mast h1{font:900 clamp(44px,9vw,112px)/.9 'Playfair Display',serif;letter-spacing:-.02em}
.mast .sub{font:italic 400 clamp(16px,2vw,21px) 'Source Serif 4';margin-top:10px;color:#4a453b}
.bar{display:flex;justify-content:center;gap:20px;flex-wrap:wrap;padding:10px 0;border-bottom:1px solid #1a1814;font:600 13px 'Inter';text-transform:uppercase;letter-spacing:.08em}.bar a{text-decoration:none}.bar a:hover{color:var(--ac)}
.front{display:grid;grid-template-columns:2fr 1fr;gap:28px;padding:26px 0;border-bottom:1px solid #1a1814}
.lead .k,.side .k{font:700 12px 'Inter';letter-spacing:.14em;text-transform:uppercase;color:var(--ac)}
.lead h2{font:800 clamp(30px,4.4vw,54px)/1.02 'Playfair Display';margin:8px 0 14px}.lead h2 a{text-decoration:none}.lead h2 a:hover{color:var(--ac)}
.lead p{font-size:19px}.lead p.long{column-count:2;column-gap:26px}.lead p::first-letter{float:left;font:900 64px/.8 'Playfair Display';margin:6px 8px 0 0;color:var(--ac)}
.tg{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px;font:600 12px 'Inter';text-transform:uppercase;letter-spacing:.08em;color:#6b6559}
.side{border-left:1px solid #1a1814;padding-left:24px}.side blockquote{font:italic 400 clamp(20px,2.2vw,26px)/1.35 'Playfair Display';margin:10px 0 18px}
.box{border:2px solid #1a1814;padding:14px;margin-top:10px;background:#fbf8f1}.box b{display:block;font:800 18px 'Playfair Display'}.box span{font:13px 'Inter'}
section{padding:26px 0;border-bottom:1px solid #1a1814}section>h3{font:800 13px 'Inter';letter-spacing:.18em;text-transform:uppercase;margin-bottom:14px;display:flex;align-items:center;gap:12px}section>h3::after{content:"";flex:1;height:1px;background:#1a1814}
.cols{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:24px}
.st{text-decoration:none;display:block;border-top:3px solid var(--ac);padding-top:10px}.st h4{font:800 23px/1.15 'Playfair Display'}.st:hover h4{color:var(--ac)}.st p{font-size:15.5px;color:#3d3930;margin-top:6px}
.cl{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:6px 18px;font:600 14px 'Inter'}.cl span::before{content:"■ ";color:var(--ac)}
.rec div{display:grid;grid-template-columns:140px 1fr;gap:16px;padding:10px 0;border-top:1px dotted #8a8170}.rec div:first-child{border:0}.rec small{font:600 12px 'Inter';text-transform:uppercase;color:#6b6559}.rec b{font:700 19px 'Playfair Display'}.rec p{font-size:15px;color:#3d3930}
.vf{display:flex;gap:12px;align-items:center;padding:10px 0;border-top:1px dotted #8a8170;text-decoration:none}.vf b{display:block;font-family:'Playfair Display'}.vf small{font:12px 'Inter';color:#6b6559}.vf em{margin-left:auto;font:700 13px 'Inter';font-style:normal;color:var(--ac)}
.seal{width:34px;height:34px;border-radius:50%;border:2px solid var(--ac);color:var(--ac);display:grid;place-items:center;font-weight:800;flex:none}
.ct{text-align:center}.ct a{display:block;font:800 clamp(24px,4vw,44px) 'Playfair Display';text-decoration:none;overflow-wrap:anywhere}.ct a:hover{color:var(--ac)}
.ft{padding:26px 20px 50px;text-align:center;font:12px 'Inter';color:#6b6559}.ft a{color:var(--ac)}
@media(max-width:820px){.front{grid-template-columns:1fr}.side{border:0;padding:0}.lead p{column-count:1}.rec div{grid-template-columns:1fr;gap:2px}}`;
  const S = {
    about: "",
    skills: d.skills?.length && `<section id="skills"><h3>Skills in brief</h3><div class="cl">${d.skills.map((s) => `<span>${h.esc(s)}</span>`).join("")}</div></section>`,
    projects: rest.length && `<section id="projects"><h3>More stories</h3><div class="cols">${rest.map((p) => card(h, p, "st", `<h4>${h.esc(p.title)}</h4><p>${h.esc(p.desc)}</p>${tags(h, p)}`)).join("")}</div></section>`,
    experience: d.experience?.length && `<section id="experience"><h3>On the record</h3><div class="rec">${d.experience.map((e) => `<div><small>${h.esc(e.period)}</small><span><b>${h.esc(e.role)}${e.org ? `, ${h.esc(e.org)}` : ""}</b><p>${h.esc(e.desc)}</p></span></div>`).join("")}</div></section>`,
    education: d.education?.length && `<section id="education"><h3>Education</h3><div class="rec">${d.education.map((e) => `<div><small>${h.esc(e.year)}</small><span><b>${h.esc(e.degree)}</b><p>${h.esc(e.school)}${e.detail ? ` · ${h.esc(e.detail)}` : ""}</p></span></div>`).join("")}</div></section>`,
    certificates: v.length && `<section id="verified"><h3>Fact-checked</h3>${h.verifiedHtml(v)}</section>`,
    contact: h.contactHtml(d) && `<section id="contact"><h3>Letters to the editor</h3><div class="ct">${h.contactHtml(d)}</div></section>`,
  };
  const leadHtml = lead
    ? `<div class="lead"><span class="k">Cover story</span><h2>${h.url(lead.link) ? `<a href="${h.url(lead.link)}" target="_blank" rel="noopener">${h.esc(lead.title)}</a>` : h.esc(lead.title)}</h2><p class="${(lead.desc || "").length > 320 ? "long" : ""}">${h.esc(lead.desc)}</p>${lead.tags?.length ? `<div class="tg">${lead.tags.map((t) => `<span>${h.esc(t)}</span>`).join("")}</div>` : ""}</div>`
    : `<div class="lead"><span class="k">Profile</span><h2>${h.esc(d.headline)}</h2><p>${h.esc(d.about)}</p></div>`;
  return { fonts: "family=Playfair+Display:wght@700;800;900&family=Source+Serif+4:ital,wght@0,400;0,600;1,400&family=Inter:wght@400;600;700;800", css, body: `<main class="w">
<header class="mast"><div class="meta"><span>Vol. ${yr() % 100} · No. 1</span><span>${h.esc(d.location || "Bangladesh")}</span><span>${d.open_to ? `Now hiring me: ${h.esc(d.open_to)}` : "Portfolio edition"}</span></div>
<h1>The ${h.esc(first(d))} Times</h1><p class="sub">${h.esc(d.headline)}</p></header>
<nav class="bar">${h.order(d).filter((k) => S[k]).map((k) => `<a href="#${secId(k)}">${k}</a>`).join("")}${h.linksHtml(d)}</nav>
<div class="front">${leadHtml}<aside class="side"><span class="k">In their own words</span><blockquote>“${h.esc((d.about || d.headline || "").slice(0, 220))}${(d.about || "").length > 220 ? "…" : ""}”</blockquote>
${d.education?.[0] ? `<div class="box"><b>${h.esc(d.education[0].degree)}</b><span>${h.esc(d.education[0].school)} · ${h.esc(d.education[0].year)}</span></div>` : ""}</aside></div>
${h.order(d).map((k) => S[k] || "").join("")}</main>${h.footer(o)}` };
}

// ------------------------------------------------------------------ 4. Neo-brutal
export function neo(d, v, o, h) {
  const css = `body{background:#FFFBEA;color:#000;font:16px/1.55 'Archivo',Inter,system-ui,sans-serif}
.w{max-width:1140px;margin:0 auto;padding:24px 20px}
.b{border:3px solid #000;box-shadow:6px 6px 0 #000;border-radius:16px;background:#fff}
.hero{display:grid;grid-template-columns:1.4fr 1fr;gap:20px;margin:20px 0 40px}
.hi{padding:clamp(24px,4vw,44px);background:var(--ac);color:#000;position:relative}
.stk{display:inline-block;padding:6px 14px;border:3px solid #000;border-radius:99px;background:#fff;font:800 13px 'Archivo';transform:rotate(-3deg)}
h1{font:900 clamp(48px,8.5vw,110px)/.9 'Archivo Black','Archivo';letter-spacing:-.03em;margin:18px 0 12px;text-transform:uppercase;word-break:break-word}
.hl{font:700 clamp(18px,2vw,23px) 'Archivo';background:#fff;display:inline;padding:2px 6px;box-decoration-break:clone;-webkit-box-decoration-break:clone;line-height:1.7}
.card2{padding:26px;display:flex;flex-direction:column;gap:14px;background:#FF90E8}.sk.mini{margin-top:auto}.sk.mini span{font-size:13px;padding:5px 11px;transform:rotate(-2deg)}.sk.mini span:nth-child(even){transform:rotate(2deg)}.cnt{font:900 16px 'Archivo'}
.av{width:92px;height:92px;border:3px solid #000;border-radius:50%;background:#fff;display:grid;place-items:center;font:900 32px 'Archivo Black'}
.lks{display:flex;gap:10px;flex-wrap:wrap}.lk{text-decoration:none;font:800 14px 'Archivo';padding:9px 14px;border:3px solid #000;border-radius:10px;background:#fff;box-shadow:3px 3px 0 #000;transition:.15s}.lk:hover{transform:translate(3px,3px);box-shadow:0 0 0 #000}
section{margin:46px 0}h2{display:inline-block;font:900 clamp(30px,4vw,48px) 'Archivo Black';background:#000;color:#fff;padding:4px 14px;transform:rotate(-1deg);margin-bottom:22px;text-transform:uppercase}
.ab{padding:26px;font:600 clamp(18px,2vw,22px)/1.5 'Archivo'}
.sk{display:flex;flex-wrap:wrap;gap:10px}.sk span{font:800 15px 'Archivo';padding:8px 14px;border:3px solid #000;border-radius:99px;background:#FFC900;box-shadow:3px 3px 0 #000}.sk span:nth-child(3n+2){background:#90F1EF}.sk span:nth-child(3n){background:#FF90E8}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:22px}
.pc{padding:22px;text-decoration:none;display:flex;flex-direction:column;gap:10px;transition:.15s;background:#fff}.pc:nth-child(4n+1){background:#90F1EF}.pc:nth-child(4n+2){background:#FFC900}.pc:nth-child(4n+3){background:#C1FF72}
a.pc:hover{transform:translate(6px,6px);box-shadow:0 0 0 #000}.pc h3{font:900 24px/1.1 'Archivo'}.pc p{font-weight:500}
.tg{margin-top:auto;display:flex;gap:6px;flex-wrap:wrap}.tg span{font:800 12px 'Archivo';border:2px solid #000;border-radius:6px;padding:2px 8px;background:#fff}
.row{padding:18px 22px;margin-bottom:14px;display:grid;grid-template-columns:170px 1fr;gap:16px}.row small{font:800 14px 'Archivo'}.row b{font:900 20px 'Archivo';display:block}.row p{font-weight:500}
.vf{display:flex;gap:12px;align-items:center;padding:14px 18px;margin-bottom:12px;text-decoration:none;border:3px solid #000;border-radius:14px;background:#fff;box-shadow:4px 4px 0 #000}.vf b{display:block}.vf em{margin-left:auto;font:900 14px 'Archivo';font-style:normal}
.seal{width:38px;height:38px;border:3px solid #000;border-radius:50%;background:#C1FF72;display:grid;place-items:center;font-weight:900;flex:none}
.ct{padding:clamp(26px,5vw,56px);background:#FFC900;text-align:center}.ct a{display:block;font:900 clamp(24px,4.5vw,52px)/1.2 'Archivo Black';text-decoration:none;overflow-wrap:anywhere}.ct a:hover{text-decoration:underline wavy}
.ft{padding:30px 20px 50px;text-align:center;font:700 13px 'Archivo'}
@media(max-width:820px){.hero{grid-template-columns:1fr}.row{grid-template-columns:1fr;gap:2px}}`;
  const S = {
    about: d.about && `<section id="about"><h2>About me</h2><div class="b ab">${h.esc(d.about)}</div></section>`,
    skills: d.skills?.length && `<section id="skills"><h2>Skills</h2><div class="sk">${d.skills.map((s) => `<span>${h.esc(s)}</span>`).join("")}</div></section>`,
    projects: d.projects?.length && `<section id="projects"><h2>Projects</h2><div class="grid">${d.projects.map((p) => card(h, p, "b pc", `<h3>${h.esc(p.title)} ${h.url(p.link) ? "↗" : ""}</h3><p>${h.esc(p.desc)}</p>${tags(h, p)}`)).join("")}</div></section>`,
    experience: d.experience?.length && `<section id="experience"><h2>Experience</h2>${d.experience.map((e) => `<div class="b row"><small>${h.esc(e.period)}</small><span><b>${h.esc(e.role)}${e.org ? ` @ ${h.esc(e.org)}` : ""}</b><p>${h.esc(e.desc)}</p></span></div>`).join("")}</section>`,
    education: d.education?.length && `<section id="education"><h2>Education</h2>${d.education.map((e) => `<div class="b row"><small>${h.esc(e.year)}</small><span><b>${h.esc(e.degree)}</b><p>${h.esc(e.school)}${e.detail ? ` · ${h.esc(e.detail)}` : ""}</p></span></div>`).join("")}</section>`,
    certificates: v.length && `<section id="verified"><h2>Verified ✓</h2>${h.verifiedHtml(v)}</section>`,
    contact: h.contactHtml(d) && `<section id="contact"><div class="b ct"><h2>Hire me!</h2>${h.contactHtml(d)}</div></section>`,
  };
  return { fonts: "family=Archivo+Black&family=Archivo:wght@500;600;700;800;900", css, body: `<main class="w"><header class="hero">
<div class="b hi"><span class="stk">${d.open_to ? `👋 Open to ${h.esc(d.open_to)}` : "👋 Hello!"}</span><h1>${h.esc(d.name)}</h1><span class="hl">${h.esc(d.headline)}</span></div>
<div class="b card2"><div class="av">${h.initials(d.name)}</div>${d.location ? `<b>📍 ${h.esc(d.location)}</b>` : ""}<div class="lks">${h.linksHtml(d)}</div>
${(d.skills || []).length ? `<div class="sk mini">${d.skills.slice(0, 6).map((x) => `<span>${h.esc(x)}</span>`).join("")}</div>` : ""}${d.projects?.length ? `<b class="cnt">${d.projects.length} project${d.projects.length > 1 ? "s" : ""} below ↓</b>` : ""}</div></header>
${h.order(d).map((k) => S[k] || "").join("")}</main>${h.footer(o)}` };
}

// ------------------------------------------------------------------ 5. Story (chapters)
export function story(d, v, o, h) {
  const css = `body{background:#0E0E10;color:#F3EFE8;font:17px/1.75 'Newsreader',Georgia,serif}
.w{max-width:860px;margin:0 auto;padding:0 24px}
.cover{min-height:100vh;display:flex;flex-direction:column;justify-content:center;position:relative}
.cover::after{content:"scroll ↓";position:absolute;bottom:30px;left:0;font:600 12px 'Inter';letter-spacing:.3em;text-transform:uppercase;color:#7c7768;animation:bob 2s ease-in-out infinite}@keyframes bob{50%{transform:translateY(6px)}}
.cover small{font:600 12px 'Inter';letter-spacing:.3em;text-transform:uppercase;color:var(--ac)}
h1{font:italic 500 clamp(54px,10vw,128px)/.95 'Newsreader';letter-spacing:-.03em;margin:18px 0}
.cover p{font-size:clamp(20px,2.4vw,27px);color:#c9c3b6;max-width:640px}
.lks{display:flex;gap:16px;flex-wrap:wrap;margin-top:28px}.lk{font:600 14px 'Inter';text-decoration:none;border-bottom:1px solid var(--ac);padding-bottom:2px}.lk:hover{color:var(--ac)}
.ch{padding:16vh 0 8vh;border-top:1px solid #26252a}
.ch .n{font:600 12px 'Inter';letter-spacing:.3em;text-transform:uppercase;color:var(--ac)}
.ch h2{font:italic 500 clamp(36px,6vw,72px)/1 'Newsreader';margin:10px 0 26px}
.big{font-size:clamp(21px,2.4vw,28px);line-height:1.55;color:#e6e0d4}
.big::first-letter{font:500 3.4em/.8 'Newsreader';float:left;margin:8px 12px 0 0;color:var(--ac)}
.beat{margin:0 0 42px;padding-left:22px;border-left:2px solid var(--ac)}.beat small{font:600 12px 'Inter';letter-spacing:.12em;text-transform:uppercase;color:#8d877a}.beat h3{font:500 clamp(24px,3vw,34px)/1.15 'Newsreader';margin:4px 0 8px}.beat h3 a{text-decoration:none}.beat h3 a:hover{color:var(--ac)}.beat p{color:#c9c3b6}
.tg{display:flex;gap:10px;flex-wrap:wrap;margin-top:8px;font:600 12px 'Inter';color:var(--ac)}.tg span::before{content:"#"}
.sk{display:flex;flex-wrap:wrap;gap:8px 14px;font:italic 500 clamp(22px,3vw,34px) 'Newsreader';color:#e6e0d4}.sk span:not(:last-child)::after{content:" ·";color:var(--ac)}
@supports (animation-timeline:view()){.beat,.big,.sk{animation:rise linear both;animation-timeline:view();animation-range:entry 0% cover 30%}@keyframes rise{from{opacity:0;transform:translateY(40px)}}}
.vf{display:flex;gap:14px;align-items:center;padding:16px 0;border-top:1px solid #26252a;text-decoration:none}.vf b{display:block;font-size:20px}.vf small{font:13px 'Inter';color:#8d877a}.vf em{margin-left:auto;font:600 13px 'Inter';font-style:normal;color:var(--ac)}
.seal{width:38px;height:38px;border-radius:50%;border:1px solid var(--ac);color:var(--ac);display:grid;place-items:center;flex:none}
.end{text-align:center}.end a{display:block;font:italic 500 clamp(28px,5vw,58px)/1.25 'Newsreader';text-decoration:none;overflow-wrap:anywhere}.end a:hover{color:var(--ac)}
.ft{padding:40px 20px 60px;text-align:center;font:12px 'Inter';color:#7c7768}.ft a{color:var(--ac)}`;
  let n = 0;
  const C = (id, title, inner) => `<section class="ch" id="${id}"><span class="n">Chapter ${++n}</span><h2>${title}</h2>${inner}</section>`;
  const S = {
    about: () => d.about && C("about", "Who I am", `<p class="big">${h.esc(d.about)}</p>`),
    education: () => d.education?.length && C("education", "Where it started", d.education.map((e) => `<div class="beat"><small>${h.esc(e.year)}</small><h3>${h.esc(e.degree)}</h3><p>${h.esc(e.school)}${e.detail ? ` · ${h.esc(e.detail)}` : ""}</p></div>`).join("")),
    skills: () => d.skills?.length && C("skills", "What I picked up", `<div class="sk">${d.skills.map((s) => `<span>${h.esc(s)}</span>`).join("")}</div>`),
    experience: () => d.experience?.length && C("experience", "First steps at work", d.experience.map((e) => `<div class="beat"><small>${h.esc(e.period)}</small><h3>${h.esc(e.role)}${e.org ? `, ${h.esc(e.org)}` : ""}</h3><p>${h.esc(e.desc)}</p></div>`).join("")),
    projects: () => d.projects?.length && C("projects", "Things I built", d.projects.map((p) => `<div class="beat"><h3>${h.url(p.link) ? `<a href="${h.url(p.link)}" target="_blank" rel="noopener">${h.esc(p.title)} ↗</a>` : h.esc(p.title)}</h3><p>${h.esc(p.desc)}</p>${p.tags?.length ? `<div class="tg">${p.tags.map((t) => `<span>${h.esc(t)}</span>`).join("")}</div>` : ""}</div>`).join("")),
    certificates: () => v.length && C("verified", "Proof, not promises", h.verifiedHtml(v)),
    contact: () => h.contactHtml(d) && C("contact", "The next chapter — with you?", `<div class="end">${h.contactHtml(d)}</div>`),
  };
  // story order: about → education → skills → experience → projects → verified → contact (only the sections you kept)
  const keep = new Set(h.order(d));
  const flow = ["about", "education", "skills", "experience", "projects", "certificates", "contact"].filter((k) => keep.has(k));
  return { fonts: "family=Newsreader:ital,wght@0,400;0,500;1,500&family=Inter:wght@400;600", css, body: `<main class="w"><header class="cover"><small>${h.esc(d.location || "A story")} · ${yr()}</small>
<h1>${h.esc(d.name)}</h1><p>${h.esc(d.headline)}${d.open_to ? ` — open to ${h.esc(d.open_to)}.` : ""}</p><div class="lks">${h.linksHtml(d)}</div></header>
${flow.map((k) => S[k]() || "").join("")}</main>${h.footer(o)}` };
}

// ------------------------------------------------------------------ 6. Nakshi Kantha (Bangladeshi folk)
export function nakshi(d, v, o, h) {
  const css = `body{background:#FBF3E4;color:#2B1D14;font:16px/1.75 'Hind Siliguri',Inter,system-ui,sans-serif}
.stitch{height:14px;background:repeating-linear-gradient(90deg,var(--ac) 0 10px,transparent 10px 18px) center/100% 2px no-repeat,repeating-linear-gradient(90deg,transparent 0 4px,#C2410C 4px 8px,transparent 8px 14px) 0 0/100% 4px no-repeat,repeating-linear-gradient(90deg,transparent 0 4px,#C2410C 4px 8px,transparent 8px 14px) 0 100%/100% 4px no-repeat}
.w{max-width:960px;margin:0 auto;padding:0 22px}
.quilt{margin:34px 0;padding:clamp(26px,5vw,54px);border:2px dashed var(--ac);border-radius:4px;outline:6px solid #FBF3E4;box-shadow:0 0 0 8px color-mix(in srgb,var(--ac) 25%,#FBF3E4),0 0 0 10px var(--ac);background:
radial-gradient(circle at 0 0,color-mix(in srgb,var(--ac) 22%,transparent) 0 26px,transparent 27px),radial-gradient(circle at 100% 0,color-mix(in srgb,var(--ac) 22%,transparent) 0 26px,transparent 27px),
radial-gradient(circle at 0 100%,color-mix(in srgb,var(--ac) 22%,transparent) 0 26px,transparent 27px),radial-gradient(circle at 100% 100%,color-mix(in srgb,var(--ac) 22%,transparent) 0 26px,transparent 27px),#FFFBF3;text-align:center;position:relative}
.lotus{width:84px;height:84px;margin:0 auto 10px;border-radius:50%;display:grid;place-items:center;background:conic-gradient(from 0deg,var(--ac) 0 12.5%,#C2410C 0 25%,var(--ac) 0 37.5%,#C2410C 0 50%,var(--ac) 0 62.5%,#C2410C 0 75%,var(--ac) 0 87.5%,#C2410C 0);animation:rot 30s linear infinite}
.lotus b{width:58px;height:58px;border-radius:50%;background:#FFFBF3;display:grid;place-items:center;font:700 22px 'Hind Siliguri';color:var(--ac);animation:rot 30s linear infinite reverse}@keyframes rot{to{transform:rotate(360deg)}}
h1{font:400 clamp(42px,7vw,84px)/1.15 'Galada','Hind Siliguri',cursive;color:var(--ac)}.hl{font-size:clamp(17px,2vw,21px);color:#5a4636;max-width:620px;margin:6px auto 0}
.chips{display:flex;justify-content:center;gap:8px;flex-wrap:wrap;margin-top:16px}.chip{padding:5px 14px;border:1.5px dashed #C2410C;border-radius:99px;font-size:14px}
.lks{display:flex;justify-content:center;gap:12px;flex-wrap:wrap;margin-top:14px}.lk{color:var(--ac);font-weight:700;text-decoration:none;border-bottom:2px dotted currentColor}
section{margin:42px 0}h2{text-align:center;margin-bottom:20px}h2 b{display:block;font:400 36px 'Galada',cursive;color:var(--ac)}h2 small{font:600 12px Inter;letter-spacing:.25em;text-transform:uppercase;color:#9a7b5f}
h2::after{content:"✿ ❀ ✿";display:block;color:#C2410C;font-size:14px;letter-spacing:.5em;margin-top:4px}
.ab{font-size:18px;text-align:center;max-width:760px;margin:0 auto}
.sk{display:flex;flex-wrap:wrap;justify-content:center;gap:10px}.sk span{padding:7px 15px;background:#FFFBF3;border:2px dashed var(--ac);border-radius:10px;font-weight:600}
.pj{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:18px}
.pc{background:#FFFBF3;padding:22px;border:2px dashed #C2410C;border-radius:6px;box-shadow:0 0 0 5px #FFFBF3,0 0 0 7px color-mix(in srgb,var(--ac) 40%,transparent);text-decoration:none;display:flex;flex-direction:column;gap:6px;transition:transform .25s}a.pc:hover{transform:rotate(-1deg) scale(1.02)}
.pc h3{font-size:19px;color:var(--ac)}.pc p{font-size:15px;color:#5a4636}.tg{margin-top:auto;display:flex;flex-wrap:wrap;gap:6px}.tg span{font-size:12.5px;color:#C2410C;font-weight:600}.tg span::before{content:"✦ "}
.tl{max-width:720px;margin:0 auto}.tl div{display:grid;grid-template-columns:130px 1fr;gap:14px;padding:12px 0;border-top:2px dotted #e2c9a6}.tl div:first-child{border:0}.tl small{color:#9a7b5f;font-weight:600}.tl b{display:block;font-size:18px}.tl p{color:#5a4636}
.vf{display:flex;gap:12px;align-items:center;max-width:720px;margin:0 auto 10px;padding:12px 16px;background:#FFFBF3;border:2px dashed var(--ac);border-radius:8px;text-decoration:none}.vf b{display:block}.vf small{color:#9a7b5f}.vf em{margin-left:auto;font-style:normal;font-weight:700;color:var(--ac)}
.seal{width:36px;height:36px;border-radius:50%;background:var(--ac);color:#fff;display:grid;place-items:center;font-weight:800;flex:none}
.ct{text-align:center}.ct a{display:block;font:600 clamp(20px,3.6vw,34px) Inter;color:var(--ac);text-decoration:none;overflow-wrap:anywhere;margin:4px 0}
.ft{padding:20px 22px 50px;text-align:center;font-size:13px;color:#9a7b5f}.ft a{color:var(--ac)}
@media(max-width:640px){.tl div{grid-template-columns:1fr;gap:2px}}`;
  const H = (k) => `<h2><b>${h.BN[k][0]}</b><small>${h.BN[k][1]}</small></h2>`;
  const S = {
    about: d.about && `<section id="about">${H("about")}<p class="ab">${h.esc(d.about)}</p></section>`,
    skills: d.skills?.length && `<section id="skills">${H("skills")}<div class="sk">${d.skills.map((s) => `<span>${h.esc(s)}</span>`).join("")}</div></section>`,
    projects: d.projects?.length && `<section id="projects">${H("projects")}<div class="pj">${d.projects.map((p) => card(h, p, "pc", `<h3>${h.esc(p.title)}${h.url(p.link) ? " ↗" : ""}</h3><p>${h.esc(p.desc)}</p>${tags(h, p)}`)).join("")}</div></section>`,
    experience: d.experience?.length && `<section id="experience">${H("experience")}<div class="tl">${d.experience.map((e) => `<div><small>${h.esc(e.period)}</small><span><b>${h.esc(e.role)}${e.org ? ` · ${h.esc(e.org)}` : ""}</b><p>${h.esc(e.desc)}</p></span></div>`).join("")}</div></section>`,
    education: d.education?.length && `<section id="education">${H("education")}<div class="tl">${d.education.map((e) => `<div><small>${h.esc(e.year)}</small><span><b>${h.esc(e.degree)}</b><p>${h.esc(e.school)}${e.detail ? ` · ${h.esc(e.detail)}` : ""}</p></span></div>`).join("")}</div></section>`,
    certificates: v.length && `<section id="verified">${H("certificates")}${h.verifiedHtml(v)}</section>`,
    contact: h.contactHtml(d) && `<section id="contact">${H("contact")}<div class="ct">${h.contactHtml(d)}</div></section>`,
  };
  return { fonts: "family=Galada&family=Hind+Siliguri:wght@400;500;600;700&family=Inter:wght@400;600", css, body: `<div class="stitch"></div><main class="w"><header class="quilt">
<div class="lotus"><b>${h.initials(d.name)}</b></div><h1>${h.esc(d.name)}</h1>${d.headline ? `<p class="hl">${h.esc(d.headline)}</p>` : ""}
<div class="chips">${d.location ? `<span class="chip">📍 ${h.esc(d.location)}</span>` : ""}${d.open_to ? `<span class="chip">● ${h.esc(d.open_to)}</span>` : ""}</div><div class="lks">${h.linksHtml(d)}</div></header>
${h.order(d).map((k) => S[k] || "").join("")}</main><div class="stitch"></div>${h.footer(o)}` };
}

export const CREATIVE = [
  { id: "cosmos", name: "Galaxy", bn: "গ্যালাক্সি", d: "Starfield, your skills orbit your initials.", sw: ["#05040B", "#E9E6F5"], tags: "dark space galaxy cosmos star night tech ai futuristic glow neon মহাকাশ তারা গ্যালাক্সি অন্ধকার" },
  { id: "bento", name: "Bento", bn: "বেন্টো", d: "Apple-style tiles — clean and modern.", sw: ["#F2F1EE", "#111111"], tags: "minimal clean modern apple bento grid tiles simple product designer সাদা পরিষ্কার মিনিমাল" },
  { id: "magazine", name: "Magazine", bn: "ম্যাগাজিন", d: "Your own newspaper front page.", sw: ["#F4EFE4", "#1A1814"], tags: "newspaper magazine editorial writer journalist classic vintage paper story পত্রিকা ম্যাগাজিন লেখক" },
  { id: "neo", name: "Neo-brutal", bn: "নিও-ব্রুটাল", d: "Thick borders, stickers, loud colours.", sw: ["#FFFBEA", "#000000"], tags: "bold fun playful loud brutal neobrutal colorful sticker creative quirky young রঙিন মজার" },
  { id: "story", name: "Story", bn: "গল্প", d: "Your journey in chapters, as you scroll.", sw: ["#0E0E10", "#F3EFE8"], tags: "story journey chapters narrative scroll book elegant dark serif গল্প যাত্রা জার্নি" },
  { id: "nakshi", name: "Nakshi Kantha", bn: "নকশিকাঁথা", d: "Stitched borders and alpana — proudly Bangladeshi.", sw: ["#FBF3E4", "#C2410C"], tags: "bangla bangladesh traditional folk nakshi kantha culture local heritage desi বাংলা দেশি ঐতিহ্য নকশি কাঁথা আলপনা" },
];
