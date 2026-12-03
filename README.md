# SysGuard Monitor

SysGuard Monitor is a local Python utility for checking the health of the computer it runs on, recording threshold alerts, creating file backups, and generating reports. It does **not** monitor remote computers. Monitoring and backup history are stored in SQLite; no demonstration records are created.

## Features

- CPU, RAM, disk capacity, hostname, operating system, uptime, and top processes by RAM.
- Configurable CPU, memory, and disk usage thresholds, plus optional service checks.
- Timestamped health records, issue history, application logs, and backup success/failure history in SQLite.
- Timestamped ZIP backups and a restore command. Archive paths are validated before extraction.
- CSV and HTML reports with resource readings, warnings, and the latest backup status.
- Windows-first setup with Linux-compatible resource monitoring and service checks.

## Requirements and setup

Python 3.10 or later is required. Install the only external dependency:

```powershell
py -m pip install -r requirements.txt
```

On Linux, use `python3 -m pip install -r requirements.txt`. From the project directory, initialize the default configuration by running any command, for example:

```powershell
py main.py dashboard
```

The default configuration is created at `%USERPROFILE%\.sysguard-monitor\config.json` on Windows or `~/.sysguard-monitor/config.json` on Linux. It is also possible to specify another configuration file with `--config PATH` before the command. The first run creates the database and log file at the paths configured in that file.

## Configuration

Edit the generated JSON file to set thresholds, service names, backup sources, and backup destination. Paths can be absolute or relative to the process working directory. For example:

```json
{
  "thresholds": {
    "cpu": 80,
    "memory": 80,
    "disk": 90
  },
  "disk_path": "C:\\",
  "services": ["Spooler"],
  "backup_sources": ["C:\\Users\\your-name\\Documents"],
  "backup_destination": "D:\\SysGuardBackups",
  "database_path": "C:\\Users\\your-name\\.sysguard-monitor\\sysguard.db",
  "log_path": "C:\\Users\\your-name\\.sysguard-monitor\\sysguard.log"
}
```

Threshold values are percentages from 0 to 100. On Windows, use Windows service names such as `Spooler`; on Linux, use systemd service names such as `ssh.service`. Leave `services` empty to disable service checks. Set `backup_sources` to the folders you intend to protect; the default is empty so no data is backed up unexpectedly.

## Usage

Run commands from the project directory. Put `--config PATH` before the command if using a non-default configuration.

```powershell
py main.py monitor
py main.py dashboard
py main.py backup
py main.py restore "D:\SysGuardBackups\sysguard-backup-20260101-120000.zip" --destination "D:\Recovered"
py main.py report --format csv
py main.py report --format html --output "C:\Reports\health.html"
```

Use `python3 main.py ...` instead of `py main.py ...` on Linux. `monitor` records one real health check and prints any warnings. `dashboard` displays the latest recorded health check, warnings, top processes, recent backups, and the most recently generated report recorded in the database. Reports default to `sysguard-report.csv` or `sysguard-report.html` in the current directory. Restore writes files under the destination directory; review the target first so existing files are not unintentionally overwritten.

## Scheduling backups

The backup command is designed to be called by the operating system scheduler:

- **Windows Task Scheduler:** Create a basic task with the desired trigger. Set the action to start `py.exe` (or the full path to `python.exe`) and pass `main.py --config "C:\path\to\config.json" backup` as arguments. Set **Start in** to the project directory. Use a Windows account that can read the selected sources and write the destination.
- **Linux cron:** Add a line such as `0 2 * * * cd /path/to/sysguard-monitor && /usr/bin/python3 main.py --config /home/user/.sysguard-monitor/config.json backup` to the user's crontab. Configure an absolute destination path and ensure the cron user has the required permissions.

Schedule `monitor` similarly if periodic health records are desired. Each invocation writes to the configured SQLite database and application log. Schedule frequency and retention are controlled by the operating system and available storage; SysGuard does not delete old backups automatically.

## Development and tests

Run the focused standard-library tests with:

```powershell
py -m unittest discover -s tests -v
```

Linux:

```sh
python3 -m unittest discover -s tests -v
```
