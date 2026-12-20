#!/usr/bin/env python3
"""verify_framing.py — Fast Pure-Python (`ZERO bpy`) 9:16 NDC, 8-Corner AABB & Clearance QA for S3-10 (<= 170 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
import time
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import gastank_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))

TGT_MAX_ABS_X = 0.45
TGT_MIN_Y = -0.24
TGT_MAX_Y = 0.60
CTR_MIN_Y = -0.46  # Safely clear of pixel-locked subtitle zone (NDC Y = -0.562)
MIN_DEPTH_M = 0.15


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
        xs.append(nx); ys.append(ny); ds.append(nd)

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_d, max_d = min(ds), max(ds)

    failures: list[str] = []
    if abs(tx) > TGT_MAX_ABS_X:
        failures.append(f"tgt|X|={abs(tx):.3f}>{TGT_MAX_ABS_X}")
    if not (TGT_MIN_Y <= ty <= TGT_MAX_Y):
        failures.append(f"tgtY={ty:+.3f} not in [{TGT_MIN_Y},{TGT_MAX_Y}]")
    if td < MIN_DEPTH_M or min_d < MIN_DEPTH_M:
        failures.append(f"depth={min(td, min_d):.3f}m<{MIN_DEPTH_M}m")
    if cy < CTR_MIN_Y or cy > 0.65:
        failures.append(f"ctrY={cy:+.3f} outside [{CTR_MIN_Y},+0.65]")
    if max(abs(min_x), abs(max_x)) > 0.86:
        failures.append(f"aabb|X|={max(abs(min_x), abs(max_x)):.3f}>0.86")
    if min_y < -0.52 or max_y > 0.72:
        failures.append(f"aabbY=[{min_y:+.3f},{max_y:+.3f}] outside [-0.52,+0.72]")
    if float(loc[1]) >= -0.20:
        failures.append(f"180deg axis cam_y={loc[1]:+.3f}>=-0.20")
    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=0.05)
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}>0.05")

    # Verify in-world 3D `GOYAL S MO` stencil stays unclipped & clear of bottom subtitles during Beats 2 & 3
    if f >= 340:
        bx, by, bd = QA.project_world_to_ndc(C.BRAND_POS, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if bd > 0.1 and (abs(bx) > 0.82 or by < -0.45):
            failures.append(f"brand_pos=({bx:+.2f},{by:+.2f}) clipped or in subtitle zone")

    # Verify bullet stays cleanly inside frame during Shot 1A macro & Beat 2B cold-glide
    if (10 <= f <= 78) or (640 <= f <= 740):
        bpos, _, vis = C.bullet_pose(float(f))
        if vis:
            bnx, bny, bnd = QA.project_world_to_ndc(bpos, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
            if bnd < MIN_DEPTH_M or abs(bnx) > 0.84 or not (-0.48 <= bny <= 0.65):
                failures.append(f"bullet_ndc=({bnx:+.2f},{bny:+.2f},d={bnd:.2f})")

    # Verify sunlit wet puddle sits cleanly above subtitle zone in Beat 3 payoff
    if f >= 865:
        px, py, pd = QA.project_world_to_ndc(C.PUDDLE_CENTER, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if pd < MIN_DEPTH_M or abs(px) > 0.80 or py < -0.49:
            failures.append(f"puddle_ndc=({px:+.2f},{py:+.2f}) clipped or behind subtitles")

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
    for f in C.QA_HERO_FRAMES:
        samples.append((f"QA_HERO_f{f}", int(f)))
    return samples


def main() -> int:
    t0 = time.perf_counter()
    results = [_evaluate_frame(tag, f) for tag, f in _collect_samples()]
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    bar = "=" * 114
    print(bar)
    print(f"9:16 FRAMING & CLEARANCE QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} | {len(results)} checks")
    print(bar)
    print(f"{'STAT':4s} | {'SAMPLE':28s} | {'FR':>4s} | {'TGT(X,Y)':13s} | {'CTR(X,Y)':13s} | {'AABB_X':13s} | {'AABB_Y':13s} | {'DMIN':>5s} | {'LENS/F':10s}")
    print("-" * 114)
    failed, advisories = [], []
    for r in results:
        stat = "PASS" if r["passed"] else "FAIL"
        tx, ty = r["tgt"]
        cx, cy = r["ctr"]
        x0, x1 = r["aabb_x"]
        y0, y1 = r["aabb_y"]
        print(
            f"{stat:4s} | {r['tag']:28s} | {r['frame']:4d} | ({tx:+.2f},{ty:+.2f})  | ({cx:+.2f},{cy:+.2f})  | "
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
            print(f"  [INFO] {r['tag']:28s} (f={r['frame']:4d}): {', '.join(r['advisories'])}")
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
