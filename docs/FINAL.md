# Sonarhorin — final version (v1.0)

Everything built so far, how to run it, and what happens to the jobs when you deploy.

---

## 1. What the site has

### Jobs
| Feature | Where |
|---|---|
| Jobs list: 60 per page, **Show more** button, total count, **All jobs / Fresher only (0–1 yr)** toggle | `/jobs` |
| **Discover jobs by category**: 37 categories with real counts, division chips (Dhaka … Mymensingh + 🌍 Remote), live stats (live jobs, companies hiring, new in 24 h) | `/jobs` |
| Galaxies on the home page show real per-category counts; **Garments Industry** and **Agriculture** catch factory / agro jobs by employer industry too | `/` |
| Every card: real company logo (downloaded from the company's own website or uploaded by the verified employer, otherwise initials); no job-board names; **Apply** sends by email, to the partner employer, or fills the company form with the Sonarhorin Apply extension | `/jobs` |
| Never shows invented info: no guessed salaries, deadlines, skills or "no experience needed" when the posting doesn't say | everywhere |

### Job sources (all automatic)
| Source | What | How often | Rule we follow |
|---|---|---|---|
| **NextJobz** | Every Bangladeshi job in its public sitemap (**1,541 jobs on 3 Dec 2026**) | first run: all; then every hour | robots.txt checked every run, ≥ 1.5 s between pages, facts only + link back, closed when it leaves the sitemap |
| **Himalayas** API | Remote jobs open to applicants in Bangladesh (worldwide or BD listed). Other countries' remote jobs only with `REMOTE_FILL_FOREIGN=1` | every 6 h | "via Himalayas", Apply link unchanged, expired jobs removed |
| **Jobicy** API | Remote jobs | every 6 h | credit + original Apply URL |
| **Company career pages / ATS** (Greenhouse, Lever, Workable, SmartRecruiters, Ashby, Recruitee, Workday, JobPosting pages) | 260+ companies incl. IT firms Polygon Technology, Flyte Solutions, Bondstein, Gotipath, Field Nation, Optimizely Bangladesh, plus foodpanda, Bolstar, CIMMYT, WaterAid, SNV, H&M / Primark sourcing offices — only their Bangladesh jobs | every hour | public APIs / schema.org data |
| **Employers on Sonarhorin** | Jobs posted in the employer panel | live after admin review | — |
| **Permitted feeds** (`JobFeed` in Django admin) | Any RSS/Atom/JSON feed a site gives you permission for | every hour | only with "permission confirmed" ticked |

**Bdjobs is not imported.** `jobs.bdjobs.com/robots.txt` says `User-agent: * Disallow: /` (only Google, Bing, Yahoo, Facebook may crawl) and Bdjobs has no public API. Using Firecrawl or any other tool doesn't change that. When Bdjobs gives you a feed (partnership), add it under **Django admin → Job feeds**, tick *permission confirmed*, and every Bdjobs job flows in automatically. Other job boards are not linked from the jobs page.

**LinkedIn is not imported.** LinkedIn's User Agreement §8.2 forbids scrapers and bots, so the old guest scraper was removed (v11) and jobs it had saved are hidden/closed. Most companies that post on LinkedIn also publish the same jobs on their own career portal, which Sonarhorin reads.

### CV Studio (Jobsuit-style tailoring) — `/studio`
* **Job match %** per requirement (✓ / ◐ / ✗) with the CV line that proves it, before → after.
* **Fix gaps**: asks "Have you used Power BI?" — only your "yes" (+ your own one line) adds it; optional "also add to my master CV".
* **✨ Improve** any bullet: stronger versions; never adds numbers or tools that aren't in your CV.
* Section scores with fixes, 8 ATS checks, cover letter, PDF export.

### Accounts, roles and panels
| Role | Sign up | Lands on |
|---|---|---|
| Job seeker | Register → "I'm looking for a job" (phone) | `/me` |
| Employer | Register → "I'm hiring" (company, work email) → admin verifies | `/employer` |
| Admin | `python manage.py createsuperuser` | `/admin-panel` |

* **Employer panel**: overview, post / edit / close / delete jobs, applicants pipeline (shortlist → interview → hired / not selected), company page (about, website, HR email), brand colour, official logo upload.
* **Admin dashboard**: users / jobs / applications stats + 14-day charts, jobs by source, review queue (verify employers, approve jobs), users (search, block, copy a one-time **password-reset link** for phone-only users), site settings (**every site colour** — brand, page, top bar, Startup page, CV Studio/Coach — with live preview, 6 presets incl. "Bangladesh" and per-colour reset; announcement bar, employer sign-up on/off, job review on/off), job import status + run now.
* **Forgot password**: `/forgot-password` emails a one-time link (24 h, dies once used) → `/reset-password/<uid>/<token>`; all other sessions are signed out. The answer never reveals whether an email has an account; 8 requests/hour per IP.
* Server checks every role on every request; Django admin is staff-only; refresh token lives only in an HttpOnly cookie.

### Job page + direct apply (v10)
* **Every job has its own page** — `/jobs/<id>`: the posting as the company wrote it, split into Responsibilities, Skills &
  requirements, Soft skills, Qualifications, Benefits and How to apply (headings and bullet lists are kept on import),
  the company card, similar jobs, and Tailor CV / mock interview shortcuts.
* **Apply on Sonarhorin** — the application leaves from Sonarhorin when the company gives a way to receive it:
  e-mail (the posting says "send your CV to …" → CV + cover letter go to that address, replies to the candidate),
  the company's own ATS (Greenhouse / Lever key), or a partner employer's dashboard. These jobs show **⚡ Direct apply**,
  and the jobs list has a **Direct apply only** filter. Other jobs: the candidate prepares CV + letter here and submits on the
  company's own page (never Bdjobs); Sonarhorin tracks it.
* **Companies** (migration 0018): all listed IT firms, e-commerce, fintech, banks, NBFIs, insurers, groups, telecom and MNCs
  (≈300 on auto-import). Checked sources: Therap → Trakstar Hire, Ollyo/JoomShaper → Factorial, ShopUp → SmartRecruiters,
  Pathao → careers.pathao.com, Unilever/Citi → Bangladesh job lists, Grameenphone → Telenor careers; bKash and BJIT take CVs by
  e-mail. The rest are found from their website on the first import (Factorial, Trakstar, Teamtailor, Zoho Recruit, BambooHR,
  Breezy, Personio, Keka boards are recognised too). Company job pages without schema.org data are read from the page itself
  (robots.txt respected).
* Not possible: BRAC Bank and Samsung R&D post only on Bdjobs, whose robots.txt forbids reading it. "desh AI" couldn't be
  verified, so it isn't added. Email apply needs SMTP settings (see the table below).

### Real company logos (v10.1)
* Every listed employer has its official website (migration 0020) — that's where the logo and careers page are found.
* A logo shows immediately: our stored copy → the logo in the company's own site header → its own site icon
  (apple-touch-icon / favicon) — all from the company's own domain. Initials only when none of these loads.
* The server downloads and stores the logo in the background (BD employers first; a failing site is retried after a day).
* Only jobs you can apply to from Sonarhorin are taken from job boards; no board names are shown.

### Interview Coach — timed mock interview (`/coach` → ⏱ Timed mock interview)
* **Round 1 · rapid-fire:** 8 multiple-choice questions, **4 seconds each** — built from the job itself (its real requirements and
  duties), the job's skills (Excel, SQL, accounting, marketing, networking …) and interview judgement. Right answer → the next
  one is harder; wrong → easier. Options are shuffled for every candidate; keys 1–4 work.
* **Round 2 · interview:** 3 open questions from the job's interview kit. Start speaking (mic) or typing **within 4 seconds**,
  then 60 seconds to answer. Each answer is scored (STAR, specifics, numbers; Claude if `ANTHROPIC_API_KEY` is set).
* **Report:** overall score (40 % rapid-fire + 60 % interview), score per area (incl. Speed), **"Practise these next"** with a
  concrete tip per weak area, and a review of every question with the correct answer / a stronger answer.
* The server times every question (a reload never buys time). Admin changes the seconds and question counts in
  Django admin → Colours & settings, or Admin panel → Site settings; the question bank in Django admin → **Rapid-fire questions**.

### Django admin — control centre (`/admin/`)
Unfold theme: dashboard (open jobs, users, applications, mock interviews, 14-day chart, what needs you today, shortcuts),
sidebar by section, search, dark mode. Everything is editable there: jobs, companies (import now, fetch logo), users
(role badges, block, password-reset link), employer verification (one click), **all site colours with colour pickers**,
announcement, coach timing, rapid-fire questions (four answer boxes + "correct answer"), mock-interview results, programs,
stories, pitches.

### Other pages
Internships (Rafi's story), Startup, Interview Coach (voice), Network (posts, likes, comments, live chat, messages), Quick Test, AI Interview, Efficiency Test, Certificates + public verify page, Programs.

### Portfolio website builder — `/portfolio` (English only)
* Professional: **Harvard CV**, **Corporate** (big-company staff profile), Editorial, Developer.
* Creative: Bold, Galaxy, Bento, Magazine, Neo-brutal, Story.
* **✨ Design it for me** (describe the site → template + colour) and **🎲 Surprise me**.

---

### Apply from Sonarhorin on company portals — the Sonarhorin Apply extension (v11)

Jobs whose company only takes applications on its own form (`portal` channel) are applied to from Sonarhorin with the
**Sonarhorin Apply** Chrome extension (`extension/`, download at `/apply-extension`):

1. Job page → **Apply** → *Apply on the company form — autofill*. Sonarhorin creates the application, fetches
   `GET /api/jobs/applications/<id>/autofill/` (owner only, `no-store`) and the extension opens the company's form.
2. The Sonarhorin panel on that page → **Fill the form**: name, email, phone, LinkedIn, GitHub, portfolio, university,
   major, graduation year, CGPA, cover letter, CV file. Works in embedded Greenhouse/Lever iframes and single-page forms.
   Never overwrites typed values; skips password, captcha, salary, ID, gender and similar boxes.
3. The candidate presses the company's Submit. The "thank you for applying" page marks the application **done** on
   Sonarhorin (or "I've submitted it").

The server never posts to company sites and the extension never presses Submit. Tested end to end (real site + real
extension in Chrome): `extension/test/e2e_site.py`; filler on Greenhouse/Lever/plain-form samples: `extension/test/run.py`.
After changing the extension run `tools/pack_extension.sh` to refresh `frontend/public/sonarhorin-apply.zip`.
For a custom domain, add it to `content_scripts[0].matches` in `extension/manifest.json`.

## 2. Run it on your computer

```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser                        # your admin account
python manage.py runserver                              # http://127.0.0.1:8000

# frontend (second terminal)
cd frontend
npm install
npm run dev                                             # http://localhost:5173  (/api is proxied to :8000)
```

**Jobs come by themselves**: about 10 seconds after the backend starts, the scheduler sees the database is empty and fills it — NextJobz first (all ~1,500 jobs, ≈ 40 min because it waits 1.5 s between pages), then Himalayas/Jobicy, then company career pages. You can also run them by hand:

```bash
python manage.py import_nextjobz              # every job in the NextJobz sitemap
python manage.py import_remote_jobs --pages 600
python manage.py import_ats_jobs              # company career pages / ATS boards (248 companies)
python manage.py fetch_logos                  # real logos from company websites
```

---

## 3. Deploy (Fly.io backend + Vercel frontend)

```bash
cd backend
fly volumes create sonarhorin_data --region sin --size 1     # once — the database lives here
fly secrets set DJANGO_SECRET_KEY="$(python -c 'import secrets;print(secrets.token_urlsafe(50))')"
fly secrets set ANTHROPIC_API_KEY=...      # optional: Claude for CV tailoring, ✨ Improve, Design-for-me
fly secrets set HIMALAYAS_API_KEY=...      # optional: free key, 10,000 requests/day → faster remote-job fill
fly deploy                                  # runs migrations on start; the scheduler then fills the jobs
fly ssh console -C "python manage.py createsuperuser"
```

Frontend: push to GitHub → Vercel builds `frontend/`. `vercel.json` proxies `/api/*` to `https://sonarhorin-backend.fly.dev`, so the login cookie is first-party. If your Vercel domain changes, update `CORS_ALLOWED_ORIGINS` in `backend/fly.toml`.

**After deploy, check** (log in as admin → `/admin-panel` → *Job imports*): NextJobz `created` climbs to ~1,500 within the first hour; Himalayas adds remote jobs; *Overview → Live jobs* passes 10,000 after the first few cycles (faster with `HIMALAYAS_API_KEY`).

### Environment variables
| Name | Default | What |
|---|---|---|
| `SQLITE_PATH` | `db.sqlite3` | `/data/db.sqlite3` on Fly (persistent volume) |
| `DJANGO_SECRET_KEY` | dev key | set a real one in production |
| `CORS_ALLOWED_ORIGINS` | localhost | your frontend domains |
| `FIRST_FILL_BELOW` | 300 | a new database (fewer open jobs than this) reads NextJobz in full and 600 Himalayas pages first |
| `REMOTE_FILL_FOREIGN` / `MIN_OPEN_JOBS` | 0 / 10000 | set `REMOTE_FILL_FOREIGN=1` to also add remote jobs limited to other countries until there are `MIN_OPEN_JOBS` |
| `NEXTJOBZ_PAGES_PER_RUN` | 1500 | new NextJobz pages per hourly cycle once full |
| `HIMALAYAS_API_KEY`, `HIMALAYAS_PAGES_PER_RUN` | – / 150 | remote jobs |
| `ENABLE_NEXTJOBZ`, `ENABLE_HIMALAYAS`, `ENABLE_JOBICY` | on | set `0` to switch a source off |
| `AUTO_SCRAPE_INTERVAL_MINUTES` | 60 | scheduler cycle |
| `ANTHROPIC_API_KEY` | – | optional AI features (everything works without it) |
| `EMAIL_BACKEND` | console | set `django.core.mail.backends.smtp.EmailBackend` in production so reset emails are really sent (locally they print in the terminal) |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | – / 587 | your SMTP account (Gmail app password, Zoho, Brevo …) |
| `SITE_URL` | http://localhost:5173 | the frontend address used in reset links — set to your Vercel URL |

---

## 4. Tests
* Backend: `cd backend && python manage.py test` → **123 tests, all pass** (roles & permissions, employer → admin → seeker flow, importers against real NextJobz / Himalayas data shapes, CV match engine, portfolio).
* Frontend: `cd frontend && npm run build`.

## 5. Not done yet
* Reset emails are only delivered after you add your SMTP settings (table above); until then use the admin "Reset link" button.
* Bdjobs jobs need Bdjobs' permission (see above).
