"""Fail when a source module exceeds the line budget."""

import subprocess
import sys
from pathlib import Path

MAX_LINES = 300
SUFFIXES = {".py", ".ts", ".tsx", ".css"}


def main() -> int:
    tracked = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    too_long = []
    for name in tracked:
        path = Path(name)
        if path.suffix in SUFFIXES and path.is_file():
            count = len(path.read_text(encoding="utf-8").splitlines())
            if count > MAX_LINES:
                too_long.append(f"{name}: {count} lines (max {MAX_LINES})")
    print("\n".join(too_long) or f"All modules within {MAX_LINES} lines.")  # noqa: T201
    return 1 if too_long else 0


if __name__ == "__main__":
    sys.exit(main())
