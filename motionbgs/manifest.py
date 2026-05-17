from __future__ import annotations

import sqlite3
from pathlib import Path

from motionbgs.models import ManifestRecord


class ManifestStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS manifest (
                    detail_url TEXT PRIMARY KEY,
                    download_url TEXT NOT NULL,
                    download_id TEXT NOT NULL,
                    tag_slug TEXT NOT NULL,
                    final_path TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    file_size INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    downloaded_at TEXT NOT NULL,
                    error_message TEXT
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_manifest_download_id ON manifest(download_id)"
            )

    def upsert(self, record: ManifestRecord) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO manifest (
                    detail_url,
                    download_url,
                    download_id,
                    tag_slug,
                    final_path,
                    sha256,
                    file_size,
                    status,
                    downloaded_at,
                    error_message
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(detail_url) DO UPDATE SET
                    download_url=excluded.download_url,
                    download_id=excluded.download_id,
                    tag_slug=excluded.tag_slug,
                    final_path=excluded.final_path,
                    sha256=excluded.sha256,
                    file_size=excluded.file_size,
                    status=excluded.status,
                    downloaded_at=excluded.downloaded_at,
                    error_message=excluded.error_message
                """,
                (
                    record.detail_url,
                    record.download_url,
                    record.download_id,
                    record.tag_slug,
                    record.final_path,
                    record.sha256,
                    record.file_size,
                    record.status,
                    record.downloaded_at,
                    record.error_message,
                ),
            )

    def find(self, *, detail_url: str, download_id: str | None = None) -> ManifestRecord | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT detail_url, download_url, download_id, tag_slug, final_path, sha256,
                       file_size, status, downloaded_at, error_message
                FROM manifest
                WHERE detail_url = ? OR (? IS NOT NULL AND download_id = ?)
                ORDER BY detail_url = ? DESC
                LIMIT 1
                """,
                (detail_url, download_id, download_id, detail_url),
            ).fetchone()

        if row is None:
            return None

        return ManifestRecord(*row)
