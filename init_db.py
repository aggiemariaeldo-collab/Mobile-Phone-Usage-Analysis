"""init_db.py - builds mobile_usage.db (SQLite) from schema.sql + seed.sql. Run: python init_db.py"""
import os
import sqlite3

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "mobile_usage.db")

if os.path.exists(DB_PATH):
    os.remove(DB_PATH)  # start fresh

conn = None
try:
    conn = sqlite3.connect(DB_PATH)
    for name in ("schema.sql", "seed.sql"):
        with open(os.path.join(BASE, name), encoding="utf-8") as f:
            conn.executescript(f.read())
    conn.commit()
    print("mobile_usage.db created successfully.")
except Exception as exc:
    if conn is not None:
        conn.rollback()
    print("Error:", exc)
finally:
    if conn is not None:
        conn.close()
