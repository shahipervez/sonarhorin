import { useEffect, useState } from "react";
import { api } from "../api";
import "../styles/category-directory.css";

/** Bdjobs-style "discover jobs by category": every category with its real open-job count from our own database,
 *  jobs per division and live headline numbers. Nothing here is copied from other portals — counts come from
 *  /api/jobs/categories/, which counts the jobs we imported from company career pages and permitted feeds. */
export default function CategoryDirectory({ L, kind = "job", active, division, exp = "", onPick, onDivision, onExp }) {
  const [d, setD] = useState(null);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    let live = true;
    const get = () => api(`/api/jobs/categories/?type=${kind}${exp ? `&exp=${exp}` : ""}`).then((x) => live && setD(x)).catch(() => live && setD({ error: true }));
    get();
    const id = setInterval(get, 60 * 1000);
    return () => { live = false; clearInterval(id); };
  }, [kind, exp]);
  if (!d || d.error) return null;
  const cats = [...d.categories].sort((a, b) => b.count - a.count || a.en.localeCompare(b.en));
  const shown = open ? cats : cats.slice(0, 12);
  const n = (x) => x.toLocaleString(L ? "bn-BD" : "en-US");

  return (
    <section className="cd" aria-label={L ? "ক্যাটাগরি অনুযায়ী চাকরি" : "Jobs by category"}>
      <div className="cd-stats">
        <span><b>{n(d.stats.live_jobs)}</b> {L ? "লাইভ জব" : "Live jobs"}</span>
        <span><b>{n(d.stats.companies)}</b> {L ? "কোম্পানি নিয়োগ দিচ্ছে" : "Companies hiring"}</span>
        <span><b>{n(d.stats.new_jobs)}</b> {L ? "নতুন (২৪ ঘণ্টা)" : "New in 24 h"}</span>
        <span className="cd-exp" role="group" aria-label={L ? "অভিজ্ঞতা" : "Experience"}>
          <button type="button" className={!exp ? "on" : ""} onClick={() => onExp("")}>{L ? "সব জব" : "All jobs"}</button>
          <button type="button" className={exp === "fresher" ? "on" : ""} onClick={() => onExp("fresher")}>🎓 {L ? "শুধু ফ্রেশার (০–১ বছর)" : "Fresher only (0–1 yr)"}</button>
        </span>
      </div>

      {d.importing?.total > 0 && (
        <p className="cd-importing">
          ⏳ {L ? `${d.importing.source} থেকে নতুন জব আসছে — ${n(d.importing.done)} / ${n(d.importing.total)} পড়া হয়েছে। সংখ্যাগুলো কয়েক মিনিট পরপর বাড়বে।`
            : `Importing jobs from ${d.importing.source} — ${n(d.importing.done)} of ${n(d.importing.total)} read. The counts grow every few minutes.`}
        </p>
      )}
      <div className="cd-divs" role="group" aria-label={L ? "বিভাগ" : "Division"}>
        {d.divisions.map((v) => (
          <button key={v.name} type="button" className={division === v.name ? "on" : ""} disabled={!v.count && division !== v.name}
            onClick={() => onDivision(division === v.name ? "" : v.name)}>
            {v.name === "Remote" ? "🌍" : "📍"} {v.name === "Remote" && L ? "রিমোট" : v.name} <small>({n(v.count)})</small>
          </button>
        ))}
      </div>

      <h2 className="cd-h">{L ? "ক্যাটাগরি অনুযায়ী চাকরি খুঁজো" : "Discover jobs by category"}</h2>
      <ul className="cd-grid">
        {shown.map((c) => (
          <li key={c.id}>
            <button type="button" className={active === c.id ? "on" : ""} disabled={!c.count && active !== c.id}
              onClick={() => onPick(active === c.id ? null : c)}>
              <span className="cd-ic" aria-hidden="true">{c.icon}</span>
              <span className="cd-name">{L ? c.bn : c.en}</span>
              <span className="cd-n">({n(c.count)})</span>
            </button>
          </li>
        ))}
      </ul>
      {cats.length > 12 && (
        <button type="button" className="cd-more" onClick={() => setOpen(!open)}>
          {open ? (L ? "কম দেখাও ▲" : "Show less ▲") : (L ? `সব ${n(cats.length)}টি ক্যাটাগরি ▼` : `All ${cats.length} categories ▼`)}
        </button>
      )}
      <p className="cd-note">
        {L ? "সংখ্যাগুলো আমাদের কাছে থাকা আসল, খোলা চাকরি — LinkedIn, NextJobz ও কোম্পানির নিজস্ব ক্যারিয়ার পেজ থেকে প্রতি ঘণ্টায় নিজে থেকে আসে (প্রতিটা কার্ডে সোর্স লেখা থাকে)। শুধু সেই চাকরিগুলোই দেখাই যেগুলোতে সোনারহরিণ থেকেই আবেদন করা যায় — অন্য সাইটে যেতে হয় না। ০ মানে এখন এই ক্যাটাগরিতে কিছু নেই।"
          : "Counts are real open jobs — pulled in automatically every hour from LinkedIn, NextJobz and companies' own career pages (each card names its source). We only list jobs you can apply to from Sonarhorin — no jumping to another job site. 0 means none right now."}
      </p>
    </section>
  );
}
