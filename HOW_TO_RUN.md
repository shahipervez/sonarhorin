# 🦌 সোনারহরিণ (Sonarhorin) — Run Anywhere Guide (কিভাবে চালাবেন)

যেকোনো নতুন কম্পিউটার বা সার্ভারে এই প্রজেক্টটি হুবহু একইভাবে চালু করার সহজ নির্দেশিকা।

---

## ⚡ ১-ক্লিকে চালানো (সবচেয়ে সহজ পদ্ধতি)

### 🪟 Windows ব্যবহারকারীদের জন্য:
1. ফোল্ডারের ভেতর থাকা **`start.bat`** ফাইলটিতে ডাবল-ক্লিক (Double Click) করুন।
2. স্বয়ংক্রিয়ভাবে ব্যাকএন্ড ও ফ্রন্টএন্ড সেটআপ হয়ে ব্রাউজারে সাইটটি ওপেন হয়ে যাবে!

### 🍎 macOS এবং 🐧 Linux ব্যবহারকারীদের জন্য:
1. টার্মিনাল ওপেন করে প্রজেক্ট ফোল্ডারে যান এবং রান করুন:
   ```bash
   ./start.sh
   ```
   *(কিংবা ম্যাকবুক-এ সরাসরি **`start.command`** ফাইলটিতে ডাবল-ক্লিক করুন)*

---


> **127.0.0.1:8000 vs 127.0.0.1:5173** — `:8000` is only the backend API (no pages). The website is
> **http://127.0.0.1:5173/**. Opening `:8000` now just forwards you to the website; `:8000/admin/` is Django admin.

## 🗺️ কোথায় কী খুলবেন (চালু হওয়ার পর)

| Address | কী |
|---|---|
| **http://127.0.0.1:5173/** | ওয়েবসাইট |
| http://127.0.0.1:5173/coach | Interview Coach → **⏱ Timed mock interview** |
| http://127.0.0.1:5173/studio | CV Studio (CV tailor) |
| http://127.0.0.1:5173/admin-panel | ওয়েবসাইটের ভেতরের অ্যাডমিন প্যানেল (রং, ইউজার, রিভিউ) |
| **http://127.0.0.1:8000/admin/** | **ব্যাকএন্ড কন্ট্রোল সেন্টার** — সব কিছু যোগ / বদল: জব, কোম্পানি, ইউজার, সাইটের সব রং, Coach-এর প্রশ্ন ও টাইমিং |

ব্যাকএন্ড অ্যাডমিনে লগইন = start script প্রথমবার যে অ্যাডমিন ইমেইল/পাসওয়ার্ড বানিয়েছে (`python manage.py createsuperuser`)।

## 🛠️ ম্যানুয়াল পদ্ধতি (টার্মিনাল দিয়ে চালাতে চাইলে)

### প্রয়োজনীয় সফটওয়্যার:
- **Python 3.11+** ([https://www.python.org/downloads/](https://www.python.org/downloads/))
- **Node.js 18+** ([https://nodejs.org](https://nodejs.org))

---

### ধাপ ১: ব্যাকএন্ড সার্ভার চালু করা (Django)
নতুন একটি টার্মিনাল ওপেন করুন:
```bash
cd backend

# ১. ভার্চুয়াল এনভায়রনমেন্ট তৈরি ও একটিভ করুন
python -m venv .venv

# Windows এ:
.venv\Scripts\activate
# Mac / Linux এ:
source .venv/bin/activate

# ২. ডিপেনডেন্সি ইন্সটল করুন
pip install -r requirements.txt

# ৩. ডাটাবেস মাইগ্রেশন
python manage.py migrate

# ৪. সার্ভার রান করুন
python manage.py runserver 127.0.0.1:8000
```
✅ ব্যাকএন্ড চালু হবে: **`http://127.0.0.1:8000/`**

---

### ধাপ ২: ফ্রন্টএন্ড সার্ভার চালু করা (Vite + React)
আরেকটি নতুন টার্মিনাল ওপেন করুন:
```bash
cd frontend

# ডিপেনডেন্সি ইন্সটল করুন
npm install

# ডেভেলপমেন্ট সার্ভার রান করুন
npm run dev
```
✅ ওয়েবসাইট চালু হবে: **`http://127.0.0.1:5173/`**

---

## 🔑 টেস্ট ও ডেমো অ্যাকাউন্ট ক্রেডেনশিয়াল:

### ১. 🎓 ডেমো জব-সিকার একাউন্ট
- **ইমেইল:** `demo@prothom.dev`
- **পাসওয়ার্ড:** `Prothom@2026`
*(অথবা রেজিস্ট্রেশন পেজে নিজের ফোন নম্বর দিয়ে নতুন অ্যাকাউন্ট খুলুন)*

### ২. ⚡ অ্যাডমিন একাউন্ট
- প্রথমবার start script চালালে আপনার নিজের অ্যাডমিন ইমেইল + পাসওয়ার্ড চাইবে (`python manage.py createsuperuser`)। লগইন করলে সরাসরি `/admin-panel` এ যাবে।

---

## 🌟 প্রজেক্টে যা যা যুক্ত আছে:
- 👑 **নতুন গোল্ডেন হরিণ লোগো:** ব্র্যান্ডিং, ন্যাভবার, ফুটার ও ফ্যাভিকনে ব্যবহৃত।
- 🌲 **মায়াবী ফরেস্ট লগইন পেজ:** ফ্রস্টেড গ্লাস মরফিজম (`/login`)।
- 🕷️ **বিডি জব স্ক্র্যাপার ও অটো-পোস্টিং:** বিডি ক্যারিয়ার পোর্টাল থেকে স্বয়ংক্রিয় জব কালেকশন।
- 📱 **ফোন-নম্বর ভিত্তিক ইউজার অথেন্টিকেশন।**
- 💾 **সম্পূর্ণ প্রি-বিল্ট ডাটাবেস (`db.sqlite3`):** সকল ডেমো ইউজার, অ্যাডমিন ও জব পোস্টসহ সংরক্ষিত।

## Automatic job import (company job boards) + one-click apply

Sonarhorin pulls openings straight from companies' **public** job boards and careers pages every hour (so at least daily) — BD and foreign companies.

| ATS | Find the slug in | Import | One-click apply from Sonarhorin |
|---|---|---|---|
| Greenhouse | `boards.greenhouse.io/<slug>` or `job-boards.greenhouse.io/<slug>` | ✅ | ✅ with the company's Job Board API key |
| Lever | `jobs.lever.co/<slug>` | ✅ | ✅ with the company's postings API key |
| Workable | `apply.workable.com/<slug>` | ✅ | ❌ (needs a Workable partner token) → assisted apply |
| SmartRecruiters | `jobs.smartrecruiters.com/<slug>` | ✅ | assisted apply |
| Ashby | `jobs.ashbyhq.com/<slug>` | ✅ | assisted apply |
| Recruitee | `<slug>.recruitee.com` | ✅ | assisted apply |
| Workday | `<tenant>.wd3.myworkdayjobs.com/<Site>` → slug `tenant/wd3/Site` | ✅ (searches Bangladesh roles) | assisted apply |
| ReliefWeb (NGO/UN) | set `RELIEFWEB_APPNAME` in `.env` | ✅ Bangladesh NGO/UN jobs, 0–2 yrs | assisted apply |
| Own careers page | set **careers_url** (no slug) | ✅ reads the schema.org `JobPosting` data companies publish for Google Jobs; respects robots.txt | assisted apply |

**100 real employers are pre-loaded** (MNC, IT, NGO, retail/FMCG, banks — migration `0007`). On the first import each one is
auto-discovered: Sonarhorin opens its careers page, detects the board it really uses (Workday, Greenhouse, Lever…) and
imports from there. Check what was found: `python manage.py import_ats_jobs --discover`. If a company shows
"nothing found", open it in the admin and paste the correct careers URL (or ats + slug). There are **no demo jobs** any more.

1. Admin → Companies → add/open a company → **Automatic job import**: set `ats`, `ats_slug`, tick `auto_import`.
2. (Optional) Ask the company for its key and paste it in **One-click apply** → candidates apply in one tap and the
   application lands in the company's own ATS. Without a key the job uses assisted apply.
3. Run now: admin action "Import jobs now", or `python manage.py import_ats_jobs --logos`.

Only Bangladesh / remote-from-Bangladesh roles that ask ≤ 1 year of experience are imported (turn off `bd_only` per company).
Jobs that disappear from the board are closed automatically.

**Logos:** only real logos, downloaded from the company's own website (apple-touch-icon / site icon / favicon) or a
URL an admin provides. If none is found, the UI shows the company name — nothing is drawn.

**LinkedIn (v10, automatic):** `apps/jobs/linkedin.py` reads LinkedIn's public guest job pages every hour —
every job in Bangladesh (new database: the past month, split by experience level; afterwards: everything posted in the
last 24 h) plus remote jobs open to Bangladesh. For each new job it reads the job page once: description, seniority,
employment type, closed or not, and the employer's own "Apply on company website" link. Requests go one at a time,
~2.5 s apart, capped per run (`LINKEDIN_PAGES_PER_RUN`, `LINKEDIN_DETAILS_PER_RUN`), and a run stops at the first
429/999 and continues next hour. LinkedIn's User Agreement doesn't allow automated collection — the owner chose to run
it; `ENABLE_LINKEDIN_GUEST_SCRAPER=0` stops it.

**Apply from Sonarhorin — never on LinkedIn / NextJobz (v10, `apps/jobs/apply_routes.py`):** every imported job gets the
best route that ends at the employer:
1. the post says "send your CV to hr@…" → **Email apply** from Sonarhorin (CV + tailored cover letter, replies go to the candidate);
2. the company publishes a recruiting inbox (hr@ / career@ / jobs@ / recruitment@ … on its **own** domain) on its website →
   **Email apply**. Looked up automatically for companies whose jobs have no route yet (`INBOX_LOOKUPS_PER_RUN`, robots.txt
   respected, each company once a month); the page it came from is saved in *Company → apply email source*;
3. the employer's own application page (LinkedIn's "Apply on company website") → Sonarhorin prepares everything and the
   candidate submits on the company's page.
Jobs whose only way to apply is a job board's own page (LinkedIn Easy Apply, a NextJobz post without an e-mail, Himalayas /
Jobicy remote jobs — their terms require their own Apply link) stay in the database but are **not listed** until a route
is found; `SHOW_AGGREGATOR_ONLY_JOBS=1` lists them anyway. Auto-apply picks up every e-mail-route job automatically.

**Live dashboard:** `/me` polls `GET /api/jobs/live/` every 15 s — new jobs, internships, application status, network,
pitch and import status show up without reloading.


## Bdjobs / NextJobz / other job sites (v6)

Copying another job site's listings without permission breaks its terms, so Sonarhorin does **not** scrape Bdjobs or
NextJobz. Instead there is a **Job feeds** section in the admin (Admin → Jobs → Job feeds):

1. Ask the site (or a university career office / employer) for a jobs feed — RSS, Atom or JSON Feed — and permission to show it.
2. Add the feed URL, tick **permission confirmed** and note where the permission comes from.
3. Jobs are imported every hour with the same fresher (≤ 1 year) and Bangladesh rules, closed when they leave the feed,
   and every job links back to the original posting.

**Featured companies & logos:** the home page strip lists every real company in the database (no demo rows). Clicking a
company opens `/jobs?company=<slug>`. Logos are the company's own: the file downloaded from its website, or until then its
site icon via Google's favicon service. Nothing is drawn.


## Companies, real logos, other job sites (v7)

- **246 companies:** the earlier 100 employers + Bangladesh's 100 business groups (Bashundhara, Beximco, Square, PRAN-RFL,
  Meghna, City, Akij…) + more banks, retailers and pharma (`backend/apps/jobs/data/*.csv`). Websites are only filled in
  where they were certain.
- **Real logos, automatically:** every scheduler run (hourly) finds the official website of up to 20 companies that have
  none (Wikidata, accepted only if the entry is the Bangladeshi company) and downloads the real logo for up to 25 companies
  from their own website (apple-touch-icon → the logo image in the site header → site icon). Until then the company's own
  site icon is shown. Nothing is drawn. Run it by hand with
  `python manage.py shell -c "from apps.jobs.wikidata import *; print(fill_missing_websites(200)); print(fetch_missing_logos(300))"`.
- **Jobs per company, by category:** `/jobs?company=<slug>` groups the company's openings by category.
- **LinkedIn / Bdjobs / nextjobz:** the jobs page links to the same search on those sites (their listings stay on their sites).


## Authentic data only (v8)

- **No invented jobs.** The `seed_real_corporate_openings` command (hand-written salaries, deadlines and descriptions) is
  removed and migration `0012` deletes its jobs (`external_id` starting with `corp_`). Jobs come only from company job
  boards/careers pages, permitted feeds, or employers/admins. Job cards show "Salary not listed" when a company didn't
  publish one, link to the original posting, and "Apply on company site" opens the company's real application page.
- **No drawn logos.** `frontend/public/logos/*.svg` (redrawn look-alikes) are removed. Real logos are downloaded from each
  company's own website and **stored in the database** (`Company.logo_blob`), served at `/api/jobs/logo/<slug>/` — so they
  survive Fly.io restarts (no disk) and `DJANGO_DEBUG=false` (which doesn't serve `/media/`). Run `python manage.py fetch_logos`
  once after deploying; the scheduler keeps going hourly. An admin can also upload a company's official logo file.
- **Network** is now LinkedIn-style: feed with posts (update / win / job lead / question / tip), likes, comments, and a
  messaging dock with live chats and rooms. Admins can hide posts/comments.


## v9 — more galaxies, govt jobs, IT firms, logo fixes, internship story

- **Home galaxies:** 10 categories (IT, Business, Agriculture, Textile, Engineering, **Govt Jobs, Banking, NGO, Telecom,
  Pharma & Health**). The made-up "42 open today" counts are gone — each galaxy shows its real number of open jobs.
- **Govt jobs:** a `govt` category (ministries, BPSC/BCS, state banks, railway, power, police…) plus 15 government
  employers. The jobs page links to the official sites (BPSC, Teletalk All Jobs, Bangladesh Bank e-recruitment).
- **IT firms:** 24 more Bangladeshi IT firms / tech startups (REVE, Nascenia, ReliSource, Monstarlab, Kona, weDevs…).
- **Logos:** a company's LinkedIn/Facebook page is never used as its website or logo (that's why LinkedIn's logo showed),
  and the Google favicon fallback (blurry globe) is gone. `/api/jobs/logo/<slug>/` serves the real logo from the DB; if it
  isn't downloaded yet it answers 404 (UI shows initials) and downloads it from the company's own site in the background.
  Wikidata is now also asked for companies whose only "website" was a LinkedIn page.
- **Internships:** the left "mission control" duplicate is replaced by Rafi's cartoon story; planets stay on the right.
