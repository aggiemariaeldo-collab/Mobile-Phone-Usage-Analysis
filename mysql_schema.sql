-- MySQL schema (database: mobile_usage_db, table: mobile_usage)
CREATE DATABASE IF NOT EXISTS mobile_usage_db;
USE mobile_usage_db;

CREATE TABLE IF NOT EXISTS mobile_usage (
    user_id        INT PRIMARY KEY,
    device_model   VARCHAR(100) NOT NULL,
    app_usage      INT NOT NULL,
    screen_time    DECIMAL(4,1) NOT NULL,
    behavior_class INT NOT NULL,
    CONSTRAINT chk_app_usage  CHECK (app_usage >= 0),
    CONSTRAINT chk_screen     CHECK (screen_time >= 0 AND screen_time <= 24),
    CONSTRAINT chk_behavior   CHECK (behavior_class BETWEEN 1 AND 5)
);
