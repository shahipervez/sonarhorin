import { useEffect, useState } from "react";
import { api } from "../api";
import { useSite } from "../site";
import { THEME_PRESETS, THEME_TOKENS, applyTheme } from "../theme";
import { toast } from "../utils";
import "../styles/console.css";

const fmt = (n) => (n ?? 0).toLocaleString("en-US");
const fmtDate = (d) => (d ? new Date(d).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }) : "—");

/** Admin dashboard (staff only — the server refuses everyone else on every call). */
export default function AdminPanel() {
  const [tab, setTab] = useState("overview");
  const [stats, setStats] = useState(null);
  const loadStats = () => api("/api/console/admin/stats/").then(setStats).catch((x) => toast(x.message));
  useEffect(() => { loadStats(); }, []);
  const badge = (n) => (n ? <i className="cs-dot">{n}</i> : null);
  return (
    <div className="page cs">
      <div className="cs-wrap">
        <header className="cs-top">
          <div><p className="cs-k">Sonarhorin</p><h1 className="cs-h">Admin dashboard</h1></div>
          <a className="btn btn-out sm" href={import.meta.env.VITE_DJANGO_ADMIN_URL || "https://sonarhorin-backend.fly.dev/admin/"} target="_blank" rel="noopener noreferrer">Advanced (Django admin) ↗</a>
        </header>
        <nav className="cs-tabs" role="tablist">
          {[["overview", "Overview"], ["review", "Review queue"], ["users", "Users"], ["settings", "Site settings"], ["imports", "Job imports"]].map(([k, l]) => (
            <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>
              {l}{k === "review" && badge((stats?.pending_employers || 0) + (stats?.jobs?.pending_review || 0))}
            </button>
          ))}
        </nav>
        {tab === "overview" && <Overview s={stats} />}
        {tab === "review" && <Review onChange={loadStats} />}
        {tab === "users" && <Users />}
        {tab === "settings" && <Settings />}
        {tab === "imports" && <Imports s={stats} reload={loadStats} />}
      </div>
    </div>
  );
}

function Bars({ data, k, label }) {
  const max = Math.max(1, ...data.map((d) => d[k]));
  return (
    <div className="cs-bars" role="img" aria-label={`${label}, last 14 days`}>
      {data.map((d) => (
        <span key={d.day} title={`${d.day}: ${d[k]}`}><i style={{ height: `${(d[k] / max) * 100}%` }} /><em>{d.day.slice(8)}</em></span>
      ))}
    </div>
  );
}

function Overview({ s }) {
  if (!s) return <div className="cs-card"><p className="muted">Loading…</p></div>;
  return (
    <div className="cs-grid">
      <div className="cs-stats">
        <div className="cs-stat"><b>{fmt(s.users.total)}</b><span>Users</span><small>+{fmt(s.users.new_7d)} this week</small></div>
        <div className="cs-stat"><b>{fmt(s.users.seekers)}</b><span>Job seekers</span><small>{fmt(s.users.active_7d)} active this week</small></div>
        <div className="cs-stat"><b>{fmt(s.users.employers)}</b><span>Employers</span><small>{fmt(s.verified_companies)} verified companies</small></div>
        <div className="cs-stat"><b>{fmt(s.jobs.live)}</b><span>Live jobs</span><small>+{fmt(s.jobs.new_7d)} this week</small></div>
        <div className="cs-stat"><b>{fmt(s.applications.total)}</b><span>Applications</span><small>+{fmt(s.applications.new_7d)} this week</small></div>
        <div className="cs-stat"><b>{fmt(s.portfolios)}</b><span>Live portfolios</span></div>
      </div>
      <div className="cs-grid two">
        <div className="cs-card"><h2 className="cs-h2">Sign-ups · 14 days</h2><Bars data={s.daily} k="signups" label="Sign-ups" /></div>
        <div className="cs-card"><h2 className="cs-h2">Applications · 14 days</h2><Bars data={s.daily} k="applications" label="Applications" /></div>
      </div>
      <div className="cs-card">
        <h2 className="cs-h2">Live jobs by source</h2>
        <ul className="cs-src">{Object.entries(s.jobs.by_source).sort((a, b) => b[1] - a[1]).map(([k, v]) => (
          <li key={k}><span>{k}</span><i style={{ width: `${(v / Math.max(1, s.jobs.live)) * 100}%` }} /><b>{fmt(v)}</b></li>
        ))}</ul>
      </div>
    </div>
  );
}

function Review({ onChange }) {
  const [emps, setEmps] = useState(null);
  const [jobs, setJobs] = useState(null);
  const load = () => {
    api("/api/console/admin/employers/").then(setEmps).catch(() => setEmps([]));
    api("/api/console/admin/jobs/").then(setJobs).catch(() => setJobs([]));
  };
  useEffect(() => { load(); }, []);
  const act = async (url, body, msg) => {
    try { await api(url, { method: "POST", body }); toast(msg); load(); onChange(); } catch (x) { toast(x.message); }
  };
  const reject = (url) => { const note = window.prompt("Reason (shown to the employer):"); if (note !== null) act(url, { note }, "Rejected"); };
  return (
    <div className="cs-grid">
      <div className="cs-card">
        <h2 className="cs-h2">Employers waiting for verification · {emps?.length ?? "…"}</h2>
        {emps && !emps.length && <p className="muted">Nothing to verify. 🎉</p>}
        <ul className="cs-queue">{(emps || []).map((p) => (
          <li key={p.id}>
            <div><b>{p.company_name}</b><small>{p.user}{p.designation ? ` · ${p.designation}` : ""} · <a className="link" href={`mailto:${p.email}`}>{p.email}</a> · {p.phone}</small>
              <small>{p.website ? <a className="link" href={p.website} target="_blank" rel="noopener noreferrer">{p.website}</a> : "No website given"} · signed up {fmtDate(p.created_at)}</small>
              {p.existing_company && <small className="cs-note">Matches existing company “{p.existing_company}” — approving links this account to it. Check the email domain matches the company.</small>}</div>
            <div className="cs-actions"><button className="btn btn-out sm" onClick={() => reject(`/api/console/admin/employers/${p.id}/reject/`)}>Reject</button>
              <button className="btn btn-ink sm" onClick={() => act(`/api/console/admin/employers/${p.id}/approve/`, {}, `${p.company_name} verified ✓`)}>Verify</button></div>
          </li>
        ))}</ul>
      </div>
      <div className="cs-card">
        <h2 className="cs-h2">Jobs waiting for review · {jobs?.length ?? "…"}</h2>
        {jobs && !jobs.length && <p className="muted">No jobs to review.</p>}
        <ul className="cs-queue">{(jobs || []).map((j) => (
          <li key={j.id}>
            <details><summary><b>{j.title}</b> <small>{j.company} · {j.location} · posted by {j.posted_by}</small></summary>
              <p className="small" style={{ whiteSpace: "pre-wrap" }}>{j.description}</p>
              {j.requirements?.length > 0 && <ul className="small">{j.requirements.map((r) => <li key={r}>{r}</li>)}</ul>}
              <p className="small muted">Apply: {j.apply_channel}{j.apply_url ? ` · ${j.apply_url}` : ""}{j.apply_email ? ` · ${j.apply_email}` : ""}{j.salary_min ? ` · ৳${j.salary_min}–${j.salary_max || ""}` : ""}</p></details>
            <div className="cs-actions"><button className="btn btn-out sm" onClick={() => reject(`/api/console/admin/jobs/${j.id}/reject/`)}>Reject</button>
              <button className="btn btn-ink sm" onClick={() => act(`/api/console/admin/jobs/${j.id}/approve/`, {}, "Job is live ✓")}>Approve</button></div>
          </li>
        ))}</ul>
      </div>
    </div>
  );
}

function Users() {
  const [q, setQ] = useState("");
  const [role, setRole] = useState("");
  const [page, setPage] = useState(1);
  const [d, setD] = useState(null);
  useEffect(() => {
    const id = setTimeout(() => api(`/api/console/admin/users/?q=${encodeURIComponent(q)}&role=${role}&page=${page}`).then(setD).catch((x) => toast(x.message)), 250);
    return () => clearTimeout(id);
  }, [q, role, page]);
  const block = async (u) => {
    if (u.is_active && !window.confirm(`Block ${u.name}? They won't be able to sign in.`)) return;
    try { const r = await api(`/api/console/admin/users/${u.id}/`, { method: "PATCH", body: { is_active: !u.is_active } }); setD({ ...d, results: d.results.map((x) => (x.id === u.id ? r : x)) }); }
    catch (x) { toast(x.message); }
  };
  const resetLink = async (u) => {
    try {
      const { link } = await api(`/api/console/admin/users/${u.id}/reset-link/`, { method: "POST", body: {} });
      try { await navigator.clipboard.writeText(link); toast(`Reset link for ${u.name} copied — send it by SMS / WhatsApp. It works once, for 24 h.`); }
      catch { window.prompt(`Reset link for ${u.name} (works once, 24 h):`, link); }
    } catch (x) { toast(x.message); }
  };
  return (
    <div className="cs-card">
      <div className="cs-bar"><h2 className="cs-h2">Users · {fmt(d?.total)}</h2>
        <div className="cs-filters"><input placeholder="Search name, email, phone" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
          <select value={role} onChange={(e) => { setRole(e.target.value); setPage(1); }}><option value="">All roles</option><option value="seeker">Job seekers</option><option value="employer">Employers</option><option value="admin">Admins</option></select></div></div>
      <div className="cs-table-wrap"><table className="cs-table">
        <thead><tr><th>Name</th><th>Role</th><th>Joined</th><th>Last sign-in</th><th /></tr></thead>
        <tbody>{(d?.results || []).map((u) => (
          <tr key={u.id} className={u.is_active ? "" : "off"}>
            <td><b>{u.name}</b><small>{u.email.endsWith("@phone.sonarhorin.com") ? u.phone : u.email}{u.company ? ` · ${u.company}` : u.university ? ` · ${u.university}` : ""}</small></td>
            <td><span className={`cs-badge ${u.role === "admin" ? "warn" : u.role === "employer" ? "ok" : ""}`}>{u.role}</span></td>
            <td>{fmtDate(u.joined)}</td><td>{fmtDate(u.last_login)}</td>
            <td className="cs-row-act">{u.role !== "admin" && <button className="link" onClick={() => resetLink(u)} title="Copy a one-time password-reset link">Reset link</button>}{u.role !== "admin" && <button className={`link ${u.is_active ? "danger" : ""}`} onClick={() => block(u)}>{u.is_active ? "Block" : "Unblock"}</button>}</td>
          </tr>
        ))}</tbody>
      </table></div>
      {d && d.total > 50 && <div className="cs-actions"><button className="btn btn-out sm" disabled={page === 1} onClick={() => setPage(page - 1)}>← Prev</button>
        <span className="small muted">Page {page} of {Math.ceil(d.total / 50)}</span><button className="btn btn-out sm" disabled={page * 50 >= d.total} onClick={() => setPage(page + 1)}>Next →</button></div>}
    </div>
  );
}

const THEME_GROUPS = [...new Set(THEME_TOKENS.map((t) => t[0]))];
const THEME_DEFAULTS = Object.fromEntries(THEME_TOKENS.map(([, k, , , , d]) => [k, d]));

function Settings() {
  const { reload } = useSite();
  const [f, setF] = useState(null);
  const [theme, setTheme] = useState({});
  const [open, setOpen] = useState("Brand");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    api("/api/console/admin/settings/").then((r) => { setF(r); setTheme(r.theme || {}); }).catch((x) => toast(x.message));
  }, []);
  useEffect(() => () => reload(), []);  // leaving the tab without saving → back to the saved colours
  if (!f) return <div className="cs-card"><p className="muted">Loading…</p></div>;
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  const pick = (k) => (e) => {
    const v = e.target.value.trim();
    const n = { ...theme, [k]: v };
    setTheme(n);
    if (/^#[0-9a-f]{6}$/i.test(v)) applyTheme(n);
  };
  const preview = (n) => { setTheme(n); applyTheme(n); };
  const bad = Object.entries(theme).filter(([, v]) => v && !/^#[0-9a-f]{6}$/i.test(v)).map(([k]) => k);
  const save = async (e) => {
    e.preventDefault();
    if (bad.length) return toast("Fix the colour codes marked in red (use #RRGGBB).");
    setBusy(true);
    const { primary_color, secondary_color, accent_color, theme: _t, ...rest } = f;  // colours travel in `theme`
    try {
      const r = await api("/api/console/admin/settings/", { method: "PATCH", body: { ...rest, theme } });
      setF(r); setTheme(r.theme || {}); reload(); toast("Settings saved — live for everyone ✓");
    } catch (x) { toast(x.message); } finally { setBusy(false); }
  };
  return (
    <form className="cs-grid two" onSubmit={save}>
      <div className="cs-card cs-form">
        <h2 className="cs-h2">Site colours</h2>
        <p className="small muted">Change any colour — you see it live while picking. <b>Save</b> applies it for every visitor.</p>
        <div className="cs-presets">
          {Object.entries(THEME_PRESETS).map(([name, p]) => (
            <button type="button" key={name} className="cs-preset" onClick={() => preview({ ...THEME_DEFAULTS, ...p })} title={`Use the ${name} colours`}>
              <i style={{ background: p.primary || THEME_DEFAULTS.primary }} /><i style={{ background: p.accent || THEME_DEFAULTS.accent }} /><i style={{ background: p.background || THEME_DEFAULTS.background }} />
              {name}
            </button>
          ))}
        </div>
        {THEME_GROUPS.map((g) => (
          <details key={g} className="cs-theme-group" open={open === g} onToggle={(e) => e.currentTarget.open && setOpen(g)}>
            <summary>{g}</summary>
            {THEME_TOKENS.filter((t) => t[0] === g).map(([, k, , , label, d]) => {
              const v = theme[k] || d;
              const ok = /^#[0-9a-f]{6}$/i.test(v);
              return (
                <label key={k} className={`cs-color${ok ? "" : " bad"}`}>{label}
                  <span>
                    <input type="color" value={ok ? v : d} onChange={pick(k)} aria-label={label} />
                    <input value={v} onChange={pick(k)} maxLength={7} aria-label={`${label} hex`} />
                    {theme[k] && theme[k].toUpperCase() !== d.toUpperCase() && (
                      <button type="button" className="cs-x" title="Back to default" onClick={() => { const n = { ...theme }; delete n[k]; preview(n); }}>↺</button>
                    )}
                  </span>
                </label>
              );
            })}
          </details>
        ))}
        <div className="cs-actions left"><button type="button" className="btn btn-out sm" onClick={() => preview({})}>Reset all colours to default</button></div>
      </div>
      <div className="cs-card cs-form">
        <h2 className="cs-h2">Announcement bar</h2>
        <label>Message (empty = hidden)<input maxLength={200} value={f.announcement} onChange={set("announcement")} placeholder="Job fair at IUBAT this Friday — 40 companies hiring" /></label>
        <label>Link (optional)<input type="url" value={f.announcement_link} onChange={set("announcement_link")} placeholder="https://" /></label>
        <h2 className="cs-h2" style={{ marginTop: 16 }}>Employers</h2>
        <label className="cs-check"><input type="checkbox" checked={f.allow_employer_signup} onChange={set("allow_employer_signup")} /> Allow new employer sign-ups</label>
        <label className="cs-check"><input type="checkbox" checked={f.review_employer_jobs} onChange={set("review_employer_jobs")} /> Review every new employer job before it goes live (recommended)</label>
        <h2 className="cs-h2" style={{ marginTop: 16 }}>Interview Coach timing</h2>
        <div className="cs-num-grid">
          {[["coach_mcq_seconds", "Rapid-fire seconds / question", 2, 60], ["coach_mcq_count", "Rapid-fire questions", 0, 20],
            ["coach_think_seconds", "Seconds to start answering", 2, 60], ["coach_answer_seconds", "Seconds to answer", 15, 300],
            ["coach_open_count", "Interview questions", 0, 8]].map(([k, l, min, max]) => (
            <label key={k}>{l}<input type="number" min={min} max={max} value={f[k] ?? ""} onChange={set(k)} /></label>
          ))}
        </div>
        <div className="cs-preview">
          <b>Preview</b>
          <button type="button" className="btn btn-ink sm">Apply now</button>
          <span className="chip">Fresher</span>
          <a href="#preview" onClick={(e) => e.preventDefault()}>A link</a>
        </div>
        <div className="cs-actions"><button className="btn btn-ink sm" disabled={busy}>{busy ? "Saving…" : "Save settings"}</button></div>
      </div>
    </form>
  );
}

function Imports({ s, reload }) {
  const [busy, setBusy] = useState(false);
  const im = s?.imports;
  const run = async () => {
    setBusy(true);
    try { const r = await api("/api/console/admin/import/", { method: "POST", body: {} }); toast(`Import finished: ${r?.created ?? 0} new, ${r?.updated ?? 0} updated`); reload(); }
    catch (x) { toast(x.message); } finally { setBusy(false); }
  };
  return (
    <div className="cs-card">
      <div className="cs-bar"><h2 className="cs-h2">Automatic job imports</h2><button className="btn btn-ink sm" disabled={busy} onClick={run}>{busy ? "Running…" : "Run LinkedIn import now"}</button></div>
      {!im ? <p className="muted">Loading…</p> : (<>
        <div className="cs-stats">
          <div className="cs-stat"><b>{im.is_running ? "Running" : "Idle"}</b><span>Scheduler</span><small>every {im.interval_minutes} min</small></div>
          <div className="cs-stat"><b>{fmt(im.total_active_jobs)}</b><span>Active jobs</span></div>
          <div className="cs-stat"><b>{fmt(im.total_internships)}</b><span>Internships</span></div>
          <div className="cs-stat"><b>{im.last_run ? new Date(im.last_run).toLocaleTimeString() : "—"}</b><span>Last run</span></div>
        </div>
        {im.progress?.total > 0 && <p className="cd-importing">⏳ Importing {im.progress.source}: {fmt(im.progress.done)} / {fmt(im.progress.total)} pages read · {fmt(im.progress.saved)} jobs saved so far</p>}
        {im.last_stats?.boards?.length > 0 && (
          <div className="cs-table-wrap"><table className="cs-table"><thead><tr><th>Source</th><th>New</th><th>Updated</th><th>Closed</th><th>Error</th></tr></thead>
            <tbody>{im.last_stats.boards.map((b, i) => <tr key={i}><td>{b.feed || b.company || b.board || "—"}</td><td>{b.created ?? 0}</td><td>{b.updated ?? 0}</td><td>{b.closed ?? 0}</td><td><small className={b.error ? "cs-err" : ""}>{b.error || "—"}</small></td></tr>)}</tbody></table></div>
        )}
        <p className="small muted">Sources: company career pages & ATS boards (hourly), NextJobz sitemap (hourly, 1500 pages), Himalayas + Jobicy remote jobs (every 6 h), LinkedIn guest search.</p>
      </>)}
    </div>
  );
}
