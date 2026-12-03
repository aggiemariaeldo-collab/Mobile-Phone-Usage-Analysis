"""
init_mysql.py - creates MySQL database `mobile_usage_db` + table `mobile_usage`
and inserts the 4 rows shown in the Lab 9 MySQL screenshot (only if the table is empty).

Usage:  python init_mysql.py
Optional env vars: MYSQL_HOST [127.0.0.1] MYSQL_PORT [3306] MYSQL_USER [root] MYSQL_PASSWORD
If MYSQL_PASSWORD is not set you will be prompted for it.
"""
import os
from getpass import getpass

import mysql.connector

cfg = {
    "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD") or getpass("MySQL password: "),
}

conn = cursor = None
try:
    conn = mysql.connector.connect(**cfg)
    cursor = conn.cursor()
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mysql_schema.sql")) as f:
        for stmt in [s.strip() for s in f.read().split(";") if s.strip()]:
            cursor.execute(stmt)
    cursor.execute("USE mobile_usage_db")
    cursor.execute("SELECT COUNT(*) FROM mobile_usage")
    if cursor.fetchone()[0] == 0:
        cursor.executemany(
            "INSERT INTO mobile_usage (user_id, device_model, app_usage, screen_time, behavior_class) "
            "VALUES (%s, %s, %s, %s, %s)",
            [(102, "iPhone 14", 180, 7, 4),
             (103, "Xiaomi Redmi Note", 90, 4, 1),
             (104, "Google Pixel 7", 150, 6.5, 3),
             (105, "OnePlus 11", 200, 8, 5)],
        )
    conn.commit()
    print("MySQL database 'mobile_usage_db' is ready.")
except Exception as exc:
    if conn is not None:
        conn.rollback()
    print("Error:", exc)
finally:
    if cursor is not None:
        cursor.close()
    if conn is not None:
        conn.close()
