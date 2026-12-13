"""
SpendWise  -  small steps, big savings      (one file, desktop app)
=====================================================================
Run it with:        python SpendWise.py          (needs:  pip install PyQt6)

What it does
  * Sign up / log in (each person only sees their own data)
  * Weekly AND monthly budgets, expenses and totals (all money shown in pesos: P)
  * The 50/30/20 rule shown as three jars: Needs 50%, Wants 30%, Savings 20%
  * Strong-password rules with a live checklist on the Sign up page
  * Add / edit / search / filter expenses (select several at once to delete or restore), CSV export
  * Your own categories, with your own emoji (add, edit, delete)
  * Deleted expenses go to the Archive: restore them within 30 days, then they're removed for good
  * A friendly "it worked!" pop-up after every important action

How this file is organised (read it top to bottom)
  1. Money, weeks/months and the 50/30/20 math     (plain Python, no windows)
  2. Passwords and the login limiter               (plain Python)
  3. The Database class                            (all SQLite code lives here)
  4. Look and feel (colors) and small helpers
  5. Custom widgets (jars, donut chart, cards)
  6. Dialogs and pages
  7. Login page, main window, and main()
"""
import calendar
import csv
import hashlib
import hmac
import math
import re
import secrets
import sqlite3
import sys
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

from PyQt6.QtCore import QDate, QRectF, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDateEdit, QDialog, QFileDialog,
    QFormLayout, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QProgressBar,
    QPushButton, QScrollArea, QStackedWidget, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

DB_FILE = Path(__file__).with_name("spendwise_accounts.db")   # saved next to this file
PESO = "\u20b1"


# =============================================================================
# 1. MONEY, WEEKS/MONTHS AND THE 50/30/20 RULE   (no windows here, just math)
# =============================================================================
# Money is stored as whole CENTAVOS (P85.50 is saved as 8550). Whole numbers never
# have rounding errors, unlike decimals such as 0.1 + 0.2.
MAX_CENTS = 10_000_000 * 100          # biggest amount allowed: P10,000,000.00


def peso(cents):
    """8550 -> P85.50   |   123450 -> P1,234.50   |   -3000 -> -P30.00"""
    cents = int(cents or 0)
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{PESO}{cents // 100:,}.{cents % 100:02d}"


def money_to_input(cents):
    """8550 -> '85.50' (to put a saved value back into a text box)."""
    return f"{cents // 100}.{cents % 100:02d}"


def parse_money(text, label="Amount"):
    """Turn what the user typed into centavos, or raise ValueError with a clear message."""
    cleaned = str(text or "").replace(PESO, "").replace(",", "").replace(" ", "")
    if not cleaned:
        raise ValueError(f"{label} is required")
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        raise ValueError(f"{label} must be a number")
    if not value.is_finite():                       # blocks 'nan' and 'inf'
        raise ValueError(f"{label} must be a number")
    if value > Decimal(MAX_CENTS) / 100:
        raise ValueError(f"{label} is too large")
    cents = int((value * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    if cents <= 0:
        raise ValueError(f"{label} must be greater than zero")
    return cents


# ----- weekly / monthly periods (a week runs Monday to Sunday) -----
def period_bounds(period, anchor):
    """First and last day of the week or month that contains `anchor`."""
    if period == "week":
        start = anchor - timedelta(days=anchor.weekday())
        return start, start + timedelta(days=6)
    last_day = calendar.monthrange(anchor.year, anchor.month)[1]
    return anchor.replace(day=1), anchor.replace(day=last_day)


def shift_anchor(period, anchor, steps):
    """Move forward (+1) or back (-1) by one week or one month."""
    if period == "week":
        return anchor + timedelta(days=7 * steps)
    month_index = anchor.year * 12 + (anchor.month - 1) + steps
    return date(month_index // 12, month_index % 12 + 1, 1)


def period_label(period, start, end):
    if period == "month":
        return start.strftime("%B %Y")
    if start.month == end.month:
        return f"{start.strftime('%b')} {start.day} \u2013 {end.day}, {end.year}"
    return f"{start.strftime('%b')} {start.day} \u2013 {end.strftime('%b')} {end.day}, {end.year}"


def days_left(start, end, today):
    """Days remaining in the period, counting today (None if today is outside it)."""
    return (end - today).days + 1 if start <= today <= end else None


def safe_per_day(left_cents, days):
    """How much can be spent on each remaining day (never negative)."""
    return left_cents // days if days and left_cents > 0 else 0


def overall_status(budget_cents, spent_cents):
    """('none'|'ok'|'warn'|'over', short text) for the whole budget."""
    if not budget_cents:
        return "none", "No budget yet"
    if spent_cents > budget_cents:
        return "over", "Over budget"
    if spent_cents * 100 >= budget_cents * 85:
        return "warn", "Almost there"
    return "ok", "On track"


# ----- the 50/30/20 rule: Needs 50% (limit), Wants 30% (limit), Savings 20% (goal) -----
@dataclass(frozen=True)
class BucketSpec:
    key: str
    label: str
    percent: int
    kind: str          # "limit" = try to stay under it, "goal" = try to reach it
    emoji: str
    blurb: str


BUCKET_SPECS = (
    BucketSpec("needs", "Needs", 50, "limit", "\U0001F3E0", "Things you must pay for"),
    BucketSpec("wants", "Wants", 30, "limit", "\U0001F380", "Treats and fun stuff"),
    BucketSpec("savings", "Savings", 20, "goal", "\U0001F437", "Money you keep for later"),
)
BUCKET_KEYS = tuple(spec.key for spec in BUCKET_SPECS)
BUCKET_LABELS = {spec.key: spec.label for spec in BUCKET_SPECS}


@dataclass
class BucketResult:
    spec: BucketSpec
    target_cents: int
    spent_cents: int
    fill_pct: int      # how full the jar is (0-100)
    status: str        # none | ok | warn | over | building | done
    status_text: str


def budget_split(budget_cents):
    """Split a budget into (needs, wants, savings). Savings gets any leftover centavo."""
    needs = budget_cents * 50 // 100
    wants = budget_cents * 30 // 100
    return needs, wants, budget_cents - needs - wants


def analyze_buckets(budget_cents, spent_by_bucket):
    """Compare what was spent in each bucket with its 50/30/20 target."""
    needs, wants, savings = budget_split(budget_cents or 0)
    targets = {"needs": needs, "wants": wants, "savings": savings}
    results = []
    for spec in BUCKET_SPECS:
        target = targets[spec.key]
        spent = spent_by_bucket.get(spec.key, 0)
        fill = min(100, round(spent * 100 / target)) if target else 0
        if not budget_cents:
            status, text = "none", "Set a budget first"
        elif spec.kind == "limit":
            if spent > target:
                status, text = "over", f"Over by {peso(spent - target)}"
            elif spent * 100 >= target * 85:
                status, text = "warn", f"Only {peso(target - spent)} left"
            else:
                status, text = "ok", f"{peso(target - spent)} left"
        else:
            if spent >= target:
                status, text = "done", "Goal reached!"
            else:
                status, text = "building", f"{peso(target - spent)} to go"
        results.append(BucketResult(spec, target, spent, fill, status, text))
    return results


# =============================================================================
# 2. PASSWORDS AND THE LOGIN LIMITER   (no windows here either)
# =============================================================================
PBKDF2_ROUNDS = 600_000        # slow on purpose, so guessing passwords takes forever
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")

# The password rules. Each rule is (text shown to the user, test(password, username)).
# The Sign up page shows these as a live checklist while you type.
PASSWORD_RULES = (
    ("At least 8 characters", lambda p, u: len(p) >= 8),
    ("An uppercase letter (A-Z)", lambda p, u: any(c.isupper() for c in p)),
    ("A lowercase letter (a-z)", lambda p, u: any(c.islower() for c in p)),
    ("A number (0-9)", lambda p, u: any("0" <= c <= "9" for c in p)),
    ("A special character (like ! ? @ #)", lambda p, u: any(not c.isalnum() and not c.isspace() for c in p)),
    ("Does not contain your username", lambda p, u: not u or u.lower() not in p.lower()),
)


def password_rule_status(password, username=""):
    """[(rule text, True/False), ...]: which rules this password meets."""
    return [(text, bool(test(password, username))) for text, test in PASSWORD_RULES]


def password_problems(password, username=""):
    """The rules this password still breaks (an empty list means it is strong enough)."""
    return [text for text, ok in password_rule_status(password, username) if not ok]


def hash_password(password):
    """Never store the real password. Store a salted, slow 'fingerprint' of it."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ROUNDS)
    return f"pbkdf2_sha256${PBKDF2_ROUNDS}${salt.hex()}${digest.hex()}"


def check_password(password, stored):
    try:
        _name, rounds, salt_hex, digest_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                     bytes.fromhex(salt_hex), int(rounds))
    except ValueError:
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


_dummy_hash = None


def dummy_hash():
    """Checked when the username doesn't exist, so the wait time doesn't give away
    which usernames are real."""
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = hash_password("not-a-real-password")
    return _dummy_hash


class LoginLimiter:
    """Locks a username for a few minutes after too many wrong passwords."""

    def __init__(self, max_attempts=5, window_seconds=300):
        self.max_attempts = max_attempts
        self.window = window_seconds
        self._failures = {}

    def _recent(self, key):
        cutoff = time.time() - self.window
        self._failures[key] = [t for t in self._failures.get(key, []) if t > cutoff]
        return self._failures[key]

    def is_locked(self, key):
        return len(self._recent(key)) >= self.max_attempts

    def record_failure(self, key):
        self._recent(key).append(time.time())

    def reset(self, key):
        self._failures.pop(key, None)


# =============================================================================
# 3. THE DATABASE   (every SQL statement in the program is in this class)
# =============================================================================
ARCHIVE_DAYS = 30                          # deleted expenses can be restored for this many days
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def now_text():
    return datetime.now().strftime(TIME_FORMAT)


def archive_cutoff():
    """Anything deleted before this moment is older than 30 days."""
    return (datetime.now() - timedelta(days=ARCHIVE_DAYS)).strftime(TIME_FORMAT)


def archive_days_left(deleted_at):
    """How many days are left to restore an expense that was deleted at `deleted_at`."""
    expires = datetime.strptime(deleted_at, TIME_FORMAT) + timedelta(days=ARCHIVE_DAYS)
    return max(0, math.ceil((expires - datetime.now()).total_seconds() / 86400))


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS categories (
    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    name        TEXT NOT NULL COLLATE NOCASE,
    bucket      TEXT NOT NULL CHECK (bucket IN ('needs', 'wants', 'savings')),
    emoji       TEXT NOT NULL,
    UNIQUE (user_id, name)
);
CREATE TABLE IF NOT EXISTS expenses (
    expense_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    category_id  INTEGER NOT NULL REFERENCES categories (category_id) ON DELETE RESTRICT,
    description  TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    expense_date TEXT NOT NULL,
    created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at   TEXT                       -- empty = active; a date/time = moved to the Archive
);
CREATE INDEX IF NOT EXISTS idx_expenses_user_date ON expenses (user_id, expense_date);
CREATE TABLE IF NOT EXISTS budgets (
    user_id      INTEGER NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    period       TEXT NOT NULL CHECK (period IN ('week', 'month')),
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    PRIMARY KEY (user_id, period)
);
"""

# Categories every new account starts with: (name, group, emoji)
DEFAULT_CATEGORIES = (
    ("Food & Groceries", "needs", "\U0001F6D2"),
    ("Transportation", "needs", "\U0001F68C"),
    ("Bills & Utilities", "needs", "\U0001F4A1"),
    ("Health", "needs", "\U0001F48A"),
    ("School & Supplies", "needs", "\u270F\uFE0F"),
    ("Rent & Housing", "needs", "\U0001F3E0"),
    ("Dining Out", "wants", "\U0001F35C"),
    ("Shopping", "wants", "\U0001F6CD\uFE0F"),
    ("Entertainment", "wants", "\U0001F3AE"),
    ("Subscriptions", "wants", "\U0001F4FA"),
    ("Personal Care", "wants", "\U0001F485"),
    ("Savings", "savings", "\U0001F437"),
    ("Emergency Fund", "savings", "\U0001F6DF"),
)
BUCKET_EMOJI = {"needs": "\U0001F4CC", "wants": "\U0001F380", "savings": "\U0001F4B0"}   # used when you pick no emoji

# Quick-pick list for the category emoji (you can also type or paste any emoji yourself)
EMOJI_CHOICES = (
    "🛒", "🍎", "🥗", "🍚", "☕", "🧋", "🍔", "🍕", "🍜", "🚌", "🚕", "⛽", "💡", "💧",
    "📱", "🌐", "💊", "🏥", "📚", "✏️", "🎒", "🏠", "🛋️", "👕", "👟", "🛍️", "💄", "💅",
    "🎮", "🎬", "🎵", "📺", "🎁", "🐶", "🐱", "🌸", "✈️", "🏖️", "💪", "⚽", "🎓", "💰",
    "🐷", "🛟", "🏦", "📈", "💳", "🎀", "🧾", "🧴", "🚿", "🔧",
)


def clean_emoji(text):
    """Check a typed emoji. Returns (emoji_or_None, error_or_None). Empty means 'use the default'."""
    text = (text or "").strip()
    if not text:
        return None, None
    if len(text) > 8:
        return None, "Please use just one emoji"
    if text.isascii() or any(c.isalnum() for c in text):
        return None, "Please use an emoji (no letters or numbers)"
    return text, None


class Database:
    """One SQLite file. Every method that touches expenses, categories or budgets
    takes a user_id, so one person can never see or change another person's data."""

    def __init__(self, path=DB_FILE):
        self.conn = sqlite3.connect(str(path))
        self.conn.row_factory = sqlite3.Row                # rows can be read by column name
        self.conn.execute("PRAGMA foreign_keys = ON")      # make SQLite enforce foreign keys
        self.conn.executescript(SCHEMA)
        self._upgrade_old_database()

    def _upgrade_old_database(self):
        """Databases made before the Archive feature have no 'deleted_at' column. Add it,
        so people keep all their existing expenses."""
        columns = [row["name"] for row in self.conn.execute("PRAGMA table_info(expenses)")]
        if "deleted_at" not in columns:
            self.conn.execute("ALTER TABLE expenses ADD COLUMN deleted_at TEXT")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_expenses_deleted ON expenses (user_id, deleted_at)")
        self.conn.commit()

    def close(self):
        self.conn.close()

    def _write(self, sql, params=()):
        """Run an INSERT/UPDATE/DELETE: commit if it works, roll back if it fails."""
        try:
            cursor = self.conn.execute(sql, params)
            self.conn.commit()
            return cursor
        except sqlite3.Error:
            self.conn.rollback()
            raise

    def _write_many(self, sql, rows):
        """Run one statement for many rows as ONE all-or-nothing step. Returns how many rows changed."""
        try:
            cursor = self.conn.executemany(sql, rows)
            self.conn.commit()
            return cursor.rowcount
        except sqlite3.Error:
            self.conn.rollback()
            raise

    # ----- users -----
    def create_user(self, username, password_hash):
        """Create the user AND their starter categories in one all-or-nothing step."""
        try:
            with self.conn:                                 # commits, or rolls back on error
                cursor = self.conn.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (username, password_hash))
                user_id = cursor.lastrowid
                self.conn.executemany(
                    "INSERT INTO categories (user_id, name, bucket, emoji) VALUES (?, ?, ?, ?)",
                    [(user_id, *row) for row in DEFAULT_CATEGORIES])
        except sqlite3.IntegrityError:
            raise ValueError("That username is already taken")
        return user_id

    def get_user_by_username(self, username):
        return self.conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()

    # ----- categories -----
    def get_categories(self, user_id):
        return self.conn.execute(
            "SELECT * FROM categories WHERE user_id = ? "
            "ORDER BY CASE bucket WHEN 'needs' THEN 1 WHEN 'wants' THEN 2 ELSE 3 END, name",
            (user_id,)).fetchall()

    def get_category(self, user_id, category_id):
        return self.conn.execute("SELECT * FROM categories WHERE user_id = ? AND category_id = ?",
                                 (user_id, category_id)).fetchone()

    def add_category(self, user_id, name, bucket, emoji=None):
        try:
            self._write("INSERT INTO categories (user_id, name, bucket, emoji) VALUES (?, ?, ?, ?)",
                        (user_id, name, bucket, emoji or BUCKET_EMOJI[bucket]))
        except sqlite3.IntegrityError:
            raise ValueError("You already have a category with that name")

    def update_category(self, user_id, category_id, name, bucket, emoji=None):
        """Change a category's name, group or emoji. Its expenses follow it automatically."""
        try:
            cursor = self._write("UPDATE categories SET name = ?, bucket = ?, emoji = ? "
                                 "WHERE user_id = ? AND category_id = ?",
                                 (name, bucket, emoji or BUCKET_EMOJI[bucket], user_id, category_id))
        except sqlite3.IntegrityError:
            raise ValueError("You already have a category with that name")
        return cursor.rowcount > 0

    def delete_category(self, user_id, category_id):
        try:
            cursor = self._write("DELETE FROM categories WHERE user_id = ? AND category_id = ?",
                                 (user_id, category_id))
        except sqlite3.IntegrityError:
            raise ValueError("That category is used by some expenses (including archived ones), "
                             "so it can't be deleted")
        return cursor.rowcount > 0

    # ----- expenses: Create / Read / Update / Delete -----
    def add_expense(self, user_id, category_id, description, amount_cents, expense_date):
        return self._write(
            "INSERT INTO expenses (user_id, category_id, description, amount_cents, expense_date) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, category_id, description, amount_cents, expense_date)).lastrowid

    _SELECT = ("SELECT e.expense_id, e.description, e.amount_cents, e.expense_date, e.deleted_at, "
               "c.category_id, c.name AS category, c.bucket, c.emoji "
               "FROM expenses e JOIN categories c ON c.category_id = e.category_id ")

    def get_expense(self, user_id, expense_id):
        return self.conn.execute(
            self._SELECT + "WHERE e.user_id = ? AND e.expense_id = ? AND e.deleted_at IS NULL",
            (user_id, expense_id)).fetchone()

    def list_expenses(self, user_id, start=None, end=None, category_id=None, search="", limit=None):
        sql, params = self._SELECT + "WHERE e.user_id = ? AND e.deleted_at IS NULL ", [user_id]
        if start:
            sql += "AND e.expense_date >= ? "
            params.append(start)
        if end:
            sql += "AND e.expense_date <= ? "
            params.append(end)
        if category_id:
            sql += "AND e.category_id = ? "
            params.append(category_id)
        if search:
            escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            sql += "AND e.description LIKE ? ESCAPE '\\' "
            params.append(f"%{escaped}%")
        sql += "ORDER BY e.expense_date DESC, e.expense_id DESC "
        if limit:
            sql += "LIMIT ?"
            params.append(limit)
        return self.conn.execute(sql, params).fetchall()

    def update_expense(self, user_id, expense_id, category_id, description, amount_cents, expense_date):
        cursor = self._write(
            "UPDATE expenses SET category_id = ?, description = ?, amount_cents = ?, expense_date = ? "
            "WHERE user_id = ? AND expense_id = ?",
            (category_id, description, amount_cents, expense_date, user_id, expense_id))
        return cursor.rowcount > 0

    # ----- the Archive: "deleting" only hides an expense; it can be restored for 30 days -----
    def archive_expenses(self, user_id, expense_ids):
        """Move one or many expenses to the Archive. Returns how many were moved."""
        now = now_text()
        return self._write_many("UPDATE expenses SET deleted_at = ? "
                                "WHERE user_id = ? AND expense_id = ? AND deleted_at IS NULL",
                                [(now, user_id, i) for i in expense_ids])

    def list_archived(self, user_id):
        return self.conn.execute(
            self._SELECT + "WHERE e.user_id = ? AND e.deleted_at IS NOT NULL AND e.deleted_at >= ? "
            "ORDER BY e.deleted_at DESC", (user_id, archive_cutoff())).fetchall()

    def restore_expenses(self, user_id, expense_ids):
        """Bring one or many expenses back from the Archive. Returns how many were restored."""
        cutoff = archive_cutoff()
        return self._write_many("UPDATE expenses SET deleted_at = NULL WHERE user_id = ? AND expense_id = ? "
                                "AND deleted_at IS NOT NULL AND deleted_at >= ?",
                                [(user_id, i, cutoff) for i in expense_ids])

    def delete_forever(self, user_id, expense_ids):
        """Permanently remove expenses that are already in the Archive. Returns how many."""
        return self._write_many("DELETE FROM expenses WHERE user_id = ? AND expense_id = ? "
                                "AND deleted_at IS NOT NULL", [(user_id, i) for i in expense_ids])

    def purge_expired(self):
        """Permanently remove everything that has been in the Archive for more than 30 days."""
        cursor = self._write("DELETE FROM expenses WHERE deleted_at IS NOT NULL AND deleted_at < ?",
                             (archive_cutoff(),))
        return cursor.rowcount

    # ----- totals -----
    def total_spent(self, user_id, start, end):
        return self.conn.execute(
            "SELECT COALESCE(SUM(amount_cents), 0) FROM expenses "
            "WHERE user_id = ? AND deleted_at IS NULL AND expense_date BETWEEN ? AND ?",
            (user_id, start, end)).fetchone()[0]

    def totals_by_bucket(self, user_id, start, end):
        rows = self.conn.execute(
            "SELECT c.bucket, SUM(e.amount_cents) FROM expenses e "
            "JOIN categories c ON c.category_id = e.category_id "
            "WHERE e.user_id = ? AND e.deleted_at IS NULL AND e.expense_date BETWEEN ? AND ? "
            "GROUP BY c.bucket",
            (user_id, start, end)).fetchall()
        return {bucket: total for bucket, total in rows}

    def totals_by_category(self, user_id, start, end):
        return self.conn.execute(
            "SELECT c.name, c.emoji, SUM(e.amount_cents) AS total FROM expenses e "
            "JOIN categories c ON c.category_id = e.category_id "
            "WHERE e.user_id = ? AND e.deleted_at IS NULL AND e.expense_date BETWEEN ? AND ? "
            "GROUP BY c.category_id ORDER BY total DESC", (user_id, start, end)).fetchall()

    # ----- budgets (one for 'week' and/or one for 'month') -----
    def get_budgets(self, user_id):
        rows = self.conn.execute("SELECT period, amount_cents FROM budgets WHERE user_id = ?",
                                 (user_id,)).fetchall()
        return {row["period"]: row["amount_cents"] for row in rows}

    def set_budget(self, user_id, period, amount_cents):
        self._write("INSERT OR REPLACE INTO budgets (user_id, period, amount_cents) VALUES (?, ?, ?)",
                    (user_id, period, amount_cents))

    def clear_budget(self, user_id, period):
        self._write("DELETE FROM budgets WHERE user_id = ? AND period = ?", (user_id, period))


def validate_expense(description, amount_text, category_id, date_text):
    """Check the expense form. Returns (error_message_or_None, clean_values)."""
    description = (description or "").strip()
    if not description:
        return "Description is required", None
    if len(description) > 100:
        return "Description must be 100 characters or less", None
    try:
        cents = parse_money(amount_text)
    except ValueError as error:
        return str(error), None
    if not category_id:
        return "Please choose a category", None
    try:
        when = date.fromisoformat(date_text)
    except ValueError:
        return "Please enter a valid date", None
    return None, {"description": description, "amount_cents": cents,
                  "category_id": category_id, "expense_date": when.isoformat()}


# =============================================================================
# 4. LOOK AND FEEL   (the pastel colors live here - change them freely!)
# =============================================================================
COLORS = {
    "cream": "#f6efe4", "paper": "#fffaf3", "ink": "#3b2d31", "muted": "#8c7b7f",
    "line": "#eadfd0", "cocoa": "#2b2024",
    "pink": "#fbc9de", "pink_d": "#e0709f", "pink_l": "#fde8f0",
    "sage": "#d3e4ae", "sage_d": "#6e8f4b", "sage_l": "#eaf3d6",
    "butter": "#fce8a6", "butter_l": "#fff4cf",
    "sky": "#cbdcf8", "danger": "#d4506b", "danger_l": "#fde2e8",
}
DONUT_COLORS = ("#f4a3c4", "#b9cf8a", "#f9d77e", "#a9c1f2", "#d8c0f0",
                "#ffc7a6", "#8fd3c8", "#f2b8b8", "#c9c9a0", "#e5a9e0")
JAR_COLORS = {"needs": "#b6d27e", "wants": "#f4a6c6", "savings": "#f7d56a"}
CHIP_COLORS = {          # status -> (background, text)
    "ok": ("#d3e4ae", "#3f5a24"), "done": ("#d3e4ae", "#3f5a24"),
    "warn": ("#fce8a6", "#7a5a06"), "over": ("#fde2e8", "#d4506b"),
    "building": ("#cbdcf8", "#34568f"), "none": ("#eee5da", "#8c7b7f"),
}

STYLE = """
* { font-family: "Nunito", "Segoe UI", "Segoe UI Emoji", "Apple Color Emoji", sans-serif;
    font-size: 14px; color: #3b2d31; }
QMainWindow, QFrame#page, QScrollArea { background: #f6efe4; border: none; }

/* ----- sidebar ----- */
QFrame#sidebar { background: #2b2024; }
QLabel#logo { background: #fbc9de; border-radius: 16px; font-size: 26px; }
QLabel#brandName { color: white; font-size: 22px; font-weight: 800; }
QLabel#brandTag { color: #cdb5bf; font-size: 11px; }
QPushButton#nav { text-align: left; padding: 11px 16px; border: none; border-radius: 14px;
    color: #ecd9e1; background: transparent; font-weight: 700; }
QPushButton#nav:hover { background: rgba(255, 255, 255, 0.10); }
QPushButton#nav:checked { background: #fbc9de; color: #2b2024; }
QFrame#me { background: rgba(255, 255, 255, 0.08); border-radius: 18px; }
QLabel#avatar { background: #fce8a6; color: #2b2024; border-radius: 20px; font-weight: 800; }
QLabel#meName { color: white; font-weight: 700; }
QLabel#meSub { color: #cdb5bf; font-size: 11px; }
QPushButton#logout { background: rgba(255, 255, 255, 0.14); color: white; border: none;
    border-radius: 12px; padding: 8px; font-weight: 700; }
QPushButton#logout:hover { background: rgba(255, 255, 255, 0.24); }

/* ----- text ----- */
QLabel#h1 { font-size: 26px; font-weight: 800; }
QLabel#h2 { font-size: 17px; font-weight: 800; }
QLabel#sub, QLabel#muted { color: #8c7b7f; }
QLabel#muted { font-size: 12px; }
QLabel#error { color: #d4506b; font-weight: 700; }
QLabel#notice { background: #fff4cf; border: 2px dashed #fce8a6; border-radius: 14px; padding: 10px 14px; }
QLabel#periodLabel { font-size: 16px; font-weight: 800; }

/* ----- cards ----- */
QFrame#card { background: #fffaf3; border: 2px solid #ffffff; border-radius: 22px; }
QFrame#jarCard { background: #ffffff; border: 2px solid #eadfd0; border-radius: 20px; }
QLabel#jarTitle { font-weight: 800; font-size: 15px; }
QLabel#jarAmount { font-weight: 800; }
QLabel#statTitle { font-weight: 700; color: rgba(59, 45, 49, 0.8); }
QLabel#statValue { font-size: 28px; font-weight: 800; }
QLabel#statNote { font-size: 12px; color: rgba(59, 45, 49, 0.7); }
QLabel#statIcon { background: rgba(255, 255, 255, 0.65); border-radius: 14px; font-size: 18px; }
QProgressBar { background: rgba(255, 255, 255, 0.7); border: none; border-radius: 5px;
    max-height: 10px; min-height: 10px; }
QProgressBar::chunk { background: #6e8f4b; border-radius: 5px; }
QFrame#rule { border-radius: 18px; }

/* ----- buttons ----- */
QPushButton#primary { background: #e0709f; color: white; border: none; border-radius: 18px;
    padding: 10px 22px; font-weight: 800; }
QPushButton#primary:hover { background: #d4608f; }
QPushButton#primary:pressed { background: #b9507c; }
QPushButton#soft { background: white; border: 2px solid #eadfd0; border-radius: 18px;
    padding: 8px 18px; font-weight: 700; }
QPushButton#soft:hover { background: #fde8f0; }
QPushButton#danger { background: #fde2e8; color: #d4506b; border: none; border-radius: 18px;
    padding: 8px 18px; font-weight: 800; }
QPushButton#danger:hover { background: #f9ccd7; }
QPushButton#link { background: transparent; border: none; color: #e0709f; font-weight: 800; }
QPushButton#link:hover { text-decoration: underline; }
QFrame#segBox { background: white; border: 2px solid #eadfd0; border-radius: 20px; }
QPushButton#seg { background: transparent; border: none; border-radius: 15px; padding: 6px 18px;
    color: #8c7b7f; font-weight: 700; }
QPushButton#seg:checked { background: #fbc9de; color: #2b2024; }
QPushButton#round { background: white; border: 2px solid #eadfd0; border-radius: 17px;
    min-width: 34px; max-width: 34px; min-height: 34px; max-height: 34px; font-size: 18px;
    font-weight: 800; }
QPushButton#round:hover { background: #fde8f0; }

/* ----- inputs ----- */
QLineEdit, QComboBox, QDateEdit { background: white; border: 2px solid #eadfd0;
    border-radius: 14px; padding: 8px 12px; min-height: 22px; }
QLineEdit:focus, QComboBox:focus, QDateEdit:focus { border: 2px solid #e0709f; }
QComboBox::drop-down, QDateEdit::drop-down { border: none; width: 26px; }
QComboBox QAbstractItemView { background: white; selection-background-color: #fde8f0;
    selection-color: #3b2d31; border: 2px solid #eadfd0; }

/* ----- tables and lists ----- */
QTableWidget, QListWidget { background: #fffaf3; border: none; outline: none; }
QTableWidget::item { padding: 6px; border-bottom: 1px solid #eadfd0; }
QTableWidget::item:selected, QListWidget::item:selected { background: #fde8f0; color: #3b2d31; }
QListWidget::item { padding: 6px 8px; border-radius: 10px; }
QHeaderView::section { background: #fffaf3; color: #8c7b7f; border: none;
    border-bottom: 2px solid #eadfd0; padding: 8px; font-weight: 700; }

/* ----- checkbox ----- */
QCheckBox { spacing: 8px; font-weight: 700; }
QCheckBox::indicator { width: 18px; height: 18px; border-radius: 6px;
    border: 2px solid #d9c9b4; background: white; }
QCheckBox::indicator:checked { background: #e0709f; border: 2px solid #e0709f; }

/* ----- login page ----- */
QFrame#hero { background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
    stop:0 #fbc9de, stop:0.5 #f9d9e6, stop:1 #fce8a6); }
QLabel#heroLogo { background: white; border-radius: 28px; font-size: 52px; }
QLabel#wordmark { font-size: 48px; font-weight: 800; color: #2b2024; }
QLabel#tagline { font-size: 16px; font-weight: 700; color: #6b5058; }
QFrame#perk { background: rgba(255, 255, 255, 0.72); border-radius: 18px; }
QFrame#authCard { background: #fffaf3; border-radius: 28px; }
"""


def clear_layout(layout):
    """Remove (and delete) everything inside a layout, so it can be refilled."""
    while layout.count():
        item = layout.takeAt(0)
        if item.widget() is not None:
            item.widget().deleteLater()
        elif item.layout() is not None:
            clear_layout(item.layout())


def plural(count, word):
    """plural(1, 'expense') -> '1 expense'   |   plural(3, 'expense') -> '3 expenses'"""
    return f"{count} {word}{'' if count == 1 else 's'}"


def make_label(text="", name=None, wrap=False, align=None):
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)          # show text exactly as typed (no HTML tricks)
    if name:
        label.setObjectName(name)
    if wrap:
        label.setWordWrap(True)
    if align is not None:
        label.setAlignment(align)
    return label


def make_button(text, name="soft"):
    button = QPushButton(text)
    button.setObjectName(name)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def make_card(title=None):
    """A rounded white card. Returns (card, layout) so you can add things to the layout."""
    card = QFrame()
    card.setObjectName("card")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(22, 20, 22, 20)
    layout.setSpacing(12)
    if title:
        layout.addWidget(make_label(title, "h2"))
    return card, layout


def make_table(headers, multi=False):
    """A read-only table whose rows can be selected (multi=True: Ctrl/Shift-click to pick several)."""
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection if multi
                           else QAbstractItemView.SelectionMode.SingleSelection)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(40)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    table.setShowGrid(False)
    return table


def table_item(text, align_right=False, data=None):
    item = QTableWidgetItem(text)
    if align_right:
        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    if data is not None:
        item.setData(Qt.ItemDataRole.UserRole, data)      # secretly remember the id
    return item


def color_chip(label, status, text):
    """Turn a QLabel into a small colored pill like 'On track'."""
    background, foreground = CHIP_COLORS.get(status, CHIP_COLORS["none"])
    label.setText(text)
    label.setStyleSheet(f"background: {background}; color: {foreground}; border-radius: 10px; "
                        "padding: 3px 12px; font-weight: 800; font-size: 12px;")


# =============================================================================
# 5. CUSTOM WIDGETS: jars, donut chart, stat cards, week/month bar
# =============================================================================
class JarWidget(QWidget):
    """A glass jar that fills up. It draws itself in paintEvent()."""

    def __init__(self, key, emoji):
        super().__init__()
        self.key = key
        self.fill_pct = 0
        self.setFixedSize(100, 150)
        self.emoji = QLabel(emoji, self)                       # the little emoji on the jar
        self.emoji.setStyleSheet("background: transparent; font-size: 30px;")
        self.emoji.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.emoji.setGeometry(0, 45, 100, 70)

    def set_fill(self, percent):
        self.fill_pct = max(0, min(100, percent))
        self.update()                                          # ask Qt to repaint

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        body = QRectF(10, 22, 80, 122)
        shape = QPainterPath()
        shape.addRoundedRect(body, 18, 18)

        painter.setPen(Qt.PenStyle.NoPen)                      # 1) empty jar
        painter.setBrush(QColor("#fbf5ec"))
        painter.drawPath(shape)

        fill_height = body.height() * self.fill_pct / 100      # 2) the colored "liquid"
        if fill_height > 0:
            painter.save()
            painter.setClipPath(shape)                         # keep it inside the jar
            painter.setBrush(QColor(JAR_COLORS.get(self.key, "#f4a6c6")))
            painter.drawRect(QRectF(body.left(), body.bottom() - fill_height,
                                    body.width(), fill_height))
            painter.restore()

        painter.setPen(QPen(QColor("#d9c9b4"), 3))             # 3) glass outline
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(shape)

        painter.setPen(Qt.PenStyle.NoPen)                      # 4) the lid
        painter.setBrush(QColor(COLORS["cocoa"]))
        painter.drawRoundedRect(QRectF(28, 6, 44, 16), 6, 6)


class DonutWidget(QWidget):
    """A ring chart: one colored slice per category."""

    def __init__(self):
        super().__init__()
        self.slices = []                                       # list of (cents, color)
        self.setFixedSize(190, 190)
        layout = QVBoxLayout(self)
        layout.addStretch()
        self.caption = make_label("Total", "muted", align=Qt.AlignmentFlag.AlignCenter)
        self.total_label = make_label("", align=Qt.AlignmentFlag.AlignCenter)
        self.total_label.setStyleSheet("background: transparent; font-weight: 800; font-size: 15px;")
        layout.addWidget(self.caption)
        layout.addWidget(self.total_label)
        layout.addStretch()

    def set_slices(self, slices):
        self.slices = slices
        self.total_label.setText(peso(sum(amount for amount, _ in slices)))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        outer = QRectF(8, 8, self.width() - 16, self.height() - 16)
        total = sum(amount for amount, _ in self.slices)
        if total <= 0:
            painter.setBrush(QColor("#eadfd2"))                # empty grey ring
            painter.drawEllipse(outer)
        else:
            start, running, drawn = 90 * 16, 0, 0              # Qt angles: 1/16 of a degree
            for amount, color in self.slices:
                running += amount
                end = round(running * 360 * 16 / total)
                painter.setBrush(QColor(color))
                painter.drawPie(outer, start - drawn, -(end - drawn))   # negative = clockwise
                drawn = end
        painter.setBrush(QColor(COLORS["paper"]))              # the hole in the middle
        painter.drawEllipse(outer.adjusted(32, 32, -32, -32))


class StatCard(QFrame):
    """A colored summary card: title, big number, small note (and optional progress bar)."""

    def __init__(self, title, icon, with_bar=False):
        super().__init__()
        self.setObjectName("stat")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(3)
        top = QHBoxLayout()
        top.addWidget(make_label(title, "statTitle"))
        top.addStretch()
        icon_label = make_label(icon, "statIcon", align=Qt.AlignmentFlag.AlignCenter)
        icon_label.setFixedSize(38, 38)
        top.addWidget(icon_label)
        self.title_label = top.itemAt(0).widget()
        self.icon_label = icon_label
        self.value = make_label("", "statValue")
        self.bar = None
        if with_bar:
            self.bar = QProgressBar()
            self.bar.setRange(0, 100)
            self.bar.setTextVisible(False)
        self.note = make_label("", "statNote", wrap=True)
        layout.addLayout(top)
        layout.addWidget(self.value)
        if self.bar:
            layout.addWidget(self.bar)
        layout.addWidget(self.note)

    def set_color(self, color):
        self.setStyleSheet(f"QFrame#stat {{ background: {color}; border-radius: 22px; }}")


class BucketCard(QFrame):
    """One 50/30/20 jar with its label, amounts and status chip."""

    def __init__(self, spec):
        super().__init__()
        self.setObjectName("jarCard")
        self.spec = spec
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 12, 8, 12)
        layout.setSpacing(4)
        self.chip = QLabel()
        self.jar = JarWidget(spec.key, spec.emoji)
        self.title = make_label(f"{spec.label} \u00b7 {spec.percent}%", "jarTitle",
                                align=Qt.AlignmentFlag.AlignCenter)
        self.amount = make_label("", "jarAmount", align=Qt.AlignmentFlag.AlignCenter)
        hint = "a limit (stay under it)" if spec.kind == "limit" else "a goal (reach it!)"
        self.hint = make_label(hint, "muted", align=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.chip, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.jar, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.title)
        layout.addWidget(self.amount)
        layout.addWidget(self.hint)

    def show_result(self, result, has_budget):
        color_chip(self.chip, result.status, result.status_text)
        self.jar.set_fill(result.fill_pct)
        text = peso(result.spent_cents)
        if has_budget:
            text += f"  of {peso(result.target_cents)}"
        self.amount.setText(text)


class PeriodBar(QFrame):
    """Week / Month (/ All) buttons with  <  label  >  arrows. Tells the page when it changes."""
    changed = pyqtSignal()

    def __init__(self, allow_all=False):
        super().__init__()
        self.period = "month"
        self.anchor = date.today()
        self.buttons = {}

        box = QFrame()
        box.setObjectName("segBox")
        box_layout = QHBoxLayout(box)
        box_layout.setContentsMargins(4, 3, 4, 3)
        box_layout.setSpacing(2)
        choices = [("week", "Week"), ("month", "Month")] + ([("all", "All")] if allow_all else [])
        for key, text in choices:
            button = make_button(text, "seg")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, k=key: self.set_period(k))
            box_layout.addWidget(button)
            self.buttons[key] = button

        self.prev_button = make_button("\u2039", "round")
        self.next_button = make_button("\u203a", "round")
        self.today_button = make_button("Today", "link")
        self.label = make_label("", "periodLabel", align=Qt.AlignmentFlag.AlignCenter)
        self.label.setMinimumWidth(190)
        self.prev_button.clicked.connect(lambda checked=False: self.shift(-1))
        self.next_button.clicked.connect(lambda checked=False: self.shift(1))
        self.today_button.clicked.connect(self.go_today)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        for widget in (box, self.prev_button, self.label, self.next_button, self.today_button):
            layout.addWidget(widget)
        layout.addStretch()
        self.refresh_label()

    def bounds(self):
        """(first_day, last_day) as dates, or (None, None) when showing all time."""
        if self.period == "all":
            return None, None
        return period_bounds(self.period, self.anchor)

    def set_period(self, period):
        self.period = period
        self.anchor = date.today()
        self.refresh_label()
        self.changed.emit()

    def shift(self, steps):
        self.anchor = shift_anchor(self.period, self.anchor, steps)
        self.refresh_label()
        self.changed.emit()

    def go_today(self):
        self.anchor = date.today()
        self.refresh_label()
        self.changed.emit()

    def refresh_label(self):
        for key, button in self.buttons.items():
            button.setChecked(key == self.period)
        is_all = self.period == "all"
        for widget in (self.prev_button, self.next_button, self.today_button):
            widget.setVisible(not is_all)
        if is_all:
            self.label.setText("All time")
        else:
            start, end = self.bounds()
            self.label.setText(period_label(self.period, start, end))


# =============================================================================
# 6. DIALOGS AND PAGES
# =============================================================================
class SuccessDialog(QDialog):
    """A friendly pop-up that confirms an action is finished ("it worked!")."""

    def __init__(self, parent, title, message, emoji):
        super().__init__(parent)
        self.setWindowTitle("SpendWise")
        self.setModal(True)
        self.setMinimumWidth(400)
        badge = make_label(emoji, align=Qt.AlignmentFlag.AlignCenter)
        badge.setFixedSize(78, 78)
        badge.setStyleSheet(f"background: {COLORS['sage']}; border-radius: 39px; font-size: 36px;")
        heading = make_label(title, "h2", align=Qt.AlignmentFlag.AlignCenter)
        text = make_label(message, "sub", wrap=True, align=Qt.AlignmentFlag.AlignCenter)
        ok_button = make_button("OK", "primary")
        ok_button.setDefault(True)
        ok_button.clicked.connect(self.accept)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 24)
        layout.setSpacing(12)
        layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(heading)
        layout.addWidget(text)
        layout.addSpacing(6)
        layout.addWidget(ok_button)


def show_success(parent, title, message, emoji="\u2705"):
    """Show the 'it worked!' pop-up and wait until the user presses OK."""
    SuccessDialog(parent, title, message, emoji).exec()


class ExpenseDialog(QDialog):
    """Pop-up form used for both 'Add expense' and 'Edit expense'."""

    def __init__(self, parent, categories, expense=None):
        super().__init__(parent)
        self.values = None                                     # filled in when Save works
        self.setWindowTitle("Edit expense" if expense else "Add an expense")
        self.setMinimumWidth(420)

        self.description_edit = QLineEdit()
        self.description_edit.setPlaceholderText("e.g. Milk tea")
        self.description_edit.setMaxLength(100)
        self.amount_edit = QLineEdit()
        self.amount_edit.setPlaceholderText("e.g. 85.50")
        self.category_combo = QComboBox()
        self.category_combo.addItem("Choose a category", 0)
        for category in categories:
            group = BUCKET_LABELS[category["bucket"]]
            self.category_combo.addItem(f"{category['emoji']}  {category['name']}   ({group})",
                                        category["category_id"])
        self.date_edit = QDateEdit()
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())
        self.error_label = make_label("", "error", wrap=True)

        if expense:                                            # editing: show the current values
            self.description_edit.setText(expense["description"])
            self.amount_edit.setText(money_to_input(expense["amount_cents"]))
            self.category_combo.setCurrentIndex(max(0, self.category_combo.findData(expense["category_id"])))
            self.date_edit.setDate(QDate.fromString(expense["expense_date"], "yyyy-MM-dd"))

        save_button = make_button("Save expense", "primary")
        cancel_button = make_button("Cancel", "soft")
        save_button.setDefault(True)
        save_button.clicked.connect(self.on_save)
        cancel_button.clicked.connect(self.reject)

        form = QFormLayout()
        form.setSpacing(12)
        form.addRow("What was it for?", self.description_edit)
        form.addRow(f"Amount ({PESO})", self.amount_edit)
        form.addRow("Category", self.category_combo)
        form.addRow("Date", self.date_edit)
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(cancel_button)
        buttons.addWidget(save_button)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)
        layout.addWidget(make_label("\u2728 " + self.windowTitle(), "h2"))
        layout.addLayout(form)
        layout.addWidget(self.error_label)
        layout.addLayout(buttons)

    def on_save(self):
        error, values = validate_expense(
            self.description_edit.text(), self.amount_edit.text(),
            self.category_combo.currentData(), self.date_edit.date().toString("yyyy-MM-dd"))
        if error:
            self.error_label.setText(error)                    # show it and keep the dialog open
            return
        self.values = values
        self.accept()


def run_expense_dialog(parent, db, user_id, expense=None):
    """Open the add/edit form and save the result. Returns the saved values (a dict),
    or None if nothing was saved."""
    dialog = ExpenseDialog(parent, db.get_categories(user_id), expense)
    if not dialog.exec():                                      # 1 = Saved, 0 = Cancelled
        return None
    v = dialog.values
    try:
        if expense is None:
            db.add_expense(user_id, v["category_id"], v["description"], v["amount_cents"], v["expense_date"])
        else:
            db.update_expense(user_id, expense["expense_id"], v["category_id"], v["description"],
                              v["amount_cents"], v["expense_date"])
    except sqlite3.Error as error:
        QMessageBox.critical(parent, "SpendWise", f"Could not save the expense: {error}")
        return None
    return v


def make_scroll_page():
    """A page that can scroll. Returns (page, layout_to_fill)."""
    page = QFrame()
    page.setObjectName("page")
    outer = QVBoxLayout(page)
    outer.setContentsMargins(0, 0, 0, 0)
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    outer.addWidget(scroll)
    content = QFrame()
    content.setObjectName("page")
    scroll.setWidget(content)
    layout = QVBoxLayout(content)
    layout.setContentsMargins(32, 26, 32, 32)
    layout.setSpacing(18)
    return page, layout


class DashboardPage(QFrame):
    """Greeting, 4 summary cards, the 50/30/20 jars, a donut chart and recent expenses."""

    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        page, layout = make_scroll_page()
        outer.addWidget(page)

        # --- header ---
        head = QHBoxLayout()
        titles = QVBoxLayout()
        self.greeting = make_label("", "h1")
        self.subtitle = make_label("", "sub")
        titles.addWidget(self.greeting)
        titles.addWidget(self.subtitle)
        add_button = make_button("+ Add expense", "primary")
        add_button.clicked.connect(self.on_add)
        head.addLayout(titles)
        head.addStretch()
        head.addWidget(add_button, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(head)

        self.bar = PeriodBar()
        self.bar.changed.connect(self.refresh)
        layout.addWidget(self.bar)
        self.notice = make_label("", "notice", wrap=True)
        layout.addWidget(self.notice)

        # --- four summary cards ---
        stats = QHBoxLayout()
        stats.setSpacing(16)
        self.budget_card = StatCard("Budget", "\U0001F4B0")
        self.spent_card = StatCard("Spent so far", "\U0001F6D2", with_bar=True)
        self.left_card = StatCard("Left to spend", "\U0001F31F")
        self.day_card = StatCard("Safe to spend today", "\U0001F4A1")
        for card, color in ((self.budget_card, COLORS["pink"]), (self.spent_card, COLORS["butter"]),
                            (self.left_card, COLORS["sage"]), (self.day_card, COLORS["sky"])):
            card.set_color(color)
            stats.addWidget(card)
        layout.addLayout(stats)

        # --- jars and donut ---
        middle = QHBoxLayout()
        middle.setSpacing(18)
        jars_card, jars_layout = make_card("\U0001FAD9 Your 50/30/20 jars")
        jar_row = QHBoxLayout()
        jar_row.setSpacing(12)
        self.bucket_cards = []
        for spec in BUCKET_SPECS:
            card = BucketCard(spec)
            self.bucket_cards.append(card)
            jar_row.addWidget(card)
        jars_layout.addLayout(jar_row)
        jars_layout.addWidget(make_label("Needs and Wants are limits (stay under). Savings is a goal (reach it!).",
                                         "muted", wrap=True))
        donut_card, donut_layout = make_card("\U0001F369 Where your money goes")
        donut_row = QHBoxLayout()
        self.donut = DonutWidget()
        self.legend = QGridLayout()
        self.legend.setHorizontalSpacing(10)
        self.legend.setVerticalSpacing(8)
        legend_box = QVBoxLayout()
        legend_box.addLayout(self.legend)
        legend_box.addStretch()
        donut_row.addWidget(self.donut)
        donut_row.addLayout(legend_box, 1)
        donut_layout.addLayout(donut_row)
        self.empty_label = make_label("\U0001F331 Nothing spent in this period yet. Add your first expense!",
                                      "muted", wrap=True)
        donut_layout.addWidget(self.empty_label)
        middle.addWidget(jars_card, 3)
        middle.addWidget(donut_card, 2)
        layout.addLayout(middle)

        # --- recent expenses ---
        recent_card, recent_layout = make_card("\U0001F9FE Recent expenses")
        self.recent_table = make_table(["Date", "Category", "Description", f"Amount ({PESO})"])
        self.recent_table.setMinimumHeight(250)
        see_all = make_button("See all expenses \u2192", "link")
        see_all.clicked.connect(lambda checked=False: self.shell.show_page(1))
        recent_layout.addWidget(self.recent_table)
        recent_layout.addWidget(see_all, 0, Qt.AlignmentFlag.AlignRight)
        layout.addWidget(recent_card)
        layout.addStretch()

    def on_add(self):
        saved = run_expense_dialog(self, self.shell.db, self.shell.user_id)
        if saved:
            self.shell.data_changed()
            self.shell.done("Expense added", f"{saved['description']} ({peso(saved['amount_cents'])}) "
                            "was added to your expenses.", "\U0001F389")

    def refresh(self):
        db, user_id = self.shell.db, self.shell.user_id
        period = self.bar.period
        start, end = self.bar.bounds()
        first, last = start.isoformat(), end.isoformat()

        budget = db.get_budgets(user_id).get(period)
        spent = db.total_spent(user_id, first, last)
        left = (budget - spent) if budget else None
        days = days_left(start, end, date.today())
        status, status_text = overall_status(budget, spent)
        word = "weekly" if period == "week" else "monthly"

        hour = time.localtime().tm_hour
        hello = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
        self.greeting.setText(f"{hello}, {self.shell.user['username']}! \U0001F338")
        self.subtitle.setText(f"Here's your {period} at a glance.")

        self.notice.setVisible(not budget)
        self.notice.setText(f"\U0001F4A1 You haven't set a {word} budget yet. Go to \u201cBudget & 50/30/20\u201d "
                            "to set one and unlock your jars and daily allowance.")

        self.budget_card.title_label.setText(f"{word.title()} budget")
        self.budget_card.value.setText(peso(budget) if budget else "Not set")
        self.budget_card.note.setText("to split 50 / 30 / 20" if budget else "set it on the Budget page")

        self.spent_card.value.setText(peso(spent))
        used = min(100, round(spent * 100 / budget)) if budget else 0
        self.spent_card.bar.setValue(used)
        bar_color = {"over": COLORS["danger"], "warn": "#d99a13"}.get(status, COLORS["sage_d"])
        self.spent_card.bar.setStyleSheet(f"QProgressBar::chunk {{ background: {bar_color}; border-radius: 5px; }}")
        self.spent_card.bar.setVisible(bool(budget))
        self.spent_card.note.setText(f"{used}% of budget used" if budget else f"this {period}")

        over = status == "over"
        self.left_card.set_color(COLORS["danger_l"] if over else COLORS["sage"])
        self.left_card.icon_label.setText("\U0001F62C" if over else "\U0001F31F")
        self.left_card.title_label.setText("Over budget by" if over else "Left to spend")
        self.left_card.value.setText(peso(abs(left)) if budget else "\u2014")
        self.left_card.note.setText(status_text)

        self.day_card.value.setText(peso(safe_per_day(left, days)) if budget and days else "\u2014")
        if budget and days:
            self.day_card.note.setText(f"for each of the {days} day{'s' if days != 1 else ''} left")
        else:
            self.day_card.note.setText("viewing another period" if budget else "needs a budget")

        buckets = analyze_buckets(budget, db.totals_by_bucket(user_id, first, last))
        for card, result in zip(self.bucket_cards, buckets):
            card.show_result(result, bool(budget))

        # donut chart + legend
        totals = db.totals_by_category(user_id, first, last)
        grand_total = sum(row["total"] for row in totals)
        self.donut.set_slices([(row["total"], DONUT_COLORS[i % len(DONUT_COLORS)])
                               for i, row in enumerate(totals)])
        clear_layout(self.legend)
        for i, row in enumerate(totals):
            swatch = QLabel()
            swatch.setFixedSize(14, 14)
            swatch.setStyleSheet(f"background: {DONUT_COLORS[i % len(DONUT_COLORS)]}; border-radius: 5px;")
            percent = make_label(f"{round(row['total'] * 100 / grand_total)}%", "muted")
            self.legend.addWidget(swatch, i, 0)
            self.legend.addWidget(make_label(f"{row['emoji']} {row['name']}"), i, 1)
            self.legend.addWidget(make_label(peso(row["total"]), "jarAmount"), i, 2)
            self.legend.addWidget(percent, i, 3)
        self.empty_label.setVisible(not totals)

        # recent expenses
        recent = db.list_expenses(user_id, first, last, limit=6)
        self.recent_table.setRowCount(len(recent))
        for row, e in enumerate(recent):
            self.recent_table.setItem(row, 0, table_item(e["expense_date"]))
            self.recent_table.setItem(row, 1, table_item(f"{e['emoji']} {e['category']}"))
            self.recent_table.setItem(row, 2, table_item(e["description"]))
            self.recent_table.setItem(row, 3, table_item(peso(e["amount_cents"]), align_right=True))


class ExpensesPage(QFrame):
    """The full list of expenses with search, filter, edit, delete and CSV export."""

    def __init__(self, shell):
        super().__init__()
        self.setObjectName("page")
        self.shell = shell
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 26, 32, 26)
        layout.setSpacing(14)

        head = QHBoxLayout()
        titles = QVBoxLayout()
        titles.addWidget(make_label("Your expenses \U0001F9FE", "h1"))
        titles.addWidget(make_label("Search, edit, and export everything you've spent.", "sub"))
        add_button = make_button("+ Add expense", "primary")
        add_button.clicked.connect(self.on_add)
        export_button = make_button("\u2B07 Export CSV", "soft")
        export_button.clicked.connect(self.on_export)
        head.addLayout(titles)
        head.addStretch()
        head.addWidget(export_button, 0, Qt.AlignmentFlag.AlignTop)
        head.addWidget(add_button, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(head)

        self.bar = PeriodBar(allow_all=True)
        self.bar.changed.connect(self.refresh)
        layout.addWidget(self.bar)

        filters = QHBoxLayout()
        self.category_combo = QComboBox()
        self.category_combo.setMinimumWidth(240)
        self.category_combo.currentIndexChanged.connect(self.refresh)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search description...")
        self.search_edit.setMaxLength(50)
        self.search_edit.textChanged.connect(self.refresh)
        filters.addWidget(self.category_combo)
        filters.addWidget(self.search_edit, 1)
        layout.addLayout(filters)

        card, card_layout = make_card()
        self.table = make_table(["Date", "Category", "Description", f"Amount ({PESO})"], multi=True)
        card_layout.addWidget(self.table)
        card_layout.addWidget(make_label("Tip: hold Ctrl or Shift to select several expenses at once.", "muted"))
        bottom = QHBoxLayout()
        self.total_label = make_label("", "h2")
        select_all_button = make_button("Select all", "soft")
        select_all_button.clicked.connect(self.table.selectAll)
        edit_button = make_button("Edit selected", "soft")
        edit_button.clicked.connect(self.on_edit)
        delete_button = make_button("Delete selected", "danger")
        delete_button.clicked.connect(self.on_delete)
        bottom.addWidget(self.total_label)
        bottom.addStretch()
        bottom.addWidget(select_all_button)
        bottom.addWidget(edit_button)
        bottom.addWidget(delete_button)
        card_layout.addLayout(bottom)
        layout.addWidget(card, 1)

    def current_filters(self):
        start, end = self.bar.bounds()
        return (start.isoformat() if start else None, end.isoformat() if end else None,
                self.category_combo.currentData() or None, self.search_edit.text().strip())

    def refresh(self, *_):
        db, user_id = self.shell.db, self.shell.user_id
        # refill the category drop-down but keep the user's current choice
        chosen = self.category_combo.currentData()
        self.category_combo.blockSignals(True)
        self.category_combo.clear()
        self.category_combo.addItem("All categories", 0)
        for category in db.get_categories(user_id):
            self.category_combo.addItem(f"{category['emoji']}  {category['name']}", category["category_id"])
        self.category_combo.setCurrentIndex(max(0, self.category_combo.findData(chosen or 0)))
        self.category_combo.blockSignals(False)

        rows = db.list_expenses(user_id, *self.current_filters(), limit=500)
        self.table.setRowCount(len(rows))
        for row, e in enumerate(rows):
            self.table.setItem(row, 0, table_item(e["expense_date"], data=e["expense_id"]))
            self.table.setItem(row, 1, table_item(f"{e['emoji']} {e['category']}"))
            self.table.setItem(row, 2, table_item(e["description"]))
            self.table.setItem(row, 3, table_item(peso(e["amount_cents"]), align_right=True))
        total = sum(e["amount_cents"] for e in rows)
        count = len(rows)
        self.total_label.setText(f"Total: {peso(total)}   ({count} expense{'s' if count != 1 else ''})")

    def selected_expense_ids(self):
        """The ids of every selected row (it can be one, or many)."""
        rows = sorted({item.row() for item in self.table.selectedItems()})
        return [self.table.item(row, 0).data(Qt.ItemDataRole.UserRole) for row in rows]

    def on_add(self):
        saved = run_expense_dialog(self, self.shell.db, self.shell.user_id)
        if saved:
            self.shell.data_changed()
            self.shell.done("Expense added", f"{saved['description']} ({peso(saved['amount_cents'])}) "
                            "was added to your expenses.", "\U0001F389")

    def on_edit(self):
        ids = self.selected_expense_ids()
        if not ids:
            QMessageBox.information(self, "SpendWise", "Please select an expense first.")
            return
        if len(ids) > 1:
            QMessageBox.information(self, "SpendWise", "Please select just one expense to edit.")
            return
        expense = self.shell.db.get_expense(self.shell.user_id, ids[0])
        saved = run_expense_dialog(self, self.shell.db, self.shell.user_id, expense) if expense else None
        if saved:
            self.shell.data_changed()
            self.shell.done("Expense updated", f"{saved['description']} was updated. "
                            f"It is now {peso(saved['amount_cents'])}.", "\u2728")

    def on_delete(self):
        ids = self.selected_expense_ids()
        if not ids:
            QMessageBox.information(self, "SpendWise", "Please select an expense first.")
            return
        many = len(ids) > 1
        answer = QMessageBox.question(
            self, "Delete expenses" if many else "Delete expense",
            f"Move {'the ' + str(len(ids)) + ' selected expenses' if many else 'the selected expense'} "
            f"to the Archive?\nYou can restore {'them' if many else 'it'} within {ARCHIVE_DAYS} days.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            moved = self.shell.db.archive_expenses(self.shell.user_id, ids)    # hidden, not erased
        except sqlite3.Error as error:
            QMessageBox.critical(self, "SpendWise", f"Could not delete the expenses: {error}")
            return
        self.shell.data_changed()
        self.shell.done("Expenses deleted" if moved != 1 else "Expense deleted",
                        f"{plural(moved, 'expense')} {'was' if moved == 1 else 'were'} moved to the Archive. "
                        f"You can restore {'it' if moved == 1 else 'them'} from the Archive page "
                        f"within {ARCHIVE_DAYS} days.", "\U0001F5D1\uFE0F")

    def on_export(self):
        """File handling: write the filtered expenses into a CSV file you can open in Excel."""
        path, _ = QFileDialog.getSaveFileName(self, "Export expenses", "spendwise_expenses.csv",
                                              "CSV file (*.csv)")
        if not path:                                           # pressed Cancel
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        rows = self.shell.db.list_expenses(self.shell.user_id, *self.current_filters())
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file)
                writer.writerow(["Date", "Category", "Group", "Description", "Amount (PHP)"])
                for e in rows:
                    description = e["description"]
                    if description[:1] in ("=", "+", "-", "@"):    # stop spreadsheet formulas
                        description = "'" + description
                    writer.writerow([e["expense_date"], e["category"], BUCKET_LABELS[e["bucket"]],
                                     description, money_to_input(e["amount_cents"])])
        except OSError as error:
            QMessageBox.warning(self, "SpendWise", f"Could not write the file: {error}")
            return
        self.shell.done("Export complete", f"Saved {len(rows)} expense{'s' if len(rows) != 1 else ''} to:\n{path}",
                        "\U0001F4C4")


class CategoryDialog(QDialog):
    """Pop-up to add or edit a category: its name, its group (Needs/Wants/Savings) and its emoji."""

    def __init__(self, parent, taken_names, category=None):
        super().__init__(parent)
        self.values = None                                     # filled in when Save works
        self.taken = {name.lower() for name in taken_names}    # names that are already used
        self.setWindowTitle("Edit category" if category else "Add a category")
        self.setMinimumWidth(460)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g. Pet food")
        self.name_edit.setMaxLength(30)
        self.group_combo = QComboBox()
        for spec in BUCKET_SPECS:
            self.group_combo.addItem(f"{spec.emoji}  {spec.label}  ({spec.percent}%)", spec.key)
        self.emoji_edit = QLineEdit()                          # type or paste ANY emoji here
        self.emoji_edit.setPlaceholderText("\U0001F436")
        self.emoji_edit.setMaxLength(8)
        self.emoji_edit.setMaximumWidth(110)
        self.emoji_pick = QComboBox()                          # ...or pick one from the list
        self.emoji_pick.addItem("Pick one...", "")
        for emoji in EMOJI_CHOICES:
            self.emoji_pick.addItem(emoji, emoji)
        self.emoji_pick.setMaxVisibleItems(12)
        self.emoji_pick.currentIndexChanged.connect(self.on_pick)
        self.error_label = make_label("", "error", wrap=True)

        if category:                                           # editing: show the current values
            self.name_edit.setText(category["name"])
            self.group_combo.setCurrentIndex(max(0, self.group_combo.findData(category["bucket"])))
            self.emoji_edit.setText(category["emoji"])

        emoji_row = QHBoxLayout()
        emoji_row.addWidget(self.emoji_edit)
        emoji_row.addWidget(self.emoji_pick)
        emoji_row.addStretch()
        form = QFormLayout()
        form.setSpacing(12)
        form.addRow("Name", self.name_edit)
        form.addRow("Group", self.group_combo)
        form.addRow("Emoji", emoji_row)
        hint = "Leave the emoji empty to use the group's default emoji."
        if category:
            hint += " Changing the group also moves this category's past expenses into the new jar."
        save_button = make_button("Save category", "primary")
        cancel_button = make_button("Cancel", "soft")
        save_button.setDefault(True)
        save_button.clicked.connect(self.on_save)
        cancel_button.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(cancel_button)
        buttons.addWidget(save_button)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)
        layout.addWidget(make_label("\U0001F308 " + self.windowTitle(), "h2"))
        layout.addLayout(form)
        layout.addWidget(make_label(hint, "muted", wrap=True))
        layout.addWidget(self.error_label)
        layout.addLayout(buttons)

    def on_pick(self, *_):
        emoji = self.emoji_pick.currentData()
        if emoji:
            self.emoji_edit.setText(emoji)

    def on_save(self):
        name = " ".join(self.name_edit.text().split())
        if not name:
            self.error_label.setText("Please type a category name.")
            return
        if name.lower() in self.taken:
            self.error_label.setText("You already have a category with that name")
            return
        emoji, problem = clean_emoji(self.emoji_edit.text())
        if problem:
            self.error_label.setText(problem)
            return
        self.values = {"name": name, "bucket": self.group_combo.currentData(), "emoji": emoji}
        self.accept()


class BudgetPage(QFrame):
    """Set your weekly/monthly budget, learn the 50/30/20 rule, and manage categories."""

    def __init__(self, shell):
        super().__init__()
        self.shell = shell
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        page, layout = make_scroll_page()
        outer.addWidget(page)

        layout.addWidget(make_label("Budget & the 50/30/20 rule \U0001F4B0", "h1"))
        layout.addWidget(make_label("Tell SpendWise how much you have. Set a weekly budget, "
                                    "a monthly budget, or both.", "sub"))

        row = QHBoxLayout()
        row.setSpacing(18)
        # --- left: budget form ---
        budget_card, budget_layout = make_card("\U0001F381 Your budget")
        form = QFormLayout()
        form.setSpacing(12)
        self.week_edit = QLineEdit()
        self.week_edit.setPlaceholderText("e.g. 1500")
        self.month_edit = QLineEdit()
        self.month_edit.setPlaceholderText("e.g. 6000")
        form.addRow(f"Weekly budget ({PESO})\n(Monday to Sunday)", self.week_edit)
        form.addRow(f"Monthly budget ({PESO})", self.month_edit)
        budget_layout.addLayout(form)
        budget_layout.addWidget(make_label("Leave a box empty if you don't want a budget for that period.",
                                           "muted", wrap=True))
        self.budget_error = make_label("", "error", wrap=True)
        save_button = make_button("Save budget", "primary")
        save_button.clicked.connect(self.on_save_budget)
        budget_layout.addWidget(self.budget_error)
        budget_layout.addWidget(save_button)
        self.split_label = make_label("", wrap=True)
        budget_layout.addWidget(self.split_label)
        budget_layout.addStretch()

        # --- right: the rule explained ---
        rule_card, rule_layout = make_card("\U0001F370 The 50/30/20 rule")
        rule_layout.addWidget(make_label(
            "A simple way to split the money you have: 50% for needs, 30% for wants, and 20% for "
            "savings. SpendWise treats your budget as the money to split.", "sub", wrap=True))
        columns = QHBoxLayout()
        columns.setSpacing(10)
        self.rule_lists = {}
        tints = {"needs": COLORS["sage_l"], "wants": COLORS["pink_l"], "savings": COLORS["butter_l"]}
        for spec in BUCKET_SPECS:
            column = QFrame()
            column.setObjectName("rule")
            column.setStyleSheet(f"QFrame#rule {{ background: {tints[spec.key]}; border-radius: 18px; }}")
            column_layout = QVBoxLayout(column)
            percent = make_label(f"{spec.percent}%")
            percent.setStyleSheet("font-size: 30px; font-weight: 800; background: transparent;")
            title = make_label(f"{spec.emoji} {spec.label}", "jarTitle")
            blurb = make_label(spec.blurb, "muted", wrap=True)
            names = make_label("", wrap=True)
            names.setStyleSheet("font-weight: 700; background: transparent;")
            for widget in (percent, title, blurb, names):
                column_layout.addWidget(widget)
            column_layout.addStretch()
            columns.addWidget(column)
            self.rule_lists[spec.key] = names
        rule_layout.addLayout(columns)

        row.addWidget(budget_card, 1)
        row.addWidget(rule_card, 1)
        layout.addLayout(row)

        # --- bottom: categories ---
        category_card, category_layout = make_card("\U0001F308 Your categories")
        category_layout.addWidget(make_label(
            "Every category belongs to Needs, Wants, or Savings, so SpendWise knows which jar to fill. "
            "Add your own, or edit one to change its name, group or emoji.", "sub", wrap=True))
        button_row = QHBoxLayout()
        add_button = make_button("+ Add category", "primary")
        add_button.clicked.connect(self.on_add_category)
        edit_button = make_button("Edit selected", "soft")
        edit_button.clicked.connect(self.on_edit_category)
        delete_button = make_button("Delete selected", "danger")
        delete_button.clicked.connect(self.on_delete_category)
        button_row.addWidget(add_button)
        button_row.addStretch()
        button_row.addWidget(edit_button)
        button_row.addWidget(delete_button)
        category_layout.addLayout(button_row)
        self.category_message = make_label("", "error", wrap=True)
        category_layout.addWidget(self.category_message)
        self.category_list = QListWidget()
        self.category_list.setMinimumHeight(240)
        category_layout.addWidget(self.category_list)
        layout.addWidget(category_card)
        layout.addStretch()

    def refresh(self):
        db, user_id = self.shell.db, self.shell.user_id
        budgets = db.get_budgets(user_id)
        self.week_edit.setText(money_to_input(budgets["week"]) if "week" in budgets else "")
        self.month_edit.setText(money_to_input(budgets["month"]) if "month" in budgets else "")
        self.budget_error.setText("")

        lines = []
        for period, word in (("month", "Monthly"), ("week", "Weekly")):
            if period in budgets:
                needs, wants, savings = budget_split(budgets[period])
                lines.append(f"{word}: {peso(budgets[period])}\n   Needs {peso(needs)}  \u00b7  "
                             f"Wants {peso(wants)}  \u00b7  Savings {peso(savings)}")
        self.split_label.setText("\n\n".join(lines))

        categories = db.get_categories(user_id)
        for spec in BUCKET_SPECS:
            names = [f"{c['emoji']} {c['name']}" for c in categories if c["bucket"] == spec.key]
            self.rule_lists[spec.key].setText("\n".join(names))
        self.category_list.clear()
        for c in categories:
            item = QListWidgetItem(f"{c['emoji']}  {c['name']}    \u2014    {BUCKET_LABELS[c['bucket']]}")
            item.setData(Qt.ItemDataRole.UserRole, c["category_id"])
            self.category_list.addItem(item)

    def on_save_budget(self):
        db, user_id = self.shell.db, self.shell.user_id
        updates, errors = {}, []
        for period, edit, label in (("week", self.week_edit, "Weekly budget"),
                                    ("month", self.month_edit, "Monthly budget")):
            text = edit.text().strip()
            if not text:
                updates[period] = None                         # empty = no budget for that period
                continue
            try:
                updates[period] = parse_money(text, label)
            except ValueError as error:
                errors.append(str(error))
        if errors:
            self.budget_error.setText("\n".join(errors))
            return
        try:
            for period, cents in updates.items():
                if cents:
                    db.set_budget(user_id, period, cents)
                else:
                    db.clear_budget(user_id, period)
        except sqlite3.Error as error:
            QMessageBox.critical(self, "SpendWise", f"Could not save the budget: {error}")
            return
        self.shell.data_changed()
        self.shell.done("Budget saved", "Your budget was updated. Open the Dashboard to see your 50/30/20 jars!",
                        "\U0001F496")

    def on_add_category(self):
        db, user_id = self.shell.db, self.shell.user_id
        dialog = CategoryDialog(self, [c["name"] for c in db.get_categories(user_id)])
        if not dialog.exec():
            return
        v = dialog.values
        try:
            db.add_category(user_id, v["name"], v["bucket"], v["emoji"])
        except ValueError as error:
            self.category_message.setText(str(error))
            return
        self.category_message.setText("")
        self.shell.data_changed()
        self.shell.done("Category added", f"\u201c{v['name']}\u201d was added to your categories.",
                        v["emoji"] or "\U0001F380")

    def on_edit_category(self):
        db, user_id = self.shell.db, self.shell.user_id
        item = self.category_list.currentItem()
        if item is None:
            self.category_message.setText("Please select a category first.")
            return
        category = db.get_category(user_id, item.data(Qt.ItemDataRole.UserRole))
        if category is None:
            return
        other_names = [c["name"] for c in db.get_categories(user_id) if c["category_id"] != category["category_id"]]
        dialog = CategoryDialog(self, other_names, category)
        if not dialog.exec():
            return
        v = dialog.values
        try:
            db.update_category(user_id, category["category_id"], v["name"], v["bucket"], v["emoji"])
        except ValueError as error:
            self.category_message.setText(str(error))
            return
        self.category_message.setText("")
        self.shell.data_changed()
        self.shell.done("Category updated", f"\u201c{v['name']}\u201d was updated.", v["emoji"] or "\u2728")

    def on_delete_category(self):
        item = self.category_list.currentItem()
        if item is None:
            self.category_message.setText("Please select a category first.")
            return
        try:
            self.shell.db.delete_category(self.shell.user_id, item.data(Qt.ItemDataRole.UserRole))
        except ValueError as error:
            self.category_message.setText(str(error))
            return
        self.category_message.setText("")
        self.shell.data_changed()
        self.shell.done("Category deleted", "The category was removed.", "\U0001F5D1\uFE0F")


class ArchivePage(QFrame):
    """Deleted expenses wait here for 30 days. Restore them, or delete them forever."""

    def __init__(self, shell):
        super().__init__()
        self.setObjectName("page")
        self.shell = shell
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 26, 32, 26)
        layout.setSpacing(14)
        layout.addWidget(make_label("Archive \U0001F5D1\uFE0F", "h1"))
        layout.addWidget(make_label(
            f"Deleted expenses stay here for {ARCHIVE_DAYS} days. Restore one before time runs out, "
            "or it will be removed for good.", "sub", wrap=True))

        card, card_layout = make_card()
        self.table = make_table(["Spent on", "Category", "Description", f"Amount ({PESO})",
                                 "Deleted on", "Time left"], multi=True)
        self.empty_label = make_label("\U0001F331 The archive is empty. Deleted expenses will show up here.",
                                      "muted", wrap=True)
        restore_button = make_button("Restore selected", "primary")
        restore_button.clicked.connect(self.on_restore)
        forever_button = make_button("Delete forever", "danger")
        forever_button.clicked.connect(self.on_delete_forever)
        select_all_button = make_button("Select all", "soft")
        select_all_button.clicked.connect(self.table.selectAll)
        buttons = QHBoxLayout()
        buttons.addWidget(make_label("Tip: hold Ctrl or Shift to select several.", "muted"))
        buttons.addStretch()
        buttons.addWidget(select_all_button)
        buttons.addWidget(forever_button)
        buttons.addWidget(restore_button)
        card_layout.addWidget(self.table)
        card_layout.addWidget(self.empty_label)
        card_layout.addLayout(buttons)
        layout.addWidget(card, 1)

    def refresh(self, *_):
        rows = self.shell.db.list_archived(self.shell.user_id)
        self.table.setRowCount(len(rows))
        for row, e in enumerate(rows):
            deleted = datetime.strptime(e["deleted_at"], TIME_FORMAT)
            days = archive_days_left(e["deleted_at"])
            self.table.setItem(row, 0, table_item(e["expense_date"], data=e["expense_id"]))
            self.table.setItem(row, 1, table_item(f"{e['emoji']} {e['category']}"))
            self.table.setItem(row, 2, table_item(e["description"]))
            self.table.setItem(row, 3, table_item(peso(e["amount_cents"]), align_right=True))
            self.table.setItem(row, 4, table_item(f"{deleted.strftime('%b')} {deleted.day}, {deleted.year}"))
            self.table.setItem(row, 5, table_item(f"{days} day{'s' if days != 1 else ''} left"))
        self.empty_label.setVisible(not rows)

    def selected_expense_ids(self):
        """The ids of every selected row (it can be one, or many)."""
        rows = sorted({item.row() for item in self.table.selectedItems()})
        return [self.table.item(row, 0).data(Qt.ItemDataRole.UserRole) for row in rows]

    def on_restore(self):
        ids = self.selected_expense_ids()
        if not ids:
            QMessageBox.information(self, "SpendWise", "Please select an expense first.")
            return
        try:
            restored = self.shell.db.restore_expenses(self.shell.user_id, ids)
        except sqlite3.Error as error:
            QMessageBox.critical(self, "SpendWise", f"Could not restore the expenses: {error}")
            return
        self.shell.data_changed()
        if restored:
            self.shell.done("Expenses restored" if restored != 1 else "Expense restored",
                            f"{plural(restored, 'expense')} {'is' if restored == 1 else 'are'} back in your "
                            "expenses list (and in your totals).", "\u267B\uFE0F")
        if restored < len(ids):
            QMessageBox.warning(self, "SpendWise", f"{plural(len(ids) - restored, 'expense')} could not be "
                                "restored because the 30 days are over.")

    def on_delete_forever(self):
        ids = self.selected_expense_ids()
        if not ids:
            QMessageBox.information(self, "SpendWise", "Please select an expense first.")
            return
        answer = QMessageBox.question(self, "Delete forever",
                                      f"Permanently delete {plural(len(ids), 'selected expense')}?\n"
                                      "This cannot be undone.",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            removed = self.shell.db.delete_forever(self.shell.user_id, ids)
        except sqlite3.Error as error:
            QMessageBox.critical(self, "SpendWise", f"Could not delete the expenses: {error}")
            return
        self.shell.data_changed()
        self.shell.done("Deleted forever", f"{plural(removed, 'expense')} permanently removed.",
                        "\U0001F5D1\uFE0F")


# =============================================================================
# 7. LOGIN PAGE, MAIN WINDOW AND main()
# =============================================================================
class AuthPage(QFrame):
    """Log in / Sign up screen."""

    def __init__(self, db, limiter, on_success):
        super().__init__()
        self.setObjectName("page")
        self.db, self.limiter, self.on_success = db, limiter, on_success
        self.mode = "login"

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # --- left: pink welcome panel ---
        hero = QFrame()
        hero.setObjectName("hero")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(60, 40, 60, 40)
        hero_layout.addStretch()
        logo = make_label("\U0001F437", "heroLogo", align=Qt.AlignmentFlag.AlignCenter)
        logo.setFixedSize(92, 92)
        hero_layout.addWidget(logo)
        hero_layout.addWidget(make_label("SpendWise", "wordmark"))
        hero_layout.addWidget(make_label("small steps \u00b7 big savings", "tagline"))
        hero_layout.addSpacing(18)
        for emoji, text in (("\U0001F338", "Track your spending by week or month"),
                            ("\U0001FAD9", "Fill your 50/30/20 jars: needs, wants, savings"),
                            ("\U0001F4A1", "See what's safe to spend every day")):
            perk = QFrame()
            perk.setObjectName("perk")
            perk_layout = QHBoxLayout(perk)
            perk_layout.setContentsMargins(16, 10, 16, 10)
            perk_layout.addWidget(QLabel(emoji))
            perk_layout.addWidget(make_label(text, wrap=True), 1)
            hero_layout.addWidget(perk)
        hero_layout.addStretch()

        # --- right: the form ---
        right = QVBoxLayout()
        right.addStretch()
        card = QFrame()
        card.setObjectName("authCard")
        card.setFixedWidth(400)
        form = QVBoxLayout(card)
        form.setContentsMargins(32, 30, 32, 26)
        form.setSpacing(8)
        self.title = make_label("", "h1")
        self.subtitle = make_label("", "sub")
        self.username_edit = QLineEdit()
        self.username_edit.setMaxLength(20)
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_edit.setMaxLength(128)
        self.confirm_edit = QLineEdit()
        self.confirm_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_edit.setMaxLength(128)
        self.show_password_box = QCheckBox("Show password")          # lets you see what you type
        self.show_password_box.setCursor(Qt.CursorShape.PointingHandCursor)
        self.show_password_box.toggled.connect(self.toggle_password_visibility)
        self.confirm_label = QLabel("Confirm password")
        self.strength_bar = QProgressBar()                     # shows how strong the password is
        self.strength_bar.setRange(0, 100)
        self.strength_bar.setTextVisible(False)
        self.strength_label = make_label("", "muted")
        self.rules_label = QLabel()                            # the live checklist
        self.rules_label.setTextFormat(Qt.TextFormat.RichText)
        self.rules_label.setWordWrap(True)
        self.error_label = make_label("", "error", wrap=True)
        self.submit_button = make_button("", "primary")
        self.switch_label = make_label("", "sub", align=Qt.AlignmentFlag.AlignCenter)
        self.switch_button = make_button("", "link")
        for edit in (self.username_edit, self.password_edit, self.confirm_edit):
            edit.returnPressed.connect(self.submit)
        self.submit_button.clicked.connect(self.submit)
        self.switch_button.clicked.connect(self.toggle_mode)
        self.password_edit.textChanged.connect(self.update_strength)
        self.username_edit.textChanged.connect(self.update_strength)

        form.addWidget(self.title)
        form.addWidget(self.subtitle)
        form.addSpacing(8)
        form.addWidget(QLabel("Username"))
        form.addWidget(self.username_edit)
        form.addWidget(QLabel("Password"))
        form.addWidget(self.password_edit)
        strength_row = QHBoxLayout()
        strength_row.addWidget(self.strength_bar, 1)
        strength_row.addWidget(self.strength_label)
        form.addLayout(strength_row)
        form.addWidget(self.rules_label)
        form.addWidget(self.confirm_label)
        form.addWidget(self.confirm_edit)
        form.addWidget(self.show_password_box)
        form.addWidget(self.error_label)
        form.addSpacing(4)
        form.addWidget(self.submit_button)
        form.addWidget(self.switch_label)
        form.addWidget(self.switch_button)
        right.addWidget(card, 0, Qt.AlignmentFlag.AlignHCenter)
        right.addStretch()

        layout.addWidget(hero, 11)
        layout.addLayout(right, 10)
        self.set_mode("login")

    def set_mode(self, mode):
        self.mode = mode
        login = mode == "login"
        self.title.setText("Welcome back! \U0001F44B" if login else "Create your account \U0001F370")
        self.subtitle.setText("Log in to see your budget." if login
                              else "Username: 3-20 letters, numbers or _ (underscore).")
        for widget in (self.strength_bar, self.strength_label, self.rules_label):
            widget.setVisible(False)                           # they appear only while typing a new password
        self.confirm_label.setVisible(not login)
        self.confirm_edit.setVisible(not login)
        self.submit_button.setText("Log in" if login else "Sign up")
        self.switch_label.setText("New here?" if login else "Already have an account?")
        self.switch_button.setText("Create an account" if login else "Log in")
        self.error_label.setText("")
        self.password_edit.clear()
        self.confirm_edit.clear()
        self.show_password_box.setChecked(False)               # hide the password again
        self.username_edit.setFocus()

    def update_strength(self, *_):
        """While you type a NEW password, show only the requirements you haven't met yet."""
        password = self.password_edit.text()
        show = self.mode == "signup" and bool(password)
        for widget in (self.strength_bar, self.strength_label, self.rules_label):
            widget.setVisible(show)                            # hidden until you start typing
        if not show:
            return
        status = password_rule_status(password, self.username_edit.text().strip())
        met = sum(1 for _text, ok in status if ok)
        missing = [text for text, ok in status if not ok]
        if missing:                                            # list only what is still needed
            lines = ["<span style='color:#8c7b7f;'>Still needed:</span>"]
            lines += [f"<span style='color:#b0566f;'>\u25cb {text}</span>" for text in missing]
        else:
            lines = ["<span style='color:#4d7a2a;'>\u2713 Great! Your password meets every requirement.</span>"]
        self.rules_label.setText("<br>".join(lines))
        if met <= 2:
            word, color = "Weak", COLORS["danger"]
        elif met <= 4:
            word, color = "Fair", "#d99a13"
        elif met == 5:
            word, color = "Good", "#8fb04e"
        else:
            word, color = "Strong \U0001F4AA", COLORS["sage_d"]
        self.strength_bar.setValue(round(met * 100 / len(status)))
        self.strength_bar.setStyleSheet(f"QProgressBar::chunk {{ background: {color}; border-radius: 5px; }}")
        self.strength_label.setText(word)

    def toggle_password_visibility(self, visible):
        """Tick = show the real characters. Untick = show dots again (for both password boxes)."""
        mode = QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password
        self.password_edit.setEchoMode(mode)
        self.confirm_edit.setEchoMode(mode)

    def toggle_mode(self):
        self.set_mode("signup" if self.mode == "login" else "login")

    def submit(self):
        username = self.username_edit.text().strip()
        password = self.password_edit.text()
        if self.mode == "login":
            self.do_login(username, password)
        else:
            self.do_signup(username, password, self.confirm_edit.text())

    def do_login(self, username, password):
        key = username.lower()
        if self.limiter.is_locked(key):
            self.error_label.setText("Too many tries. Please wait a few minutes and try again.")
            return
        user = self.db.get_user_by_username(username)
        correct = check_password(password, user["password_hash"] if user else dummy_hash())
        if user and correct:
            self.limiter.reset(key)
            self.password_edit.clear()
            self.on_success(user, False)
            return
        self.limiter.record_failure(key)
        self.error_label.setText("Incorrect username or password")

    def do_signup(self, username, password, confirm):
        if not USERNAME_RE.match(username):
            self.error_label.setText("Username must be 3 to 20 letters, numbers, or underscores")
        elif not password:
            self.error_label.setText("Please create a password: 8+ characters with an uppercase letter, "
                                     "a lowercase letter, a number, and a special character.")
        elif password_problems(password, username):
            self.error_label.setText("Your password doesn't meet every requirement yet.")
        elif password != confirm:
            self.error_label.setText("Passwords do not match")
        else:
            try:
                user_id = self.db.create_user(username, hash_password(password))
            except ValueError as error:
                self.error_label.setText(str(error))
                return
            except sqlite3.Error as error:
                self.error_label.setText(f"Could not create the account: {error}")
                return
            self.on_success(self.db.get_user_by_username(username), True)


class AppShell(QFrame):
    """What you see after logging in: the sidebar plus the three pages."""

    def __init__(self, db, user, notify, on_logout):
        super().__init__()
        self.setObjectName("page")
        self.db, self.user, self.notify = db, user, notify
        self.user_id = user["user_id"]

        # --- sidebar ---
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(250)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(16, 22, 16, 18)
        side.setSpacing(8)
        brand = QHBoxLayout()
        logo = make_label("\U0001F437", "logo", align=Qt.AlignmentFlag.AlignCenter)
        logo.setFixedSize(46, 46)
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(make_label("SpendWise", "brandName"))
        names.addWidget(make_label("small steps \u00b7 big savings", "brandTag"))
        brand.addWidget(logo)
        brand.addLayout(names)
        side.addLayout(brand)
        side.addSpacing(18)

        self.nav_buttons = []
        for index, text in enumerate(("\U0001F3E0   Dashboard", "\U0001F9FE   Expenses",
                                      "\U0001F4B0   Budget & 50/30/20", "\U0001F5D1\uFE0F   Archive")):
            button = make_button(text, "nav")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, i=index: self.show_page(i))
            side.addWidget(button)
            self.nav_buttons.append(button)
        side.addStretch()

        me = QFrame()
        me.setObjectName("me")
        me_layout = QGridLayout(me)
        avatar = make_label(user["username"][:1].upper(), "avatar", align=Qt.AlignmentFlag.AlignCenter)
        avatar.setFixedSize(40, 40)
        me_layout.addWidget(avatar, 0, 0, 2, 1)
        me_layout.addWidget(make_label(user["username"], "meName"), 0, 1)
        me_layout.addWidget(make_label("Logged in", "meSub"), 1, 1)
        logout = make_button("Log out", "logout")
        logout.clicked.connect(on_logout)
        me_layout.addWidget(logout, 2, 0, 1, 2)
        side.addWidget(me)

        # --- pages ---
        self.pages = QStackedWidget()
        self.dashboard = DashboardPage(self)
        self.expenses = ExpensesPage(self)
        self.budget = BudgetPage(self)
        self.archive = ArchivePage(self)
        for page in (self.dashboard, self.expenses, self.budget, self.archive):
            self.pages.addWidget(page)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(sidebar)
        layout.addWidget(self.pages, 1)
        self.show_page(0)

    def show_page(self, index):
        self.pages.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)
        self.pages.currentWidget().refresh()

    def data_changed(self):
        """Something was added/edited/deleted: redraw the page you're looking at."""
        self.pages.currentWidget().refresh()

    def done(self, title, message, emoji="\u2705"):
        """Tell the user an action is finished: a short note in the status bar plus an 'it worked!' pop-up."""
        self.notify(title)
        show_success(self, title, message, emoji)


class SpendWiseWindow(QMainWindow):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.limiter = LoginLimiter()
        self.setWindowTitle("SpendWise \u2013 small steps, big savings")
        self.resize(1320, 840)
        self.setMinimumSize(1060, 760)
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.show_auth()

    def show_page_widget(self, widget):
        while self.stack.count():                              # throw away the old screen
            old = self.stack.widget(0)
            self.stack.removeWidget(old)
            old.deleteLater()
        self.stack.addWidget(widget)
        self.stack.setCurrentWidget(widget)

    def show_auth(self):
        self.show_page_widget(AuthPage(self.db, self.limiter, self.start_session))

    def start_session(self, user, is_new):
        self.db.purge_expired()                                # remove archive items older than 30 days
        shell = AppShell(self.db, user, lambda text: self.statusBar().showMessage(text, 6000), self.logout)
        self.show_page_widget(shell)
        name = user["username"]
        if is_new:                                             # new account: go set a budget first
            shell.show_page(2)
            self.confirm_later("Account created", f"Welcome to SpendWise, {name}! Your account is ready. "
                               "Next, set your weekly or monthly budget.", "\U0001F389")
        else:
            self.confirm_later("Login successful", f"Welcome back, {name}! You're now logged in.", "\U0001F44B")

    def logout(self):
        self.statusBar().clearMessage()
        self.show_auth()
        self.confirm_later("Logged out", "You've been logged out safely. See you soon!", "\U0001F337")

    def confirm_later(self, title, message, emoji):
        """Show the 'it worked!' pop-up right after the current click has finished."""
        QTimer.singleShot(0, lambda: show_success(self, title, message, emoji))

    def closeEvent(self, event):
        self.db.close()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    try:
        db = Database()
    except sqlite3.Error as error:
        QMessageBox.critical(None, "SpendWise", f"Could not open the database: {error}")
        sys.exit(1)
    db.purge_expired()                                         # clean the Archive (30-day limit)
    window = SpendWiseWindow(db)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
