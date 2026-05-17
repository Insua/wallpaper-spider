from __future__ import annotations

from collections.abc import Sequence

from motionbgs.config import AppConfig, LocalSyncCommandConfig, parse_args
from motionbgs.local_sync import run_local_sync
from motionbgs.runner import run


def main(argv: Sequence[str] | None = None) -> int:
    config = parse_args(list(argv) if argv is not None else None)
    if isinstance(config, AppConfig):
        return run(config)
    if isinstance(config, LocalSyncCommandConfig):
        return run_local_sync(config)
    raise ValueError(f"Unsupported command config: {config!r}")


if __name__ == "__main__":
    raise SystemExit(main())
