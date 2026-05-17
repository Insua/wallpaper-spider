import hashlib
from datetime import datetime, timezone
from pathlib import Path

import httpx

from motionbgs.config import AppConfig
from motionbgs.manifest import ManifestStore
from motionbgs.models import DownloadResult, ManifestRecord, ProgressState
from motionbgs.progress import ProgressStore
from motionbgs.runner import run

LIST_HTML = """
<html>
  <body>
    <a href="/first-wallpaper">first</a>
    <a href="/tag:anime/2/">Next</a>
  </body>
</html>
"""

DETAIL_HTML = """
<html>
  <body>
    <h1>First Wallpaper</h1>
    <a href="/tag:anime/">Anime</a>
    <a href="/dl/4k/9450/">4K Wallpaper</a>
  </body>
</html>
"""


def build_client() -> httpx.Client:
    html_map = {
        "/tag:anime/": LIST_HTML,
        "/first-wallpaper": DETAIL_HTML,
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=html_map[request.url.path])

    return httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="https://motionbgs.com",
        follow_redirects=True,
    )


def test_run_dry_run_never_calls_downloader(tmp_path: Path) -> None:
    manifest = ManifestStore(tmp_path / "state" / "manifest.db")
    progress = ProgressStore(tmp_path / "state" / "progress.json")
    config = AppConfig(
        download_root=tmp_path / "downloads",
        state_dir=tmp_path / "state",
        dry_run=True,
        max_pages=1,
        delay_seconds=0.0,
    )

    def fail_downloader(**_: object) -> DownloadResult:
        raise AssertionError("downloader should not be called during dry run")

    exit_code = run(
        config,
        client=build_client(),
        manifest=manifest,
        progress=progress,
        sleeper=lambda _: None,
        downloader=fail_downloader,
    )

    assert exit_code == 0
    assert list((tmp_path / "downloads").rglob("*.mp4")) == []
    loaded = progress.load()
    assert loaded is not None
    assert loaded.current_list_url == "https://motionbgs.com/tag:anime/2/"
    assert loaded.current_detail_index == 0


def test_run_skips_when_manifest_hash_matches(tmp_path: Path) -> None:
    video_dir = tmp_path / "downloads" / "anime"
    video_dir.mkdir(parents=True)
    final_path = video_dir / "first-wallpaper.mp4"
    final_path.write_bytes(b"already-there")
    file_hash = hashlib.sha256(b"already-there").hexdigest()

    manifest = ManifestStore(tmp_path / "state" / "manifest.db")
    manifest.upsert(
        ManifestRecord(
            detail_url="https://motionbgs.com/first-wallpaper",
            download_url="https://motionbgs.com/dl/4k/9450/",
            download_id="9450",
            tag_slug="anime",
            final_path=str(final_path),
            sha256=file_hash,
            file_size=len(b"already-there"),
            status="completed",
            downloaded_at=datetime.now(timezone.utc).isoformat(),
            error_message=None,
        )
    )
    progress = ProgressStore(tmp_path / "state" / "progress.json")
    config = AppConfig(
        download_root=tmp_path / "downloads",
        state_dir=tmp_path / "state",
        max_pages=1,
        delay_seconds=0.0,
    )

    def fail_downloader(**_: object) -> DownloadResult:
        raise AssertionError("downloader should not run when the local hash matches")

    exit_code = run(
        config,
        client=build_client(),
        manifest=manifest,
        progress=progress,
        sleeper=lambda _: None,
        downloader=fail_downloader,
    )

    assert exit_code == 0


def test_run_records_failures_and_continues_to_later_items(tmp_path: Path) -> None:
    manifest = ManifestStore(tmp_path / "state" / "manifest.db")
    progress = ProgressStore(tmp_path / "state" / "progress.json")
    config = AppConfig(
        download_root=tmp_path / "downloads",
        state_dir=tmp_path / "state",
        max_pages=1,
        delay_seconds=0.0,
    )

    html_map = {
        "/tag:anime/": '<a href="/always-fails">fail</a><a href="/works">works</a>',
        "/always-fails": '<h1>Always Fails</h1><a href="/tag:anime/">Anime</a><a href="/dl/4k/1111/">4K Wallpaper</a>',
        "/works": '<h1>Works</h1><a href="/tag:anime/">Anime</a><a href="/dl/4k/2222/">4K Wallpaper</a>',
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=html_map[request.url.path])

    client = httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="https://motionbgs.com",
        follow_redirects=True,
    )

    attempts: dict[str, int] = {"1111": 0, "2222": 0}

    def fake_downloader(**kwargs: object) -> DownloadResult:
        download_url = str(kwargs["download_url"])
        if download_url.endswith("/1111/"):
            attempts["1111"] += 1
            raise RuntimeError("temporary download failure")

        attempts["2222"] += 1
        path = tmp_path / "downloads" / "anime" / "works.mp4"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"works")
        return DownloadResult(
            final_path=path,
            sha256=hashlib.sha256(b"works").hexdigest(),
            file_size=len(b"works"),
            server_filename="works.3840x2160.mp4",
        )

    exit_code = run(
        config,
        client=client,
        manifest=manifest,
        progress=progress,
        sleeper=lambda _: None,
        downloader=fake_downloader,
    )

    failed_record = manifest.find(
        detail_url="https://motionbgs.com/always-fails",
        download_id="1111",
    )
    success_record = manifest.find(
        detail_url="https://motionbgs.com/works",
        download_id="2222",
    )

    assert exit_code == 0
    assert attempts == {"1111": 3, "2222": 1}
    assert failed_record is not None and failed_record.status == "failed"
    assert success_record is not None and success_record.status == "completed"


def test_run_fresh_pages_ignores_saved_progress(tmp_path: Path) -> None:
    manifest = ManifestStore(tmp_path / "state" / "manifest.db")
    progress = ProgressStore(tmp_path / "state" / "progress.json")
    progress.save(
        ProgressState(
            current_list_url="https://motionbgs.com/tag:anime/3/",
            current_detail_index=99,
            updated_at="2026-05-17T09:00:00+00:00",
        )
    )
    config = AppConfig(
        download_root=tmp_path / "downloads",
        state_dir=tmp_path / "state",
        delay_seconds=0.0,
        dry_run=True,
        fresh_pages=1,
    )

    seen_list_paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_list_paths.append(request.url.path)
        if request.url.path == "/tag:anime/":
            return httpx.Response(200, text='<a href="/first-wallpaper">first</a><a href="/tag:anime/2/">Next</a>')
        if request.url.path == "/first-wallpaper":
            return httpx.Response(200, text='<h1>First Wallpaper</h1><a href="/tag:anime/">Anime</a><a href="/dl/4k/9450/">4K Wallpaper</a>')
        raise AssertionError(f"unexpected path: {request.url.path}")

    client = httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="https://motionbgs.com",
        follow_redirects=True,
    )

    exit_code = run(
        config,
        client=client,
        manifest=manifest,
        progress=progress,
        sleeper=lambda _: None,
    )

    assert exit_code == 0
    assert seen_list_paths[0] == "/tag:anime/"


def test_run_fresh_pages_limits_processing_to_requested_page_count(tmp_path: Path) -> None:
    manifest = ManifestStore(tmp_path / "state" / "manifest.db")
    progress = ProgressStore(tmp_path / "state" / "progress.json")
    config = AppConfig(
        download_root=tmp_path / "downloads",
        state_dir=tmp_path / "state",
        delay_seconds=0.0,
        dry_run=True,
        fresh_pages=2,
    )

    seen_list_paths: list[str] = []
    html_map = {
        "/tag:anime/": '<a href="/one">one</a><a href="/tag:anime/2/">Next</a>',
        "/tag:anime/2/": '<a href="/two">two</a><a href="/tag:anime/3/">Next</a>',
        "/one": '<h1>One</h1><a href="/tag:anime/">Anime</a><a href="/dl/4k/1/">4K Wallpaper</a>',
        "/two": '<h1>Two</h1><a href="/tag:anime/">Anime</a><a href="/dl/4k/2/">4K Wallpaper</a>',
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.startswith("/tag:anime"):
            seen_list_paths.append(request.url.path)
        return httpx.Response(200, text=html_map[request.url.path])

    client = httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="https://motionbgs.com",
        follow_redirects=True,
    )

    exit_code = run(
        config,
        client=client,
        manifest=manifest,
        progress=progress,
        sleeper=lambda _: None,
    )

    assert exit_code == 0
    assert seen_list_paths == ["/tag:anime/", "/tag:anime/2/"]
