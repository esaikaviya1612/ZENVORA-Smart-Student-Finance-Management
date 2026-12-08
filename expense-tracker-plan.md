# Student Expense Tracker — Plan

## Top-Level Overview

Build a simple, single-user web app that runs on localhost using **Python Flask** and **SQLite**.
Students can add, view, filter, and delete expenses. A monthly total is shown on the main page.
No login, no external APIs, no complex libraries — just Flask, SQLite, HTML/CSS, and Jinja2 templates.

---

## Architecture at a Glance

- `app.py` — Flask application, all routes
- `database.py` — SQLite schema creation and helper
- `expenses.db` — auto-created SQLite database file
- `templates/index.html` — main page: add form + filtered expense list + monthly total
- `templates/summary.html` — spending totals grouped by category
- `static/style.css` — clean, minimal browser styling

---

## Sub-Tasks

---

### Sub-Task 1 — Project Scaffold & Database Setup

**Status:** [x] done

**Intent**
Create the project folder structure and initialise the SQLite database with the expenses table.
Everything else depends on this existing first.

**Expected Outcomes**
- Project files and folders are in place.
- Running `python database.py` (or importing it) creates `expenses.db` with the correct schema.
- The `expenses` table has columns: `id`, `amount`, `category`, `date`, `note`.

**Todo List**
1. Create the top-level project folder `Student_Expense_Tracker/`.
2. Create `database.py` with an `init_db()` function that connects to `expenses.db` and creates the `expenses` table if it does not exist.
3. Create empty placeholder files: `app.py`, `static/style.css`, `templates/index.html`, `templates/summary.html`.
4. Verify the database initialises correctly by running `database.py` directly.

**Relevant Context**
- Use Python's built-in `sqlite3` — no extra install needed.
- Table schema: `id INTEGER PRIMARY KEY AUTOINCREMENT`, `amount REAL NOT NULL`, `category TEXT NOT NULL`, `date TEXT NOT NULL`, `note TEXT`.

---

### Sub-Task 2 — Flask App & Core Routes

**Status:** [x] done

**Intent**
Build the Flask application with all four routes: view list, add expense, delete expense, and
category summary. This wires together the database and the templates.

**Expected Outcomes**
- `GET /` returns the main page (expense list + add form).
- `POST /add` inserts a new expense and redirects to `/`.
- `POST /delete/<id>` deletes the matching expense and redirects to `/`.
- `GET /summary` returns totals grouped by category.
- `python app.py` starts the server on `http://127.0.0.1:5000` with no errors.

**Todo List**
1. In `app.py`, import Flask, sqlite3, and `init_db` from `database.py`. Call `init_db()` on startup.
2. Add a `get_db()` helper that returns a connection with `row_factory = sqlite3.Row`.
3. Implement `GET /` — query all expenses ordered by date descending; pass them to `index.html`.
4. Implement `POST /add` — read `amount`, `category`, `date`, `note` from `request.form`; INSERT into the database; redirect to `/`.
5. Implement `POST /delete/<int:id>` — DELETE the row with matching id; redirect to `/`.
6. Implement `GET /summary` — query `SELECT category, SUM(amount) FROM expenses GROUP BY category`; pass results to `summary.html`.

**Relevant Context**
- Always use parameterised queries (`?` placeholders) to avoid SQL injection.
- Use `redirect(url_for("index"))` after mutating operations (POST–Redirect–GET pattern).
- `sqlite3.Row` allows column access by name in templates, e.g. `e["amount"]`.

---

### Sub-Task 3 — Filter by Category & Month

**Status:** [x] done

**Intent**
Add inline filtering to the main expense list so students can narrow results by category and/or
month without leaving the page. No separate filter page is needed.

**Expected Outcomes**
- Two dropdowns appear above the expense list: one for category, one for month (YYYY-MM format).
- Selecting a value re-submits the page via `GET /` with query parameters.
- The expense list and monthly total both reflect the active filter.
- Both dropdowns are populated dynamically from the actual data in the database.

**Todo List**
1. Update `GET /` to read optional `category` and `month` query parameters from `request.args`.
2. Build a SQL query that appends `WHERE` clauses conditionally based on which filters are active.
3. Compute the monthly total as `SUM(amount)` over the filtered result set.
4. Query the distinct categories and distinct months (formatted `YYYY-MM`) for the dropdown options.
5. Pass the filter values, category list, month list, filtered expenses, and monthly total to `index.html`.
6. In `index.html`, add the two `<select>` dropdowns inside a `<form method="GET" action="/">`. Pre-select the currently active filter value.

**Relevant Context**
- Use `strftime('%Y-%m', date)` in SQLite to group/filter by month.
- A blank/default option (e.g. "All Categories") should clear the filter when selected.
- Monthly total should be computed server-side in SQL, not in the template.

---

### Sub-Task 4 — HTML Templates & CSS Styling

**Status:** [x] done

**Intent**
Build the two HTML templates and a simple CSS stylesheet so the app looks clean and is easy to
use in a browser. No CSS frameworks — plain CSS only.

**Expected Outcomes**
- `index.html` renders: page title, add-expense form, filter dropdowns, expense table with a delete button per row, and the monthly total.
- `summary.html` renders: a table of category totals and a link back to the main page.
- The UI is readable, reasonably spaced, and works in a standard desktop browser.

**Todo List**
1. Build `templates/index.html`:
   - Page heading and nav link to `/summary`.
   - Add-expense form with fields: Amount (number), Category (text), Date (date picker), Note (text, optional), and a Submit button.
   - Filter form with Category dropdown, Month dropdown, and a "Clear" link that goes to `/`.
   - Expense table with columns: Date, Category, Amount, Note, Delete (button/form per row).
   - Monthly total displayed below or above the table.
2. Build `templates/summary.html`:
   - Category totals table.
   - Link back to `/`.
3. Write `static/style.css`:
   - Set a clean font, max-width container centred on the page.
   - Style the form inputs, buttons, and table with consistent spacing.
   - Highlight the monthly total visually (e.g. bold, slightly larger font).
4. Link `style.css` in both templates using Flask's `url_for("static", filename="style.css")`.

**Relevant Context**
- Use `<form method="POST" action="/delete/{{ e['id'] }}">` with a small Submit button for per-row deletion.
- Jinja2 `{% if %}` can pre-select the active filter option: `{% if selected_category == row['category'] %}selected{% endif %}`.
- Keep all styling in `static/style.css`; no inline styles.

---

## Non-Goals

- User authentication or login.
- External APIs or third-party Python packages beyond Flask.
- Charts or graphs (out of scope for this plan).
- Mobile/responsive design (desktop browser is sufficient).
- Edit/update of an existing expense (add + delete covers the use case).

---

## Running the App

```
pip install flask
python app.py
```
Open `http://127.0.0.1:5000` in a browser.
