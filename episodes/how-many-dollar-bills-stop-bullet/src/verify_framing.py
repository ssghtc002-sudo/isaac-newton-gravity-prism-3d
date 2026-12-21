#!/usr/bin/env python3
"""verify_framing.py — Pure-Python (`ZERO bpy`) V3 9:16 NDC, AABB, Brand Clip/Out-of-Frame, Parallax & Continuity QA (<= 230 lines)."""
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

import dollars_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))

TGT_MAX_ABS_X = 0.45
TGT_MIN_Y = -0.24
TGT_MAX_Y = 0.60
CTR_MIN_Y = -0.46  # Strictly above subtitle zone (NDC Y = -0.562)
MIN_DEPTH_M = 0.12
MIN_OV_X = 0.34
MIN_OV_Y = 0.22


def _aabb_corners(a0: tuple[float, float, float], a1: tuple[float, float, float]) -> list[tuple[float, float, float]]:
    return [
        (x, y, z)
        for x in (float(a0[0]), float(a1[0]))
        for y in (float(a0[1]), float(a1[1]))
        for z in (float(a0[2]), float(a1[2]))
    ]


def _check_camera_continuity() -> list[str]:
    """Assert ZERO frozen tripod holds across every shot (continuous non-stop camera motion!)."""
    issues: list[str] = []
    cut_set = set(C.HARD_CUT_PRE_FRAMES)
    for name, f0, f1 in C.SUBSHOTS:
        for fr in range(f0, f1 - 12, 18):
            if fr in cut_set or (fr + 12) in cut_set:
                continue
            p0 = C.camera_pose_at(float(fr))
            p1 = C.camera_pose_at(float(fr + 12))
            d_loc = math.dist(p0["loc"], p1["loc"])
            d_tgt = math.dist(p0["tgt"], p1["tgt"])
            d_lens = abs(float(p1["lens"]) - float(p0["lens"]))
            if d_loc < 0.002 and d_tgt < 0.001 and d_lens < 0.05:
                issues.append(f"frozen_hold {name} f={fr}..{fr+12} (dloc={d_loc:.4f})")
    return issues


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
    if td < MIN_DEPTH_M or min_d < MIN_DEPTH_M:
        failures.append(f"depth_clip td={td:.3f} min_d={min_d:.3f}")
    if cy < CTR_MIN_Y or cy > 0.72:
        failures.append(f"ctrY={cy:+.3f} outside [{CTR_MIN_Y},+0.72]")
    if max(abs(min_x), abs(max_x)) > 0.86:
        failures.append(f"aabb|X|={max(abs(min_x), abs(max_x)):.3f}>0.86")
    if min_y < -0.52 or max_y > 0.72:
        failures.append(f"aabbY=[{min_y:+.3f},{max_y:+.3f}] outside [-0.52,+0.72]")
    if ov_x < MIN_OV_X or ov_y < MIN_OV_Y:
        failures.append(f"low_overlap ov=({ov_x:.2f},{ov_y:.2f})")
    if float(loc[1]) >= 0.0:
        failures.append(f"180deg_axis cam_y={loc[1]:+.3f}>=0")

    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=0.005)
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}>0.005")

    if 18 <= f <= C.TOTAL_FRAMES:
        bx_n, _, ls, _ = C.bullet_pose(float(f))
        b_ctr = (bx_n - 0.5 * C.BULLET_LEN * ls, 0.0, 0.0)
        bnx, bny, bnd = QA.project_world_to_ndc((bx_n, 0.0, 0.0), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        bcx, bcy, bcd = QA.project_world_to_ndc(b_ctr, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if bnd < MIN_DEPTH_M or bcd < MIN_DEPTH_M or abs(bnx) > 0.86 or abs(bcx) > 0.86 or not (-0.52 <= bny <= 0.72):
            failures.append(f"bullet_crop nose=({bnx:+.2f},{bny:+.2f}) ctr=({bcx:+.2f},{bcy:+.2f})")

    # Full-clamp shots: GOYAL S MO stencil + 700 tick mark 100% unclipped
    wide_clamp = (79 <= f <= 575) or (965 <= f <= 1180) or (f >= 1430)
    if wide_clamp:
        for sx in (-0.080, 0.0, 0.080):
            bp = (C.BRAND_POS[0] + sx, C.BRAND_POS[1], C.BRAND_POS[2])
            bx, by, bd = QA.project_world_to_ndc(bp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
            if bd < 0.10 or abs(bx) > 0.80 or by < -0.46:
                failures.append(f"brand_clip x={bx:+.3f},y={by:+.3f}")
                break
        t7x, t7y, t7d = QA.project_world_to_ndc((C.scale_mark_x(700), -C.CLAMP_Y_HALF - 0.0026, -0.0825), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if t7d < 0.10 or abs(t7x) > 0.90 or t7y < -0.46:
            failures.append(f"scale700_clip x={t7x:+.3f},y={t7y:+.3f}")

    # P0 #3: At macro dive (f=740, 890), GOYAL S MO top plate MUST be 100% off-bottom (NDC Y < -1.08)!
    if f in (740, 890):
        b_top_ys = [
            QA.project_world_to_ndc((C.BRAND_POS[0] + sx, C.BRAND_POS[1], C.BRAND_POS[2] + C.BRAND_PLATE_HALF_Z), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)[1]
            for sx in (-C.BRAND_PLATE_HALF_X, 0.0, C.BRAND_PLATE_HALF_X)
        ]
        if max(b_top_ys) >= -1.08:
            failures.append(f"brand_half_clip_f{f} maxY={max(b_top_ys):+.3f}>=-1.08")

    # V8 Beat 2B orthogonal macro tracking: bullet abreast of caliper (|dx|<=0.025, |nx_slider|<=0.12), 400/500 visible, 0 top teal!
    if f in (740, 890):
        bx_f = C.bullet_nose_x(float(f))
        bnx_f, bny_f, _ = QA.project_world_to_ndc((bx_f, 0.0, 0.0), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        snx_f, sny_f, snd_f = QA.project_world_to_ndc((bx_f, -C.CLAMP_Y_HALF - 0.0048, -0.0645), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if snd_f < 0.10 or abs(snx_f) > 0.12 or abs(bnx_f - snx_f) > 0.025 or not (0.05 <= bny_f <= 0.28):
            failures.append(f"macro_ortho_f{f} bul=({bnx_f:+.3f},{bny_f:+.3f}) sld=({snx_f:+.3f},{sny_f:+.3f}) dx={abs(bnx_f - snx_f):.4f}")
        b_num = 400 if f == 740 else 500
        tx_s, ty_s, td_s = QA.project_world_to_ndc((C.scale_mark_x(b_num), -C.CLAMP_Y_HALF - 0.0026, -0.0825), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if td_s < 0.10 or abs(tx_s) > 0.82 or not (-0.82 <= ty_s <= -0.35):
            failures.append(f"scale{b_num}_invisible_f{f} x={tx_s:+.3f},y={ty_s:+.3f}")
        top_f = QA.project_world_to_ndc((bx_f, -C.CLAMP_Y_HALF, C.CLAMP_Z_TOP), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)[1]
        top_r = QA.project_world_to_ndc((bx_f, +C.CLAMP_Y_HALF, C.CLAMP_Z_TOP), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)[1]
        if max(top_f, top_r) < 1.03:
            failures.append(f"top_teal_sliver_f{f} topMaxY={max(top_f, top_r):+.3f}<1.03")

    # V8 Beat 3B (f=1340): bullet in [+0.14,+0.28], 600 bottom >= -0.44 (clear above subtitle!), 0 parallax, brand clear & unclipped!
    if f == 1340:
        for b_num in (500, 600, 700):
            mx, my, md = QA.project_world_to_ndc((C.scale_mark_x(b_num), -C.CLAMP_Y_HALF - 0.0026, -0.0825), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
            if md < 0.10 or abs(mx) > 0.82 or not (-0.44 <= my <= -0.25):
                failures.append(f"scale{b_num}_sub_clear_f1340 x={mx:+.3f},y={my:+.3f}")
        s6_bot_y = QA.project_world_to_ndc((C.X_SCALE_600, -C.CLAMP_Y_HALF - 0.0026, -0.0851), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)[1]
        if s6_bot_y < -0.44:
            failures.append(f"scale600_bottom_low_f1340 y={s6_bot_y:+.3f}<-0.44")
        s6x, _, _ = QA.project_world_to_ndc((C.X_SCALE_600, -C.CLAMP_Y_HALF - 0.0026, -0.0825), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        nx6, ny6, _ = QA.project_world_to_ndc((C.bullet_nose_x(1340.0), 0.0, 0.0), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if abs(nx6 - s6x) > 0.02 or not (0.14 <= ny6 <= 0.28):
            failures.append(f"f1340_align_fail bul=({nx6:+.3f},{ny6:+.3f}) diff={abs(nx6 - s6x):.4f}")
        b_top_1340 = QA.project_world_to_ndc((C.BRAND_POS[0] + C.BRAND_PLATE_HALF_X, C.BRAND_POS[1], C.BRAND_POS[2] + C.BRAND_PLATE_HALF_Z), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)[1]
        b_txt_rx = QA.project_world_to_ndc((0.2327, C.BRAND_POS[1], -0.1256), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)[0]
        if b_top_1340 >= -0.68 or b_txt_rx > -1.00:
            failures.append(f"brand_f1340_fail topY={b_top_1340:+.3f} txtRx={b_txt_rx:+.3f}")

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
    cont_issues = _check_camera_continuity()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    bar = "=" * 116
    print(bar)
    print(f"9:16 FRAMING & CONTINUITY QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} | {len(results)} checks")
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
    if failed or cont_issues:
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        for ci in cont_issues:
            print(f"  [FAIL] continuity: {ci}")
        return 1
    print(f"PASSED: 100% ({len(results)}/{len(results)}) 9:16 NDC, AABB, branding, parallax, continuity & clearance QA in {elapsed_ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
