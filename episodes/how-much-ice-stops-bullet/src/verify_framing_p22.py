"""verify_framing_p22.py — Pure-Python Day-1 V7 Framing, Collinear Ray & QA Gate for S3-22 (<= 50L)."""
from __future__ import annotations

import sys
from pathlib import Path

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p22_contract as C  # noqa: E402
from studio_wave4_qa import verify_wave4_contract  # noqa: E402


def main() -> int:
    rep = verify_wave4_contract(C, verbose=True)
    if rep["warnings"]:
        for w in rep["warnings"][:8]:
            print(f"  [WARN] {w}")
    assert C.TOTAL_FRAMES == 1284 and C.EV["headshot_fire"] == 1209
    assert C.EV["bgm_silence_start"] == 1047 and C.EV["bgm_resume"] == 1065
    assert C.STACK_DROP_FRAME == C.TOTAL_FRAMES + 5
    return 0 if rep["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
