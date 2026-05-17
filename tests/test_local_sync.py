from pathlib import Path

from motionbgs.config import LocalSyncCommandConfig
from motionbgs.local_sync import run_local_sync


def write_mp4(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def test_sync_local_library_skips_existing_hash(tmp_path: Path, capsys) -> None:
    source_root = tmp_path / "downloads"
    target_root = tmp_path / "library"
    write_mp4(source_root / "anime" / "same.mp4", b"same-bytes")
    write_mp4(target_root / "already.mp4", b"same-bytes")

    exit_code = run_local_sync(
        LocalSyncCommandConfig(source_root=source_root, target_root=target_root)
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert (target_root / "same.mp4").exists() is False
    assert "skipped=1" in output


def test_sync_local_library_overwrites_same_name_with_different_hash(tmp_path: Path, capsys) -> None:
    source_root = tmp_path / "downloads"
    target_root = tmp_path / "library"
    write_mp4(source_root / "anime" / "wallpaper.mp4", b"new-content")
    write_mp4(target_root / "wallpaper.mp4", b"old-content")

    exit_code = run_local_sync(
        LocalSyncCommandConfig(source_root=source_root, target_root=target_root)
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert (target_root / "wallpaper.mp4").read_bytes() == b"new-content"
    assert "overwritten=1" in output


def test_sync_local_library_copies_new_hash_and_flattens_directories(tmp_path: Path, capsys) -> None:
    source_root = tmp_path / "downloads"
    target_root = tmp_path / "library"
    write_mp4(source_root / "anime" / "nested" / "new.mp4", b"brand-new")

    exit_code = run_local_sync(
        LocalSyncCommandConfig(source_root=source_root, target_root=target_root)
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert (target_root / "new.mp4").read_bytes() == b"brand-new"
    assert "copied=1" in output
    assert "scanned=1" in output
