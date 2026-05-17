from __future__ import annotations

import logging
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

import httpx

from motionbgs.config import AppConfig
from motionbgs.detail_pages import parse_detail_page
from motionbgs.downloader import download_mp4, sha256_file
from motionbgs.http import build_client, fetch_text
from motionbgs.list_pages import parse_list_page
from motionbgs.manifest import ManifestStore
from motionbgs.models import DownloadResult, ManifestRecord, ProgressState
from motionbgs.progress import ProgressStore

logger = logging.getLogger(__name__)
MAX_DOWNLOAD_ATTEMPTS = 3


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _matching_record_is_usable(record: ManifestRecord | None) -> bool:
    if record is None or not record.final_path or not record.sha256:
        return False

    path = Path(record.final_path)
    if not path.exists():
        return False

    return sha256_file(path) == record.sha256


def _record_failure(
    manifest: ManifestStore,
    *,
    detail_url: str,
    download_url: str,
    download_id: str,
    tag_slug: str,
    message: str,
) -> None:
    manifest.upsert(
        ManifestRecord(
            detail_url=detail_url,
            download_url=download_url,
            download_id=download_id,
            tag_slug=tag_slug,
            final_path="",
            sha256="",
            file_size=0,
            status="failed",
            downloaded_at=_utc_now(),
            error_message=message,
        )
    )


def run(
    config: AppConfig,
    *,
    client: httpx.Client | None = None,
    manifest: ManifestStore | None = None,
    progress: ProgressStore | None = None,
    sleeper: Callable[[float], None] = time.sleep,
    downloader: Callable[..., DownloadResult] = download_mp4,
) -> int:
    config.download_root.mkdir(parents=True, exist_ok=True)
    config.state_dir.mkdir(parents=True, exist_ok=True)

    own_client = client is None
    client = client or build_client(config.timeout)
    manifest = manifest or ManifestStore(config.state_dir / "manifest.db")
    progress = progress or ProgressStore(config.state_dir / "progress.json")

    current_page_url = config.start_url
    resume_offset = 0
    pages_processed = 0
    effective_max_pages = config.max_pages
    use_resume = config.resume

    if config.fresh_pages is not None:
        effective_max_pages = config.fresh_pages
        use_resume = False
        logger.info(
            "fresh-pages mode enabled: fresh_pages=%s, resume disabled, starting from first page",
            config.fresh_pages,
        )

    if use_resume:
        saved_state = progress.load()
        if saved_state is not None and saved_state.current_list_url:
            current_page_url = saved_state.current_list_url
            resume_offset = saved_state.current_detail_index

    try:
        while current_page_url:
            if effective_max_pages is not None and pages_processed >= effective_max_pages:
                break

            logger.info("processing list page %s", current_page_url)
            list_html = fetch_text(client, current_page_url)
            page = parse_list_page(current_page_url, list_html)

            for index, detail_url in enumerate(page.detail_urls):
                if index < resume_offset:
                    continue

                progress.save(
                    ProgressState(
                        current_list_url=current_page_url,
                        current_detail_index=index,
                        updated_at=_utc_now(),
                    )
                )

                detail_html = fetch_text(client, detail_url)
                detail = parse_detail_page(detail_url, detail_html)

                if detail.download_url is None or detail.download_id is None:
                    _record_failure(
                        manifest,
                        detail_url=detail.detail_url,
                        download_url="",
                        download_id="",
                        tag_slug=config.target_tag_slug,
                        message="missing 4k download link",
                    )
                    logger.warning("missing 4k link on %s", detail.detail_url)
                    sleeper(config.delay_seconds)
                    continue

                existing = manifest.find(detail_url=detail.detail_url, download_id=detail.download_id)
                if _matching_record_is_usable(existing):
                    logger.info("skipping previously downloaded file for %s", detail.detail_url)
                    sleeper(config.delay_seconds)
                    continue

                if config.dry_run:
                    logger.info("dry-run: parsed %s", detail.detail_url)
                    sleeper(config.delay_seconds)
                    continue

                for attempt in range(1, MAX_DOWNLOAD_ATTEMPTS + 1):
                    try:
                        result = downloader(
                            client=client,
                            download_url=detail.download_url,
                            output_dir=config.download_root / config.target_tag_slug,
                            download_id=detail.download_id,
                        )
                    except Exception as error:
                        logger.warning(
                            "download attempt %s/%s failed for %s: %s",
                            attempt,
                            MAX_DOWNLOAD_ATTEMPTS,
                            detail.detail_url,
                            error,
                        )
                        if attempt == MAX_DOWNLOAD_ATTEMPTS:
                            _record_failure(
                                manifest,
                                detail_url=detail.detail_url,
                                download_url=detail.download_url,
                                download_id=detail.download_id,
                                tag_slug=config.target_tag_slug,
                                message=str(error),
                            )
                            break
                        sleeper(config.delay_seconds * attempt)
                    else:
                        manifest.upsert(
                            ManifestRecord(
                                detail_url=detail.detail_url,
                                download_url=detail.download_url,
                                download_id=detail.download_id,
                                tag_slug=config.target_tag_slug,
                                final_path=str(result.final_path),
                                sha256=result.sha256,
                                file_size=result.file_size,
                                status="completed",
                                downloaded_at=_utc_now(),
                                error_message=None,
                            )
                        )
                        logger.info("downloaded %s -> %s", detail.detail_url, result.final_path)
                        break

                sleeper(config.delay_seconds)

            pages_processed += 1
            current_page_url = page.next_page_url
            resume_offset = 0
            if current_page_url:
                progress.save(
                    ProgressState(
                        current_list_url=current_page_url,
                        current_detail_index=0,
                        updated_at=_utc_now(),
                    )
                )

        return 0
    finally:
        if own_client:
            client.close()
