from __future__ import annotations

import logging
import subprocess
import time
from pathlib import Path

from .config import AppConfig


def _build_lftp_script(cfg: AppConfig, local_file: Path, remote_file: str) -> str:
    base = remote_file.rsplit(".", 1)[0]
    tmp_remote = f"{base}.uploading"
    lines = [
        f"set ftp:passive-mode {'true' if cfg.ftp_passive_mode else 'false'}",
        f"set ftp:ssl-allow {'true' if cfg.ftp_use_tls else 'false'}",
        f"open -u '{cfg.ftp_username}','{cfg.ftp_password}' -p {cfg.ftp_port} {cfg.ftp_host}",
        f"mkdir -p '{cfg.ftp_remote_dir}'",
        f"cd '{cfg.ftp_remote_dir}'",
        f"put -O . '{local_file}' -o '{tmp_remote}'",
        f"mv '{tmp_remote}' '{remote_file}'",
        "bye",
    ]
    return "; ".join(lines)


def upload_with_retries(cfg: AppConfig, local_file: Path, remote_file: str, logger: logging.Logger, job_id: str) -> None:
    last_error = ""
    for attempt in range(1, cfg.upload_retries + 1):
        script = _build_lftp_script(cfg, local_file, remote_file)
        logger.info(
            "upload_attempt",
            extra={"job_id": job_id, "status": "uploading", "output_filename": remote_file},
        )
        proc = subprocess.run(["lftp", "-e", script], capture_output=True, text=True)
        if proc.returncode == 0:
            return
        last_error = (proc.stdout or "") + "\n" + (proc.stderr or "")
        if attempt < cfg.upload_retries:
            time.sleep(cfg.retry_backoff_seconds)
    raise RuntimeError(f"FTP upload failed after retries: {last_error}")
