#!/usr/bin/env python3
"""verify_framing.py — Pure-Python (`ZERO bpy`) 9:16 NDC & Hard DoF QA for `what-happens-plug-gun-barrel-mud` (<= 200 lines)."""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cinema_camera as CAM  # noqa: E402
import mudplug_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))
TGT_MAX_ABS_X, TGT_MIN_Y, TGT_MAX_Y = 0.45, -0.24, 0.60
CTR_MIN_Y, CTR_MAX_Y, MIN_DEPTH_M = -0.45, 0.72, 0.20


def _evaluate_frame(tag: str, f: int) -> dict[str, Any]:
    pose = CAM.camera_pose_at(float(f))
    loc, tgt = pose["loc"], pose["tgt"]
    lens, fstop, roll = float(pose["lens"]), float(pose["fstop"]), float(pose["roll_deg"])

    tx, ty, td = QA.project_world_to_ndc(tgt, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)
    a0, a1, ctr = CAM.hero_focus_aabb_at(float(f))
    cx, cy, cd = QA.project_world_to_ndc(ctr, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)

    corners = [(x, y, z) for x in (a0[0], a1[0]) for y in (a0[1], a1[1]) for z in (a0[2], a1[2])]
    proj = [QA.project_world_to_ndc(c, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM) for c in corners]
    min_x, max_x = min(p[0] for p in proj), max(p[0] for p in proj)
    min_y, max_y = min(p[1] for p in proj), max(p[1] for p in proj)
    min_d, max_d = min(p[2] for p in proj), max(p[2] for p in proj)

    failures: list[str] = []
    if abs(tx) > TGT_MAX_ABS_X:
        failures.append(f"tgt|X|={abs(tx):.3f}>{TGT_MAX_ABS_X}")
    if not (TGT_MIN_Y <= ty <= TGT_MAX_Y):
        failures.append(f"tgtY={ty:+.3f} not in [{TGT_MIN_Y},{TGT_MAX_Y}]")
    if td < MIN_DEPTH_M or min_d < MIN_DEPTH_M:
        failures.append(f"depth(tgt={td:.3f},min={min_d:.3f})<{MIN_DEPTH_M}")
    if cy < CTR_MIN_Y:
        failures.append(f"ctrY={cy:+.3f}<{CTR_MIN_Y} (subtitle zone)")
    if cy > CTR_MAX_Y:
        failures.append(f"ctrY={cy:+.3f}>{CTR_MAX_Y} (top crop)")
    if max(abs(min_x), abs(max_x)) > 0.84:
        failures.append(f"8-corner |NDC X|={max(abs(min_x), abs(max_x)):.3f}>0.84")
    if min_y < -0.45 or max_y > 0.72:
        failures.append(f"8-corner NDC Y=[{min_y:+.3f},{max_y:+.3f}] outside [-0.45,+0.72]")
    if float(loc[1]) >= 0.0:
        failures.append(f"180deg axis cam_y={loc[1]:+.3f}>=0")
    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=max(0.25, float(tgt[1]) + 0.05))
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}")

    # Hard thin-lens macro DoF sharpness gate (ZERO blurry barrel cutaways!)
    focus_d = max(0.25, math.dist(loc, tgt))
    span_m = max(0.04, max_d - min_d)
    dof = QA.audit_macro_dof_sharpness(focus_d, lens, fstop, span_m, min_coverage_ratio=0.75)
    if not dof["passed"]:
        failures.append(
            f"HARD_DOF fail: dof={dof['dof_m']*1000:.1f}mm vs span={span_m*1000:.1f}mm "
            f"(cov={dof['coverage']:.2f} @ {lens:.0f}mm f/{fstop:.1f} -> rec f/{dof['recommended_fstop']:.1f})"
        )

    return {
        "tag": tag, "frame": f, "tgt": (tx, ty, td), "ctr": (cx, cy, cd),
        "aabb_x": (min_x, max_x), "aabb_y": (min_y, max_y), "min_d": min_d,
        "fstop": fstop, "dof_cov": dof["coverage"], "passed": not failures, "failures": failures,
    }


def _verify_physics_invariants() -> list[str]:
    errs: list[str] = []
    # 1. Exact 300.0ms (18f) digital BGM silence right before banana-peel steel rupture
    sil_f = C.EV["bgm_resume"] - C.EV["bgm_silence_start"]
    if sil_f != 18:
        errs.append(f"BGM silence window {sil_f}f != 18f (300ms)")
    # 2. Cutaway MUST be 100% sealed in Beat 1 and Beat 4 (100% Cutaway Closure Law)
    for f_closed in (1, 54, 166, C.EV["cutaway_close"], 1385, 1500):
        cv = C.cutaway_state(float(f_closed))
        if cv > 1e-4:
            errs.append(f"cutaway={cv:.3f} != 0 at sealed frame f={f_closed}")
    # 3. Cutaway MUST be 100% open across Beats 2 & 3A/3B hero frames
    for f_open in (330, 565, 775, 960):
        cv = C.cutaway_state(float(f_open))
        if cv < 0.98:
            errs.append(f"cutaway={cv:.3f} < 0.98 at open cutaway hero frame f={f_open}")
    # 4. Ballistic state milestones: muzzle dip at f=54, air crush at f=565, collision at f=960, peel at f=1258
    if C.muzzle_dip_pitch_deg(54.0) > -16.0:
        errs.append(f"muzzle dip at f=54 too shallow: {C.muzzle_dip_pitch_deg(54.0):.1f} deg")
    if C.ballistic_state(565.0)["air_compress"] < 0.20:
        errs.append("air_compress < 0.20 at f=565")
    if C.ballistic_state(960.0)["collision_glow"] < 0.90:
        errs.append("collision_glow < 0.90 at f=960")
    if C.ballistic_state(1258.0)["peel_progress"] < 0.50:
        errs.append("peel_progress < 0.50 at f=1258")
    # 5. Physical "GOYAL S MO" receiver stencil readable inside Beat 1B (f=166)
    p1 = CAM.camera_pose_at(166.0)
    bx, by, bd = QA.project_world_to_ndc(C.BRAND_LOCAL_OFFSET, p1["loc"], p1["tgt"], p1["lens"], p1["roll_deg"], SENSOR_H_MM, SENSOR_W_MM)
    if abs(bx) > 0.78 or not (-0.42 <= by <= 0.68) or bd < 0.5:
        errs.append(f"f=166 brand stencil NDC=({bx:+.3f},{by:+.3f}) d={bd:.2f}m out of safe frame")
    # 5b. Beat 4A (f=1385) ruined banana-peeled muzzle centered hero focal subject (|NDC X| <= 0.35)
    p4a = CAM.camera_pose_at(1385.0)
    mx, my, md = QA.project_world_to_ndc((0.34, 0.0, C.BORE_Z), p4a["loc"], p4a["tgt"], p4a["lens"], p4a["roll_deg"], SENSOR_H_MM, SENSOR_W_MM)
    if abs(mx) > 0.35 or not (-0.25 <= my <= 0.45) or md < 0.5:
        errs.append(f"f=1385 peeled muzzle NDC=({mx:+.3f},{my:+.3f}) not centered hero")
    # 6. Startled operator head + polycarbonate safety shield framed cleanly at f=1500
    p4 = CAM.camera_pose_at(1500.0)
    ox, oy, od = QA.project_world_to_ndc((C.OPERATOR_POS[0], C.OPERATOR_POS[1], 1.56), p4["loc"], p4["tgt"], p4["lens"], p4["roll_deg"], SENSOR_H_MM, SENSOR_W_MM)
    sx, sy, sd = QA.project_world_to_ndc((C.SHIELD_X, 0.12, 1.05), p4["loc"], p4["tgt"], p4["lens"], p4["roll_deg"], SENSOR_H_MM, SENSOR_W_MM)
    if abs(ox) > 0.78 or not (-0.30 <= oy <= 0.65) or od < 1.0:
        errs.append(f"f=1500 operator head NDC=({ox:+.3f},{oy:+.3f}) out of safe frame")
    if abs(sx) > 0.80 or not (-0.42 <= sy <= 0.65) or sd < 1.0:
        errs.append(f"f=1500 safety shield NDC=({sx:+.3f},{sy:+.3f}) out of safe frame")
    return errs


def _collect_samples() -> list[tuple[str, int]]:
    out = [
        (f"{n}:{k}", f)
        for n, f0, f1 in C.SUBSHOTS
        for k, f in (("start", int(f0)), ("mid", (int(f0) + int(f1)) // 2), ("end", int(f1)))
    ]
    out.extend((f"QA_HERO_f{f}", int(f)) for f in C.QA_HERO_FRAMES)
    return out


def main() -> int:
    t0 = time.perf_counter()
    results = [_evaluate_frame(tag, f) for tag, f in _collect_samples()]
    inv_errs = _verify_physics_invariants()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    bar = "=" * 124
    print(f"{bar}\n9:16 FRAMING & HARD DoF QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} ({SENSOR_W_MM:.2f}x{SENSOR_H_MM:.1f}mm) | {len(results)} checks\n{bar}")
    print(f"{'STAT':4s} | {'SAMPLE':38s} | {'FR':>4s} | {'TGT(X,Y)':13s} | {'CTR(X,Y)':13s} | {'AABB_X':13s} | {'AABB_Y':13s} | {'F/':>5s}\n" + "-" * 124)
    failed = [r for r in results if not r["passed"]]
    for r in results:
        tx, ty, _ = r["tgt"]
        cx, cy, _ = r["ctr"]
        x0, x1 = r["aabb_x"]
        y0, y1 = r["aabb_y"]
        print(f"{'PASS' if r['passed'] else 'FAIL':4s} | {r['tag']:38s} | {r['frame']:4d} | ({tx:+.2f},{ty:+.2f})  | ({cx:+.2f},{cy:+.2f})  | [{x0:+.2f},{x1:+.2f}] | [{y0:+.2f},{y1:+.2f}] | {r['fstop']:5.1f}")
    print(bar)
    if failed or inv_errs:
        for e in inv_errs:
            print(f"  [FAIL] INVARIANT: {e}")
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        return 1
    print(f"PASSED: 100% ({len(results)}/{len(results)}) 9:16 NDC, subtitle-safe, 180deg axis & HARD DoF QA in {elapsed_ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
