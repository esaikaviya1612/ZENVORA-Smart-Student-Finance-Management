# ZENVORA "My Money Identity" — Implementation Plan

**Feature tagline:** "Know Who You Are With Money."

---

## Overview

My Money Identity is a premium, futuristic **Financial Identity Profile** — not a standard
user profile page. It is a living, data-driven identity card that reflects the student's
actual financial behaviour. Every metric shown is calculated from real records in the
existing SQLite database. Nothing is fabricated.

### What it is NOT
- Not a login/registration system.
- Not a conventional settings form.
- Not a static "about me" page.

### What it IS
- A personalised financial identity computed live from existing expense, budget, goal,
  challenge, and achievement data.
- A place for minimal personalisation: display name, motto, avatar initial colour.
- A showcase of automatically derived insights: Money Personality, Financial Journey
  Timeline, Savings Journey, earned badges, and health score arc.

---

## New Database Table: `identity`

Single-row config table (id=1 always, enforced with `INSERT OR REPLACE`).

```sql
CREATE TABLE IF NOT EXISTS identity (
    id           INTEGER PRIMARY KEY,
    display_name TEXT    NOT NULL DEFAULT 'Student',
    motto        TEXT    NOT NULL DEFAULT 'Own Your Money. Shape Your Future.',
    avatar_color TEXT    NOT NULL DEFAULT '#8B78F6',
    created_at   TEXT    NOT NULL
)
```

**Column rationale:**
| Column | Purpose | Constraints |
|---|---|---|
| `display_name` | Student's chosen name | Non-blank, max 40 chars |
| `motto` | Personal financial motto | Optional, max 80 chars |
| `avatar_color` | Hex colour for the initial-letter avatar | Must start with `#`, 7 chars |
| `created_at` | First profile creation date (for "journey start" timeline) | ISO date, set once |

**No photo upload** — the avatar is a beautiful large initial-letter circle styled with the
chosen colour. This keeps the feature clean, fast, and dependency-free.

---

## Computed Identity Data (all derived server-side from existing tables)

### 1. Money Personality Type
Determined by analysing spending patterns. Exactly one type is assigned per student based
on a points-based rule engine. All rules use existing SQLite data only.

| Personality | Key | Assigned when… | Icon |
|---|---|---|---|
| **Smart Saver** | `smart_saver` | avg_savings_pct ≥ 60% AND budget compliance ≥ 1 month | 🧠 |
| **Goal Getter** | `goal_getter` | ≥ 1 goal achieved OR avg_savings_pct ≥ 40% | 🏆 |
| **Balanced Spender** | `balanced_spender` | budget compliance ≥ 50% AND consistency ≥ 10 days/30 | ⚖️ |
| **Challenge Champion** | `challenge_champ` | ≥ 1 challenge completed (spent < limit) | ⚡ |
| **Budget Warrior** | `budget_warrior` | ≥ 1 budget set AND under budget ≥ 60% of months | 🛡️ |
| **Mindful Tracker** | `mindful_tracker` | ≥ 20 expenses logged (consistent tracker) | 📊 |
| **Rising Student** | `rising_student` | default — new student with < 5 expenses | 🌱 |

Rules evaluated in priority order: `smart_saver` → `goal_getter` → `challenge_champ` →
`budget_warrior` → `balanced_spender` → `mindful_tracker` → `rising_student`.
The first matching rule wins.

### 2. Financial Health Score
Reused from the existing `health()` route computation (same 4-pillar formula). The score and
grade are computed inline — no duplication of business logic, just the same queries.

### 3. Savings Journey
- `total_saved`: sum of `saved` across all goals.
- `total_target`: sum of `target` across all goals.
- `overall_savings_pct`: `total_saved / total_target * 100` (0 if no goals).
- `active_goals`: count of goals where `saved < target`.
- `achieved_goals`: count of goals where `saved >= target`.

### 4. Monthly Improvement
Compare total expenses in current month vs previous month:
- `current_month_total`
- `prev_month_total`
- `monthly_change_pct`: percentage change (positive = spending more, negative = spending less).
- `is_improving`: True when spending less this month than last.

### 5. Financial Journey Timeline
A list of key milestone events derived from actual data, ordered chronologically:

| Event | Triggered by |
|---|---|
| "Started my ZENVORA journey" | `identity.created_at` |
| "Logged first expense" | MIN(date) FROM expenses |
| "Set first budget" | MIN(month) FROM budgets |
| "Created first savings goal" | MIN(created_at) FROM goals |
| "Earned first badge" | MIN(earned_at) FROM user_badges |
| "Completed first savings goal" | First goal where saved >= target, by created_at |
| "Joined first challenge" | MIN(joined_at) FROM user_challenges |

Events with no data are omitted. Up to 7 events shown.

### 6. Earned Badges (from existing `user_badges` table)
All earned badges, shown as the same icon + title used on the achievements page.

### 7. Expense DNA (top 3 spending categories with percentages)
- Query: `SELECT category, SUM(amount) FROM expenses GROUP BY category ORDER BY SUM DESC LIMIT 3`
- Shows the student's top-3 categories as a mini "DNA" strip.

---

## Route Design

### `GET /identity`
Loads profile row (or defaults), computes all 7 identity dimensions, renders `identity.html`.

**Variables passed to template:**
```python
render_template("identity.html",
    # Profile (editable)
    profile={display_name, motto, avatar_color, created_at},
    # Computed — Money Personality
    personality={key, label, icon, description},
    # Computed — Health Score
    health_score=int,       # 0-100
    grade=str,              # A/B/C/D
    ring_offset=int,        # SVG dashoffset
    circumference=339,
    # Computed — Savings Journey
    savings={total_saved, total_target, overall_pct, active_goals, achieved_goals},
    # Computed — Monthly Improvement
    monthly={current_total, prev_total, change_pct, is_improving},
    # Computed — Timeline
    timeline=[{date, label, icon}],  # chronological, up to 7 items
    # Computed — Earned Badges
    earned_badges=[{title, icon, earned_at}],
    # Computed — Expense DNA
    expense_dna=[{category, total, pct}],  # top 3
    active_page="identity",
)
```

### `POST /identity/save`
Accepts: `display_name`, `motto`, `avatar_color`.
Validates inputs, upserts `identity` table with id=1, redirects to `GET /identity`.

---

## Template Design: `identity.html`

### Layout (desktop: 2-column grid; mobile: single column)

```
┌──────────────────────────────────────────────────────────┐
│  IDENTITY HEADER CARD                                     │
│  [Avatar Circle]  Display Name  •  Motto                 │
│  [Money Personality Badge]  [Health Score ring]          │
│  [Edit Profile button → opens inline form]               │
├─────────────────────────┬────────────────────────────────┤
│  EXPENSE DNA            │  SAVINGS JOURNEY               │
│  Top 3 categories       │  Progress arc + goals count    │
├─────────────────────────┼────────────────────────────────┤
│  MONTHLY IMPROVEMENT    │  EARNED BADGES                 │
│  ↑/↓ vs last month      │  Badge icon grid               │
├─────────────────────────┴────────────────────────────────┤
│  FINANCIAL JOURNEY TIMELINE (full width)                 │
│  Vertical step-line with date + event label              │
└──────────────────────────────────────────────────────────┘
```

### Edit Profile Panel
Triggered by clicking "Edit Identity" button. Uses a CSS checkbox toggle
(no JS required) to reveal an inline edit form below the header card:
- Display Name (text, required, max 40)
- Motto (text, optional, max 80)
- Avatar Color (colour picker `<input type="color">`)
- Save button → `POST /identity/save`

### Avatar Circle
A large circle (100px desktop, 72px mobile) displaying the first letter of `display_name`,
background set to `avatar_color`. Smooth glow border using the chosen colour.

### Money Personality Badge
A wide pill badge with the personality icon and label, coloured uniquely per personality type.

### Financial Journey Timeline
Vertical timeline: left-side dot + vertical line, right-side date + event text.
Dots coloured with Electric Purple. Line is `var(--surface2)`.

---

## CSS New Classes Required

| Class | Purpose |
|---|---|
| `.identity-header` | Main profile header card layout |
| `.identity-avatar` | Large initial-letter circle |
| `.identity-name` | Display name heading |
| `.identity-motto` | Italicised motto text |
| `.personality-badge` | Wide pill for money personality |
| `.personality-badge--smart_saver` through `--rising_student` | Per-personality colours |
| `.identity-grid` | 2-column desktop grid for lower sections |
| `.dna-strip` | Expense DNA category bars |
| `.dna-bar` | Individual DNA bar |
| `.timeline` | Vertical timeline container |
| `.timeline-item` | Single timeline event row |
| `.timeline-dot` | Purple circle on the timeline |
| `.timeline-line` | Vertical connecting line |
| `.identity-edit-toggle` / `.identity-edit-panel` | CSS checkbox-based show/hide edit form |
| `.monthly-delta` | ↑/↓ monthly change indicator |
| `@media (max-width: 768px)` | Stack identity-grid to 1 column |

---

## Sidebar Integration

Add "My Identity" link to `base.html` sidebar, in the second group (after the divider),
before Health Score:

| Label | Icon | Route | active_page key |
|---|---|---|---|
| My Identity | 🪪 | `/identity` | `identity` |

---

## Validation Rules

| Field | Rule |
|---|---|
| `display_name` | Required, non-blank, max 40 characters |
| `motto` | Optional, max 80 characters |
| `avatar_color` | Must match `#RRGGBB` pattern (7 chars starting with `#`) |

---

## Testing Requirements

| Test | Expected |
|---|---|
| DB migration idempotency | 10 tables (including `identity`), no duplicates |
| `GET /identity` with no row | 200, defaults shown |
| `POST /identity/save` valid | 200 redirect, row in DB with correct values |
| `POST /identity/save` blank name | flash error, no DB write |
| `POST /identity/save` long name (>40) | flash error |
| `POST /identity/save` invalid color | flash error |
| `GET /identity` personality computation | Correct type for data state |
| `GET /identity` health score | Same as `GET /health` |
| `GET /identity` timeline | At least "Started journey" event when identity row exists |
| `GET /identity` earned badges | Only shows actually earned badges |
| All 22 existing routes | 200 or expected redirect — no regression |
| Existing expense records preserved | COUNT unchanged |

---

## Implementation Order

```
Step 1: database.py — add identity table
Step 2: app.py — add GET /identity, POST /identity/save, personality engine helper
Step 3: templates/identity.html — full page template
Step 4: static/style.css — append new CSS classes
Step 5: templates/base.html — add sidebar link
Step 6: Tests
```

---

## Non-Goals (Explicit)

- No login, email, phone, or college fields — ever.
- No profile photo upload (avatar is a styled initial circle).
- No fabricated scores — every number comes from actual DB records.
- No external APIs or libraries.
- No changes to any existing route, table, or CSS class.
