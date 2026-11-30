import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";

/**
 * Dashboard "control room": everything in one place, updating live.
 * Polls /api/jobs/live/ every 15 s (paused while the tab is hidden, refreshed on focus).
 */
const EVERY = 15000;

export function useLive() {
  const [data, setData] = useState(null);
  const [fresh, setFresh] = useState(0);
  const [err, setErr] = useState(false);
  const since = useRef(null);
  useEffect(() => {
    let t, stop = false;
    const tick = async () => {
      clearTimeout(t);
      if (document.hidden) { t = setTimeout(tick, EVERY); return; }
      try {
        const q = since.current ? `?since=${encodeURIComponent(since.current)}` : "";
        const d = await api(`/api/jobs/live/${q}`);
        if (stop) return;
        if (since.current && d.fresh) setFresh((n) => n + d.fresh);
        since.current = d.now;
        setData(d); setErr(false);
      } catch { if (!stop) setErr(true); }
      if (!stop) t = setTimeout(tick, EVERY);
    };
    tick();
    const onVis = () => { if (!document.hidden) tick(); };
    document.addEventListener("visibilitychange", onVis);
    return () => { stop = true; clearTimeout(t); document.removeEventListener("visibilitychange", onVis); };
  }, []);
  return { data, fresh, clearFresh: () => setFresh(0), err };
}

function ago(iso, now) {
  if (!iso) return "—";
  const s = Math.max(0, Math.round((now - new Date(iso).getTime()) / 1000));
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return `${Math.floor(s / 86400)}d ago`;
}
function until(iso, now) {
  if (!iso) return "";
  const s = Math.round((new Date(iso).getTime() - now) / 1000);
  if (s <= 0) return "any moment";
  return s < 3600 ? `in ${Math.ceil(s / 60)}m` : `in ${Math.floor(s / 3600)}h ${Math.ceil((s % 3600) / 60)}m`;
}

/** A number that ticks up/down to its new value and flashes when it changes. */
function Live({ v = 0 }) {
  const [shown, setShown] = useState(v);
  const [flash, setFlash] = useState(false);
  const prev = useRef(v);
  useEffect(() => {
    const from = prev.current, to = v || 0;
    prev.current = to;
    if (from === to) return undefined;
    setFlash(true);
    const t0 = performance.now();
    let raf;
    const step = (t) => {
      const k = Math.min(1, (t - t0) / 700);
      setShown(Math.round(from + (to - from) * (1 - (1 - k) ** 3)));
      if (k < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    const f = setTimeout(() => setFlash(false), 1200);
    return () => { cancelAnimationFrame(raf); clearTimeout(f); };
  }, [v]);
  return <b className={`lh-num ${flash ? "flash" : ""}`}>{shown}</b>;
}

const STATUS_COLORS = { submitted: "#22A06B", sent: "#3B82F6", needs_action: "#F59E0B", done: "#14B8A6", shortlisted: "#8B5CF6",
  interview: "#EC4899", hired: "#16A34A", rejected: "#9CA3AF", failed: "#EF4444", withdrawn: "#CBD5E1" };
const KIND_IC = { job: "💼", internship: "🎓", application: "📨", pitch: "🚀" };
const CH = { partner: "⚡ 1-click", ats: "⚡ 1-click", email: "✉️ Email", portal: "🔗 Portal" };

export default function LiveHub({ track = "job", user }) {
  const { data: d, fresh, clearFresh, err } = useLive();
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(t); }, []);
  const clock = new Date(now).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", second: "2-digit", timeZone: "Asia/Dhaka" });

  const a = d?.applications;
  const counts = a?.counts || {};
  const tot = a?.total || 0;
  const tiles = d ? [
    { k: "jobs", to: "/jobs", ic: "💼", t: "Fresher jobs", v: d.jobs.total - d.jobs.interns, sub: d.jobs.today > d.jobs.interns_today ? `+${d.jobs.today - d.jobs.interns_today} today` : `${d.jobs.companies} companies hiring`, c: "#FFD23F" },
    { k: "intern", to: "/internships", ic: "🪐", t: "Internships", v: d.jobs.interns, sub: d.jobs.interns_today ? `+${d.jobs.interns_today} today` : `${d.jobs.remote} remote roles`, c: "#7DD3FC" },
    { k: "apps", to: tot ? "/applications" : "/jobs", ic: "📨", t: "My applications", v: tot, sub: counts.needs_action ? `${counts.needs_action} need you` : tot ? "all moving" : "apply in 1 tap", c: "#86EFAC" },
    { k: "startup", to: "/startup#builder", ic: "🚀", t: "My startup", v: null, txt: d.pitch ? d.pitch.label : "No pitch yet", sub: d.pitch ? d.pitch.name : "idea → problem → solution", c: "#F0ABFC" },
    { k: "cv", to: "/cv", ic: "📄", t: "CV rejection risk", v: d.cv ? d.cv.risk : null, txt: d.cv ? null : "Not checked", suf: d.cv ? "%" : "", sub: d.cv ? (d.cv.risk < 35 ? "looking strong" : "fix the top issues") : "30-second check", c: d.cv && d.cv.risk >= 35 ? "#FCA5A5" : "#A7F3D0" },
    { k: "net", to: "/network", ic: "🤝", t: "Network", v: d.network?.connections ?? 0, sub: (d.network?.unread || 0) + (d.network?.incoming || 0) ? `${(d.network?.unread || 0) + (d.network?.incoming || 0)} new` : "say hi to seniors", c: "#FDBA74", ping: (d.network?.unread || 0) + (d.network?.incoming || 0) > 0 },
    { k: "site", to: "/portfolio", ic: "🌐", t: "Website views", v: d.site?.published ? d.site.views : null, txt: d.site?.published ? null : "Not live", sub: d.site?.published ? "recruiters are looking" : "publish from your CV", c: "#C4B5FD" },
    { k: "cert", to: "/certificates", ic: "🏅", t: "Certificates", v: d.certificates, sub: "verifiable with QR", c: "#FDE68A" },
  ] : [];
  if (track === "startup") tiles.sort((x, y) => (y.k === "startup") - (x.k === "startup"));
  if (track === "internship") tiles.sort((x, y) => (y.k === "intern") - (x.k === "intern"));

  return (
    <section className="lh" aria-label="Live control room">
      <div className="lh-bar">
        <span className={`lh-live ${err ? "off" : ""}`}><i />{err ? "Reconnecting…" : "LIVE"}</span>
        <span className="lh-clock">{clock} <small>Dhaka</small></span>
        {d?.import && (
          <span className="lh-sync">
            {d.import.running ? <><i className="lh-spin" /> importing jobs now…</> : <>jobs synced {ago(d.import.last_run, now)}{d.import.next_run && <> · next {until(d.import.next_run, now)}</>}</>}
          </span>
        )}
        <span className="lh-hi">{user?.full_name?.split(" ")[0] || "You"}'s control room</span>
      </div>

      {d?.jobs?.newest?.length > 0 && (
        <div className="lh-ticker" aria-hidden="true">
          <div className="lh-track">
            {[...d.jobs.newest, ...d.jobs.newest].map((j, i) => (
              <span key={i}><em style={{ background: j.color }}>{j.company[0]}</em><b>{j.title}</b> · {j.company} <small>{ago(j.posted_at, now)}</small></span>
            ))}
          </div>
        </div>
      )}

      <div className="lh-body">
        <div className="lh-grid">
          {!d && Array.from({ length: 8 }, (_, i) => <div key={i} className="lh-tile sk" />)}
          {tiles.map((t, i) => (
            <Link key={t.k} to={t.to} className={`lh-tile ${t.ping ? "ping" : ""}`} style={{ "--c": t.c, "--i": i }}>
              <span className="lh-ic">{t.ic}</span>
              <span className="lh-t">{t.t}</span>
              {t.v !== null && t.v !== undefined ? <span className="lh-v"><Live v={t.v} />{t.suf}</span> : <span className="lh-v txt">{t.txt}</span>}
              <small>{t.sub}</small>
              {t.k === "apps" && tot > 0 && (
                <span className="lh-stack" title={Object.entries(counts).map(([s, n]) => `${n} ${s.replace("_", " ")}`).join(" · ")}>
                  {Object.entries(counts).map(([s, n]) => <i key={s} style={{ flex: n, background: STATUS_COLORS[s] || "#CBD5E1" }} />)}
                </span>
              )}
            </Link>
          ))}
        </div>

        <aside className="lh-feed">
          <div className="lh-feed-h">
            <b>Live feed</b>
            {fresh > 0 && <button type="button" className="lh-new" onClick={clearFresh}>{fresh} new ✓</button>}
          </div>
          <ul>
            {!d && <li className="sk" />}
            {d?.feed?.length === 0 && <li className="empty">Quiet right now — new jobs appear here the moment they're imported.</li>}
            {d?.feed?.map((e, i) => (
              <li key={`${e.kind}${e.at}${i}`} style={{ "--i": i }} className={i < fresh ? "is-fresh" : ""}>
                <Link to={e.to}>
                  <span className={`lh-k k-${e.kind}`}>{KIND_IC[e.kind] || "•"}</span>
                  <span className="lh-ft">{e.text}<small>{ago(e.at, now)}</small></span>
                </Link>
              </li>
            ))}
          </ul>
          {d?.jobs?.newest?.[0] && (
            <Link to={d.jobs.newest[0].type === "internship" ? "/internships" : "/jobs"} className="lh-latest">
              <span>Newest</span><b>{d.jobs.newest[0].title}</b><small>{d.jobs.newest[0].company} · {CH[d.jobs.newest[0].channel] || ""}</small>
            </Link>
          )}
        </aside>
      </div>
    </section>
  );
}
