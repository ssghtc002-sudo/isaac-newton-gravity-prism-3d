#!/usr/bin/env python3
"""verify_framing_p26.py — Zero-bpy S3-26 Contract, Collinear Ray, Subtitle Clearance & Climax Payoff Gate (<= 75L)."""
from __future__ import annotations

import sys
from pathlib import Path

_EP_SRC = Path(__file__).resolve().parent
_STUDIO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_STUDIO_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import p26_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402
from studio_wave4_qa import verify_wave4_contract  # noqa: E402


def _proj(pt: tuple[float, float, float], fr: int) -> tuple[float, float, float]:
    loc, tgt, lens, _fs, _foc, roll = C.camera_pose_at(float(fr))
    return QA.project_world_to_ndc(pt, loc, tgt, lens, roll, C.SENSOR_H_MM, C.SENSOR_W_MM)


def main() -> int:
    rep = verify_wave4_contract(C, verbose=True)
    p26_issues: list[str] = []

    # 1. Cutaway subtitle clearance gate (f=577..972, esp. sub_frame_0720): brass mount base MUST stay ABOVE subtitles!
    for fr in (577, 650, 720, 768, 840, 920):
        _, by, bd = _proj((0.0, C.Y_DIAMOND_2, C.Z_VELVET_TOP), fr)
        _, ty, _ = _proj((0.0, C.Y_DIAMOND_2, C.DIAMOND2_POS[2] + 0.33 * C.DIAMOND2_RAD), fr)
        if bd <= 0.08 or by < -0.44:
            p26_issues.append(f"f={fr}: cutaway mount base NDC Y={by:+.3f} < -0.44 (risks subtitle overlap!)")
        if ty > 0.62:
            p26_issues.append(f"f={fr}: cutaway diamond crown NDC Y={ty:+.3f} > +0.62")

    # 2. Stacked diamonds horizontal safety gate (f=450..530): ZERO left-edge clipping!
    for fr in (450, 464, 500, 530):
        for tag, pt in (("D1", C.DIAMOND1_POS), ("D2", C.diamond2_pos_at(float(fr)))):
            px, py, pd = _proj(pt, fr)
            if pd <= 0.12 or abs(px) > 0.80:
                p26_issues.append(f"f={fr}: {tag} NDC X={px:+.3f} exceeds |0.80| (left/right edge clip!)")

    # 4. Rewind hero-head clearance (>=0.65m) & f=600 left-pedestal unclipped checks
    import math
    for fr in (363, 368, 375, 390):
        loc_r = C.camera_pose_at(float(fr))[0]
        if (dh := math.dist(loc_r, C.HERO_FOREHEAD_WORLD)) < 0.65:
            p26_issues.append(f"f={fr}: rewind cam too close to hero head ({dh:.3f}m < 0.65m!)")
    for fr in (577, 600, 650):
        d1x, _, d1d = _proj(C.DIAMOND1_POS, fr)
        if d1d <= 0.10 or abs(d1x) > 0.72:
            p26_issues.append(f"f={fr}: cutaway D1 pedestal NDC X={d1x:+.3f} exceeds |0.72|!")

    # 3. Climax payoff gate (f=1185..1260): shattered pedestal clearly visible in lower FG + forehead upper center!
    for fr in (1185, 1193, 1200, 1260):
        px, py, pd = _proj((0.0, C.Y_DIAMOND_2, C.Z_VELVET_TOP + 0.035), fr)
        fx, fy, _ = _proj(C.HERO_FOREHEAD_WORLD, fr)
        _, cy, _ = _proj(C.HERO_CROWN_WORLD, fr)
        if pd <= 0.12 or abs(px) > 0.80 or not (-0.82 <= py <= -0.10):
            p26_issues.append(f"f={fr}: climax pedestal payoff NDC=({px:+.2f},{py:+.2f},d={pd:.2f}) outside lower FG!")
        if not (0.05 <= fy <= 0.58) or cy > 0.84:
            p26_issues.append(f"f={fr}: climax forehead/crown NDC Y=({fy:+.2f},{cy:+.2f}) unsafe!")

    d2_base_720 = _proj((0.0, C.Y_DIAMOND_2, C.Z_VELVET_TOP), 720)
    d2_top_720 = _proj((0.0, C.Y_DIAMOND_2, C.DIAMOND2_POS[2] + 0.33 * C.DIAMOND2_RAD), 720)
    d1_450 = _proj(C.DIAMOND1_POS, 450)
    ped_1200 = _proj((0.0, C.Y_DIAMOND_2, C.Z_VELVET_TOP + 0.035), 1200)
    fh_1200 = _proj(C.HERO_FOREHEAD_WORLD, 1200)
    print(
        f"[S3-26 Custom Gates {'PASS' if not p26_issues else f'FAIL({len(p26_issues)})'}] "
        f"f720_mountY=[{d2_base_720[1]:+.2f}..{d2_top_720[1]:+.2f}] "
        f"f450_D1X={d1_450[0]:+.2f} f1200_ped=({ped_1200[0]:+.2f},{ped_1200[1]:+.2f}) "
        f"f1200_fh=({fh_1200[0]:+.2f},{fh_1200[1]:+.2f})"
    )
    for it in p26_issues:
        print(f"  [P26 FAIL] {it}")
    if rep["warnings"]:
        for w in rep["warnings"][:8]:
            print(f"  [WARN] {w}")
    return 0 if (rep["passed"] and not p26_issues) else 1


if __name__ == "__main__":
    raise SystemExit(main())
