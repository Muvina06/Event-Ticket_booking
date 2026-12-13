import os, sqlite3
from pathlib import Path
DB = os.getenv("DATABASE_PATH", str(Path(__file__).resolve().parents[1] / "booking.db"))

def conn():
    c=sqlite3.connect(DB, check_same_thread=False)
    c.row_factory=sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def init():
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL COLLATE NOCASE, password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user');
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL COLLATE NOCASE, name TEXT NOT NULL, venue TEXT NOT NULL, category TEXT NOT NULL, starts_at TEXT NOT NULL, price REAL NOT NULL CHECK(price>=0), seats INTEGER NOT NULL CHECK(seats>=0));
        CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), event_id INTEGER NOT NULL REFERENCES events(id), tickets INTEGER NOT NULL CHECK(tickets>=1), total REAL NOT NULL, booked_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'confirmed');
        """)
