import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { api } from "../../api";
import { confetti, toast } from "../../utils";
import { ScoreRing } from "./kit";
import "../../styles/mock.css";

const KEYS = ["A", "B", "C", "D"];
const now = () => performance.now();

/** Countdown ring that drains over `seconds`; calls onEnd once. `paused` freezes it. */
function Ring({ seconds, startedAt, onEnd, size = 92, label, tone = "gold", paused }) {
  const [left, setLeft] = useState(seconds);
  const ended = useRef(false);
  useEffect(() => {
    ended.current = false;
    if (paused) return undefined;
    let raf;
    const tick = () => {
      const l = Math.max(0, seconds - (now() - startedAt) / 1000);
      setLeft(l);
      if (l <= 0) { if (!ended.current) { ended.current = true; onEnd?.(); } return; }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [seconds, startedAt, paused]);
  const r = size / 2 - 7, c = 2 * Math.PI * r, k = left / seconds;
  return (
    <div className={`mi-ring ${tone} ${left < Math.min(2, seconds / 3) ? "hot" : ""}`} style={{ width: size, height: size }}>
      <svg viewBox={`0 0 ${size} ${size}`}>
        <circle cx={size / 2} cy={size / 2} r={r} className="bg" />
        <circle cx={size / 2} cy={size / 2} r={r} className="fg" strokeDasharray={c} strokeDashoffset={c * (1 - k)} />
      </svg>
      <b>{Math.ceil(left)}</b>
      {label && <small>{label}</small>}
    </div>
  );
}

function Intro({ cfg, L, onStart, busy, job }) {
  return (
    <div className="mi-intro">
      <p className="mi-kicker">{L ? "টাইমড মক ইন্টারভিউ" : "TIMED MOCK INTERVIEW"}</p>
      <h2>{job}</h2>
      <div className="mi-rounds">
        <div className="mi-round">
          <span>01</span>
          <h3>{L ? "র‍্যাপিড-ফায়ার" : "Rapid-fire"}</h3>
          <p>{L ? `${cfg.mcq_count}টা প্রশ্ন — এই জব, এর স্কিল আর ইন্টারভিউ বুদ্ধি নিয়ে। প্রতিটায় ${cfg.mcq_seconds} সেকেন্ড।`
            : `${cfg.mcq_count} questions on this job, its skills and interview judgement. ${cfg.mcq_seconds} seconds each.`}</p>
          <em>{L ? "ঠিক হলে প্রশ্ন কঠিন হয়, ভুল হলে সহজ।" : "Right answers make the next one harder."}</em>
        </div>
        <div className="mi-round">
          <span>02</span>
          <h3>{L ? "ইন্টারভিউ" : "Interview"}</h3>
          <p>{L ? `${cfg.open_count}টা প্রশ্ন। ${cfg.think_seconds} সেকেন্ডের মধ্যে বলা বা লেখা শুরু করো, উত্তরের জন্য ${cfg.answer_seconds} সেকেন্ড।`
            : `${cfg.open_count} questions. Start speaking or typing within ${cfg.think_seconds} seconds; you get ${cfg.answer_seconds} seconds to answer.`}</p>
          <em>{L ? "মাইক চালু করলে বলতে পারবে (Chrome/Edge)।" : "Use the mic to speak (Chrome / Edge) or type."}</em>
        </div>
      </div>
      <p className="mi-dim">{L ? "শেষে স্কোর আর কোন দিকগুলো আরও প্র্যাকটিস করতে হবে তা পাবে। কিবোর্ডে 1–4 চাপলেও উত্তর দেওয়া যায়।"
        : "At the end you get a score and the exact areas to practise. Tip: press 1–4 to answer rapid-fire questions."}</p>
      <button className="mi-start" onClick={onStart} disabled={busy}>{busy ? (L ? "প্রশ্ন সাজাচ্ছি…" : "Preparing questions…") : (L ? "শুরু করো" : "I'm ready — start")} <b>→</b></button>
    </div>
  );
}

function Countdown({ onDone, L, title }) {
  const [n, setN] = useState(3);
  useEffect(() => {
    if (n === 0) { onDone(); return undefined; }
    const t = setTimeout(() => setN(n - 1), 700);
    return () => clearTimeout(t);
  }, [n]);
  return <div className="mi-count"><p>{title}</p><b key={n}>{n || (L ? "শুরু!" : "Go!")}</b></div>;
}

function Mcq({ q, cfg, onAnswer, flash, L, progress }) {
  const [t0] = useState(now);
  const [picked, setPicked] = useState(null);
  const done = useRef(false);  // one answer per question, even if the timer and a click land together
  const pick = useCallback((i) => { if (!done.current) { done.current = true; setPicked(i); onAnswer(i); } }, [onAnswer]);
  useEffect(() => {
    const k = (e) => { const i = "1234".indexOf(e.key) >= 0 ? "1234".indexOf(e.key) : "abcd".indexOf(e.key.toLowerCase()); if (i >= 0 && i < q.options.length) pick(i); };
    addEventListener("keydown", k);
    return () => removeEventListener("keydown", k);
  }, [pick, q]);
  return (
    <div className="mi-q" key={q.id}>
      <div className="mi-top">
        <span className="mi-area">{q.area}</span>
        <div className="mi-dots">{Array.from({ length: progress.mcq_total }).map((_, i) => <i key={i} className={i < progress.mcq_done ? "done" : i === progress.mcq_done ? "on" : ""} />)}</div>
        <Ring seconds={cfg.mcq_seconds} startedAt={t0} paused={done.current || !!flash} onEnd={() => pick(null)} />
      </div>
      <h3>{q.text}</h3>
      <div className="mi-opts">
        {q.options.map((o, i) => {
          const cls = flash ? (i === flash.answer ? "right" : i === picked ? "wrong" : "dim") : picked === i ? "picked" : "";
          return (
            <button key={i} className={`mi-opt ${cls}`} onClick={() => pick(i)} disabled={done.current || !!flash} style={{ "--i": i }}>
              <kbd>{KEYS[i]}</kbd><span>{o}</span>
            </button>
          );
        })}
      </div>
      {flash && <p className={`mi-flash ${flash.correct ? "ok" : "no"}`}>{flash.timeout ? (L ? "⏱ সময় শেষ" : "⏱ Time's up") : flash.correct ? (L ? "✓ ঠিক" : "✓ Correct") : (L ? "✗ ভুল" : "✗ Not quite")}{flash.why && <span> — {flash.why}</span>}</p>}
    </div>
  );
}

function Open({ q, cfg, onSubmit, L, progress, result, onNext }) {
  const [t0] = useState(now);
  const [startAt, setStartAt] = useState(null);
  const [text, setText] = useState("");
  const [rec, setRec] = useState(false);
  const [sent, setSent] = useState(false);
  const recRef = useRef(null);
  const ta = useRef(null);
  const SR = typeof window !== "undefined" && (window.SpeechRecognition || window.webkitSpeechRecognition);
  const begin = () => { if (startAt === null) setStartAt(now()); };
  useEffect(() => () => recRef.current?.stop(), []);
  const submit = useCallback(() => {
    if (sent) return;
    setSent(true); recRef.current?.stop();
    const start = startAt === null ? (now() - t0) / 1000 : (startAt - t0) / 1000;
    onSubmit(text, start);
  }, [sent, startAt, text, t0, onSubmit]);
  const mic = () => {
    if (!SR) { toast(L ? "ভয়েস ইনপুটের জন্য Chrome বা Edge লাগবে — টাইপ করো।" : "Voice needs Chrome or Edge — type instead."); ta.current?.focus(); return; }
    if (rec) { recRef.current?.stop(); return; }
    const r = new SR();
    r.lang = L ? "bn-BD" : "en-US"; r.continuous = true; r.interimResults = false;
    r.onresult = (e) => { const s = Array.from(e.results).slice(e.resultIndex).map((x) => x[0].transcript).join(" "); setText((a) => (a ? a + " " : "") + s.trim()); };
    r.onend = () => setRec(false); r.onerror = () => setRec(false);
    recRef.current = r; r.start(); setRec(true); begin();
  };
  const thinking = startAt === null;
  return (
    <div className="mi-q open" key={q.id}>
      <div className="mi-top">
        <span className="mi-area">{q.area}</span>
        <span className="mi-of">{L ? "প্রশ্ন" : "Question"} {progress.open_done + 1} / {progress.open_total}</span>
        {!result && (thinking
          ? <Ring seconds={cfg.think_seconds} startedAt={t0} tone="violet" label={L ? "শুরু করো" : "start"} onEnd={() => { begin(); ta.current?.focus(); }} />
          : <Ring seconds={cfg.answer_seconds} startedAt={startAt} label={L ? "উত্তর" : "answer"} paused={sent} onEnd={submit} />)}
      </div>
      <h3 className="serif">{q.text}</h3>
      {q.why && <p className="mi-why">{L ? "ওরা দেখছে: " : "They're checking: "}{q.why}</p>}
      {!result ? (
        <>
          <div className={`mi-answer ${rec ? "rec" : ""}`}>
            <textarea ref={ta} value={text} disabled={sent} onChange={(e) => { begin(); setText(e.target.value); }} rows={6}
              placeholder={thinking ? (L ? "বলা বা লেখা শুরু করো…" : "Start speaking or typing…") : ""} />
            <button type="button" className={`mi-mic ${rec ? "on" : ""}`} onClick={mic} disabled={sent} aria-label={rec ? "Stop" : "Speak"}>{rec ? "■" : "🎙"}</button>
          </div>
          <div className="mi-row">
            <span className="mi-dim">{thinking ? (L ? `${cfg.think_seconds} সেকেন্ডের মধ্যে শুরু করো` : `Start within ${cfg.think_seconds} seconds`) : `${text.split(/\s+/).filter(Boolean).length} ${L ? "শব্দ" : "words"}`}</span>
            <button className="mi-btn" onClick={submit} disabled={sent}>{sent ? (L ? "স্কোর করছি…" : "Scoring…") : (L ? "উত্তর জমা দাও" : "Submit answer")}</button>
          </div>
        </>
      ) : (
        <div className="mi-res">
          <div className="mi-res-score" style={{ "--s": result.score }}><b>{result.score}</b><small>/100</small></div>
          <div>
            <p className="mi-verdict">{result.verdict}</p>
            {result.improve?.length > 0 && <ul>{result.improve.map((x, i) => <li key={i}>{x}</li>)}</ul>}
          </div>
          <button className="mi-btn" onClick={onNext} autoFocus>{progress.open_done >= progress.open_total ? (L ? "রিপোর্ট দেখো" : "See my report") : (L ? "পরের প্রশ্ন" : "Next question")} →</button>
        </div>
      )}
    </div>
  );
}

function Report({ s, L, onAgain, onClose }) {
  const r = s.report;
  useEffect(() => { if (r.overall >= 75) setTimeout(() => confetti(innerWidth / 2, 220), 900); }, []);
  const [open, setOpen] = useState(null);
  return (
    <div className="mi-report">
      <div className="mi-rep-head">
        <ScoreRing value={r.overall} size={170} label={L ? "মোট স্কোর" : "Overall"} />
        <div>
          <p className="mi-kicker">{L ? "তোমার রিপোর্ট" : "YOUR REPORT"} · {s.job_title}</p>
          <h2>{r.level}</h2>
          <div className="mi-sub">
            {r.mcq_score != null && <span><b>{r.mcq.correct}/{r.mcq.total}</b>{L ? "র‍্যাপিড-ফায়ার" : "rapid-fire"}{r.mcq.avg_seconds != null && <em> · {r.mcq.avg_seconds}s {L ? "গড়" : "avg"}</em>}</span>}
            {r.open_score != null && <span><b>{r.open_score}</b>{L ? "ইন্টারভিউ উত্তর" : "interview answers"}</span>}
            {r.mcq.timeouts > 0 && <span><b>{r.mcq.timeouts}</b>{L ? "সময় শেষ" : "timed out"}</span>}
          </div>
        </div>
      </div>
      <div className="mi-rep-grid">
        <section className="mi-card">
          <p className="mi-k">{L ? "প্রতিটা দিক" : "By area"}</p>
          {r.areas.map((a, i) => (
            <div key={a.area} className="mi-bar" style={{ "--v": a.score, "--i": i }}>
              <span>{a.area}</span><i><b /></i><em>{a.score}</em>
            </div>
          ))}
          {r.strong?.length > 0 && <p className="mi-strong">💪 {L ? "শক্তি" : "Strong"}: {r.strong.join(" · ")}</p>}
        </section>
        <section className="mi-card practise">
          <p className="mi-k">{L ? "এগুলো আরও প্র্যাকটিস করো" : "Practise these next"}</p>
          {r.practice.length === 0 && <p className="mi-dim">{L ? "কোনো দুর্বল দিক নেই — দারুণ! কঠিন জবে আবার চেষ্টা করো।" : "No weak areas — great! Try a harder job next."}</p>}
          {r.practice.map((p, i) => (
            <div key={i} className="mi-tip" style={{ "--i": i }}>
              <b>{p.area} <em>{p.score}</em></b>
              {p.question && <small>“{p.question}”</small>}
              <p>{p.tip}</p>
            </div>
          ))}
        </section>
      </div>
      <section className="mi-card">
        <p className="mi-k">{L ? "প্রতিটা প্রশ্ন" : "Every question"}</p>
        {s.answers.map((a, i) => (
          <div key={a.id} className={`mi-rev ${open === i ? "open" : ""}`}>
            <button onClick={() => setOpen(open === i ? null : i)}>
              <span className={`mi-pill ${a.kind === "mcq" ? (a.correct ? "ok" : "no") : a.score >= 70 ? "ok" : a.score >= 50 ? "mid" : "no"}`}>
                {a.kind === "mcq" ? (a.timeout ? "⏱" : a.correct ? "✓" : "✗") : a.score}
              </span>
              <b>{a.text}</b><small>{a.area}</small>
            </button>
            {open === i && (a.kind === "mcq" ? (
              <div className="mi-rev-body">
                {a.choice != null && !a.correct && <p className="no">{L ? "তোমার উত্তর" : "You chose"}: {a.options[a.choice]}</p>}
                <p className="ok">{L ? "সঠিক" : "Correct"}: {a.options[a.answer]}</p>
                {a.why && <p className="mi-dim">{a.why}</p>}
              </div>
            ) : (
              <div className="mi-rev-body">
                <p className="mi-dim">{L ? "শুরু করতে সময়" : "Started after"} {a.start_seconds}s{a.slow_start ? " ⚠" : ""}</p>
                <blockquote>{a.answer || (L ? "(উত্তর নেই)" : "(no answer)")}</blockquote>
                <p><b>{a.feedback?.verdict}</b></p>
                {a.feedback?.improve?.length > 0 && <ul>{a.feedback.improve.map((x, j) => <li key={j}>{x}</li>)}</ul>}
                {(a.feedback?.improved_answer || a.model) && <><p className="mi-k">{L ? "ভালো উত্তর দেখতে এমন" : "A stronger answer"}</p><p className="mi-model">{a.feedback?.improved_answer || a.model}</p></>}
              </div>
            ))}
          </div>
        ))}
      </section>
      <div className="mi-row end">
        <button className="mi-btn ghost" onClick={onClose}>{L ? "বন্ধ" : "Close"}</button>
        <button className="mi-btn" onClick={onAgain}>↻ {L ? "আবার চেষ্টা (নতুন প্রশ্ন)" : "Try again — new questions"}</button>
      </div>
    </div>
  );
}

/**
 * Full-screen timed mock interview. `start` = request body for POST /api/career/mock/ (job fields or {kit_id}),
 * or `resume` = an existing session id.
 */
export default function MockInterview({ start, resumeId, cfg: cfg0, L, onClose, onFinished }) {
  const [s, setS] = useState(null);
  const [phase, setPhase] = useState(resumeId ? "load" : "intro"); // intro → count → play → round2 → done
  const [busy, setBusy] = useState(false);
  const [flash, setFlash] = useState(null);
  const [res, setRes] = useState(null);
  const cfg = s?.config || cfg0 || { mcq_seconds: 4, mcq_count: 8, think_seconds: 4, answer_seconds: 60, open_count: 3 };

  useEffect(() => {
    document.body.classList.add("mi-lock");
    return () => document.body.classList.remove("mi-lock");
  }, []);
  useEffect(() => {
    if (!resumeId) return;
    api(`/api/career/mock/${resumeId}/`).then((d) => { setS(d); setPhase(d.stage === "done" ? "done" : "play"); if (d.stage !== "done" && !d.question) next(d.id); })
      .catch((e) => { toast(e.message); onClose(); });
  }, [resumeId]);
  useEffect(() => {
    const esc = (e) => { if (e.key === "Escape" && (phase === "intro" || phase === "done")) onClose(); };
    addEventListener("keydown", esc);
    return () => removeEventListener("keydown", esc);
  }, [phase]);

  const next = async (id = s?.id) => {
    try {
      const d = await api(`/api/career/mock/${id}/next/`, { method: "POST", body: {} });
      setFlash(null); setRes(null);
      if (d.stage === "done") { setS(d); setPhase("done"); onFinished?.(d); return; }
      if (s?.stage === "mcq" && d.stage === "open") { setS(d); setPhase("round2"); return; }
      setS(d);
    } catch (e) { toast(e.message); }
  };
  const create = async () => {
    setBusy(true);
    try { const d = await api("/api/career/mock/", { method: "POST", body: start }); setS(d); setPhase("count"); }
    catch (e) { toast(e.message); } finally { setBusy(false); }
  };
  const answerMcq = async (choice) => {
    try {
      const d = await api(`/api/career/mock/${s.id}/answer/`, { method: "POST", body: { id: s.question.id, choice } });
      setFlash(d.result);
      setTimeout(() => next(), d.result.correct ? 650 : 1500);
    } catch (e) { if (e.status === 409) next(); else toast(e.message); }
  };
  const answerOpen = async (text, start_seconds) => {
    try {
      const d = await api(`/api/career/mock/${s.id}/answer/`, { method: "POST", body: { id: s.question.id, text, start_seconds } });
      setRes(d.result); setS((x) => ({ ...x, progress: d.progress }));
    } catch (e) { if (e.status === 409) next(); else toast(e.message); }
  };
  const again = () => { setS(null); setPhase("intro"); };

  return createPortal(
    <div className="mi-stage" role="dialog" aria-modal="true" aria-label={L ? "মক ইন্টারভিউ" : "Mock interview"}>
      <div className="mi-glow" aria-hidden="true" />
      <header className="mi-bar-top">
        <span>✦ {L ? "মক ইন্টারভিউ" : "Mock interview"}{s?.job_title ? ` · ${s.job_title}` : ""}</span>
        {phase === "play" && s && <span className="mi-round-tag">{s.stage === "mcq" ? (L ? "রাউন্ড ১ · র‍্যাপিড-ফায়ার" : "Round 1 · Rapid-fire") : (L ? "রাউন্ড ২ · ইন্টারভিউ" : "Round 2 · Interview")}</span>}
        <button className="mi-x" onClick={() => { if (phase === "play" && !window.confirm(L ? "মক ইন্টারভিউ ছেড়ে যাবে? পরে আবার শুরু করতে পারবে।" : "Leave the mock interview? You can start again later.")) return; onClose(); }} aria-label="Close">✕</button>
      </header>
      <main className="mi-main">
        {phase === "intro" && <Intro cfg={cfg} L={L} busy={busy} onStart={create} job={start?.job_title || (L ? "তোমার জব" : "Your job")} />}
        {phase === "count" && <Countdown L={L} title={L ? "রাউন্ড ১ · র‍্যাপিড-ফায়ার" : "Round 1 · Rapid-fire"} onDone={() => { setPhase("play"); next(); }} />}
        {phase === "round2" && <Countdown L={L} title={L ? `রাউন্ড ২ · ${cfg.think_seconds} সেকেন্ডে উত্তর শুরু করো` : `Round 2 · start answering within ${cfg.think_seconds}s`} onDone={() => setPhase("play")} />}
        {(phase === "play" || phase === "load") && s?.question && (s.question.kind === "mcq"
          ? <Mcq key={s.question.id} q={s.question} cfg={cfg} L={L} progress={s.progress} flash={flash} onAnswer={answerMcq} />
          : <Open key={s.question.id} q={s.question} cfg={cfg} L={L} progress={s.progress} result={res} onSubmit={answerOpen} onNext={() => next()} />)}
        {phase === "done" && s?.report && <Report s={s} L={L} onAgain={again} onClose={onClose} />}
      </main>
    </div>,
    document.body,  // outside the page: no transformed parent, above the nav and every floating widget
  );
}
