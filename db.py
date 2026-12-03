"""
db.py - Database layer built on Python DB-API (sqlite3 + mysql.connector).

Every function opens its own connection + cursor, uses parameterized queries,
commits on success, rolls back on failure, and always closes cursor/connection.

SQL in this project is written with the DB-API "qmark" style (?) and is
converted to "%s" for MySQL in _prepare(). User input is NEVER concatenated
into SQL - it always travels through the `params` tuple.
"""
import os
import sqlite3

try:
    import mysql.connector as mysql_connector
except ImportError:  # MySQL is optional until the user selects it
    mysql_connector = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SQLITE_PATH = os.getenv("SQLITE_PATH", os.path.join(BASE_DIR, "mobile_usage.db"))


# --------------------------------------------------------------------------
# Connection / cursor management
# --------------------------------------------------------------------------
def get_connection(db_type, mysql_cfg=None):
    """Return a new DB-API connection for 'SQLite' or 'MySQL'."""
    if db_type == "SQLite":
        if not os.path.exists(SQLITE_PATH):
            raise FileNotFoundError(
                f"SQLite file not found at {SQLITE_PATH}. Run `python init_db.py` first."
            )
        conn = sqlite3.connect(SQLITE_PATH)
        conn.execute("PRAGMA foreign_keys = ON")  # enforce FKs in SQLite
        return conn

    if mysql_connector is None:
        raise RuntimeError("mysql-connector-python is not installed (pip install mysql-connector-python).")
    return mysql_connector.connect(connection_timeout=5, **(mysql_cfg or {}))


def _prepare(db_type, sql):
    """sqlite3 uses '?', mysql.connector uses '%s'."""
    return sql if db_type == "SQLite" else sql.replace("?", "%s")


def _close(cursor, conn):
    try:
        if cursor is not None:
            cursor.close()
    finally:
        if conn is not None:
            conn.close()


def run_query(db_type, cfg, sql, params=()):
    """Execute a SELECT. Returns (column_names, rows)."""
    conn = cursor = None
    try:
        conn = get_connection(db_type, cfg)
        cursor = conn.cursor()
        cursor.execute(_prepare(db_type, sql), tuple(params))
        columns = [d[0] for d in cursor.description]
        return columns, cursor.fetchall()
    finally:
        _close(cursor, conn)


def run_write(db_type, cfg, sql, params=()):
    """Execute INSERT/UPDATE/DELETE inside a transaction. Returns (lastrowid, rowcount)."""
    conn = cursor = None
    try:
        conn = get_connection(db_type, cfg)
        cursor = conn.cursor()
        cursor.execute(_prepare(db_type, sql), tuple(params))
        conn.commit()
        return cursor.lastrowid, cursor.rowcount
    except Exception:
        if conn is not None:
            conn.rollback()
        raise
    finally:
        _close(cursor, conn)


def test_connection(db_type, cfg, probe_table="mobile_usage"):
    """Return (ok, message). Also checks that the schema has been created."""
    try:
        run_query(db_type, cfg, f"SELECT COUNT(*) FROM {probe_table}")
        return True, "Connected"
    except Exception as exc:
        return False, f"Connection failed: {exc}"


# --------------------------------------------------------------------------
# CRUD functions (table/column names come from the app's fixed config,
# values always come in as bound parameters)
# --------------------------------------------------------------------------
def insert_record(db_type, cfg, table, data):
    cols = list(data.keys())
    placeholders = ", ".join("?" for _ in cols)
    sql = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({placeholders})"
    last_id, _ = run_write(db_type, cfg, sql, [data[c] for c in cols])
    return last_id


def fetch_view(db_type, cfg, view_sql, order_by, search_exprs=None, keyword=None, exact=False):
    """
    Read records using a base SELECT. If a keyword is supplied, add a
    parameterized WHERE clause that matches any of `search_exprs`.
    """
    sql, params = view_sql, []
    if keyword and search_exprs:
        op = "=" if exact else "LIKE"
        value = keyword if exact else f"%{keyword}%"
        sql += " WHERE " + " OR ".join(f"CAST({e} AS CHAR) {op} ?" for e in search_exprs)
        params = [value] * len(search_exprs)
    sql += f" ORDER BY {order_by}"
    return run_query(db_type, cfg, sql, params)


def get_record(db_type, cfg, table, pk, columns, record_id):
    sql = f"SELECT {', '.join(columns)} FROM {table} WHERE {pk} = ?"
    cols, rows = run_query(db_type, cfg, sql, [record_id])
    return dict(zip(cols, rows[0])) if rows else None


def update_record(db_type, cfg, table, pk, record_id, data):
    sets = ", ".join(f"{c} = ?" for c in data)
    sql = f"UPDATE {table} SET {sets} WHERE {pk} = ?"
    _, rowcount = run_write(db_type, cfg, sql, list(data.values()) + [record_id])
    return rowcount


def delete_record(db_type, cfg, table, pk, record_id):
    _, rowcount = run_write(db_type, cfg, f"DELETE FROM {table} WHERE {pk} = ?", [record_id])
    return rowcount


def fetch_options(db_type, cfg, options_sql):
    """For dropdowns: first column = id, remaining columns joined into a label."""
    _, rows = run_query(db_type, cfg, options_sql)
    return [(r[0], " - ".join(str(x) for x in r[1:])) for r in rows]


def count_rows(db_type, cfg, table):
    _, rows = run_query(db_type, cfg, f"SELECT COUNT(*) FROM {table}")
    return rows[0][0]
