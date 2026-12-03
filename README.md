# 📱 Mobile App Usage Analysis System – Streamlit CRUD (Lab 10)

Streamlit web app + Python DB-API (sqlite3 / mysql-connector) for managing mobile usage
records, with CRUD pages and an Analysis page. Choose SQLite or MySQL from the sidebar.

Table `mobile_usage`: `user_id` (PK), `device_model`, `app_usage`, `screen_time`, `behavior_class` (1-5).

## Setup
```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python init_db.py                # SQLite  -> mobile_usage.db (5 rows)
python init_mysql.py             # MySQL   -> mobile_usage_db (4 rows, asks for password)
streamlit run app.py             # http://localhost:8501
```
MySQL credentials can be typed in the sidebar (defaults: host 127.0.0.1, user root,
database mobile_usage_db) or set with env vars `MYSQL_HOST, MYSQL_PORT, MYSQL_USER,
MYSQL_PASSWORD, MYSQL_DATABASE` (`export MYSQL_PASSWORD='...'` on Mac/Linux).

## Files
| File | Purpose |
|---|---|
| app.py | Streamlit UI: Create / Read / Update / Delete / Analysis |
| db.py | DB-API layer: connections, cursors, parameterized CRUD, commit/rollback |
| schema.sql, seed.sql, init_db.py, mobile_usage.db | SQLite schema, data and builder |
| mysql_schema.sql, init_mysql.py | MySQL schema and builder |

## Technical notes
- All SQL is parameterized (`?` for SQLite, `%s` for MySQL).
- Each operation: connect -> cursor -> execute -> `commit()` / `rollback()` on error -> close.
- `user_id` is the primary key; duplicates are rejected and shown as a friendly error.
