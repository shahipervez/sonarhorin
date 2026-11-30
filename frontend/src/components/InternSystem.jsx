import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { Planet } from "./InternPlanets";

/**
 * Internships hero — left: a simple list of the 5 kinds,
 * right: a side-view line-up of 5 planets (sun at the edge, real relative sizes).
 * Tap a planet → it flies forward spinning fast, then its live openings appear.
 */
const SYS = [
  { id: "unpaid", planet: ["Venus", "শুক্র"], size: 46, label: "up", one: ["The morning star — your first light.", "শুকতারা — তোমার প্রথম আলো।"] },
  { id: "paid", planet: ["Earth", "পৃথিবী"], size: 50, label: "down", one: ["Home — where you earn a living.", "ঘর — যেখানে রোজগার হয়।"] },
  { id: "corporate", planet: ["Saturn", "শনি"], size: 112, label: "up", one: ["The ringed giant — big & structured.", "বলয়ওয়ালা দানব — বড় ও গোছানো।"] },
  { id: "remote", planet: ["Uranus", "ইউরেনাস"], size: 80, label: "down", one: ["Spins its own way — work from anywhere.", "নিজের মতো ঘোরে — যেকোনো জায়গা থেকে কাজ।"] },
  { id: "versity", planet: ["Neptune", "নেপচুন"], size: 78, label: "up", one: ["The last planet — your final semester.", "শেষ গ্রহ — শেষ সেমিস্টার।"] },
];
const BY = Object.fromEntries(SYS.map((p) => [p.id, p]));

/** Left side: "mission control" — a dial with the 5 planets on an orbit. Hover to preview, tap to launch. */
function MissionDial({ L, cats, sel, counts, n2, onPick }) {
  const [hov, setHov] = useState(null);
  const live = SYS.filter((s) => cats[s.id]);
  const cur = hov || sel || live[0]?.id;
  const i = Math.max(0, live.findIndex((s) => s.id === cur));
  const step = 360 / Math.max(live.length, 1);
  const angle = -90 + i * step;
  const c = cats[cur];
  const total = live.reduce((t, s) => t + (counts[s.id] || 0), 0);
  const R = 104;
  return (
    <div className="isx-dial" onMouseLeave={() => setHov(null)}>
      <div className="isx-dial-top">
        <span className="isx-guide-k">{L ? "মিশন কন্ট্রোল" : "Mission control"}</span>
        <span className="isx-dial-live"><i />{n2(total, L)} {L ? "টা খোলা" : "open now"}</span>
      </div>
      <h3 className={L ? "bn" : ""}>{L ? "কোন গ্রহে যাবে?" : "Pick your planet"}</h3>

      <div className="isx-orbit" style={{ "--a": `${angle}deg`, "--c": c?.c || "#FFD23F" }}>
        <svg className="isx-orbit-ring" viewBox="0 0 260 260" aria-hidden="true">
          <circle cx="130" cy="130" r={R} fill="none" stroke="rgba(255,255,255,.16)" strokeWidth="1.5" strokeDasharray="3 7" />
          <circle cx="130" cy="130" r="64" fill="none" stroke="rgba(255,255,255,.08)" strokeWidth="1" />
          {Array.from({ length: 36 }, (_, k) => {
            const t = (k * 10 * Math.PI) / 180;
            return <line key={k} x1={130 + Math.cos(t) * 122} y1={130 + Math.sin(t) * 122} x2={130 + Math.cos(t) * (k % 3 ? 126 : 129)} y2={130 + Math.sin(t) * (k % 3 ? 126 : 129)} stroke="rgba(255,255,255,.25)" strokeWidth="1.2" />;
          })}
        </svg>
        <div className="isx-needle" />
        {live.map((s, k) => {
          const t = ((-90 + k * step) * Math.PI) / 180;
          return (
            <button key={s.id} type="button" className={`isx-orb ${cur === s.id ? "on" : ""}`}
              style={{ left: `${50 + (Math.cos(t) * R / 260) * 100}%`, top: `${50 + (Math.sin(t) * R / 260) * 100}%`, "--c": cats[s.id].c }}
              onMouseEnter={() => setHov(s.id)} onFocus={() => setHov(s.id)} onClick={() => onPick(s.id)}
              aria-label={`${cats[s.id].name[L]} — ${counts[s.id] || 0}`}>
              <Planet id={s.id} size={s.id === "corporate" ? 34 : 30} />
              <em>{n2(counts[s.id] || 0, L)}</em>
            </button>
          );
        })}
        <button type="button" className="isx-core" onClick={() => cur && onPick(cur)} key={cur}>
          <small>{L ? SYS[SYS.findIndex((x) => x.id === cur)]?.planet[1] : SYS[SYS.findIndex((x) => x.id === cur)]?.planet[0]}</small>
          <b className={L ? "bn" : ""}>{c?.name[L]}</b>
          <span>{n2(counts[cur] || 0, L)} {L ? "খোলা" : "open"}</span>
        </button>
      </div>

      <div className="isx-ticket" key={`t${cur}`} style={{ "--c": c?.c || "#FFD23F" }}>
        <div>
          <span className="isx-ticket-k">{L ? "বোর্ডিং পাস" : "Boarding pass"} · {String(i + 1).padStart(2, "0")}</span>
          <p className={L ? "bn" : ""}>{BY[cur]?.one[L]}</p>
        </div>
        <button type="button" onClick={() => cur && onPick(cur)}>{L ? "লঞ্চ" : "Launch"} <span aria-hidden="true">🚀</span></button>
      </div>
    </div>
  );
}

function Focus({ L, id, cat, cats, from, list, count, daysLeft, n2, onBack, onSwitch, onSeeAll, onOpenJob }) {
  const ref = useRef(null);
  const p = BY[id];
  // switch planets without going back: arrows, keyboard ← →, or the strip on top
  const go = (d) => {
    const i = SYS.findIndex((s) => s.id === id);
    const next = SYS[(i + d + SYS.length) % SYS.length].id;
    const r = ref.current?.getBoundingClientRect();
    onSwitch(next, r ? { left: r.left + d * 220, top: r.top, width: r.width * 0.4, height: r.height * 0.4 } : null);
  };
  useEffect(() => {
    const k = (e) => { if (e.key === "ArrowRight") go(1); if (e.key === "ArrowLeft") go(-1); };
    addEventListener("keydown", k);
    return () => removeEventListener("keydown", k);
  });
  // fly in from where the planet was in the line-up
  useLayoutEffect(() => {
    const el = ref.current; if (!el || !from) return;
    const to = el.getBoundingClientRect();
    const dx = from.left + from.width / 2 - (to.left + to.width / 2);
    const dy = from.top + from.height / 2 - (to.top + to.height / 2);
    const s = from.width / to.width;
    el.animate([
      { transform: `translate(${dx}px, ${dy}px) scale(${s})`, filter: "blur(0px)" },
      { transform: `translate(${dx * 0.45}px, ${dy * 0.45 - 60}px) scale(${(s + 1) / 2})`, filter: "blur(1.4px)", offset: 0.55 },
      { transform: "none", filter: "blur(0px)" },
    ], { duration: 1000, easing: "cubic-bezier(.65,0,.25,1)" });
  }, [id, from]);

  return (
    <div className="isx-focus" style={{ "--c": cat.c }}>
      <div className="isx-mini">
        <button type="button" className="isx-back" onClick={onBack} title={L ? "সব গ্রহ দেখো" : "View all planets"}>
          ← {L ? "সব গ্রহ" : "All planets"}
        </button>
        <div className="isx-switch" role="tablist" aria-label={L ? "গ্রহ বদলাও" : "Switch planet"}>
          {SYS.map((s) => {
            const isCur = s.id === id;
            const c = cats[s.id];
            return (
              <button
                key={s.id}
                type="button"
                role="tab"
                aria-selected={isCur}
                className={`isx-mini-p ${isCur ? "on" : ""}`}
                style={{ "--c": c?.c }}
                title={`${c?.name?.[L] || s.id}`}
                onClick={(e) => {
                  if (isCur) {
                    onBack();
                  } else {
                    onSwitch(s.id, e.currentTarget.querySelector(".pl")?.getBoundingClientRect());
                  }
                }}
              >
                <Planet id={s.id} size={s.id === "corporate" ? 34 : 26} />
                <small className={L ? "bn" : ""}>{c?.icon} {c?.name?.[L]}</small>
              </button>
            );
          })}
        </div>
      </div>
      <div className="isx-focus-main">
        <div className="isx-stage">
          <button type="button" className="isx-arrow" onClick={() => go(-1)} aria-label={L ? "আগের গ্রহ" : "Previous planet"}>‹</button>
          <div
            className="isx-big isx-big-clickable"
            ref={ref}
            key={id}
            onClick={onBack}
            title={L ? "সব গ্রহ দেখতে ক্লিক করো" : "Click to view all planets"}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => e.key === "Enter" && onBack()}
          >
            <Planet id={id} size={190} spin={false} />
            <span className="isx-warp" />
            <span className="isx-planet-hint">{L ? "সব গ্রহ দেখতে ট্যাপ করো ✕" : "Tap to close ✕"}</span>
          </div>
          <button type="button" className="isx-arrow" onClick={() => go(1)} aria-label={L ? "পরের গ্রহ" : "Next planet"}>›</button>
        </div>
        <div className="isx-focus-txt">
          <small>{p.planet[L]}</small>
          <h2 className={L ? "bn" : ""}>{cat.icon} {cat.name[L]}</h2>
          <p className={L ? "bn" : ""}>{p.one[L]}</p>
        </div>
      </div>
      <div className="isx-open" key={`o${id}`}>
        <div className="isx-open-head"><b>{L ? "এখন খোলা" : "Open now"}</b><span>{n2(count, L)}</span></div>
        {list.map((j, k) => {
          const dl = daysLeft(j.deadline);
          return (
            <button key={j.id} type="button" className="isx-job" style={{ "--k": k }} onClick={() => onOpenJob(j)}>
              <span className="isx-logo" style={{ background: j.company?.color || cat.c }}>{(j.company?.name || "?").charAt(0)}</span>
              <span className="isx-job-t"><b>{j.title}</b><small>{j.company?.name}</small></span>
              <span className="isx-job-m">
                <em>{j.salary_min ? `৳${Math.round(j.salary_min / 1000)}k` : "—"}</em>
                {dl != null && <small className={dl <= 5 ? "hot" : ""}>{n2(dl, L)}{L ? " দিন" : "d"}</small>}
              </span>
            </button>
          );
        })}
        {!list.length && <p className="isx-none">{L ? "এখন নেই — প্রতি সপ্তাহে নতুন আসে।" : "None right now — new ones land weekly."}</p>}
        {count > list.length && <button type="button" className="isx-all" onClick={onSeeAll}>{L ? `সব ${n2(count, L)}টি দেখো ↓` : `See all ${count} ↓`}</button>}
      </div>
    </div>
  );
}

export default function InternSystem({ cats, sel, counts, onSelect, L, top, onSeeAll, onOpenJob, daysLeft, n2 }) {
  const [from, setFrom] = useState(null);
  const byCat = Object.fromEntries(cats.map((c) => [c.id, c]));

  const pick = (id, rect) => {
    if (!byCat[id]) return;
    if (id === sel) {
      setFrom(null);
      onSelect("");
      return;
    }
    setFrom(rect || document.querySelector(`.isx-row [data-p="${id}"] .pl`)?.getBoundingClientRect() || null);
    onSelect(id);
  };

  useEffect(() => {
    if (!sel) return;
    const esc = (e) => e.key === "Escape" && onSelect("");
    addEventListener("keydown", esc);
    return () => removeEventListener("keydown", esc);
  }, [sel, onSelect]);

  return (
    <div className={`isx ${sel ? "has-sel" : ""}`}>
      <MissionDial L={L} cats={byCat} sel={sel} counts={counts} n2={n2} onPick={(id) => pick(id)} />

      <div className="isx-space">
        {!sel || !byCat[sel] ? (
          <>
            <span className="isx-sun" aria-hidden="true" />
            <div className="isx-row">
              {SYS.map((s) => {
                const c = byCat[s.id]; if (!c) return null;
                return (
                  <button key={s.id} type="button" data-p={s.id} className={`isx-p ${s.label}`} style={{ "--c": c.c }}
                    onClick={(e) => pick(s.id, e.currentTarget.querySelector(".pl")?.getBoundingClientRect())}>
                    <span className="isx-tag">
                      <span className="isx-lab">
                        <b className={L ? "bn" : ""}>{c.name[L]}</b>
                        <small>({n2(counts[s.id] || 0, L)} {L ? "টি খোলা" : "open"})</small>
                      </span>
                      <span className="isx-line" />
                    </span>
                    <span className="isx-orb">
                      <Planet id={s.id} size={s.size} />
                    </span>
                  </button>
                );
              })}
            </div>
            <p className="isx-hint">{L ? "একটা গ্রহে চাপ দাও" : "Tap a planet"}</p>
          </>
        ) : (
          <Focus L={L} id={sel} cat={byCat[sel]} cats={byCat} from={from} list={top(sel)} count={counts[sel] || 0} daysLeft={daysLeft} n2={n2}
            onBack={() => { setFrom(null); onSelect(""); }} onSwitch={(id, r) => pick(id, r)} onSeeAll={onSeeAll} onOpenJob={onOpenJob} />
        )}
      </div>
    </div>
  );
}
