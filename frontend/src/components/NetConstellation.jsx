import { useMemo, useState } from "react";

/**
 * Your network as a little sky: you in the middle, your connections on the inner orbit, people you could meet on the
 * outer orbit (gold = your university, violet = your major). Hover a star to see who it is; tap to message / connect.
 */
const hue = (s) => [...String(s)].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 360, 7);
const ini = (n) => (n || "?").split(/\s+/).map((w) => w[0]).join("").slice(0, 2).toUpperCase();

export default function NetConstellation({ me, threads = [], people = [], onOpen, onConnect, L }) {
  const [hov, setHov] = useState(null);
  const inner = threads.slice(0, 8);
  const outer = useMemo(() => people.filter((p) => p.state !== "connected").slice(0, 14), [people]);
  const W = 640, H = 300, cx = W / 2, cy = H / 2;
  const place = (list, rx, ry, off) => list.map((p, i) => {
    const t = off + (i / Math.max(list.length, 1)) * Math.PI * 2;
    return { p, x: cx + Math.cos(t) * rx, y: cy + Math.sin(t) * ry };
  });
  const a = place(inner, 150, 82, -Math.PI / 2);
  const b = place(outer, 285, 128, -Math.PI / 2 + 0.3);
  const tag = (p) => (me?.university && p.university === me.university ? "uni" : me?.major && p.major === me.major ? "major" : "");
  const sameUni = people.filter((p) => tag(p) === "uni").length;

  return (
    <div className="ncs">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={L ? "তোমার নেটওয়ার্ক ম্যাপ" : "Your network map"}>
        <defs>
          <radialGradient id="ncsGlow"><stop offset="0" stopColor="#FFE29A" stopOpacity=".9" /><stop offset="1" stopColor="#FFE29A" stopOpacity="0" /></radialGradient>
        </defs>
        {Array.from({ length: 40 }, (_, i) => <circle key={i} className="ncs-dust" style={{ "--i": i }} cx={(i * 97) % W} cy={(i * 53) % H} r={i % 5 ? 0.9 : 1.6} />)}
        <ellipse cx={cx} cy={cy} rx="150" ry="82" className="ncs-orbit" />
        <ellipse cx={cx} cy={cy} rx="285" ry="128" className="ncs-orbit o2" />
        {a.map(({ p, x, y }) => <line key={`l${p.id}`} x1={cx} y1={cy} x2={x} y2={y} className="ncs-link" />)}
        <g className="ncs-outer">
          {b.map(({ p, x, y }, i) => (
            <g key={p.id} className={`ncs-star t-${tag(p)}`} transform={`translate(${x} ${y})`} style={{ "--i": i }}
              onMouseEnter={() => setHov({ p, x, y, kind: "out" })} onMouseLeave={() => setHov(null)}
              onClick={() => (p.state === "incoming" || p.state === "none" || !p.state ? onConnect(p) : null)}>
              <circle r="15" fill={`hsl(${hue(p.full_name)} 55% 45%)`} />
              <text y="4" textAnchor="middle">{ini(p.full_name)}</text>
              {p.state === "outgoing" && <circle r="18" className="ncs-pending" />}
            </g>
          ))}
        </g>
        {a.map(({ p, x, y }, i) => (
          <g key={p.id} className="ncs-star in" transform={`translate(${x} ${y})`} style={{ "--i": i }}
            onMouseEnter={() => setHov({ p, x, y, kind: "in" })} onMouseLeave={() => setHov(null)} onClick={() => onOpen(p)}>
            <circle r="19" fill={`hsl(${hue(p.full_name)} 55% 45%)`} />
            <text y="5" textAnchor="middle">{ini(p.full_name)}</text>
            {p.unread > 0 && <circle cx="14" cy="-14" r="6" className="ncs-unread" />}
          </g>
        ))}
        <circle cx={cx} cy={cy} r="54" fill="url(#ncsGlow)" className="ncs-me-glow" />
        <g transform={`translate(${cx} ${cy})`} className="ncs-me">
          <circle r="27" />
          <text y="6" textAnchor="middle">{L ? "তুমি" : "You"}</text>
        </g>
      </svg>
      {hov && (
        <div className={`ncs-tip ${hov.y < H * 0.45 ? "below" : ""}`} style={{ left: `${Math.min(88, Math.max(12, (hov.x / W) * 100))}%`, top: `${(hov.y / H) * 100}%` }}>
          <b>{hov.p.full_name}</b>
          <small>{[hov.p.major, hov.p.university].filter(Boolean).join(" · ")}</small>
          <em>{hov.kind === "in" ? (L ? "চ্যাট করতে ট্যাপ করো" : "Tap to chat")
            : hov.p.state === "outgoing" ? (L ? "রিকোয়েস্ট পাঠানো হয়েছে" : "Request sent")
              : (L ? "কানেক্ট করতে ট্যাপ করো" : "Tap to connect")}</em>
        </div>
      )}
      <div className="ncs-legend">
        <span><i className="me" />{L ? "তুমি" : "You"}</span>
        <span><i className="in" />{L ? `কানেকশন (${threads.length})` : `Connections (${threads.length})`}</span>
        <span><i className="uni" />{L ? `তোমার ভার্সিটি (${sameUni})` : `Your university (${sameUni})`}</span>
        <span><i className="major" />{L ? "তোমার মেজর" : "Your major"}</span>
      </div>
    </div>
  );
}
