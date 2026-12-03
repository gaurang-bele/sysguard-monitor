import json
import os
from pathlib import Path


def default_config_path():
    return Path.home() / ".sysguard-monitor" / "config.json"


def default_config():
    data_dir = default_config_path().parent
    return {
        "thresholds": {"cpu": 80, "memory": 80, "disk": 90},
        "disk_path": os.path.abspath(os.sep),
        "services": [],
        "backup_sources": [],
        "backup_destination": str(Path.home() / "SysGuardBackups"),
        "database_path": str(data_dir / "sysguard.db"),
        "log_path": str(data_dir / "sysguard.log"),
    }


def load_config(path=None):
    config_path = Path(path or default_config_path()).expanduser()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    if config_path.exists():
        try:
            user_config = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"Unable to read configuration {config_path}: {exc}") from exc
        if not isinstance(user_config, dict):
            raise ValueError("Configuration must be a JSON object")
    else:
        user_config = {}

    config = default_config()
    config.update(user_config)
    thresholds = config.get("thresholds")
    if not isinstance(thresholds, dict):
        raise ValueError("'thresholds' must be an object")
    config["thresholds"] = {**default_config()["thresholds"], **thresholds}
    for name, threshold in config["thresholds"].items():
        if not isinstance(threshold, (int, float)) or not 0 <= threshold <= 100:
            raise ValueError(f"Threshold '{name}' must be between 0 and 100")
    for key in ("services", "backup_sources"):
        if not isinstance(config.get(key), list) or not all(
            isinstance(value, str) for value in config[key]
        ):
            raise ValueError(f"'{key}' must be a list of strings")

    if not config_path.exists():
        config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    return config
