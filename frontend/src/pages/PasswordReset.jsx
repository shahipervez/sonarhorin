import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import { useLang } from "../i18n";
import "../styles/password-reset.css";

/** /forgot-password — ask for a reset link by email. */
export function ForgotPassword() {
  const [lang] = useLang();
  const bn = lang === "bn";
  const [email, setEmail] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault(); setErr(""); setBusy(true);
    try { setMsg((await api("/api/auth/password/forgot/", { method: "POST", body: { email } })).detail); }
    catch (x) { setErr(x.message); } finally { setBusy(false); }
  };
  return (
    <main className="pr-page">
      <form className="pr-card" onSubmit={submit}>
        <h1>{bn ? "পাসওয়ার্ড ভুলে গেছো?" : "Forgot your password?"}</h1>
        {msg ? (
          <>
            <p className="pr-ok">✉️ {msg}</p>
            <p className="pr-note">{bn ? "লিংকটা ২৪ ঘণ্টা কাজ করবে, একবারই।" : "The link works once and expires in 24 hours."}</p>
          </>
        ) : (
          <>
            <p className="pr-note">{bn ? "যে ইমেইল দিয়ে অ্যাকাউন্ট খুলেছো সেটা দাও — রিসেট লিংক পাঠাবো।" : "Enter the email you signed up with and we'll send you a reset link."}</p>
            <label>Email<input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" /></label>
            {err && <p className="pr-err">{err}</p>}
            <button className="btn btn-ink" disabled={busy}>{busy ? "…" : bn ? "রিসেট লিংক পাঠাও" : "Send reset link"}</button>
            <p className="pr-note small">{bn ? "ফোন নম্বর দিয়ে খুলেছো? সাপোর্টে মেসেজ দাও — অ্যাডমিন তোমাকে একটা রিসেট লিংক পাঠাবে।" : "Signed up with a phone number? Message support — an admin can send you a reset link."}</p>
          </>
        )}
        <Link to="/login" className="pr-back">← {bn ? "সাইন ইনে ফিরে যাও" : "Back to sign in"}</Link>
      </form>
    </main>
  );
}

/** /reset-password/:uid/:token — choose a new password from the emailed link. */
export function ResetPassword() {
  const { uid, token } = useParams();
  const nav = useNavigate();
  const [lang] = useLang();
  const bn = lang === "bn";
  const [p1, setP1] = useState("");
  const [p2, setP2] = useState("");
  const [show, setShow] = useState(false);
  const [err, setErr] = useState("");
  const [done, setDone] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault(); setErr("");
    if (p1 !== p2) return setErr(bn ? "দুটো পাসওয়ার্ড মিলছে না।" : "The two passwords don't match.");
    setBusy(true);
    try {
      setDone((await api("/api/auth/password/reset/", { method: "POST", body: { uid, token, new_password: p1 } })).detail);
      setTimeout(() => nav("/login"), 2500);
    } catch (x) { setErr(x.message); } finally { setBusy(false); }
  };
  return (
    <main className="pr-page">
      <form className="pr-card" onSubmit={submit}>
        <h1>{bn ? "নতুন পাসওয়ার্ড দাও" : "Choose a new password"}</h1>
        {done ? <p className="pr-ok">✓ {done}</p> : (
          <>
            <label>{bn ? "নতুন পাসওয়ার্ড" : "New password"}<input type={show ? "text" : "password"} required minLength={8} autoComplete="new-password" value={p1} onChange={(e) => setP1(e.target.value)} /></label>
            <label>{bn ? "আবার লেখো" : "Repeat it"}<input type={show ? "text" : "password"} required autoComplete="new-password" value={p2} onChange={(e) => setP2(e.target.value)} /></label>
            <label className="pr-check"><input type="checkbox" checked={show} onChange={(e) => setShow(e.target.checked)} /> {bn ? "পাসওয়ার্ড দেখাও" : "Show passwords"}</label>
            <p className="pr-note small">{bn ? "কমপক্ষে ৮ অক্ষর, খুব কমন বা শুধু সংখ্যা চলবে না।" : "At least 8 characters; not too common and not only numbers."}</p>
            {err && <p className="pr-err">{err} {/invalid|expired/i.test(err) && <Link to="/forgot-password">{bn ? "নতুন লিংক চাও" : "Get a new link"}</Link>}</p>}
            <button className="btn btn-ink" disabled={busy}>{busy ? "…" : bn ? "পাসওয়ার্ড বদলাও" : "Change password"}</button>
          </>
        )}
        <Link to="/login" className="pr-back">← {bn ? "সাইন ইন" : "Sign in"}</Link>
      </form>
    </main>
  );
}
