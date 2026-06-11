from pathlib import Path

import main
from motionbgs.config import AppConfig, LocalSyncCommandConfig, extract_tag_slug, parse_args


def test_parse_args_download_subcommand_defaults() -> None:
    config = parse_args(["download"])

    assert isinstance(config, AppConfig)
    assert config.start_url == "https://motionbgs.com/tag:anime/"
    assert config.download_root == Path("data/downloads")
    assert config.state_dir == Path("data/state")
    assert config.delay_seconds == 2.0
    assert config.timeout == 30.0
    assert config.max_pages is None
    assert config.resume is True
    assert config.dry_run is False
    assert config.target_tag_slug == "anime"


def test_parse_args_download_subcommand_can_disable_resume_and_enable_dry_run() -> None:
    config = parse_args(["download", "--no-resume", "--dry-run", "--max-pages", "1"])

    assert isinstance(config, AppConfig)
    assert config.resume is False
    assert config.dry_run is True
    assert config.max_pages == 1


def test_parse_args_download_subcommand_accepts_fresh_pages() -> None:
    config = parse_args(["download", "--fresh-pages", "5"])

    assert isinstance(config, AppConfig)
    assert config.fresh_pages == 5


def test_parse_args_sync_local_library_subcommand_defaults() -> None:
    config = parse_args(["sync-local-library"])

    assert isinstance(config, LocalSyncCommandConfig)
    assert config.source_root == Path("data/downloads")
    assert config.target_root == Path("/home/insua/data/work/soft/live-wallpaper/mp4")


def test_parse_args_sync_local_library_subcommand_accepts_custom_roots() -> None:
    config = parse_args(
        ["sync-local-library", "--source-root", "/tmp/src", "--target-root", "/tmp/dst"]
    )

    assert isinstance(config, LocalSyncCommandConfig)
    assert config.source_root == Path("/tmp/src")
    assert config.target_root == Path("/tmp/dst")


def test_extract_tag_slug_from_start_url() -> None:
    assert extract_tag_slug("https://motionbgs.com/tag:anime/") == "anime"
    assert extract_tag_slug("https://motionbgs.com/tag:anime/2/") == "anime"


def test_main_routes_sync_subcommand(monkeypatch) -> None:
    called: list[LocalSyncCommandConfig] = []

    def fake_run_local_sync(config: LocalSyncCommandConfig) -> int:
        called.append(config)
        return 7

    monkeypatch.setattr(main, "run_local_sync", fake_run_local_sync)

    exit_code = main.main(["sync-local-library"])

    assert exit_code == 7
    assert len(called) == 1


def test_readme_mentions_all_three_commands() -> None:
    readme = Path("README.md").read_text(encoding="utf-8")

    assert "python main.py download" in readme
    assert "python main.py download --fresh-pages 5" in readme
    assert "python main.py sync-local-library" in readme
