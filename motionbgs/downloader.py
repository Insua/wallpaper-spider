from __future__ import annotations

import hashlib
import re
from pathlib import Path

import httpx

from motionbgs.models import DownloadResult
from motionbgs.naming import normalize_server_filename, uniquify_filename

FILENAME_RE = re.compile(r'filename="?([^";]+)"?')


def extract_server_filename(content_disposition: str | None) -> str:
    if not content_disposition:
        return "download.mp4"

    match = FILENAME_RE.search(content_disposition)
    return match.group(1) if match else "download.mp4"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_mp4(
    *,
    client: httpx.Client,
    download_url: str,
    output_dir: Path,
    download_id: str,
) -> DownloadResult:
    output_dir.mkdir(parents=True, exist_ok=True)

    with client.stream("GET", download_url) as response:
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        if not content_type.startswith("video/mp4"):
            raise ValueError(f"Expected video/mp4 response, got {content_type!r}")

        server_filename = extract_server_filename(response.headers.get("content-disposition"))
        normalized_name = normalize_server_filename(server_filename)
        existing_names = {path.name for path in output_dir.glob("*.mp4")}
        final_name = uniquify_filename(normalized_name, download_id, existing_names)
        final_path = output_dir / final_name
        temp_path = output_dir / f"{final_path.stem}.part"

        with temp_path.open("wb") as handle:
            for chunk in response.iter_bytes():
                if chunk:
                    handle.write(chunk)

    final_path = temp_path.replace(final_path)
    return DownloadResult(
        final_path=final_path,
        sha256=sha256_file(final_path),
        file_size=final_path.stat().st_size,
        server_filename=server_filename,
    )
