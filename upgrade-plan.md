# ZENVORA — Student Money Management System
## Upgrade Implementation Plan

**Tagline:** "Own Your Money. Shape Your Future."
**Product Identity:** Smart Student Finance Management

---

## Top-Level Overview

Upgrade the existing Student Expense Tracker into **ZENVORA** — a premium student money
management system. The upgrade replaces the top navbar with a modern persistent sidebar and
adds four new feature modules, all built on the existing Flask + SQLite foundation.

### New Feature Modules
1. **Monthly Budget Planner** — Set a budget per month, track spent vs remaining, progress bar,
   over-budget warning. Defaults to current calendar month; students may select another month.
2. **Spending Analytics** — SVG bar chart of last 6 months (pure Python + inline SVG, no JS),
   top spending category, daily average, month-over-month comparison.
3. **Savings Goals** — Create named goals with a target amount, track saved amount, show progress
   bar and "Achieved!" badge at 100%.
4. **Spending Challenges** — Pre-defined challenges (e.g. "Spend < ₹50 on Food this month").
   Students join a challenge; the app tracks progress automatically against `expenses` data.

### Design Identity
| Token | Value |
|---|---|
| Brand name | ZENVORA |
| Primary background | Midnight Navy `#17152B` |
| Accent | Electric Purple `#8B78F6` |
| Surface / highlight | Soft Lavender `#EAE6FF` |
| Text / cards | White `#FFFFFF` |
| Sidebar width | 240px (desktop), collapsible hamburger on mobile |

### Currency
All monetary values throughout the entire application use **Indian Rupees (₹)** — in labels,
table cells, banners, form placeholders, challenge descriptions, and SVG chart annotations.
No dollar signs (`) appear anywhere in the UI.

### What stays untouched
- Existing `expenses` table schema and all existing rows — zero data loss.
- Core route logic: `GET /`, `POST /add`, `POST /delete/<id>`, `GET /summary`.
- `database.py` `DB_PATH` and `get_db()` helper.
- All existing CSS class names (new classes only added, none removed or renamed).

### New files
- `templates/base.html` — shared layout with sidebar (all pages extend this)
- `templates/budget.html`
- `templates/analytics.html`
- `templates/goals.html`
- `templates/challenges.html`

### Existing files modified
- `database.py` — add `budgets`, `goals`, `challenges`, `user_challenges` tables
- `app.py` — add `datetime` import and new routes for all four modules; update `index()` for quick-stats
- `templates/index.html` — extend `base.html`, add quick-stats row
- `templates/summary.html` — extend `base.html`
- `static/style.css` — full ZENVORA design system; all existing classes preserved

---

## Database Design

### Existing table: `expenses` — UNCHANGED
```
id INTEGER PK, amount REAL, category TEXT, date TEXT, note TEXT
```

### New table: `budgets`
One row per calendar month. `INSERT OR REPLACE` is used for upserts.
```
id     INTEGER PRIMARY KEY AUTOINCREMENT
month  TEXT NOT NULL UNIQUE   -- "YYYY-MM"
amount REAL NOT NULL          -- the budget set by the student
```

### New table: `goals`
Named savings goals.
```
id         INTEGER PRIMARY KEY AUTOINCREMENT
name       TEXT NOT NULL
target     REAL NOT NULL
saved      REAL NOT NULL DEFAULT 0
created_at TEXT NOT NULL    -- "YYYY-MM-DD"
```

### New table: `challenges`
Pre-defined challenge templates seeded at startup.
```
id          INTEGER PRIMARY KEY AUTOINCREMENT
title       TEXT NOT NULL        -- e.g. "Frugal Foodie"
description TEXT NOT NULL        -- e.g. "Spend less than ₹50 on Food this month"
category    TEXT NOT NULL        -- expense category to watch, e.g. "Food"
limit_amount REAL NOT NULL       -- spending limit for the challenge
period      TEXT NOT NULL        -- "monthly" (only supported value for now)
```

### New table: `user_challenges`
Tracks which challenges the student has joined and their current status.
```
id           INTEGER PRIMARY KEY AUTOINCREMENT
challenge_id INTEGER NOT NULL REFERENCES challenges(id)
month        TEXT NOT NULL        -- "YYYY-MM" the student joined
joined_at    TEXT NOT NULL        -- "YYYY-MM-DD"
status       TEXT NOT NULL DEFAULT 'active'  -- 'active' | 'completed' | 'failed'
```

---

## Sub-Tasks

---

### Sub-Task 1 — Database Schema Migrations

**Status:** [ ] pending

**Intent**
Add the four new tables (`budgets`, `goals`, `challenges`, `user_challenges`) to `database.py`
using `CREATE TABLE IF NOT EXISTS` only — the `expenses` table and all its data are untouched.
Seed the `challenges` table with a small set of pre-defined challenge rows at startup (only if
the table is empty, to avoid duplicate seeding).

**Expected Outcomes**
- `init_db()` creates all five tables on a fresh database.
- `init_db()` on an existing database creates only the four new tables; `expenses` rows survive.
- `challenges` table is pre-seeded with at least 5 challenge rows on first run.
- `python database.py` runs without errors.

**Challenge seed data (at minimum)**
| title | category | limit_amount | description |
|---|---|---|---|
| Frugal Foodie | Food | 50 | Keep Food spending under ₹50 this month |
| Transit Master | Transport | 30 | Keep Transport under ₹30 this month |
| Study Smart | Education | 40 | Keep Education costs under ₹40 this month |
| Caffeine Budget | Coffee | 20 | Keep Coffee spending under ₹20 this month |
| Entertainment Cap | Entertainment | 35 | Keep Entertainment under ₹35 this month |

**Todo List**
1. In `database.py` `init_db()`, add `CREATE TABLE IF NOT EXISTS` for `budgets`.
2. Add `CREATE TABLE IF NOT EXISTS` for `goals`.
3. Add `CREATE TABLE IF NOT EXISTS` for `challenges`.
4. Add `CREATE TABLE IF NOT EXISTS` for `user_challenges`.
5. After creating `challenges`, check `SELECT COUNT(*) FROM challenges`; if 0, insert the seed rows.
6. Run `python database.py` and confirm all tables exist with the correct columns.

**Relevant Context**
- File: `database.py` — `init_db()` at line 13; use same cursor, commit once at end.
- Do NOT use `DROP TABLE` or `ALTER TABLE`.
- Seed insert: use `executemany` with a list of tuples for the 5 challenge rows.

---

### Sub-Task 2 — Shared Base Layout (Sidebar)

**Status:** [ ] pending

**Intent**
Create `templates/base.html` — the ZENVORA master layout. All pages extend this file. It
contains the sidebar navigation, the top header bar, the flash-message block, and the main
content slot. This establishes the full ZENVORA visual identity in one place.

**Sidebar links**
| Label | Icon (Unicode) | Route |
|---|---|---|
| Overview | 🏠 | `/` |
| Transactions | 💳 | `/` (expense section) |
| Analytics | 📊 | `/analytics` |
| Budget Planner | 📅 | `/budget` |
| Savings Goals | 🎯 | `/goals` |
| Challenges | 🏆 | `/challenges` |
| Summary | 📋 | `/summary` |

**Expected Outcomes**
- `base.html` exists with Jinja2 `{% block content %}{% endblock %}` placeholder.
- Sidebar renders all 7 links with icons.
- Active link is highlighted using a Jinja2 `active_page` variable set in each route.
- On mobile (< 768px), sidebar collapses; a hamburger `☰` button in the header toggles it
  using a pure CSS checkbox-hack (no JavaScript).
- The ZENVORA brand name and tagline appear in the sidebar header.

**Todo List**
1. Create `templates/base.html` with:
   - `<head>` block: charset, viewport, title block, CSS link.
   - Hidden checkbox for mobile sidebar toggle (CSS hack, no JS).
   - Sidebar: brand, tagline, nav links with `{% if active_page == 'x' %}active{% endif %}`.
   - Main content area: top header strip (page title block) + flash messages + content block.
2. Update `templates/index.html` to `{% extends "base.html" %}` and move content into `{% block content %}`.
3. Update `templates/summary.html` similarly.
4. Each existing route in `app.py` must pass `active_page="overview"` (or appropriate key) to
   `render_template`.

**Relevant Context**
- CSS checkbox hack for sidebar: `<input type="checkbox" id="sidebar-toggle">` +
  `<label for="sidebar-toggle">☰</label>` + CSS `input:checked ~ .sidebar { transform: translateX(0) }`.
- Sidebar is `position: fixed`, `width: 240px`, full viewport height, Midnight Navy background.
- Main content has `margin-left: 240px` on desktop; `margin-left: 0` on mobile.
- Do not add any `<script>` tags — the toggle must be pure CSS.

---

### Sub-Task 3 — Monthly Budget Planner Routes

**Status:** [ ] pending

**Intent**
Add the backend logic for the Budget Planner. The student can set or overwrite a monthly budget,
the route computes spent vs remaining, and passes all data for the template.

**Expected Outcomes**
- `GET /budget` renders `budget.html` with:
  - `current_month` defaulting to today's YYYY-MM.
  - `budget_row` — the row from `budgets` for the selected month (or `None`).
  - `spent` — sum of expenses for that month.
  - `remaining` — `budget_row.amount - spent` (may be negative).
  - `usage_pct` — capped at 100 for the progress bar; actual value passed separately for warning.
  - `over_budget` — boolean `True` if actual pct > 100.
  - `all_budgets` — all rows from `budgets` ordered by month DESC, each with computed spent.
- `POST /budget/set` — validates positive amount and non-blank month; upserts; redirects.
- `POST /budget/delete/<month>` — deletes the row; redirects.
- Budget month defaults to today's month but the form allows selecting any YYYY-MM.

**Todo List**
1. Add `import datetime` to top of `app.py`.
2. Add `GET /budget` route: read `?month=` query param defaulting to today; query `budgets` and
   `expenses`; compute all display values; pass `active_page="budget"` to template.
3. Add `POST /budget/set` route: strip/validate `month` and `amount`; use
   `INSERT OR REPLACE INTO budgets (month, amount) VALUES (?, ?)`; flash; redirect.
4. Add `POST /budget/delete/<month>` route: `DELETE FROM budgets WHERE month=?`; flash; redirect.
5. For `all_budgets`, do a second loop in Python to attach `spent` to each row (since SQLite rows
   are read-only, build a list of dicts).

**Relevant Context**
- File: `app.py` — add after existing `summary` route.
- Validation: `amount > 0`; `month` must match `YYYY-MM` pattern (use a simple string length check
  or `datetime.datetime.strptime(month, "%Y-%m")`).
- Usage pct formula: `actual_pct = round((spent / budget_amount) * 100, 1)`; `usage_pct = min(actual_pct, 100)`.

---

### Sub-Task 4 — Spending Analytics Routes

**Status:** [ ] pending

**Intent**
Add `GET /analytics` to compute all insight metrics server-side and prepare SVG chart data.
No JavaScript, no chart library — data is passed as Python lists/dicts to the template.

**Expected Outcomes**
- `GET /analytics` passes to `analytics.html`:
  - `top_category` — `{name, total}` dict or `None` if no expenses.
  - `daily_avg` — float (0.0 if no expenses; avoid division by zero).
  - `monthly_data` — list of 6 dicts `{month, label, total}` for last 6 months, zero-filled.
  - `max_total` — max value across `monthly_data` (used to scale SVG bar heights).
  - `comparison` — `{current_month, current_total, last_month, last_total, diff, pct_change}`.
  - `category_totals` — all categories with totals, for a secondary horizontal bar chart.
  - `active_page="analytics"`.

**Todo List**
1. Add a `month_ago(today, n)` helper function in `app.py` that returns `"YYYY-MM"` for `n` months
   before `today` using integer year/month arithmetic (no `dateutil`).
2. Add `GET /analytics` route.
3. Query top category (single SQL row, LIMIT 1, ORDER BY SUM DESC).
4. Query daily average: `SELECT COUNT(DISTINCT date), COALESCE(SUM(amount),0) FROM expenses` —
   divide in Python, guard against zero.
5. Build `monthly_data`: loop `n=5` down to `0`, call `month_ago(today, n)`, query sum for each.
6. Set `max_total = max(row['total'] for row in monthly_data)` or `1` if all zero.
7. Query `comparison` values for current and previous month.
8. Query `category_totals` for horizontal bar chart.

**Relevant Context**
- File: `app.py` — add after budget routes.
- `month_ago` arithmetic: `m = today.month - n`; while `m <= 0`: `m += 12; y -= 1`.
- Month label for chart display: show just `"Dec"`, `"Nov"` etc. (use `datetime.date(y,m,1).strftime("%b")`).
- `max_total` must never be `0` (would cause division by zero in template); default to `1`.

---

### Sub-Task 5 — Savings Goals Routes

**Status:** [ ] pending

**Intent**
Add routes to create, fund, and delete savings goals.

**Expected Outcomes**
- `GET /goals` renders `goals.html` with all goals as a list of dicts including `progress_pct`.
- `POST /goals/add` — validates non-blank name and positive target; inserts; redirects.
- `POST /goals/save/<int:id>` — validates positive amount; adds to `saved` capped at `target`; redirects.
- `POST /goals/delete/<int:id>` — deletes; redirects.

**Todo List**
1. Add `GET /goals` route: `SELECT * FROM goals ORDER BY created_at DESC`; convert each
   `sqlite3.Row` to a plain dict; compute `progress_pct = min(round(saved/target*100,1), 100)`;
   add `is_achieved = progress_pct >= 100`; pass list to template with `active_page="goals"`.
2. Add `POST /goals/add`: validate `name` (non-blank), `target` (positive float); INSERT with
   `saved=0` and `created_at=today`; flash; redirect.
3. Add `POST /goals/save/<int:goal_id>`: validate positive float amount; fetch goal row; compute
   `new_saved = min(current_saved + amount, target)`; UPDATE; flash; redirect.
4. Add `POST /goals/delete/<int:goal_id>`: DELETE; flash; redirect.

**Relevant Context**
- File: `app.py` — add after analytics routes.
- Row-to-dict conversion: `dict(row)` works because `conn.row_factory = sqlite3.Row`.
- Validation for `save`: also check the goal exists before updating.

---

### Sub-Task 6 — Spending Challenges Routes

**Status:** [ ] pending

**Intent**
Add routes for the Challenges feature. Students browse pre-seeded challenges and join them.
The app automatically computes progress by summing matching expenses for the joined month.

**Expected Outcomes**
- `GET /challenges` renders `challenges.html` with:
  - `available` — challenges not yet joined for the current month.
  - `active` — joined challenges for current month with computed `spent`, `limit`, `progress_pct`,
    `status` (`on_track` / `at_risk` / `failed` / `completed`).
  - `active_page="challenges"`.
- `POST /challenges/join/<int:challenge_id>` — inserts a `user_challenges` row for current month;
  prevents duplicate joins (check before inserting); redirects.
- `POST /challenges/leave/<int:uc_id>` — deletes the `user_challenges` row; redirects.
- Challenge status logic:
  - `spent >= limit` → `"failed"` (over the limit)
  - `spent / limit >= 0.8` → `"at_risk"` (within 20% of limit)
  - otherwise → `"on_track"`
  - At month end, if `spent < limit` → `"completed"` (auto-detected server-side)

**Todo List**
1. Add `GET /challenges` route: query all challenges; query active user_challenges for current
   month joined to challenges; for each active, compute `spent` from `expenses`; compute status;
   build `available` list (challenges not in active set); pass to template.
2. Add `POST /challenges/join/<int:challenge_id>`: check not already joined this month;
   INSERT into `user_challenges`; flash; redirect.
3. Add `POST /challenges/leave/<int:uc_id>`: DELETE from `user_challenges`; flash; redirect.

**Relevant Context**
- File: `app.py` — add after goals routes.
- "Already joined" check: `SELECT id FROM user_challenges WHERE challenge_id=? AND month=?`.
- Spent query per challenge: filter expenses by `category = challenge.category` AND
  `strftime('%Y-%m', date) = current_month`.

---

### Sub-Task 7 — New Page Templates

**Status:** [ ] pending

**Intent**
Create five HTML templates for the ZENVORA design. All extend `base.html`. All use the ZENVORA
color tokens and existing CSS classes, adding new markup only where needed.

**Expected Outcomes**
- `budget.html`: set-budget form (month defaults to current month), budget status card with
  progress bar, over-budget warning banner, table of all set budgets with delete buttons.
- `analytics.html`: quick-stat row (top category, daily avg, vs last month), SVG bar chart of
  last 6 months (vertical bars), horizontal category breakdown bars.
- `goals.html`: add-goal form, 2-column responsive grid of goal cards with progress bar,
  "Add Savings" mini-form per card, delete button, "Achieved! 🎉" badge.
- `challenges.html`: "Active Challenges" section with progress bars and status pills;
  "Available Challenges" section with join buttons.
- `index.html` and `summary.html`: updated to extend `base.html`, content moved into block.

**SVG Bar Chart spec (analytics page)**
- `viewBox="0 0 540 220"` — 6 bars, each 60px wide with 30px gaps; labels below.
- Bar height: `bar_h = round((total / max_total) * 160)` — max height 160px.
- Bar y: `bar_y = 170 - bar_h` — bars grow upward from y=170.
- Bar x: `bar_x = 20 + loop_index * 90`.
- Colour: Electric Purple `#8B78F6`; bars with `total == 0` use `#3a3650`.
- Amount label above bar; month label below bar.

**Todo List**
1. Create `templates/budget.html` extending `base.html`.
2. Create `templates/analytics.html` extending `base.html` with SVG chart.
3. Create `templates/goals.html` extending `base.html` with goal grid.
4. Create `templates/challenges.html` extending `base.html`.
5. Update `templates/index.html` to extend `base.html`; add a quick-stats row of 3 stat cards
   above the add-expense form.
6. Update `templates/summary.html` to extend `base.html`.

**Relevant Context**
- Quick-stats for `index.html`: three cards — "Total Spent", "This Month", "Active Goals".
  Pass these values from the updated `GET /` route in `app.py`.
- Progress bar pattern: `<div class="progress-bar"><div class="progress-fill" style="width:{{ pct }}%"></div></div>`
- SVG values must be integers to avoid Jinja2 float formatting issues in SVG attributes.

---

### Sub-Task 8 — Full ZENVORA CSS Design System

**Status:** [ ] pending

**Intent**
Rewrite `static/style.css` with the full ZENVORA design token system. All existing class names
are preserved. New classes are added for sidebar, stat cards, progress bars, goal grid, challenge
pills, and responsive breakpoints.

**Color tokens (CSS custom properties)**
```css
--navy:    #17152B;
--purple:  #8B78F6;
--lavender:#EAE6FF;
--white:   #FFFFFF;
--surface: #211E3A;   /* sidebar item hover, card background on dark */
--muted:   #9490B5;   /* secondary text */
--success: #4ade80;
--warning: #fb923c;
--danger:  #f87171;
```

**New CSS sections needed**
- `:root` custom properties block
- `.layout` / `.sidebar` / `.main-content` — sidebar + content split
- `.sidebar-brand` / `.sidebar-nav` / `.sidebar-link` / `.sidebar-link.active`
- `.topbar` — top strip inside main content (page title + date)
- `.stat-row` / `.stat-card` — quick stats row on overview
- `.progress-bar` / `.progress-fill` / `.progress-fill.danger`
- `.goal-grid` / `.goal-card`
- `.challenge-card` / `.status-pill` / `.status-pill--on-track` etc.
- `.warning-banner` — over-budget alert
- `.achieved-badge`
- `.svg-chart-wrap` — responsive SVG container
- `@media (max-width: 768px)` — sidebar hidden by default; hamburger shown; layout stacks

**Expected Outcomes**
- All existing pages (overview, summary) render correctly with the ZENVORA theme.
- All new pages (budget, analytics, goals, challenges) are styled consistently.
- On desktop: sidebar is fixed 240px left; main content fills remaining width.
- On mobile: sidebar slides in from left via CSS checkbox hack; main content is full-width.
- No JavaScript is used anywhere.

**Todo List**
1. Open `static/style.css` and prepend a `:root {}` block with all CSS custom properties.
2. Update existing color hard-codes to use `var(--purple)` etc. where they correspond to tokens.
3. Add all new CSS sections listed above.
4. Verify `.card`, `.btn`, `.form-group`, `.flash-list`, `.total-banner`, `.category-badge`,
   `.table-wrapper`, `.empty-state` still work (update their colors to use tokens if needed).
5. Add `@media (max-width: 768px)` responsive block.

**Relevant Context**
- Existing `max-width: 900px` on `.container` → widen to `1100px`; rename to work inside `.main-content`.
- The sidebar CSS checkbox hack requires specific sibling CSS selectors —
  `#sidebar-toggle:checked ~ .layout .sidebar { transform: translateX(0); }`.
- Existing `.navbar` class will be replaced by `.topbar` + `.sidebar`; keep `.navbar` as an alias
  pointing to the same styles so no existing template logic breaks during the transition.

---

### Sub-Task 9 — Route Updates for Quick-Stats and active_page

**Status:** [ ] pending

**Intent**
Update the existing `GET /` and `GET /summary` routes to pass the two new template variables
(`active_page` and quick-stats data) required by the updated `base.html` and `index.html`.

**Expected Outcomes**
- `GET /` passes: `active_page="overview"`, `total_all_time`, `this_month_total`, `active_goals_count`.
- `GET /summary` passes: `active_page="summary"`.
- All other new routes already pass `active_page` (covered in Sub-Tasks 3–6).
- All existing template variables still passed — no regressions.

**Todo List**
1. In `app.py` `index()`, before `conn.close()`, add:
   - `total_all_time` — `SELECT COALESCE(SUM(amount),0) FROM expenses`.
   - `this_month_total` — `SELECT COALESCE(SUM(amount),0) FROM expenses WHERE strftime('%Y-%m',date)=?`
     with current month.
   - `active_goals_count` — `SELECT COUNT(*) FROM goals WHERE saved < target`.
2. Add these three values to the `render_template("index.html", ...)` call.
3. Add `active_page="summary"` to `render_template` in `GET /summary`.

**Relevant Context**
- File: `app.py` — `index()` function (line 11) and `summary()` function (line 124).
- `active_goals_count` requires that Sub-Task 1 (goals table) is already done.

---

## Implementation Order

```
Sub-Task 1 (DB)
  → Sub-Task 2 (base.html sidebar layout)
    → Sub-Task 8 (CSS — do early so all templates render correctly during development)
      → Sub-Task 3 (Budget routes)
      → Sub-Task 4 (Analytics routes)
      → Sub-Task 5 (Goals routes)
      → Sub-Task 6 (Challenges routes)
        → Sub-Task 7 (All templates)
          → Sub-Task 9 (Route updates for active_page + quick-stats)
```

---

## Non-Goals

- User login or authentication.
- External APIs, cloud database, API keys.
- JavaScript (zero `<script>` tags).
- Edit/update of an existing expense.
- Mobile app or PWA.
- `dateutil` or any package beyond Flask.

---

## Running the Upgraded App

```
pip install flask
python app.py
```
Open `http://127.0.0.1:5000`. All existing expense data is preserved.

---

---

# ZENVORA Phase 2 — Differentiating Features Extension Plan

**Added on top of the fully implemented Phase 1 (all 9 sub-tasks complete).**

---

## Phase 2 Overview

Five student-focused differentiating features that elevate ZENVORA from a tracker into a
genuinely intelligent personal finance coach:

| # | Feature | Differentiator |
|---|---|---|
| **F1** | Financial Health Score (0–100) | Personalised composite score, not just totals |
| **F2** | Student Survival Mode | Allowance-based daily runway calculator |
| **F3** | Smart Spending Alerts | Rule-based threshold warnings per category |
| **F4** | Money Achievement System | Badges + streaks for positive habits |
| **F5** | Spending Calendar Heatmap | Day-level intensity visualisation |

### What is preserved from Phase 1
- All 5 existing database tables and their data — zero destructive migrations.
- All 15 existing routes and their existing template variable contracts.
- All existing CSS class names in `static/style.css`.
- The sidebar navigation in `base.html` (new links added, none removed).
- Indian Rupees (₹) throughout.

### New files introduced in Phase 2
- `templates/health.html` — Financial Health Score page
- `templates/survival.html` — Student Survival Mode page

### Existing files modified in Phase 2
- `database.py` — add `allowance`, `alerts`, `achievements`, `user_badges` tables
- `app.py` — add new routes + helper functions for score, alerts, badges
- `templates/base.html` — add 2 new sidebar links
- `templates/analytics.html` — embed calendar heatmap SVG section
- `static/style.css` — add new CSS classes for score ring, heatmap, alert cards, badge grid

---

## Phase 2 Database Design

### New table: `allowance`
One row: the student's monthly allowance. Treated as a single-row config table.
```
id          INTEGER PRIMARY KEY AUTOINCREMENT
month       TEXT NOT NULL UNIQUE    -- "YYYY-MM"
amount      REAL NOT NULL           -- monthly allowance set by student
```

### New table: `alerts`
Per-category spending alert rules set by the student.
```
id           INTEGER PRIMARY KEY AUTOINCREMENT
category     TEXT    NOT NULL UNIQUE
threshold    REAL    NOT NULL        -- warn when spending exceeds this ₹ amount per month
```

### New table: `achievements`
Master catalogue of defined badges (seeded at startup).
```
id          INTEGER PRIMARY KEY AUTOINCREMENT
key         TEXT NOT NULL UNIQUE    -- machine key e.g. "first_expense"
title       TEXT NOT NULL           -- display name
description TEXT NOT NULL
icon        TEXT NOT NULL           -- single emoji character
criteria    TEXT NOT NULL           -- human-readable criteria description
```

### New table: `user_badges`
Records which badges the student has earned.
```
id             INTEGER PRIMARY KEY AUTOINCREMENT
achievement_id INTEGER NOT NULL REFERENCES achievements(id)
earned_at      TEXT    NOT NULL    -- "YYYY-MM-DD"
```

---

## Phase 2 Achievement Seed Data

| key | title | icon | Criteria |
|---|---|---|---|
| `first_expense` | First Step | 🌱 | Log your first expense |
| `week_streak` | 7-Day Streak | 🔥 | Log at least one expense every day for 7 consecutive days |
| `budget_keeper` | Budget Keeper | 🛡️ | Stay under budget for a full calendar month |
| `goal_achieved` | Goal Getter | 🏆 | Complete any savings goal |
| `frugal_week` | Frugal Week | 💎 | Spend less than ₹500 in a 7-day period |
| `challenge_win` | Challenge Champion | ⚡ | Complete any spending challenge |
| `no_splurge` | No Splurge | 🧊 | Have 3 consecutive days with zero spending |
| `savings_starter` | Savings Starter | 💰 | Save to any goal for the first time |

---

## Phase 2 Sub-Tasks

---

### Phase 2 Sub-Task A — Database Schema Migrations

**Status:** [ ] pending

**Intent**
Add four new tables (`allowance`, `alerts`, `achievements`, `user_badges`) to `database.py`
using `CREATE TABLE IF NOT EXISTS`. Seed the `achievements` table with 8 pre-defined badges.
No existing tables or data are touched.

**Expected Outcomes**
- All 9 tables exist after running `init_db()` on the existing database.
- `achievements` has 8 seeded rows on first run (skipped on subsequent runs via COUNT check).
- `python database.py` completes with no errors.

**Todo List**
1. Add `CREATE TABLE IF NOT EXISTS allowance` to `init_db()`.
2. Add `CREATE TABLE IF NOT EXISTS alerts` to `init_db()`.
3. Add `CREATE TABLE IF NOT EXISTS achievements` to `init_db()`.
4. Add `CREATE TABLE IF NOT EXISTS user_badges` to `init_db()`.
5. After creating `achievements`, if `SELECT COUNT(*) FROM achievements = 0`, seed all 8 rows.
6. Run `python database.py` and verify table count and seed data.

**Relevant Context**
- File: `database.py` — append inside `init_db()` after the existing 5 table creations.
- Use `executemany` with a list of tuples for the 8 achievement seeds.
- Do NOT `DROP TABLE` or `ALTER TABLE` anything.

---

### Phase 2 Sub-Task B — Financial Health Score Route and Logic

**Status:** [ ] pending

**Intent**
Add `GET /health` which computes a composite 0–100 score based on four weighted pillars:
budgeting behaviour, savings progress, challenge compliance, and spending consistency.
The score is computed fresh on each page load from the existing tables — no stored score.

**Score formula (all components out of 100, then weighted average)**

| Pillar | Weight | How computed |
|---|---|---|
| Budget compliance | 30% | Months with a budget set AND under budget / total months with a budget (0–100). If no budgets set: 50 (neutral). |
| Savings progress | 25% | Average `progress_pct` across all goals. If no goals: 50 (neutral). |
| Challenge compliance | 20% | Challenges completed or on-track / total joined challenges. If none joined: 50. |
| Spending consistency | 25% | Days with expenses in last 30 days / 30, then mapped 0–100. High frequency = more consistent = higher score. If no expenses: 0. |

`health_score = round(0.30 * budget_score + 0.25 * savings_score + 0.20 * challenge_score + 0.25 * consistency_score)`

**Expected Outcomes**
- `GET /health` renders `health.html` with:
  - `health_score` — integer 0–100.
  - `grade` — letter grade: A (≥80), B (60–79), C (40–59), D (<40).
  - `pillar_scores` — dict with the four component scores and their weights.
  - `advice` — list of 2–3 personalised string tips generated from which pillars are weakest.
  - `active_page="health"`.

**Todo List**
1. Add `GET /health` route in `app.py`.
2. Query budget compliance: count rows in `budgets`; for each, check if spent ≤ amount.
3. Query savings progress: average of `(saved/target*100)` for all goals (or 50 if none).
4. Query challenge compliance: count active/completed `user_challenges` vs total joined.
5. Query spending consistency: count DISTINCT dates in expenses in last 30 days.
6. Compute composite score and grade.
7. Build `advice` list: if `budget_score < 50`: add budget tip; if `savings_score < 50`: add savings tip; if `consistency_score < 30`: add consistency tip.

**Relevant Context**
- File: `app.py` — add after `challenges_leave` route.
- "Last 30 days" date range: use `datetime.date.today() - datetime.timedelta(days=30)`.
- Keep all logic in Python; no JS needed for the score display.
- The score ring (SVG circle animation) in the template uses an inline `<style>` with a
  CSS custom property set by an inline `<script>` block — this is the **only** JS in this feature.

---

### Phase 2 Sub-Task C — Student Survival Mode Route and Logic

**Status:** [ ] pending

**Intent**
Add `GET /survival` and `POST /survival/set` for the Survival Mode feature. The student sets
their monthly allowance; the app computes daily limit, today's spending, remaining balance,
and an estimated "money runway" in days.

**Expected Outcomes**
- `GET /survival` renders `survival.html` with:
  - `allowance_row` — current month's allowance row (or None).
  - `allowance` — float amount (or 0 if not set).
  - `spent_this_month` — total expenses this month.
  - `remaining` — `allowance - spent_this_month`.
  - `days_in_month` — total days in the current calendar month.
  - `days_elapsed` — days elapsed since the 1st of the month (inclusive of today).
  - `days_left` — `days_in_month - days_elapsed`.
  - `daily_limit` — `allowance / days_in_month` (ideal daily spend).
  - `daily_actual` — `spent_this_month / days_elapsed` if days_elapsed > 0 else 0.
  - `runway_days` — `remaining / daily_actual` rounded down, capped at `days_left`.
    If `daily_actual == 0`: show `days_left` as runway.
  - `status` — `"safe"` / `"caution"` / `"danger"` based on remaining vs daily_limit*days_left.
  - `active_page="survival"`.
- `POST /survival/set` — validates positive amount; upserts into `allowance`; redirects.

**Todo List**
1. Add a helper `days_in_month(year, month)` using Python's `calendar.monthrange`.
2. Add `GET /survival` route with all computed values above.
3. Add `POST /survival/set` route: validate positive float; `INSERT OR REPLACE INTO allowance`.
4. Status logic:
   - `"safe"` if `remaining >= daily_limit * days_left * 0.8`
   - `"caution"` if `remaining >= daily_limit * days_left * 0.4`
   - `"danger"` otherwise (including negative remaining)

**Relevant Context**
- File: `app.py` — add after `health` route; add `import calendar` at top.
- `calendar.monthrange(year, month)[1]` returns total days in the month.
- Guard against division by zero for `daily_actual` and `runway_days`.
- `allowance` table uses same `INSERT OR REPLACE` upsert pattern as `budgets`.

---

### Phase 2 Sub-Task D — Smart Spending Alerts Route and Logic

**Status:** [ ] pending

**Intent**
Add routes for the student to set per-category alert thresholds. Alerts are evaluated on the
Overview (`GET /`) page and injected into the existing flash/notice area as non-dismissible
warning cards. Alerts are also shown on a dedicated management page.

**Expected Outcomes**
- `GET /alerts` renders `alerts.html` with:
  - `alert_rules` — all rows from `alerts` table with current-month spending for each category.
  - `triggered` — list of dicts for rules where `spent >= threshold * 0.8` this month.
- `POST /alerts/set` — upserts a threshold for a given category; redirects.
- `POST /alerts/delete/<int:alert_id>` — deletes the rule; redirects.
- In `GET /` (`index()`), compute `triggered_alerts` (same logic) and pass to `index.html`
  so the overview page shows a summary warning banner if any alerts are active.

**Expected SQL patterns**
- Upsert: `INSERT OR REPLACE INTO alerts (category, threshold) VALUES (?, ?)`
  (requires `category` to have `UNIQUE` constraint — already in schema above).
- Spent this month per category: same `strftime('%Y-%m', date)` pattern used throughout.

**Todo List**
1. Add `GET /alerts` route.
2. Add `POST /alerts/set` route: validate category not blank, threshold positive float; upsert.
3. Add `POST /alerts/delete/<int:alert_id>` route: delete; redirect.
4. Create `templates/alerts.html`.
5. In `app.py` `index()`: after the existing queries, query `alerts` table; for each rule,
   compute this month's spending for that category; build `triggered_alerts` list; pass to template.
6. In `templates/index.html`: if `triggered_alerts` is non-empty, show a compact warning section
   above the add-expense form.

**Relevant Context**
- File: `app.py` — `index()` function already has 7 queries; this adds up to N more (one per alert rule). Keep alert query in a loop over `alerts` rows.
- Alert triggers at **80% of threshold** (warning) and at **100%** (exceeded).
- `alerts` table has `UNIQUE` on `category` so `INSERT OR REPLACE` works as an upsert.
- The alert banner in `index.html` should be dismissible via a small × link that uses
  a lightweight `<style>` + checkbox CSS trick (no JS required).

---

### Phase 2 Sub-Task E — Money Achievement System Route and Logic

**Status:** [ ] pending

**Intent**
Add `GET /achievements` to show all badges, which ones the student has earned, and an
auto-evaluation function that checks badge criteria against live data and awards new badges
on page load (idempotent — won't double-award).

**Badge evaluation logic (all checked server-side in Python)**

| Badge key | Criterion query |
|---|---|
| `first_expense` | `SELECT COUNT(*) FROM expenses` > 0 |
| `week_streak` | 7 consecutive calendar dates each with ≥ 1 expense in last 30 days |
| `budget_keeper` | Any month in `budgets` where spent ≤ amount |
| `goal_achieved` | Any goal where `saved >= target` |
| `frugal_week` | Any 7-day rolling window where SUM(amount) < 500 |
| `challenge_win` | Any `user_challenges` with `status = 'completed'` OR any challenge where spent < limit at month end |
| `no_splurge` | 3 consecutive calendar dates with zero expenses (gap in expenses table) |
| `savings_starter` | Any goal with `saved > 0` |

**Expected Outcomes**
- `GET /achievements` renders `achievements.html` with:
  - `badges` — list of all achievement dicts with `is_earned` bool and `earned_at` date.
  - `earned_count` — integer count of earned badges.
  - `streak_days` — current consecutive daily expense streak (integer, used for a streak counter).
  - `active_page="achievements"`.
- New badges are auto-awarded by calling `evaluate_badges(conn)` inside the route before
  querying. This function is idempotent (checks `user_badges` before inserting).

**Todo List**
1. Write `evaluate_badges(conn)` helper function in `app.py`:
   - For each of 8 badge keys: run the criterion query; if met and not already in `user_badges`,
     INSERT INTO `user_badges`.
2. Write `get_streak(conn)` helper: find longest current consecutive-day streak in expenses.
3. Add `GET /achievements` route: call `evaluate_badges(conn)`, query all achievements
   left-joined to `user_badges`, compute `streak_days`, pass to template.

**Relevant Context**
- File: `app.py` — add `evaluate_badges` and `get_streak` as module-level helper functions
  (not routes) before the route definitions.
- `week_streak` and `no_splurge` require checking consecutive calendar dates. Fetch the
  DISTINCT dates as a sorted Python list and iterate to find gaps.
- `frugal_week` requires checking rolling 7-day windows. Fetch all expense rows ordered by
  date and use a sliding window in Python.
- Also call `evaluate_badges(conn)` inside `index()` so new badges are awarded when the
  student returns to the overview page.

---

### Phase 2 Sub-Task F — Spending Calendar Heatmap

**Status:** [ ] pending

**Intent**
Add a calendar heatmap SVG section to `templates/analytics.html` showing daily spending
intensity for the current month. Each day cell is coloured by spend amount using 5 intensity
levels. All data is computed server-side; the SVG is generated entirely in Jinja2.

**Heatmap colour scale (using CSS variables)**
| Level | Condition | Colour |
|---|---|---|
| 0 (none) | amount = 0 | `#2D2A47` (surface2) |
| 1 (low) | 0 < amount ≤ daily_avg | `rgba(139,120,246,0.25)` |
| 2 (medium) | daily_avg < amount ≤ 2×daily_avg | `rgba(139,120,246,0.55)` |
| 3 (high) | 2×daily_avg < amount ≤ 3×daily_avg | `rgba(139,120,246,0.80)` |
| 4 (very high) | amount > 3×daily_avg | `#8B78F6` |

**SVG layout**
- One cell per day of the current month, arranged in a 7-column grid (Mon–Sun).
- Cell size: 28×28px with 4px gap.
- Month name + year shown above the grid.
- Day-of-week headers (M T W T F S S) in the first row.
- Tooltip-style title attribute on each cell: `"DD Mon: ₹amount"`.
- Computed entirely in Python (day-of-week offsets, cell positions) and passed as
  `heatmap_data` to the template.

**Expected Outcomes**
- `GET /analytics` passes two new variables: `heatmap_data` and `heatmap_month_label`.
- `heatmap_data` is a list of dicts: `{day, date_str, amount, level, col, row}`.
- `analytics.html` renders the heatmap SVG below the bar chart.
- The heatmap is fully static SVG with no JS interaction.

**Todo List**
1. In `app.py` `analytics()` route, add heatmap computation:
   - Get current month's daily spending: `SELECT date, SUM(amount) FROM expenses WHERE strftime('%Y-%m',date)=? GROUP BY date`.
   - Build a dict of `{date_str: total}`.
   - Loop over all days of the current month using `calendar.monthrange`.
   - For each day, compute `col` (day-of-week 0–6, Mon=0) and `row` (week index), and intensity `level` (0–4).
   - First week row offset: the weekday of the 1st day of the month.
2. Update `render_template("analytics.html", ...)` call to include `heatmap_data` and `heatmap_month_label`.
3. In `analytics.html`, add the calendar SVG section below the bar chart card.

**Relevant Context**
- `import calendar` is already needed for Sub-Task C; ensure it's imported at the top of `app.py`.
- Use `datetime.date(year, month, day).weekday()` for Mon=0 … Sun=6 mapping.
- SVG cell x: `col * 32 + 10`; cell y: `(row + 1) * 32 + 10` (row 0 = day-of-week headers).
- Guard against `daily_avg == 0` when computing intensity levels.

---

### Phase 2 Sub-Task G — New Templates and CSS

**Status:** [ ] pending

**Intent**
Create all new templates, update existing ones for the new features, and add CSS for the
score ring, heatmap cells, alert cards, and badge grid.

**New templates**
- `templates/health.html` — Financial Health Score (score ring, pillar bars, advice)
- `templates/survival.html` — Student Survival Mode (allowance form, runway card)
- `templates/alerts.html` — Alert rules management
- `templates/achievements.html` — Badges grid + streak counter

**Existing templates modified**
- `templates/base.html` — add 4 new sidebar links (Health Score, Survival Mode, Alerts, Achievements)
- `templates/analytics.html` — add heatmap SVG section
- `templates/index.html` — add triggered-alerts warning section

**New CSS classes needed**
- `.score-ring-wrap` / `.score-ring` — SVG circle with animated stroke-dashoffset
- `.pillar-row` / `.pillar-label` — health score pillar breakdown
- `.survival-card` — large runway display card
- `.runway-number` — big bold runway days display
- `.status-safe` / `.status-caution` / `.status-danger` — survival status colours
- `.alert-card` / `.alert-triggered` — alert rule rows
- `.badge-grid` / `.badge-card` / `.badge-card.earned` / `.badge-card.locked` — achievements
- `.streak-banner` — streak counter display
- `.heatmap-wrap` — calendar heatmap container
- `@media (max-width: 768px)` — badge-grid stacks to 2-column

**New sidebar links to add in `base.html`**
| Label | Icon | Route | active_page key |
|---|---|---|---|
| Health Score | 💚 | `/health` | `health` |
| Survival Mode | 🚨 | `/survival` | `survival` |
| Alerts | 🔔 | `/alerts` | `alerts` |
| Achievements | 🎖️ | `/achievements` | `achievements` |

**Score ring SVG spec**
- Circle `r=54`, `cx=65`, `cy=65`, SVG `viewBox="0 0 130 130"`.
- `stroke-dasharray = circumference = 2 * π * 54 ≈ 339`.
- `stroke-dashoffset = circumference - (score / 100 * circumference)`.
- Background track: stroke `#2D2A47`, fill `none`.
- Score arc: stroke `#8B78F6` (or `#f87171` if score < 40), stroke-linecap `round`.
- Score number and grade letter rendered as SVG `<text>` elements in the centre.
- The `stroke-dashoffset` is set via an inline `style` attribute computed in Jinja2:
  `style="stroke-dashoffset: {{ 339 - (health_score / 100 * 339)|round|int }}"`.
  No JavaScript needed.

---

### Phase 2 Testing Requirements

| Test | Method | Expected |
|---|---|---|
| DB migration idempotency | Run `python database.py` twice | No errors, no duplicate seed rows |
| `GET /health` | `test_client().get('/health')` | 200, score 0–100 in response |
| `GET /survival` with no allowance | `test_client().get('/survival')` | 200, renders without crash |
| `POST /survival/set` valid | POST `amount=3000` | 200 redirect, row in DB |
| `POST /survival/set` invalid | POST `amount=-100` | flash error shown |
| `GET /alerts` | `test_client().get('/alerts')` | 200 |
| `POST /alerts/set` valid | POST `category=Food, threshold=500` | row in DB |
| `POST /alerts/set` invalid | POST `threshold=-50` | flash error |
| `GET /achievements` | `test_client().get('/achievements')` | 200, 8 badges in response |
| Badge auto-award `first_expense` | Add 1 expense then GET /achievements | badge earned |
| `GET /analytics` with heatmap | `test_client().get('/analytics')` | 200, heatmap_data non-empty this month |
| Index triggered_alerts | Set alert, add expense above 80% | warning appears on GET / |
| Existing routes unbroken | All 15 original routes | 200 or redirect |

---

### Phase 2 Implementation Order

```
Phase2-A (DB)
  → Phase2-B (Health Score route)
  → Phase2-C (Survival Mode route)   -- requires calendar import
  → Phase2-D (Alerts route + index() update)
  → Phase2-E (Achievements route + evaluate_badges helper)
  → Phase2-F (Heatmap: update analytics() + analytics.html)
    → Phase2-G (All new templates + CSS additions + base.html sidebar update)
```

---

## Updated Non-Goals

- User login or authentication.
- External APIs, cloud database, API keys, AI/ML services.
- Paid third-party chart or UI libraries.
- Edit/update of an existing expense.
- Mobile app or PWA.
- `dateutil` or any package beyond Flask (stdlib `calendar` and `datetime` are used).
- Push notifications or email alerts.

---

---

# ZENVORA Phase 3 — SpendSense + Student Profile

**"Before You Spend, Know Your Future."**
Added on top of fully implemented Phase 1 (9 sub-tasks) and Phase 2 (7 sub-tasks, 51/51 tests passing).

---

## Phase 3 Overview

Two new features:

### Feature A — ZENVORA SpendSense: Purchase Impact Simulator
A pure **simulation engine**. The student enters a planned purchase (amount + category) and
instantly sees the projected financial impact across five dimensions — without ever writing
a single row to the database.

### Feature B — Student Profile
A minimal personal identity layer: Full Name, optional profile photo (stored as a file upload),
and optional short bio. No login, email, phone, or college details. Profile is stored in a new
single-row `profile` SQLite table.

---

## What is preserved from Phase 1 & 2
- All 22 existing routes — none removed, none broken.
- All 9 existing database tables — no DROP, no ALTER.
- All existing CSS class names.
- Indian Rupees (₹) throughout.
- `static/style.css` total 1261 lines — only appended to.

---

## Phase 3 Database Design

### New table: `profile`
Single-row config table. At most one row (id=1, enforced by UNIQUE on a sentinel column).
```
id         INTEGER PRIMARY KEY AUTOINCREMENT
full_name  TEXT    NOT NULL DEFAULT 'Student'
bio        TEXT    DEFAULT ''
photo_path TEXT    DEFAULT ''   -- relative path under static/uploads/
```

No new tables are needed for SpendSense — it reads from existing tables and runs all
calculations in Python memory without touching the database.

---

## Phase 3 New Files

| File | Purpose |
|---|---|
| `templates/spendsense.html` | SpendSense simulator page |
| `templates/profile.html` | Student profile view/edit page |
| `static/uploads/` | Profile photo upload directory |

## Phase 3 Modified Files

| File | Change |
|---|---|
| `database.py` | Add `profile` table; create `static/uploads/` dir |
| `app.py` | Add SpendSense route + simulation engine; profile routes; inject profile name into all render_template calls via `g` object |
| `templates/base.html` | Add SpendSense + Profile sidebar links; show student name in sidebar footer |
| `static/style.css` | SpendSense card styles, impact meter, recommendation pill, profile card CSS |

---

## Phase 3 Sub-Tasks

---

### Phase 3 Sub-Task 1 — Database Migration (profile table + uploads dir)

**Status:** [ ] pending

**Intent**
Add the `profile` table to `init_db()` using `CREATE TABLE IF NOT EXISTS`. Also ensure
`static/uploads/` exists on disk (create it if not). No existing tables touched.

**Expected Outcomes**
- Running `init_db()` on the existing DB adds only the `profile` table, leaving all 9 existing tables intact.
- `static/uploads/` directory exists after `init_db()` runs.
- `python database.py` completes without errors; prints all 10 table names.

**Todo List**
1. Add `CREATE TABLE IF NOT EXISTS profile (...)` to `init_db()` after the `user_badges` table.
2. Add `os.makedirs(uploads_dir, exist_ok=True)` after the commit, where `uploads_dir` is
   `os.path.join(os.path.dirname(__file__), "static", "uploads")`.
3. Run `python database.py` and confirm 10 tables + uploads dir.

**Relevant Context**
- File: `database.py` — `init_db()` ends at line 149. Insert after `user_badges` creation.
- Sentinel column not needed — `INSERT OR IGNORE` with a fixed id=1 will be used in the
  profile route to ensure exactly one row.

---

### Phase 3 Sub-Task 2 — SpendSense Simulation Engine Route

**Status:** [ ] pending

**Intent**
Add `GET /spendsense` (the simulator page) and `POST /spendsense/simulate` (the calculation
endpoint). The POST reads the form, runs all calculations in Python, and returns the results
back to the same template — **never inserts into `expenses`**.

**GET /spendsense**
Renders the simulator form with pre-populated context:
- `current_month` — YYYY-MM.
- `monthly_budget` — budget amount for current month (or None).
- `spent_this_month` — current month's total expenses.
- `allowance` — allowance for current month (or 0).
- `goals` — all active goals (not yet achieved).
- `daily_avg` — historical daily average spend.
- `result` — None (no simulation run yet).

**POST /spendsense/simulate**
Accepts: `amount` (positive float), `category` (text, optional).
Runs pure Python calculations. Returns the same template with a `result` dict containing:

```python
result = {
    "amount":           float,          # the simulated purchase
    "category":         str,
    # --- Monthly balance impact ---
    "new_spent":        float,          # spent_this_month + amount
    "new_remaining_allowance": float,   # allowance - new_spent (or None if no allowance)
    "allowance_pct":    float,          # new_spent / allowance * 100 (or None)
    # --- Budget impact ---
    "has_budget":       bool,
    "budget_amount":    float | None,
    "new_budget_remaining": float|None, # budget - new_spent
    "budget_pct_after": float | None,   # new_spent / budget * 100
    "budget_status":    str,            # "within" | "warning" | "over"
    # --- Daily safe-to-spend impact ---
    "days_left":        int,            # remaining days in month
    "new_daily_safe":   float,          # (allowance - new_spent) / days_left; None if no allowance or days_left=0
    "current_daily_safe": float | None,
    "daily_impact":     float | None,   # new_daily_safe - current_daily_safe (negative = tighter)
    # --- Savings goals impact ---
    "goals_impact":     list,           # each: {name, target, saved, progress_pct, new_progress_pct, affected}
    # affected=True when category matches goal name (heuristic) or when it tightens runway significantly
    # --- Health score impact ---
    "current_score":    int,
    "simulated_score":  int,            # re-run health score formula with new_spent substituted
    "score_delta":      int,            # simulated - current (negative = worse)
    # --- Recommendation ---
    "recommendation":   str,            # "safe" | "caution" | "avoid"
    "recommendation_reasons": list[str],
}
```

**Recommendation logic (server-side, deterministic)**
- `"avoid"` if ANY of:
  - `budget_status == "over"` (would exceed budget)
  - `new_remaining_allowance < 0` (would exceed allowance)
  - `score_delta <= -10` (health score drops 10+ points)
- `"caution"` if ANY of:
  - `budget_pct_after >= 85` (within 15% of budget limit)
  - `allowance_pct >= 85`
  - `score_delta < 0`
  - `new_daily_safe < daily_avg * 0.5` (daily headroom drops below half of avg)
- `"safe"` otherwise

**Simulated health score formula**
Reuse the same 4-pillar formula from `health()`, but substitute `new_spent` for the
current month's spending in the budget compliance pillar. The other three pillars are
unchanged (they don't change from a single purchase).

**Future Month Predictor (embedded in GET /spendsense)**
Using last 3 months of daily averages:
- Compute average daily spend over last 3 months.
- Multiply by days remaining in current month.
- Add to current month's spending.
- Result: `predicted_month_end` — estimated month-end total.
- Compare to budget/allowance to predict surplus or deficit.

**Todo List**
1. Add `GET /spendsense` route: query all required context data; compute `predicted_month_end`;
   pass with `result=None, active_page="spendsense"`.
2. Add `POST /spendsense/simulate` route:
   a. Validate `amount` (positive float) and `category` (non-empty string).
   b. Query existing context (same as GET).
   c. Run all 5 impact calculations in Python.
   d. Build `result` dict.
   e. Apply recommendation logic.
   f. Return `render_template("spendsense.html", ..., result=result)` — do NOT redirect.
3. Never call `conn.execute("INSERT ...")` for expenses in this route.

**Relevant Context**
- File: `app.py` — add after `achievements` route, before `if __name__`.
- Reuse `month_ago()` and `current_month()` helpers already in `app.py`.
- Simulated health score: extract the budget compliance sub-formula into a helper
  `_budget_score(conn, override_month=None, override_spent=None)` to avoid code duplication.
- Goals impact heuristic: mark a goal as "affected" if `category.lower()` appears in
  `goal.name.lower()` OR if `new_daily_safe < daily_avg * 0.7` (tighter spending affects all goals).
- Guard `days_left == 0` → `new_daily_safe = None`.

---

### Phase 3 Sub-Task 3 — Student Profile Routes

**Status:** [ ] pending

**Intent**
Add `GET /profile` (view/edit form) and `POST /profile/save` (save changes). Profile photo
is uploaded as a file, stored in `static/uploads/`, and the filename saved in the DB. If no
photo is uploaded, the existing path is preserved.

**Expected Outcomes**
- `GET /profile` renders `profile.html` with the current profile row (or defaults if none).
- `POST /profile/save` updates `full_name` and `bio`; if a file is uploaded, saves it to
  `static/uploads/<timestamp>_<safe_filename>` and updates `photo_path`.
- Validation: `full_name` must not be blank; file must be an image (jpg/png/gif/webp) if provided.
- After save, redirects to `GET /profile` with a success flash.
- Student name appears in the sidebar footer of all pages.

**Todo List**
1. Add `GET /profile` route: `SELECT * FROM profile WHERE id=1`; if no row, use defaults
   `{full_name:"Student", bio:"", photo_path:""}`.
2. Add `POST /profile/save`:
   - Validate `full_name` not blank.
   - If file uploaded: check extension; save to `static/uploads/`; update `photo_path`.
   - `INSERT OR REPLACE INTO profile (id, full_name, bio, photo_path) VALUES (1, ?, ?, ?)`.
3. Add `@app.before_request` handler that loads the profile name into Flask `g.profile_name`
   for use in `base.html`.
4. Update `base.html` sidebar footer to show `{{ g.profile_name }}` instead of static text.

**Relevant Context**
- File: `app.py` — add after SpendSense routes; add `import os` (already imported via `database`
  but add explicitly); add `from flask import g` to imports; add `from werkzeug.utils import secure_filename`.
- Photo file naming: `f"{int(datetime.datetime.now().timestamp())}_{secure_filename(file.filename)}"`.
- Allowed extensions: `{'.jpg', '.jpeg', '.png', '.gif', '.webp'}`.
- `INSERT OR REPLACE INTO profile` with fixed `id=1` ensures at most one row.
- `app.config['MAX_CONTENT_LENGTH']` should be set to `2 * 1024 * 1024` (2 MB) to limit upload size.
- `g.profile_name` is loaded via `before_request`; default to `"Student"` if no profile row.

---

### Phase 3 Sub-Task 4 — SpendSense Template

**Status:** [ ] pending

**Intent**
Build `templates/spendsense.html` — a visually striking, interactive page. The simulation
form is on the left; the result panel (hidden until simulation runs) appears on the right.
Pure HTML + CSS + minimal vanilla JS (show/hide the result panel, animate the impact meters).

**Page layout**
```
┌─────────────────────────────────────────────────────┐
│  SpendSense Header: "Before You Spend, Know Your    │
│  Future." — Future Month Predictor banner            │
├──────────────────────┬──────────────────────────────┤
│  Simulation Form     │  Impact Results Panel        │
│  · Amount (₹)        │  · Recommendation pill       │
│  · Category          │  · 5 impact cards            │
│  · [Simulate] btn    │    - Monthly balance         │
│                      │    - Budget impact           │
│  Current Context     │    - Daily safe-to-spend     │
│  mini-cards:         │    - Goals impact            │
│  · This month spent  │    - Health score delta      │
│  · Budget remaining  │                              │
│  · Daily safe limit  │                              │
└──────────────────────┴──────────────────────────────┘
```

**Recommendation pill colours**
- `"safe"` → Electric Purple background, white text, ✓ icon
- `"caution"` → Amber (`#fb923c`) background, dark text, ⚠ icon
- `"avoid"` → Red (`#f87171`) background, white text, ✕ icon

**Impact cards**
Each impact card shows: current value → after value, with a coloured delta badge.
- Green delta = improvement / no change.
- Amber delta = slight worsening.
- Red delta = significant worsening.

**JavaScript (minimal, inline)**
- Show the result panel only after the form is submitted (initially hidden via CSS).
- Animate a number count-up on the health score delta (optional, < 10 lines of JS).
- No external JS libraries.

**Future Month Predictor banner**
- Shows predicted month-end balance and status (surplus/deficit).
- Displayed at top regardless of whether a simulation has been run.

**Todo List**
1. Create `templates/spendsense.html` extending `base.html`.
2. Build the two-column layout (CSS grid on desktop, stacked on mobile).
3. Build the simulation form card.
4. Build "current context" mini-cards row.
5. Build the result panel: recommendation pill + 5 impact cards.
6. Build the Future Month Predictor banner.
7. Add minimal inline JS: form submit reveals result panel.

**Relevant Context**
- CSS classes to reuse: `.card`, `.card-title`, `.btn`, `.btn-primary`, `.stat-row`, `.stat-card`,
  `.progress-bar`, `.progress-fill`, `.form-group`, `.category-badge`, `.total-banner`.
- New CSS classes needed: `.spendsense-layout`, `.impact-card`, `.rec-pill`, `.rec-pill--safe`,
  `.rec-pill--caution`, `.rec-pill--avoid`, `.delta-badge`, `.predictor-banner`.
- Result panel should have `id="result-panel"` and start with `display:none` via inline style;
  JS removes that style after form submit.

---

### Phase 3 Sub-Task 5 — Profile Template

**Status:** [ ] pending

**Intent**
Build `templates/profile.html` — a clean profile card with an edit form. The photo is
displayed as a circular avatar (or a placeholder initial if no photo). The form allows
updating name, bio, and uploading a new photo.

**Expected Outcomes**
- Profile page shows: avatar (photo or initial), full name, bio.
- Inline edit form below (or same card) for updating all three fields.
- Photo upload input (file, accepts image types).
- If photo is set, display it; otherwise show a large initial letter circle.

**Todo List**
1. Create `templates/profile.html` extending `base.html`.
2. Build profile display card (avatar + name + bio).
3. Build edit form (`enctype="multipart/form-data"`).
4. Show photo preview using `url_for('static', filename='uploads/' + profile.photo_path)`
   if `photo_path` is set; otherwise show initial avatar.

**Relevant Context**
- Form `enctype="multipart/form-data"` is required for file upload.
- Avatar circle CSS: `border-radius: 50%; width: 80px; height: 80px; object-fit: cover`.
- Initial avatar: use the first letter of `full_name` as text inside a styled div.

---

### Phase 3 Sub-Task 6 — CSS Additions and Sidebar Update

**Status:** [ ] pending

**Intent**
Add all new CSS for Phase 3 to `static/style.css`. Update `base.html` sidebar with
SpendSense and Profile links. Show `g.profile_name` in the sidebar footer.

**New sidebar links to add**
| Label | Icon | Route | active_page key |
|---|---|---|---|
| SpendSense | ✨ | `/spendsense` | `spendsense` |
| Profile | 👤 | `/profile` | `profile` |

**New CSS classes**
- `.spendsense-layout` — 2-column CSS grid (60/40 split), stacks on mobile.
- `.spendsense-context-row` — horizontal flex row of 3 mini context cards.
- `.impact-card` — individual impact result card with header + before/after values.
- `.impact-arrow` — the `→` separator between before/after values.
- `.rec-pill` / `.rec-pill--safe` / `.rec-pill--caution` / `.rec-pill--avoid` — recommendation pill.
- `.delta-badge` / `.delta-badge--good` / `.delta-badge--warn` / `.delta-badge--bad` — coloured delta.
- `.predictor-banner` — future month predictor top banner.
- `.profile-card` / `.profile-avatar` / `.profile-initial` — profile display.
- Responsive: `.spendsense-layout` stacks to 1 column on mobile.

---

### Phase 3 Testing Requirements

| Test | Expected |
|---|---|
| DB migration idempotency (10 tables) | No errors, `profile` table exists |
| `GET /spendsense` | 200, form shown, predictor banner shown |
| `POST /spendsense/simulate` valid | 200, `result` populated, no INSERT into expenses |
| `POST /spendsense/simulate` negative amount | flash error |
| `POST /spendsense/simulate` blank category | flash error |
| Recommendation "avoid" triggers correctly | budget_pct_after > 100 → "avoid" |
| Recommendation "safe" for small purchase | small amount on no-budget account → "safe" |
| `GET /profile` | 200, defaults shown if no row |
| `POST /profile/save` valid | 200, row in DB |
| `POST /profile/save` blank name | flash error |
| Photo upload valid | file saved in uploads/, path in DB |
| Photo upload invalid extension | flash error |
| `g.profile_name` in base.html | Student name appears in sidebar |
| All 22 existing routes | 200 or expected redirect — no regression |
| Existing expense records preserved | COUNT unchanged |

---

### Phase 3 Implementation Order

```
Phase3-1 (DB migration)
  → Phase3-2 (SpendSense routes)
  → Phase3-3 (Profile routes + before_request)
    → Phase3-4 (SpendSense template)
    → Phase3-5 (Profile template)
      → Phase3-6 (CSS + sidebar update)
        → Phase3-Tests (full test suite)
```

---

## Phase 3 Non-Goals (Explicit)

- SpendSense must NEVER insert simulated purchases into `expenses` — this is a hard constraint.
- No login, email, phone, college details in profile.
- No external AI, ML, or paid APIs.
- No new Python packages beyond stdlib + Flask (werkzeug is part of Flask).
- Photo upload is optional; the app works fully without it.
- No social sharing or export features.
