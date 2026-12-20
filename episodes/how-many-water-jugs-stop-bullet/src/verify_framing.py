#!/usr/bin/env python3
"""verify_framing.py — Fast Pure-Python (`ZERO bpy`) 9:16 NDC, AABB, Branding & Clearance QA (<= 190 lines)."""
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

import studio_framing_qa as QA  # noqa: E402
import waterjugs_contract as C  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))

TGT_MAX_ABS_X = 0.45
TGT_MIN_Y = -0.24
TGT_MAX_Y = 0.60
CTR_MIN_Y = -0.46  # Strictly above subtitle zone (NDC Y = -0.562)
MIN_DEPTH_M = 0.20
MIN_OV_X = 0.36
MIN_OV_Y = 0.24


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

    # Verify BOTH bullets stay cleanly framed inside active shots
    r_p = C.rifle_bullet_pose(float(f))
    p_p = C.pistol_bullet_pose(float(f))
    for lbl, bp in (("556", (r_p["x"], 0.0, C.Z_TOP_LINE)), ("9mm", (p_p["x"], p_p["y"], p_p["z"]))):
        if f >= 151 or lbl in ("556", "9mm"):
            if f <= 150 or (lbl == "556" and r_p["intact"]) or (lbl == "9mm" and (f <= 384 or f >= 619)):
                bnx, bny, bnd = QA.project_world_to_ndc(bp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
                if bnd < MIN_DEPTH_M or abs(bnx) > 0.88 or not (-0.52 <= bny <= 0.72):
                    failures.append(f"{lbl}_crop=({bnx:+.2f},{bny:+.2f})")

    # Verify GOYAL S MO stencil on center steel rail stays 100% unclipped inside |NDC X| <= 0.82 on reveal & payoff
    if (151 <= f <= 384) or (f >= 1159):
        for sx in (-0.115, 0.0, 0.115):
            bp = (C.BRAND_POS[0] + sx, C.BRAND_POS[1], C.BRAND_POS[2])
            bx, by, bd = QA.project_world_to_ndc(bp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
            if bd < 0.2 or abs(bx) > 0.82 or by < -0.46:
                failures.append(f"brand_clip x={bx:+.3f},y={by:+.3f}")
                break

    # Verify ALL 6 bottom red caps unobstructed below top steel front rail at f=1245 & f=1410
    if f in (1245, 1410):
        z_rail_bot = C.RAIL_Z - 0.030
        z_cap_top = C.Z_BOT_SHELF + C.JUG_H + C.JUG_CAP_H
        for idx_c, xj in enumerate(C.JUG_XS):
            t_y = (C.RAIL_FRONT_Y - 0.0) / (float(loc[1]) - 0.0)
            z_at_rail = z_cap_top + (float(loc[2]) - z_cap_top) * t_y
            if z_at_rail >= z_rail_bot - 0.008:
                failures.append(f"bot_red_cap_{idx_c + 1}_occluded(z_ray={z_at_rail:+.3f}>={z_rail_bot - 0.008:+.3f})")
            cnx, cny, cnd = QA.project_world_to_ndc((xj, 0.0, z_cap_top - 0.01), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
            if cnd < MIN_DEPTH_M or abs(cnx) > 0.88 or not (-0.52 <= cny <= 0.72):
                failures.append(f"bot_red_cap_{idx_c + 1}_crop=({cnx:+.2f},{cny:+.2f})")

    # Verify f=1035 maintains >= 14 deg front-3/4 parallax yaw
    if f == 1035:
        yaw_deg = math.degrees(math.atan2(abs(float(loc[0]) - float(tgt[0])), abs(float(loc[1]) - float(tgt[1]))))
        if yaw_deg < 14.0:
            failures.append(f"f1035_flat_yaw={yaw_deg:.1f}deg<14.0deg")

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

    # Extra telemetry checks: f=1035 yaw & Beat 1B f=220->320 camera travel
    p1035 = C.camera_pose_at(1035.0)
    yaw_1035 = math.degrees(math.atan2(abs(p1035["loc"][0] - p1035["tgt"][0]), abs(p1035["loc"][1] - p1035["tgt"][1])))
    d_1b = math.dist(C.camera_pose_at(220.0)["loc"], C.camera_pose_at(320.0)["loc"])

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
    print(f"V3 CHECKS: f=1035 parallax yaw={yaw_1035:.1f}deg (>=14deg) | Beat 1B f220->320 travel={d_1b:.3f}m | f=1410 6x red caps unobstructed")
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
    print(f"PASSED: 100% ({len(results)}/{len(results)}) 9:16 NDC, AABB, branding, red-cap & parallax QA in {elapsed_ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
