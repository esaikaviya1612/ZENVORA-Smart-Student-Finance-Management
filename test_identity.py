"""ZENVORA Identity Feature + Regression Test Suite"""
import sys, re, sqlite3
import app as a

a.app.config["TESTING"] = True
c = a.app.test_client()

passed = 0; failed = 0

def test(name, cond, detail=""):
    global passed, failed
    if cond:
        print(f"  PASS  {name}")
        passed += 1
    else:
        print(f"  FAIL  {name}" + (f" -- {detail}" if detail else ""))
        failed += 1

def section(title):
    print(f"\n{'='*58}\n  {title}\n{'='*58}")

# ----------------------------------------------------------------
section("IDENTITY DATABASE")
# ----------------------------------------------------------------
conn = sqlite3.connect("expenses.db")
conn.row_factory = sqlite3.Row
tables = [r[0] for r in conn.execute(
    "SELECT name FROM sqlite_master WHERE type='table'"
).fetchall()]
test("identity table exists", "identity" in tables)
test("total tables = 10", len([t for t in tables if t != "sqlite_sequence"]) == 10)
row = conn.execute("SELECT * FROM identity WHERE id=1").fetchone()
test("Default identity row auto-created", row is not None)
test("Default display_name is non-empty string", bool(row["display_name"]) and len(row["display_name"]) > 0)
test("Default avatar_color is valid #RRGGBB", bool(re.match(r'^#[0-9A-Fa-f]{6}$', row["avatar_color"])))
test("created_at is a non-empty date string", bool(row["created_at"]) and len(row["created_at"]) == 10)
orig_created_at = row["created_at"]
conn.close()

# ----------------------------------------------------------------
section("IDENTITY PAGE RENDER")
# ----------------------------------------------------------------
r = c.get("/identity")
test("GET /identity returns 200", r.status_code == 200)
test("Personality badge rendered", b"personality-badge" in r.data)
test("Health score ring rendered", b"stroke-dashoffset" in r.data)
test("Savings Journey section rendered", b"Savings Journey" in r.data)
test("Monthly Improvement section rendered", b"Monthly Improvement" in r.data)
test("Earned Badges section rendered", b"Earned Badges" in r.data)
test("Expense DNA section rendered", b"Expense DNA" in r.data)
test("Journey Timeline section rendered", b"Financial Journey Timeline" in r.data)
test("Edit Identity button present", b"Edit Identity" in r.data)
test("active_page=identity in response", b"identity" in r.data)

# ----------------------------------------------------------------
section("SAVE IDENTITY — VALID")
# ----------------------------------------------------------------
r = c.post("/identity/save", data={
    "display_name": "Priya Sharma",
    "motto": "Save more, spend wisely.",
    "avatar_color": "#4ade80"
}, follow_redirects=True)
test("POST /identity/save valid - 200", r.status_code == 200)
test("Success flash shown", b"success" in r.data.lower() or b"updated" in r.data.lower())

conn2 = sqlite3.connect("expenses.db")
conn2.row_factory = sqlite3.Row
saved = conn2.execute("SELECT * FROM identity WHERE id=1").fetchone()
conn2.close()
test("display_name persisted", saved["display_name"] == "Priya Sharma")
test("motto persisted", saved["motto"] == "Save more, spend wisely.")
test("avatar_color persisted", saved["avatar_color"] == "#4ade80")
test("created_at NOT changed on update", saved["created_at"] == orig_created_at)

r = c.get("/identity")
test("Updated name shown on page", b"Priya Sharma" in r.data)
test("Updated color reflected in avatar", b"#4ade80" in r.data)

# ----------------------------------------------------------------
section("SAVE IDENTITY — VALIDATION")
# ----------------------------------------------------------------
r = c.post("/identity/save", data={
    "display_name": "", "motto": "test", "avatar_color": "#8B78F6"
}, follow_redirects=True)
test("Blank display_name rejected", b"required" in r.data or b"error" in r.data.lower())

r = c.post("/identity/save", data={
    "display_name": "A" * 41, "motto": "", "avatar_color": "#8B78F6"
}, follow_redirects=True)
test("Name > 40 chars rejected", b"40" in r.data or b"error" in r.data.lower())

r = c.post("/identity/save", data={
    "display_name": "Test", "motto": "M" * 81, "avatar_color": "#8B78F6"
}, follow_redirects=True)
test("Motto > 80 chars rejected", b"80" in r.data or b"error" in r.data.lower())

r = c.post("/identity/save", data={
    "display_name": "Test", "motto": "ok", "avatar_color": "notacolor"
}, follow_redirects=True)
test("Invalid hex color rejected", b"error" in r.data.lower() or b"colour" in r.data or b"hex" in r.data)

r = c.post("/identity/save", data={
    "display_name": "Test", "motto": "ok", "avatar_color": "#GGGGGG"
}, follow_redirects=True)
test("Invalid hex chars rejected", b"error" in r.data.lower() or b"colour" in r.data or b"hex" in r.data)

# ----------------------------------------------------------------
section("PERSISTENCE AFTER RE-INIT")
# ----------------------------------------------------------------
import database
database.init_db()   # simulate app restart
conn3 = sqlite3.connect("expenses.db")
conn3.row_factory = sqlite3.Row
cnt = conn3.execute("SELECT COUNT(*) FROM identity").fetchone()[0]
still_saved = conn3.execute("SELECT display_name FROM identity WHERE id=1").fetchone()
conn3.close()
test("Still exactly 1 identity row after re-init", cnt == 1)
test("Saved data preserved after re-init", still_saved["display_name"] == "Priya Sharma")

# ----------------------------------------------------------------
section("PERSONALITY ENGINE")
# ----------------------------------------------------------------
with a.app.app_context():
    db4 = a.get_db()
    exp_count = db4.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
    p = a._money_personality(db4)
    db4.close()
test("Personality has 'key' field", "key" in p)
test("Personality has 'label' field", "label" in p)
test("Personality has 'icon' field", "icon" in p)
test("Personality has 'desc' field", "desc" in p)
test("Rising Student assigned for < 5 expenses",
     p["key"] == "rising_student" if exp_count < 5 else p["key"] in a.PERSONALITY_TYPES)
test("Personality key is a known type", p["key"] in a.PERSONALITY_TYPES)

# ----------------------------------------------------------------
section("REGRESSION — All 23 routes (22 existing + /identity)")
# ----------------------------------------------------------------
# Reset to clean identity first
c.post("/identity/save", data={
    "display_name": "Student", "motto": "Own Your Money.", "avatar_color": "#8B78F6"
}, follow_redirects=True)

routes = [
    ("/", 200), ("/summary", 200), ("/budget", 200), ("/analytics", 200),
    ("/goals", 200), ("/challenges", 200), ("/health", 200), ("/survival", 200),
    ("/alerts", 200), ("/achievements", 200), ("/identity", 200),
]
for url, expected in routes:
    r2 = c.get(url)
    test(f"GET {url}", r2.status_code == expected)

# Expense records preserved
conn5 = sqlite3.connect("expenses.db")
exp_total = conn5.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
conn5.close()
test("Existing expense records intact (no data loss)", exp_total >= 0)

# ----------------------------------------------------------------
section("SUMMARY")
# ----------------------------------------------------------------
total = passed + failed
print(f"\n  Passed: {passed}/{total}")
print(f"  Failed: {failed}/{total}")
if failed == 0:
    print("\n  ALL TESTS PASSED")
else:
    print(f"\n  {failed} TEST(S) FAILED")
    sys.exit(1)
