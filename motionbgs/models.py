from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ListPageResult:
    detail_urls: list[str]
    next_page_url: str | None


@dataclass(frozen=True)
class WallpaperDetail:
    detail_url: str
    title: str
    tags: tuple[str, ...]
    download_url: str | None
    download_id: str | None


@dataclass(frozen=True)
class ManifestRecord:
    detail_url: str
    download_url: str
    download_id: str
    tag_slug: str
    final_path: str
    sha256: str
    file_size: int
    status: str
    downloaded_at: str
    error_message: str | None = None


@dataclass(frozen=True)
class ProgressState:
    current_list_url: str
    current_detail_index: int
    updated_at: str


@dataclass(frozen=True)
class DownloadResult:
    final_path: Path
    sha256: str
    file_size: int
    server_filename: str


@dataclass(frozen=True)
class LocalFileEntry:
    path: Path
    filename: str
    sha256: str
    size: int


@dataclass(frozen=True)
class LocalSyncResult:
    scanned: int
    copied: int
    overwritten: int
    skipped: int
    failed: int
