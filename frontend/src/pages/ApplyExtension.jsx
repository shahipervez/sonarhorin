import { Link } from "react-router-dom";
import { useApplyExtension } from "../components/applyExtension";
import { useLang } from "../i18n";

/** /apply-extension — install the "Sonarhorin Apply" Chrome extension (fills company career-portal forms). */
export default function ApplyExtension() {
  const [lang] = useLang();
  const L = lang === "bn";
  const [ext] = useApplyExtension();
  const steps = L
    ? [
        ["নিচের বাটন থেকে ZIP নামাও, তারপর আনজিপ করো।", "একটা “sonarhorin-apply” ফোল্ডার পাবে।"],
        ["Chrome-এ chrome://extensions খোলো।", "ডান উপরে Developer mode চালু করো।"],
        ["Load unpacked চাপো → “sonarhorin-apply” ফোল্ডারটা বেছে নাও।", "Chrome, Edge, Brave — সবগুলোতে চলে।"],
        ["এই পেজটা রিলোড করো।", "উপরে “ইনস্টল হয়েছে ✓” দেখাবে।"],
      ]
    : [
        ["Download the ZIP below and unzip it.", "You get a “sonarhorin-apply” folder."],
        ["In Chrome open chrome://extensions.", "Switch on Developer mode (top right)."],
        ["Press Load unpacked → pick the “sonarhorin-apply” folder.", "Works in Chrome, Edge and Brave."],
        ["Reload this page.", "The badge above turns to “Installed ✓”."],
      ];
  return (
    <div className="page">
      <div className="wrap narrow ext-page">
        <span className={`ext-badge ${ext ? "on" : ""}`}>
          {ext ? (L ? `✓ ইনস্টল হয়েছে (v${ext})` : `✓ Installed (v${ext})`) : (L ? "এখনও ইনস্টল হয়নি" : "Not installed yet")}
        </span>
        <h1 className="h2">{L ? "Sonarhorin Apply — কোম্পানির ফর্ম এক ক্লিকে" : "Sonarhorin Apply — company forms in one click"}</h1>
        <p className="lead">
          {L
            ? "অনেক কোম্পানি শুধু নিজের ওয়েবসাইটের ফর্মে আবেদন নেয়। Sonarhorin-এ Apply চাপলে এই এক্সটেনশন ফর্মটা খুলবে, তোমার নাম, ইমেইল, ফোন, ভার্সিটি, CGPA, লিংক আর কভার লেটার বসাবে, সিভি অ্যাটাচ করবে। তুমি দেখে Submit চাপবে — আবেদনটা Sonarhorin-এ “জমা হয়েছে” হিসেবে উঠে যাবে।"
            : "Many companies only take applications through the form on their own site. Press Apply on Sonarhorin and this extension opens that form, types in your name, email, phone, university, CGPA, links and cover letter, and attaches your CV. You check it and press Submit — Sonarhorin records it as applied."}
        </p>
        <ol className="ext-steps-list">
          {steps.map(([a, b], i) => (
            <li key={i}><b>{a}</b><span>{b}</span></li>
          ))}
        </ol>
        <a className="btn btn-lime" href="/sonarhorin-apply.zip" download>
          ⬇ {L ? "এক্সটেনশন নামাও (ZIP)" : "Download the extension (ZIP)"}
        </a>
        <div className="ext-safe">
          <b>{L ? "তোমার তথ্য নিরাপদ" : "Your data stays yours"}</b>
          <ul>
            <li>{L ? "এক্সটেনশন কখনো নিজে Submit চাপে না — শেষ ক্লিক সবসময় তোমার।" : "It never presses Submit — the last click is always yours."}</li>
            <li>{L ? "তথ্য শুধু সেই ট্যাবে থাকে যেটা Sonarhorin খুলেছে, ৪ ঘণ্টা পর মুছে যায়।" : "Your details live only in the tab Sonarhorin opened, and are dropped after 4 hours."}</li>
            <li>{L ? "আগে থেকে লেখা ঘর কখনো বদলায় না; পাসওয়ার্ড, ক্যাপচা, বেতনের ঘর ছোঁয় না।" : "It never overwrites what's already typed, and skips password, captcha and salary boxes."}</li>
          </ul>
        </div>
        <p className="small muted">
          <Link className="link" to="/jobs">{L ? "← জবে ফিরে যাও" : "← Back to jobs"}</Link>
        </p>
      </div>
    </div>
  );
}
