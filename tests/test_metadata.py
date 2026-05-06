from pathlib import Path

from liveu_ingest_delivery.metadata import get_stream_type, parse_metadata, stream_type_allowed


def test_parse_live_fixture():
    meta = parse_metadata(Path("tests/fixtures/metadata_live.xml"))
    assert meta["slugline"] == "Breaking News Live"
    assert meta["type"] == "live"
    assert meta["storyID"] == "STORY123"
    assert meta["unit_name"] == "UnitA"
    assert meta["channel_name"] == "Ch1"
    assert meta["videocodec"] == "h264"


def test_parse_store_fixture():
    meta = parse_metadata(Path("tests/fixtures/metadata_store.xml"))
    assert meta["slugline"] == "Store Forward Segment"
    assert meta["type"] == "storeandforward"
    assert meta["storyID"] == "STORY999"
    assert meta["unit_name"] == "UnitB"
    assert meta["hdr"] == "true"


def test_stream_type_extraction():
    meta = parse_metadata(Path("tests/fixtures/metadata_live.xml"))
    assert get_stream_type(meta) == "live"


def test_stream_type_filter_live_only():
    assert stream_type_allowed("live", "live") == (True, "ok")
    assert stream_type_allowed("storeandforward", "live") == (False, "filtered")


def test_stream_type_filter_store_only():
    assert stream_type_allowed("storeandforward", "storeandforward") == (True, "ok")
    assert stream_type_allowed("live", "storeandforward") == (False, "filtered")


def test_stream_type_filter_both():
    assert stream_type_allowed("live", "both") == (True, "ok")
    assert stream_type_allowed("storeandforward", "both") == (True, "ok")
