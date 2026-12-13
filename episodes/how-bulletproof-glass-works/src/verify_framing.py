#!/usr/bin/env python3
"""verify_framing.py — Fast Pure-Python (`ZERO bpy`) 9:16 NDC, AABB & Clearance QA for `how-bulletproof-glass-works` (<= 160 lines)."""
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

import glass_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))

TGT_MAX_ABS_X = 0.45
TGT_MIN_Y = -0.24
TGT_MAX_Y = 0.60
CTR_MIN_Y = -0.46  # Clear of pixel-locked subtitle zone (NDC Y = -0.562)
MIN_DEPTH_M = 0.12
MIN_OV_X = 0.42
MIN_OV_Y = 0.28


def _aabb_corners(a0: tuple[float, float, float], a1: tuple[float, float, float]) -> list[tuple[float, float, float]]:
    return [
        (x, y, z)
        for x in (float(a0[0]), float(a1[0]))
        for y in (float(a0[1]), float(a1[1]))
        for z in (float(a0[2]), float(a1[2]))
    ]


def _evaluate_frame(tag: str, f: int) -> dict[str, Any]:
    pose = C.camera_pose_at(float(f))
    loc, tgt = pose["loc"], pose["tgt"]
    lens, fstop, roll = float(pose["lens"]), float(pose["fstop"]), float(pose["roll_deg"])

    tx, ty, td = QA.project_world_to_ndc(tgt, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
    a0, a1 = C.hero_aabb_at(float(f))
    ctr = ((a0[0] + a1[0]) * 0.5, (a0[1] + a1[1]) * 0.5, (a0[2] + a1[2]) * 0.5)
    cx, cy, _ = QA.project_world_to_ndc(ctr, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)

    xs, ys, ds = [], [], []
    for corner in _aabb_corners(a0, a1):
        nx, ny, nd = QA.project_world_to_ndc(corner, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        xs.append(nx)
        ys.append(ny)
        ds.append(nd)

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_d, max_d = min(ds), max(ds)
    ov_x = max(0.0, min(max_x, 1.0) - max(min_x, -1.0))
    ov_y = max(0.0, min(max_y, 0.90) - max(min_y, -0.50))

    failures: list[str] = []
    if abs(tx) > TGT_MAX_ABS_X:
        failures.append(f"tgt|X|={abs(tx):.3f}>{TGT_MAX_ABS_X}")
    if not (TGT_MIN_Y <= ty <= TGT_MAX_Y):
        failures.append(f"tgtY={ty:+.3f} not in [{TGT_MIN_Y},{TGT_MAX_Y}]")
    if td < MIN_DEPTH_M:
        failures.append(f"tgt_d={td:.3f}m<{MIN_DEPTH_M}m")
    if min_d < MIN_DEPTH_M:
        failures.append(f"min_d={min_d:.3f}m<{MIN_DEPTH_M}m")
    if cy < CTR_MIN_Y:
        failures.append(f"ctrY={cy:+.3f}<{CTR_MIN_Y} (subtitle risk)")
    if cy > 0.72:
        failures.append(f"ctrY={cy:+.3f}>+0.72 (upper crop)")
    if max(abs(min_x), abs(max_x)) > 0.86:
        failures.append(f"aabb|X|={max(abs(min_x), abs(max_x)):.3f}>0.86 (off-screen crop)")
    if min_y < -0.52 or max_y > 0.72:
        failures.append(f"aabbY=[{min_y:+.3f},{max_y:+.3f}] outside [-0.52,+0.72]")
    if ov_x < MIN_OV_X or ov_y < MIN_OV_Y:
        failures.append(f"low viewport overlap ov=({ov_x:.2f},{ov_y:.2f})")
    if float(loc[1]) >= 0.0:
        failures.append(f"180deg axis cam_y={loc[1]:+.3f}>=0")
    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=0.005)
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}>0.005")
    # Bullet visibility & f=36 macro focus lock across f=36..1560
    if f >= 36:
        bx_n, _, ls, _ = C.bullet_pose(float(f))
        b_ctr = (bx_n - 0.5 * C.BULLET_LEN * ls, 0.0, 0.0)
        bnx, bny, bnd = QA.project_world_to_ndc((bx_n, 0.0, 0.0), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        bcx, bcy, bcd = QA.project_world_to_ndc(b_ctr, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if bnd < MIN_DEPTH_M or bcd < MIN_DEPTH_M or abs(bnx) > 0.86 or abs(bcx) > 0.86 or not (-0.52 <= bny <= 0.72):
            failures.append(f"bullet_crop nose=({bnx:+.2f},{bny:+.2f}) ctr=({bcx:+.2f},{bcy:+.2f})")
        if f == 36:
            if not (-0.75 <= bnx <= 0.05 and -0.75 <= bcx <= 0.05):
                failures.append(f"f36 bullet X nose={bnx:+.2f},ctr={bcx:+.2f} outside [-0.75,+0.05]")
            dof_delta = abs(math.dist(loc, b_ctr) - math.dist(loc, tgt))
            if dof_delta > 0.030:
                failures.append(f"f36 bullet DoF delta={dof_delta*1000:.1f}mm>30mm")
    # Ensure physical top-rail engraving stays clear of bottom subtitles whenever visible
    _bx, by, bd = QA.project_world_to_ndc(C.FRAME_BRAND_POS, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
    if bd > 0.1 and by < -0.45:
        failures.append(f"brand_top_y={by:+.3f}<-0.45 (subtitle zone)")
    # Ensure lower steel base rail stays above Y=1430px (NDC Y >= -0.49) on hero pullback
    if f >= 1400:
        _rx, ry, rd = QA.project_world_to_ndc((0.15, 0.0, -C.PANEL_HALF_Z - C.FRAME_RAIL_H), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if rd > 0.1 and ry < -0.49:
            failures.append(f"rail_bot_y={ry:+.3f}<-0.49 (py={(1.0 - ry) * 960.0:.0f}>1430px)")

    advisories: list[str] = []
    dof = QA.audit_macro_dof_sharpness(math.dist(loc, tgt), lens, fstop, max(0.0, max_d - min_d))
    if not dof["passed"]:
        advisories.append(f"thin_dof={dof['dof_m']*1000:.1f}mm(rec f/{dof['recommended_fstop']:.1f})")

    return {
        "tag": tag, "frame": f, "tgt": (tx, ty), "ctr": (cx, cy),
        "aabb_x": (min_x, max_x), "aabb_y": (min_y, max_y), "min_d": min_d,
        "lens": lens, "fstop": fstop, "passed": not failures,
        "failures": failures, "advisories": advisories,
    }


def _collect_samples() -> list[tuple[str, int]]:
    samples: list[tuple[str, int]] = []
    for name, f0, f1 in C.SUBSHOTS:
        samples.append((f"{name}:start", int(f0)))
        samples.append((f"{name}:mid", (int(f0) + int(f1)) // 2))
        samples.append((f"{name}:end", int(f1)))
    samples.append(("MID_BEAT1_MUSHROOM_f360", 360))
    for f in C.QA_HERO_FRAMES:
        samples.append((f"QA_HERO_f{f}", int(f)))
    return samples


def main() -> int:
    t0 = time.perf_counter()
    results = [_evaluate_frame(tag, f) for tag, f in _collect_samples()]
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    bar = "=" * 116
    print(bar)
    print(f"9:16 FRAMING & CLEARANCE QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} | {len(results)} checks")
    print(bar)
    print(f"{'STAT':4s} | {'SAMPLE':30s} | {'FR':>4s} | {'TGT(X,Y)':13s} | {'CTR(X,Y)':13s} | {'AABB_X':13s} | {'AABB_Y':13s} | {'DMIN':>5s} | {'LENS/F':10s}")
    print("-" * 116)

    failed, advisories = [], []
    for r in results:
        stat = "PASS" if r["passed"] else "FAIL"
        tx, ty = r["tgt"]
        cx, cy = r["ctr"]
        x0, x1 = r["aabb_x"]
        y0, y1 = r["aabb_y"]
        print(
            f"{stat:4s} | {r['tag']:30s} | {r['frame']:4d} | ({tx:+.2f},{ty:+.2f})  | ({cx:+.2f},{cy:+.2f})  | "
            f"[{x0:+.2f},{x1:+.2f}] | [{y0:+.2f},{y1:+.2f}] | {r['min_d']:5.3f} | {r['lens']:4.1f}mm/{r['fstop']:.1f}"
        )
        if not r["passed"]:
            failed.append(r)
        if r["advisories"]:
            advisories.append(r)

    print(bar)
    if advisories:
        print(f"MACRO / DoF ADVISORIES ({len(advisories)}/{len(results)}, non-blocking):")
        for r in advisories:
            print(f"  [INFO] {r['tag']:30s} (f={r['frame']:4d}): {', '.join(r['advisories'])}")
        print(bar)
    if failed:
        print(f"FAILED: {len(failed)}/{len(results)} checks failed ({elapsed_ms:.1f} ms):")
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        return 1
    print(f"PASSED: 100% ({len(results)}/{len(results)}) 9:16 NDC, AABB, branding & clearance QA in {elapsed_ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
