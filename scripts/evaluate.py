from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from clinical_agent_eval.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
