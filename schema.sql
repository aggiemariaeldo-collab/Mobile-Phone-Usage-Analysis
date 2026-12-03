-- SQLite schema (database file: mobile_usage.db)
CREATE TABLE IF NOT EXISTS mobile_usage (
    user_id        INTEGER PRIMARY KEY,
    device_model   TEXT    NOT NULL,
    app_usage      INTEGER NOT NULL CHECK (app_usage >= 0),
    screen_time    REAL    NOT NULL CHECK (screen_time >= 0 AND screen_time <= 24),
    behavior_class INTEGER NOT NULL CHECK (behavior_class BETWEEN 1 AND 5)
);
