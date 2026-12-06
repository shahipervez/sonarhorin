import { useEffect, useState } from "react";

/**
 * The company's real logo: our stored copy (or the logo in its own site header), then its own site icons
 * (apple-touch-icon, favicon). Tiny icons (< 24px) are skipped. Returns [src, onError, onLoad]; src "" → show initials.
 */
export function useLogo(company) {
  const list = [company?.logo, ...(company?.logo_fallbacks || [])].filter(Boolean);
  const key = `${company?.slug}|${list.join("|")}`;
  const [i, setI] = useState(0);
  useEffect(() => setI(0), [key]);
  const next = () => setI((x) => x + 1);
  const onLoad = (e) => { if (e.currentTarget.naturalWidth && e.currentTarget.naturalWidth < 24) next(); };
  return [list[i] || "", next, onLoad];
}
