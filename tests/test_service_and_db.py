from pathlib import Path

from liveu_ingest_delivery.config import AppConfig
from liveu_ingest_delivery.db import JobStore
from liveu_ingest_delivery.service import Processor


def test_done_txt_completion_detection(tmp_path: Path):
    watch = tmp_path / "watch"
    rec = watch / "rec1"
    rec.mkdir(parents=True)
    (rec / "done.txt").write_text("done", encoding="utf-8")

    cfg = AppConfig(watch_path=str(watch), work_path=str(tmp_path / "work"))
    store = JobStore(tmp_path / "state.db")
    p = Processor(cfg, store)
    completed = p.scan_completed()
    assert rec in completed


def test_duplicate_prevention_via_sqlite(tmp_path: Path):
    db = JobStore(tmp_path / "state.db")
    db.upsert_discovered("rec1", "/x/rec1")
    db.update_status("rec1", "completed")
    assert db.should_process("rec1") is False
