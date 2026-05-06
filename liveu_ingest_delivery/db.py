from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


FINAL_STATUSES = {"completed", "skipped_type_filter", "skipped_type_unknown"}


@dataclass(slots=True)
class Job:
    recording_id: str
    folder_path: str
    status: str
    stream_type: str
    output_filename: str
    last_error: str


class JobStore:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
              recording_id TEXT PRIMARY KEY,
              folder_path TEXT NOT NULL,
              status TEXT NOT NULL,
              stream_type TEXT NOT NULL DEFAULT '',
              output_filename TEXT NOT NULL DEFAULT '',
              last_error TEXT NOT NULL DEFAULT '',
              updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self.conn.commit()

    def upsert_discovered(self, recording_id: str, folder_path: str) -> None:
        row = self.conn.execute("SELECT status FROM jobs WHERE recording_id = ?", (recording_id,)).fetchone()
        if row is None:
            self.conn.execute(
                "INSERT INTO jobs(recording_id, folder_path, status) VALUES (?, ?, 'discovered')",
                (recording_id, folder_path),
            )
            self.conn.commit()
            return
        if row["status"] == "failed":
            self.conn.execute(
                "UPDATE jobs SET status='discovered', updated_at=CURRENT_TIMESTAMP WHERE recording_id=?",
                (recording_id,),
            )
            self.conn.commit()

    def update_status(
        self,
        recording_id: str,
        status: str,
        *,
        stream_type: str | None = None,
        output_filename: str | None = None,
        last_error: str | None = None,
    ) -> None:
        updates = ["status = ?", "updated_at = CURRENT_TIMESTAMP"]
        params: list[str] = [status]
        if stream_type is not None:
            updates.append("stream_type = ?")
            params.append(stream_type)
        if output_filename is not None:
            updates.append("output_filename = ?")
            params.append(output_filename)
        if last_error is not None:
            updates.append("last_error = ?")
            params.append(last_error)
        params.append(recording_id)
        self.conn.execute(f"UPDATE jobs SET {', '.join(updates)} WHERE recording_id = ?", params)
        self.conn.commit()

    def get_status(self, recording_id: str) -> str | None:
        row = self.conn.execute("SELECT status FROM jobs WHERE recording_id = ?", (recording_id,)).fetchone()
        if row is None:
            return None
        return str(row["status"])

    def should_process(self, recording_id: str) -> bool:
        status = self.get_status(recording_id)
        if status is None:
            return True
        return status not in FINAL_STATUSES and status != "processing" and status != "uploading" and status != "remuxed"

    def list_recent(self, limit: int = 50) -> Iterable[Job]:
        rows = self.conn.execute(
            "SELECT recording_id, folder_path, status, stream_type, output_filename, last_error FROM jobs ORDER BY updated_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        for row in rows:
            yield Job(**row)

    def retry_failed(self) -> int:
        cur = self.conn.execute("UPDATE jobs SET status='discovered', updated_at=CURRENT_TIMESTAMP WHERE status='failed'")
        self.conn.commit()
        return int(cur.rowcount)

    def close(self) -> None:
        self.conn.close()
