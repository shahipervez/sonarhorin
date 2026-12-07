// Sonarhorin Apply — runs in every frame of every page, but does nothing unless Sonarhorin opened this tab
// for an application. Then: a small panel (top frame) → "Fill the form" → each frame fills its own fields
// and attaches the CV. The candidate reviews and presses the company's Submit button themselves.
(() => {
  if (window.__sonarhorinFill) return;
  window.__sonarhorinFill = true;
  const M = globalThis.SonarhorinMatch;
  const TOP = window === window.top;
  let packet = null;
  let filledHere = false;
  let watchingSubmit = false;

  const send = (m) => new Promise((res) => { try { chrome.runtime.sendMessage(m, (r) => { void chrome.runtime.lastError; res(r); }); } catch { res(null); } });

  // ---------------------------------------------------------------- filling
  function setValue(el, value) {
    const proto = el.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    const setter = Object.getOwnPropertyDescriptor(proto, "value").set; // React/Vue keep their own copy of value
    el.focus({ preventScroll: true });
    setter.call(el, value);
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
    el.dispatchEvent(new Event("blur", { bubbles: true }));
  }

  function pickOption(sel, value) {
    const v = String(value).toLowerCase();
    const opt = [...sel.options].find((o) => o.value && (o.text.toLowerCase() === v || o.value.toLowerCase() === v))
      || (v.length > 3 && [...sel.options].find((o) => o.value && o.text.toLowerCase().includes(v)));
    if (!opt) return false;
    sel.value = opt.value;
    sel.dispatchEvent(new Event("input", { bubbles: true }));
    sel.dispatchEvent(new Event("change", { bubbles: true }));
    return true;
  }

  function attachCv(input, cv) {
    if (!cv || !cv.b64 || (input.files && input.files.length)) return false;
    const bin = atob(cv.b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const dt = new DataTransfer();
    dt.items.add(new File([bytes], cv.name, { type: cv.type }));
    input.files = dt.files;
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
    return true;
  }

  function fillHere() {
    if (!packet) return { filled: [], cv: false };
    const f = packet.fields || {};
    const filled = [];
    let cv = false;
    const cvForms = new Set(); // one CV per form
    for (const { el, field } of M.scan(document)) {
      if (field === "cv") {
        if (!cvForms.has(el.form) && attachCv(el, packet.cv)) { cv = true; cvForms.add(el.form); mark(el); }
        continue;
      }
      const value = f[field];
      if (!value) continue;
      if (el.tagName === "SELECT") { if (pickOption(el, value)) { filled.push(field); mark(el); } continue; }
      if (el.value && el.value.trim()) continue; // never overwrite what's already there
      setValue(el, String(value));
      filled.push(field);
      mark(el);
    }
    if (filled.length || cv) { filledHere = true; watchSubmit(); }
    return { filled, cv };
  }

  function mark(el) { el.style.outline = "2px solid #1F7A4D"; el.style.outlineOffset = "1px"; }

  // ---------------------------------------------------------------- after the candidate presses Submit
  const SUCCESS = /thank(s| you) for (applying|your application|your interest)|application (has been |was )?(submitted|received|sent)|we('ve| have) received your application|successfully (submitted|applied)|your application is (in|complete)/i;
  function watchSubmit() {
    if (watchingSubmit) return;
    watchingSubmit = true;
    let armed = 0;
    const arm = () => { armed = Date.now(); };
    document.addEventListener("submit", arm, true);
    document.addEventListener("click", (e) => {
      const b = e.target.closest && e.target.closest("button, input[type=submit], a[role=button], [role=button]");
      if (b && /submit|apply|send/i.test(b.innerText || b.value || b.getAttribute("aria-label") || "")) arm();
    }, true);
    const check = () => {
      if (armed && Date.now() - armed < 120000 && SUCCESS.test(document.body ? document.body.innerText.slice(0, 20000) : "")) {
        send({ type: "submitted" });
        obs.disconnect();
      }
    };
    const obs = new MutationObserver(() => { clearTimeout(check.t); check.t = setTimeout(check, 400); });
    obs.observe(document.documentElement, { childList: true, subtree: true, characterData: true });
  }

  // ---------------------------------------------------------------- panel (top frame only)
  let panel = null;
  const frames = {}; // frameId → {count, filled}
  function ui() {
    if (panel || !TOP) return panel;
    const host = document.createElement("div");
    host.id = "sonarhorin-apply";
    host.style.cssText = "all:initial;position:fixed;z-index:2147483647;right:18px;bottom:18px";
    const sh = host.attachShadow({ mode: "closed" });
    sh.innerHTML = `
      <style>
        .p{font:14px/1.4 system-ui,-apple-system,"Segoe UI",sans-serif;width:300px;background:#14141F;color:#F6F1E3;border-radius:16px;
           box-shadow:0 12px 40px rgba(0,0,0,.35);padding:14px 14px 12px;border:1px solid #2a2a3a}
        .h{display:flex;align-items:center;gap:8px;margin-bottom:6px}.h img{width:22px;height:22px}.h b{flex:1;font-size:14px}
        .x{background:none;border:0;color:#9a96a8;font-size:18px;cursor:pointer;line-height:1}
        .j{font-size:12px;color:#bdb7c9;margin-bottom:10px}.s{font-size:12.5px;color:#d9d3e6;margin:8px 0 0;min-height:18px}
        button.go{width:100%;border:0;border-radius:10px;padding:10px 12px;font:600 14px system-ui;cursor:pointer;background:#E8B84A;color:#14141F}
        button.go:disabled{opacity:.55;cursor:default}
        button.done{width:100%;margin-top:8px;border:1px solid #3a3a4c;border-radius:10px;padding:8px 12px;background:transparent;color:#F6F1E3;cursor:pointer;font:500 13px system-ui}
        .ok{color:#7BE0A6}
      </style>
      <div class="p" role="dialog" aria-label="Sonarhorin Apply">
        <div class="h"><img alt="" src="${chrome.runtime.getURL("icons/icon48.png")}"><b>Sonarhorin Apply</b><button class="x" title="Hide">×</button></div>
        <div class="j"></div>
        <button class="go">Fill the form with my profile</button>
        <div class="s" aria-live="polite"></div>
        <button class="done">I've submitted it</button>
      </div>`;
    const $ = (s) => sh.querySelector(s);
    $(".j").textContent = `${packet.job} · ${packet.company}`;
    $(".x").onclick = () => host.remove();
    $(".go").onclick = async () => {
      $(".go").disabled = true;
      const r = fillHere();
      frames[0] = { ...frames[0], filled: r };
      await send({ type: "fillAll" }); // iframes (Greenhouse/Lever embeds) fill their own fields
      setTimeout(render, 700);
      setTimeout(() => { $(".go").disabled = false; }, 1500);
    };
    $(".done").onclick = () => send({ type: "submitted" });
    panel = { host, $, sh };
    (document.body || document.documentElement).appendChild(host);
    render();
    return panel;
  }

  function render(done) {
    if (!panel) return;
    const { $ } = panel;
    if (done) {
      $(".s").innerHTML = '<span class="ok">✓ Submitted — marked as applied on Sonarhorin.</span>';
      $(".go").style.display = "none"; $(".done").style.display = "none";
      return;
    }
    const all = Object.values(frames);
    const found = all.reduce((n, f) => n + (f.count || 0), 0);
    const filled = all.flatMap((f) => (f.filled && f.filled.filled) || []);
    const cv = all.some((f) => f.filled && f.filled.cv);
    if (filled.length || cv) {
      $(".s").textContent = `Filled ${filled.length} field${filled.length === 1 ? "" : "s"}${cv ? " + attached your CV" : ""}. Check the form, answer any other questions, then press the company's Submit button.`;
    } else if (all.some((f) => f.filled)) {
      $(".s").textContent = "Nothing to fill here yet. Open the company's application form (their Apply button), then press Fill again.";
    } else {
      $(".s").textContent = found ? `Form found (${found} fields I can fill).` : "Open the company's application form (their Apply button) — then press Fill.";
    }
  }

  // ---------------------------------------------------------------- messages
  chrome.runtime.onMessage.addListener((m) => {
    if (!packet) return;
    if (m.type === "fill" && !TOP) send({ type: "filled", filled: fillHere() });
    else if (TOP && (m.type === "formFound" || m.type === "filled")) {
      frames[m.frameId] = { ...frames[m.frameId], ...(m.type === "formFound" ? { count: m.count } : { filled: m.filled }) };
      render();
    } else if (TOP && m.type === "submittedOk") render(true);
  });

  function reportForm() {
    const n = M.scan(document).length;
    if (TOP) { frames[0] = { ...frames[0], count: n }; render(); } else if (n) send({ type: "formFound", count: n });
  }

  (async () => {
    const r = await send({ type: "getPacket" });
    if (!r || !r.packet) return;
    packet = r.packet;
    if (TOP) { ui(); if (r.done) render(true); }
    reportForm();
    // single-page apps (SmartRecruiters, Workable, Factorial…) draw the form later
    let t;
    new MutationObserver(() => { clearTimeout(t); t = setTimeout(reportForm, 600); })
      .observe(document.documentElement, { childList: true, subtree: true });
  })();

  globalThis.__sonarhorinTest = { fillHere, setPacket: (p) => { packet = p; } };
})();
