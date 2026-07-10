import sqlite3
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data.db"

DEFAULT_GROUPS = [
    "기계공학1조",
    "기계공학2조",
    "항공우주공학조",
    "전기전자조",
    "화학반도체조",
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    filename TEXT NOT NULL,
    is_default INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id INTEGER NOT NULL REFERENCES groups(id),
    template_id INTEGER NOT NULL REFERENCES templates(id),
    filename TEXT NOT NULL,
    total_amount INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS request_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id INTEGER NOT NULL REFERENCES requests(id),
    seq INTEGER NOT NULL,
    name TEXT NOT NULL,
    spec TEXT,
    qty INTEGER NOT NULL,
    unit_price INTEGER NOT NULL,
    amount INTEGER NOT NULL,
    link TEXT,
    note TEXT
);
"""


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript(SCHEMA)
    conn.commit()

    now = datetime.now().isoformat(timespec="seconds")

    row = conn.execute("SELECT id FROM templates WHERE is_default = 1").fetchone()
    if row is None:
        conn.execute(
            "INSERT INTO templates (name, filename, is_default, created_at) VALUES (?, ?, 1, ?)",
            ("기본 양식 (물품요청양식)", "default.xlsx", now),
        )

    for name in DEFAULT_GROUPS:
        conn.execute(
            "INSERT OR IGNORE INTO groups (name, created_at) VALUES (?, ?)",
            (name, now),
        )

    conn.commit()
    conn.close()


# ---------- templates ----------

def list_templates():
    conn = get_db()
    rows = conn.execute("SELECT * FROM templates ORDER BY is_default DESC, id ASC").fetchall()
    conn.close()
    return rows


def get_template(template_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM templates WHERE id = ?", (template_id,)).fetchone()
    conn.close()
    return row


def add_template(name, filename):
    now = datetime.now().isoformat(timespec="seconds")
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO templates (name, filename, is_default, created_at) VALUES (?, ?, 0, ?)",
        (name, filename, now),
    )
    conn.commit()
    template_id = cur.lastrowid
    conn.close()
    return template_id


def delete_template(template_id):
    conn = get_db()
    row = conn.execute("SELECT is_default FROM templates WHERE id = ?", (template_id,)).fetchone()
    if row is None:
        conn.close()
        return False, "존재하지 않는 양식입니다."
    if row["is_default"]:
        conn.close()
        return False, "기본 양식은 삭제할 수 없습니다."
    conn.execute("DELETE FROM templates WHERE id = ?", (template_id,))
    conn.commit()
    conn.close()
    return True, None


# ---------- groups ----------

def list_groups():
    conn = get_db()
    rows = conn.execute("SELECT * FROM groups ORDER BY name ASC").fetchall()
    conn.close()
    return rows


def get_or_create_group(name):
    name = name.strip()
    now = datetime.now().isoformat(timespec="seconds")
    conn = get_db()
    row = conn.execute("SELECT * FROM groups WHERE name = ?", (name,)).fetchone()
    if row is not None:
        conn.close()
        return row["id"]
    cur = conn.execute(
        "INSERT INTO groups (name, created_at) VALUES (?, ?)", (name, now)
    )
    conn.commit()
    group_id = cur.lastrowid
    conn.close()
    return group_id


def get_group(group_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM groups WHERE id = ?", (group_id,)).fetchone()
    conn.close()
    return row


# ---------- requests ----------

def create_request(group_id, template_id, filename, total_amount, items):
    now = datetime.now().isoformat(timespec="seconds")
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO requests (group_id, template_id, filename, total_amount, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (group_id, template_id, filename, total_amount, now),
    )
    request_id = cur.lastrowid
    for idx, item in enumerate(items, start=1):
        conn.execute(
            "INSERT INTO request_items "
            "(request_id, seq, name, spec, qty, unit_price, amount, link, note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                request_id,
                idx,
                item["name"],
                item.get("spec", ""),
                item["qty"],
                item["unit_price"],
                item["qty"] * item["unit_price"],
                item.get("link", ""),
                item.get("note", ""),
            ),
        )
    conn.commit()
    conn.close()
    return request_id


def list_requests_by_group(group_id):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM requests WHERE group_id = ? ORDER BY created_at DESC", (group_id,)
    ).fetchall()
    conn.close()
    return rows


def get_request(request_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM requests WHERE id = ?", (request_id,)).fetchone()
    conn.close()
    return row


def get_request_items(request_id):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM request_items WHERE request_id = ? ORDER BY seq ASC", (request_id,)
    ).fetchall()
    conn.close()
    return rows
