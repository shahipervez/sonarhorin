import { useEffect, useState } from "react";

/**
 * Hero story as a little cartoon comic — 8 panels, hand-drawn SVG characters, speech bubbles.
 * Arif's shop fails → Abba says no → friends say no → he sees Nadia's "we got funded" post
 * → opens সোনারহরিণ → free counselor → pitches → selected by Microsoft for Startups.
 * No brand logos anywhere — company names are plain text only.
 */
const INK = "#1E1B3A";
const SKIN = { a: "#E8B48A", b: "#D9A074", c: "#C98E63", d: "#F0C29C" };
const MS = 4200;

/* ---------------------------------------------------------------- a cartoon person (origin = between the feet) */
export function Person({ x = 0, y = 260, s = 1, flip = false, mood = "neutral", pose = "down", shirt = "#5B8DEF", pants = "#2F3A66",
  skin = SKIN.a, hair = "short", hairColor = "#2B2118", beard, hijab, glasses, className = "", delay = 0 }) {
  const arm = { stroke: shirt, strokeWidth: 13, strokeLinecap: "round", strokeLinejoin: "round", fill: "none" };
  const armLine = { stroke: INK, strokeWidth: 17, strokeLinecap: "round", strokeLinejoin: "round", fill: "none" };
  const ARMS = {
    down: ["M-20 -80 Q-30 -62 -27 -44", "M20 -80 Q30 -62 27 -44"],
    sad: ["M-20 -80 Q-24 -60 -10 -50", "M20 -80 Q24 -60 10 -50"],
    crossed: ["M-20 -80 Q-26 -62 8 -64", "M20 -80 Q26 -66 -8 -70"],
    up: ["M-20 -80 Q-36 -100 -40 -128", "M20 -80 Q36 -100 40 -128"],
    shrug: ["M-20 -80 Q-44 -70 -44 -94", "M20 -80 Q44 -70 44 -94"],
    phone: ["M-20 -80 Q-30 -62 -27 -44", "M20 -80 Q40 -80 32 -96"],
    point: ["M-20 -80 Q-30 -62 -27 -44", "M20 -80 Q40 -86 58 -98"],
    wave: ["M-20 -80 Q-30 -62 -27 -44", "M20 -80 Q38 -96 34 -122"],
    type: ["M-20 -80 Q-24 -58 -4 -56", "M20 -80 Q30 -58 16 -54"],
  };
  const hands = { down: [[-27, -44], [27, -44]], sad: [[-10, -50], [10, -50]], crossed: [[8, -64], [-8, -70]], up: [[-40, -128], [40, -128]],
    shrug: [[-44, -94], [44, -94]], phone: [[-27, -44], [32, -96]], point: [[-27, -44], [58, -98]], wave: [[-27, -44], [34, -122]],
    type: [[-4, -56], [16, -54]] }[pose];
  const front = pose === "crossed" || pose === "sad" || pose === "type";
  const arms = (
    <g>
      {ARMS[pose].map((d) => <path key={`o${d}`} d={d} {...armLine} />)}
      {ARMS[pose].map((d) => <path key={d} d={d} {...arm} />)}
      {hands.map(([hx, hy], i) => <circle key={i} cx={hx} cy={hy} r="6.5" fill={skin} stroke={INK} strokeWidth="2.5" />)}
    </g>
  );
  const brow = { sad: ["M-15 -128 L-5 -132", "M15 -128 L5 -132"], happy: ["M-15 -133 Q-10 -137 -5 -133", "M5 -133 Q10 -137 15 -133"],
    stern: ["M-15 -134 L-4 -129", "M15 -134 L4 -129"], shock: ["M-15 -136 Q-10 -140 -5 -136", "M5 -136 Q10 -140 15 -136"],
    neutral: ["M-15 -132 L-5 -132", "M5 -132 L15 -132"] }[mood] || [];
  const mouth = { sad: <path d="M-8 -103 Q0 -110 8 -103" stroke={INK} strokeWidth="2.6" fill="none" strokeLinecap="round" />,
    happy: <path d="M-10 -108 Q0 -96 10 -108 Z" fill="#8A2B2B" stroke={INK} strokeWidth="2.4" strokeLinejoin="round" />,
    stern: <path d="M-7 -105 L7 -105" stroke={INK} strokeWidth="2.6" strokeLinecap="round" />,
    shock: <ellipse cx="0" cy="-104" rx="5" ry="6.5" fill="#8A2B2B" stroke={INK} strokeWidth="2.4" />,
    neutral: <path d="M-7 -106 Q0 -101 7 -106" stroke={INK} strokeWidth="2.6" fill="none" strokeLinecap="round" /> }[mood];

  return (
    <g transform={`translate(${x} ${y}) scale(${flip ? -s : s} ${s})`}>
      <g className={`cs-person ${className}`} style={{ animationDelay: `${delay}s` }}>
        <ellipse cx="0" cy="2" rx="30" ry="6" fill={INK} opacity=".12" />
        {/* legs + shoes */}
        <rect x="-17" y="-40" width="14" height="38" rx="6" fill={pants} stroke={INK} strokeWidth="3" />
        <rect x="3" y="-40" width="14" height="38" rx="6" fill={pants} stroke={INK} strokeWidth="3" />
        <ellipse cx="-11" cy="-1" rx="11" ry="5.5" fill={INK} />
        <ellipse cx="11" cy="-1" rx="11" ry="5.5" fill={INK} />
        {!front && arms}
        {/* body */}
        <rect x="-23" y="-90" width="46" height="56" rx="16" fill={shirt} stroke={INK} strokeWidth="3" />
        {hijab && <path d="M-22 -86 Q0 -70 22 -86 L20 -66 Q0 -58 -20 -66 Z" fill={hijab} stroke={INK} strokeWidth="2.5" />}
        {front && arms}
        {/* head */}
        <rect x="-6" y="-98" width="12" height="10" fill={skin} />
        {hijab ? (
          <path d="M-31 -112 Q-34 -152 0 -154 Q34 -152 31 -112 Q30 -90 0 -88 Q-30 -90 -31 -112 Z" fill={hijab} stroke={INK} strokeWidth="3" />
        ) : hair === "long" ? (
          <path d="M-28 -118 Q-32 -152 0 -152 Q32 -152 28 -118 L30 -92 Q20 -100 22 -120 L-22 -120 Q-20 -100 -30 -92 Z" fill={hairColor} stroke={INK} strokeWidth="3" strokeLinejoin="round" />
        ) : null}
        <circle cx="0" cy="-118" r="25" fill={skin} stroke={INK} strokeWidth="3" />
        <circle cx="-25" cy="-116" r="5" fill={skin} stroke={INK} strokeWidth="2.5" />
        <circle cx="25" cy="-116" r="5" fill={skin} stroke={INK} strokeWidth="2.5" />
        {!hijab && hair === "short" && <path d="M-26 -120 Q-28 -146 -4 -147 Q24 -150 27 -124 Q20 -134 6 -134 Q-4 -128 -12 -134 Q-20 -128 -26 -120 Z" fill={hairColor} stroke={INK} strokeWidth="3" strokeLinejoin="round" />}
        {!hijab && hair === "long" && <path d="M-25 -122 Q-24 -146 0 -146 Q24 -146 25 -122 Q10 -136 -4 -130 Q-14 -126 -25 -122 Z" fill={hairColor} stroke={INK} strokeWidth="3" strokeLinejoin="round" />}
        {!hijab && hair === "old" && <path d="M-26 -116 Q-30 -132 -20 -136 L-18 -122 Z M26 -116 Q30 -132 20 -136 L18 -122 Z" fill={hairColor} stroke={INK} strokeWidth="2.5" />}
        {!hijab && hair === "cap" && <path d="M-25 -124 Q-24 -148 0 -148 Q24 -148 25 -124 Z M18 -126 L40 -122 L24 -118 Z" fill={hairColor} stroke={INK} strokeWidth="3" strokeLinejoin="round" />}
        {beard && <path d="M-22 -114 Q-20 -84 0 -82 Q20 -84 22 -114 Q14 -100 0 -100 Q-14 -100 -22 -114 Z" fill={beard} stroke={INK} strokeWidth="2.5" />}
        {/* face */}
        <g className="cs-eyes">
          {mood === "happy"
            ? <><path d="M-14 -119 Q-10 -125 -6 -119" stroke={INK} strokeWidth="3" fill="none" strokeLinecap="round" /><path d="M6 -119 Q10 -125 14 -119" stroke={INK} strokeWidth="3" fill="none" strokeLinecap="round" /></>
            : <><ellipse cx="-10" cy="-120" rx="3.4" ry="4.4" fill={INK} /><ellipse cx="10" cy="-120" rx="3.4" ry="4.4" fill={INK} />
              <circle cx="-9" cy="-121.5" r="1.1" fill="#fff" /><circle cx="11" cy="-121.5" r="1.1" fill="#fff" /></>}
        </g>
        {glasses && <g fill="none" stroke={INK} strokeWidth="2.2"><circle cx="-10" cy="-120" r="7.5" /><circle cx="10" cy="-120" r="7.5" /><path d="M-2.5 -120 L2.5 -120" /></g>}
        {brow.map((d) => <path key={d} d={d} stroke={INK} strokeWidth="2.6" strokeLinecap="round" fill="none" />)}
        <circle cx="-15" cy="-109" r="4" fill="#F28B82" opacity=".45" />
        <circle cx="15" cy="-109" r="4" fill="#F28B82" opacity=".45" />
        {mouth}
        {mood === "sad" && <path className="cs-tear" d="M-12 -114 q-3 6 0 8 q3 -2 0 -8 Z" fill="#7CC4FF" stroke={INK} strokeWidth="1.2" />}
      </g>
    </g>
  );
}

/* ---------------------------------------------------------------- speech bubble with auto-sized box */
export function Say({ x, y, lines, tail = "down", tx = 0, w, d = 0, think, bn, size = 13 }) {
  const lh = size + 4;
  const width = w || Math.max(...lines.map((l) => l.length)) * size * 0.56 + 26;
  const h = lines.length * lh + 16;
  const left = x - width / 2, top = y - h;
  const tip = tail === "down" ? `M${x + tx - 8} ${y - 1} L${x + tx + 2} ${y + 14} L${x + tx + 10} ${y - 1}`
    : tail === "left" ? `M${left + 1} ${top + h - 22} L${left - 14} ${top + h - 6} L${left + 1} ${top + h - 10}`
      : `M${left + width - 1} ${top + h - 22} L${left + width + 14} ${top + h - 6} L${left + width - 1} ${top + h - 10}`;
  return (
    <g className="cs-say" style={{ "--d": `${d}s`, transformOrigin: `${x + tx}px ${y + 10}px` }}>
      {think ? (
        <>
          <circle cx={x + tx} cy={y + 8} r="4" fill="#fff" stroke={INK} strokeWidth="2.5" />
          <circle cx={x + tx + 7} cy={y + 18} r="2.5" fill="#fff" stroke={INK} strokeWidth="2" />
          <rect x={left} y={top} width={width} height={h} rx={Math.min(h / 2, 18)} fill="#fff" stroke={INK} strokeWidth="2.8" />
        </>
      ) : (
        <>
          <rect x={left} y={top} width={width} height={h} rx="14" fill="#fff" stroke={INK} strokeWidth="2.8" />
          <path d={tip} fill="#fff" stroke={INK} strokeWidth="2.8" strokeLinejoin="round" />
          {tail === "down" && <rect x={x + tx - 6} y={y - 4} width="14" height="4" fill="#fff" />}
          {tail === "left" && <rect x={left - 1} y={top + h - 21} width="4" height="10" fill="#fff" />}
          {tail === "right" && <rect x={left + width - 3} y={top + h - 21} width="4" height="10" fill="#fff" />}
        </>
      )}
      {lines.map((l, i) => (
        <text key={i} x={x} y={top + 10 + lh * (i + 1) - 4} textAnchor="middle" fontSize={size} fontWeight="800" fill={INK}
          fontFamily={bn ? "'Hind Siliguri', sans-serif" : "'Comic Neue', 'Comic Sans MS', 'Inter', sans-serif"}>{l}</text>
      ))}
    </g>
  );
}

export const Ground = ({ fill = "#EADFCB" }) => <rect x="-10" y="258" width="420" height="60" fill={fill} stroke={INK} strokeWidth="3" />;
const Rain = () => (
  <g>
    <g className="cs-cloud"><path d="M220 62 q0 -24 26 -24 q8 -18 30 -14 q24 -6 30 18 q22 2 20 22 q0 16 -18 16 h-72 q-18 0 -16 -18 Z" fill="#9AA3B8" stroke={INK} strokeWidth="3" /></g>
    {Array.from({ length: 9 }, (_, i) => <path key={i} className="cs-drop" style={{ "--i": i }} d={`M${232 + i * 10} 84 l-3 10`} stroke="#5C9BE6" strokeWidth="3" strokeLinecap="round" />)}
  </g>
);

/* ---------------------------------------------------------------- the 8 panels */
function Panel({ s, L }) {
  const bn = !!L;
  const t = (en, b) => (L ? b : en);
  switch (s) {
    case 0: // shop closed
      return (
        <>
          <rect x="0" y="0" width="400" height="260" fill="#DCE6F5" />
          <g>
            <rect x="26" y="70" width="170" height="188" fill="#F3D6A4" stroke={INK} strokeWidth="3" />
            <rect x="18" y="56" width="186" height="26" rx="4" fill="#E2725B" stroke={INK} strokeWidth="3" />
            <text x="111" y="75" textAnchor="middle" fontSize="15" fontWeight="900" fill="#fff" fontFamily="'Hind Siliguri', sans-serif">আরিফ স্টোর</text>
            <rect x="44" y="98" width="134" height="160" fill="#B8BFCC" stroke={INK} strokeWidth="3" />
            {Array.from({ length: 10 }, (_, i) => <path key={i} d={`M44 ${112 + i * 15} H178`} stroke={INK} strokeWidth="1.6" opacity=".5" />)}
            <g className="cs-swing"><path d="M84 118 L111 102 L138 118" stroke={INK} strokeWidth="2" fill="none" />
              <rect x="76" y="116" width="70" height="28" rx="4" fill="#fff" stroke={INK} strokeWidth="2.6" />
              <text x="111" y="135" textAnchor="middle" fontSize="13" fontWeight="900" fill="#D23B3B">{t("CLOSED", "বন্ধ")}</text></g>
          </g>
          <Rain />
          <Ground />
          <Person x={300} mood="sad" pose="sad" shirt="#F2A93B" />
          <Say x={250} y={44} lines={[t("−৳3.2 lakh…", "−৩.২ লাখ…")]} tail="right" think bn={bn} d={1} />
        </>
      );
    case 1: // father says no
      return (
        <>
          <rect x="0" y="0" width="400" height="260" fill="#F6E7D3" />
          <rect x="150" y="40" width="100" height="80" rx="6" fill="#BFE0F7" stroke={INK} strokeWidth="3" />
          <path d="M200 40 V120 M150 80 H250" stroke={INK} strokeWidth="3" />
          <rect x="20" y="200" width="120" height="44" rx="12" fill="#9A6B4F" stroke={INK} strokeWidth="3" />
          <rect x="10" y="182" width="140" height="26" rx="10" fill="#B07D5E" stroke={INK} strokeWidth="3" />
          <Ground fill="#D9C2A3" />
          <Person x={110} mood="stern" pose="crossed" shirt="#E9E4DA" pants="#6B6B7B" hair="old" hairColor="#D7D7D7" beard="#F1F1F1" glasses skin={SKIN.c} className="cs-shake" />
          <Person x={290} mood="sad" pose="sad" shirt="#F2A93B" flip />
          <Say x={110} y={84} lines={t(["No more business.", "Find a job!"], ["আর ব্যবসা না।", "চাকরি খোঁজো!"])} bn={bn} d={1.1} />
          <Say x={300} y={104} lines={[t("Abba, please…", "আব্বা, প্লিজ…")]} bn={bn} d={0.3} size={12} />
        </>
      );
    case 2: // friends say no
      return (
        <>
          <rect x="0" y="0" width="400" height="260" fill="#E2F1E4" />
          <rect x="14" y="70" width="150" height="150" fill="#C9A27A" stroke={INK} strokeWidth="3" />
          <path d="M6 70 L89 34 L172 70 Z" fill="#3E8E6B" stroke={INK} strokeWidth="3" strokeLinejoin="round" />
          <text x="89" y="104" textAnchor="middle" fontSize="16" fontWeight="900" fill={INK} fontFamily="'Hind Siliguri', sans-serif">চা ☕</text>
          <Ground fill="#CFC3A8" />
          <Person x={72} s={0.86} mood="shock" pose="shrug" shirt="#7ACB8A" hair="cap" hairColor="#D23B3B" skin={SKIN.b} />
          <Person x={150} s={0.86} mood="neutral" pose="shrug" shirt="#9B7BE8" skin={SKIN.d} delay={0.2} />
          <Person x={226} s={0.86} mood="sad" pose="shrug" shirt="#F07E9C" hair="short" hairColor="#4A3426" skin={SKIN.c} delay={0.4} />
          <Person x={330} mood="sad" pose="point" shirt="#F2A93B" flip />
          <Say x={330} y={92} lines={[t("Lend me ৳50k?", "৫০ হাজার ধার দিবি?")]} bn={bn} d={0.2} size={12} />
          <Say x={86} y={116} lines={[t("Bro, I'm broke 😅", "দোস্ত, আমিই ফকির 😅")]} bn={bn} d={1.1} size={12} />
          <Say x={196} y={66} lines={[t("Sorry yaar…", "সরি রে…")]} bn={bn} d={1.8} size={12} />
        </>
      );
    case 3: // sees Nadia's post
      return (
        <>
          <rect x="0" y="0" width="400" height="260" fill="#26295A" />
          {[[30, 30], [90, 60], [150, 24], [350, 40], [380, 110], [40, 120]].map(([sx, sy], i) => <circle key={i} className="cs-star" style={{ "--i": i }} cx={sx} cy={sy} r="2.2" fill="#FFE9A8" />)}
          <circle cx="330" cy="54" r="22" fill="#FFE9A8" /><circle cx="340" cy="48" r="20" fill="#26295A" />
          <Ground fill="#3B3F7A" />
          <circle cx="104" cy="168" r="60" fill="#7FB6FF" opacity=".18" className="cs-glow" />
          <Person x={104} mood="shock" pose="phone" shirt="#F2A93B" />
          <rect x="128" y="142" width="14" height="22" rx="3" fill="#BFE3FF" stroke={INK} strokeWidth="2.4" transform="rotate(12 135 153)" />
          <g className="cs-bulb"><circle cx="104" cy="70" r="13" fill="#FFE27A" stroke={INK} strokeWidth="2.6" /><rect x="98" y="82" width="12" height="7" fill="#C9C9D6" stroke={INK} strokeWidth="2" />
            {[0, 1, 2, 3, 4].map((i) => <path key={i} d={`M104 70 m${Math.cos((i * 45 - 180) * Math.PI / 180) * 20} ${Math.sin((i * 45 - 180) * Math.PI / 180) * 20} l${Math.cos((i * 45 - 180) * Math.PI / 180) * 8} ${Math.sin((i * 45 - 180) * Math.PI / 180) * 8}`} stroke="#FFE27A" strokeWidth="3" strokeLinecap="round" />)}</g>
          <g className="cs-post" transform="translate(196 52)">
            <rect width="182" height="168" rx="16" fill="#fff" stroke={INK} strokeWidth="3" />
            <circle cx="24" cy="26" r="12" fill="#F07E9C" stroke={INK} strokeWidth="2" />
            <text x="44" y="24" fontSize="12" fontWeight="900" fill={INK}>{t("Nadia", "নাদিয়া")}</text>
            <text x="44" y="37" fontSize="9.5" fill="#6B7280">{t("2 min · 🌐", "২ মিনিট · 🌐")}</text>
            <text x="14" y="62" fontSize="13" fontWeight="900" fill={INK} fontFamily={bn ? "'Hind Siliguri'" : undefined}>{t("We got funded! 🎉", "ফান্ড পেয়ে গেছি! 🎉")}</text>
            <text x="14" y="80" fontSize="10.5" fill="#374151" fontFamily={bn ? "'Hind Siliguri'" : undefined}>{t("Found the guide on Google,", "গুগলে গাইড পেলাম,")}</text>
            <text x="14" y="94" fontSize="10.5" fill="#374151" fontFamily={bn ? "'Hind Siliguri'" : undefined}>{t("pitched via সোনারহরিণ 🚀", "সোনারহরিণ দিয়ে পিচ 🚀")}</text>
            <rect x="14" y="104" width="154" height="38" rx="8" fill="#FFF4D6" />
            <text x="91" y="128" textAnchor="middle" fontSize="15" fontWeight="900" fill="#B07A10">৳ 25,00,000</text>
            <text x="14" y="158" fontSize="10" fill="#6B7280">❤️ 1.2k   💬 214</text>
          </g>
        </>
      );
    case 4: // signs up
      return (
        <>
          <rect x="0" y="0" width="400" height="260" fill="#FFF3E0" />
          <rect x="250" y="28" width="110" height="80" rx="6" fill="#FFE1B3" stroke={INK} strokeWidth="3" />
          <text x="305" y="76" textAnchor="middle" fontSize="28">🦌</text>
          <Ground fill="#E7CFA6" />
          <rect x="150" y="186" width="230" height="16" rx="4" fill="#A9774F" stroke={INK} strokeWidth="3" />
          <path d="M170 202 V258 M360 202 V258" stroke={INK} strokeWidth="6" />
          <g className="cs-pop">
            <rect x="196" y="112" width="132" height="74" rx="8" fill="#2E2A5A" stroke={INK} strokeWidth="3" />
            <rect x="204" y="120" width="116" height="58" rx="4" fill="#fff" />
            <text x="262" y="140" textAnchor="middle" fontSize="13" fontWeight="900" fill="#C8962E" fontFamily="'Hind Siliguri', sans-serif">সোনারহরিণ</text>
            <rect x="218" y="148" width="88" height="20" rx="10" fill="#22A06B" />
            <text x="262" y="162" textAnchor="middle" fontSize="10" fontWeight="900" fill="#fff">{t("Free account ✓", "ফ্রি অ্যাকাউন্ট ✓")}</text>
            <path d="M184 186 H340 L350 194 H174 Z" fill="#C9C9D6" stroke={INK} strokeWidth="2.6" />
          </g>
          <Person x={100} mood="happy" pose="type" shirt="#F2A93B" />
          {[[180, 96], [346, 104], [262, 88]].map(([sx, sy], i) => <path key={i} className="cs-spark" style={{ "--i": i }} transform={`translate(${sx} ${sy})`} d="M0 -9 C1.5 -2 2 -1.5 9 0 C2 1.5 1.5 2 0 9 C-1.5 2 -2 1.5 -9 0 C-2 -1.5 -1.5 -2 0 -9Z" fill="#F2C14E" stroke={INK} strokeWidth="1.5" />)}
          <Say x={100} y={84} lines={[t("Let's try this!", "চলো ট্রাই করি!")]} bn={bn} d={0.8} size={12} />
        </>
      );
    case 5: // free counselor
      return (
        <>
          <rect x="0" y="0" width="400" height="260" fill="#E8EEFF" />
          <g transform="translate(128 30)">
            <rect width="160" height="96" rx="8" fill="#fff" stroke={INK} strokeWidth="3" />
            {[[t("Idea", "আইডিয়া"), "#FFE27A"], [t("Problem", "সমস্যা"), "#FFC6D3"], [t("Solution", "সমাধান"), "#BDEBD0"]].map(([w, c], i) => (
              <g key={i} className="cs-note" style={{ "--i": i }} transform={`translate(${10 + i * 51} 18)`}>
                <rect width="46" height="40" rx="4" fill={c} stroke={INK} strokeWidth="2" />
                <text x="23" y="25" textAnchor="middle" fontSize={bn ? 10 : 9.5} fontWeight="900" fill={INK} fontFamily={bn ? "'Hind Siliguri'" : undefined}>{w}</text>
              </g>))}
            <text x="82" y="82" textAnchor="middle" fontSize="11" fontWeight="800" fill="#4B5563">→ {t("Pitch", "পিচ")} → ৳</text>
          </g>
          <Ground fill="#C9D3EE" />
          <rect x="120" y="198" width="160" height="14" rx="4" fill="#8C6A9E" stroke={INK} strokeWidth="3" />
          <Person x={80} mood="happy" pose="point" shirt="#3FA27A" hijab="#6C5CE7" glasses skin={SKIN.b} />
          <Person x={320} mood="neutral" pose="down" shirt="#F2A93B" flip />
          <Say x={66} y={94} tx={10} lines={t(["Let's fix your", "pitch. Free!"], ["চলো পিচটা ঠিক", "করি। একদম ফ্রি!"])} bn={bn} d={0.5} size={12} />
          <Say x={340} y={96} lines={[t("Really? 😮", "সত্যি? 😮")]} bn={bn} d={1.5} size={12} />
        </>
      );
    case 6: // pitch on stage
      return (
        <>
          <rect x="0" y="0" width="400" height="260" fill="#2B2248" />
          <path className="cs-spot" d="M150 0 L250 0 L330 258 L70 258 Z" fill="#FFF6C9" opacity=".16" />
          <rect x="196" y="40" width="170" height="104" rx="6" fill="#fff" stroke={INK} strokeWidth="3" />
          <path d="M210 128 H352 M210 128 V54" stroke="#9CA3AF" strokeWidth="2" />
          {[18, 34, 52, 74].map((h, i) => <rect key={i} className="cs-bar" style={{ "--i": i }} x={222 + i * 32} y={128 - h} width="20" height={h} rx="3" fill={["#FFC6D3", "#FFE27A", "#BDEBD0", "#22A06B"][i]} stroke={INK} strokeWidth="2" />)}
          <text x="281" y="62" textAnchor="middle" fontSize="11" fontWeight="900" fill={INK}>{t("Users ↑ 4x", "ইউজার ↑ ৪ গুণ")}</text>
          <rect x="40" y="226" width="320" height="34" fill="#4A3E78" stroke={INK} strokeWidth="3" />
          <Ground fill="#4A3E78" />
          <Person x={150} y={230} mood="happy" pose="point" shirt="#F2A93B" />
          {[60, 200, 340].map((jx, i) => <g key={i} transform={`translate(${jx} 300)`}><circle cy="-34" r="22" fill="#141029" /><rect x="-34" y="-16" width="68" height="40" rx="18" fill="#141029" /></g>)}
          <Say x={110} y={62} lines={t(["Our idea solves", "a real problem!"], ["আমাদের আইডিয়া একটা", "আসল সমস্যা সমাধান করে!"])} bn={bn} d={0.6} size={12} />
        </>
      );
    default: // selected!
      return (
        <>
          <rect x="0" y="0" width="400" height="260" fill="#FFF0C2" />
          {Array.from({ length: 12 }, (_, i) => <path key={i} d={`M200 140 L${200 + Math.cos(i * 30 * Math.PI / 180) * 320} ${140 + Math.sin(i * 30 * Math.PI / 180) * 320} L${200 + Math.cos((i * 30 + 12) * Math.PI / 180) * 320} ${140 + Math.sin((i * 30 + 12) * Math.PI / 180) * 320} Z`} fill="#FFE08A" opacity=".55" className="cs-rays" />)}
          <Ground fill="#F3D27A" />
          <g className="cs-mail" transform="translate(222 52)">
            <rect width="160" height="104" rx="10" fill="#fff" stroke={INK} strokeWidth="3" />
            <rect width="160" height="26" rx="10" fill="#E8F0FF" stroke={INK} strokeWidth="3" />
            <text x="12" y="18" fontSize="10.5" fontWeight="900" fill={INK}>✉ Microsoft for Startups</text>
            <text x="80" y="56" textAnchor="middle" fontSize="20" fontWeight="900" fill="#22A06B">{t("SELECTED!", "সিলেক্টেড!")}</text>
            <text x="80" y="76" textAnchor="middle" fontSize="10" fill="#374151">{t("Welcome to the program 🎉", "প্রোগ্রামে স্বাগতম 🎉")}</text>
            <text x="80" y="92" textAnchor="middle" fontSize="10" fontWeight="800" fill="#B07A10">{t("Credits + mentors + network", "ক্রেডিট + মেন্টর + নেটওয়ার্ক")}</text>
          </g>
          <Person x={120} mood="happy" pose="up" shirt="#F2A93B" className="cs-jump" />
          {Array.from({ length: 22 }, (_, i) => <rect key={i} className="cs-conf" style={{ "--i": i }} x={20 + ((i * 53) % 360)} y="-10" width="7" height="12" rx="2"
            fill={["#E64BD2", "#F2C14E", "#22A06B", "#5B8DEF", "#F2603F"][i % 5]} />)}
          <Say x={110} y={66} lines={[t("YESSS! 🙌", "ইয়েসসস! 🙌")]} bn={bn} d={0.5} />
        </>
      );
  }
}

const CAPS = [
  ["Arif's shop shut down. ৳3.2 lakh gone.", "আরিফের দোকান বন্ধ। ৩.২ লাখ টাকা লস।"],
  ["He asked Abba for help. The answer: no.", "আব্বার কাছে সাহায্য চাইল। উত্তর: না।"],
  ["He asked his friends. Nobody could help.", "বন্ধুদের কাছে চাইল। কেউ পারল না।"],
  ["Late at night, Nadia's post changed everything.", "রাতে নাদিয়ার একটা পোস্ট সব বদলে দিল।"],
  ["He opened সোনারহরিণ — free account.", "সোনারহরিণ খুলল — ফ্রি অ্যাকাউন্ট।"],
  ["A counselor shaped his pitch. For free.", "একজন কাউন্সেলর ফ্রিতে পিচ সাজিয়ে দিলেন।"],
  ["He pitched to real investors.", "আসল ইনভেস্টরদের সামনে পিচ করল।"],
  ["Selected by Microsoft for Startups!", "মাইক্রোসফট ফর স্টার্টআপসে সিলেক্টেড!"],
];

export default function CartoonStory({ L }) {
  const [at, setAt] = useState(0);
  const [hold, setHold] = useState(false);
  const n = CAPS.length;
  useEffect(() => {
    if (hold) return undefined;
    const t = setTimeout(() => setAt((a) => (a + 1) % n), at === n - 1 ? MS * 1.5 : MS);
    return () => clearTimeout(t);
  }, [at, hold, n]);
  const go = (d) => setAt((a) => (a + d + n) % n);

  return (
    <div className="cs" onMouseEnter={() => setHold(true)} onMouseLeave={() => setHold(false)}>
      <div className="cs-book">
        <div className="cs-cap" key={`c${at}`}>
          <span className="cs-num">{L ? `পর্ব ${"১২৩৪৫৬৭৮"[at]}` : `PART ${at + 1}`}</span>
          <p className={L ? "bn" : ""}>{CAPS[at][L ? 1 : 0]}</p>
        </div>
        <svg className="cs-art" key={at} viewBox="0 0 400 300" role="img" aria-label={CAPS[at][L ? 1 : 0]}>
          <defs><clipPath id="csClip"><rect x="0" y="0" width="400" height="300" /></clipPath></defs>
          <g clipPath="url(#csClip)"><Panel s={at} L={L} /></g>
        </svg>
        <button type="button" className="cs-tap l" onClick={() => go(-1)} aria-label={L ? "আগের" : "Previous"} />
        <button type="button" className="cs-tap r" onClick={() => go(1)} aria-label={L ? "পরের" : "Next"} />
      </div>
      <div className="cs-nav">
        <button type="button" onClick={() => go(-1)} aria-label={L ? "আগের" : "Previous"}>‹</button>
        <div className="cs-dots">
          {CAPS.map((_, i) => (
            <button type="button" key={i} className={i === at ? "on" : i < at ? "seen" : ""} onClick={() => setAt(i)} aria-label={`${i + 1}`}>
              {i === at && <i style={{ animationDuration: `${at === n - 1 ? MS * 1.5 : MS}ms`, animationPlayState: hold ? "paused" : "running" }} />}
            </button>
          ))}
        </div>
        <button type="button" onClick={() => go(1)} aria-label={L ? "পরের" : "Next"}>›</button>
      </div>
    </div>
  );
}
