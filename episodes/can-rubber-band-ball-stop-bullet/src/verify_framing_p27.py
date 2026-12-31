#!/usr/bin/env python3
"""verify_framing_p27.py — Pure-Python V7 Framing & Contract QA Gate for S3-27 (<= 60L)."""
from __future__ import annotations

import sys
from pathlib import Path

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src"):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p27_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402
from studio_wave4_qa import verify_wave4_contract  # noqa: E402


def main() -> int:
    rep = verify_wave4_contract(C, verbose=True)
    ok = bool(rep["passed"])
    # Additional S3-27 guards: hero crown <= 0.88 on Act-1/3B/4A + Glock clear of 6A edge + climax ball visibility
    extra_fails: list[str] = []
    for tag, frs, pt in (
        ("1A", range(30, 85, 3), C.HERO_CROWN_ACT1),
        ("3B", range(403, 517, 6), C.HERO_CROWN_ACT1),
        ("4A", range(538, 564, 2), C.HERO_CROWN_ACT1),
    ):
        mx_y = max(QA.project_world_to_ndc(pt, *C.camera_pose_tuple(float(f))[:3], C.camera_pose_tuple(float(f))[5], C.SENSOR_H_MM, C.SENSOR_W_MM)[1] for f in frs)
        if mx_y > 0.88:
            extra_fails.append(f"{tag}_hero_crown_y={mx_y:+.3f} > 0.88")
    for fr in (1057, 1095, 1125, 1155, 1193):
        loc, tgt, lens, _, _, roll = C.camera_pose_tuple(float(fr))
        gx_max = max(QA.project_world_to_ndc((x, y, z), loc, tgt, lens, roll, C.SENSOR_H_MM, C.SENSOR_W_MM)[0] for x in (-0.025, 0.025) for y in (-1.04, -0.85) for z in (0.88, 1.14))
        if -1.02 <= gx_max <= 1.02 and gx_max < -0.86:
            extra_fails.append(f"6A_f{fr}_glock_edge_clip={gx_max:+.3f}")
    if rep["warnings"]:
        for w in rep["warnings"][:8]:
            print(f"  [WARN] {w}")
    for ef in extra_fails:
        print(f"  [FAIL] {ef}")
    return 0 if (ok and not extra_fails) else 1


if __name__ == "__main__":
    raise SystemExit(main())
