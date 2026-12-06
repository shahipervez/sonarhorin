import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import { useAuth } from "../auth";
import { useLang } from "../i18n";
import { toast } from "../utils";
import { ApplyModal, CompanyLogo, getCH } from "./Jobs";
import "../styles/job-detail.css";

const ICON = {
  summary: "✦", responsibilities: "🎯", requirements: "🧰", soft_skills: "💬", qualifications: "🎓", experience: "⏳",
  benefits: "🎁", about: "🏢", apply: "📮", other: "📌",
};
const NAME = {
  responsibilities: ["Responsibilities", "দায়িত্ব"], requirements: ["Skills & requirements", "দক্ষতা ও চাহিদা"],
  soft_skills: ["Soft skills", "সফট স্কিল"], qualifications: ["Qualifications", "যোগ্যতা"], experience: ["Experience", "অভিজ্ঞতা"],
  benefits: ["Benefits", "সুবিধা"], about: ["About the company", "কোম্পানি সম্পর্কে"], apply: ["How to apply", "কীভাবে আবেদন"],
};

function ago(iso, L) {
  const d = Math.max(0, Math.round((Date.now() - new Date(iso)) / 86400000));
  if (d === 0) return L ? "আজ" : "today";
  return L ? `${d} দিন আগে` : `${d} day${d > 1 ? "s" : ""} ago`;
}
function left(deadline) {
  if (!deadline) return null;
  return Math.ceil((new Date(deadline + "T23:59:59") - Date.now()) / 86400000);
}
const money = (a, b) => (a ? `৳${Number(a).toLocaleString("en-IN")}${b && b !== a ? `–${Number(b).toLocaleString("en-IN")}` : ""}` : "");

function Section({ s, L }) {
  const title = s.title || (s.kind === "summary" ? (L ? "এই রোল সম্পর্কে" : "About this role") : "");
  return (
    <section className={`jd-sec k-${s.kind}`}>
      {title && (
        <h2><span className="jd-ico" aria-hidden="true">{ICON[s.kind] || "📌"}</span>{title}</h2>
      )}
      {s.paragraphs.map((p, i) => <p key={i}>{p}</p>)}
      {s.bullets.length > 0 && <ul>{s.bullets.map((b, i) => <li key={i}>{b}</li>)}</ul>}
    </section>
  );
}

export default function JobDetail() {
  const { id } = useParams();
  const [lang] = useLang();
  const L = lang === "bn";
  const CH = getCH(L);
  const { user } = useAuth();
  const nav = useNavigate();
  const [j, setJ] = useState(null);
  const [err, setErr] = useState("");
  const [apply, setApply] = useState(false);

  const load = () => api(`/api/jobs/${id}/`).then(setJ).catch((e) => setErr(e.message));
  useEffect(() => { setJ(null); load(); window.scrollTo(0, 0); }, [id]);
  useEffect(() => { if (j) document.title = `${j.title} — ${j.company.name} · Sonarhorin`; }, [j]);

  if (err) return <main className="jd-page"><div className="jd-wrap"><p className="err">{err}</p><Link to="/jobs">← {L ? "সব জব" : "All jobs"}</Link></div></main>;
  if (!j) return <main className="jd-page"><div className="jd-wrap jd-skel"><i /><i /><i /></div></main>;

  const dl = left(j.deadline);
  const c = CH[j.channel];
  const direct = j.apply?.direct;
  const kinds = new Set(j.sections.map((s) => s.kind));
  const start = () => (user ? setApply(true) : nav(`/login?next=/jobs/${j.id}`));
  const share = async () => {
    const url = location.href;
    try { if (navigator.share) await navigator.share({ title: j.title, url }); else { await navigator.clipboard.writeText(url); toast(L ? "লিংক কপি হয়েছে" : "Link copied"); } } catch { /* cancelled */ }
  };

  return (
    <main className="jd-page">
      <div className="jd-wrap">
        <Link to="/jobs" className="jd-back">← {L ? "সব জব" : "All jobs"}</Link>

        <header className="jd-hero" style={{ "--cc": j.company.color }}>
          <CompanyLogo company={j.company} className="jd-logo" />
          <div className="jd-head">
            <p className="jd-co">
              <Link to={`/jobs?company=${j.company.slug}`}>{j.company.name}</Link>
              {j.company_info?.verified && <span className="jd-ver" title={L ? "যাচাই করা কোম্পানি" : "Verified company"}>✓</span>}
              {j.company.industry && <span className="jd-ind"> · {j.company.industry}</span>}
            </p>
            <h1>{j.title}</h1>
            <div className="jd-chips">
              <span>{j.remote ? "🌍" : "📍"} {j.location}</span>
              <span>🗂 {j.job_type_label}</span>
              <span>{j.experience_stated === false ? (L ? "⏱ অভিজ্ঞতা: পোস্ট দেখো" : "⏱ Experience: see post")
                : !j.experience_max_years ? (L ? "🌱 অভিজ্ঞতা লাগবে না" : "🌱 No experience needed")
                : (L ? `⏱ ${j.experience_max_years}+ বছর` : `⏱ ${j.experience_max_years}+ years`)}</span>
              {j.salary_min ? <span>💸 {money(j.salary_min, j.salary_max)}</span> : null}
              {dl != null && <span className={dl <= 5 ? "hot" : ""}>⏳ {dl < 0 ? (L ? "সময় শেষ" : "Closed") : L ? `${dl} দিন বাকি` : `${dl} days left`}</span>}
              <span className="dim">🕒 {ago(j.posted_at, L)}</span>
              {j.category?.en && <span className="dim">#{L ? j.category.bn : j.category.en}</span>}
            </div>
          </div>
        </header>

        <div className="jd-grid">
          <article className="jd-main">
            {j.sections.length > 0 ? (
              <>
                <nav className="jd-toc" aria-label={L ? "এই পেজে" : "On this page"}>
                  {["responsibilities", "requirements", "soft_skills", "qualifications", "benefits"].filter((k) => kinds.has(k)).map((k) => (
                    <a key={k} href={`#k-${k}`} onClick={(e) => { e.preventDefault(); document.querySelector(`.k-${k}`)?.scrollIntoView({ behavior: "smooth", block: "start" }); }}>
                      {ICON[k]} {NAME[k][L ? 1 : 0]}
                    </a>
                  ))}
                </nav>
                {j.sections.map((s, i) => <Section key={i} s={s} L={L} />)}
              </>
            ) : (
              <section className="jd-sec">
                <h2><span className="jd-ico">✦</span>{L ? "এই রোল সম্পর্কে" : "About this role"}</h2>
                {j.requirements?.length > 0 && (
                  <>
                    <p>{L ? "এই জবে যে স্কিলগুলো চাওয়া হয়েছে:" : "Skills this job asks for:"}</p>
                    <div className="jd-tags">{j.requirements.map((r) => <span key={r}>{r}</span>)}</div>
                  </>
                )}
                <p className="jd-note">
                  {j.source_site
                    ? (L ? `পুরো বিবরণ ${j.source_site}-এ আছে — আমরা অন্য সাইটের লেখা কপি করি না।` : `The full description is on ${j.source_site} — we don't copy other sites' text.`)
                    : (L ? "কোম্পানি এই পোস্টে বিস্তারিত দেয়নি।" : "The company didn't publish more details for this post.")}{" "}
                  {j.source_url && <a href={j.source_url} target="_blank" rel="noopener noreferrer">{L ? "মূল পোস্ট দেখো ↗" : "Read the original post ↗"}</a>}
                </p>
              </section>
            )}
            {j.source_url && j.sections.length > 0 && (
              <p className="jd-src">{L ? "সূত্র: " : "Source: "}<a href={j.source_url} target="_blank" rel="noopener noreferrer">{(() => { try { return new URL(j.source_url).host; } catch { return j.source_url; } })()} ↗</a></p>
            )}
          </article>

          <aside className="jd-side">
            <div className="jd-apply">
              <span className={`jd-ch ${direct ? "ok" : ""}`}>{c?.ic} {direct ? (L ? "সরাসরি আবেদন" : "Direct apply") : c?.t}</span>
              {j.my_status ? (
                <p className="jd-done">✓ {L ? "তুমি আবেদন করেছ" : "You've applied"} · <Link to="/applications">{L ? "ট্র্যাক করো" : "Track it"}</Link></p>
              ) : !j.is_open ? (
                <p className="jd-done closed">{L ? "এই জবের আবেদন বন্ধ" : "Applications are closed"}</p>
              ) : (
                <button className="jd-go" onClick={start}>{direct ? (L ? "এখানেই আবেদন করো" : "Apply on Sonarhorin") : (L ? "আবেদন শুরু করো" : "Start application")} →</button>
              )}
              <p className="jd-how">
                {j.apply?.channel === "email"
                  ? (L ? <>তোমার সিভি আর কভার লেটার আমরা সরাসরি <b>{j.apply.to}</b>-এ পাঠাব। উত্তর আসবে তোমার ইমেইলে।</>
                    : <>We send your CV and cover letter straight to <b>{j.apply.to}</b>. Replies come to your email.</>)
                  : j.apply?.channel === "ats"
                  ? (L ? "সরাসরি কোম্পানির নিজের হায়ারিং সিস্টেমে জমা হবে।" : "Goes straight into the company's own hiring system.")
                  : j.apply?.channel === "partner"
                  ? (L ? "সরাসরি নিয়োগকর্তার সোনারহরিণ ড্যাশবোর্ডে যাবে।" : "Lands in the employer's Sonarhorin dashboard.")
                  : (L ? "এখানে সিভি আর কভার লেটার তৈরি করো, তারপর কোম্পানির নিজের সাইটে ১ মিনিটে জমা দাও — আমরা ট্র্যাক রাখব।"
                    : "Get your CV and cover letter ready here, then submit on the company's own site in a minute — we keep track for you.")}
              </p>
              <div className="jd-prep">
                <Link to={`/studio?job=${j.id}`}>✦ {L ? "এই জবের জন্য সিভি টেইলর" : "Tailor my CV for this job"}</Link>
                <Link to={`/coach?job=${j.id}`}>⏱ {L ? "মক ইন্টারভিউ দাও" : "Practise the interview"}</Link>
                <button type="button" onClick={share}>↗ {L ? "শেয়ার" : "Share"}</button>
              </div>
            </div>

            <div className="jd-company">
              <div className="jd-company-top">
                <CompanyLogo company={j.company} className="jd-logo sm" />
                <div><b>{j.company.name}</b><small>{j.company_info?.industry || j.company.city}</small></div>
              </div>
              {j.company_info?.about && <p>{j.company_info.about}</p>}
              <div className="jd-links">
                <Link to={`/jobs?company=${j.company.slug}`}>{L ? `${j.company_info?.open_jobs || 0}টি খোলা জব` : `${j.company_info?.open_jobs || 0} open job${j.company_info?.open_jobs === 1 ? "" : "s"}`} →</Link>
                {j.company_info?.website && <a href={j.company_info.website} target="_blank" rel="noopener noreferrer">{L ? "ওয়েবসাইট" : "Website"} ↗</a>}
              </div>
            </div>
          </aside>
        </div>

        {j.similar?.length > 0 && (
          <section className="jd-similar">
            <h2>{L ? "এরকম আরও জব" : "Similar jobs"}</h2>
            <div className="jd-sim-grid">
              {j.similar.map((s) => (
                <Link key={s.id} to={`/jobs/${s.id}`} className="jd-sim">
                  <CompanyLogo company={s.company} className="jd-logo xs" />
                  <span><b>{s.title}</b><small>{s.company.name} · {s.location}</small></span>
                </Link>
              ))}
            </div>
          </section>
        )}
      </div>
      {apply && <ApplyModal j={j} L={L} CH={CH} onClose={() => setApply(false)} onApplied={load} />}
    </main>
  );
}
