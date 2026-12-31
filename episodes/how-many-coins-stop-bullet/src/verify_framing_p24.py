#!/usr/bin/env python3
"""verify_framing_p24.py — Pure-Python V7 Framing, Ray Alignment & Contract Gate for S3-24 (<= 50L)."""
from __future__ import annotations

import sys
from pathlib import Path

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p24_contract as C  # noqa: E402
from studio_wave4_qa import verify_wave4_contract  # noqa: E402


def main() -> int:
    rep = verify_wave4_contract(C, verbose=True)
    extra: list[str] = []
    if C.TOTAL_FRAMES != 1236:
        extra.append(f"TOTAL_FRAMES={C.TOTAL_FRAMES} != 1236")
    if C.EV.get("headshot_fire") != 1164:
        extra.append(f"headshot_fire={C.EV.get('headshot_fire')} != 1164")
    if (C.EV.get("bgm_silence_start"), C.EV.get("bgm_resume")) != (989, 1007):
        extra.append("bgm_silence_window != 989..1007")
    if C.STACK_DROP_FRAME <= C.TOTAL_FRAMES:
        extra.append(f"STACK_DROP_FRAME={C.STACK_DROP_FRAME} <= {C.TOTAL_FRAMES}")
    if rep["metrics"]["act1_ray_err_mm"] > 0.1:
        extra.append(f"act1_ray_err_mm={rep['metrics']['act1_ray_err_mm']} > 0.1mm")
    for err in extra:
        print(f"  [FAIL] {err}")
    return 0 if (rep["passed"] and not extra) else 1


if __name__ == "__main__":
    raise SystemExit(main())
