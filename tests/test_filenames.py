from pathlib import Path

from liveu_ingest_delivery.filenames import render_filename, sanitize_filename


def test_filename_template_rendering(tmp_path: Path):
    name = render_filename(
        "{slugline}_{contentCreated}_{storyID}",
        {"slugline": "Slug", "contentCreated": "2026-05-01T00:00:00Z", "storyID": "ABC"},
        "mp4",
        180,
        tmp_path,
        "rec12345",
        True,
    )
    assert name.startswith("Slug_2026-05-01T00_00_00Z_ABC")
    assert name.endswith(".mp4")


def test_filename_sanitization():
    assert sanitize_filename(' A/B:C*D? E ', True) == "A_B_C_D_E"
