"""verify_framing_p28.py — Pure-Python <0.2s Framing, Ray-Alignment & QA Coverage Gate for S3-28 (<= 50L)."""
from __future__ import annotations

import sys
from pathlib import Path

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p28_contract as C  # noqa: E402
from studio_wave4_qa import verify_wave4_contract  # noqa: E402


def main() -> int:
    rep = verify_wave4_contract(C, verbose=True)
    if rep["warnings"]:
        for w in rep["warnings"][:8]:
            print(f"  [WARN] {w}")
    return 0 if rep["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
