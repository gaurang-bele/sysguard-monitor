import json
import sqlite3
from pathlib import Path


def _connect(path):
    database_path = Path(path).expanduser()
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize(path):
    with _connect(path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS monitoring_records (
                id INTEGER PRIMARY KEY,
                timestamp REAL NOT NULL,
                hostname TEXT NOT NULL,
                operating_system TEXT NOT NULL,
                uptime_seconds INTEGER NOT NULL,
                cpu_percent REAL NOT NULL,
                memory_percent REAL NOT NULL,
                memory_total INTEGER NOT NULL,
                memory_available INTEGER NOT NULL,
                disk_percent REAL NOT NULL,
                disk_total INTEGER NOT NULL,
                disk_free INTEGER NOT NULL,
                warnings TEXT NOT NULL,
                processes TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS backup_history (
                id INTEGER PRIMARY KEY,
                timestamp REAL NOT NULL,
                status TEXT NOT NULL,
                archive_path TEXT,
                message TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS report_history (
                id INTEGER PRIMARY KEY,
                timestamp REAL NOT NULL,
                format TEXT NOT NULL,
                report_path TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS detected_issues (
                id INTEGER PRIMARY KEY,
                timestamp TEXT NOT NULL,
                category TEXT NOT NULL,
                message TEXT NOT NULL,
                monitoring_record_id INTEGER NOT NULL
                    REFERENCES monitoring_records(id)
            );
            """
        )


def save_monitoring_record(path, metrics, warnings):
    initialize(path)
    with _connect(path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO monitoring_records (
                timestamp, hostname, operating_system, uptime_seconds,
                cpu_percent, memory_percent, memory_total, memory_available,
                disk_percent, disk_total, disk_free, warnings, processes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                metrics["timestamp"],
                metrics["hostname"],
                metrics["operating_system"],
                metrics["uptime_seconds"],
                metrics["cpu_percent"],
                metrics["memory_percent"],
                metrics["memory_total"],
                metrics["memory_available"],
                metrics["disk_percent"],
                metrics["disk_total"],
                metrics["disk_free"],
                json.dumps(warnings),
                json.dumps(metrics["processes"]),
            ),
        )
        record_id = cursor.lastrowid
        connection.executemany(
            """
            INSERT INTO detected_issues (timestamp, category, message, monitoring_record_id)
            VALUES (?, ?, ?, ?)
            """,
            [
                (warning["timestamp"], warning["category"], warning["message"], record_id)
                for warning in warnings
            ],
        )
        row = connection.execute(
            "SELECT * FROM monitoring_records WHERE id = ?", (record_id,)
        ).fetchone()
        return dict(row)


def record_backup(path, status, archive_path, message, timestamp):
    initialize(path)
    with _connect(path) as connection:
        connection.execute(
            """
            INSERT INTO backup_history (timestamp, status, archive_path, message)
            VALUES (?, ?, ?, ?)
            """,
            (timestamp, status, str(archive_path) if archive_path else None, message),
        )


def latest_record(path):
    initialize(path)
    with _connect(path) as connection:
        row = connection.execute(
            "SELECT * FROM monitoring_records ORDER BY timestamp DESC, id DESC LIMIT 1"
        ).fetchone()
        return dict(row) if row else None


def recent_backups(path, limit=5):
    initialize(path)
    with _connect(path) as connection:
        rows = connection.execute(
            "SELECT * FROM backup_history ORDER BY timestamp DESC, id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def monitoring_records(path, limit=100):
    initialize(path)
    with _connect(path) as connection:
        rows = connection.execute(
            "SELECT * FROM monitoring_records ORDER BY timestamp DESC, id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def record_report(path, report_path, format_name, timestamp):
    initialize(path)
    with _connect(path) as connection:
        connection.execute(
            "INSERT INTO report_history (timestamp, format, report_path) VALUES (?, ?, ?)",
            (timestamp, format_name, str(report_path)),
        )


def latest_report(path):
    initialize(path)
    with _connect(path) as connection:
        row = connection.execute(
            "SELECT * FROM report_history ORDER BY timestamp DESC, id DESC LIMIT 1"
        ).fetchone()
        return dict(row) if row else None
