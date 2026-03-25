"""Marble solitaire — launch the GUI."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow `python3 main/main.py` from repo root
_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from GUI import run_app


def main() -> None:
    run_app()


if __name__ == "__main__":
    main()
