from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

DEFAULT_START_URL = "https://motionbgs.com/tag:anime/"
DEFAULT_TARGET_LIBRARY = Path("/home/insua/data/work/soft/live-wallpaper/mp4")


@dataclass(frozen=True)
class AppConfig:
    command: str = "download"
    start_url: str = DEFAULT_START_URL
    download_root: Path = Path("data/downloads")
    state_dir: Path = Path("data/state")
    delay_seconds: float = 2.0
    timeout: float = 30.0
    max_pages: int | None = None
    resume: bool = True
    dry_run: bool = False
    fresh_pages: int | None = None

    @property
    def target_tag_slug(self) -> str:
        return extract_tag_slug(self.start_url)


@dataclass(frozen=True)
class LocalSyncCommandConfig:
    command: str = "sync-local-library"
    source_root: Path = Path("data/downloads")
    target_root: Path = DEFAULT_TARGET_LIBRARY


CommandConfig = AppConfig | LocalSyncCommandConfig


def extract_tag_slug(start_url: str) -> str:
    path = urlparse(start_url).path.strip("/")
    if not path.startswith("tag:"):
        raise ValueError(f"Unsupported start URL: {start_url}")

    first_segment = path.split("/")[0]
    return first_segment.removeprefix("tag:")


def parse_args(argv: list[str] | None = None) -> CommandConfig:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)

    download_parser = subparsers.add_parser("download")
    download_parser.add_argument("--start-url", default=DEFAULT_START_URL)
    download_parser.add_argument("--download-root", type=Path, default=Path("data/downloads"))
    download_parser.add_argument("--state-dir", type=Path, default=Path("data/state"))
    download_parser.add_argument("--delay-seconds", type=float, default=2.0)
    download_parser.add_argument("--timeout", type=float, default=30.0)
    download_parser.add_argument("--max-pages", type=int)
    download_parser.add_argument("--dry-run", action="store_true")
    download_parser.add_argument("--fresh-pages", type=int)

    resume_group = download_parser.add_mutually_exclusive_group()
    resume_group.add_argument("--resume", dest="resume", action="store_true", default=True)
    resume_group.add_argument("--no-resume", dest="resume", action="store_false")

    sync_parser = subparsers.add_parser("sync-local-library")
    sync_parser.add_argument("--source-root", type=Path, default=Path("data/downloads"))
    sync_parser.add_argument("--target-root", type=Path, default=DEFAULT_TARGET_LIBRARY)

    args = parser.parse_args(argv)
    if args.command == "download":
        return AppConfig(
            start_url=args.start_url,
            download_root=args.download_root,
            state_dir=args.state_dir,
            delay_seconds=args.delay_seconds,
            timeout=args.timeout,
            max_pages=args.max_pages,
            resume=args.resume,
            dry_run=args.dry_run,
            fresh_pages=args.fresh_pages,
        )

    return LocalSyncCommandConfig(
        source_root=args.source_root,
        target_root=args.target_root,
    )
