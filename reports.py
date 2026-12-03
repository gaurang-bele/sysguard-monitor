import csv
import html
import json
import time
from pathlib import Path

from database import monitoring_records, recent_backups, record_report


def _report_rows(database_path, limit=100):
    records = monitoring_records(database_path, limit)
    backups = recent_backups(database_path, 1)
    latest_backup = backups[0] if backups else None
    rows = []
    for record in reversed(records):
        rows.append(
            {
                "timestamp": record["timestamp"],
                "hostname": record["hostname"],
                "operating_system": record["operating_system"],
                "cpu_percent": record["cpu_percent"],
                "memory_percent": record["memory_percent"],
                "disk_percent": record["disk_percent"],
                "warnings": "; ".join(
                    warning["message"] for warning in json.loads(record["warnings"])
                ),
                "backup_status": latest_backup["status"] if latest_backup else "none",
                "backup_archive": latest_backup["archive_path"] if latest_backup else "",
            }
        )
    return rows


def generate_report(database_path, output_path, format_name="csv"):
    output = Path(output_path).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = _report_rows(database_path)
    columns = [
        "timestamp",
        "hostname",
        "operating_system",
        "cpu_percent",
        "memory_percent",
        "disk_percent",
        "warnings",
        "backup_status",
        "backup_archive",
    ]
    if format_name == "csv":
        with output.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
    elif format_name == "html":
        header = "".join(f"<th>{html.escape(column.replace('_', ' ').title())}</th>" for column in columns)
        body = "".join(
            "<tr>" + "".join(f"<td>{html.escape(str(row[column]))}</td>" for column in columns) + "</tr>"
            for row in rows
        )
        output.write_text(
            "<!doctype html><html><head><meta charset=\"utf-8\"><title>SysGuard Health Report</title>"
            "<style>body{font-family:Arial,sans-serif;margin:2rem}table{border-collapse:collapse}"
            "th,td{border:1px solid #ccc;padding:.5rem;text-align:left}th{background:#eee}</style>"
            f"</head><body><h1>SysGuard Health Report</h1><table><thead><tr>{header}</tr></thead>"
            f"<tbody>{body}</tbody></table></body></html>",
            encoding="utf-8",
        )
    else:
        raise ValueError("Report format must be 'csv' or 'html'")
    record_report(database_path, output.resolve(), format_name, time.time())
    return output
