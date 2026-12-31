#!/usr/bin/env python3
"""verify_framing_p30.py — Pure-Python Day-1 V7 Wave-4 Framing, Ray & QA Gate for S3-30 (<= 50L)."""
from __future__ import annotations

import sys
from pathlib import Path

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p30_contract as C  # noqa: E402
import studio_wave4_qa  # noqa: E402


def main() -> int:
    rep = studio_wave4_qa.verify_wave4_contract(C, verbose=True)
    if rep["warnings"]:
        for w in rep["warnings"][:8]:
            print(f"  [WARN] {w}")
    return 0 if rep["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
