from pathlib import Path

from motionbgs.manifest import ManifestStore
from motionbgs.models import ManifestRecord


def test_manifest_store_upserts_and_reads_records(tmp_path: Path) -> None:
    store = ManifestStore(tmp_path / "manifest.db")
    record = ManifestRecord(
        detail_url="https://motionbgs.com/yuta-okkotsu-curse-spirit",
        download_url="https://motionbgs.com/dl/4k/9450/",
        download_id="9450",
        tag_slug="anime",
        final_path=str(tmp_path / "anime" / "yuta-okkotsu-curse-spirit.mp4"),
        sha256="abc123",
        file_size=31000288,
        status="completed",
        downloaded_at="2026-05-16T09:00:00+00:00",
        error_message=None,
    )

    store.upsert(record)
    restored = store.find(detail_url=record.detail_url, download_id=record.download_id)

    assert restored == record


def test_manifest_store_can_overwrite_failed_record(tmp_path: Path) -> None:
    store = ManifestStore(tmp_path / "manifest.db")
    failed = ManifestRecord(
        detail_url="https://motionbgs.com/example",
        download_url="",
        download_id="",
        tag_slug="anime",
        final_path="",
        sha256="",
        file_size=0,
        status="failed",
        downloaded_at="2026-05-16T09:00:00+00:00",
        error_message="missing 4k download link",
    )
    completed = ManifestRecord(
        detail_url="https://motionbgs.com/example",
        download_url="https://motionbgs.com/dl/4k/9999/",
        download_id="9999",
        tag_slug="anime",
        final_path=str(tmp_path / "anime" / "example.mp4"),
        sha256="done",
        file_size=42,
        status="completed",
        downloaded_at="2026-05-16T10:00:00+00:00",
        error_message=None,
    )

    store.upsert(failed)
    store.upsert(completed)

    assert store.find(detail_url=completed.detail_url, download_id=completed.download_id) == completed
