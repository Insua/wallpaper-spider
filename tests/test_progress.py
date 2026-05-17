from pathlib import Path

from motionbgs.models import ProgressState
from motionbgs.progress import ProgressStore


def test_progress_store_round_trips_state(tmp_path: Path) -> None:
    store = ProgressStore(tmp_path / "progress.json")
    original = ProgressState(
        current_list_url="https://motionbgs.com/tag:anime/2/",
        current_detail_index=7,
        updated_at="2026-05-16T09:00:00+00:00",
    )

    store.save(original)
    restored = store.load()

    assert restored == original


def test_progress_store_clear_removes_the_file(tmp_path: Path) -> None:
    path = tmp_path / "progress.json"
    store = ProgressStore(path)
    store.save(
        ProgressState(
            current_list_url="https://motionbgs.com/tag:anime/",
            current_detail_index=0,
            updated_at="2026-05-16T09:00:00+00:00",
        )
    )

    store.clear()

    assert path.exists() is False
    assert store.load() is None
