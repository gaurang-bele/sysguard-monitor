import argparse
import logging
from pathlib import Path

from alerts import evaluate
from backup import create_backup, restore_backup
from config import load_config
from dashboard import show_dashboard
from database import save_monitoring_record
from monitor import collect_metrics
from reports import generate_report


def configure_logging(path):
    log_path = Path(path).expanduser()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=log_path,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="Monitor and back up this computer.")
    parser.add_argument("--config", help="Path to a JSON configuration file")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("monitor", help="Collect health metrics and check alerts")
    commands.add_parser("dashboard", help="Show the latest health check and backup history")
    commands.add_parser("backup", help="Back up configured source folders")
    restore = commands.add_parser("restore", help="Restore a backup ZIP archive")
    restore.add_argument("archive")
    restore.add_argument("--destination", required=True)
    report = commands.add_parser("report", help="Generate a CSV or HTML health report")
    report.add_argument("--format", choices=("csv", "html"), default="csv")
    report.add_argument("--output")
    args = parser.parse_args(argv)

    config = load_config(args.config)
    configure_logging(config["log_path"])
    database_path = config["database_path"]
    logging.info("Running command: %s", args.command)

    if args.command == "monitor":
        metrics = collect_metrics(config)
        warnings = evaluate(metrics, config)
        save_monitoring_record(database_path, metrics, warnings)
        logging.info(
            "Health check saved: CPU %.1f%%, RAM %.1f%%, disk %.1f%%; %d warning(s)",
            metrics["cpu_percent"],
            metrics["memory_percent"],
            metrics["disk_percent"],
            len(warnings),
        )
        print(
            f"Health check saved: CPU {metrics['cpu_percent']:.1f}%, "
            f"RAM {metrics['memory_percent']:.1f}%, Disk {metrics['disk_percent']:.1f}%"
        )
        for warning in warnings:
            print(f"WARNING: {warning['message']}")
    elif args.command == "dashboard":
        show_dashboard(database_path)
    elif args.command == "backup":
        archive = create_backup(
            config["backup_sources"], config["backup_destination"], database_path
        )
        print(f"Backup created: {archive}")
    elif args.command == "restore":
        files = restore_backup(args.archive, args.destination)
        print(f"Restored {len(files)} file(s) to {Path(args.destination).expanduser()}")
    elif args.command == "report":
        output = args.output or f"sysguard-report.{args.format}"
        print(f"Report generated: {generate_report(database_path, output, args.format)}")


if __name__ == "__main__":
    main()
