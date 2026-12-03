import csv
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from alerts import evaluate
from backup import create_backup, restore_backup
from config import load_config
from database import latest_record, latest_report, recent_backups, save_monitoring_record
from reports import generate_report


class SysGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.database = self.root / "history.db"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_config_defaults_and_threshold_validation(self):
        config_path = self.root / "config.json"
        config = load_config(config_path)
        self.assertEqual(config["thresholds"]["cpu"], 80)
        self.assertTrue(config_path.exists())
        config["thresholds"]["cpu"] = 101
        config_path.write_text(json.dumps(config), encoding="utf-8")
        with self.assertRaises(ValueError):
            load_config(config_path)

    @patch("alerts.check_services", return_value={"ssh": "inactive"})
    def test_alerts_cover_resource_thresholds_and_services(self, _):
        metrics = {"cpu_percent": 90, "memory_percent": 20, "disk_percent": 95}
        config = {"thresholds": {"cpu": 80, "memory": 80, "disk": 90}, "services": ["ssh"]}
        warnings = evaluate(metrics, config)
        self.assertEqual({item["category"] for item in warnings}, {"cpu", "disk", "service"})

    def test_database_records_monitoring_and_issues(self):
        metrics = {
            "timestamp": 123.0,
            "hostname": "test-host",
            "operating_system": "Test OS",
            "uptime_seconds": 50,
            "cpu_percent": 42.0,
            "memory_percent": 33.0,
            "memory_total": 1000,
            "memory_available": 670,
            "disk_percent": 55.0,
            "disk_total": 2000,
            "disk_free": 900,
            "processes": [],
        }
        warning = {"timestamp": "now", "category": "cpu", "message": "CPU high"}
        saved = save_monitoring_record(self.database, metrics, [warning])
        self.assertEqual(saved["hostname"], "test-host")
        self.assertEqual(json.loads(latest_record(self.database)["warnings"])[0]["message"], "CPU high")

    def test_backup_restore_and_history(self):
        source = self.root / "documents"
        source.mkdir()
        (source / "notes.txt").write_text("restore me", encoding="utf-8")
        archive = create_backup([source], self.root / "backups", self.database)
        target = self.root / "restored"
        files = restore_backup(archive, target)
        self.assertEqual(files[0].read_text(encoding="utf-8"), "restore me")
        self.assertEqual(recent_backups(self.database, 1)[0]["status"], "success")

    def test_failed_backup_is_recorded(self):
        with self.assertLogs("backup", level="ERROR"):
            with self.assertRaises(ValueError):
                create_backup([self.root / "missing"], self.root / "backups", self.database)
        history = recent_backups(self.database, 1)
        self.assertEqual(history[0]["status"], "failed")

    def test_restore_rejects_traversal_paths(self):
        archive = self.root / "unsafe.zip"
        with zipfile.ZipFile(archive, "w") as file:
            file.writestr("../outside.txt", "unsafe")
        with self.assertRaises(ValueError):
            restore_backup(archive, self.root / "restored")
        self.assertFalse((self.root / "outside.txt").exists())

    def test_restore_rejects_windows_traversal_paths(self):
        archive = self.root / "unsafe-windows.zip"
        with zipfile.ZipFile(archive, "w") as file:
            file.writestr(r"..\outside.txt", "unsafe")
        with self.assertRaises(ValueError):
            restore_backup(archive, self.root / "restored")
        self.assertFalse((self.root / "outside.txt").exists())

    def test_backup_rejects_destination_inside_source(self):
        source = self.root / "documents"
        source.mkdir()
        with self.assertLogs("backup", level="ERROR"):
            with self.assertRaises(ValueError):
                create_backup([source], source / "backups", self.database)

    def test_report_contains_metrics_warnings_and_backup_status(self):
        metrics = {
            "timestamp": 123.0,
            "hostname": "test-host",
            "operating_system": "Test OS",
            "uptime_seconds": 50,
            "cpu_percent": 42.0,
            "memory_percent": 33.0,
            "memory_total": 1000,
            "memory_available": 670,
            "disk_percent": 55.0,
            "disk_total": 2000,
            "disk_free": 900,
            "processes": [],
        }
        save_monitoring_record(
            self.database, metrics, [{"timestamp": "now", "category": "disk", "message": "Low space"}]
        )
        from database import record_backup

        record_backup(self.database, "success", "backup.zip", "ok", 124.0)
        report_path = generate_report(self.database, self.root / "report.csv")
        with report_path.open(encoding="utf-8", newline="") as file:
            row = next(csv.DictReader(file))
        self.assertEqual(row["backup_status"], "success")
        self.assertIn("Low space", row["warnings"])
        self.assertEqual(latest_report(self.database)["format"], "csv")


if __name__ == "__main__":
    unittest.main()
