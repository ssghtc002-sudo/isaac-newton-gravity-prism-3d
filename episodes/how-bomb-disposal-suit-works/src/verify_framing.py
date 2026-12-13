#!/usr/bin/env python3
"""verify_framing.py — Fast Pure-Python (`ZERO bpy`, <0.2s) 9:16 NDC, 8-Corner & DoF QA for `how-bomb-disposal-suit-works`."""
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
import eod_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))

TGT_MAX_ABS_X = 0.45
TGT_MIN_Y = -0.24
TGT_MAX_Y = 0.60
CTR_MIN_Y = -0.52  # Strictly clear of pixel-locked subtitle zone (NDC Y = -0.562)
CTR_MAX_Y = 0.72   # Strictly clear of upper Shorts UI safe zone
MAX_ABS_AABB_X = 0.86
MIN_DOF_COVERAGE = 0.75
MIN_DEPTH_M = 0.12
MIN_OV_X = 0.28
MIN_OV_Y = 0.16


def _aabb_corners(
    a0: tuple[float, float, float], a1: tuple[float, float, float],
) -> list[tuple[float, float, float]]:
    return [
        (x, y, z)
        for x in (float(a0[0]), float(a1[0]))
        for y in (float(a0[1]), float(a1[1]))
        for z in (float(a0[2]), float(a1[2]))
    ]


def _evaluate_frame(tag: str, f: int) -> dict[str, Any]:
    pose = CAM.camera_pose_at(float(f))
    loc, tgt = pose["loc"], pose["tgt"]
    lens, fstop, roll = float(pose["lens"]), float(pose["fstop"]), float(pose["roll_deg"])

    tx, ty, td = QA.project_world_to_ndc(
        tgt, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
    )
    a0, a1 = C.hero_aabb_at(float(f))
    ctr = ((a0[0] + a1[0]) * 0.5, (a0[1] + a1[1]) * 0.5, (a0[2] + a1[2]) * 0.5)
    cx, cy, cd = QA.project_world_to_ndc(
        ctr, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
    )

    xs, ys, ds = [], [], []
    for corner in _aabb_corners(a0, a1):
        nx, ny, nd = QA.project_world_to_ndc(
            corner, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
        )
        xs.append(nx)
        ys.append(ny)
        ds.append(nd)

    min_x, max_x, min_y, max_y, min_d, max_d = min(xs), max(xs), min(ys), max(ys), min(ds), max(ds)
    ov_x = max(0.0, min(max_x, 1.0) - max(min_x, -1.0))
    ov_y = max(0.0, min(max_y, 0.88) - max(min_y, -0.52))
    fdist = math.dist(loc, tgt)
    dof = QA.audit_macro_dof_sharpness(
        fdist, lens, fstop, max(0.0, max_d - min_d), min_coverage_ratio=MIN_DOF_COVERAGE,
    )

    failures: list[str] = []
    if abs(tx) > TGT_MAX_ABS_X:
        failures.append(f"tgt|X|={abs(tx):.3f}>{TGT_MAX_ABS_X}")
    if not (TGT_MIN_Y <= ty <= TGT_MAX_Y):
        failures.append(f"tgtY={ty:+.3f} not in [{TGT_MIN_Y},{TGT_MAX_Y}]")
    if td < MIN_DEPTH_M or min_d < MIN_DEPTH_M:
        failures.append(f"depth(tgt={td:.3f},min={min_d:.3f})<{MIN_DEPTH_M}m")
    if not (CTR_MIN_Y <= cy <= CTR_MAX_Y):
        failures.append(f"ctrY={cy:+.3f} not in [{CTR_MIN_Y},{CTR_MAX_Y}]")
    if min_x < -MAX_ABS_AABB_X or max_x > MAX_ABS_AABB_X:
        failures.append(f"aabb|X| out of [-{MAX_ABS_AABB_X},+{MAX_ABS_AABB_X}]: [{min_x:+.2f},{max_x:+.2f}]")
    if min_y < CTR_MIN_Y:
        failures.append(f"aabb_minY={min_y:+.2f} intrudes subtitle zone (< {CTR_MIN_Y})")
    if max_y > CTR_MAX_Y:
        failures.append(f"aabb_maxY={max_y:+.2f} exceeds upper safe zone (> {CTR_MAX_Y})")
    if ov_x < MIN_OV_X or ov_y < MIN_OV_Y:
        failures.append(f"low overlap ov=({ov_x:.2f},{ov_y:.2f})")
    if float(loc[1]) >= float(tgt[1]):
        failures.append(f"180deg axis cam_y={loc[1]:+.3f}>=tgt_y={tgt[1]:+.3f} (must stay -Y)")
    if not dof["passed"]:
        failures.append(
            f"soft DoF cov={dof['coverage']:.2f}<{MIN_DOF_COVERAGE} "
            f"(dof={dof['dof_m']*1000:.0f}mm, rec f/{dof['recommended_fstop']:.1f})"
        )

    return {
        "tag": tag, "frame": f, "tgt": (tx, ty, td), "ctr": (cx, cy, cd),
        "aabb_x": (min_x, max_x), "aabb_y": (min_y, max_y), "min_d": min_d,
        "lens": lens, "fstop": fstop, "dof_cov": dof["coverage"],
        "passed": not failures, "failures": failures,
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

    bar = "=" * 124
    print(bar)
    print(f"9:16 HARD FRAMING & MACRO DoF QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} | {len(results)} checks")
    print(bar)
    print(
        f"{'STAT':4s} | {'SAMPLE':32s} | {'FR':>4s} | {'TGT(X,Y)':13s} | "
        f"{'CTR(X,Y)':13s} | {'AABB_X':13s} | {'AABB_Y':13s} | {'DOF':>6s}"
    )
    print("-" * 124)

    failed = []
    for r in results:
        tx, ty, _ = r["tgt"]
        cx, cy, _ = r["ctr"]
        x0, x1 = r["aabb_x"]
        y0, y1 = r["aabb_y"]
        cov_s = "  inf" if math.isinf(r["dof_cov"]) else f"{r['dof_cov']:5.2f}x"
        print(
            f"{('PASS' if r['passed'] else 'FAIL'):4s} | {r['tag']:32s} | {r['frame']:4d} | "
            f"({tx:+.2f},{ty:+.2f})  | ({cx:+.2f},{cy:+.2f})  | [{x0:+.2f},{x1:+.2f}] | [{y0:+.2f},{y1:+.2f}] | {cov_s}"
        )
        if not r["passed"]:
            failed.append(r)

    print(bar)
    if failed:
        print(f"FAILED: {len(failed)}/{len(results)} checks failed ({elapsed_ms:.1f} ms):")
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        return 1
    print(
        f"PASSED: 100% ({len(results)}/{len(results)}) hard 8-corner |NDC X|<=0.86, subtitle clearance, "
        f"DoF>=0.75x & -Y axis QA in {elapsed_ms:.1f} ms."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
