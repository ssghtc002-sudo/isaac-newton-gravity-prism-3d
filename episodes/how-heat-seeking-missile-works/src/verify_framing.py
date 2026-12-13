#!/usr/bin/env python3
"""verify_framing.py — Fast (<0.2s) Pure-Python 9:16 NDC, 8-Corner AABB & Clearance QA (`<= 160` lines)."""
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
import missile_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))

TGT_MAX_ABS_X = 0.45
TGT_MIN_Y = -0.24
TGT_MAX_Y = 0.60
CTR_MIN_Y = -0.45  # Strictly clear of pixel-locked subtitle zone (NDC Y = -0.562)
MIN_DEPTH_M = 0.12
MIN_OV_X = 0.35
MIN_OV_Y = 0.14


def _aabb_corners(a0: tuple[float, float, float], a1: tuple[float, float, float]) -> list[tuple[float, float, float]]:
    return [
        (x, y, z)
        for x in (float(a0[0]), float(a1[0]))
        for y in (float(a0[1]), float(a1[1]))
        for z in (float(a0[2]), float(a1[2]))
    ]


def _evaluate_frame(tag: str, f: int) -> dict[str, Any]:
    pose = CAM.effective_camera_pose_at(float(f))
    loc, tgt = pose["loc"], pose["tgt"]
    lens, fstop, roll = float(pose["lens"]), float(pose["fstop"]), float(pose["roll_deg"])

    tx, ty, td = QA.project_world_to_ndc(tgt, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
    a0, a1 = C.hero_aabb_at(float(f))
    ctr = ((a0[0] + a1[0]) * 0.5, (a0[1] + a1[1]) * 0.5, (a0[2] + a1[2]) * 0.5)
    cx, cy, cd = QA.project_world_to_ndc(ctr, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)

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
    ov_y = max(0.0, min(max_y, 0.88) - max(min_y, -0.52))

    failures: list[str] = []
    if abs(tx) > TGT_MAX_ABS_X:
        failures.append(f"tgt|X|={abs(tx):.3f}>{TGT_MAX_ABS_X}")
    if not (TGT_MIN_Y <= ty <= TGT_MAX_Y):
        failures.append(f"tgtY={ty:+.3f} not in [{TGT_MIN_Y},{TGT_MAX_Y}]")
    if td < MIN_DEPTH_M or min_d < MIN_DEPTH_M:
        failures.append(f"depth=({td:.3f},{min_d:.3f})<{MIN_DEPTH_M}m")
    if cy < CTR_MIN_Y or cy > 0.72:
        failures.append(f"ctrY={cy:+.3f} not in [{CTR_MIN_Y},+0.72]")
    if ov_x < MIN_OV_X or ov_y < MIN_OV_Y:
        failures.append(f"low overlap ov=({ov_x:.2f},{ov_y:.2f})")

    # 180-deg camera axis & ray-plane clearance relative to active hero center Y
    anchor_y = ctr[1]
    if float(loc[1]) >= anchor_y:
        failures.append(f"180deg axis cam_y={loc[1]:+.3f}>=hero_y={anchor_y:+.3f}")
    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=max(anchor_y, float(tgt[1])) + 0.02)
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}>{ray['max_allowed_y']:+.3f}")

    # Verify in-world GOYAL S MO stencil visibility on Beat 1 macro hero frames
    advisories: list[str] = []
    if f in (96, 340):
        mp = C.missile_pose(float(f))["loc"]
        bp = (mp[0] + C.BRAND_LOCAL_POS[0], mp[1] + C.BRAND_LOCAL_POS[1], mp[2] + C.BRAND_LOCAL_POS[2])
        bx, by, bd = QA.project_world_to_ndc(bp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if abs(bx) > 0.94 or by < -0.45 or by > 0.78 or bd < 0.15:
            failures.append(f"brand_stencil_oob=({bx:+.2f},{by:+.2f},d={bd:.2f})")

    dof = QA.audit_macro_dof_sharpness(math.dist(loc, tgt), lens, fstop, max(0.0, max_d - min_d))
    if not dof["passed"]:
        advisories.append(f"thin_dof={dof['dof_m']*1000:.1f}mm(rec f/{dof['recommended_fstop']:.1f})")

    return {
        "tag": tag, "frame": f, "tgt": (tx, ty, td), "ctr": (cx, cy, cd),
        "aabb_x": (min_x, max_x), "aabb_y": (min_y, max_y),
        "min_d": min_d, "lens": lens, "fstop": fstop,
        "passed": not failures, "failures": failures, "advisories": advisories,
    }


def _collect_samples() -> list[tuple[str, int]]:
    samples: list[tuple[str, int]] = []
    for name, f0, f1 in C.SUBSHOTS:
        samples.extend([(f"{name}:start", int(f0)), (f"{name}:mid", (int(f0) + int(f1)) // 2), (f"{name}:end", int(f1))])
    for f in C.QA_HERO_FRAMES:
        samples.append((f"QA_HERO_f{f}", int(f)))
    return samples


def main() -> int:
    t0 = time.perf_counter()
    results = [_evaluate_frame(tag, f) for tag, f in _collect_samples()]
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    bar = "=" * 114
    print(bar)
    print(f"9:16 FRAMING & 8-CORNER QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} | {len(results)} checks")
    print(bar)
    print(
        f"{'STAT':4s} | {'SAMPLE':34s} | {'FR':>4s} | {'TGT(X,Y)':13s} | {'CTR(X,Y)':13s} | "
        f"{'AABB_X':13s} | {'AABB_Y':13s} | {'DMIN':>5s} | {'LENS/F':10s}"
    )
    print("-" * 114)

    failed_rows = [r for r in results if not r["passed"]]
    for r in results:
        stat = "PASS" if r["passed"] else "FAIL"
        tx, ty, _ = r["tgt"]
        cx, cy, _ = r["ctr"]
        x0, x1 = r["aabb_x"]
        y0, y1 = r["aabb_y"]
        print(
            f"{stat:4s} | {r['tag']:34s} | {r['frame']:4d} | ({tx:+.2f},{ty:+.2f})  | "
            f"({cx:+.2f},{cy:+.2f})  | [{x0:+.2f},{x1:+.2f}] | [{y0:+.2f},{y1:+.2f}] | "
            f"{r['min_d']:5.2f} | {r['lens']:4.1f}mm/{r['fstop']:.1f}"
        )

    print(bar)
    if failed_rows:
        print(f"FAILED: {len(failed_rows)}/{len(results)} checks failed ({elapsed_ms:.1f} ms):")
        for r in failed_rows:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        return 1

    print(f"PASSED: 100% ({len(results)}/{len(results)}) 9:16 framing, 8-corner AABB, ray-clearance & brand-stencil QA in {elapsed_ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
