#!/usr/bin/env python3
"""Cross-platform launcher for Koffein-Intake."""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> None:
    project_root = Path(__file__).resolve().parent
    src_dir = project_root / "src"
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))

    from koffein_intake.main import cli

    cli()


if __name__ == "__main__":
    main()
