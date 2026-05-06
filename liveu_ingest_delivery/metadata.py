from __future__ import annotations

import ast
import xml.etree.ElementTree as ET
from pathlib import Path

NS = {"n": "http://iptc.org/std/nar/2006-10-01/"}


def _safe_literal_dict(raw: str) -> dict[str, str]:
    try:
        v = ast.literal_eval(raw)
        if isinstance(v, dict):
            return {str(k): str(vv) for k, vv in v.items()}
    except (SyntaxError, ValueError):
        pass
    return {}


def _text(node: ET.Element | None) -> str:
    if node is None or node.text is None:
        return ""
    return node.text.strip()


def parse_metadata(path: Path) -> dict[str, str]:
    root = ET.parse(path).getroot()

    content_meta = root.find(".//n:contentMeta", NS)
    content_set = root.find(".//n:contentSet", NS)

    slugline = _text(content_meta.find("n:slugline", NS) if content_meta is not None else None)
    content_created = _text(content_meta.find("n:contentCreated", NS) if content_meta is not None else None)

    descriptions = {}
    if content_meta is not None:
        for d in content_meta.findall("n:description", NS):
            role = d.attrib.get("role", "")
            descriptions[role] = _text(d)

    unit_info = _safe_literal_dict(descriptions.get("luRole:unitInformation", ""))
    channel_info = _safe_literal_dict(descriptions.get("luRole:channel", ""))

    remote = content_set.find("n:remoteContent", NS) if content_set is not None else None
    attrs = remote.attrib if remote is not None else {}

    date_part, _, time_part = content_created.partition("T")
    time_part = time_part.rstrip("Z")

    return {
        "slugline": slugline,
        "contentCreated": content_created,
        "contentCreated_date": date_part,
        "contentCreated_time": time_part,
        "type": descriptions.get("luRole:type", ""),
        "storyID": descriptions.get("luRole:storyID", ""),
        "unit_name": unit_info.get("name", ""),
        "unit_type": unit_info.get("type", ""),
        "unit_alias": unit_info.get("alias", ""),
        "unit_bossID": unit_info.get("bossID", ""),
        "channel_name": channel_info.get("name", ""),
        "channel_bossID": channel_info.get("bossID", ""),
        "duration": str(attrs.get("duration", "")),
        "videocodec": str(attrs.get("videocodec", "")),
        "width": str(attrs.get("width", "")),
        "height": str(attrs.get("height", "")),
        "framerate": str(attrs.get("framerate", "")),
        "hdr": str(attrs.get("HDR", "")),
        "colorspace": str(attrs.get("colorspace", "")),
    }


def get_stream_type(meta: dict[str, str]) -> str:
    return meta.get("type", "").strip().lower()


def stream_type_allowed(stream_type: str, configured: str) -> tuple[bool, str]:
    cfg = configured.lower()
    if stream_type not in {"live", "storeandforward"}:
        return False, "unknown"
    if cfg == "both":
        return True, "ok"
    return (stream_type == cfg, "ok" if stream_type == cfg else "filtered")
