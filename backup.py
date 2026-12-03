import logging
import os
import stat
import time
import zipfile
from pathlib import Path, PurePosixPath

from database import record_backup


logger = logging.getLogger(__name__)


def create_backup(sources, destination, database_path):
    timestamp = time.time()
    archive_path = None
    try:
        source_paths = [Path(source).expanduser() for source in sources]
        if not source_paths:
            raise ValueError("No backup source folders are configured")
        for source in source_paths:
            if not source.exists() or source.is_symlink():
                raise ValueError(f"Backup source does not exist or is a symbolic link: {source}")
        source_paths = [source.resolve() for source in source_paths]

        destination_path = Path(destination).expanduser()
        resolved_destination = destination_path.resolve()
        for source in source_paths:
            resolved_source = source.resolve()
            if resolved_source.is_dir() and resolved_destination.is_relative_to(resolved_source):
                raise ValueError(
                    f"Backup destination cannot be inside a source folder: {resolved_destination}"
                )
        destination_path.mkdir(parents=True, exist_ok=True)
        archive_path = destination_path / time.strftime(
            "sysguard-backup-%Y%m%d-%H%M%S", time.localtime(timestamp)
        )
        archive_path = archive_path.with_suffix(".zip")
        counter = 1
        while archive_path.exists():
            archive_path = destination_path / (
                f"sysguard-backup-{time.strftime('%Y%m%d-%H%M%S', time.localtime(timestamp))}"
                f"-{counter}.zip"
            )
            counter += 1

        with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for index, source in enumerate(source_paths, start=1):
                root_name = f"source_{index}_{source.name or 'root'}"
                if source.is_file():
                    archive.write(source, f"{root_name}/{source.name}")
                    continue
                for current, directories, files in os.walk(source, followlinks=False):
                    directories[:] = [
                        directory
                        for directory in directories
                        if not (Path(current) / directory).is_symlink()
                    ]
                    current_path = Path(current)
                    for filename in files:
                        file_path = current_path / filename
                        if file_path.is_symlink():
                            continue
                        archive.write(
                            file_path,
                            Path(root_name, file_path.relative_to(source)).as_posix(),
                        )
        message = f"Backed up {len(source_paths)} source(s)"
        record_backup(database_path, "success", archive_path, message, timestamp)
        logger.info("%s to %s", message, archive_path)
        return archive_path
    except Exception as exc:
        record_backup(database_path, "failed", archive_path, str(exc), timestamp)
        logger.exception("Backup failed")
        raise


def restore_backup(archive_path, destination):
    archive_path = Path(archive_path).expanduser()
    destination_path = Path(destination).expanduser().resolve()
    destination_path.mkdir(parents=True, exist_ok=True)
    extracted_files = []
    with zipfile.ZipFile(archive_path) as archive:
        for member in archive.infolist():
            relative_path = PurePosixPath(member.filename)
            if (
                relative_path.is_absolute()
                or ".." in relative_path.parts
                or "\\" in member.filename
                or (relative_path.parts and ":" in relative_path.parts[0])
            ):
                raise ValueError(f"Unsafe path in backup archive: {member.filename}")
            if stat.S_ISLNK(member.external_attr >> 16):
                raise ValueError(f"Symbolic links are not allowed in backup archives: {member.filename}")
            target = (destination_path / Path(*relative_path.parts)).resolve()
            if not target.is_relative_to(destination_path):
                raise ValueError(f"Unsafe path in backup archive: {member.filename}")
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(member) as source, target.open("wb") as output:
                    output.write(source.read())
                extracted_files.append(target)
    return extracted_files
