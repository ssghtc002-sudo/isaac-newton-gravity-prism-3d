#!/usr/bin/env python3
"""verify_framing.py — Pure-Python (`ZERO bpy`) 9:16 8-Corner Framing & Subtitle QA for `shotgun-shell-wad`."""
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

import shotgun_contract as C  # noqa: E402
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

    xs: list[float] = []
    ys: list[float] = []
    ds: list[float] = []
    for corner in _aabb_corners(a0, a1):
        nx, ny, nd = QA.project_world_to_ndc(
            corner, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
        )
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
    if ov_x < MIN_OV_X or ov_y < MIN_OV_Y:
        failures.append(f"low viewport overlap ov=({ov_x:.2f},{ov_y:.2f})")
    if min_x > 0.45 or max_x < -0.45 or min_y > 0.30 or max_y < -0.25:
        failures.append(f"AABB off-center X=[{min_x:+.2f},{max_x:+.2f}] Y=[{min_y:+.2f},{max_y:+.2f}]")
    if float(loc[1]) >= 0.0:
        failures.append(f"180deg axis cam_y={loc[1]:+.3f}>=0")
    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=0.005)
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}>0.005")

    advisories: list[str] = []
    if min_x < -1.0 or max_x > 1.0:
        advisories.append(f"macro_crop_X=[{min_x:+.2f},{max_x:+.2f}]")
    if min_y < -0.52 or max_y > 0.90:
        advisories.append(f"macro_crop_Y=[{min_y:+.2f},{max_y:+.2f}]")
    if abs(cx) > 0.85:
        advisories.append(f"pan_ctr_X={cx:+.2f}")

    dof = QA.audit_macro_dof_sharpness(math.dist(loc, tgt), lens, fstop, max(0.0, max_d - min_d))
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


def _audit_brand_and_swarm_bounds() -> tuple[list[str], dict[str, float]]:
    """Verify Beat 1 trigger/guard/hammer/shell/brand (|NDC X|<=0.78, Y>=-0.45) & Beats 3-4 wad+9 pellets."""
    errs: list[str] = []
    worst_b1_brand = 0.0
    for f in (1, 24, 60, 95, 120, 148, 156, 175):
        p = C.camera_pose_at(float(f))
        bx, by, bz = C.BRAND_RECEIVER_POS
        b1_pts = (
            (bx - 0.022, by, bz), (bx + 0.022, by, bz),
            (C.CHAMBER_START_X, 0.0, 0.0), (C.CHAMBER_END_X, 0.0, 0.0),
            (C.PIN_COCKED_X, 0.0, 0.0), C.HAMMER_PIVOT, C.SEAR_PIVOT, C.TRIGGER_PIVOT,
            (-0.172, 0.0, -0.050), (-0.128, 0.0, -0.094), (-0.088, 0.0, -0.050),
        )
        for px, py, pz in b1_pts:
            nx, ny, _ = QA.project_world_to_ndc((px, py, pz), p["loc"], p["tgt"], float(p["lens"]), float(p["roll_deg"]), SENSOR_H_MM, SENSOR_W_MM)
            worst_b1_brand = max(worst_b1_brand, abs(nx))
            if abs(nx) > 0.78 or ny < -0.45:
                errs.append(f"B1 f={f} pt({px:+.3f},{pz:+.3f}) out of safe bounds NDC=({nx:+.2f},{ny:+.2f})")

    worst_b34_x, worst_b34_f = 0.0, 515
    for f in sorted(set(range(515, 701, 10)) | {515, 522, 565, 635, 700}):
        p = C.camera_pose_at(float(f))
        loc, tgt, lens, roll = p["loc"], p["tgt"], float(p["lens"]), float(p["roll_deg"])
        wloc, _ = C.wad_tumble_pose(float(f))
        pts = [C.pellet_pos(float(f), i) for i in range(C.PELLET_COUNT)] + [
            (wloc[0] - 0.010, wloc[1] - 0.024, wloc[2] - 0.024),
            (wloc[0] + 0.032, wloc[1] + 0.024, wloc[2] + 0.024),
            (wloc[0] - 0.010, wloc[1] + 0.024, wloc[2] + 0.024),
            (wloc[0] + 0.032, wloc[1] - 0.024, wloc[2] - 0.024),
        ]
        for pt in pts:
            nx, ny, nd = QA.project_world_to_ndc(pt, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
            if abs(nx) > worst_b34_x:
                worst_b34_x, worst_b34_f = abs(nx), f
            if abs(nx) > 0.78 or ny < -0.45 or ny > 0.78 or nd < MIN_DEPTH_M:
                errs.append(f"B3 f={f} wad/pellet out of frame NDC=({nx:+.2f},{ny:+.2f}) d={nd:.3f}m")
                break
    for f in sorted(set(range(745, C.TOTAL_FRAMES + 1, 15)) | {745, 770, 795, 810, 822, 850, 875, 915, 935, C.TOTAL_FRAMES}):
        p = C.camera_pose_at(float(f))
        loc, tgt, lens, roll = p["loc"], p["tgt"], float(p["lens"]), float(p["roll_deg"])
        pts = [C.pellet_pos(float(f), i) for i in range(C.PELLET_COUNT)] + [
            C.target_local_to_world(float(f), (0.0, 0.0, 0.84)),
            C.target_local_to_world(float(f), (0.0, -0.13, 0.35)),
        ]
        if f >= 860:
            pts.append(C.target_local_to_world(float(f), (0.0, -0.15, -0.94)))
        for pt in pts:
            nx, ny, nd = QA.project_world_to_ndc(pt, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
            if abs(nx) > worst_b34_x:
                worst_b34_x, worst_b34_f = abs(nx), f
            if abs(nx) > 0.86 or ny < -0.48 or ny > 0.88 or nd < MIN_DEPTH_M:
                errs.append(f"B4 f={f} target/pellet out of frame NDC=({nx:+.2f},{ny:+.2f}) d={nd:.3f}m")
                break
    return errs, {"worst_b1_brand_x": worst_b1_brand, "worst_b34_x": worst_b34_x, "worst_b34_f": float(worst_b34_f)}


def main() -> int:
    t0 = time.perf_counter()
    samples = _collect_samples()
    results = [_evaluate_frame(tag, f) for tag, f in samples]
    extra_errs, stats = _audit_brand_and_swarm_bounds()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    bar = "=" * 118
    print(bar)
    print(
        f"9:16 FRAMING & 8-CORNER QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} "
        f"(AUTO sensor {SENSOR_W_MM:.2f}x{SENSOR_H_MM:.1f}mm) | {len(results)} checks"
    )
    print(bar)
    print(
        f"{'STAT':4s} | {'SAMPLE':28s} | {'FR':>4s} | {'TGT(X,Y)':13s} | {'CTR(X,Y)':13s} | "
        f"{'AABB_X':13s} | {'AABB_Y':13s} | {'DMIN':>5s} | {'LENS/F':10s}"
    )
    print("-" * 118)

    failed_rows: list[dict[str, Any]] = []
    advisory_rows: list[dict[str, Any]] = []
    for r in results:
        stat = "PASS" if r["passed"] else "FAIL"
        tx, ty, _ = r["tgt"]
        cx, cy, _ = r["ctr"]
        x0, x1 = r["aabb_x"]
        y0, y1 = r["aabb_y"]
        print(
            f"{stat:4s} | {r['tag']:28s} | {r['frame']:4d} | "
            f"({tx:+.2f},{ty:+.2f})  | ({cx:+.2f},{cy:+.2f})  | "
            f"[{x0:+.2f},{x1:+.2f}] | [{y0:+.2f},{y1:+.2f}] | "
            f"{r['min_d']:5.3f} | {r['lens']:4.1f}mm/{r['fstop']:.1f}"
        )
        if not r["passed"]:
            failed_rows.append(r)
        if r["advisories"]:
            advisory_rows.append(r)

    print(bar)
    print(
        f"BRAND & SWARM LOCK: B1 worst trigger/shell/brand |NDC X| = {stats['worst_b1_brand_x']:.3f} (<= 0.78) | "
        f"B3-B4 worst ALL-9-pellets+wad |NDC X| = {stats['worst_b34_x']:.3f} at f={int(stats['worst_b34_f'])} (<= 0.78)"
    )
    print(bar)
    if advisory_rows:
        print(f"TIGHT MACRO / DoF ADVISORIES ({len(advisory_rows)}/{len(results)} samples, non-blocking):")
        for r in advisory_rows:
            print(f"  [INFO] {r['tag']:28s} (f={r['frame']:4d}): {', '.join(r['advisories'])}")
        print(bar)

    if failed_rows or extra_errs:
        print(f"FAILED: {len(failed_rows)} sample(s), {len(extra_errs)} brand/swarm check(s) failed ({elapsed_ms:.1f} ms):")
        for r in failed_rows:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        for e in extra_errs[:12]:
            print(f"  [FAIL] {e}")
        return 1

    print(
        f"PASSED: 100% ({len(results)}/{len(results)}) 9:16 target, 8-corner AABB, brand & ALL-9-pellets+wad QA "
        f"in {elapsed_ms:.1f} ms."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
