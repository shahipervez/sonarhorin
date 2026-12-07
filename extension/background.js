// Sonarhorin Apply — background service worker.
// Keeps the candidate's packet only for the company tab that Sonarhorin opened (and tabs that tab opens),
// in session storage (gone when the browser closes, or after 4 hours).
const TTL_MS = 4 * 60 * 60 * 1000;
const key = (tabId) => `tab:${tabId}`;

async function getEntry(tabId) {
  const k = key(tabId);
  const got = await chrome.storage.session.get(k);
  const e = got[k];
  if (!e) return null;
  if (Date.now() - e.at > TTL_MS) { await chrome.storage.session.remove(k); return null; }
  return e;
}

function validUrl(u) {
  try { const x = new URL(u); return x.protocol === "https:" || x.protocol === "http:"; } catch { return false; }
}

async function recordSubmitted(entry) {
  const got = await chrome.storage.local.get("submitted");
  const list = (got.submitted || []).filter((s) => s.id !== entry.packet.application_id);
  list.push({ id: entry.packet.application_id, origin: entry.origin, at: Date.now() });
  await chrome.storage.local.set({ submitted: list.slice(-50) });
}

chrome.runtime.onMessage.addListener((msg, sender, reply) => {
  const tabId = sender.tab && sender.tab.id;
  (async () => {
    switch (msg && msg.type) {
      case "apply": { // from bridge.js on a Sonarhorin page
        const p = msg.packet;
        if (!p || !validUrl(p.apply_url) || !p.application_id) return reply({ ok: false, error: "bad packet" });
        const origin = new URL(sender.url).origin;
        const tab = await chrome.tabs.create({ url: p.apply_url, openerTabId: tabId, active: true });
        await chrome.storage.session.set({ [key(tab.id)]: { packet: p, origin, at: Date.now(), done: false } });
        return reply({ ok: true });
      }
      case "getPacket": { // from fill.js in any frame of a tab
        const e = tabId != null ? await getEntry(tabId) : null;
        return reply(e ? { packet: e.packet, done: e.done, top: sender.frameId === 0 } : null);
      }
      case "formFound": case "filled": // a frame reports → tell the panel in the top frame
        if (tabId != null) chrome.tabs.sendMessage(tabId, { ...msg, frameId: sender.frameId }, { frameId: 0 }).catch(() => {});
        return reply({ ok: true });
      case "fillAll": // the panel's button → every frame fills its own fields
        if (tabId != null) chrome.tabs.sendMessage(tabId, { type: "fill" }).catch(() => {});
        return reply({ ok: true });
      case "submitted": {
        const e = tabId != null ? await getEntry(tabId) : null;
        if (!e || e.done) return reply({ ok: false });
        e.done = true;
        await chrome.storage.session.set({ [key(tabId)]: e });
        await recordSubmitted(e);
        chrome.tabs.sendMessage(tabId, { type: "submittedOk" }, { frameId: 0 }).catch(() => {});
        return reply({ ok: true });
      }
      case "ack": { // Sonarhorin recorded these applications as done
        const got = await chrome.storage.local.get("submitted");
        await chrome.storage.local.set({ submitted: (got.submitted || []).filter((s) => !(msg.ids || []).includes(s.id)) });
        return reply({ ok: true });
      }
      default:
        return reply(null);
    }
  })();
  return true; // async reply
});

// The company page opened "Apply" in a new tab → that tab gets the same packet.
chrome.tabs.onCreated.addListener(async (tab) => {
  if (tab.openerTabId == null) return;
  const e = await getEntry(tab.openerTabId);
  if (e && !e.done) await chrome.storage.session.set({ [key(tab.id)]: { ...e, at: Date.now() } });
});

chrome.tabs.onRemoved.addListener((tabId) => { chrome.storage.session.remove(key(tabId)); });
