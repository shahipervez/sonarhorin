import { useEffect, useState } from "react";
import { Ground, Person, Say } from "./startup/CartoonStory";
import "../styles/startup-cartoon.css";

/**
 * Internships page, left side — a short cartoon: Rafi graduates, can't find an internship anywhere,
 * then opens সোনারহরিণ, finds every kind of internship (the planets on the right), and gets one.
 * Same hand-drawn characters as the Startup comic. Last panel points at the planets.
 */
const INK = "#1E1B3A";
const MS = 4000;

const CAPS = [
  ["Rafi graduated. Cap in the air! 🎓", "রাফি গ্র্যাজুয়েট হলো। টুপি আকাশে! 🎓"],
  ["50 applications later… “need 2 years of experience”.", "৫০টা আবেদন… সবাই বলে “২ বছরের অভিজ্ঞতা লাগবে”।"],
  ["Friends had no idea where interns are hired.", "বন্ধুরাও জানে না ইন্টার্ন কোথায় নেয়।"],
  ["Then he opened সোনারহরিণ.", "তারপর সে সোনারহরিণ খুললো।"],
  ["Every kind of internship, in one place — paid, remote, corporate, versity credit.", "সব ধরনের ইন্টার্নশিপ এক জায়গায় — পেইড, রিমোট, কর্পোরেট, ভার্সিটি ক্রেডিট।"],
  ["CV tailored, applied in one tap… Selected! 🎉", "সিভি টেইলর, এক ট্যাপে আবেদন… সিলেক্টেড! 🎉"],
];

function Panel({ s, L }) {
  const t = (en, bn) => (L ? bn : en);
  const bn = !!L;
  switch (s) {
    case 0:
      return (
        <>
          <rect width="400" height="260" fill="#DDEBFF" />
          <rect x="250" y="70" width="120" height="188" fill="#F3D6A4" stroke={INK} strokeWidth="3" />
          <path d="M240 72 L310 30 L380 72 Z" fill="#B45309" stroke={INK} strokeWidth="3" strokeLinejoin="round" />
          {[0, 1, 2].map((k) => <rect key={k} x={262 + k * 36} y="96" width="20" height="150" fill="#FFF7E6" stroke={INK} strokeWidth="2.5" />)}
          <text x="310" y="64" textAnchor="middle" fontSize="11" fontWeight="900" fill="#fff">UNIVERSITY</text>
          <g className="is-cap"><path d="M90 40 L130 28 L170 40 L130 52 Z" fill="#1E1B3A" /><path d="M160 42 L162 62" stroke="#F2C14E" strokeWidth="3" /></g>
          <Ground fill="#C9E3B4" />
          <Person x={130} mood="happy" pose="up" shirt="#1E1B3A" pants="#1E1B3A" className="cs-jump" />
          {Array.from({ length: 14 }, (_, i) => <rect key={i} className="cs-conf" style={{ "--i": i }} x={20 + ((i * 37) % 220)} y="-10" width="6" height="10" rx="2" fill={["#E64BD2", "#F2C14E", "#22A06B", "#5B8DEF"][i % 4]} />)}
          <Say x={210} y={110} lines={[t("Done! Now an internship…", "শেষ! এবার ইন্টার্নশিপ…")]} bn={bn} d={0.7} size={12} />
        </>
      );
    case 1:
      return (
        <>
          <rect width="400" height="260" fill="#EEE7F7" />
          <rect x="190" y="150" width="190" height="14" rx="4" fill="#8C6A9E" stroke={INK} strokeWidth="3" />
          <g transform="translate(220 76)">
            <rect width="132" height="74" rx="8" fill="#2E2A5A" stroke={INK} strokeWidth="3" />
            <rect x="8" y="8" width="116" height="58" rx="4" fill="#fff" />
            {[0, 1, 2].map((k) => (
              <g key={k} className="cs-note" style={{ "--i": k }} transform={`translate(14 ${14 + k * 17})`}>
                <rect width="104" height="13" rx="3" fill="#FDECEC" />
                <text x="6" y="10" fontSize="8.5" fontWeight="800" fill="#C0392B">✕ {t("Rejected — 2 yrs exp", "বাতিল — ২ বছর অভিজ্ঞতা")}</text>
              </g>
            ))}
          </g>
          <Ground fill="#D8CCE8" />
          <Person x={110} mood="sad" pose="sad" shirt="#F2A93B" />
          <Say x={110} y={84} lines={[t("Experience for an internship?!", "ইন্টার্নশিপেও অভিজ্ঞতা?!")]} bn={bn} d={0.9} size={12} />
        </>
      );
    case 2:
      return (
        <>
          <rect width="400" height="260" fill="#E2F1E4" />
          <Ground fill="#CFC3A8" />
          <Person x={80} s={0.86} mood="neutral" pose="shrug" shirt="#7ACB8A" skin="#C98E63" />
          <Person x={170} s={0.86} mood="shock" pose="shrug" shirt="#9B7BE8" hair="long" hairColor="#2B2118" skin="#F0C29C" delay={0.2} />
          <Person x={320} mood="sad" pose="point" shirt="#F2A93B" flip />
          <Say x={326} y={92} lines={[t("Where do I even look?", "কোথায় খুঁজবো?")]} bn={bn} d={0.2} size={12} />
          <Say x={120} y={110} lines={[t("No idea, bro 🤷", "জানি না রে 🤷")]} bn={bn} d={1.1} size={12} />
        </>
      );
    case 3:
      return (
        <>
          <rect width="400" height="260" fill="#26295A" />
          {[[30, 30], [90, 60], [150, 24], [350, 40], [380, 110], [40, 120]].map(([x, y], i) => <circle key={i} className="cs-star" style={{ "--i": i }} cx={x} cy={y} r="2.2" fill="#FFE9A8" />)}
          <Ground fill="#3B3F7A" />
          <circle cx="110" cy="168" r="60" fill="#7FB6FF" opacity=".18" className="cs-glow" />
          <Person x={110} mood="shock" pose="phone" shirt="#F2A93B" />
          <g className="cs-post" transform="translate(206 46)">
            <rect width="172" height="190" rx="22" fill="#14133A" stroke={INK} strokeWidth="3" />
            <rect x="10" y="14" width="152" height="164" rx="14" fill="#FFF8E7" />
            <text x="86" y="44" textAnchor="middle" fontSize="16" fontWeight="900" fill="#C8962E" fontFamily="'Hind Siliguri', sans-serif">সোনারহরিণ</text>
            {[[t("Internships", "ইন্টার্নশিপ"), "#5B8DEF"], [t("CV Studio", "সিভি স্টুডিও"), "#22A06B"], [t("Interview Coach", "ইন্টারভিউ কোচ"), "#E64BD2"], [t("1-tap apply", "১-ট্যাপ আবেদন"), "#F2A93B"]].map(([w, c], i) => (
              <g key={i} className="cs-note" style={{ "--i": i }} transform={`translate(22 ${60 + i * 28})`}>
                <rect width="128" height="22" rx="11" fill={c} />
                <text x="64" y="15" textAnchor="middle" fontSize="10.5" fontWeight="900" fill="#fff" fontFamily={bn ? "'Hind Siliguri'" : undefined}>{w}</text>
              </g>
            ))}
          </g>
          <Say x={110} y={76} lines={[t("Everything is here!", "সবকিছু এখানেই!")]} bn={bn} d={1.2} size={12} />
        </>
      );
    case 4:
      return (
        <>
          <rect width="400" height="260" fill="#0F1440" />
          {[[24, 40], [120, 20], [200, 70], [300, 30], [370, 90], [60, 110]].map(([x, y], i) => <circle key={i} className="cs-star" style={{ "--i": i }} cx={x} cy={y} r="2" fill="#fff" />)}
          {[["#E8C48A", 230, 70, 16, t("Learning", "লার্নিং")], ["#3B82F6", 290, 120, 20, t("Paid", "পেইড")], ["#D9A55B", 350, 70, 24, t("Corporate", "কর্পোরেট")], ["#7DD3C8", 250, 190, 18, t("Remote", "রিমোট")], ["#4F46E5", 340, 190, 19, t("Versity", "ভার্সিটি")]].map(([c, x, y, r, w], i) => (
            <g key={i} className="cs-note" style={{ "--i": i }}>
              <circle cx={x} cy={y} r={r} fill={c} stroke="#fff" strokeOpacity=".4" strokeWidth="2" />
              {i === 2 && <ellipse cx={x} cy={y} rx={r * 1.7} ry={r * 0.45} fill="none" stroke="#F3D9A4" strokeWidth="3" transform={`rotate(-18 ${x} ${y})`} />}
              <text x={x} y={y + r + 14} textAnchor="middle" fontSize="10" fontWeight="800" fill="#fff" fontFamily={bn ? "'Hind Siliguri'" : undefined}>{w}</text>
            </g>
          ))}
          <Ground fill="#262B6B" />
          <Person x={100} mood="happy" pose="point" shirt="#F2A93B" />
          <Say x={96} y={86} lines={[t("I'll pick the Paid planet!", "আমি পেইড গ্রহটা নিবো!")]} bn={bn} d={0.8} size={12} />
        </>
      );
    default:
      return (
        <>
          <rect width="400" height="260" fill="#FFF0C2" />
          {Array.from({ length: 12 }, (_, i) => <path key={i} className="cs-rays" d={`M200 140 L${200 + Math.cos(i * 0.52) * 320} ${140 + Math.sin(i * 0.52) * 320} L${200 + Math.cos(i * 0.52 + 0.2) * 320} ${140 + Math.sin(i * 0.52 + 0.2) * 320} Z`} fill="#FFE08A" opacity=".55" />)}
          <Ground fill="#F3D27A" />
          <g className="cs-mail" transform="translate(222 54)">
            <rect width="160" height="98" rx="10" fill="#fff" stroke={INK} strokeWidth="3" />
            <text x="80" y="34" textAnchor="middle" fontSize="12" fontWeight="900" fill={INK}>{t("Internship offer", "ইন্টার্নশিপ অফার")}</text>
            <text x="80" y="62" textAnchor="middle" fontSize="20" fontWeight="900" fill="#22A06B">{t("SELECTED!", "সিলেক্টেড!")}</text>
            <text x="80" y="84" textAnchor="middle" fontSize="10" fill="#374151">{t("Start Monday 🎉", "সোমবার থেকে শুরু 🎉")}</text>
          </g>
          <Person x={120} mood="happy" pose="up" shirt="#F2A93B" className="cs-jump" />
          {Array.from({ length: 18 }, (_, i) => <rect key={i} className="cs-conf" style={{ "--i": i }} x={20 + ((i * 53) % 360)} y="-10" width="7" height="12" rx="2" fill={["#E64BD2", "#F2C14E", "#22A06B", "#5B8DEF"][i % 4]} />)}
          <Say x={110} y={66} lines={[t("My first internship!", "আমার প্রথম ইন্টার্নশিপ!")]} bn={bn} d={0.5} size={12} />
        </>
      );
  }
}

export default function InternStory({ L, onPlanets }) {
  const [at, setAt] = useState(0);
  const [hold, setHold] = useState(false);
  const n = CAPS.length;
  useEffect(() => {
    if (hold) return undefined;
    const t = setTimeout(() => setAt((a) => (a + 1) % n), at === n - 1 ? MS * 1.6 : MS);
    return () => clearTimeout(t);
  }, [at, hold, n]);
  return (
    <div className="is-story" onMouseEnter={() => setHold(true)} onMouseLeave={() => setHold(false)}>
      <p className="is-k">{L ? "রাফির গল্প" : "Rafi's story"}</p>
      <div className="cs-book is-book">
        <div className="cs-cap" key={`c${at}`}>
          <span className="cs-num">{L ? `পর্ব ${"১২৩৪৫৬"[at]}` : `PART ${at + 1}`}</span>
          <p className={L ? "bn" : ""}>{CAPS[at][L ? 1 : 0]}</p>
        </div>
        <svg className="cs-art" key={at} viewBox="0 0 400 300" role="img" aria-label={CAPS[at][L ? 1 : 0]}>
          <defs><clipPath id="isClip"><rect width="400" height="300" /></clipPath></defs>
          <g clipPath="url(#isClip)"><Panel s={at} L={L} /></g>
        </svg>
        <button type="button" className="cs-tap l" onClick={() => setAt((a) => (a - 1 + n) % n)} aria-label="Previous" />
        <button type="button" className="cs-tap r" onClick={() => setAt((a) => (a + 1) % n)} aria-label="Next" />
      </div>
      <div className="is-foot">
        <div className="cs-dots">
          {CAPS.map((_, i) => (
            <button type="button" key={i} className={i === at ? "on" : i < at ? "seen" : ""} onClick={() => setAt(i)} aria-label={`${i + 1}`}>
              {i === at && <i style={{ animationDuration: `${at === n - 1 ? MS * 1.6 : MS}ms`, animationPlayState: hold ? "paused" : "running" }} />}
            </button>
          ))}
        </div>
        <button type="button" className="is-go" onClick={onPlanets}>{L ? "তোমার গ্রহ বেছে নাও →" : "Pick your planet →"}</button>
      </div>
    </div>
  );
}
