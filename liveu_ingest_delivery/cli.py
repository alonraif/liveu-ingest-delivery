from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from .config import CONFIG_PATH, LOG_DIR, STATE_DB_PATH, ensure_config_dirs, load_config
from .db import JobStore
from .logging_setup import configure_logging
from .service import Processor, run_service
from .wizard import run_config_wizard


LOGGER = logging.getLogger(__name__)


def _load_or_wizard(force_configure: bool = False):
    ensure_config_dirs()
    if force_configure or not CONFIG_PATH.exists():
        return run_config_wizard()
    return load_config(CONFIG_PATH)


def cmd_run(args: argparse.Namespace) -> int:
    cfg = _load_or_wizard(False)
    configure_logging(LOG_DIR, cfg.log_level)
    store = JobStore(STATE_DB_PATH)
    processor = Processor(cfg, store)
    run_service(processor, cfg.polling_interval_seconds)
    return 0


def cmd_scan_once(args: argparse.Namespace) -> int:
    cfg = _load_or_wizard(False)
    configure_logging(LOG_DIR, cfg.log_level)
    store = JobStore(STATE_DB_PATH)
    processor = Processor(cfg, store)
    for folder in processor.scan_completed():
        processor.process_folder(folder)
    return 0


def cmd_configure(args: argparse.Namespace) -> int:
    _load_or_wizard(True)
    return 0


def cmd_list_jobs(args: argparse.Namespace) -> int:
    cfg = _load_or_wizard(False)
    configure_logging(LOG_DIR, cfg.log_level)
    store = JobStore(STATE_DB_PATH)
    for job in store.list_recent(limit=args.limit):
        print(
            f"{job.recording_id}\t{job.status}\t{job.stream_type}\t{job.output_filename}\t{job.last_error}\t{job.folder_path}"
        )
    return 0


def cmd_retry_failed(args: argparse.Namespace) -> int:
    cfg = _load_or_wizard(False)
    configure_logging(LOG_DIR, cfg.log_level)
    store = JobStore(STATE_DB_PATH)
    count = store.retry_failed()
    LOGGER.info("failed jobs reset", extra={"status": "discovered"})
    print(f"Reset {count} failed jobs")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="liveu-ingest-delivery")
    sub = p.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="Start monitor service")
    run_p.set_defaults(func=cmd_run)

    so_p = sub.add_parser("scan-once", help="Process completed folders once then exit")
    so_p.set_defaults(func=cmd_scan_once)

    c_p = sub.add_parser("configure", help="Run configuration wizard")
    c_p.set_defaults(func=cmd_configure)

    lj = sub.add_parser("list-jobs", help="List recent jobs")
    lj.add_argument("--limit", type=int, default=50)
    lj.set_defaults(func=cmd_list_jobs)

    rf = sub.add_parser("retry-failed", help="Reset failed jobs to discovered")
    rf.set_defaults(func=cmd_retry_failed)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
