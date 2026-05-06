from __future__ import annotations

import logging
import shutil
import time
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from .config import AppConfig
from .db import JobStore
from .filenames import render_filename
from .ftp_upload import upload_with_retries
from .metadata import get_stream_type, parse_metadata, stream_type_allowed
from .remux import remux_stream_copy

LOGGER = logging.getLogger(__name__)


class Processor:
    def __init__(self, config: AppConfig, store: JobStore):
        self.cfg = config
        self.store = store
        self.watch_path = Path(config.watch_path)
        self.work_path = Path(config.work_path)
        self.work_path.mkdir(parents=True, exist_ok=True)

    def scan_completed(self) -> list[Path]:
        if not self.watch_path.exists():
            return []
        completed = []
        for p in self.watch_path.iterdir():
            if p.is_dir() and (p / "done.txt").exists():
                completed.append(p)
        return completed

    def process_folder(self, folder: Path) -> None:
        recording_id = folder.name
        self.store.upsert_discovered(recording_id, str(folder))
        if not self.store.should_process(recording_id):
            return

        ts_file = folder / "qualityLevel1.ts"
        xml_file = folder / "metadata.xml"
        if not ts_file.exists() or not xml_file.exists():
            self.store.update_status(recording_id, "failed", last_error="missing qualityLevel1.ts or metadata.xml")
            return

        meta = parse_metadata(xml_file)
        stream_type = get_stream_type(meta)
        allowed, reason = stream_type_allowed(stream_type, self.cfg.stream_type_filter)

        if not allowed:
            if reason == "filtered":
                self.store.update_status(recording_id, "skipped_type_filter", stream_type=stream_type)
                LOGGER.info("skipped due to stream_type filter", extra={"job_id": recording_id, "stream_type": stream_type, "status": "skipped_type_filter"})
                return
            unknown_status = "skipped_type_unknown" if self.cfg.unknown_type_behavior == "skip" else "failed"
            self.store.update_status(recording_id, unknown_status, stream_type=stream_type, last_error="unknown or missing stream type")
            LOGGER.warning("unknown stream type", extra={"job_id": recording_id, "stream_type": stream_type, "status": unknown_status})
            return

        output_name = render_filename(
            self.cfg.filename_template,
            meta,
            self.cfg.output_format,
            self.cfg.max_filename_length,
            self.work_path,
            recording_id,
            self.cfg.replace_spaces_with_underscores,
        )
        out_media = self.work_path / output_name

        self.store.update_status(recording_id, "processing", stream_type=stream_type, output_filename=output_name)
        ok, ffmpeg_logs = remux_stream_copy(ts_file, out_media)
        job_log = self.work_path / f"{recording_id}_ffmpeg.log"
        job_log.write_text(ffmpeg_logs, encoding="utf-8")
        if not ok:
            self.store.update_status(recording_id, "failed", last_error="ffmpeg remux failed")
            return
        self.store.update_status(recording_id, "remuxed")

        upload_targets: list[tuple[Path, str]] = [(out_media, output_name)]
        if self.cfg.copy_xml:
            xml_name = f"{Path(output_name).stem}.{self.cfg.xml_output_extension.lstrip('.')}"
            xml_copy = self.work_path / xml_name
            shutil.copy2(xml_file, xml_copy)
            upload_targets.append((xml_copy, xml_name))

        self.store.update_status(recording_id, "uploading")
        try:
            for local, remote_name in upload_targets:
                upload_with_retries(self.cfg, local, remote_name, LOGGER, recording_id)
        except Exception as exc:  # noqa: BLE001
            self.store.update_status(recording_id, "failed", last_error=str(exc))
            return

        self.store.update_status(recording_id, "completed")


class DoneFileEventHandler(FileSystemEventHandler):
    def __init__(self, processor: Processor):
        self.processor = processor

    def on_created(self, event):  # type: ignore[override]
        if event.is_directory:
            return
        path = Path(event.src_path)
        if path.name == "done.txt":
            self.processor.process_folder(path.parent)


def run_service(processor: Processor, polling_interval_seconds: int) -> None:
    for folder in processor.scan_completed():
        processor.process_folder(folder)

    observer = Observer()
    observer.schedule(DoneFileEventHandler(processor), str(processor.watch_path), recursive=True)
    observer.start()
    try:
        while True:
            time.sleep(polling_interval_seconds)
    finally:
        observer.stop()
        observer.join()
