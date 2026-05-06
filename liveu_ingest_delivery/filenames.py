from __future__ import annotations

import re
from pathlib import Path

INVALID = re.compile(r'[<>:"/|?*\x00-\x1f]')
MULTI_UNDERSCORE = re.compile(r"_+")


def sanitize_filename(name: str, replace_spaces_with_underscores: bool = True) -> str:
    cleaned = name.strip()
    if replace_spaces_with_underscores:
        cleaned = cleaned.replace(" ", "_")
    cleaned = INVALID.sub("_", cleaned)
    cleaned = cleaned.replace("..", ".")
    cleaned = MULTI_UNDERSCORE.sub("_", cleaned)
    return cleaned.strip("._") or "untitled"


def render_filename(
    template: str,
    fields: dict[str, str],
    extension: str,
    max_length: int,
    work_dir: Path,
    recording_id: str,
    replace_spaces_with_underscores: bool,
) -> str:
    rendered = template.format_map({k: v or "" for k, v in fields.items()})
    base = sanitize_filename(rendered, replace_spaces_with_underscores=replace_spaces_with_underscores)
    base = base[:max_length]
    ext = extension.lstrip(".")
    candidate = f"{base}.{ext}"

    if (work_dir / candidate).exists():
        candidate = f"{base}_{recording_id[:8]}.{ext}"
    return candidate
