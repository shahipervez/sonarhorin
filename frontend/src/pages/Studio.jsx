import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, download } from "../api";
import { useLang } from "../i18n";
import { confetti, toast } from "../utils";
import { Aurora, JobPicker, KeywordFlight, Magnetic, ResumePicker, ScoreRing, jobFromId, jobReady } from "../components/career/kit";

const TEMPLATES = [
  ["modern", "Modern", "আধুনিক"],
  ["classic", "Classic", "ক্লাসিক"],
  ["minimal", "Minimal", "মিনিমাল"],
];

/** Wrap job keywords found in a string in <mark> so the tailored CV "lights up" where it matches the job. */
function useMarker(words) {
  return useMemo(() => {
    const list = (words || []).map((w) => String(w).trim()).filter((w) => w.length > 1).sort((a, b) => b.length - a.length);
    if (!list.length) return null;
    const esc = list.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
    return new RegExp(`(^|[^A-Za-z0-9])(${esc.join("|")})(?=[^A-Za-z0-9]|$)`, "gi");
  }, [words]);
}
function Marked({ text, rx }) {
  if (!rx || !text) return text || null;
  const out = [];
  let last = 0, k = 0;
  String(text).replace(rx, (m, pre, word, idx) => {
    const at = idx + pre.length;
    out.push(String(text).slice(last, at), <mark key={k++} className="cvp-hit">{word}</mark>);
    last = at + word.length;
    return m;
  });
  out.push(String(text).slice(last));
  return out;
}

/** The CV rendered like the exported PDF — optionally editable in place. */
function Paper({ c, template, edit, onEdit, L, marks, onImprove }) {
  const rx = useMarker(edit ? [] : marks);
  const M = (v) => <Marked text={v} rx={rx} />;
  const set = (patch) => onEdit({ ...c, ...patch });
  const contact = ["email", "phone", "location", "linkedin", "github", "website"].map((k) => c.contact?.[k]).filter(Boolean);
  const field = (v, k, rows = 1, cls = "") => edit
    ? (rows === 1
      ? <input className={`cvp-edit ${cls}`} value={v || ""} onChange={(e) => set({ [k]: e.target.value })} />
      : <textarea className={`cvp-edit ${cls}`} rows={rows} value={v || ""} onChange={(e) => set({ [k]: e.target.value })} />)
    : <span className={cls}>{M(v)}</span>;
  const setItem = (key, i, patch) => set({ [key]: c[key].map((x, j) => (j === i ? { ...x, ...patch } : x)) });
  const bullets = (key, i, list) => list.map((b, bi) => (
    <li key={bi}>{edit
      ? <textarea className="cvp-edit" rows={2} value={b} onChange={(e) => setItem(key, i, { bullets: list.map((x, xj) => (xj === bi ? e.target.value : x)) })} />
      : <>{M(b)}{onImprove && <button type="button" className="cvp-imp" title={L ? "এই লাইনটা আরও শক্তিশালী করো" : "Make this line stronger"} onClick={() => onImprove(key, i, bi, b)}>✨</button>}</>}</li>
  ));
  return (
    <article className={`cvp ${template} ${edit ? "editing" : ""}`}>
      <h3 className="cvp-name">{c.name || "Your Name"}</h3>
      <div className="cvp-hl">{field(c.headline, "headline")}</div>
      {contact.length > 0 && <div className="cvp-ct">{contact.join("  ·  ")}</div>}
      {(c.summary || edit) && <section><h4>{L ? "সারাংশ" : "Summary"}</h4><p>{field(c.summary, "summary", 4)}</p></section>}
      {c.skills?.length > 0 && (
        <section><h4>{L ? "স্কিল" : "Skills"}</h4>
          {edit
            ? <input className="cvp-edit" value={c.skills.join(", ")} onChange={(e) => set({ skills: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) })} />
            : <p className="cvp-skills">{c.skills.map((s) => <span key={s} className={rx && new RegExp(rx.source, "i").test(s) ? "hit" : ""}>{s}</span>)}</p>}
        </section>
      )}
      {c.experience?.length > 0 && (
        <section><h4>{L ? "অভিজ্ঞতা" : "Experience"}</h4>
          {c.experience.map((e, i) => (
            <div key={i} className="cvp-item">
              <div className="cvp-ih"><b>{[e.role, e.org].filter(Boolean).join(" — ")}</b><small>{[e.period, e.location].filter(Boolean).join(" · ")}</small></div>
              <ul>{bullets("experience", i, e.bullets)}</ul>
            </div>
          ))}
        </section>
      )}
      {c.projects?.length > 0 && (
        <section><h4>{L ? "প্রজেক্ট" : "Projects"}</h4>
          {c.projects.map((p, i) => (
            <div key={i} className="cvp-item">
              <div className="cvp-ih"><b>{p.name}{p.tech && <em> — {p.tech}</em>}</b>{p.link && <small>{p.link}</small>}</div>
              <ul>{bullets("projects", i, p.bullets)}</ul>
            </div>
          ))}
        </section>
      )}
      {c.education?.length > 0 && (
        <section><h4>{L ? "শিক্ষা" : "Education"}</h4>
          {c.education.map((ed, i) => (
            <div key={i} className="cvp-item"><div className="cvp-ih"><b>{[ed.degree, ed.institution].filter(Boolean).join(" — ")}</b><small>{[ed.period, ed.result].filter(Boolean).join(" · ")}</small></div></div>
          ))}
        </section>
      )}
      {[["certifications", "Certifications", "সার্টিফিকেশন"], ["achievements", "Achievements", "অর্জন"]].map(([k, en, bn]) => c[k]?.length > 0 && (
        <section key={k}><h4>{L ? bn : en}</h4><ul>{c[k].map((x, i) => <li key={i}>{x}</li>)}</ul></section>
      ))}
    </article>
  );
}

function Letter({ c, edit, onEdit, job }) {
  return (
    <article className="cvp letter">
      <h3 className="cvp-name">{c.name || "Your Name"}</h3>
      <div className="cvp-ct">{[c.contact?.email, c.contact?.phone].filter(Boolean).join("  ·  ")}</div>
      <hr />
      <p className="cvp-re"><b>Re: {job.job_title}{job.company ? ` — ${job.company}` : ""}</b></p>
      {edit
        ? <textarea className="cvp-edit letter-edit" rows={18} value={c.cover_letter || ""} onChange={(e) => onEdit({ ...c, cover_letter: e.target.value })} />
        : (c.cover_letter || "").split("\n\n").map((p, i) => <p key={i} className="cvp-par">{p}</p>)}
    </article>
  );
}

/** Drag the handle: left = your original CV, right = the tailored one. */
function BeforeAfter({ before, after, template, L, marks }) {
  const [x, setX] = useState(50);
  const box = useRef(null);
  const drag = (e) => {
    const r = box.current.getBoundingClientRect();
    const px = (e.touches ? e.touches[0].clientX : e.clientX) - r.left;
    setX(Math.max(4, Math.min(96, (px / r.width) * 100)));
  };
  const start = (e) => {
    drag(e);
    const mv = (ev) => drag(ev);
    const up = () => { removeEventListener("pointermove", mv); removeEventListener("pointerup", up); };
    addEventListener("pointermove", mv); addEventListener("pointerup", up);
  };
  return (
    <div className="cx-ba" ref={box} onPointerDown={start} style={{ "--x": `${x}%` }}>
      <div className="cx-ba-after"><Paper c={after} template={template} L={L} marks={marks} /></div>
      <div className="cx-ba-before"><Paper c={before} template={template} L={L} /></div>
      <span className="cx-ba-tag l">{L ? "আগে" : "Before"}</span>
      <span className="cx-ba-tag r">{L ? "পরে" : "After"} ✦</span>
      <button type="button" className="cx-ba-handle" aria-label={L ? "তুলনা" : "Compare"}
        onKeyDown={(e) => { if (e.key === "ArrowLeft") setX((v) => Math.max(4, v - 5)); if (e.key === "ArrowRight") setX((v) => Math.min(96, v + 5)); }}>⟷</button>
    </div>
  );
}

/** A recruiter spends ~6 seconds on a CV. Show where their eyes go, then what they remember. */
const GAZE = [["name", 6, 8], ["headline", 14, 30], ["summary", 24, 55], ["skills", 38, 40], ["experience", 52, 62], ["education", 76, 35]];
function RecruiterScan({ t, L, children }) {
  const [sec, setSec] = useState(6);
  const [run, setRun] = useState(0);
  useEffect(() => {
    setSec(6);
    const id = setInterval(() => setSec((s) => (s > 0 ? s - 1 : 0)), 1000);
    return () => clearInterval(id);
  }, [run]);
  const a = t.analysis || {};
  const c = t.content || {};
  const step = Math.min(GAZE.length - 1, 6 - sec);
  return (
    <div className="cx-scan">
      <div className="cx-scan-paper">
        {children}
        {sec > 0 && (
          <div className="cx-gaze" aria-hidden="true">
            {GAZE.slice(0, step + 1).map(([k, top, left], i) => (
              <span key={k} className={`cx-dot ${i === step ? "now" : ""}`} style={{ top: `${top}%`, left: `${left}%` }}><b>{i + 1}</b></span>
            ))}
          </div>
        )}
        <span className="cx-timer">{sec > 0 ? `${sec}s` : "✓"}</span>
      </div>
      {sec === 0 && (
        <div className="cx-memory">
          <p className="cx-k">{L ? "রিক্রুটার ৬ সেকেন্ডে যা মনে রাখলেন" : "What the recruiter remembers after 6 seconds"}</p>
          <b>{c.name || "—"}</b>
          <span>{c.headline}</span>
          <div className="cx-chips">{(a.matched || []).slice(0, 4).map((k) => <span key={k} className="hit">{k}</span>)}</div>
          <p className="cx-verdict">{(a.score_after || 0) >= 70
            ? (L ? "✅ \"শর্টলিস্ট করি\" — জবের ভাষার সাথে মিলে যাচ্ছে।" : "✅ \"Shortlist\" — it speaks the job's language.")
            : (L ? "🤔 \"হয়তো\" — উপরের দিকে আরো জবের কিওয়ার্ড দাও (সত্যি হলে)।" : "🤔 \"Maybe\" — put more of the job's keywords near the top (only if true).")}</p>
          <button type="button" className="cx-btn ghost" onClick={() => setRun((r) => r + 1)}>↻ {L ? "আবার দেখো" : "Replay"}</button>
        </div>
      )}
    </div>
  );
}

function Bingo({ a, L }) {
  const all = [...(a.matched || []).map((k) => [k, true]), ...(a.missing || []).map((k) => [k, false])].slice(0, 16);
  if (!all.length) return null;
  const hit = (a.matched || []).length;
  return (
    <div className="cx-block">
      <p className="cx-k">{L ? `কিওয়ার্ড বিঙ্গো · ${hit}/${all.length}` : `Keyword bingo · ${hit}/${all.length}`}</p>
      <div className="cx-bingo">
        {all.map(([k, ok], i) => <span key={k} className={ok ? "ok" : ""} style={{ "--i": i }}>{k}{ok && <i>✓</i>}</span>)}
      </div>
    </div>
  );
}

const ST = { met: ["✓", "met"], partial: ["◐", "partial"], missing: ["✗", "missing"] };

/** Requirement-by-requirement: does the CV prove each thing the job asks for? */
function MatchPanel({ r, before, L }) {
  const [open, setOpen] = useState(null);
  if (!r) return null;
  return (
    <div className="cx-block mx">
      <p className="cx-k">{L ? "জব ম্যাচ" : "Job match"}</p>
      <div className="mx-head">
        <b className={r.match >= 70 ? "good" : r.match >= 45 ? "ok" : "low"}>{r.match}%</b>
        {before != null && before !== r.match && <span>{L ? "আগে" : "was"} {before}%</span>}
        <small>{r.counts.met} {L ? "মিলেছে" : "met"} · {r.counts.partial} {L ? "আংশিক" : "partial"} · {r.counts.missing} {L ? "নেই" : "missing"}</small>
      </div>
      <ul className="mx-reqs">
        {r.requirements.map((q, i) => (
          <li key={i} className={q.status} onClick={() => setOpen(open === i ? null : i)}>
            <i aria-label={ST[q.status][1]}>{ST[q.status][0]}</i>
            <span>{q.text}</span>
            {open === i && (
              <small>{q.evidence
                ? <>{L ? "প্রমাণ: " : "Proof: "}{q.evidence}</>
                : q.fix || (q.missing?.length
                  ? (L ? `সিভিতে নেই: ${q.missing.join(", ")} — সত্যি হলে নিচের "গ্যাপ ঠিক করো" থেকে যোগ করো।` : `Not in your CV: ${q.missing.join(", ")} — if you have it, add it in "Fix gaps" below.`)
                  : (L ? "সিভিতে এর প্রমাণ পাওয়া যায়নি।" : "Nothing in the CV shows this yet."))}</small>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Resume agent: asks about each missing skill instead of guessing — only the user's "yes" adds it. */
function GapFixer({ t, setT, L }) {
  const gaps = [...(t.analysis?.report?.gaps?.hard || []), ...(t.analysis?.report?.gaps?.soft || [])];
  const [skip, setSkip] = useState([]);
  const [cur, setCur] = useState(null);
  const [ev, setEv] = useState("");
  const [target, setTarget] = useState("");
  const [master, setMaster] = useState(true);
  const [busy, setBusy] = useState(false);
  const left = gaps.filter((g) => !skip.includes(g));
  if (!left.length) return null;
  const items = [...(t.content.experience || []).map((e, i) => [`exp:${i}`, [e.role, e.org].filter(Boolean).join(" — ")]),
    ...(t.content.projects || []).map((p, i) => [`proj:${i}`, p.name])];
  const add = async () => {
    setBusy(true);
    try {
      const r = await api(`/api/career/tailor/${t.id}/gap/`, { method: "POST", body: { keyword: cur, evidence: ev, target, save_master: master } });
      setT(r); setCur(null); setEv(""); toast(L ? `${cur} যোগ হয়েছে ✓` : `${cur} added ✓`);
    } catch (e) { toast(e.message); } finally { setBusy(false); }
  };
  return (
    <div className="cx-block gx">
      <p className="cx-k">{L ? `গ্যাপ ঠিক করো · ${left.length}` : `Fix gaps · ${left.length}`}</p>
      {cur ? (
        <div className="gx-form">
          <b>{L ? `${cur} — কোথায় ব্যবহার করেছো?` : `Where did you use ${cur}?`}</b>
          <textarea rows={2} maxLength={220} value={ev} onChange={(e) => setEv(e.target.value)}
            placeholder={L ? "তোমার নিজের কথায় এক লাইন (ঐচ্ছিক) — যেমন: থিসিসের ডেটা দিয়ে ড্যাশবোর্ড বানিয়েছি" : "One line in your own words (optional) — e.g. Built a dashboard from my thesis data"} />
          {ev && items.length > 0 && (
            <select value={target} onChange={(e) => setTarget(e.target.value)}>
              <option value="">{L ? "কোন অংশে যোগ হবে?" : "Add the line under…"}</option>
              {items.map(([k, n]) => <option key={k} value={k}>{n}</option>)}
            </select>
          )}
          <label><input type="checkbox" checked={master} onChange={(e) => setMaster(e.target.checked)} /> {L ? "মূল সিভিতেও স্কিলটা রাখো" : "Also add the skill to my master CV"}</label>
          <div className="gx-row">
            <button className="cx-btn ghost" onClick={() => setCur(null)}>{L ? "বাতিল" : "Cancel"}</button>
            <button className="cx-btn" disabled={busy} onClick={add}>{busy ? "…" : L ? "যোগ করো" : "Add to CV"}</button>
          </div>
        </div>
      ) : (
        <ul className="gx-list">
          {left.slice(0, 6).map((g) => (
            <li key={g}>
              <span>{L ? <>তুমি কি <b>{g}</b> জানো/ব্যবহার করেছো?</> : <>Have you used <b>{g}</b>?</>}</span>
              <div>
                <button className="cx-btn sm" onClick={() => { setCur(g); setEv(""); setTarget(""); }}>{L ? "হ্যাঁ" : "Yes"}</button>
                <button className="cx-btn ghost sm" onClick={() => { setSkip([...skip, g]); toast(L ? "ঠিক আছে — সিভিতে দেব না। ইন্টারভিউতে বলো শিখছো।" : "Okay — kept out. If asked, say you're learning it."); }}>{L ? "না" : "No"}</button>
              </div>
            </li>
          ))}
        </ul>
      )}
      <p className="cx-dim small">{L ? "আমরা নিজে থেকে কিছু যোগ করি না — শুধু তুমি 'হ্যাঁ' বললে।" : "We never add a skill on our own — only when you say yes."}</p>
    </div>
  );
}

function SectionPanel({ r, L }) {
  if (!r) return null;
  const fails = r.ats.filter((c) => !c.ok);
  return (
    <div className="cx-block sx">
      <p className="cx-k">{L ? "সেকশন স্কোর" : "Section scores"}</p>
      {r.sections.map((x) => (
        <div key={x.section} className="sx-row">
          <div className="sx-top"><span>{x.section}</span><b>{x.score}</b></div>
          <div className="sx-bar"><i style={{ width: `${x.score}%` }} className={x.score >= 75 ? "good" : x.score >= 50 ? "ok" : "low"} /></div>
          {x.fixes.map((f, i) => <small key={i}>→ {f}</small>)}
        </div>
      ))}
      <p className="cx-k" style={{ marginTop: 14 }}>{L ? `ATS চেক · ${r.ats.length - fails.length}/${r.ats.length}` : `ATS checks · ${r.ats.length - fails.length}/${r.ats.length}`}</p>
      <ul className="sx-ats">
        {r.ats.map((c) => <li key={c.label} className={c.ok ? "ok" : "no"}><i>{c.ok ? "✓" : "!"}</i><span>{c.label}{!c.ok && <small>{c.fix}</small>}</span></li>)}
      </ul>
    </div>
  );
}

/** ✨ on a bullet → 2–3 stronger versions (no invented numbers or tools) → click one to use it. */
function ImproveSheet({ job, at, onPick, onClose, L }) {
  const [d, setD] = useState(null);
  useEffect(() => {
    let live = true;
    api(`/api/career/tailor/${job}/bullet/`, { method: "POST", body: { text: at.text } })
      .then((x) => live && setD(x)).catch((e) => { toast(e.message); onClose(); });
    return () => { live = false; };
  }, [job, at.text]);
  return (
    <div className="imp-back" onClick={onClose}>
      <div className="imp" onClick={(e) => e.stopPropagation()} role="dialog" aria-label={L ? "লাইন উন্নত করো" : "Improve bullet"}>
        <p className="cx-k">✨ {L ? "আরও শক্তিশালী লাইন" : "Stronger versions"}</p>
        <p className="imp-orig">{at.text}</p>
        {!d ? <p className="cx-dim">{L ? "লিখছি…" : "Writing…"}</p> : (
          <>
            {d.options.map((o, i) => <button key={i} type="button" className="imp-opt" onClick={() => onPick(o)}>{o}</button>)}
            {d.tip && <p className="imp-tip">💡 {d.tip}</p>}
            <p className="cx-dim small">{L ? "নতুন কোনো সংখ্যা, টুল বা কোম্পানি যোগ করা হয়নি — শুধু তোমার লাইনটাই ভালো করে লেখা।" : "No new numbers, tools or employers were added — just your line, written better."}</p>
          </>
        )}
        <button type="button" className="cx-btn ghost" onClick={onClose}>{L ? "বন্ধ" : "Close"}</button>
      </div>
    </div>
  );
}

function Result({ t, setT, L }) {
  const [tab, setTab] = useState("cv");
  const [view, setView] = useState("tailored");
  const [glow, setGlow] = useState(true);
  const [edit, setEdit] = useState(false);
  const [draft, setDraft] = useState(t.content);
  const [saving, setSaving] = useState(false);
  const [imp, setImp] = useState(null);
  useEffect(() => { setDraft(t.content); setEdit(false); }, [t.id, t.updated_at]);
  const pickBullet = async (text) => {
    const { key, i, bi } = imp;
    const content = { ...t.content, [key]: t.content[key].map((x, j) => (j === i ? { ...x, bullets: x.bullets.map((b, k) => (k === bi ? text : b)) } : x)) };
    setImp(null);
    try { setT(await api(`/api/career/tailor/${t.id}/`, { method: "PATCH", body: { content } })); toast(L ? "লাইন বদলানো হয়েছে ✓" : "Bullet updated ✓"); }
    catch (e) { toast(e.message); }
  };
  const a = t.analysis || {};
  const save = async () => {
    setSaving(true);
    try { const r = await api(`/api/career/tailor/${t.id}/`, { method: "PATCH", body: { content: draft } }); setT(r); setEdit(false); toast(L ? "সেভ হয়েছে ✓" : "Saved ✓"); }
    catch (e) { toast(e.message); } finally { setSaving(false); }
  };
  const setTemplate = async (tpl) => {
    setT({ ...t, template: tpl });
    try { await api(`/api/career/tailor/${t.id}/`, { method: "PATCH", body: { template: tpl } }); } catch { /* preview already updated */ }
  };
  const file = (doc, fmt) => {
    const nm = (t.content.name || "CV").replace(/\s+/g, "_");
    download(`/api/career/tailor/${t.id}/export/?fmt=${fmt}&doc=${doc}`, `${nm}_${doc === "cover" ? "Cover_Letter" : "CV"}.${fmt}`).catch((e) => toast(e.message));
  };
  return (
    <section className="cx-result" id="result">
      <aside className="cx-insight">
        <div className="cx-score-wrap">
          <ScoreRing value={a.score_after || 0} from={a.score_before || 0} label={L ? "ম্যাচ" : "match"} />
          <div>
            <p className="cx-k">{L ? "ATS ম্যাচ স্কোর" : "ATS match score"}</p>
            <p className="cx-delta">{a.score_before} <span>→</span> <b>{a.score_after}</b></p>
            <p className="cx-dim">{t.job_title}{t.company ? ` · ${t.company}` : ""}</p>
            {t.ai && <span className="cx-ai">✦ Claude</span>}
          </div>
        </div>
        <MatchPanel r={a.report} before={a.match_before} L={L} />
        <GapFixer t={t} setT={setT} L={L} key={t.id} />
        <Bingo a={a} L={L} />
        {a.missing?.length > 0 && <p className="cx-dim small">{L ? "ফাঁকা ঘরগুলো — শুধু সত্যি হলে সিভিতে যোগ করো।" : "Empty squares — add them to your CV only if they're true."}</p>}
        {a.changes?.length > 0 && (
          <div className="cx-block">
            <p className="cx-k">{L ? "কী বদলালাম" : "What changed"}</p>
            <ol className="cx-changes">{a.changes.map((c, i) => <li key={i} style={{ "--i": i }}><b>{c.section}</b><span>{c.what}</span>{c.why && <small>{c.why}</small>}</li>)}</ol>
          </div>
        )}
        <SectionPanel r={a.report} L={L} />
        {[...(a.warnings || []), ...(a.tips || [])].length > 0 && (
          <div className="cx-block cx-notes">{[...(a.warnings || []), ...(a.tips || [])].map((w, i) => <p key={i}>{w}</p>)}</div>
        )}
      </aside>

      <div className="cx-doc">
        <div className="cx-doc-bar">
          <div className="cx-seg small">
            <button className={tab === "cv" ? "on" : ""} onClick={() => setTab("cv")}>{L ? "সিভি" : "CV"}</button>
            <button className={tab === "cover" ? "on" : ""} onClick={() => setTab("cover")}>{L ? "কভার লেটার" : "Cover letter"}</button>
          </div>
          {tab === "cv" && (
            <div className="cx-tpls">{TEMPLATES.map(([k, en, bn]) => (
              <button key={k} className={`cx-tpl ${k} ${t.template === k ? "on" : ""}`} onClick={() => setTemplate(k)} title={L ? bn : en}><i /><span>{L ? bn : en}</span></button>
            ))}</div>
          )}
          <div className="cx-actions">
            {edit
              ? <><button className="cx-btn ghost" onClick={() => { setDraft(t.content); setEdit(false); }}>{L ? "বাতিল" : "Cancel"}</button>
                <button className="cx-btn" onClick={save} disabled={saving}>{saving ? "…" : L ? "সেভ" : "Save"}</button></>
              : <button className="cx-btn ghost" onClick={() => setEdit(true)}>✎ {L ? "এডিট" : "Edit"}</button>}
          </div>
        </div>
        {tab === "cv" && !edit && (
          <div className="cx-views">
            {[["tailored", "✦ Tailored", "✦ টেইলর্ড"], ["compare", "⟷ Before / After", "⟷ আগে / পরে"], ["scan", "👁 Recruiter's 6 seconds", "👁 রিক্রুটারের ৬ সেকেন্ড"]].map(([k, en, bn]) => (
              <button key={k} type="button" className={view === k ? "on" : ""} onClick={() => setView(k)} disabled={k === "compare" && !t.original?.name && !t.original?.experience?.length}>{L ? bn : en}</button>
            ))}
            {view !== "scan" && <label className="cx-glow"><input type="checkbox" checked={glow} onChange={(e) => setGlow(e.target.checked)} /> {L ? "মিল হাইলাইট" : "Highlight matches"}</label>}
          </div>
        )}
        <div className="cx-paper-stage">
          {tab !== "cv"
            ? <Letter c={edit ? draft : t.content} edit={edit} onEdit={setDraft} job={t} />
            : edit || view === "tailored"
              ? <Paper c={edit ? draft : t.content} template={t.template} edit={edit} onEdit={setDraft} L={L} marks={glow ? a.matched : null}
                onImprove={edit ? null : (key, i, bi, text) => setImp({ key, i, bi, text })} />
              : view === "compare"
                ? <BeforeAfter before={t.original || {}} after={t.content} template={t.template} L={L} marks={glow ? a.matched : null} />
                : <RecruiterScan t={t} L={L} key={t.id}><Paper c={t.content} template={t.template} L={L} marks={a.matched} /></RecruiterScan>}
        </div>
        <div className="cx-dl">
          <span className="cx-k">{L ? "ডাউনলোড" : "Download"}</span>
          <button className="cx-btn" onClick={() => file(tab === "cv" ? "resume" : "cover", "pdf")}>PDF</button>
          <button className="cx-btn ghost" onClick={() => file(tab === "cv" ? "resume" : "cover", "docx")}>Word</button>
          <Link className="cx-btn ghost" to={`/coach?${t.job ? `job=${t.job}` : `from=${t.id}`}`}>🎤 {L ? "ইন্টারভিউ প্রস্তুতি" : "Prepare the interview"} →</Link>
        </div>
        {imp && <ImproveSheet job={t.id} at={imp} L={L} onClose={() => setImp(null)} onPick={pickBullet} />}
      </div>
    </section>
  );
}

export default function Studio() {
  const [lang] = useLang();
  const L = lang === "bn" ? 1 : 0;
  const [sp, setSp] = useSearchParams();
  const [resumes, setResumes] = useState(null);
  const [resumeId, setResumeId] = useState(null);
  const [job, setJob] = useState({});
  const [template, setTemplate] = useState("modern");
  const [busy, setBusy] = useState(false);
  const [t, setT] = useState(null);
  const [history, setHistory] = useState([]);
  const resultRef = useRef(null);

  useEffect(() => {
    api("/api/career/resumes/").then((l) => { setResumes(l); if (l[0]) setResumeId(l[0].id); }).catch(() => setResumes([]));
    api("/api/career/tailor/").then(setHistory).catch(() => {});
    const jid = sp.get("job");
    if (jid) jobFromId(jid).then(setJob).catch(() => {});
    const tid = sp.get("t");
    if (tid) api(`/api/career/tailor/${tid}/`).then(setT).catch(() => {});
  }, []);

  const ready = resumeId && jobReady(job);
  const keywords = (job.requirements || "").match(/\b[A-Z][A-Za-z+#.]{1,15}\b/g)?.slice(0, 12) || [];

  const go = async () => {
    if (!ready) { toast(L ? "সিভি আর জবের তথ্য দাও" : "Add your CV and the job first"); return; }
    setBusy(true); setT(null);
    try {
      const [r] = await Promise.all([api("/api/career/tailor/", { method: "POST", body: { ...job, resume_id: resumeId, template } }), new Promise((ok) => setTimeout(ok, 1600))]);
      setT(r);
      setHistory((h) => [{ id: r.id, job_title: r.job_title, company: r.company, score: r.analysis?.score_after, created_at: r.created_at }, ...h]);
      setSp({ t: r.id }, { replace: true });
      setTimeout(() => { resultRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }); confetti(innerWidth * 0.7, 200); }, 120);
    } catch (e) { toast(e.message); }
    finally { setBusy(false); }
  };

  return (
    <div className="cx-page">
      <Aurora />
      <header className="cx-hero">
        <p className="cx-kicker">{L ? "সিভি স্টুডিও" : "CV STUDIO"}</p>
        <h1 className={`cx-title ${L ? "bn" : ""}`}>{L ? <>এক সিভি। <em>প্রতিটা জবের জন্য।</em></> : <>One CV. <em>Every job.</em></>}</h1>
        <ol className="cx-steps">
          <li className={resumeId ? "done" : "on"}><i>1</i>{L ? "সিভি" : "Your CV"}</li>
          <li className={jobReady(job) ? "done" : resumeId ? "on" : ""}><i>2</i>{L ? "জব" : "The job"}</li>
          <li className={t ? "done" : ready ? "on" : ""}><i>3</i>{L ? "টেইলর" : "Tailor"}</li>
        </ol>
      </header>

      <section className="cx-grid">
        <div className="cx-panel" style={{ "--i": 0 }}>
          <h2><span>01</span>{L ? "তোমার সিভি" : "Your CV"}</h2>
          {resumes === null ? <div className="cx-skel" /> : <ResumePicker resumes={resumes} setResumes={setResumes} value={resumeId} onChange={setResumeId} L={L} />}
        </div>
        <div className="cx-panel" style={{ "--i": 1 }}>
          <h2><span>02</span>{L ? "যে জবে আবেদন করবে" : "The job"}</h2>
          <JobPicker value={job} onChange={setJob} L={L} />
        </div>
        <div className="cx-panel cx-go" style={{ "--i": 2 }}>
          <h2><span>03</span>{L ? "ডিজাইন" : "Design"}</h2>
          <div className="cx-tpls big">{TEMPLATES.map(([k, en, bn]) => (
            <button key={k} type="button" className={`cx-tpl ${k} ${template === k ? "on" : ""}`} onClick={() => setTemplate(k)}><i /><span>{L ? bn : en}</span></button>
          ))}</div>
          <Magnetic className={`cx-cta ${ready ? "" : "off"}`} onClick={go} disabled={busy}>
            {busy ? (L ? "সাজাচ্ছি…" : "Tailoring…") : (L ? "সিভি টেইলর করো" : "Tailor my CV")} <b>✦</b>
          </Magnetic>
          <p className="cx-dim small">{L ? "শুধু তোমার সিভির সত্যি তথ্য — কিছু বানানো হয় না।" : "Only facts from your CV — nothing invented."}</p>
        </div>
      </section>

      {busy && (
        <div className="cx-forge" role="status" aria-live="polite">
          <KeywordFlight words={keywords} active />
          <div className="cx-forge-doc"><i /><i /><i /><i /><i /><i /><span className="beam" /></div>
          <p>{L ? "জবের ভাষায় তোমার সিভি সাজাচ্ছি…" : "Re-writing your CV in the job's language…"}</p>
        </div>
      )}

      <div ref={resultRef}>{t && <Result t={t} setT={setT} L={L} />}</div>

      {history.length > 0 && (
        <section className="cx-history">
          <p className="cx-k">{L ? "আগের টেইলর করা সিভি" : "Your tailored CVs"}</p>
          <div className="cx-hist">
            {history.map((h) => (
              <button key={h.id} className={`cx-h ${t?.id === h.id ? "on" : ""}`} onClick={() => api(`/api/career/tailor/${h.id}/`).then((r) => { setT(r); setSp({ t: r.id }, { replace: true }); setTimeout(() => resultRef.current?.scrollIntoView({ behavior: "smooth" }), 60); })}>
                <b>{h.job_title}</b><small>{h.company || "—"}</small>{h.score != null && <em>{h.score}</em>}
              </button>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
