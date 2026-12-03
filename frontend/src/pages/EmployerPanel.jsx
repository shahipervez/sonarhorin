import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { useAuth } from "../auth";
import { toast } from "../utils";
import "../styles/console.css";

const TYPES = [["full_time", "Full-time"], ["trainee", "Trainee / MTO"], ["internship", "Internship"], ["part_time", "Part-time"]];
const CHANNELS = [["partner", "1-click on Sonarhorin (applicants come to this panel)"], ["email", "By email to HR"], ["portal", "On our careers page (link)"]];
const MOVES = [["shortlisted", "Shortlist"], ["interview", "Interview"], ["hired", "Hired"], ["rejected", "Not selected"]];
const REVIEW = { approved: ["Live", "ok"], pending: ["Waiting for review", "warn"], rejected: ["Rejected", "bad"] };
const BLANK = { title: "", location: "Dhaka", job_type: "full_time", remote: false, majors: "", experience_max_years: 0, salary_min: "", salary_max: "",
  description: "", requirements: [], apply_channel: "partner", apply_url: "", apply_email: "", deadline: "" };

const fmtDate = (d) => (d ? new Date(d).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }) : "—");

/** Employer control panel: overview, jobs (post / edit / close), applicants pipeline, company page & brand colour. */
export default function EmployerPanel() {
  const { user } = useAuth();
  const [me, setMe] = useState(null);
  const [tab, setTab] = useState("overview");
  const load = () => api("/api/console/employer/me/").then(setMe).catch(() => setMe({ status: "error" }));
  useEffect(() => { load(); }, []);

  if (!me) return <div className="page cs"><div className="cs-wrap"><p className="muted">Loading your panel…</p></div></div>;
  if (user?.role === "admin" && me.status === "none") return (
    <div className="page cs"><div className="cs-wrap"><div className="cs-card"><h1 className="cs-h">Employer panel</h1>
      <p className="muted">You're an admin. Employer panels belong to verified employer accounts — review them in the <Link className="link" to="/admin-panel">admin dashboard</Link>.</p></div></div></div>
  );
  if (me.status !== "approved") return <Pending me={me} />;

  const c = me.company;
  return (
    <div className="page cs" style={{ "--brand": c.color }}>
      <div className="cs-wrap">
        <header className="cs-top">
          <div className="cs-co">
            {c.logo ? <img src={c.logo} alt="" /> : <span className="cs-ini">{c.name.slice(0, 2).toUpperCase()}</span>}
            <div><p className="cs-k">Employer panel</p><h1 className="cs-h">{c.name}{c.verified && <span className="cs-badge ok">✓ Verified</span>}</h1></div>
          </div>
          <Link className="btn btn-out sm" to={`/jobs?company=${c.slug}`} target="_blank">View public jobs ↗</Link>
        </header>
        <nav className="cs-tabs" role="tablist">
          {[["overview", "Overview"], ["jobs", "Jobs"], ["applicants", "Applicants"], ["company", "Company & brand"]].map(([k, l]) => (
            <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{l}</button>
          ))}
        </nav>
        {tab === "overview" && <Overview me={me} go={setTab} />}
        {tab === "jobs" && <Jobs onChange={load} />}
        {tab === "applicants" && <Applicants />}
        {tab === "company" && <Company c={c} onSaved={load} />}
      </div>
    </div>
  );
}

function Pending({ me }) {
  return (
    <div className="page cs"><div className="cs-wrap narrow">
      <div className="cs-card cs-pending">
        <span className="cs-big">{me.status === "rejected" ? "⚠️" : me.status === "none" ? "🏢" : "⏳"}</span>
        {me.status === "none" ? (<>
          <h1 className="cs-h">This isn't an employer account</h1>
          <p className="muted">Create an employer account with your work email to post jobs.</p>
          <Link className="btn btn-ink" to="/register?as=employer">Create employer account →</Link>
        </>) : me.status === "rejected" ? (<>
          <h1 className="cs-h">We couldn't verify {me.company_name}</h1>
          {me.note && <p><b>Reason:</b> {me.note}</p>}
          <p className="muted">Reply to the Sonarhorin team with proof you work there (work email, trade licence or company letter).</p>
        </>) : (<>
          <h1 className="cs-h">We're verifying {me.company_name}</h1>
          <p className="muted">Thanks for signing up{me.designation ? ` as ${me.designation}` : ""}. To protect candidates from fake jobs, our team checks every employer before they can post. This usually takes less than one working day — this page unlocks by itself.</p>
          <ol className="cs-steps"><li className="done">Account created</li><li className="now">Company verification</li><li>Post jobs & receive applicants</li></ol>
        </>)}
      </div>
    </div></div>
  );
}

function Stat({ n, l, tone }) {
  return <div className={`cs-stat ${tone || ""}`}><b>{n ?? 0}</b><span>{l}</span></div>;
}

function Overview({ me, go }) {
  const s = me.stats || {};
  return (
    <div className="cs-grid">
      <div className="cs-stats">
        <Stat n={s.live_jobs} l="Live jobs" />
        <Stat n={s.pending_jobs} l="Waiting for review" tone={s.pending_jobs ? "warn" : ""} />
        <Stat n={s.applicants} l="Applicants" />
        <Stat n={s.new_applicants} l="New this week" tone={s.new_applicants ? "ok" : ""} />
        <Stat n={s.shortlisted} l="Shortlisted+" />
      </div>
      <div className="cs-card">
        <h2 className="cs-h2">Next steps</h2>
        <ul className="cs-todo">
          <li><button className="link" onClick={() => go("jobs")}>Post a job</button> — freshers apply in one click; you see them under Applicants.</li>
          <li><button className="link" onClick={() => go("company")}>Upload your logo and pick your brand colour</button> — shown on every job card.</li>
          <li><button className="link" onClick={() => go("applicants")}>Review applicants</button> — shortlist, invite to interview, mark hired.</li>
        </ul>
      </div>
    </div>
  );
}

function JobEditor({ job, onDone, onCancel }) {
  const [f, setF] = useState(() => ({ ...BLANK, ...job, salary_min: job?.salary_min ?? "", salary_max: job?.salary_max ?? "", deadline: job?.deadline || "",
    requirements: job?.requirements || [] }));
  const [req, setReq] = useState((job?.requirements || []).join("\n"));
  const [err, setErr] = useState({});
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  const save = async (e) => {
    e.preventDefault(); setBusy(true); setErr({});
    const body = { ...f, requirements: req.split("\n").map((x) => x.trim()).filter(Boolean).slice(0, 20),
      salary_min: f.salary_min === "" ? null : Number(f.salary_min), salary_max: f.salary_max === "" ? null : Number(f.salary_max),
      experience_max_years: Number(f.experience_max_years) || 0, deadline: f.deadline || null };
    ["id", "is_active", "review", "review_note", "posted_at", "applicants"].forEach((k) => delete body[k]);
    try {
      await api(job?.id ? `/api/console/employer/jobs/${job.id}/` : "/api/console/employer/jobs/", { method: job?.id ? "PATCH" : "POST", body });
      toast(job?.id ? "Saved ✓" : "Job submitted ✓"); onDone();
    } catch (x) { setErr(x.data || { detail: x.message }); toast(x.message); } finally { setBusy(false); }
  };
  const E = (k) => err?.[k] && <small className="cs-err">{[].concat(err[k]).join(" ")}</small>;
  return (
    <form className="cs-card cs-form" onSubmit={save}>
      <h2 className="cs-h2">{job?.id ? "Edit job" : "Post a new job"}</h2>
      <div className="cs-row"><label>Job title<input required maxLength={160} value={f.title} onChange={set("title")} placeholder="Management Trainee Officer" />{E("title")}</label>
        <label>Location<input value={f.location} onChange={set("location")} />{E("location")}</label></div>
      <div className="cs-row3"><label>Type<select value={f.job_type} onChange={set("job_type")}>{TYPES.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></label>
        <label>Experience (years, 0 = fresher)<input type="number" min="0" max="30" value={f.experience_max_years} onChange={set("experience_max_years")} /></label>
        <label>Deadline<input type="date" value={f.deadline} onChange={set("deadline")} />{E("deadline")}</label></div>
      <div className="cs-row3"><label>Salary from (BDT / month)<input type="number" min="0" value={f.salary_min} onChange={set("salary_min")} placeholder="Leave empty to hide" /></label>
        <label>Salary to<input type="number" min="0" value={f.salary_max} onChange={set("salary_max")} />{E("salary_max")}</label>
        <label>Majors (comma separated)<input value={f.majors} onChange={set("majors")} placeholder="BBA, CSE — empty = any" /></label></div>
      <label className="cs-check"><input type="checkbox" checked={f.remote} onChange={set("remote")} /> Remote friendly</label>
      <label>Job description<textarea required rows={7} value={f.description} onChange={set("description")} placeholder="What the person will do, the team, what you offer." />{E("description")}</label>
      <label>Requirements (one per line)<textarea rows={4} value={req} onChange={(e) => setReq(e.target.value)} placeholder={"BBA or equivalent\nGood communication in English and Bangla"} /></label>
      <label>How should candidates apply?<select value={f.apply_channel} onChange={set("apply_channel")}>{CHANNELS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>{E("apply_channel")}</label>
      {f.apply_channel === "portal" && <label>Link to the job on your careers page<input type="url" value={f.apply_url} onChange={set("apply_url")} placeholder="https://" />{E("apply_url")}</label>}
      {f.apply_channel === "email" && <label>HR email<input type="email" value={f.apply_email} onChange={set("apply_email")} />{E("apply_email")}</label>}
      {err.detail && <p className="err">{err.detail}</p>}
      <div className="cs-actions"><button type="button" className="btn btn-out sm" onClick={onCancel}>Cancel</button>
        <button className="btn btn-ink sm" disabled={busy}>{busy ? "Saving…" : job?.id ? "Save changes" : "Submit job"}</button></div>
      {!job?.id && <p className="small muted">New jobs are checked by the Sonarhorin team before they go live (usually the same day).</p>}
    </form>
  );
}

function Jobs({ onChange }) {
  const [jobs, setJobs] = useState(null);
  const [edit, setEdit] = useState(null); // null | {} (new) | job
  const load = () => api("/api/console/employer/jobs/").then(setJobs).catch(() => setJobs([]));
  useEffect(() => { load(); }, []);
  const done = () => { setEdit(null); load(); onChange(); };
  const toggle = async (j) => {
    try { await api(`/api/console/employer/jobs/${j.id}/`, { method: "PATCH", body: { is_active: !j.is_active } }); load(); onChange(); }
    catch (x) { toast(x.message); }
  };
  const del = async (j) => {
    if (!window.confirm(`Delete “${j.title}”? Its applicants list is deleted too.`)) return;
    try { await api(`/api/console/employer/jobs/${j.id}/`, { method: "DELETE" }); load(); onChange(); } catch (x) { toast(x.message); }
  };
  if (edit) return <JobEditor job={edit.id ? edit : null} onDone={done} onCancel={() => setEdit(null)} />;
  return (
    <div className="cs-card">
      <div className="cs-bar"><h2 className="cs-h2">Your jobs</h2><button className="btn btn-ink sm" onClick={() => setEdit({})}>+ Post a job</button></div>
      {!jobs ? <p className="muted">Loading…</p> : !jobs.length ? <p className="muted">No jobs yet — post your first one.</p> : (
        <div className="cs-table-wrap"><table className="cs-table">
          <thead><tr><th>Job</th><th>Status</th><th>Applicants</th><th>Deadline</th><th /></tr></thead>
          <tbody>{jobs.map((j) => {
            const [label, tone] = j.review === "approved" ? (j.is_active ? ["Live", "ok"] : ["Closed", "muted"]) : REVIEW[j.review];
            return (
              <tr key={j.id}>
                <td><b>{j.title}</b><small>{j.location} · {TYPES.find((t) => t[0] === j.job_type)?.[1]}</small>{j.review_note && <small className="cs-err">Note: {j.review_note}</small>}</td>
                <td><span className={`cs-badge ${tone}`}>{label}</span></td>
                <td>{j.applicants ?? 0}</td>
                <td>{fmtDate(j.deadline)}</td>
                <td className="cs-row-act">
                  <button className="link" onClick={() => setEdit(j)}>Edit</button>
                  {j.review === "approved" && <button className="link" onClick={() => toggle(j)}>{j.is_active ? "Close" : "Reopen"}</button>}
                  <button className="link danger" onClick={() => del(j)}>Delete</button>
                </td>
              </tr>
            );
          })}</tbody>
        </table></div>
      )}
    </div>
  );
}

function Applicants() {
  const [list, setList] = useState(null);
  const [filter, setFilter] = useState("all");
  const [open, setOpen] = useState(null);
  const load = () => api("/api/console/employer/applicants/").then(setList).catch(() => setList([]));
  useEffect(() => { load(); }, []);
  const move = async (a, status) => {
    try { await api(`/api/console/employer/applicants/${a.id}/`, { method: "PATCH", body: { status } }); setList(list.map((x) => (x.id === a.id ? { ...x, status } : x))); }
    catch (x) { toast(x.message); }
  };
  const shown = useMemo(() => (list || []).filter((a) => filter === "all" || a.status === filter || (filter === "new" && ["submitted", "sent"].includes(a.status))), [list, filter]);
  if (!list) return <div className="cs-card"><p className="muted">Loading…</p></div>;
  return (
    <div className="cs-card">
      <div className="cs-bar"><h2 className="cs-h2">Applicants · {list.length}</h2>
        <div className="cs-chips">{[["all", "All"], ["new", "New"], ["shortlisted", "Shortlisted"], ["interview", "Interview"], ["hired", "Hired"], ["rejected", "Not selected"]].map(([k, l]) => (
          <button key={k} className={filter === k ? "on" : ""} onClick={() => setFilter(k)}>{l}</button>))}</div></div>
      {!shown.length ? <p className="muted">No applicants here yet. 1-click applications to your jobs appear in this list.</p> : (
        <ul className="cs-apps">{shown.map((a) => (
          <li key={a.id} className={open === a.id ? "open" : ""}>
            <button className="cs-app-h" onClick={() => setOpen(open === a.id ? null : a.id)}>
              <span className="cs-ini sm">{a.candidate.split(" ").map((w) => w[0]).slice(0, 2).join("")}</span>
              <span><b>{a.candidate}</b><small>{a.job} · {a.major}{a.university ? ` · ${a.university}` : ""}{a.cgpa ? ` · CGPA ${a.cgpa}` : ""}</small></span>
              <span className={`cs-badge ${a.status === "hired" || a.status === "shortlisted" || a.status === "interview" ? "ok" : a.status === "rejected" ? "bad" : ""}`}>{a.status.replace("_", " ")}</span>
            </button>
            {open === a.id && (
              <div className="cs-app-b">
                <p className="small"><a className="link" href={`mailto:${a.email}`}>{a.email}</a>{a.phone ? ` · ${a.phone}` : ""}{a.cv_score != null ? ` · CV score ${a.cv_score}/100` : ""}
                  {a.linkedin && <> · <a className="link" href={a.linkedin} target="_blank" rel="noopener noreferrer">LinkedIn</a></>}{a.github && <> · <a className="link" href={a.github} target="_blank" rel="noopener noreferrer">GitHub</a></>}</p>
                {a.skills && <p className="small muted">Skills: {a.skills}</p>}
                {a.cover_letter && <blockquote className="cs-cover">{a.cover_letter}</blockquote>}
                <div className="cs-actions left">{MOVES.map(([k, l]) => <button key={k} className={`btn sm ${a.status === k ? "btn-ink" : "btn-out"}`} onClick={() => move(a, k)}>{l}</button>)}</div>
              </div>
            )}
          </li>
        ))}</ul>
      )}
    </div>
  );
}

function Company({ c, onSaved }) {
  const [f, setF] = useState({ color: c.color, website: c.website, careers_url: c.careers_url, industry: c.industry, city: c.city, about: c.about, apply_email: c.apply_email });
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const save = async (e) => {
    e.preventDefault(); setBusy(true);
    try { await api("/api/console/employer/company/", { method: "PATCH", body: f }); toast("Company page saved ✓"); onSaved(); }
    catch (x) { toast(x.message); } finally { setBusy(false); }
  };
  const upload = async (file) => {
    if (!file) return;
    const fd = new FormData(); fd.append("file", file);
    try { await api("/api/console/employer/company/logo/", { method: "POST", form: fd }); toast("Logo updated ✓"); onSaved(); }
    catch (x) { toast(x.message); }
  };
  const SW = ["#0A66C2", "#4B2FD6", "#0F766E", "#B91C1C", "#C2410C", "#A16207", "#111827", "#DB2777"];
  return (
    <div className="cs-grid two">
      <form className="cs-card cs-form" onSubmit={save}>
        <h2 className="cs-h2">Company page</h2>
        <label>About the company<textarea rows={5} maxLength={1500} value={f.about} onChange={set("about")} placeholder="What you do, team size, why freshers should join." /></label>
        <div className="cs-row"><label>Industry<input value={f.industry} onChange={set("industry")} /></label><label>City<input value={f.city} onChange={set("city")} /></label></div>
        <div className="cs-row"><label>Website<input type="url" value={f.website} onChange={set("website")} placeholder="https://" /></label>
          <label>Careers page<input type="url" value={f.careers_url} onChange={set("careers_url")} placeholder="https://" /></label></div>
        <label>HR email (for email applications)<input type="email" value={f.apply_email} onChange={set("apply_email")} /></label>
        <label>Brand colour</label>
        <div className="cs-swatches">{SW.map((s) => <button type="button" key={s} className={f.color === s ? "on" : ""} style={{ background: s }} onClick={() => setF({ ...f, color: s })} aria-label={s} />)}
          <input type="color" value={f.color} onChange={set("color")} aria-label="Custom colour" /></div>
        <div className="cs-actions"><button className="btn btn-ink sm" disabled={busy}>{busy ? "Saving…" : "Save company page"}</button></div>
      </form>
      <div className="cs-card">
        <h2 className="cs-h2">Logo</h2>
        <div className="cs-logo">{c.logo ? <img src={c.logo} alt={`${c.name} logo`} /> : <span className="cs-ini lg">{c.name.slice(0, 2).toUpperCase()}</span>}</div>
        <label className="btn btn-out sm cs-upload">Upload your official logo<input type="file" accept="image/png,image/jpeg,image/webp" hidden onChange={(e) => upload(e.target.files[0])} /></label>
        <p className="small muted">PNG, JPG or WebP, up to 1 MB. Use your company's real logo — it's shown on every job card.</p>
        <h2 className="cs-h2" style={{ marginTop: 22 }}>Preview</h2>
        <div className="cs-preview" style={{ "--cc": f.color }}>
          <span className="cs-ini" style={{ background: f.color }}>{c.name.slice(0, 2).toUpperCase()}</span>
          <div><b>Management Trainee Officer</b><small>{c.name} · {f.city || "Dhaka"}</small></div>
          <span className="cs-apply" style={{ background: f.color }}>Apply</span>
        </div>
      </div>
    </div>
  );
}
