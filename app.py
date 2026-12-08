import calendar
import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
from database import init_db, get_db

app = Flask(__name__)
app.secret_key = "zenvora-student-finance-secret"

# Initialise database on startup
init_db()


# ---------------------------------------------------------------------------
# Helper: month arithmetic without dateutil
# ---------------------------------------------------------------------------
def month_ago(today, n):
    """Return 'YYYY-MM' string for n months before today."""
    y, m = today.year, today.month - n
    while m <= 0:
        m += 12
        y -= 1
    return f"{y:04d}-{m:02d}"


def current_month():
    return datetime.date.today().strftime("%Y-%m")


# ===========================================================================
# OVERVIEW (existing — updated with quick-stats + active_page)
# ===========================================================================
@app.route("/", methods=["GET"])
def index():
    conn = get_db()
    today = datetime.date.today()
    this_month = today.strftime("%Y-%m")

    # --- Read filter parameters ---
    sel_category = request.args.get("category", "")
    sel_month = request.args.get("month", "")

    # --- Build filtered expense query ---
    query = "SELECT * FROM expenses WHERE 1=1"
    params = []
    if sel_category:
        query += " AND category = ?"
        params.append(sel_category)
    if sel_month:
        query += " AND strftime('%Y-%m', date) = ?"
        params.append(sel_month)
    query += " ORDER BY date DESC"
    expenses = conn.execute(query, params).fetchall()

    # --- Filtered total ---
    total_query = "SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE 1=1"
    total_params = []
    if sel_category:
        total_query += " AND category = ?"
        total_params.append(sel_category)
    if sel_month:
        total_query += " AND strftime('%Y-%m', date) = ?"
        total_params.append(sel_month)
    monthly_total = conn.execute(total_query, total_params).fetchone()[0]

    # --- Dropdown options ---
    categories = [
        row[0] for row in
        conn.execute("SELECT DISTINCT category FROM expenses ORDER BY category").fetchall()
    ]
    months = [
        row[0] for row in
        conn.execute(
            "SELECT DISTINCT strftime('%Y-%m', date) as m FROM expenses ORDER BY m DESC"
        ).fetchall()
    ]

    # --- Quick-stats for overview cards ---
    total_all_time = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM expenses"
    ).fetchone()[0]

    this_month_total = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE strftime('%Y-%m', date) = ?",
        (this_month,)
    ).fetchone()[0]

    active_goals_count = conn.execute(
        "SELECT COUNT(*) FROM goals WHERE saved < target"
    ).fetchone()[0]

    # --- Triggered alerts for overview warning banner ---
    alert_rows = conn.execute("SELECT * FROM alerts ORDER BY category").fetchall()
    triggered_alerts = []
    for ar in alert_rows:
        spent_cat = conn.execute(
            "SELECT COALESCE(SUM(amount),0) FROM expenses "
            "WHERE category=? AND strftime('%Y-%m',date)=?",
            (ar["category"], this_month)
        ).fetchone()[0]
        if spent_cat >= ar["threshold"] * 0.8:
            triggered_alerts.append({
                "category": ar["category"],
                "threshold": ar["threshold"],
                "spent": round(spent_cat, 2),
                "is_exceeded": spent_cat >= ar["threshold"],
            })

    # --- Auto-evaluate achievement badges ---
    evaluate_badges(conn)

    conn.close()

    return render_template(
        "index.html",
        expenses=expenses,
        monthly_total=monthly_total,
        categories=categories,
        months=months,
        sel_category=sel_category,
        sel_month=sel_month,
        total_all_time=total_all_time,
        this_month_total=this_month_total,
        active_goals_count=active_goals_count,
        triggered_alerts=triggered_alerts,
        active_page="overview",
    )


# ===========================================================================
# ADD EXPENSE (existing)
# ===========================================================================
@app.route("/add", methods=["POST"])
def add_expense():
    amount_raw = request.form.get("amount", "").strip()
    category = request.form.get("category", "").strip()
    date = request.form.get("date", "").strip()
    note = request.form.get("note", "").strip()

    errors = []
    amount = None
    try:
        amount = float(amount_raw)
        if amount <= 0:
            errors.append("Amount must be a positive number.")
    except ValueError:
        errors.append("Amount must be a valid number.")

    if not category:
        errors.append("Category is required.")
    if not date:
        errors.append("Date is required.")

    if errors:
        for msg in errors:
            flash(msg, "error")
        return redirect(url_for("index"))

    conn = get_db()
    conn.execute(
        "INSERT INTO expenses (amount, category, date, note) VALUES (?, ?, ?, ?)",
        (amount, category, date, note),
    )
    conn.commit()
    conn.close()
    flash("Expense added successfully!", "success")
    return redirect(url_for("index"))


# ===========================================================================
# DELETE EXPENSE (existing)
# ===========================================================================
@app.route("/delete/<int:expense_id>", methods=["POST"])
def delete_expense(expense_id):
    conn = get_db()
    conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()
    flash("Expense deleted.", "info")
    return redirect(url_for("index"))


# ===========================================================================
# SUMMARY (existing — updated with active_page)
# ===========================================================================
@app.route("/summary")
def summary():
    conn = get_db()
    totals = conn.execute(
        "SELECT category, SUM(amount) as total FROM expenses "
        "GROUP BY category ORDER BY total DESC"
    ).fetchall()
    grand_total = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM expenses"
    ).fetchone()[0]
    conn.close()
    return render_template(
        "summary.html",
        totals=totals,
        grand_total=grand_total,
        active_page="summary",
    )


# ===========================================================================
# BUDGET PLANNER
# ===========================================================================
@app.route("/budget", methods=["GET"])
def budget():
    today = datetime.date.today()
    sel_month = request.args.get("month", today.strftime("%Y-%m"))

    conn = get_db()

    # Budget row for selected month
    budget_row = conn.execute(
        "SELECT * FROM budgets WHERE month = ?", (sel_month,)
    ).fetchone()

    # Amount spent in that month
    spent = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM expenses "
        "WHERE strftime('%Y-%m', date) = ?",
        (sel_month,)
    ).fetchone()[0]

    # Compute usage
    if budget_row:
        b_amount = budget_row["amount"]
        remaining = b_amount - spent
        actual_pct = round((spent / b_amount) * 100, 1) if b_amount > 0 else 0
        usage_pct = min(actual_pct, 100)
        over_budget = actual_pct > 100
    else:
        b_amount = None
        remaining = None
        actual_pct = 0
        usage_pct = 0
        over_budget = False

    # All budgets with their spent
    all_budget_rows = conn.execute(
        "SELECT * FROM budgets ORDER BY month DESC"
    ).fetchall()
    all_budgets = []
    for row in all_budget_rows:
        s = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM expenses "
            "WHERE strftime('%Y-%m', date) = ?",
            (row["month"],)
        ).fetchone()[0]
        all_budgets.append({
            "month": row["month"],
            "amount": row["amount"],
            "spent": s,
            "remaining": row["amount"] - s,
        })

    conn.close()

    return render_template(
        "budget.html",
        sel_month=sel_month,
        budget_row=budget_row,
        b_amount=b_amount,
        spent=spent,
        remaining=remaining,
        usage_pct=usage_pct,
        actual_pct=actual_pct,
        over_budget=over_budget,
        all_budgets=all_budgets,
        active_page="budget",
    )


@app.route("/budget/set", methods=["POST"])
def budget_set():
    month = request.form.get("month", "").strip()
    amount_raw = request.form.get("amount", "").strip()

    errors = []
    amount = None
    try:
        amount = float(amount_raw)
        if amount <= 0:
            errors.append("Budget amount must be a positive number.")
    except ValueError:
        errors.append("Budget amount must be a valid number.")

    try:
        datetime.datetime.strptime(month, "%Y-%m")
    except ValueError:
        errors.append("Please select a valid month.")

    if errors:
        for msg in errors:
            flash(msg, "error")
        return redirect(url_for("budget"))

    conn = get_db()
    conn.execute(
        "INSERT OR REPLACE INTO budgets (month, amount) VALUES (?, ?)",
        (month, amount)
    )
    conn.commit()
    conn.close()
    flash(f"Budget for {month} set to ₹{amount:,.2f}.", "success")
    return redirect(url_for("budget", month=month))


@app.route("/budget/delete/<month>", methods=["POST"])
def budget_delete(month):
    conn = get_db()
    conn.execute("DELETE FROM budgets WHERE month = ?", (month,))
    conn.commit()
    conn.close()
    flash(f"Budget for {month} removed.", "info")
    return redirect(url_for("budget"))


# ===========================================================================
# ANALYTICS
# ===========================================================================
@app.route("/analytics")
def analytics():
    today = datetime.date.today()
    conn = get_db()

    # Top category
    tc_row = conn.execute(
        "SELECT category, SUM(amount) as t FROM expenses "
        "GROUP BY category ORDER BY t DESC LIMIT 1"
    ).fetchone()
    top_category = dict(tc_row) if tc_row else None

    # Daily average
    avg_row = conn.execute(
        "SELECT COUNT(DISTINCT date), COALESCE(SUM(amount), 0) FROM expenses"
    ).fetchone()
    day_count, total_sum = avg_row[0], avg_row[1]
    daily_avg = round(total_sum / day_count, 2) if day_count > 0 else 0.0

    # Last 6 months bar chart data
    monthly_data = []
    for n in range(5, -1, -1):
        m_str = month_ago(today, n)
        y_int = int(m_str[:4])
        m_int = int(m_str[5:])
        label = datetime.date(y_int, m_int, 1).strftime("%b")
        m_total = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM expenses "
            "WHERE strftime('%Y-%m', date) = ?",
            (m_str,)
        ).fetchone()[0]
        monthly_data.append({"month": m_str, "label": label, "total": round(m_total, 2)})

    max_total = max((row["total"] for row in monthly_data), default=0)
    if max_total == 0:
        max_total = 1  # avoid division by zero in template

    # Month comparison
    cur_m = month_ago(today, 0)
    last_m = month_ago(today, 1)
    cur_total = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE strftime('%Y-%m', date) = ?",
        (cur_m,)
    ).fetchone()[0]
    last_total = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE strftime('%Y-%m', date) = ?",
        (last_m,)
    ).fetchone()[0]
    diff = round(cur_total - last_total, 2)
    pct_change = round((diff / last_total) * 100, 1) if last_total > 0 else None
    comparison = {
        "current_month": cur_m, "current_total": round(cur_total, 2),
        "last_month": last_m, "last_total": round(last_total, 2),
        "diff": diff, "pct_change": pct_change,
    }

    # Category totals for horizontal bars
    cat_rows = conn.execute(
        "SELECT category, SUM(amount) as total FROM expenses "
        "GROUP BY category ORDER BY total DESC"
    ).fetchall()
    category_totals = [dict(r) for r in cat_rows]
    cat_max = max((r["total"] for r in category_totals), default=1)

    # --- Spending Calendar Heatmap (current month) ---
    heatmap_month_label = today.strftime("%B %Y")
    days_in_cur_month = calendar.monthrange(today.year, today.month)[1]
    # Daily totals for current month
    day_rows = conn.execute(
        "SELECT date, COALESCE(SUM(amount),0) as total FROM expenses "
        "WHERE strftime('%Y-%m',date)=? GROUP BY date",
        (cur_m,)
    ).fetchall()
    day_totals = {r["date"]: r["total"] for r in day_rows}

    heatmap_data = []
    first_weekday = datetime.date(today.year, today.month, 1).weekday()  # Mon=0
    for day_num in range(1, days_in_cur_month + 1):
        date_obj = datetime.date(today.year, today.month, day_num)
        date_str = date_obj.isoformat()
        amount = day_totals.get(date_str, 0.0)
        # Intensity level 0-4
        if amount == 0:
            level = 0
        elif daily_avg == 0 or amount <= daily_avg:
            level = 1
        elif amount <= daily_avg * 2:
            level = 2
        elif amount <= daily_avg * 3:
            level = 3
        else:
            level = 4
        # Grid position: col = day-of-week, row = week index
        pos = first_weekday + day_num - 1
        col = pos % 7
        row = pos // 7
        heatmap_data.append({
            "day": day_num,
            "date_str": date_str,
            "amount": round(amount, 2),
            "level": level,
            "col": col,
            "row": row,
        })

    conn.close()

    return render_template(
        "analytics.html",
        top_category=top_category,
        daily_avg=daily_avg,
        monthly_data=monthly_data,
        max_total=max_total,
        comparison=comparison,
        category_totals=category_totals,
        cat_max=cat_max,
        heatmap_data=heatmap_data,
        heatmap_month_label=heatmap_month_label,
        active_page="analytics",
    )


# ===========================================================================
# SAVINGS GOALS
# ===========================================================================
@app.route("/goals")
def goals():
    conn = get_db()
    rows = conn.execute("SELECT * FROM goals ORDER BY created_at DESC").fetchall()
    conn.close()
    goals_list = []
    for row in rows:
        g = dict(row)
        g["progress_pct"] = min(round((g["saved"] / g["target"]) * 100, 1), 100) if g["target"] > 0 else 0
        g["is_achieved"] = g["progress_pct"] >= 100
        goals_list.append(g)
    return render_template("goals.html", goals=goals_list, active_page="goals")


@app.route("/goals/add", methods=["POST"])
def goals_add():
    name = request.form.get("name", "").strip()
    target_raw = request.form.get("target", "").strip()

    errors = []
    target = None
    try:
        target = float(target_raw)
        if target <= 0:
            errors.append("Target amount must be a positive number.")
    except ValueError:
        errors.append("Target amount must be a valid number.")
    if not name:
        errors.append("Goal name is required.")

    if errors:
        for msg in errors:
            flash(msg, "error")
        return redirect(url_for("goals"))

    today = datetime.date.today().isoformat()
    conn = get_db()
    conn.execute(
        "INSERT INTO goals (name, target, saved, created_at) VALUES (?, ?, 0, ?)",
        (name, target, today)
    )
    conn.commit()
    conn.close()
    flash(f"Goal '{name}' created!", "success")
    return redirect(url_for("goals"))


@app.route("/goals/save/<int:goal_id>", methods=["POST"])
def goals_save(goal_id):
    amount_raw = request.form.get("amount", "").strip()
    errors = []
    amount = None
    try:
        amount = float(amount_raw)
        if amount <= 0:
            errors.append("Amount must be a positive number.")
    except ValueError:
        errors.append("Amount must be a valid number.")

    if errors:
        for msg in errors:
            flash(msg, "error")
        return redirect(url_for("goals"))

    conn = get_db()
    row = conn.execute("SELECT * FROM goals WHERE id = ?", (goal_id,)).fetchone()
    if not row:
        flash("Goal not found.", "error")
        conn.close()
        return redirect(url_for("goals"))

    new_saved = min(row["saved"] + amount, row["target"])
    conn.execute("UPDATE goals SET saved = ? WHERE id = ?", (new_saved, goal_id))
    conn.commit()
    conn.close()

    if new_saved >= row["target"]:
        flash(f"🎉 Goal '{row['name']}' achieved!", "success")
    else:
        flash(f"Added ₹{amount:,.2f} to '{row['name']}'.", "success")
    return redirect(url_for("goals"))


@app.route("/goals/delete/<int:goal_id>", methods=["POST"])
def goals_delete(goal_id):
    conn = get_db()
    conn.execute("DELETE FROM goals WHERE id = ?", (goal_id,))
    conn.commit()
    conn.close()
    flash("Goal deleted.", "info")
    return redirect(url_for("goals"))


# ===========================================================================
# CHALLENGES
# ===========================================================================
@app.route("/challenges")
def challenges():
    today = datetime.date.today()
    this_month = today.strftime("%Y-%m")
    conn = get_db()

    # Active user challenges this month
    uc_rows = conn.execute("""
        SELECT uc.id as uc_id, uc.month, uc.joined_at, uc.status,
               c.id as challenge_id, c.title, c.description,
               c.category, c.limit_amount
        FROM user_challenges uc
        JOIN challenges c ON c.id = uc.challenge_id
        WHERE uc.month = ?
        ORDER BY uc.joined_at
    """, (this_month,)).fetchall()

    active = []
    joined_ids = set()
    for uc in uc_rows:
        spent = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM expenses "
            "WHERE category = ? AND strftime('%Y-%m', date) = ?",
            (uc["category"], this_month)
        ).fetchone()[0]
        limit = uc["limit_amount"]
        progress_pct = min(round((spent / limit) * 100, 1), 100) if limit > 0 else 0

        # Determine status
        if spent >= limit:
            status = "failed"
        elif (spent / limit) >= 0.8 if limit > 0 else False:
            status = "at_risk"
        else:
            status = "on_track"

        active.append({
            "uc_id": uc["uc_id"],
            "challenge_id": uc["challenge_id"],
            "title": uc["title"],
            "description": uc["description"],
            "category": uc["category"],
            "limit": limit,
            "spent": round(spent, 2),
            "progress_pct": progress_pct,
            "status": status,
        })
        joined_ids.add(uc["challenge_id"])

    # Available (not yet joined this month)
    all_challenges = conn.execute("SELECT * FROM challenges ORDER BY id").fetchall()
    available = [dict(c) for c in all_challenges if c["id"] not in joined_ids]

    conn.close()

    return render_template(
        "challenges.html",
        active=active,
        available=available,
        this_month=this_month,
        active_page="challenges",
    )


@app.route("/challenges/join/<int:challenge_id>", methods=["POST"])
def challenges_join(challenge_id):
    today = datetime.date.today()
    this_month = today.strftime("%Y-%m")
    conn = get_db()

    # Prevent duplicate join
    existing = conn.execute(
        "SELECT id FROM user_challenges WHERE challenge_id = ? AND month = ?",
        (challenge_id, this_month)
    ).fetchone()

    if existing:
        flash("You have already joined this challenge for this month.", "error")
    else:
        conn.execute(
            "INSERT INTO user_challenges (challenge_id, month, joined_at, status) "
            "VALUES (?, ?, ?, 'active')",
            (challenge_id, this_month, today.isoformat())
        )
        conn.commit()
        flash("Challenge joined! Good luck!", "success")

    conn.close()
    return redirect(url_for("challenges"))


@app.route("/challenges/leave/<int:uc_id>", methods=["POST"])
def challenges_leave(uc_id):
    conn = get_db()
    conn.execute("DELETE FROM user_challenges WHERE id = ?", (uc_id,))
    conn.commit()
    conn.close()
    flash("You left the challenge.", "info")
    return redirect(url_for("challenges"))


# ===========================================================================
# PHASE 2 — HELPER FUNCTIONS
# ===========================================================================

def _get_streak(conn):
    """Return current consecutive daily expense streak (days ending today or yesterday)."""
    rows = conn.execute(
        "SELECT DISTINCT date FROM expenses ORDER BY date DESC"
    ).fetchall()
    if not rows:
        return 0
    dates = [datetime.date.fromisoformat(r[0]) for r in rows]
    today = datetime.date.today()
    # Allow streak ending today OR yesterday (student may not have spent today yet)
    anchor = today if dates[0] == today else (today - datetime.timedelta(days=1))
    if dates[0] != anchor:
        return 0
    streak = 1
    for i in range(1, len(dates)):
        if dates[i] == dates[i - 1] - datetime.timedelta(days=1):
            streak += 1
        else:
            break
    return streak


def _award_badge(conn, key):
    """Award a badge idempotently: skip if already earned."""
    ach = conn.execute("SELECT id FROM achievements WHERE key = ?", (key,)).fetchone()
    if not ach:
        return
    already = conn.execute(
        "SELECT id FROM user_badges WHERE achievement_id = ?", (ach["id"],)
    ).fetchone()
    if already:
        return
    conn.execute(
        "INSERT INTO user_badges (achievement_id, earned_at) VALUES (?, ?)",
        (ach["id"], datetime.date.today().isoformat())
    )


def evaluate_badges(conn):
    """Check all badge criteria and award new badges. Idempotent — safe to call anytime."""
    today = datetime.date.today()

    # 1. first_expense
    if conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0] > 0:
        _award_badge(conn, "first_expense")

    # 2. savings_starter
    if conn.execute("SELECT COUNT(*) FROM goals WHERE saved > 0").fetchone()[0] > 0:
        _award_badge(conn, "savings_starter")

    # 3. goal_achieved
    if conn.execute("SELECT COUNT(*) FROM goals WHERE saved >= target").fetchone()[0] > 0:
        _award_badge(conn, "goal_achieved")

    # 4. budget_keeper — any month where spent <= budget amount
    budget_rows = conn.execute("SELECT month, amount FROM budgets").fetchall()
    for b in budget_rows:
        spent = conn.execute(
            "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE strftime('%Y-%m',date)=?",
            (b["month"],)
        ).fetchone()[0]
        if spent <= b["amount"]:
            _award_badge(conn, "budget_keeper")
            break

    # 5. week_streak — 7 consecutive days with expenses in last 30 days
    cutoff = (today - datetime.timedelta(days=30)).isoformat()
    date_rows = conn.execute(
        "SELECT DISTINCT date FROM expenses WHERE date >= ? ORDER BY date DESC",
        (cutoff,)
    ).fetchall()
    expense_dates = sorted({datetime.date.fromisoformat(r[0]) for r in date_rows}, reverse=True)
    if expense_dates:
        run = 1
        for i in range(1, len(expense_dates)):
            if expense_dates[i] == expense_dates[i - 1] - datetime.timedelta(days=1):
                run += 1
                if run >= 7:
                    _award_badge(conn, "week_streak")
                    break
            else:
                run = 1

    # 6. frugal_week — any 7-day rolling window with total < 500
    all_exp = conn.execute(
        "SELECT date, amount FROM expenses ORDER BY date"
    ).fetchall()
    if all_exp:
        from collections import deque
        window = deque()
        window_total = 0.0
        for row in all_exp:
            d = datetime.date.fromisoformat(row["date"])
            window.append((d, row["amount"]))
            window_total += row["amount"]
            # Remove entries older than 7 days from window start
            while window and (d - window[0][0]).days >= 7:
                window_total -= window.popleft()[1]
            if window_total < 500:
                _award_badge(conn, "frugal_week")
                break

    # 7. no_splurge — 3 consecutive zero-spend days
    # Find gaps of >= 3 days in the expense dates
    all_dates = sorted({datetime.date.fromisoformat(r[0]) for r in
                        conn.execute("SELECT DISTINCT date FROM expenses ORDER BY date").fetchall()})
    if len(all_dates) >= 2:
        for i in range(1, len(all_dates)):
            gap = (all_dates[i] - all_dates[i - 1]).days
            if gap >= 4:  # gap of 4 means 3 zero-spend days between
                _award_badge(conn, "no_splurge")
                break
    # Also count from last expense to today
    if all_dates:
        days_since = (today - all_dates[-1]).days
        if days_since >= 3:
            _award_badge(conn, "no_splurge")

    # 8. challenge_win — any challenge where spent < limit for joined month
    uc_rows = conn.execute(
        "SELECT uc.id, uc.month, c.category, c.limit_amount "
        "FROM user_challenges uc JOIN challenges c ON c.id = uc.challenge_id"
    ).fetchall()
    for uc in uc_rows:
        spent = conn.execute(
            "SELECT COALESCE(SUM(amount),0) FROM expenses "
            "WHERE category=? AND strftime('%Y-%m',date)=?",
            (uc["category"], uc["month"])
        ).fetchone()[0]
        if spent < uc["limit_amount"]:
            _award_badge(conn, "challenge_win")
            break

    conn.commit()


# ===========================================================================
# FINANCIAL HEALTH SCORE
# ===========================================================================
@app.route("/health")
def health():
    today = datetime.date.today()
    this_month = today.strftime("%Y-%m")
    conn = get_db()

    # --- Pillar 1: Budget compliance (30%) ---
    budget_rows = conn.execute("SELECT month, amount FROM budgets").fetchall()
    if not budget_rows:
        budget_score = 50  # neutral — new student, no data
    else:
        good = 0
        for b in budget_rows:
            spent = conn.execute(
                "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE strftime('%Y-%m',date)=?",
                (b["month"],)
            ).fetchone()[0]
            if spent <= b["amount"]:
                good += 1
        budget_score = round((good / len(budget_rows)) * 100)

    # --- Pillar 2: Savings progress (25%) ---
    goals_rows = conn.execute("SELECT target, saved FROM goals").fetchall()
    if not goals_rows:
        savings_score = 50  # neutral — no goals yet
    else:
        pcts = [min((g["saved"] / g["target"]) * 100, 100) for g in goals_rows if g["target"] > 0]
        savings_score = round(sum(pcts) / len(pcts)) if pcts else 50

    # --- Pillar 3: Challenge compliance (20%) ---
    uc_rows = conn.execute(
        "SELECT uc.month, c.category, c.limit_amount "
        "FROM user_challenges uc JOIN challenges c ON c.id = uc.challenge_id"
    ).fetchall()
    if not uc_rows:
        challenge_score = 50  # neutral — no challenges joined
    else:
        passing = 0
        for uc in uc_rows:
            spent = conn.execute(
                "SELECT COALESCE(SUM(amount),0) FROM expenses "
                "WHERE category=? AND strftime('%Y-%m',date)=?",
                (uc["category"], uc["month"])
            ).fetchone()[0]
            if spent < uc["limit_amount"]:
                passing += 1
        challenge_score = round((passing / len(uc_rows)) * 100)

    # --- Pillar 4: Spending consistency (25%) ---
    cutoff = (today - datetime.timedelta(days=30)).isoformat()
    active_days = conn.execute(
        "SELECT COUNT(DISTINCT date) FROM expenses WHERE date >= ?", (cutoff,)
    ).fetchone()[0]
    # 0 days → 0 score; treat up to 30 days linearly
    consistency_score = round(min(active_days / 30, 1.0) * 100)

    conn.close()

    health_score = round(
        0.30 * budget_score +
        0.25 * savings_score +
        0.20 * challenge_score +
        0.25 * consistency_score
    )

    if health_score >= 80:
        grade = "A"
    elif health_score >= 60:
        grade = "B"
    elif health_score >= 40:
        grade = "C"
    else:
        grade = "D"

    pillar_scores = {
        "budget":      {"score": budget_score,      "weight": 30, "label": "Budget Compliance"},
        "savings":     {"score": savings_score,      "weight": 25, "label": "Savings Progress"},
        "challenges":  {"score": challenge_score,    "weight": 20, "label": "Challenge Compliance"},
        "consistency": {"score": consistency_score,  "weight": 25, "label": "Spending Consistency"},
    }

    # Personalised advice from weakest pillars
    advice = []
    if budget_score < 50:
        advice.append("Set a monthly budget and try to stay within it — this has the biggest impact on your score.")
    elif budget_score == 50:
        advice.append("You haven't set a budget yet. Head to Budget Planner to get started.")
    if savings_score < 50:
        advice.append("Your savings goals are below halfway. Try adding a small amount regularly.")
    elif savings_score == 50:
        advice.append("Create a savings goal to start building your financial future.")
    if consistency_score < 30:
        advice.append("Log your expenses more regularly — daily tracking builds great money habits.")
    if challenge_score < 50 and uc_rows:
        advice.append("You're over the limit on some challenges. Try reducing spending in those categories.")
    if not advice:
        advice.append("Great work! Keep maintaining your budgets, goals, and spending habits.")

    # Stroke dashoffset for SVG ring (circumference = 2*pi*54 ≈ 339)
    circumference = 339
    ring_offset = round(circumference - (health_score / 100 * circumference))

    return render_template(
        "health.html",
        health_score=health_score,
        grade=grade,
        pillar_scores=pillar_scores,
        advice=advice,
        ring_offset=ring_offset,
        circumference=circumference,
        active_page="health",
    )


# ===========================================================================
# STUDENT SURVIVAL MODE
# ===========================================================================
@app.route("/survival")
def survival():
    today = datetime.date.today()
    this_month = today.strftime("%Y-%m")
    conn = get_db()

    allowance_row = conn.execute(
        "SELECT * FROM allowance WHERE month = ?", (this_month,)
    ).fetchone()
    allowance_amt = allowance_row["amount"] if allowance_row else 0.0

    spent_this_month = conn.execute(
        "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE strftime('%Y-%m',date)=?",
        (this_month,)
    ).fetchone()[0]

    remaining = allowance_amt - spent_this_month

    total_days = calendar.monthrange(today.year, today.month)[1]
    days_elapsed = today.day          # 1-based: today counts
    days_left = total_days - days_elapsed

    daily_limit = round(allowance_amt / total_days, 2) if allowance_amt > 0 else 0.0
    daily_actual = round(spent_this_month / days_elapsed, 2) if days_elapsed > 0 else 0.0

    # Runway: how many days at current burn rate until money runs out
    if daily_actual > 0 and remaining > 0:
        runway_days = min(int(remaining / daily_actual), days_left)
    elif daily_actual == 0:
        runway_days = days_left   # no spend yet — full remaining days available
    else:
        runway_days = 0           # already over allowance

    can_calculate = allowance_amt > 0

    # Status
    if not can_calculate:
        status = "no_allowance"
    elif remaining >= daily_limit * days_left * 0.8:
        status = "safe"
    elif remaining >= daily_limit * days_left * 0.4:
        status = "caution"
    else:
        status = "danger"

    conn.close()

    return render_template(
        "survival.html",
        allowance_row=allowance_row,
        allowance=allowance_amt,
        spent_this_month=round(spent_this_month, 2),
        remaining=round(remaining, 2),
        total_days=total_days,
        days_elapsed=days_elapsed,
        days_left=days_left,
        daily_limit=daily_limit,
        daily_actual=daily_actual,
        runway_days=runway_days,
        can_calculate=can_calculate,
        status=status,
        this_month=this_month,
        active_page="survival",
    )


@app.route("/survival/set", methods=["POST"])
def survival_set():
    amount_raw = request.form.get("amount", "").strip()
    errors = []
    amount = None
    try:
        amount = float(amount_raw)
        if amount <= 0:
            errors.append("Allowance must be a positive number.")
    except ValueError:
        errors.append("Allowance must be a valid number.")

    if errors:
        for msg in errors:
            flash(msg, "error")
        return redirect(url_for("survival"))

    this_month = datetime.date.today().strftime("%Y-%m")
    conn = get_db()
    conn.execute(
        "INSERT OR REPLACE INTO allowance (month, amount) VALUES (?, ?)",
        (this_month, amount)
    )
    conn.commit()
    conn.close()
    flash(f"Monthly allowance set to \u20b9{amount:,.2f}.", "success")
    return redirect(url_for("survival"))


# ===========================================================================
# SMART SPENDING ALERTS
# ===========================================================================
@app.route("/alerts")
def alerts_page():
    today = datetime.date.today()
    this_month = today.strftime("%Y-%m")
    conn = get_db()

    alert_rows = conn.execute("SELECT * FROM alerts ORDER BY category").fetchall()
    alert_rules = []
    triggered = []
    for row in alert_rows:
        spent = conn.execute(
            "SELECT COALESCE(SUM(amount),0) FROM expenses "
            "WHERE category=? AND strftime('%Y-%m',date)=?",
            (row["category"], this_month)
        ).fetchone()[0]
        pct = round((spent / row["threshold"]) * 100, 1) if row["threshold"] > 0 else 0
        entry = {
            "id": row["id"],
            "category": row["category"],
            "threshold": row["threshold"],
            "spent": round(spent, 2),
            "pct": pct,
            "is_exceeded": spent >= row["threshold"],
            "is_warning": spent >= row["threshold"] * 0.8,
        }
        alert_rules.append(entry)
        if entry["is_warning"]:
            triggered.append(entry)

    conn.close()

    return render_template(
        "alerts.html",
        alert_rules=alert_rules,
        triggered=triggered,
        active_page="alerts",
    )


@app.route("/alerts/set", methods=["POST"])
def alerts_set():
    category = request.form.get("category", "").strip()
    threshold_raw = request.form.get("threshold", "").strip()

    errors = []
    threshold = None
    try:
        threshold = float(threshold_raw)
        if threshold <= 0:
            errors.append("Alert threshold must be a positive number.")
    except ValueError:
        errors.append("Alert threshold must be a valid number.")
    if not category:
        errors.append("Category name is required.")

    if errors:
        for msg in errors:
            flash(msg, "error")
        return redirect(url_for("alerts_page"))

    conn = get_db()
    conn.execute(
        "INSERT OR REPLACE INTO alerts (category, threshold) VALUES (?, ?)",
        (category, threshold)
    )
    conn.commit()
    conn.close()
    flash(f"Alert set for '{category}' at \u20b9{threshold:,.2f}.", "success")
    return redirect(url_for("alerts_page"))


@app.route("/alerts/delete/<int:alert_id>", methods=["POST"])
def alerts_delete(alert_id):
    conn = get_db()
    conn.execute("DELETE FROM alerts WHERE id = ?", (alert_id,))
    conn.commit()
    conn.close()
    flash("Alert rule removed.", "info")
    return redirect(url_for("alerts_page"))


# ===========================================================================
# ACHIEVEMENTS
# ===========================================================================
@app.route("/achievements")
def achievements():
    conn = get_db()
    evaluate_badges(conn)   # auto-award any newly earned badges

    rows = conn.execute("""
        SELECT a.id, a.key, a.title, a.description, a.icon, a.criteria,
               ub.earned_at
        FROM achievements a
        LEFT JOIN user_badges ub ON ub.achievement_id = a.id
        ORDER BY a.id
    """).fetchall()

    badges = []
    for row in rows:
        badges.append({
            "id": row["id"],
            "key": row["key"],
            "title": row["title"],
            "description": row["description"],
            "icon": row["icon"],
            "criteria": row["criteria"],
            "is_earned": row["earned_at"] is not None,
            "earned_at": row["earned_at"],
        })

    earned_count = sum(1 for b in badges if b["is_earned"])
    streak_days = _get_streak(conn)
    conn.close()

    return render_template(
        "achievements.html",
        badges=badges,
        earned_count=earned_count,
        streak_days=streak_days,
        active_page="achievements",
    )


# ===========================================================================
# MONEY IDENTITY — HELPER
# ===========================================================================

PERSONALITY_TYPES = {
    "smart_saver":     {"label": "Smart Saver",         "icon": "\U0001f9e0", "color": "#4ade80",
                        "desc": "You consistently save and stay within budget. A true financial role model!"},
    "goal_getter":     {"label": "Goal Getter",          "icon": "\U0001f3c6", "color": "#8B78F6",
                        "desc": "You set targets and chase them. Your savings discipline is impressive."},
    "challenge_champ": {"label": "Challenge Champion",   "icon": "\u26a1",     "color": "#fb923c",
                        "desc": "You thrive under spending constraints and love a good financial challenge."},
    "budget_warrior":  {"label": "Budget Warrior",       "icon": "\U0001f6e1", "color": "#60a5fa",
                        "desc": "Budgets are your superpower. You plan before you spend."},
    "balanced_spender":{"label": "Balanced Spender",     "icon": "\u2696\ufe0f","color": "#a78bfa",
                        "desc": "You balance enjoyment and responsibility with steady consistency."},
    "mindful_tracker": {"label": "Mindful Tracker",      "icon": "\U0001f4ca", "color": "#34d399",
                        "desc": "You track diligently. Awareness is the foundation of financial health."},
    "rising_student":  {"label": "Rising Student",       "icon": "\U0001f331", "color": "#9490B5",
                        "desc": "You are just getting started. Keep logging and building great habits!"},
}


def _money_personality(conn):
    """Determine the student's Money Personality from live DB data.
    Returns a dict with key, label, icon, color, desc."""
    today = datetime.date.today()

    exp_count = conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
    # Not enough data → Rising Student immediately
    if exp_count < 5:
        key = "rising_student"
        return {"key": key, **PERSONALITY_TYPES[key]}

    # Savings average across all goals
    goals_rows = conn.execute("SELECT target, saved FROM goals").fetchall()
    if goals_rows:
        pcts = [min((g["saved"] / g["target"]) * 100, 100) for g in goals_rows if g["target"] > 0]
        avg_savings_pct = sum(pcts) / len(pcts) if pcts else 0
        achieved_count = sum(1 for g in goals_rows if g["saved"] >= g["target"])
    else:
        avg_savings_pct = 0
        achieved_count = 0

    # Budget compliance
    budget_rows = conn.execute("SELECT month, amount FROM budgets").fetchall()
    total_budgets = len(budget_rows)
    good_months = 0
    for b in budget_rows:
        spent = conn.execute(
            "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE strftime('%Y-%m',date)=?",
            (b["month"],)
        ).fetchone()[0]
        if spent <= b["amount"]:
            good_months += 1
    compliance_pct = (good_months / total_budgets * 100) if total_budgets > 0 else 0

    # Consistency: distinct expense days in last 30 days
    cutoff = (today - datetime.timedelta(days=30)).isoformat()
    active_days = conn.execute(
        "SELECT COUNT(DISTINCT date) FROM expenses WHERE date >= ?", (cutoff,)
    ).fetchone()[0]

    # Challenge wins
    uc_rows = conn.execute(
        "SELECT uc.month, c.category, c.limit_amount "
        "FROM user_challenges uc JOIN challenges c ON c.id=uc.challenge_id"
    ).fetchall()
    challenge_wins = 0
    for uc in uc_rows:
        s = conn.execute(
            "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE category=? AND strftime('%Y-%m',date)=?",
            (uc["category"], uc["month"])
        ).fetchone()[0]
        if s < uc["limit_amount"]:
            challenge_wins += 1

    # Priority evaluation — first match wins
    if avg_savings_pct >= 60 and total_budgets >= 1 and compliance_pct >= 50:
        key = "smart_saver"
    elif achieved_count >= 1 or avg_savings_pct >= 40:
        key = "goal_getter"
    elif challenge_wins >= 1:
        key = "challenge_champ"
    elif total_budgets >= 1 and compliance_pct >= 60:
        key = "budget_warrior"
    elif compliance_pct >= 50 and active_days >= 10:
        key = "balanced_spender"
    elif exp_count >= 20:
        key = "mindful_tracker"
    else:
        key = "rising_student"

    return {"key": key, **PERSONALITY_TYPES[key]}


def _identity_health_score(conn):
    """Recompute health score inline (same logic as /health route)."""
    today = datetime.date.today()

    budget_rows = conn.execute("SELECT month, amount FROM budgets").fetchall()
    if not budget_rows:
        budget_score = 50
    else:
        good = sum(
            1 for b in budget_rows
            if conn.execute(
                "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE strftime('%Y-%m',date)=?",
                (b["month"],)
            ).fetchone()[0] <= b["amount"]
        )
        budget_score = round(good / len(budget_rows) * 100)

    goals_rows = conn.execute("SELECT target, saved FROM goals").fetchall()
    if not goals_rows:
        savings_score = 50
    else:
        pcts = [min((g["saved"] / g["target"]) * 100, 100) for g in goals_rows if g["target"] > 0]
        savings_score = round(sum(pcts) / len(pcts)) if pcts else 50

    uc_rows = conn.execute(
        "SELECT uc.month, c.category, c.limit_amount "
        "FROM user_challenges uc JOIN challenges c ON c.id=uc.challenge_id"
    ).fetchall()
    if not uc_rows:
        challenge_score = 50
    else:
        passing = sum(
            1 for uc in uc_rows
            if conn.execute(
                "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE category=? AND strftime('%Y-%m',date)=?",
                (uc["category"], uc["month"])
            ).fetchone()[0] < uc["limit_amount"]
        )
        challenge_score = round(passing / len(uc_rows) * 100)

    cutoff = (today - datetime.timedelta(days=30)).isoformat()
    active_days = conn.execute(
        "SELECT COUNT(DISTINCT date) FROM expenses WHERE date >= ?", (cutoff,)
    ).fetchone()[0]
    consistency_score = round(min(active_days / 30, 1.0) * 100)

    score = round(
        0.30 * budget_score + 0.25 * savings_score +
        0.20 * challenge_score + 0.25 * consistency_score
    )
    if score >= 80:
        grade = "A"
    elif score >= 60:
        grade = "B"
    elif score >= 40:
        grade = "C"
    else:
        grade = "D"
    circumference = 339
    ring_offset = round(circumference - (score / 100 * circumference))
    return score, grade, ring_offset, circumference


# ===========================================================================
# MONEY IDENTITY — ROUTES
# ===========================================================================
@app.route("/identity")
def identity():
    today = datetime.date.today()
    this_month = today.strftime("%Y-%m")
    prev_month = month_ago(today, 1)
    conn = get_db()

    # 1. Profile row (always exists after init_db — auto-created default)
    profile_row = conn.execute("SELECT * FROM identity WHERE id=1").fetchone()
    profile = dict(profile_row) if profile_row else {
        "id": 1, "display_name": "Student",
        "motto": "Own Your Money. Shape Your Future.",
        "avatar_color": "#8B78F6",
        "created_at": today.isoformat(),
    }

    # 2. Money Personality
    personality = _money_personality(conn)

    # 3. Health Score
    health_score, grade, ring_offset, circumference = _identity_health_score(conn)

    # 4. Savings Journey
    goals_rows = conn.execute("SELECT name, target, saved FROM goals").fetchall()
    total_saved = sum(g["saved"] for g in goals_rows)
    total_target = sum(g["target"] for g in goals_rows)
    overall_savings_pct = round(min(total_saved / total_target * 100, 100), 1) if total_target > 0 else 0
    active_goals = sum(1 for g in goals_rows if g["saved"] < g["target"])
    achieved_goals = sum(1 for g in goals_rows if g["saved"] >= g["target"])

    savings = {
        "total_saved": round(total_saved, 2),
        "total_target": round(total_target, 2),
        "overall_pct": overall_savings_pct,
        "active_goals": active_goals,
        "achieved_goals": achieved_goals,
    }

    # 5. Monthly Improvement (current vs previous month)
    cur_total = conn.execute(
        "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE strftime('%Y-%m',date)=?", (this_month,)
    ).fetchone()[0]
    prev_total = conn.execute(
        "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE strftime('%Y-%m',date)=?", (prev_month,)
    ).fetchone()[0]
    if prev_total > 0:
        change_pct = round((cur_total - prev_total) / prev_total * 100, 1)
    else:
        change_pct = None
    monthly = {
        "current_total": round(cur_total, 2),
        "prev_total": round(prev_total, 2),
        "current_month": this_month,
        "prev_month": prev_month,
        "change_pct": change_pct,
        "is_improving": (change_pct is not None and change_pct < 0),
    }

    # 6. Financial Journey Timeline (only real milestones)
    timeline = []

    # Journey start (from identity created_at)
    if profile.get("created_at"):
        timeline.append({"date": profile["created_at"], "label": "Started my ZENVORA journey", "icon": "\U0001f31f"})

    first_exp = conn.execute("SELECT MIN(date) FROM expenses").fetchone()[0]
    if first_exp:
        timeline.append({"date": first_exp, "label": "Logged first expense", "icon": "\U0001f4b8"})

    first_budget = conn.execute("SELECT MIN(month) FROM budgets").fetchone()[0]
    if first_budget:
        timeline.append({"date": first_budget + "-01", "label": "Set first monthly budget", "icon": "\U0001f4c5"})

    first_goal = conn.execute("SELECT MIN(created_at) FROM goals").fetchone()[0]
    if first_goal:
        timeline.append({"date": first_goal, "label": "Created first savings goal", "icon": "\U0001f3af"})

    first_badge = conn.execute("SELECT MIN(earned_at) FROM user_badges").fetchone()[0]
    if first_badge:
        timeline.append({"date": first_badge, "label": "Earned first achievement badge", "icon": "\U0001f947"})

    first_challenge = conn.execute("SELECT MIN(joined_at) FROM user_challenges").fetchone()[0]
    if first_challenge:
        timeline.append({"date": first_challenge, "label": "Joined first spending challenge", "icon": "\u26a1"})

    # First achieved goal
    achieved_goal = conn.execute(
        "SELECT name, created_at FROM goals WHERE saved >= target ORDER BY created_at LIMIT 1"
    ).fetchone()
    if achieved_goal:
        timeline.append({"date": achieved_goal["created_at"], "label": f"Completed goal: {achieved_goal['name']}", "icon": "\U0001f3c6"})

    # Sort by date, deduplicate, cap at 7
    timeline_seen = set()
    timeline_deduped = []
    for item in sorted(timeline, key=lambda x: x["date"]):
        key_t = item["date"] + item["label"]
        if key_t not in timeline_seen:
            timeline_seen.add(key_t)
            timeline_deduped.append(item)
    timeline = timeline_deduped[:7]

    # 7. Earned Badges
    earned_badges = conn.execute("""
        SELECT a.title, a.icon, ub.earned_at
        FROM user_badges ub
        JOIN achievements a ON a.id = ub.achievement_id
        ORDER BY ub.earned_at
    """).fetchall()
    earned_badges = [dict(b) for b in earned_badges]

    # 8. Expense DNA — top 3 categories from actual records
    dna_rows = conn.execute("""
        SELECT category, SUM(amount) as total
        FROM expenses
        GROUP BY category
        ORDER BY total DESC
        LIMIT 3
    """).fetchall()
    grand_total = conn.execute("SELECT COALESCE(SUM(amount),0) FROM expenses").fetchone()[0]
    expense_dna = []
    for row in dna_rows:
        pct = round(row["total"] / grand_total * 100, 1) if grand_total > 0 else 0
        expense_dna.append({"category": row["category"], "total": round(row["total"], 2), "pct": pct})

    conn.close()

    return render_template(
        "identity.html",
        profile=profile,
        personality=personality,
        health_score=health_score,
        grade=grade,
        ring_offset=ring_offset,
        circumference=circumference,
        savings=savings,
        monthly=monthly,
        timeline=timeline,
        earned_badges=earned_badges,
        expense_dna=expense_dna,
        active_page="identity",
    )


@app.route("/identity/save", methods=["POST"])
def identity_save():
    display_name = request.form.get("display_name", "").strip()
    motto = request.form.get("motto", "").strip()
    avatar_color = request.form.get("avatar_color", "#8B78F6").strip()

    errors = []
    if not display_name:
        errors.append("Display name is required.")
    elif len(display_name) > 40:
        errors.append("Display name must be 40 characters or fewer.")

    if len(motto) > 80:
        errors.append("Motto must be 80 characters or fewer.")

    import re
    if not re.match(r'^#[0-9A-Fa-f]{6}$', avatar_color):
        errors.append("Avatar colour must be a valid hex colour (e.g. #8B78F6).")

    if errors:
        for msg in errors:
            flash(msg, "error")
        return redirect(url_for("identity"))

    conn = get_db()
    # Preserve created_at from existing row; set today only if no row exists
    existing = conn.execute("SELECT created_at FROM identity WHERE id=1").fetchone()
    created_at = existing["created_at"] if existing else datetime.date.today().isoformat()

    conn.execute(
        "INSERT OR REPLACE INTO identity (id, display_name, motto, avatar_color, created_at) "
        "VALUES (1, ?, ?, ?, ?)",
        (display_name, motto if motto else "Own Your Money. Shape Your Future.", avatar_color, created_at)
    )
    conn.commit()
    conn.close()
    flash("Identity updated successfully!", "success")
    return redirect(url_for("identity"))


# ===========================================================================
if __name__ == "__main__":
    app.run(debug=True)
