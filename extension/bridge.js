// Sonarhorin Apply — runs only on Sonarhorin's own pages. Talks to the page with window.postMessage.
// It never sends profile data back to the page: the page only learns "installed" and "these applications were submitted".
(() => {
  const VERSION = chrome.runtime.getManifest().version;
  const post = (m) => window.postMessage({ source: "sonarhorin-ext", version: VERSION, ...m }, location.origin);

  async function deliverSubmitted() {
    const got = await chrome.storage.local.get("submitted");
    const ids = (got.submitted || []).filter((s) => s.origin === location.origin).map((s) => s.id);
    if (ids.length) post({ type: "SUBMITTED", ids });
  }

  window.addEventListener("message", (e) => {
    if (e.source !== window || !e.data || e.data.source !== "sonarhorin-page") return;
    const d = e.data;
    if (d.type === "PING") { post({ type: "READY" }); deliverSubmitted(); }
    else if (d.type === "APPLY") {
      chrome.runtime.sendMessage({ type: "apply", packet: d.packet }, (r) => {
        post({ type: "OPENED", ok: !!(r && r.ok), id: d.packet && d.packet.application_id, error: (r && r.error) || chrome.runtime.lastError?.message || "" });
      });
    } else if (d.type === "ACK" && Array.isArray(d.ids)) chrome.runtime.sendMessage({ type: "ack", ids: d.ids });
  });

  chrome.storage.onChanged.addListener((changes, area) => { if (area === "local" && changes.submitted) deliverSubmitted(); });
  post({ type: "READY" });
  document.addEventListener("DOMContentLoaded", () => { post({ type: "READY" }); deliverSubmitted(); });
})();
