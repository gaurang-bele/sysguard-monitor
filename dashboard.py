import json
from datetime import datetime
from pathlib import Path

from database import latest_record, latest_report, recent_backups


def show_dashboard(database_path):
    record = latest_record(database_path)
    backups = recent_backups(database_path, 5)
    if not record:
        print("No health checks recorded yet. Run `python main.py monitor` first.")
        return

    checked_at = datetime.fromtimestamp(record["timestamp"]).astimezone().strftime(
        "%Y-%m-%d %H:%M:%S %Z"
    )
    print(f"SysGuard Monitor — {record['hostname']} ({record['operating_system']})")
    print(f"Last checked: {checked_at}")
    print(f"Uptime: {record['uptime_seconds'] // 3600} hours")
    print(
        f"CPU: {record['cpu_percent']:.1f}% | RAM: {record['memory_percent']:.1f}% "
        f"| Disk: {record['disk_percent']:.1f}%"
    )
    warnings = json.loads(record["warnings"])
    print("\nWarnings:")
    if warnings:
        for warning in warnings:
            print(f"- {warning['message']}")
    else:
        print("- None")
    print("\nTop processes by RAM:")
    processes = json.loads(record["processes"])
    if processes:
        for process in processes:
            print(
                f"- {process.get('name') or 'Unknown'} (PID {process.get('pid')}): "
                f"{(process.get('memory_percent') or 0):.1f}% RAM"
            )
    else:
        print("- None")
    print("\nRecent backups:")
    if backups:
        for backup in backups:
            print(
                f"- {datetime.fromtimestamp(backup['timestamp']).astimezone().isoformat(timespec='seconds')}"
                f" | {backup['status']} | {backup['archive_path'] or backup['message']}"
            )
    else:
        print("- None")
    report = latest_report(database_path)
    report_path = Path(report["report_path"]) if report else None
    if report_path and report_path.is_file():
        print(f"\nLatest report: {report_path} ({report['format'].upper()})")
    else:
        print("\nLatest report: Not generated yet. Run `python main.py report --format html`.")
