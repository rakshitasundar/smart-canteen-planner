"""SQLite storage: users, saved plans, closures and spot counts."""
import hashlib
import hmac
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import pandas as pd

DB_PATH = Path(os.environ.get("CANTEEN_DB",
                              Path(__file__).resolve().parent.parent / "data" / "app.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY, salt BLOB, hash BLOB, role TEXT);
CREATE TABLE IF NOT EXISTS plans(id INTEGER PRIMARY KEY, saved_at TEXT, saved_by TEXT,
  service_date TEXT, item_id TEXT, item_name TEXT, event TEXT, day_type TEXT, weather TEXT,
  forecast INTEGER, recommended INTEGER, final_qty INTEGER, reason TEXT);
CREATE TABLE IF NOT EXISTS closures(service_date TEXT PRIMARY KEY, reason TEXT, added_by TEXT);
CREATE TABLE IF NOT EXISTS spot_counts(id INTEGER PRIMARY KEY, service_date TEXT, item_id TEXT,
  units_prepared INTEGER, units_sold INTEGER, leftover_units INTEGER, sold_out_time TEXT,
  observer TEXT, surprising INTEGER, notes TEXT);
"""


@contextmanager
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    try:
        con.executescript(SCHEMA)
        yield con
        con.commit()
    finally:
        con.close()


def query(sql, params=()) -> pd.DataFrame:
    with connect() as con:
        return pd.read_sql_query(sql, con, params=params)


def execute(sql, params=()):
    with connect() as con:
        con.execute(sql, params)


def _hash(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)


def user_count() -> int:
    return int(query("SELECT COUNT(*) AS n FROM users")["n"][0])


def create_user(username: str, password: str) -> str:
    """First account becomes manager, later ones are viewers."""
    username = username.strip().lower()
    if len(username) < 3:
        raise ValueError("Username needs at least 3 characters.")
    if len(password) < 8:
        raise ValueError("Password needs at least 8 characters.")
    role = "manager" if user_count() == 0 else "viewer"
    salt = os.urandom(16)
    try:
        execute("INSERT INTO users VALUES (?,?,?,?)", (username, salt, _hash(password, salt), role))
    except sqlite3.IntegrityError:
        raise ValueError("That username is already taken.")
    return role


def verify_user(username: str, password: str):
    """Return the role if the password is right, else None."""
    with connect() as con:
        row = con.execute("SELECT salt, hash, role FROM users WHERE username=?",
                          (username.strip().lower(),)).fetchone()
    if row and hmac.compare_digest(_hash(password, row[0]), row[1]):
        return row[2]
    return None


def save_plan(rows: list, user: str):
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with connect() as con:
        con.executemany(
            "INSERT INTO plans(saved_at,saved_by,service_date,item_id,item_name,event,day_type,"
            "weather,forecast,recommended,final_qty,reason) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            [(stamp, user, *r) for r in rows])


def overrides() -> dict:
    """Latest manager quantity (different from the advice) per date and item."""
    df = query("SELECT service_date,item_id,final_qty,recommended FROM plans ORDER BY id")
    latest = {(r.service_date, r.item_id): (r.final_qty, r.recommended) for r in df.itertuples()}
    return {k: f for k, (f, rec) in latest.items() if f != rec}


def closed_dates() -> list:
    return query("SELECT service_date FROM closures ORDER BY 1")["service_date"].tolist()
