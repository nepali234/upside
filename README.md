# Upside Radar

A personal job radar for early-career software roles across the **United States**, with the **Greater Seattle Area always first**.

Every morning a small Python script checks the job boards of a hand-picked watchlist of companies, keeps the roles that fit, and publishes them to a tracker page. The page hands you a fixed number of applications to make each day (3 by default), favors roles posted in the last few days, and spreads your bets across sectors.

No AI, no servers, no accounts. It runs free on GitHub Actions and GitHub Pages.

**Live page:** https://nepali234.github.io/upside/

---

## What it does

**Every morning (automatic)**
1. GitHub Actions runs `discover.py` (the **Seed Finder**, below), then `scraper.py` at 13:36 UTC (6:36am Seattle in summer, 5:36am in winter).
2. The script asks each watched company's job board for its open jobs over plain HTTP.
3. It keeps software roles at early-career level anywhere in the US, including remote. Amazon is always excluded.
   It also casts a **Wider Net**: the community-kept [Simplify New-Grad list](https://github.com/SimplifyJobs/New-Grad-Positions) adds new-grad roles from companies that aren't on the watchlist, and fills in the link-only cards (Microsoft, Google, Blue Origin...). This month's Hacker News **"Ask HN: Who is hiring?"** thread adds roles at small startups that aren't on any list yet, read through the free [HN search API](https://hn.algolia.com/api).
   It also reads each posting's full description and drops roles that ask for 4+ years, an active security clearance, or a PhD (the **Fit Check**).
4. It merges the results into `docs/jobs.json`: new roles are added, each job's real posting date is saved, and jobs that disappeared are marked closed.
5. It commits the file. GitHub Pages republishes the site a minute later.

**On the page (you)**
- **Seattle first, everywhere:** today's bets, the list and the funded-startups section all show Seattle-area roles first, then remote, then the rest of the US. Companies marked `"pin": true` come right after Seattle.
- **Today's bets:** your daily quota of roles to apply to, taken only from **early companies** (pre-seed to Series C) and ranked by **upside score**. Every pick comes from a different company and, where possible, a different sector. Tap **✓ I applied** or **not for me**.
- **Upside score:** stage (pre-seed/seed 4, Series A 3, B 2, C 1, early but stage unknown 1) + fresh money (+2 if the last round was within 12 months, +1 within 24) + your thesis (+1 for AI infrastructure, defense, energy). A job adds +2 if posted in the last 3 days, +1 this week. Each card shows why, e.g. "Series B · raised Feb 2026 · your thesis".
- **The list comes first.** Every open job is right under two rows of filters: **Where** (All US, Seattle, Elsewhere, Remote) and **Role** (All jobs, SDE, FDE, Big bets), each with a live count. Nothing is hidden by default. **Big bets** are startups with room to grow: early stage, on LinkedIn's Top Startups, or marked `"tier": "wild"`. Today's bets, funded startups, LinkedIn Top Startups and the watchlist are folded below the list.
- **Seed Finder (`discover.py`):** every morning it reads funding news (GeekWire's funding and seed-round feeds for Seattle, and FinSMEs' USA feed for the rest of the country, set in `news` in `companies.json`), keeps private companies that just raised any round before going public (pre-seed, seed, Series A, B, C and later), and looks for each one's job board on Greenhouse, Ashby and Lever. Boards it finds are read like any watchlist company, so their roles show up on their own. Results go to `docs/leads.json`. The first run reads about 40 pages of each GeekWire feed to catch up on older rounds. FinSMEs only ever serves its newest 30 stories, so the nationwide list grows day by day from when it was added.
- **Recently funded startups:** its own section right under Today's bets, for pre-IPO stock. It lists every new open role at a recently funded private company (it ignores the list filters, so none get missed), each with **copy note**. Below that, **Email them** lists every funded company with no open posting here, newest funding first: no posting doesn't mean no hiring, so email them directly. Each card has the round, the careers page, the funding story (**news ↗**, which usually names the founders), **copy note** (your outreach note, filled in for that company) and **mark reached** to track who you've emailed. Views: Seattle, not contacted (the default); all US, not contacted; all; found in news. Funding stories where the company's name couldn't be read are listed at the bottom so you can check them by hand.
- **LinkedIn Top Startups:** LinkedIn's yearly ranking of 50 U.S. startups, in rank order, with the roles the radar found at each. Chips narrow it to companies with roles for you, or with roles in Seattle. Tap a role count to see just that company in the list. Their roles also carry a **LinkedIn #N** tag.
- **Streak:** days in a row you hit your quota. Use **−** and **+** to change the quota (1–10).
- **Spread:** where your bets have gone by sector, with a warning if more than half land in one.
- **The list:** every open role, spread out so no company floods it: each company's newest role first, then everyone's second role, and so on, with freshly seeded startups first in each round. Every role is in it, 60 at a time with a **show more** button. Roles posted in the last 3 days are tagged **just posted**. Mark each one by circling **applied**, **interview** or **skip**, and tap again to clear it.
- **More filters:** posted within, company stage and sector, folded under **more filters**, which says how many are on. They reset on reload so they can never quietly hide jobs. Every count follows the filters.
- **Add a role you found yourself**, for anything spotted elsewhere.
- **Back up or move your progress:** export and import your marks as a JSON file.
- **The watchlist:** one card per company, with why it's a bet and a link to its careers page.

---

## Setup

1. Push this folder to a GitHub repo. Pages on a private repo needs a paid plan, so use a public repo on the free plan.
2. **Settings → Actions → General → Workflow permissions → Read and write permissions.** The workflow commits `jobs.json`.
3. **Settings → Pages →** Deploy from a branch → `main`, folder `/docs`.
4. **Actions → Daily job refresh → Run workflow** once. After that it runs every morning.
5. Optional phone alerts: install the free **ntfy** app, subscribe to a hard-to-guess topic, and add it as the repository secret `NTFY_TOPIC`. You get a push only on days with new roles.

GitHub's guides: [Pages publishing source](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [Actions settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository) · [Running a workflow by hand](https://docs.github.com/actions/managing-workflow-runs/manually-running-a-workflow)

## Adding a company

1. Open one of its job postings and read the URL:
   - `boards.greenhouse.io/acme/...` or `job-boards.greenhouse.io/acme/...` → board `greenhouse`, slug `acme`
   - `jobs.lever.co/acme/...` → board `lever`, slug `acme`
   - `jobs.ashbyhq.com/acme/...` → board `ashby`, slug `acme`
2. Preview what it would pick up: `python3 scraper.py check greenhouse acme`
3. Add an entry to `docs/companies.json` (the full format is under *Data formats* below).

Companies anywhere in the US are fine (set `hq`: it decides whether the company counts as Seattle in **Email them**). Keep sectors balanced. Set `"tier"` to `"middle"` for growth-stage companies (roughly 200–5,000 people, past product-market fit, hiring early-career): they're the sweet spot between big tech and seed startups, so keep plenty of them. A reliable way to find a slug: search the Simplify listings for the company and read the job-board URL. If one sector passes about a third of the list, add elsewhere.

## Running locally

```bash
python3 -m unittest discover tests     # tests use fake board data, no network
python3 scraper.py                     # real run: fetches boards, rewrites docs/jobs.json
python3 scraper.py check ashby baseten # preview one board against the filters
python3 scraper.py check google        # preview Google's Seattle and Kirkland roles
cd docs && python3 -m http.server      # then open http://localhost:8000
```

Opening `docs/index.html` directly from disk won't load the data. Serve the folder.

---

## For future agents and maintainers

Read this before changing anything.

> **Start from an up-to-date local copy. Always.** The owner's working copy lives on their machine (`~/Downloads/upside-radar`), and it often has commits that aren't on GitHub yet, while the daily bot keeps pushing `jobs.json` refreshes to GitHub. Before you change anything:
> 1. Work in that local copy, not a fresh clone or a patch built from GitHub's `main`. Changes built on an old copy collide with the owner's unpushed work.
> 2. Run `git status` (it should be clean) and `git log --oneline origin/main..main` to see any unpushed commits, then `git pull --rebase` to get the bot's latest commits under them. If the rebase conflicts only in `docs/jobs.json`, keep GitHub's version.
> 3. Make your changes on top of that, run `python3 -m unittest discover tests`, and commit. Leave `git push` to the owner unless they ask you to push.

### Design principles

1. **No AI and no paid services at runtime.** The owner chose this deliberately. Don't add LLM calls, hosted APIs, databases, or anything that needs a key or costs money. The whole system is a cron job, a script, a JSON file and a static page.
2. **Simple over clever.** Standard library Python only, and one self-contained HTML file with no build step and no framework. Keep it that way.
3. **Many small bets.** The page exists to make the owner apply to a few roles every day, spread across sectors, with a mix of safe and high-upside companies. Changes should support that habit, not add dashboards.

### Rules that must not break

- **Amazon and AWS are never shown.** They're blocked by `BLOCKED_COMPANIES` in `scraper.py`. Don't remove this, and don't add Amazon-owned companies to the watchlist.
- **The whole US, Seattle always first.** `location_scope` in `docs/companies.json` is `"us"` (anywhere in the country) or `"home"` (Greater Seattle only, as it was before Dec 2026). `location_home` is the regex for the Seattle area; the page reads the same one to rank, so there is nothing to keep in sync. `in_us()` in `scraper.py` decides what counts as US and knows the lookalikes ("Bangalore, IN", "Toronto, CA", "Perth, WA, Australia"). A multi-city job is kept if any of its cities fits. A bare "Remote" counts only when no other place is named. Unknown locations are dropped.
- **Never hide jobs by default.** The owner wants to open the page and see the jobs. Keep the list at the top, and don't add a default filter or a tab that tucks roles away.
- **Seattle first is strict, not a bonus.** A Seattle role always ranks above a remote or out-of-area one, whatever their upside scores.
- **Early-career level only.** `title_exclude` drops senior, staff, principal, lead, manager, director, head, intern, level III/IV and similar titles. The owner has about a year of full-time industry experience plus an internship. Target "Software Engineer I/II", roles asking 0–3 years, and new-grad or early-career programs.
- **Fit Check: judge a job by what it asks for, not what it's called.** Titles hide level ("Software Engineer - GPU Kernels" can mean 5+ years). `description_exclude` in `companies.json` is matched against the full posting text and drops roles asking for 4+ years of experience, an *active* clearance (eligibility to obtain one is fine), or a required PhD. Descriptions come from Greenhouse (`?content=true`), Lever (`descriptionPlain` plus the requirement `lists`) and Ashby (`descriptionHtml`). They're used only for filtering and never saved to `jobs.json`. Workday gives no description in its search results, so Workday roles skip this check. When a rule looks too strict, `python3 scraper.py check <board> <slug>` lists every role the Fit Check dropped and the phrase that dropped it.
- **Wider Net: more sources, same rules.** `feeds` in `companies.json` lists community feeds (today: Simplify New Grad and Hacker News Who's Hiring). Feed roles go through the same title, location and Amazon filters. Companies read directly from their own board are skipped so nothing shows twice; link-only watchlist companies get their roles from the feed (match by name, or add `"aliases"` to the company). Feed roles carry `"source"` and close when they leave the feed; a feed that fails to load closes nothing. Simplify has no descriptions, so the Fit Check can't read it. Hacker News posts are the description, so they do get the Fit Check. An HN post is kept only if its header line (`Company | Role | Location | ...`) names an engineering role and a US place; posts that mix senior and junior roles in one title are dropped by the title rule. HN roles link to the post itself and close when next month's thread replaces this one. Companies not on the watchlist show on the page as the sector **Wider net** and the tier **new find**.
- **Fresh seed ranks, it never hides.** A company's `"seed"` (`{"round": "$15M seed", "date": "2026-05"}`, date as `YYYY` or `YYYY-MM`) makes the page put it first in Today's bets and in each round of the list when the round is within 5 years (`SEED_YEARS`); its roles show a **fresh seed** note. Only add a seed you've checked in a funding announcement. Most newly seeded startups have no Greenhouse/Lever/Ashby board yet, so they start as `"board": "link"`; once a board shows up, check it with `scraper.py check` and switch the entry over.
- **No pile-ups.** The list spreads companies out and folds anything past `PER_COMPANY` (2) roles per company behind a button. Nothing is dropped or capped in `jobs.json`.
- **"Backed by" is a badge, never a filter.** `backers` in `companies.json` maps a company name to its top investors, and the page shows "backed by …" next to its roles. Only add backers you've checked in a funding announcement.
- **The scraper never touches the owner's statuses.** Applied, skipped and interviewing marks live only in the browser's `localStorage`. `jobs.json` is board data only.
- **One broken board never stops the run.** Each fetch is wrapped in try/except. Errors go into `jobs.json` under `errors`, and the page shows "N boards unreachable".
- **Never invent jobs or dates.** Every job comes from a board feed or from the owner's manual entry.

- **Seed Finder rules.** A lead is a funding story whose headline and opening announce money raised by a private company: any stage from pre-seed to Series K, or no stage named (`funding`); when several stages appear, the latest is the new round. IPOs, SPACs, acquisitions, mergers and public companies are skipped, because the point is stock that can still grow before an IPO. From a local feed it must be for a company in the Seattle area (an "X-based" phrase must name an area city); from a feed marked `"area": "us"` every story counts, so only mark feeds that cover US companies alone. Each lead's `"home"` says whether it is local. Stories must be dated within `seedFinder.years`. Watchlist companies are never duplicated as leads; the watchlist entry, checked by hand, wins. A board counts only when it clearly belongs to the company: Greenhouse must report the same company name, and Ashby or Lever only count for the company's whole name as the slug with roles open. Those two don't say whose board it is, so a startup with a common one-word name can be matched to a namesake: check the **news** link, and put wrong ones in `seedFinder.ignore`. Boards not found are looked for again every `recheckDays`, at most `maxChecksPerRun` companies a run. Names the parser gets wrong go in `seedFinder.ignore`. The Seed Finder only ever links to the company's own careers page and the news story: it doesn't collect people's contact details, and the outreach note is sent by hand, one company at a time.

### How the pieces fit

```
.github/workflows/daily.yml   cron 13:36 UTC + manual "Run workflow"
   └─ runs tests, then discover.py, then scraper.py, then commits docs/jobs.json and docs/leads.json
discover.py                   Seed Finder: funding news -> docs/leads.json (leads, their boards, unreadable stories)
   ├─ parse_rss / read_news      RSS 2.0, paged with ?paged=N
   ├─ lead_from / name_of        stage, amount, area and company name from headline + opening
   ├─ find_board                 Greenhouse / Ashby / Lever lookups with proof of ownership
   └─ discover(config, saved)    pure merge logic, easy to test
scraper.py
   ├─ fetch_greenhouse / fetch_lever / fetch_ashby / fetch_workday / fetch_google   (one per board type)
   ├─ fetch_simplify / fetch_hn   (Wider Net feeds)
   ├─ in_us / in_home           is this place in the US? in the Seattle area?
   ├─ is_match(job, filters)    title include/exclude, location scope, Fit Check
   ├─ refresh(config, existing, fetchers, now)   pure merge logic, easy to test
   ├─ summary_text / notify_phone   optional ntfy push
   └─ check_board(board, slug)   "python3 scraper.py check <board> <slug>"
docs/companies.json   watchlist + filter regexes (edited by hand)
docs/jobs.json        generated each morning; never hand-edit except to repair
docs/index.html       the whole front end: CSS, markup and JS in one file
tests/test_scraper.py unittest; fakes every network call
tests/test_discover.py Seed Finder tests with fake news feeds and fake boards
```

### Data formats

**`docs/companies.json`**
```json
{
  "filters": { "title_include": "regex", "title_exclude": "regex", "description_exclude": "regex",
               "location_scope": "us", "location_home": "regex" },   // scope: "us" or "home"
  "news": [{ "name": "FinSMEs USA", "url": "https://...", "area": "us", "backfillPages": 1 }],  // area "us" = only covers US companies
  "feeds": [{ "name": "Simplify New Grad", "type": "simplify", "url": "https://raw.githubusercontent.com/..." },
            { "name": "Hacker News Who's Hiring", "type": "hn", "url": "https://hn.algolia.com/api/v1" }],
  "topList": { "name": "LinkedIn Top Startups 2026", "date": "2026-10", "url": "https://...", "companies": ["Anthropic", "Mercor"] },  // names in rank order; each must be in "companies"
  "backers": { "K2 Space": "Kleiner Perkins, Lightspeed" },   // badge text per company
  "companies": [{
    "name": "Baseten",                 // display name; also the join key used by jobs.json "company"
    "category": "AI infrastructure",   // sector, used for colors, chips and the diversity rule
    "stage": "B",                      // "pre-seed", "seed", "A", "B", "C" or "late" (Series D+, public, acquired, valued in the billions)
    "raised": "2026-02",               // month of the latest round (YYYY-MM or YYYY); fresher money scores higher
    "tier": "middle",                  // legacy; only "safe" still matters (treated as late when no stage is set)
    "hq": "San Francisco, CA",
    "why": "One plain sentence on why it's a bet.",
    "careersUrl": "https://...",       // must be https; shown on the watchlist card
    "linkLabel": "optional link text",
    "board": "greenhouse",             // greenhouse | lever | ashby | workday | google | link
    "slug": "baseten",
    "aliases": ["Baseten Labs"],       // optional: other names a feed may use for this company
    "seed": { "round": "$15M seed", "date": "2026-05" },  // optional: recent seed/pre-seed; ranks the company first
    "workday": { "host": "...", "tenant": "...", "site": "...", "search": "software engineer" }  // workday only
  }]
}
```
Regexes are Python `re` with `re.I`. `"board": "google"` reads Google's careers search page (it has no API): it searches each place in `google.locations` (the local offices first, then the whole country) at the levels in `google.levels` and picks the job links off the page. No dates or descriptions, so no Fit Check. If the page ever shows no job links, the run reports "Google: … layout may have changed" and closes nothing. Test it with `python3 scraper.py check google`. `"board": "link"` means there's no readable feed (Microsoft, Meta, Zap, Overland, Blue Origin): the company appears as a card for checking by hand and is never fetched.

**`docs/jobs.json`** (written by the scraper)
```json
{
  "updatedAt": "2026-10-22T13:36:00Z",
  "errors": ["NVIDIA: URLError: ..."],
  "jobs": [{
    "id": "gh-stripe-6042172",   // <prefix>-<slug>-<board job id>; prefixes gh, lv, ab, wd, go (Google), sf (Simplify feed), hn (Hacker News)
    "company": "Stripe",
    "title": "Backend Engineer, Core Technology",
    "location": "Seattle · US-Remote · Chicago",
    "url": "https://...",
    "postedAt": "2026-10-20T13:00:00Z",   // real posting date from the board; may be missing
    "firstSeen": "...", "lastSeen": "...",
    "open": true,                          // false once it vanishes from the board
    "closedAt": "..."                      // set when closed
  }]
}
```
Merge rules, all in `refresh()`:
- A job is new the first time its `id` is seen. If it disappears and comes back, it reopens without counting as new again.
- `postedAt` keeps the **earliest** date ever seen, because Workday's "Posted 30+ Days Ago" drifts.
- Jobs missing from their company's board are marked `open: false`. Closed jobs are deleted 60 days after `closedAt` (`KEEP_CLOSED_DAYS`).
- Saved jobs that no longer pass the current filters are dropped. Narrowing a filter cleans up on the next run.

Posting-date sources: Greenhouse `first_published`, Lever `createdAt` (epoch ms), Ashby `publishedAt`, Workday `postedOn` text parsed by `workday_posted()`. Workday's search only says "N Locations" for multi-city jobs, so `workday_locations()` fetches the job's detail endpoint to get the real cities.

**Browser storage** (`localStorage["upside-radar-v1"]`, also the export/import file format)
```json
{
  "statuses": { "<job id>": { "status": "applied", "statusAt": "ISO", "appliedAt": "ISO" } },
  "manual":   [{ "id": "manual-...", "company": "...", "title": "...", "location": "...", "url": "https://...", "firstSeen": "ISO" }],
  "target": 3,
  "ui": { "tab": "new", "area": "all", "role": "all" }
}
```
`status` is `new`, `applied`, `interviewing` or `skipped`. A bet counts toward a day's quota and the streak on its `appliedAt` date, and only while the status is still applied or interviewing. Clearing a mark removes `appliedAt`. Import merges by keeping the newer `statusAt` per job. If you rename the storage key, migrate the old one, or the owner loses their history.

### Page logic (`docs/index.html`)

- **Today's picks** (`choosePicks`): the pool is open roles still at `new` at early companies (`isEarlyJob`: `roundOf` reads `stage`/`raised` from companies.json, or the Seed Finder's newer funding story; an unnamed-stage round of $100M+ counts as late). It is sorted by area (`areaRank`: Seattle, remote, rest of the US), then by upside score (`jobPts`) and then by a hash of the date plus the job id, so picks are stable through the day and change daily. Each pick comes from the first area that has one: within it, a new sector if possible, then any sector. A company is never picked twice in a day.
- **Recently funded section** (`renderSeeded`): roles are open, still `new`, at companies where `isSeeded()` is true (funding dated within 5 years, any private stage), ignoring `filtered()`. **Email them** is the same companies minus those with an open role. Its buttons use the same `setStatus` as Today's bets.
- **Speed:** `memo` keeps per-company answers (stage, upside) so thousands of roles sort quickly; call `forget()` if company data changes after load. The list draws `QUEUE_PAGE` (60) roles at a time.
- **Visibility:** closed postings are hidden unless the owner marked them applied or interviewing (`isVisible`).
- **Sorting** (`spreadOut`): Seattle first, then remote, then the rest of the US. Within each area, jobs are ranked within their company by `postedAt` (or `firstSeen`), newest first, then listed round by round: every company's 1st role, then every 2nd, and so on, seeded startups first within a round. With no search typed, roles past `PER_COMPANY` fold behind a **+ N more** button; `ui.open` remembers which companies are unfolded.
- **`shortLoc`** shortens long city lists to the Seattle-area city plus a count. Its `AREA` regex is loaded from `location_home`.
- Sector chips only show sectors that currently have roles.

### Visual design

Minimal, Apple-like layout drawn as if in pencil on paper. Keep this direction unless the owner asks otherwise.
- **Color:** monochrome graphite on near-white paper with faint grain, plus a dark mode (charcoal on dark paper). Colored pencil appears only for sector dots, the green "placed" and "just posted" states, and amber for interviewing. All colors are CSS variables on `:root`, redefined under `prefers-color-scheme: dark`.
- **Type:** the system font (SF Pro on Apple devices) for UI text and headings. **Kalam**, a neat handwritten print, for job titles and buttons. **Caveat**, a looser hand, for small notes and annotations. Both come from Google Fonts with handwriting fallbacks.
- **Pencil effect:** two inline SVG filters, `#rough` and `#rough2` (turbulence plus displacement), wobble the outlines. Frames are pseudo-elements (`.sk::before/::after`) so text is never distorted. Buttons (`.pb`) are hand-drawn outlines that fill with pencil hatching on hover. Status marks (`.mark`) get a pencil circle when chosen.
- The page must work at phone width with no sideways scrolling.

### Common changes

| Want to… | Change |
|---|---|
| Add or remove a company | `docs/companies.json` (check with `scraper.py check` first) |
| Add a funding-news feed | Add `{"name", "url"}` to `news` in `docs/companies.json` (any RSS 2.0 feed) |
| Hide a lead the Seed Finder got wrong | Add its name to `seedFinder.ignore` |
| Update the LinkedIn Top Startups list (new one each fall) | Replace `topList` in `docs/companies.json`, and add any company that isn't in `companies` yet. Read the board's own text before trusting a slug: "parallel" on Greenhouse is a rail company and "profound" is a biotech |
| Add a "backed by" badge | Add the company to `backers` in `docs/companies.json` |
| Mark a startup as freshly seeded | Add `"seed": {"round": "…", "date": "YYYY-MM"}` to its entry |
| Show more or fewer roles per company before folding | `PER_COMPANY` in `index.html` |
| Add another community feed | Write `fetch_<type>()` returning `make_job(...)` dicts with `"company"`, register it in `FEED_FETCHERS`, add it to `feeds` |
| Go back to Seattle only | Set `location_scope` to `"home"` |
| Change the area that comes first | `location_home` (and the "Seattle" wording in `index.html`) |
| Change seniority | `title_exclude` / `title_include`, and the years part of `description_exclude`, then run the tests |
| Support a new board type | Add `fetch_<board>()` returning `make_job(...)` dicts, register it in `FETCHERS`, add a fake-data test |
| Change the run time | The cron in `.github/workflows/daily.yml` (UTC) |
| Change the default daily quota | `target: 3` in `loadStore()` in `index.html` |

Always run `python3 -m unittest discover tests` before committing. Workflow runs execute the tests first and won't publish if they fail.

### Gotchas

- GitHub Pages can take a minute or two to show a new commit. Hard-refresh if the page looks stale.
- The workflow can only push if workflow permissions are set to read and write.
- The daily workflow commits `jobs.json`. Pull before pushing local changes, or the push will be rejected.
- Job boards occasionally change their APIs. A failing board shows up in `errors` and in the run summary under **Actions**, and the other boards keep working.
- If `location_scope` or `location_home` changes, `refresh()` drops non-matching saved jobs on the next run. Roles the owner marked applied keep their status in the browser but vanish from the list if their job was dropped.
