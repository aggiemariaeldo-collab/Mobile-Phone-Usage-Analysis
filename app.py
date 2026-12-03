"""
Mobile App Usage Analysis System - Streamlit CRUD app (Lab Exercise 10)

Run with:  streamlit run app.py
"""
import os
from decimal import Decimal

import pandas as pd
import streamlit as st

import db

st.set_page_config(page_title="Mobile Usage Analysis", page_icon="📱", layout="wide")

TABLE = "mobile_usage"
PK = "user_id"

# Fixed field configuration (column names are never taken from user input)
FIELDS = [
    {"col": "user_id", "label": "User ID", "kind": "int", "min": 1, "max": 999999, "default": 101,
     "immutable": True},
    {"col": "device_model", "label": "Device Model", "kind": "text", "max": 100},
    {"col": "app_usage", "label": "App Usage", "kind": "int", "min": 0, "max": 100000, "default": 100},
    {"col": "screen_time", "label": "Screen Time (hours/day)", "kind": "float",
     "min": 0.0, "max": 24.0, "default": 4.0},
    {"col": "behavior_class", "label": "Behavior Class (1-5)", "kind": "choice", "choices": [1, 2, 3, 4, 5]},
]

VIEW_SQL = ("SELECT user_id AS User_ID, device_model AS Device_Model, app_usage AS App_Usage, "
            "screen_time AS Screen_Time, behavior_class AS Behavior_Class FROM mobile_usage")
FILTERS = {"User ID": "user_id", "Device Model": "device_model", "App Usage": "app_usage",
           "Screen Time": "screen_time", "Behavior Class": "behavior_class"}


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def num(v):
    """MySQL returns DECIMAL as Decimal - convert for display/charts."""
    return float(v) if isinstance(v, Decimal) else v


def friendly_error(exc):
    text = str(exc)
    low = text.lower()
    if "unique" in low or "duplicate" in low or "primary" in low:
        return f"Duplicate entry: a user with this User ID already exists. ({text})"
    if "check" in low and "constraint" in low:
        return f"A value violates a database CHECK constraint. ({text})"
    return f"Database error: {text}"


def render_field(field, key, current=None, disabled=False):
    kind, label = field["kind"], field["label"]
    if kind == "text":
        return st.text_input(label, value="" if current is None else str(current), key=key,
                             max_chars=field.get("max", 100), disabled=disabled,
                             placeholder=f"Enter {label.lower()}")
    if kind == "int":
        value = int(current) if current is not None else field["default"]
        return st.number_input(label, min_value=field["min"], max_value=field["max"],
                               value=value, step=1, key=key, disabled=disabled)
    if kind == "float":
        value = float(current) if current is not None else field["default"]
        return st.number_input(label, min_value=field["min"], max_value=field["max"],
                               value=value, step=0.5, format="%.1f", key=key, disabled=disabled)
    if kind == "choice":
        choices = field["choices"]
        idx = choices.index(current) if current in choices else 0
        return st.selectbox(label, choices, index=idx, key=key, disabled=disabled)
    return None


def clean_and_validate(fields, raw):
    clean, errors = {}, []
    for f in fields:
        value, kind = raw.get(f["col"]), f["kind"]
        if value is None:
            errors.append(f"{f['label']} is required.")
            continue
        if kind == "text":
            value = value.strip()
            if not value:
                errors.append(f"{f['label']} is required.")
                continue
        elif kind == "int" or kind == "choice":
            value = int(value)
        elif kind == "float":
            value = round(float(value), 1)
        clean[f["col"]] = value
    return clean, errors


def record_choices(db_type, cfg):
    _, rows = db.fetch_view(db_type, cfg, VIEW_SQL, PK)
    ids = [r[0] for r in rows]
    labels = {r[0]: " | ".join(str(num(v)) for v in r) for r in rows}
    return ids, labels


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
def page_create(db_type, cfg):
    st.subheader("➕ Add New Usage Record")
    _, rows = db.run_query(db_type, cfg, "SELECT COALESCE(MAX(user_id), 100) + 1 FROM mobile_usage")
    next_id = int(rows[0][0])
    with st.form("create_form"):
        raw = {f["col"]: render_field(f, f"c_{f['col']}", current=next_id if f["col"] == PK else None)
               for f in FIELDS}
        submitted = st.form_submit_button("Insert Record", type="primary")
    if submitted:
        clean, errors = clean_and_validate(FIELDS, raw)
        if errors:
            for e in errors:
                st.error(e)
            return
        try:
            db.insert_record(db_type, cfg, TABLE, clean)
            st.success(f"Record for User ID {clean[PK]} added successfully.")
        except Exception as exc:
            st.error(friendly_error(exc))


def page_read(db_type, cfg):
    st.subheader("📖 View Usage Records")
    c1, c2, c3 = st.columns([2, 3, 2])
    column = c1.selectbox("Search in", ["All columns"] + list(FILTERS), key="r_col")
    keyword = c2.text_input("Search keyword", placeholder="Leave empty to show all records",
                            key="r_kw").strip()
    match = c3.radio("Match type", ["Contains", "Exact"], horizontal=True, key="r_mt")

    exprs = list(FILTERS.values()) if column == "All columns" else [FILTERS[column]]
    try:
        cols, rows = db.fetch_view(db_type, cfg, VIEW_SQL, PK, exprs, keyword, exact=(match == "Exact"))
    except Exception as exc:
        st.error(friendly_error(exc))
        return
    if not rows:
        st.info("No records found." if not keyword else f"No records found matching '{keyword}'.")
        return
    st.caption(f"{len(rows)} record(s) found")
    df = pd.DataFrame([[num(v) for v in r] for r in rows], columns=cols)
    st.dataframe(df, use_container_width=True, hide_index=True)


def page_update(db_type, cfg):
    st.subheader("✏️ Update Usage Record")
    ids, labels = record_choices(db_type, cfg)
    if not ids:
        st.info("No records available to update.")
        return
    sel = st.selectbox("Select User ID", ids, format_func=lambda i: labels[i], key="u_sel")
    record = db.get_record(db_type, cfg, TABLE, PK, [f["col"] for f in FIELDS], sel)
    if record is None:
        st.error("Record no longer exists.")
        return

    with st.form(f"update_form_{sel}"):
        raw = {f["col"]: render_field(f, f"u_{f['col']}_{sel}", current=record[f["col"]],
                                      disabled=f.get("immutable", False))
               for f in FIELDS}
        submitted = st.form_submit_button("Update Record", type="primary")
    if submitted:
        editable = [f for f in FIELDS if not f.get("immutable")]
        clean, errors = clean_and_validate(editable, raw)
        if errors:
            for e in errors:
                st.error(e)
            return
        try:
            changed = db.update_record(db_type, cfg, TABLE, PK, sel, clean)
            st.success(f"User ID {sel} updated successfully.") if changed else st.info("No changes were made.")
        except Exception as exc:
            st.error(friendly_error(exc))


def page_delete(db_type, cfg):
    st.subheader("🗑️ Delete Usage Record")
    ids, labels = record_choices(db_type, cfg)
    if not ids:
        st.info("No records available to delete.")
        return
    sel = st.selectbox("Select User ID", ids, format_func=lambda i: labels[i], key="d_sel")
    st.warning(f"You are about to delete: **{labels[sel]}**")
    confirm = st.checkbox("Yes, I am sure I want to delete this record.", key=f"d_ok_{sel}")
    if st.button("Delete Record", type="primary", disabled=not confirm):
        try:
            if db.delete_record(db_type, cfg, TABLE, PK, sel):
                st.session_state["flash"] = ("success", f"User ID {sel} deleted successfully.")
                st.rerun()
            else:
                st.error("Nothing was deleted - the record may already be gone.")
        except Exception as exc:
            st.error(friendly_error(exc))


def page_analysis(db_type, cfg):
    st.subheader("📊 Usage Analysis")
    try:
        _, rows = db.run_query(
            db_type, cfg,
            "SELECT COUNT(*), AVG(app_usage), AVG(screen_time), MAX(app_usage), MAX(screen_time) "
            "FROM mobile_usage")
        n, avg_app, avg_scr, max_app, max_scr = [num(v) for v in rows[0]]
        if not n:
            st.info("No records to analyse yet.")
            return

        m = st.columns(5)
        m[0].metric("Users", int(n))
        m[1].metric("Avg App Usage", f"{avg_app:.1f}")
        m[2].metric("Avg Screen Time", f"{avg_scr:.2f} h")
        m[3].metric("Max App Usage", int(max_app))
        m[4].metric("Max Screen Time", f"{max_scr:.1f} h")

        _, grp = db.run_query(
            db_type, cfg,
            "SELECT behavior_class, COUNT(*), AVG(app_usage), AVG(screen_time) "
            "FROM mobile_usage GROUP BY behavior_class ORDER BY behavior_class")
        gdf = pd.DataFrame([[int(r[0]), int(r[1]), float(r[2]), float(r[3])] for r in grp],
                           columns=["Behavior Class", "Users", "Avg App Usage", "Avg Screen Time"])
        st.markdown("**Summary by behavior class**")
        st.dataframe(gdf, use_container_width=True, hide_index=True)

        _, dev = db.run_query(
            db_type, cfg,
            "SELECT device_model, app_usage, screen_time FROM mobile_usage ORDER BY app_usage DESC")
        ddf = pd.DataFrame([[r[0], num(r[1]), num(r[2])] for r in dev],
                           columns=["Device", "App Usage", "Screen Time"]).set_index("Device")
        c1, c2 = st.columns(2)
        c1.markdown("**App usage by device**")
        c1.bar_chart(ddf[["App Usage"]])
        c2.markdown("**Screen time by device (hours)**")
        c2.bar_chart(ddf[["Screen Time"]])
    except Exception as exc:
        st.error(friendly_error(exc))


PAGES = {"Create": page_create, "Read": page_read, "Update": page_update,
         "Delete": page_delete, "Analysis": page_analysis}


# --------------------------------------------------------------------------
# Main layout
# --------------------------------------------------------------------------
def main():
    st.sidebar.header("⚙️ Settings")
    db_type = st.sidebar.radio("Select Database", ["SQLite", "MySQL"])
    cfg = None
    if db_type == "MySQL":
        with st.sidebar.expander("MySQL connection", expanded=True):
            host = st.text_input("Host", os.getenv("MYSQL_HOST", "127.0.0.1"))
            port = st.number_input("Port", value=int(os.getenv("MYSQL_PORT", "3306")), step=1)
            user = st.text_input("User", os.getenv("MYSQL_USER", "root"))
            password = st.text_input("Password", os.getenv("MYSQL_PASSWORD", ""), type="password")
            database = st.text_input("Database", os.getenv("MYSQL_DATABASE", "mobile_usage_db"))
        cfg = {"host": host, "port": int(port), "user": user, "password": password, "database": database}

    st.title("📱 Mobile App Usage Analysis System")
    st.caption("Streamlit + Python DB-API  |  Create · Read · Update · Delete + Analysis")

    ok, message = db.test_connection(db_type, cfg)
    h1, h2, h3 = st.columns([2, 2, 1])
    h1.metric("Database", db_type)
    h2.metric("Operations", "CRUD")
    (h3.success if ok else h3.error)("Connected" if ok else "Disconnected")
    if not ok:
        st.error(message)
        st.stop()

    st.divider()

    if "flash" in st.session_state:
        kind, msg = st.session_state.pop("flash")
        getattr(st, kind)(msg)

    page = st.radio("Navigation", list(PAGES), horizontal=True)
    PAGES[page](db_type, cfg)


main()
