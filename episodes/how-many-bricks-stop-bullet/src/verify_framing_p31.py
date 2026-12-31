#!/usr/bin/env python3
"""verify_framing_p31.py — S3-31 Pure-Python V7 Wave-4 Framing, Collinear Ray & QA Gate (<= 50L)."""
from __future__ import annotations

import sys
from pathlib import Path

_EP_SRC = Path(__file__).resolve().parent
for _p in (str(_EP_SRC), str(_EP_SRC.parents[2] / "src"), "/opt/newton_repo/src"):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import p31_contract as C  # noqa: E402
from studio_wave4_qa import verify_wave4_contract  # noqa: E402


def main() -> int:
    rep = verify_wave4_contract(C, verbose=True)
    if rep["warnings"]:
        for w in rep["warnings"][:8]:
            print(f"  [WARN] {w}")
    return 0 if rep["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
