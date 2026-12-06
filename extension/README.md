# Sonarhorin Apply (Chrome extension)

Lets candidates apply to a company's own career portal **from Sonarhorin**:

1. On a job page, the candidate presses **Apply**. Sonarhorin creates the application, then asks this extension to
   open the company's form.
2. The company tab shows a small Sonarhorin panel → **Fill the form with my profile**. Name, email, phone, LinkedIn,
   GitHub, portfolio, university, major, graduation year, CGPA and the tailored cover letter are typed in, and the CV
   is attached. Fields that already have something are never overwritten.
3. The candidate checks the form, answers any extra questions and presses the company's **Submit**. When the company
   page says "thank you for applying", the application is marked **done** on Sonarhorin (or the candidate presses
   "I've submitted it").

Nothing is submitted by a robot: the server never posts to company sites, and the extension never presses Submit.
The packet is kept only for the tab Sonarhorin opened (session storage, 4 hours).

## Install (developer mode, until it is on the Chrome Web Store)

1. Open `chrome://extensions`, switch on **Developer mode** (top right).
2. **Load unpacked** → choose this `extension` folder.
3. Reload the Sonarhorin tab. The Apply window now says "Autofill extension installed ✓".

## Your own domain

`manifest.json` → the first `content_scripts.matches` lists the Sonarhorin sites the extension talks to
(`127.0.0.1:5173`, `localhost:5173`, the Vercel site). Add your domain there when you get one, then reload the extension.

## Files

| file | what it does |
|---|---|
| `background.js` | opens the company tab, keeps the packet for that tab only, records "submitted" |
| `bridge.js` | runs on Sonarhorin pages only; passes "open this form" from the site and "submitted" back |
| `match.js` | decides which field is which (labels, names, autocomplete) |
| `fill.js` | the panel, filling, CV upload, and spotting the "thank you for applying" page |
