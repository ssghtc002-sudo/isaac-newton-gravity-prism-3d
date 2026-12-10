#!/usr/bin/env python3
"""verify_framing.py — Pure-Python (`ZERO bpy`) 9:16 8-Corner Framing, Pillar Ray & Subtitle QA for `cornershot-hinge-gun`."""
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

import cornershot_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

# Blender `sensor_fit='AUTO'` with `sensor_width=36.0` on 9:16 (1080x1920)
# binds 36.0 mm to the largest dimension (height=1920) -> width = 20.25 mm.
SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))

TGT_MAX_ABS_X = 0.45
TGT_MIN_Y = -0.24
TGT_MAX_Y = 0.58
CTR_MIN_Y = -0.42  # Clear of pixel-locked subtitle zone (NDC Y = -0.562)
MIN_DEPTH_M = 0.12
MIN_OV_X = 0.50    # >= 25% of 9:16 horizontal NDC span [-1, +1]
MIN_OV_Y = 0.35    # >= 25% of vertical safe band [-0.50, +0.90]


def _ray_hits_aabb(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    bmin: tuple[float, float, float],
    bmax: tuple[float, float, float],
) -> bool:
    """Slab intersection test for 3D camera-to-target segment against tactical concrete pillar AABB."""
    tmin, tmax = 0.0, 1.0
    for i in range(3):
        d = float(p1[i]) - float(p0[i])
        if abs(d) < 1e-9:
            if float(p0[i]) < float(bmin[i]) or float(p0[i]) > float(bmax[i]):
                return False
        else:
            inv = 1.0 / d
            t1, t2 = (float(bmin[i]) - float(p0[i])) * inv, (float(bmax[i]) - float(p0[i])) * inv
            if t1 > t2:
                t1, t2 = t2, t1
            tmin, tmax = max(tmin, t1), min(tmax, t2)
            if tmin > tmax:
                return False
    return True


def _evaluate_frame(tag: str, f: int) -> dict[str, Any]:
    pose = C.camera_pose_at(float(f))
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

    box = QA.check_aabb_8corners(
        a0, a1, loc, tgt, lens, roll,
        max_abs_x=0.86, min_y=-0.52, max_y=0.72, min_depth=MIN_DEPTH_M,
        sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
    )
    xs = [
        QA.project_world_to_ndc((x, y, z), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)[0]
        for x in (a0[0], a1[0]) for y in (a0[1], a1[1]) for z in (a0[2], a1[2])
    ]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = float(box["min_y"]), float(box["max_y"])
    min_d = float(box["min_depth"])
    ov_x = max(0.0, min(max_x, 1.0) - max(min_x, -1.0))
    ov_y = max(0.0, min(max_y, 0.90) - max(min_y, -0.50))

    failures: list[str] = []
    if abs(tx) > TGT_MAX_ABS_X:
        failures.append(f"tgt|X|={abs(tx):.3f}>{TGT_MAX_ABS_X}")
    if not (TGT_MIN_Y <= ty <= TGT_MAX_Y):
        failures.append(f"tgtY={ty:+.3f} not in [{TGT_MIN_Y},{TGT_MAX_Y}]")
    if td < MIN_DEPTH_M:
        failures.append(f"tgt_d={td:.3f}m<{MIN_DEPTH_M}m")
    if not box["passed"]:
        failures.extend(box["violations"])
    if cy < CTR_MIN_Y:
        failures.append(f"ctrY={cy:+.3f}<{CTR_MIN_Y} (subtitle risk)")
    if ov_x < MIN_OV_X or ov_y < MIN_OV_Y:
        failures.append(f"low viewport overlap ov=({ov_x:.2f},{ov_y:.2f})")
    if min_x > 0.45 or max_x < -0.45 or min_y > 0.30 or max_y < -0.25:
        failures.append(f"AABB off-center X=[{min_x:+.2f},{max_x:+.2f}] Y=[{min_y:+.2f},{max_y:+.2f}]")
    if float(loc[1]) >= 0.0:
        failures.append(f"180deg axis cam_y={loc[1]:+.3f}>=0")
    if _ray_hits_aabb(loc, tgt, C.PILLAR_MIN, C.PILLAR_MAX):
        failures.append("camera-to-target ray occluded by concrete pillar")

    advisories: list[str] = []
    dof = QA.audit_macro_dof_sharpness(math.dist(loc, tgt), lens, fstop, float(box["depth_span_m"]))
    if not dof["passed"]:
        advisories.append(f"thin_dof={dof['dof_m']*1000:.1f}mm(rec f/{dof['recommended_fstop']:.1f})")

    return {
        "tag": tag,
        "frame": f,
        "subshot": str(pose["subshot"]),
        "tgt": (tx, ty, td),
        "ctr": (cx, cy, cd),
        "aabb_x": (min_x, max_x),
        "aabb_y": (min_y, max_y),
        "min_d": min_d,
        "lens": lens,
        "fstop": fstop,
        "dof_mm": dof["dof_m"] * 1000.0,
        "passed": not failures,
        "failures": failures,
        "advisories": advisories,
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
    samples = _collect_samples()
    results = [_evaluate_frame(tag, f) for tag, f in samples]
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    bar = "=" * 122
    print(bar)
    print(
        f"9:16 FRAMING, 8-CORNER & PILLAR RAY QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} "
        f"(AUTO sensor {SENSOR_W_MM:.2f}x{SENSOR_H_MM:.1f}mm) | {len(results)} checks"
    )
    print(bar)
    print(
        f"{'STAT':4s} | {'SAMPLE':33s} | {'FR':>4s} | {'TGT(X,Y)':13s} | {'CTR(X,Y)':13s} | "
        f"{'AABB_X':13s} | {'AABB_Y':13s} | {'DMIN':>5s} | {'LENS/F':10s}"
    )
    print("-" * 122)

    failed_rows: list[dict[str, Any]] = []
    advisory_rows: list[dict[str, Any]] = []
    for r in results:
        stat = "PASS" if r["passed"] else "FAIL"
        tx, ty, _ = r["tgt"]
        cx, cy, _ = r["ctr"]
        x0, x1 = r["aabb_x"]
        y0, y1 = r["aabb_y"]
        print(
            f"{stat:4s} | {r['tag']:33s} | {r['frame']:4d} | "
            f"({tx:+.2f},{ty:+.2f})  | ({cx:+.2f},{cy:+.2f})  | "
            f"[{x0:+.2f},{x1:+.2f}] | [{y0:+.2f},{y1:+.2f}] | "
            f"{r['min_d']:5.3f} | {r['lens']:4.1f}mm/{r['fstop']:.1f}"
        )
        if not r["passed"]:
            failed_rows.append(r)
        if r["advisories"]:
            advisory_rows.append(r)

    print(bar)
    if advisory_rows:
        print(f"TIGHT MACRO / DoF ADVISORIES ({len(advisory_rows)}/{len(results)} samples, non-blocking):")
        for r in advisory_rows:
            print(f"  [INFO] {r['tag']:33s} (f={r['frame']:4d}): {', '.join(r['advisories'])}")
        print(bar)

    if failed_rows:
        print(f"FAILED: {len(failed_rows)}/{len(results)} checks failed ({elapsed_ms:.1f} ms):")
        for r in failed_rows:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        return 1

    print(
        f"PASSED: 100% ({len(results)}/{len(results)}) 9:16 target, 8-corner AABB, pillar-ray, subtitle & axis QA "
        f"in {elapsed_ms:.1f} ms."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
