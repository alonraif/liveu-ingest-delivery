from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


CONFIG_PATH = Path("/config/config.yaml")
STATE_DB_PATH = Path("/config/state.db")
LOG_DIR = Path("/config/logs")


@dataclass(slots=True)
class AppConfig:
    watch_path: str = "/storage/liveu/ingest/output"
    work_path: str = "/work"
    output_format: str = "mp4"
    filename_template: str = "{slugline}_{contentCreated}_{storyID}"
    replace_spaces_with_underscores: bool = True
    max_filename_length: int = 180
    copy_xml: bool = True
    xml_output_extension: str = "xml"
    stream_type_filter: str = "both"
    unknown_type_behavior: str = "skip"
    ftp_host: str = ""
    ftp_port: int = 21
    ftp_username: str = ""
    ftp_password: str = ""
    ftp_remote_dir: str = "/"
    ftp_passive_mode: bool = True
    ftp_use_tls: bool = False
    upload_retries: int = 3
    retry_backoff_seconds: int = 5
    polling_interval_seconds: int = 5
    log_level: str = "INFO"

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "AppConfig":
        return cls(**raw)

    def to_dict(self) -> dict[str, Any]:
        return {
            "watch_path": self.watch_path,
            "work_path": self.work_path,
            "output_format": self.output_format,
            "filename_template": self.filename_template,
            "replace_spaces_with_underscores": self.replace_spaces_with_underscores,
            "max_filename_length": self.max_filename_length,
            "copy_xml": self.copy_xml,
            "xml_output_extension": self.xml_output_extension,
            "stream_type_filter": self.stream_type_filter,
            "unknown_type_behavior": self.unknown_type_behavior,
            "ftp_host": self.ftp_host,
            "ftp_port": self.ftp_port,
            "ftp_username": self.ftp_username,
            "ftp_password": self.ftp_password,
            "ftp_remote_dir": self.ftp_remote_dir,
            "ftp_passive_mode": self.ftp_passive_mode,
            "ftp_use_tls": self.ftp_use_tls,
            "upload_retries": self.upload_retries,
            "retry_backoff_seconds": self.retry_backoff_seconds,
            "polling_interval_seconds": self.polling_interval_seconds,
            "log_level": self.log_level,
        }


def ensure_config_dirs() -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)


def expand_env_refs(value: str) -> str:
    if value.startswith("${") and value.endswith("}"):
        key = value[2:-1]
        return os.environ.get(key, "")
    return value


def load_config(path: Path = CONFIG_PATH) -> AppConfig:
    with path.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    cfg = AppConfig.from_dict(raw)
    cfg.ftp_password = expand_env_refs(cfg.ftp_password)
    return cfg


def save_config(config: AppConfig, path: Path = CONFIG_PATH) -> None:
    ensure_config_dirs()
    with path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(config.to_dict(), f, sort_keys=False)
