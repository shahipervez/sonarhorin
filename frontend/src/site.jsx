import { createContext, useContext, useEffect, useState } from "react";
import { api } from "./api";
import { applyTheme } from "./theme";

/** Site-wide settings the admin edits in the control panel: brand colours + an announcement bar. */
const SiteCtx = createContext({ settings: null, reload: () => {} });
const DEFAULTS = { primary_color: "#4B2FD6", secondary_color: "#6B4EFF", accent_color: "#FFC23D", announcement: "", announcement_link: "", allow_employer_signup: true };

/** Applies every colour the admin set (theme tokens; older servers only send the three brand colours). */
export function applyColors(s) {
  applyTheme(s?.theme || { primary: s?.primary_color, secondary: s?.secondary_color, accent: s?.accent_color });
}

export function SiteProvider({ children }) {
  const [settings, setSettings] = useState(DEFAULTS);
  const reload = () => api("/api/console/site/").then((s) => { setSettings(s); applyColors(s); }).catch(() => {});
  useEffect(() => { reload(); }, []);
  return <SiteCtx.Provider value={{ settings, reload }}>{children}</SiteCtx.Provider>;
}
export const useSite = () => useContext(SiteCtx);

export function AnnouncementBar() {
  const { settings } = useSite();
  const [hidden, setHidden] = useState(false);
  const on = Boolean(settings?.announcement) && !hidden;
  useEffect(() => {  // the nav is fixed to the top — move it (and the page) down while the bar shows
    document.body.classList.toggle("has-announce", on);
    return () => document.body.classList.remove("has-announce");
  }, [on]);
  if (!on) return null;
  const safe = /^https?:\/\//i.test(settings.announcement_link || "") ? settings.announcement_link : "";
  return (
    <div className="site-announce" role="status">
      <span>📣 {settings.announcement}</span>
      {safe && <a href={safe} target="_blank" rel="noopener noreferrer">Learn more →</a>}
      <button type="button" onClick={() => setHidden(true)} aria-label="Dismiss">✕</button>
    </div>
  );
}
