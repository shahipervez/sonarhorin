// Talks to the "Sonarhorin Apply" Chrome extension (repo: extension/) through window.postMessage.
// The extension opens the company's application form, fills it and attaches the CV; the candidate presses Submit.
import { useEffect, useState } from "react";
import { api } from "../api";

let version = null;
const listeners = new Set();
const opened = new Map(); // application id → resolve()

function onMessage(e) {
  if (e.source !== window || !e.data || e.data.source !== "sonarhorin-ext") return;
  const d = e.data;
  if (d.type === "READY") {
    if (version !== d.version) { version = d.version; listeners.forEach((f) => f({ type: "ready" })); }
  } else if (d.type === "OPENED") {
    const r = opened.get(d.id);
    if (r) { opened.delete(d.id); r(d); }
  } else if (d.type === "SUBMITTED" && Array.isArray(d.ids)) {
    markDone(d.ids);
  }
}

async function markDone(ids) {
  const ok = [];
  for (const id of ids) {
    try { await api(`/api/jobs/applications/${id}/done/`, { method: "POST" }); ok.push(id); }
    catch (x) { if (x.status === 400 || x.status === 404) ok.push(id); } // already done / not ours / logged out later → stop retrying only if final
  }
  if (ok.length) window.postMessage({ source: "sonarhorin-page", type: "ACK", ids: ok }, location.origin);
  listeners.forEach((f) => f({ type: "submitted", ids: ok }));
}

if (typeof window !== "undefined") {
  window.addEventListener("message", onMessage);
  window.postMessage({ source: "sonarhorin-page", type: "PING" }, location.origin);
}

/** Re-ask the extension (it also answers with any applications submitted while this page was closed). */
export function pingExtension() {
  window.postMessage({ source: "sonarhorin-page", type: "PING" }, location.origin);
}

/** [installedVersion | null, lastEvent] — re-renders when the extension appears or reports a submission. */
export function useApplyExtension() {
  const [v, setV] = useState(version);
  const [ev, setEv] = useState(null);
  useEffect(() => {
    const f = (e) => { setV(version); setEv({ ...e, at: Date.now() }); };
    listeners.add(f);
    pingExtension();
    const t = setTimeout(() => setV(version), 400);
    return () => { listeners.delete(f); clearTimeout(t); };
  }, []);
  return [v, ev];
}

/** Fetch the autofill packet for an application and let the extension open + fill the company's form. */
export async function applyWithExtension(appId) {
  const packet = await api(`/api/jobs/applications/${appId}/autofill/`);
  const res = new Promise((resolve) => {
    opened.set(appId, resolve);
    setTimeout(() => { if (opened.delete(appId)) resolve({ ok: false, error: "The extension didn't answer." }); }, 5000);
  });
  window.postMessage({ source: "sonarhorin-page", type: "APPLY", packet }, location.origin);
  const r = await res;
  if (!r.ok) throw new Error(r.error || "Couldn't open the company form.");
  return packet;
}
