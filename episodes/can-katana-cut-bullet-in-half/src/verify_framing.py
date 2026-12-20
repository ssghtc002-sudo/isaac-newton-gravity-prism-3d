#!/usr/bin/env python3
"""verify_framing.py — V2 Pure-Python (`ZERO bpy`) 9:16 NDC, AABB, Subtitle-Clear Brand, Oblique Split & Kissaki QA (<= 225 lines)."""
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

import katana_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))

TGT_MAX_ABS_X = 0.45
TGT_MIN_Y = -0.24
TGT_MAX_Y = 0.60
CTR_MIN_Y = -0.46  # Strictly clear of pixel-locked subtitle band (NDC Y = -0.562)
MIN_DEPTH_M = 0.12
MIN_OV_X = 0.28
MIN_OV_Y = 0.20
SUB_BAND_LO, SUB_BAND_HI = C.SUBTITLE_SPEC["band_ndc_y"]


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
    if cy < CTR_MIN_Y or cy > 0.72:
        failures.append(f"ctrY={cy:+.3f} outside [{CTR_MIN_Y},+0.72]")
    if max(abs(min_x), abs(max_x)) > 0.86:
        failures.append(f"aabb|X|={max(abs(min_x), abs(max_x)):.3f}>0.86")
    if min_y < -0.52 or max_y > 0.72:
        failures.append(f"aabbY=[{min_y:+.3f},{max_y:+.3f}] outside [-0.52,+0.72]")
    if ov_x < MIN_OV_X or ov_y < MIN_OV_Y:
        failures.append(f"low overlap ov=({ov_x:.2f},{ov_y:.2f})")
    if float(loc[1]) >= 0.0:
        failures.append(f"180deg axis cam_y={loc[1]:+.3f}>=0")
    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=0.008)
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}>0.008")

    # Shot 1A 3-plane Mute Test: bullet in left-center foreground AND gleaming katana edge looming on right third!
    if f <= 84:
        bx, _ = C.bullet_pose(float(f))
        bnx, bny, bnd = QA.project_world_to_ndc((bx, 0.0, 0.0), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        enx, _eny, end = QA.project_world_to_ndc((0.0, 0.0, 0.0), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if bnd < MIN_DEPTH_M or not (-0.45 <= bnx <= 0.05) or not (-0.42 <= bny <= 0.55):
            failures.append(f"1A_bullet=({bnx:+.2f},{bny:+.2f})")
        if end < MIN_DEPTH_M or not (0.35 <= enx <= 0.88):
            failures.append(f"1A_katana_edge_x={enx:+.2f} not in [0.35,0.88]")
    elif f <= 792:
        bx, _ = C.bullet_pose(float(f))
        bnx, bny, bnd = QA.project_world_to_ndc((bx, 0.0, 0.0), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if bnd < MIN_DEPTH_M or abs(bnx) > 0.84 or not (-0.50 <= bny <= 0.70):
            failures.append(f"bullet_crop=({bnx:+.2f},{bny:+.2f})")
    else:
        # Beat 3: oblique camera angle >= 30 deg to blade plane + BOTH halves framed & separating HORIZONTALLY (never stacked!)
        ang_deg = C.camera_blade_angle_deg(pose)
        if ang_deg < 30.0:
            failures.append(f"beat3_blade_ang={ang_deg:.1f}<30deg")
        h_ndc = []
        for side, lbl in ((-1, "half_near"), (+1, "half_far")):
            hp = C.split_half_pose(float(f), side)["loc"]
            hnx, hny, hnd = QA.project_world_to_ndc(hp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
            h_ndc.append((hnx, hny))
            if hnd < MIN_DEPTH_M or abs(hnx) > 0.82 or not (-0.50 <= hny <= 0.70):
                failures.append(f"{lbl}_crop=({hnx:+.2f},{hny:+.2f})")
        if f in (835, 975, 1140):
            dx_h = abs(h_ndc[0][0] - h_ndc[1][0])
            dy_h = abs(h_ndc[0][1] - h_ndc[1][1])
            if dx_h < max(0.12, 2.5 * dy_h):
                failures.append(f"vertical_stack dx={dx_h:.2f} dy={dy_h:.2f}")

    # Kissaki tip top-edge clearance (`NDC Y <= 0.88`) in full-blade shots (1B/early-1C f=85..360, 3B payoff f=1140..1236)
    if (85 <= f <= 360) or (f >= 1140):
        _kx, ky, kd = QA.project_world_to_ndc(C.KISSAKI_POS, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if kd > 0.1 and ky > 0.88:
            failures.append(f"kissaki_clip Y={ky:+.2f}>+0.88")
    if f == 488:
        d488 = math.dist(loc, tgt)
        if d488 > 0.90:
            failures.append(f"f488_push_in_too_far={d488:.3f}m>0.90m")

    # BRAND_POS clearance: NEVER inside subtitle band [-0.63,-0.49] during spoken frames; unclipped in 1B/early-1C/1140 or off-bottom in 488/975
    bx_p, by_p, bd_p = QA.project_world_to_ndc(C.BRAND_POS, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
    f_sp0, f_sp1 = C.SUBTITLE_SPEC["spoken_frames"]
    if f_sp0 <= f <= f_sp1 and bd_p > 0.1 and abs(bx_p) <= 1.05 and (SUB_BAND_LO <= by_p <= SUB_BAND_HI):
        failures.append(f"brand_in_subtitle=({bx_p:+.2f},{by_p:+.2f})")
    if (85 <= f <= 360) or f == 1140:
        if bd_p <= 0.1 or abs(bx_p) > 0.80 or not (-0.85 <= by_p <= -0.68):
            failures.append(f"brand_vise=({bx_p:+.2f},{by_p:+.2f}) outside [-0.85,-0.68]")
    if f in (488, 536, 975) and bd_p > 0.1 and (-1.05 < by_p < -0.85):
        failures.append(f"brand_bottom_clip_f{f}=({bx_p:+.2f},{by_p:+.2f})")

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


def _audit_all_spoken_brand_clearance() -> list[tuple[int, float, float]]:
    """Dense every-frame assertion: BRAND_POS NEVER collides with subtitle band [-0.63, -0.49] on ANY spoken frame."""
    f0, f1 = C.SUBTITLE_SPEC["spoken_frames"]
    collisions: list[tuple[int, float, float]] = []
    for f in range(int(f0), int(f1) + 1):
        pose = C.camera_pose_at(float(f))
        bx, by, bd = QA.project_world_to_ndc(
            C.BRAND_POS, pose["loc"], pose["tgt"], float(pose["lens"]), float(pose["roll_deg"]), SENSOR_H_MM, SENSOR_W_MM,
        )
        if bd > 0.1 and abs(bx) <= 1.05 and (SUB_BAND_LO <= by <= SUB_BAND_HI):
            collisions.append((f, bx, by))
    return collisions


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
    brand_collisions = _audit_all_spoken_brand_clearance()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    bar = "=" * 116
    print(bar)
    print(f"9:16 V2 FRAMING, BRAND & OBLIQUE SPLIT QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} | {len(results)} checks + 1161 spoken brand frames")
    print(bar)
    print(f"{'STAT':4s} | {'SAMPLE':32s} | {'FR':>4s} | {'TGT(X,Y)':13s} | {'CTR(X,Y)':13s} | {'AABB_X':13s} | {'AABB_Y':13s} | {'DMIN':>5s} | {'LENS/F':10s}")
    print("-" * 116)

    failed, advisories = [], []
    for r in results:
        stat = "PASS" if r["passed"] else "FAIL"
        tx, ty = r["tgt"]
        cx, cy = r["ctr"]
        x0, x1 = r["aabb_x"]
        y0, y1 = r["aabb_y"]
        print(
            f"{stat:4s} | {r['tag']:32s} | {r['frame']:4d} | ({tx:+.2f},{ty:+.2f})  | ({cx:+.2f},{cy:+.2f})  | "
            f"[{x0:+.2f},{x1:+.2f}] | [{y0:+.2f},{y1:+.2f}] | {r['min_d']:5.3f} | {r['lens']:4.1f}mm/{r['fstop']:.1f}"
        )
        if not r["passed"]:
            failed.append(r)
        if r["advisories"]:
            advisories.append(r)

    print(bar)
    print(f"BRAND_POS SUBTITLE-BAND CLEARANCE (f=5..1165, band [{SUB_BAND_LO:+.2f},{SUB_BAND_HI:+.2f}]): {len(brand_collisions)} collisions")
    if advisories:
        print(f"MACRO / DoF ADVISORIES ({len(advisories)}/{len(results)}, non-blocking):")
        for r in advisories:
            print(f"  [INFO] {r['tag']:32s} (f={r['frame']:4d}): {', '.join(r['advisories'])}")
    print(bar)
    if failed or brand_collisions:
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        if brand_collisions:
            print(f"  [FAIL] BRAND_POS subtitle collisions: {brand_collisions[:8]}")
        return 1
    print(f"PASSED: 100% ({len(results)}/{len(results)}) V2 9:16 NDC, AABB, oblique split, kissaki & spoken brand QA in {elapsed_ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
