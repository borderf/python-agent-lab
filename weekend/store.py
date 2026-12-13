"""SQLite storage. Each operation owns and closes its connection."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path

CATALOG = Path(__file__).with_name("catalog.json")


def connect(path):
    db = sqlite3.connect(path, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def prepare(path):
    seed = json.loads(CATALOG.read_text(encoding="utf-8"))
    with closing(connect(path)) as db, db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                day TEXT NOT NULL,
                place TEXT NOT NULL,
                minutes INTEGER NOT NULL CHECK(minutes > 0),
                price INTEGER NOT NULL CHECK(price >= 0),
                indoors INTEGER NOT NULL CHECK(indoors IN (0, 1)),
                capacity INTEGER NOT NULL CHECK(capacity > 0)
            );
            CREATE TABLE IF NOT EXISTS bookings (
                event_id TEXT NOT NULL REFERENCES events(id),
                visitor TEXT NOT NULL,
                PRIMARY KEY(event_id, visitor)
            );
        """)
        db.executemany("""
            INSERT INTO events(id, title, day, place, minutes, price, indoors, capacity)
            VALUES (:id, :title, :day, :place, :minutes, :price, :indoors, :capacity)
            ON CONFLICT(id) DO NOTHING
        """, seed)


def events(path, visitor):
    with closing(connect(path)) as db:
        result = db.execute("""
            SELECT e.*, e.capacity - COUNT(b.visitor) AS seats,
                   COALESCE(MAX(b.visitor = ?), 0) AS mine
            FROM events AS e LEFT JOIN bookings AS b ON b.event_id = e.id
            GROUP BY e.id ORDER BY e.id
        """, (visitor,))
        return [dict(row) | {"indoors": bool(row["indoors"]), "mine": bool(row["mine"])}
                for row in result]


def reserve(path, event_id, visitor, *, cancel=False):
    with closing(connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        event = db.execute("SELECT capacity FROM events WHERE id = ?", (event_id,)).fetchone()
        if event is None:
            return "missing"
        pair = (event_id, visitor)
        condition = "WHERE event_id = ? AND visitor = ?"
        if cancel:
            db.execute("DELETE FROM bookings " + condition, pair)
            return "cancelled"
        if db.execute("SELECT 1 FROM bookings " + condition, pair).fetchone():
            return "reserved"
        count = db.execute("SELECT COUNT(*) FROM bookings WHERE event_id = ?",
                           (event_id,)).fetchone()[0]
        if count >= event["capacity"]:
            return "full"
        db.execute("INSERT INTO bookings(event_id, visitor) VALUES (?, ?)", pair)
        return "reserved"
