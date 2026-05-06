from __future__ import annotations

import subprocess
from pathlib import Path


def remux_stream_copy(input_ts: Path, output_path: Path) -> tuple[bool, str]:
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_ts),
        "-map",
        "0",
        "-c",
        "copy",
        str(output_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    logs = (proc.stdout or "") + "\n" + (proc.stderr or "")
    return (proc.returncode == 0, logs)
