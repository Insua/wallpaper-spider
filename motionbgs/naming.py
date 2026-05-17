from __future__ import annotations

import re
from pathlib import Path

RESOLUTION_SUFFIX_RE = re.compile(r"\.\d{3,5}x\d{3,5}(?=\.mp4$)", re.IGNORECASE)
INVALID_FILENAME_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def normalize_server_filename(server_filename: str) -> str:
    raw_name = Path(server_filename).name
    if not raw_name.lower().endswith(".mp4"):
        raise ValueError(f"Unsupported filename: {server_filename}")

    stripped = RESOLUTION_SUFFIX_RE.sub("", raw_name)
    stem = INVALID_FILENAME_RE.sub("-", Path(stripped).stem).strip(" .")
    safe_stem = stem or "download"
    return f"{safe_stem}.mp4"


def uniquify_filename(filename: str, download_id: str, existing_names: set[str]) -> str:
    if filename not in existing_names:
        return filename

    path = Path(filename)
    return f"{path.stem}-{download_id}{path.suffix}"
