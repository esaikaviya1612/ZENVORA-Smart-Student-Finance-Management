import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")

CHALLENGE_SEEDS = [
    ("Frugal Foodie",    "Keep Food spending under \u20b950 this month",          "Food",          50.0,  "monthly"),
    ("Transit Master",   "Keep Transport spending under \u20b930 this month",     "Transport",     30.0,  "monthly"),
    ("Study Smart",      "Keep Education costs under \u20b940 this month",        "Education",     40.0,  "monthly"),
    ("Caffeine Budget",  "Keep Coffee spending under \u20b920 this month",        "Coffee",        20.0,  "monthly"),
    ("Entertainment Cap","Keep Entertainment spending under \u20b935 this month", "Entertainment", 35.0,  "monthly"),
]

# (key, title, description, icon, criteria)
ACHIEVEMENT_SEEDS = [
    ("first_expense",   "First Step",           "Log your first expense",                              "\U0001f331", "Log at least 1 expense"),
    ("week_streak",     "7-Day Streak",          "Log expenses every day for 7 consecutive days",       "\U0001f525", "7 consecutive days with an expense"),
    ("budget_keeper",   "Budget Keeper",         "Stay under budget for a full calendar month",         "\U0001f6e1", "Any month: spent <= budget"),
    ("goal_achieved",   "Goal Getter",           "Complete any savings goal",                           "\U0001f3c6", "Any goal saved >= target"),
    ("frugal_week",     "Frugal Week",           "Spend less than \u20b9500 in any 7-day period",       "\U0001f48e", "7-day rolling total < \u20b9500"),
    ("challenge_win",   "Challenge Champion",    "Complete any spending challenge successfully",        "\u26a1",     "Any challenge: spent < limit by month end"),
    ("no_splurge",      "No Splurge",            "Have 3 consecutive days with zero spending",          "\U0001f9ca", "3 consecutive zero-spend days"),
    ("savings_starter", "Savings Starter",       "Add savings to any goal for the first time",          "\U0001f4b0", "Any goal with saved > 0"),
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # --- Existing table (unchanged) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            amount   REAL    NOT NULL,
            category TEXT    NOT NULL,
            date     TEXT    NOT NULL,
            note     TEXT
        )
    """)

    # --- New: budgets ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            month  TEXT    NOT NULL UNIQUE,
            amount REAL    NOT NULL
        )
    """)

    # --- New: goals ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS goals (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT    NOT NULL,
            target     REAL    NOT NULL,
            saved      REAL    NOT NULL DEFAULT 0,
            created_at TEXT    NOT NULL
        )
    """)

    # --- New: challenges (pre-defined templates) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS challenges (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            title        TEXT    NOT NULL,
            description  TEXT    NOT NULL,
            category     TEXT    NOT NULL,
            limit_amount REAL    NOT NULL,
            period       TEXT    NOT NULL DEFAULT 'monthly'
        )
    """)

    # --- New: user_challenges (student joins) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_challenges (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            challenge_id INTEGER NOT NULL REFERENCES challenges(id),
            month        TEXT    NOT NULL,
            joined_at    TEXT    NOT NULL,
            status       TEXT    NOT NULL DEFAULT 'active'
        )
    """)

    # --- New: allowance (monthly allowance per student) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS allowance (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            month  TEXT    NOT NULL UNIQUE,
            amount REAL    NOT NULL
        )
    """)

    # --- New: alerts (per-category spending alert rules) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            category  TEXT    NOT NULL UNIQUE,
            threshold REAL    NOT NULL
        )
    """)

    # --- New: achievements (badge catalogue, seeded) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS achievements (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            key         TEXT    NOT NULL UNIQUE,
            title       TEXT    NOT NULL,
            description TEXT    NOT NULL,
            icon        TEXT    NOT NULL,
            criteria    TEXT    NOT NULL
        )
    """)

    # --- New: user_badges (earned badges) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_badges (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            achievement_id INTEGER NOT NULL REFERENCES achievements(id),
            earned_at      TEXT    NOT NULL
        )
    """)

    # --- Seed challenges only if table is empty ---
    count = cursor.execute("SELECT COUNT(*) FROM challenges").fetchone()[0]
    if count == 0:
        cursor.executemany(
            "INSERT INTO challenges (title, description, category, limit_amount, period) "
            "VALUES (?, ?, ?, ?, ?)",
            CHALLENGE_SEEDS,
        )

    # --- Seed achievements only if table is empty ---
    count = cursor.execute("SELECT COUNT(*) FROM achievements").fetchone()[0]
    if count == 0:
        cursor.executemany(
            "INSERT INTO achievements (key, title, description, icon, criteria) "
            "VALUES (?, ?, ?, ?, ?)",
            ACHIEVEMENT_SEEDS,
        )

    # --- New: identity (single-row financial identity profile) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS identity (
            id           INTEGER PRIMARY KEY,
            display_name TEXT    NOT NULL DEFAULT 'Student',
            motto        TEXT    NOT NULL DEFAULT 'Own Your Money. Shape Your Future.',
            avatar_color TEXT    NOT NULL DEFAULT '#8B78F6',
            created_at   TEXT    NOT NULL
        )
    """)

    # --- Auto-initialize default identity row on first use ---
    id_count = cursor.execute("SELECT COUNT(*) FROM identity").fetchone()[0]
    if id_count == 0:
        import datetime as _dt
        cursor.execute(
            "INSERT INTO identity (id, display_name, motto, avatar_color, created_at) "
            "VALUES (1, 'Student', 'Own Your Money. Shape Your Future.', '#8B78F6', ?)",
            (_dt.date.today().isoformat(),)
        )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Database initialised at: {DB_PATH}")
    # Verify tables
    conn = sqlite3.connect(DB_PATH)
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    print("Tables:", [t[0] for t in tables])
    challenges = conn.execute("SELECT title, category, limit_amount FROM challenges").fetchall()
    print(f"Challenge seeds ({len(challenges)}):")
    for c in challenges:
        print(f"  - {c[0]} | {c[1]} | Rs.{c[2]}")
    achiev = conn.execute("SELECT key, title FROM achievements").fetchall()
    print(f"Achievement seeds ({len(achiev)}):")
    for a in achiev:
        print(f"  - {a[0]}: {a[1]}")
    conn.close()
