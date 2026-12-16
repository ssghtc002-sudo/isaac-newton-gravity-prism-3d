#!/usr/bin/env python3
"""verify_framing.py — Pure-Python (`ZERO bpy`) 9:16 NDC & Clearance QA for `how-claymore-mine-works` (<= 175 lines)."""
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

import claymore_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))
TGT_MAX_ABS_X, TGT_MIN_Y, TGT_MAX_Y = 0.45, -0.24, 0.60
CTR_MIN_Y, CTR_MAX_Y, MIN_DEPTH_M = -0.52, 0.72, 0.12


def _active_focus_box(f: int, tgt: tuple[float, float, float]) -> tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]:
    """Return time-exact `(aabb_min, aabb_max, hero_center)` for the active hero subject at frame `f`."""
    if f <= 96:
        c = C.CLACKER_POS
        return ((c[0] - 0.08, c[1] - 0.05, c[2] - 0.06), (c[0] + 0.08, c[1] + 0.05, c[2] + 0.06), c)
    if f <= 255:
        _, p = C.wire_pulse_pos(float(max(102, f)))
        return ((p[0] - 0.14, p[1] - 0.06, max(0.0, p[2] - 0.04)), (p[0] + 0.14, p[1] + 0.06, p[2] + 0.08), p)
    if f <= 984:
        a0, a1 = C.hero_aabb_at(float(f))
        ctr = C.CAP_POS if 315 <= f <= 380 else C.MINE_POS
        return (a0, a1, ctr)
    if f <= 1055:
        return ((tgt[0] - 0.56, tgt[1] - 0.46, max(0.02, tgt[2] - 0.22)), (tgt[0] + 0.56, tgt[1] + 0.46, tgt[2] + 0.42), tgt)
    if f <= 1244:
        return ((4.40, -1.08, 0.14), (4.65, 0.65, 1.38), (4.54, -0.25, 0.75))
    if f <= 1385:
        return ((tgt[0] - 0.55, tgt[1] - 0.34, max(0.02, tgt[2] - 0.22)), (tgt[0] + 0.55, tgt[1] + 0.34, tgt[2] + 0.40), tgt)
    # Beat-4 hero payoff (f=1446..1560): rising low-angle orbit on tactical soldier pop-up, radio-mic & victorious thumbs-up
    return ((-3.86, -0.34, 0.78), (-3.22, 0.28, 1.56), (-3.58, -0.04, 1.15))


def _evaluate_frame(tag: str, f: int) -> dict[str, Any]:
    pose = C.camera_pose_at(float(f))
    loc, tgt = pose["loc"], pose["tgt"]
    lens, fstop, roll = float(pose["lens"]), float(pose["fstop"]), float(pose["roll_deg"])

    tx, ty, td = QA.project_world_to_ndc(tgt, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)
    a0, a1, ctr = _active_focus_box(f, tgt)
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
    if max(abs(min_x), abs(max_x)) > 0.86:
        failures.append(f"8-corner |NDC X|={max(abs(min_x), abs(max_x)):.3f}>0.86")
    if min_y < -0.52 or max_y > 0.72:
        failures.append(f"8-corner NDC Y=[{min_y:+.3f},{max_y:+.3f}] outside [-0.52,+0.72]")
    if f == 330 and min_y < -0.45:
        failures.append(f"f=330 Claymore leg tip NDC Y={min_y:+.3f} < -0.45 (subtitle contact!)")
    if 102 <= f <= 255:
        _, pulse_p = C.wire_pulse_pos(float(f))
        p_delta = math.dist(tgt, pulse_p)
        if p_delta > 0.03:
            failures.append(f"wire_pulse focus_delta={p_delta:.3f}m>0.03m")
    if float(loc[1]) >= 0.0:
        failures.append(f"180deg axis cam_y={loc[1]:+.3f}>=0")
    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=max(0.05, float(tgt[1]) + 0.02))
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}")

    advisories: list[str] = []
    dof = QA.audit_macro_dof_sharpness(math.dist(loc, tgt), lens, fstop, max(0.0, max_d - min_d))
    if not dof["passed"]:
        advisories.append(f"thin_dof={dof['dof_m']*1000:.1f}mm(rec f/{dof['recommended_fstop']:.1f})")

    return {
        "tag": tag, "frame": f, "tgt": (tx, ty, td), "ctr": (cx, cy, cd),
        "aabb_x": (min_x, max_x), "aabb_y": (min_y, max_y), "min_d": min_d,
        "passed": not failures, "failures": failures, "advisories": advisories,
    }


def _verify_physics_invariants() -> list[str]:
    errs: list[str] = []
    # Verify ZERO berm/earth camera or wire clipping across the entire Beat-1B electrical pulse travel (f=102..255)
    for wf in range(102, 256, 3):
        _, wp = C.wire_pulse_pos(float(wf))
        wc = C.camera_pose_at(float(wf))["loc"]
        if wp[2] <= C.berm_earth_z(wp[0], wp[1]) + 0.015:
            errs.append(f"f={wf} wire underground: z={wp[2]:.3f} <= earth={C.berm_earth_z(wp[0], wp[1]):.3f}")
            break
        if wc[2] <= C.berm_earth_z(wc[0], wc[1]) + 0.10 or (-3.45 <= wc[0] <= -3.02 and -1.10 <= wc[1] <= 1.30 and wc[2] <= 1.08):
            errs.append(f"f={wf} cam clipped berm/earth at {wc}")
            break
    if C.cutaway_open_progress(float(C.EV["cutaway_seal"])) != 0.0:
        errs.append("cutaway not 100% sealed at EV['cutaway_seal']=930")
    if C.cutaway_open_progress(float(C.EV["claymore_detonate"])) != 0.0:
        errs.append("cutaway not sealed at EV['claymore_detonate']=984")
    neg_balls = sum(1 for i in range(C.NUM_STEEL_BALLS) if C.steel_ball_origin_and_dir(i)[1][0] <= 0.0)
    if neg_balls > 0:
        errs.append(f"{neg_balls} of {C.NUM_STEEL_BALLS} steel balls have dx <= 0")
    z_at_t = [C.steel_ball_origin_and_dir(i)[0][2] + C.steel_ball_origin_and_dir(i)[1][2] * C.TARGET_ARC_R_M for i in range(C.NUM_STEEL_BALLS)]
    if min(z_at_t) < 0.18 or max(z_at_t) > 1.25:
        errs.append(f"ball target Z span [{min(z_at_t):.2f},{max(z_at_t):.2f}] outside torso range")
    # Verify f=1005 left-third Claymore origin & forward 60-deg ball burst
    p1005 = C.camera_pose_at(1005.0)
    mx, _, _ = QA.project_world_to_ndc(C.MINE_POS, p1005["loc"], p1005["tgt"], p1005["lens"], p1005["roll_deg"], sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)
    if not (-0.62 <= mx <= -0.32):
        errs.append(f"f=1005 Claymore origin NDC X={mx:+.3f} not in left-third [-0.62,-0.32]")
    # Verify f=1460 hero soldier face, helmet crown & raised victorious thumbs-up cleanly inside 9:16 safe bounds
    p1460 = C.camera_pose_at(1460.0)
    for label, pt in (("soldier_head", (-3.64, -0.02, 1.38)), ("thumbs_up", (-3.26, -0.26, 1.24)), ("radio_mic", (-3.52, 0.15, 1.27))):
        px, py, _ = QA.project_world_to_ndc(pt, p1460["loc"], p1460["tgt"], p1460["lens"], p1460["roll_deg"], sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)
        if abs(px) > 0.82 or not (-0.42 <= py <= 0.72):
            errs.append(f"f=1460 {label} NDC=({px:+.3f},{py:+.3f}) outside hero safe bounds")
    return errs


def _collect_samples() -> list[tuple[str, int]]:
    out = [(f"{n}:{k}", f) for n, f0, f1 in C.SUBSHOTS for k, f in (("start", int(f0)), ("mid", (int(f0) + int(f1)) // 2), ("end", int(f1)))]
    out.extend((f"QA_HERO_f{f}", int(f)) for f in C.QA_HERO_FRAMES)
    return out


def main() -> int:
    t0 = time.perf_counter()
    results = [_evaluate_frame(tag, f) for tag, f in _collect_samples()]
    inv_errs = _verify_physics_invariants()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    bar = "=" * 116
    print(f"{bar}\n9:16 FRAMING & CLEARANCE QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} (AUTO {SENSOR_W_MM:.2f}x{SENSOR_H_MM:.1f}mm) | {len(results)} checks\n{bar}")
    print(f"{'STAT':4s} | {'SAMPLE':36s} | {'FR':>4s} | {'TGT(X,Y)':13s} | {'CTR(X,Y)':13s} | {'AABB_X':13s} | {'AABB_Y':13s} | {'DMIN':>5s}\n" + "-" * 116)
    failed = [r for r in results if not r["passed"]]
    advisories = [r for r in results if r["advisories"]]
    for r in results:
        tx, ty, _ = r["tgt"]; cx, cy, _ = r["ctr"]; x0, x1 = r["aabb_x"]; y0, y1 = r["aabb_y"]
        print(f"{'PASS' if r['passed'] else 'FAIL':4s} | {r['tag']:36s} | {r['frame']:4d} | ({tx:+.2f},{ty:+.2f})  | ({cx:+.2f},{cy:+.2f})  | [{x0:+.2f},{x1:+.2f}] | [{y0:+.2f},{y1:+.2f}] | {r['min_d']:5.3f}")
    print(bar)
    if advisories:
        print(f"MACRO / DoF ADVISORIES ({len(advisories)}/{len(results)}, non-blocking):")
        for r in advisories:
            print(f"  [INFO] {r['tag']:36s} (f={r['frame']:4d}): {', '.join(r['advisories'])}")
        print(bar)
    if failed or inv_errs:
        for e in inv_errs:
            print(f"  [FAIL] INVARIANT: {e}")
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        return 1
    print(f"PASSED: 100% ({len(results)}/{len(results)}) 9:16 NDC, crop, clearance, leg-sub, Beat-3A & Beat-4 QA in {elapsed_ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
