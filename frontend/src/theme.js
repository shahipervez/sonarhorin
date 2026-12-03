// Every colour the admin can change from the dashboard. Each token is a CSS variable in a scope.
// The same list lives in backend/apps/console/theme.py (validation) — keep them in sync.
export const THEME_TOKENS = [
  // group, key, css var, scope, label, default
  ["Brand", "primary", "--green", ":root", "Primary — buttons, links, highlights", "#4B2FD6"],
  ["Brand", "secondary", "--green2", ":root", "Secondary — hover, second highlight", "#6B4EFF"],
  ["Brand", "accent", "--lime", ":root", "Accent — badges, stars, yellow buttons", "#FFC23D"],
  ["Brand", "gold", "--gold", ":root", "Gold", "#FFB627"],
  ["Brand", "violet", "--violet", ":root", "Violet (gradient start)", "#6B4EFF"],
  ["Brand", "pink", "--pink", ":root", "Pink (gradient middle)", "#FF4F9A"],
  ["Brand", "coral", "--coral", ":root", "Coral", "#FF6B4A"],
  ["Brand", "sky", "--sky", ":root", "Sky blue", "#3DA5FF"],
  ["Brand", "danger", "--red", ":root", "Danger / errors", "#FF4D5E"],
  ["Page", "background", "--bg", ":root", "Page background", "#FAF7F1"],
  ["Page", "card", "--card", ":root", "Cards & panels", "#FFFFFF"],
  ["Page", "heading", "--ink", ":root", "Headings & main text", "#12101C"],
  ["Page", "text", "--ink2", ":root", "Body text", "#2E2B3A"],
  ["Page", "muted", "--muted", ":root", "Muted / secondary text", "#5F5A6E"],
  ["Page", "border", "--line", ":root", "Borders & dividers", "#E4DED3"],
  ["Top bar", "navBg", "--nav-bg", ":root", "Top bar background (after scrolling)", "#F6F5F0"],
  ["Top bar", "navPill", "--nav-pill", ":root", "Menu pill background", "#FFFFFF"],
  ["Top bar", "signin", "--signin", ":root", "Sign-in / profile button", "#12101C"],
  ["Startup page", "scBg", "--sc-bg", ".sc-page", "Background", "#EEEDF4"],
  ["Startup page", "scCard", "--sc-card", ".sc-page", "Cards", "#FBFBFE"],
  ["Startup page", "scNavy", "--sc-navy", ".sc-page", "Headings (navy)", "#12164D"],
  ["Startup page", "scPink", "--sc-pink", ".sc-page", "Main colour (pink)", "#E23FB8"],
  ["Startup page", "scCoral", "--sc-coral", ".sc-page", "Second colour (coral)", "#F2603F"],
  ["CV Studio & Coach (dark pages)", "cxBg", "--bg", ".cx-page", "Background", "#0B0A12"],
  ["CV Studio & Coach (dark pages)", "cxFg", "--fg", ".cx-page", "Text", "#F6F1E7"],
  ["CV Studio & Coach (dark pages)", "cxGold", "--gold", ".cx-page", "Gold highlight", "#FFC23D"],
  ["CV Studio & Coach (dark pages)", "cxVio", "--vio", ".cx-page", "Violet highlight", "#8B6CFF"],
];

export const THEME_PRESETS = {
  "Sonarhorin (default)": {},
  "Ocean": { primary: "#0A66C2", secondary: "#2D8CFF", accent: "#FFC23D", violet: "#2D8CFF", pink: "#00B4D8", gold: "#90E0EF", background: "#F4F8FB", border: "#DCE6EF" },
  "Forest": { primary: "#0F766E", secondary: "#14B8A6", accent: "#FACC15", violet: "#0F766E", pink: "#22C55E", gold: "#FACC15", background: "#F5F8F4", border: "#DDE7DC" },
  "Sunset": { primary: "#C2410C", secondary: "#EA580C", accent: "#FDE047", violet: "#EA580C", pink: "#E11D48", gold: "#F59E0B", background: "#FFF8F2", border: "#F1DFD0" },
  "Royal": { primary: "#7C3AED", secondary: "#A855F7", accent: "#F59E0B", violet: "#7C3AED", pink: "#DB2777", gold: "#F59E0B", background: "#F9F7FE", border: "#E7E1F5" },
  "Bangladesh": { primary: "#006A4E", secondary: "#0B8A64", accent: "#F42A41", violet: "#006A4E", pink: "#F42A41", gold: "#F4B400", background: "#F6FAF7", border: "#DCE9E1" },
};

const HEX = /^#[0-9A-Fa-f]{6}$/;

/** CSS text for a theme dict: only known tokens, only #RRGGBB values (nothing else can get into the page). */
export function themeCss(theme = {}) {
  const scopes = {};
  for (const [, key, v, scope] of THEME_TOKENS) {
    const val = theme[key];
    if (val && HEX.test(val)) (scopes[scope] ||= []).push(`${v}:${val}`);
  }
  if (scopes[":root"] && (theme.violet || theme.pink || theme.gold)) {
    const g = (k, d) => (HEX.test(theme[k] || "") ? theme[k] : d);
    scopes[":root"].push(`--grad:linear-gradient(110deg,${g("violet", "#6B4EFF")} 0%,${g("pink", "#FF4F9A")} 52%,${g("gold", "#FFB627")} 100%)`);
  }
  return Object.entries(scopes).map(([sel, decl]) => `${sel === ":root" ? "html:root" : `html ${sel}`}{${decl.join(";")}}`).join("\n");
}

export function applyTheme(theme) {
  let el = document.getElementById("site-theme");
  if (!el) { el = document.createElement("style"); el.id = "site-theme"; document.head.appendChild(el); }
  el.textContent = themeCss(theme);
}
