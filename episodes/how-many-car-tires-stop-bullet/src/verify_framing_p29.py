#!/usr/bin/env python3
"""verify_framing_p29.py — Pure-Python Framing, Ray-Lock, Rewind Clearance & Pat-NDC Gate for S3-29 (<= 85L)."""
from __future__ import annotations

import math, sys
from pathlib import Path

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p29_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402
from studio_wave4_qa import verify_wave4_contract  # noqa: E402


def _check_p29_invariants() -> list[str]:
    errs: list[str] = []
    # 1. Beat 1B/1C (f107..347): full Act-1 tire above subtitle (NDC Y >= -0.46) & ZERO f184 jump glitch!
    for fr in (107, 120, 152, 184, 185, 345):
        loc, tgt, lens, _, _, roll = C.camera_pose_at(float(fr))
        box = QA.check_aabb_8corners((-0.34, 0.1375, 0.51), (0.34, 0.3625, 1.19), loc, tgt, lens, roll, max_abs_x=0.84, min_y=-0.46, max_y=0.84, min_depth=0.20, sensor_h_mm=36.0, sensor_w_mm=20.25)
        if not box["passed"]: errs.append(f"Beat1B/1C f={fr}: Act1 tire {box['violations']} (minY={box['min_y']:+.2f})")
    p183, p184, p185 = (C.camera_pose_at(float(fr))[0] for fr in (183, 184, 185))
    if max(math.dist(p183, p184), math.dist(p184, p185)) > 0.03:
        errs.append(f"Beat1B/1C f=184 jump glitch: d183_184={math.dist(p183, p184):.3f}m d184_185={math.dist(p184, p185):.3f}m")

    # 2. Beat 2 Rewind (f348..395, incl f368): >= 0.50m lateral clearance outside Act-1 tire outer X=0.34m
    min_rw_clr = min(C.camera_pose_at(float(fr))[0][0] - C.TIRE_RAD for fr in range(348, 396))
    if min_rw_clr < 0.50: errs.append(f"Beat2 Rewind: min lateral tire clearance {min_rw_clr:.3f}m < 0.50m")

    # 3. Beat 3 Dropping Tires: T1 starts <= 0.15m above rack (ZERO ceiling hover!); T2/T3 start above frustum & Tire #3 clears Hero face!
    t1_h = C.tire_stack_z_at(0, 396.0) - C.Z_LINE
    if t1_h > 0.155: errs.append(f"Beat3 Tire1 f=396: drop height {t1_h:.3f}m > 0.15m (ceiling hover!)")
    for ti in (1, 2):
        f_pre = max(396, C.tire_stack_vis_start(ti) - 1)
        loc, tgt, lens, _, _, roll = C.camera_pose_at(float(f_pre))
        ctr = C.STACK_TIRE_CENTERS[ti]
        _, ty, _ = QA.project_world_to_ndc((ctr[0], ctr[1], C.tire_stack_z_at(ti, float(f_pre)) - C.TIRE_RAD), loc, tgt, lens, roll, 36.0, 20.25)
        if ty < 1.05: errs.append(f"Beat3 Tire{ti + 1} f={f_pre}: waiting tire bottom NDC Y={ty:+.2f} < 1.05 (visible hover!)")
    for fr in (465, 480, 485, 492):
        loc, tgt, lens, _, _, roll = C.camera_pose_at(float(fr))
        tx, _, _ = QA.project_world_to_ndc((0.0, 1.34, C.tire_stack_z_at(2, float(fr))), loc, tgt, lens, roll, 36.0, 20.25)
        hx, _, _ = QA.project_world_to_ndc(C.HERO_EYES_WORLD, loc, tgt, lens, roll, 36.0, 20.25)
        if abs(hx - tx) < 0.25: errs.append(f"Beat3 f={fr}: Tire3 NDC_X={tx:+.2f} overlaps Hero face NDC_X={hx:+.2f}")

    # 4. Beat 4B/4C/4D: 3 genuinely distinct camera angles across f564..1122 (azimuth jumps >= 25deg at cuts 734->735 & 930->931!)
    def _az(fr: int) -> float:
        l, t, *_ = C.camera_pose_at(float(fr)); return math.degrees(math.atan2(l[1] - t[1], l[0] - t[0]))
    if abs(_az(735) - _az(734)) < 25.0 or abs(_az(931) - _az(930)) < 25.0:
        errs.append(f"Beat4 Cutaway angles too similar: az(734)={_az(734):.1f} az(735)={_az(735):.1f} az(930)={_az(930):.1f} az(931)={_az(931):.1f}")

    # 5. Beat 5A Pat Contact & Left Hand: HERO_PAT_TARGET inside |NDC X| <= 0.78 & left hand unclipped |NDC X| <= 0.84 across f1123..1215!
    for fr in (1123, 1145, 1170, 1200, 1215):
        loc, tgt, lens, _, _, roll = C.camera_pose_at(float(fr))
        px, py, pd = QA.project_world_to_ndc(C.HERO_PAT_TARGET, loc, tgt, lens, roll, 36.0, 20.25)
        lx, _, _ = QA.project_world_to_ndc((0.74, 1.88, 0.96), loc, tgt, lens, roll, 36.0, 20.25)
        if abs(px) > 0.78 or py < -0.50 or pd < 0.20:
            errs.append(f"Beat5A f={fr}: pat target NDC=({px:+.2f},{py:+.2f},d={pd:.2f}) out of safe bounds")
        if abs(lx) > 0.84:
            errs.append(f"Beat5A f={fr}: hero left hand NDC_X={lx:+.2f} > 0.84 (edge clip!)")
    print(f"[S3-29 Invariants {'PASS' if not errs else f'FAIL({len(errs)})'}] rw_clr={min_rw_clr:.3f}m t1_h={t1_h:.2f}m hero_x={C.HERO_POS[0]:+.2f}m")
    for e in errs: print(f"  [FAIL] {e}")
    return errs


def main() -> int:
    rep = verify_wave4_contract(C, verbose=True)
    if rep["warnings"]:
        for w in rep["warnings"]: print(f"  [WARN] {w}")
    extra = _check_p29_invariants()
    return 0 if (rep["passed"] and not extra) else 1


if __name__ == "__main__":
    raise SystemExit(main())
