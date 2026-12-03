from datetime import datetime, timezone

from monitor import check_services


def evaluate(metrics, config):
    warnings = []
    for metric, label in (
        ("cpu_percent", "CPU"),
        ("memory_percent", "Memory"),
        ("disk_percent", "Disk"),
    ):
        threshold = config["thresholds"][metric.removesuffix("_percent")]
        value = metrics[metric]
        if value >= threshold:
            warnings.append(
                {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "category": metric.removesuffix("_percent"),
                    "message": f"{label} usage is {value:.1f}% (threshold: {threshold:.1f}%)",
                }
            )

    services = check_services(config["services"])
    for name, status in services.items():
        if status != "running" and status != "active":
            warnings.append(
                {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "category": "service",
                    "message": f"Service '{name}' is {status}",
                }
            )
    return warnings
