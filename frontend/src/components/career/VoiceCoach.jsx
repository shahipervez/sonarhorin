import { useEffect, useRef, useState } from "react";
import { speak } from "../../utils";

/**
 * Voice mock interview with "Horin": he asks the question out loud (mouth moves with the words), then listens.
 * Live transcript, a mic ring that reacts to your voice, pace (words/min), filler-word counter and talk time.
 * Stops by itself after a few seconds of silence, sends the answer for feedback, then reads the verdict back.
 */
const FILLERS = ["um", "uh", "umm", "er", "like", "you know", "basically", "actually", "so yeah", "মানে", "আসলে", "ইয়ে", "তো"];
const FILL_RX = new RegExp(`(^|\\s)(${FILLERS.map((f) => f.replace(/\s/g, "\\s")).join("|")})(?=\\s|[,.!?]|$)`, "gi");
const SILENCE_MS = 4500;

function countFillers(t) {
  return (t.match(FILL_RX) || []).length;
}
function Highlight({ text }) {
  const out = [];
  let last = 0, k = 0;
  text.replace(FILL_RX, (m, pre, w, idx) => {
    const at = idx + pre.length;
    out.push(text.slice(last, at), <mark key={k++}>{w}</mark>);
    last = at + w.length;
    return m;
  });
  out.push(text.slice(last));
  return out;
}

/** The interviewer: a friendly deer-face that blinks, listens (ears up) and talks (mouth follows the words). */
function Horin({ mode, mouth, level }) {
  const ring = 1 + Math.min(level, 1) * 0.35;
  return (
    <div className={`vc-horin m-${mode}`} style={{ "--ring": ring }}>
      <span className="vc-ring" /><span className="vc-ring r2" />
      <svg viewBox="0 0 200 200" aria-hidden="true">
        <g className="vc-antlers" stroke="#7A4E1F" strokeWidth="7" strokeLinecap="round" fill="none">
          <path d="M70 52 Q58 30 66 12 M64 34 Q48 30 42 18 M68 22 Q78 14 82 6" />
          <path d="M130 52 Q142 30 134 12 M136 34 Q152 30 158 18 M132 22 Q122 14 118 6" />
        </g>
        <g className="vc-ear l"><ellipse cx="48" cy="80" rx="26" ry="13" fill="#D9984F" stroke="#1E1B3A" strokeWidth="4" transform="rotate(-25 48 80)" /></g>
        <g className="vc-ear r"><ellipse cx="152" cy="80" rx="26" ry="13" fill="#D9984F" stroke="#1E1B3A" strokeWidth="4" transform="rotate(25 152 80)" /></g>
        <path d="M100 48 C142 48 156 84 150 118 C144 150 124 176 100 178 C76 176 56 150 50 118 C44 84 58 48 100 48 Z" fill="#E8AE67" stroke="#1E1B3A" strokeWidth="4.5" />
        <path d="M100 112 C120 112 132 128 130 146 C127 166 114 174 100 174 C86 174 73 166 70 146 C68 128 80 112 100 112 Z" fill="#FBE3C2" />
        {[[78, 70], [122, 72], [100, 62]].map(([x, y], i) => <circle key={i} cx={x} cy={y} r="4" fill="#FBE3C2" opacity=".85" />)}
        <g className="vc-eyes">
          <ellipse cx="80" cy="100" rx="8" ry="10" fill="#1E1B3A" /><ellipse cx="120" cy="100" rx="8" ry="10" fill="#1E1B3A" />
          <circle cx="82.5" cy="96.5" r="2.6" fill="#fff" /><circle cx="122.5" cy="96.5" r="2.6" fill="#fff" />
        </g>
        <ellipse cx="100" cy="132" rx="11" ry="8" fill="#1E1B3A" />
        <ellipse cx="100" cy={152 + mouth * 2} rx={9 + mouth * 3} ry={2.5 + mouth * 7} fill="#7A2430" stroke="#1E1B3A" strokeWidth="3" />
        <circle cx="66" cy="132" r="7" fill="#F28B82" opacity=".45" /><circle cx="134" cy="132" r="7" fill="#F28B82" opacity=".45" />
      </svg>
    </div>
  );
}

export default function VoiceCoach({ q, L, busy, fb, onSubmit, onNext }) {
  const SR = typeof window !== "undefined" && (window.SpeechRecognition || window.webkitSpeechRecognition);
  const [mode, setMode] = useState("idle"); // idle | asking | listening | thinking | feedback
  const [mouth, setMouth] = useState(0);
  const [level, setLevel] = useState(0);
  const [finalText, setFinalText] = useState("");
  const [interim, setInterim] = useState("");
  const [secs, setSecs] = useState(0);
  const [err, setErr] = useState("");
  const recRef = useRef(null);
  const talk = useRef(null);
  const audio = useRef({});
  const silenceAt = useRef(0);
  const finalRef = useRef("");
  const interimRef = useRef("");
  const tick = useRef(null);

  const stopAll = () => {
    talk.current?.cancel();
    try { recRef.current?.stop(); } catch { /* already stopped */ }
    clearInterval(tick.current);
    cancelAnimationFrame(audio.current.raf);
    audio.current.stream?.getTracks().forEach((t) => t.stop());
    audio.current.ctx?.close().catch(() => {});
    audio.current = {};
    setLevel(0);
  };
  useEffect(() => () => stopAll(), []);
  useEffect(() => { stopAll(); setMode("idle"); setFinalText(""); setInterim(""); finalRef.current = ""; setSecs(0); setErr(""); }, [q?.id]);

  // read the verdict back when feedback arrives
  useEffect(() => {
    if (!fb || mode !== "thinking") return;
    setMode("feedback");
    const line = `${fb.score} out of 100. ${fb.verdict || ""} ${fb.improve?.[0] ? (L ? "" : `One thing to try: ${fb.improve[0]}`) : ""}`;
    talk.current = speak(line, { lang: L ? "bn" : "en", onword: () => flap(), onend: () => setMouth(0) });
  }, [fb]);

  useEffect(() => { if (!busy && !fb && mode === "thinking") setMode("idle"); }, [busy]);

  const flap = () => { setMouth(1); setTimeout(() => setMouth(0.35), 110); setTimeout(() => setMouth(0), 230); };

  const meter = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const an = ctx.createAnalyser(); an.fftSize = 512;
      ctx.createMediaStreamSource(stream).connect(an);
      const buf = new Uint8Array(an.fftSize);
      audio.current = { stream, ctx };
      const loop = () => {
        an.getByteTimeDomainData(buf);
        let sum = 0;
        for (const v of buf) sum += ((v - 128) / 128) ** 2;
        const rms = Math.sqrt(sum / buf.length);
        setLevel(Math.min(1, rms * 6));
        if (rms > 0.035) silenceAt.current = performance.now();
        audio.current.raf = requestAnimationFrame(loop);
      };
      loop();
    } catch {
      setErr(L ? "মাইক্রোফোনের অনুমতি দাও (ব্রাউজারের অ্যাড্রেস বারে 🔒 চাপো)।" : "Allow the microphone (click the 🔒 in the address bar).");
    }
  };

  const listen = () => {
    if (!SR) { setErr(L ? "ভয়েস ইনপুটের জন্য Chrome বা Edge লাগবে — নিচে টাইপও করতে পারো।" : "Voice input needs Chrome or Edge — you can type below instead."); return; }
    setMode("listening"); setSecs(0); silenceAt.current = performance.now();
    meter();
    const r = new SR();
    r.lang = L ? "bn-BD" : "en-US";
    r.continuous = true; r.interimResults = true;
    r.onresult = (e) => {
      let fin = "", mid = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const t = e.results[i][0].transcript;
        if (e.results[i].isFinal) fin += t + " "; else mid += t;
      }
      if (fin) { finalRef.current = (finalRef.current + " " + fin).replace(/\s+/g, " ").trim(); setFinalText(finalRef.current); }
      setInterim(mid); interimRef.current = mid;
      silenceAt.current = performance.now();
    };
    r.onerror = (e) => { if (e.error === "not-allowed") setErr(L ? "মাইক্রোফোন ব্লক করা আছে।" : "The microphone is blocked."); };
    r.onend = () => { if (recRef.current === r) { try { r.start(); } catch { /* ended for good */ } } };
    recRef.current = r;
    try { r.start(); } catch { /* already running */ }
    tick.current = setInterval(() => {
      setSecs((s) => s + 1);
      if (finalRef.current && performance.now() - silenceAt.current > SILENCE_MS) finish();
    }, 1000);
  };

  const ask = () => {
    stopAll(); setErr(""); setFinalText(""); setInterim(""); finalRef.current = "";
    setMode("asking");
    talk.current = speak(q.question, { lang: L ? "bn" : "en", onword: flap, onend: () => { setMouth(0); listen(); } });
  };

  const finish = () => {
    const text = (finalRef.current + " " + interimRef.current).trim();
    const r = recRef.current; recRef.current = null;
    try { r?.stop(); } catch { /* fine */ }
    clearInterval(tick.current);
    cancelAnimationFrame(audio.current.raf);
    audio.current.stream?.getTracks().forEach((t) => t.stop());
    setLevel(0);
    if (text.split(/\s+/).length < 5) { setMode("idle"); setErr(L ? "উত্তরটা একটু বড় করে বলো (অন্তত ৫টা শব্দ)।" : "Say a bit more — at least 5 words."); return; }
    setMode("thinking");
    onSubmit(text);
  };

  const all = (finalText + " " + interim).trim();
  const words = all ? all.split(/\s+/).length : 0;
  const wpm = secs > 4 ? Math.round((words / secs) * 60) : 0;
  const fillers = countFillers(all);
  const paceTip = !wpm ? "" : wpm < 95 ? (L ? "একটু দ্রুত" : "a little faster") : wpm > 175 ? (L ? "একটু ধীরে" : "slow down a bit") : (L ? "পারফেক্ট গতি" : "great pace");
  const status = {
    idle: L ? "রেডি? হরিণ প্রশ্নটা জোরে পড়বে, তারপর তুমি উত্তর বলবে।" : "Ready? Horin reads the question out loud, then you answer.",
    asking: L ? "হরিণ প্রশ্ন করছে…" : "Horin is asking…",
    listening: L ? "শুনছি… থামলে নিজে থেকেই শেষ হবে।" : "Listening… it ends by itself when you pause.",
    thinking: L ? "উত্তরটা দেখছি…" : "Reviewing your answer…",
    feedback: L ? "ফিডব্যাক নিচে — আবার চেষ্টা করো বা পরের প্রশ্নে যাও।" : "Feedback below — try again or take the next question.",
  }[busy ? "thinking" : mode];

  return (
    <div className={`vc vc-${mode}`}>
      <div className="vc-stage">
        <Horin mode={mode} mouth={mouth} level={level} />
        <div className="vc-bubble" key={mode}>
          {mode === "asking" || mode === "idle" ? <b>“{q.question}”</b> : <span>{status}</span>}
        </div>
      </div>
      <p className="vc-status" aria-live="polite">{status}</p>

      <div className="vc-live">
        {all
          ? <p><Highlight text={finalText} />{interim && <i> {interim}</i>}</p>
          : <p className="vc-ph">{mode === "listening" ? (L ? "বলা শুরু করো…" : "Start speaking…") : (L ? "তোমার কথা এখানে লাইভ লেখা হবে।" : "Your words appear here, live.")}</p>}
      </div>

      <div className="vc-meters">
        <span><b>{Math.floor(secs / 60)}:{String(secs % 60).padStart(2, "0")}</b><small>{L ? "সময়" : "time"} · {L ? "লক্ষ্য ১–২ মিনিট" : "aim 1–2 min"}</small></span>
        <span className={wpm && (wpm < 95 || wpm > 175) ? "warn" : ""}><b>{wpm || "—"}</b><small>{L ? "শব্দ/মিনিট" : "words/min"}{paceTip && ` · ${paceTip}`}</small></span>
        <span className={fillers > 3 ? "warn" : ""}><b>{fillers}</b><small>{L ? "ফিলার (মানে, আসলে…)" : "fillers (um, like…)"}</small></span>
        <span><b>{words}</b><small>{L ? "শব্দ" : "words"}</small></span>
      </div>
      {err && <p className="vc-err">{err}</p>}

      <div className="vc-actions">
        {(mode === "idle" || mode === "feedback") && <button type="button" className="cx-btn vc-go" onClick={ask} disabled={busy}>🎙 {mode === "feedback" ? (L ? "আবার চেষ্টা" : "Try again") : (L ? "ইন্টারভিউ শুরু" : "Start the interview")}</button>}
        {mode === "asking" && <button type="button" className="cx-btn ghost" onClick={() => { talk.current?.cancel(); setMouth(0); listen(); }}>{L ? "স্কিপ করে বলা শুরু" : "Skip — let me answer"}</button>}
        {mode === "listening" && <button type="button" className="cx-btn vc-stop" onClick={finish}>■ {L ? "শেষ, ফিডব্যাক দাও" : "Done — get feedback"}</button>}
        {mode === "feedback" && <button type="button" className="cx-btn ghost" onClick={onNext}>{L ? "পরের প্রশ্ন →" : "Next question →"}</button>}
      </div>
    </div>
  );
}
