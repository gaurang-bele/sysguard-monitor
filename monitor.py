import logging
import os
import platform
import subprocess
import time

import psutil


logger = logging.getLogger(__name__)


def collect_metrics(config):
    """Collect health metrics from the local computer only."""
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(config["disk_path"])
    boot_time = psutil.boot_time()
    processes = []
    for process in psutil.process_iter(
        ["pid", "name", "cpu_percent", "memory_percent"]
    ):
        try:
            processes.append(process.info)
        except (psutil.AccessDenied, psutil.NoSuchProcess, psutil.ZombieProcess):
            continue
    processes.sort(key=lambda item: item.get("memory_percent") or 0, reverse=True)

    return {
        "timestamp": time.time(),
        "hostname": platform.node(),
        "operating_system": f"{platform.system()} {platform.release()}",
        "uptime_seconds": max(0, int(time.time() - boot_time)),
        "cpu_percent": psutil.cpu_percent(interval=1),
        "memory_percent": memory.percent,
        "memory_total": memory.total,
        "memory_available": memory.available,
        "disk_percent": disk.percent,
        "disk_total": disk.total,
        "disk_free": disk.free,
        "processes": processes[:10],
    }


def check_services(service_names):
    """Return each configured service's state without invoking a shell."""
    statuses = {}
    for name in service_names:
        try:
            if os.name == "nt":
                statuses[name] = psutil.win_service_get(name).status()
            elif platform.system() == "Linux":
                result = subprocess.run(
                    ["systemctl", "is-active", name],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                statuses[name] = result.stdout.strip() or "inactive"
            else:
                statuses[name] = "unsupported"
        except (OSError, psutil.Error, subprocess.TimeoutExpired) as exc:
            logger.warning("Unable to check service %s: %s", name, exc)
            statuses[name] = "unknown"
    return statuses
