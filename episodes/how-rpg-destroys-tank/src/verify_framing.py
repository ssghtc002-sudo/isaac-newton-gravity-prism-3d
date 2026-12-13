#!/usr/bin/env python3
"""verify_framing.py — Pure-Python (`ZERO bpy`) 9:16 8-Corner Framing, Clearance & Subtitle QA."""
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
import rpg_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))

TGT_MAX_ABS_X = 0.45
TGT_MIN_Y = -0.24
TGT_MAX_Y = 0.60
CTR_MIN_Y = -0.45  # Clear of pixel-locked subtitle zone (NDC Y = -0.562)
CTR_MAX_Y = 0.72
MIN_DEPTH_M = 0.12
MIN_OV_X = 0.35
MIN_OV_Y = 0.14


def _active_hero_aabb(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """True world AABB of the active mechanical hero (launcher/rocket/cutaway/armor) at frame `f`."""
    nx = C.rocket_nose_x(f)
    if f <= float(C.EV["tube_exit"]):
        return ((-0.32, -0.06, -0.10), (nx + 0.02, 0.06, 0.10))
    if f <= 720.0:
        return ((nx - C.WARHEAD_LEN_M, -0.08, -0.11), (nx, 0.08, 0.11))
    return C.hero_aabb_at(f)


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
    a0, a1 = _active_hero_aabb(float(f))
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
    if cy < CTR_MIN_Y or cy > CTR_MAX_Y:
        failures.append(f"ctrY={cy:+.3f} not in [{CTR_MIN_Y},{CTR_MAX_Y}]")
    if ov_x < MIN_OV_X or ov_y < MIN_OV_Y:
        failures.append(f"low overlap ov=({ov_x:.2f},{ov_y:.2f})")
    if float(loc[1]) >= 0.0:
        failures.append(f"180deg axis cam_y={loc[1]:+.3f}>=0")
    if f == 290 and (abs(min_x) > 0.82 or abs(max_x) > 0.82):
        failures.append(f"f=290 full rocket AABB_X=[{min_x:+.2f},{max_x:+.2f}] exceeds +/-0.82")
    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=0.005)
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}>0.005")

    advisories: list[str] = []
    if min_x < -1.0 or max_x > 1.0:
        advisories.append(f"macro_crop_X=[{min_x:+.2f},{max_x:+.2f}]")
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
        f"{'STAT':4s} | {'SAMPLE':30s} | {'FR':>4s} | {'TGT(X,Y)':13s} | {'CTR(X,Y)':13s} | "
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
            f"{stat:4s} | {r['tag']:30s} | {r['frame']:4d} | ({tx:+.2f},{ty:+.2f})  | "
            f"({cx:+.2f},{cy:+.2f})  | [{x0:+.2f},{x1:+.2f}] | [{y0:+.2f},{y1:+.2f}] | "
            f"{r['min_d']:5.3f} | {r['lens']:4.1f}mm/{r['fstop']:.1f}"
        )

    print(bar)
    if failed_rows:
        print(f"FAILED: {len(failed_rows)}/{len(results)} checks failed ({elapsed_ms:.1f} ms):")
        for r in failed_rows:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        return 1

    print(f"PASSED: 100% ({len(results)}/{len(results)}) 9:16 framing, 8-corner AABB, ray-clearance & subtitle QA in {elapsed_ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
