from __future__ import annotations

import shutil
from pathlib import Path

from motionbgs.config import LocalSyncCommandConfig
from motionbgs.downloader import sha256_file
from motionbgs.models import LocalFileEntry, LocalSyncResult


def _scan_mp4_files(root: Path) -> list[Path]:
    if not root.exists():
        return []
    return sorted(path for path in root.rglob("*.mp4") if path.is_file())


def _build_entry(path: Path) -> LocalFileEntry:
    return LocalFileEntry(
        path=path,
        filename=path.name,
        sha256=sha256_file(path),
        size=path.stat().st_size,
    )


def run_local_sync(config: LocalSyncCommandConfig) -> int:
    config.target_root.mkdir(parents=True, exist_ok=True)

    source_paths = _scan_mp4_files(config.source_root)
    target_paths = _scan_mp4_files(config.target_root)

    target_entries = [_build_entry(path) for path in target_paths]
    existing_hashes = {entry.sha256 for entry in target_entries}
    existing_names = {entry.filename: entry for entry in target_entries}

    copied = 0
    overwritten = 0
    skipped = 0
    failed = 0

    print(f"[scan] source files: {len(source_paths)}")
    print(f"[scan] target files: {len(target_paths)}")

    for source_path in source_paths:
        try:
            source_entry = _build_entry(source_path)
            if source_entry.sha256 in existing_hashes:
                skipped += 1
                print(f"[skip] already exists by hash: {source_entry.filename}")
                continue

            target_path = config.target_root / source_entry.filename
            existing_name_entry = existing_names.get(source_entry.filename)
            if existing_name_entry is not None:
                shutil.copy2(source_path, target_path)
                overwritten += 1
                print(f"[overwrite] replaced target file with new content: {source_entry.filename}")
            else:
                shutil.copy2(source_path, target_path)
                copied += 1
                print(f"[copy] copied: {source_entry.filename}")

            refreshed_entry = _build_entry(target_path)
            existing_hashes.add(refreshed_entry.sha256)
            existing_names[refreshed_entry.filename] = refreshed_entry
        except Exception as error:
            failed += 1
            print(f"[error] failed to sync {source_path.name}: {error}")

    result = LocalSyncResult(
        scanned=len(source_paths),
        copied=copied,
        overwritten=overwritten,
        skipped=skipped,
        failed=failed,
    )
    print(
        "[done] "
        f"scanned={result.scanned} copied={result.copied} "
        f"overwritten={result.overwritten} skipped={result.skipped} failed={result.failed}"
    )
    return 0
