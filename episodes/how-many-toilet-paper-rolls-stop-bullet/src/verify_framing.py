#!/usr/bin/env python3
"""verify_framing.py — Pure-Python (`ZERO bpy`, <0.2s) 9:16 NDC, 8-Corner AABB, Zero-Parallax, Brand & Continuity QA for S3-11 (<= 240 lines)."""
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
import tp_contract as C  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))

TGT_MAX_ABS_X = 0.45
TGT_MIN_Y = -0.24
TGT_MAX_Y = 0.60
CTR_MIN_Y = -0.44  # Strictly above subtitle zone (NDC Y = -0.562)
MIN_DEPTH_M = 0.12
MIN_OV_X = 0.30
MIN_OV_Y = 0.14


def _proj(pt: tuple[float, float, float], pose: dict[str, Any]) -> tuple[float, float, float]:
    return QA.project_world_to_ndc(
        pt, pose["loc"], pose["tgt"], float(pose["lens"]), float(pose["roll_deg"]), SENSOR_H_MM, SENSOR_W_MM,
    )


def _check_camera_continuity_and_cuts() -> list[str]:
    """Assert ZERO frozen tripod holds AND ZERO unmarked camera jumps across all 1..1440 frames."""
    issues: list[str] = []
    cut_set = set(C.HARD_CUT_PRE_FRAMES)
    for name, f0, f1 in C.SUBSHOTS:
        for fr in range(f0, f1 - 12, 18):
            if fr in cut_set or (fr + 12) in cut_set:
                continue
            p0, p1 = C.camera_pose_at(float(fr)), C.camera_pose_at(float(fr + 12))
            if math.dist(p0["loc"], p1["loc"]) < 0.002 and math.dist(p0["tgt"], p1["tgt"]) < 0.001 and abs(p1["lens"] - p0["lens"]) < 0.05:
                issues.append(f"frozen_hold:{name}:f={fr}..{fr+12}")
    for fr in range(1, C.TOTAL_FRAMES):
        if fr in cut_set:
            continue
        p0, p1 = C.camera_pose_at(float(fr)), C.camera_pose_at(float(fr + 1))
        dl, dt = math.dist(p0["loc"], p1["loc"]), math.dist(p0["tgt"], p1["tgt"])
        if dl > 0.08 or dt > 0.08:
            issues.append(f"unmarked_jump:f={fr}->{fr+1}:dloc={dl:.3f}m,dtgt={dt:.3f}m")
    return issues


def _evaluate_frame(tag: str, f: int) -> dict[str, Any]:
    pose = C.camera_pose_at(float(f))
    loc, tgt = pose["loc"], pose["tgt"]
    lens, fstop, roll = float(pose["lens"]), float(pose["fstop"]), float(pose["roll_deg"])

    tx, ty, td = _proj(tgt, pose)
    a0, a1 = C.hero_aabb_at(float(f))
    ctr = (0.5 * (a0[0] + a1[0]), 0.5 * (a0[1] + a1[1]), 0.5 * (a0[2] + a1[2]))
    cx, cy, _ = _proj(ctr, pose)

    box = QA.check_aabb_8corners(
        a0, a1, loc, tgt, lens, roll,
        max_abs_x=0.86, min_y=-0.52, max_y=0.78, min_depth=MIN_DEPTH_M,
        sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
    )
    xs = [_proj((x, y, z), pose)[0] for x in (a0[0], a1[0]) for y in (a0[1], a1[1]) for z in (a0[2], a1[2])]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y, min_d = box["min_y"], box["max_y"], box["min_depth"]
    ov_x = max(0.0, min(max_x, 1.0) - max(min_x, -1.0))
    ov_y = max(0.0, min(max_y, 0.90) - max(min_y, -0.50))

    failures: list[str] = []
    if abs(tx) > TGT_MAX_ABS_X:
        failures.append(f"tgt|X|={abs(tx):.3f}>{TGT_MAX_ABS_X}")
    if not (TGT_MIN_Y <= ty <= TGT_MAX_Y):
        failures.append(f"tgtY={ty:+.3f} not in [{TGT_MIN_Y},{TGT_MAX_Y}]")
    if td < MIN_DEPTH_M:
        failures.append(f"tgt_depth={td:.3f}<{MIN_DEPTH_M}")
    if cy < CTR_MIN_Y or cy > 0.72:
        failures.append(f"ctrY={cy:+.3f} outside [{CTR_MIN_Y},+0.72]")
    if not box["passed"]:
        failures.extend(box["violations"])
    if ov_x < MIN_OV_X or ov_y < MIN_OV_Y:
        failures.append(f"low_overlap ov=({ov_x:.2f},{ov_y:.2f})")
    if float(loc[1]) >= 0.0:
        failures.append(f"180deg_axis cam_y={loc[1]:+.3f}>=0")

    max_ray_y = C.Y_LANE2 + 0.02 if f >= 895 else 0.03
    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=max_ray_y)
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}>{max_ray_y:.3f}")

    # Active projectile inside safe bounds when live (Shot 6B leads ahead to settle on Gold 16 before Bullet 2 blasts past at f=1214)
    in_6b_gate_wait = (1165 <= f <= 1208) or (1224 <= f <= 1227)
    if ((18 <= f <= 894) or (1138 <= f <= C.TOTAL_FRAMES)) and not in_6b_gate_wait:
        bst = C.bullet1_state_at(float(f)) if f <= 894 else C.bullet2_state_at(float(f))
        bnx, bny, bnd = _proj((bst["nose_x"], bst["y"], 0.0), pose)
        if bnd < MIN_DEPTH_M or abs(bnx) > 0.86 or not (-0.48 <= bny <= 0.72):
            failures.append(f"bullet_crop=({bnx:+.2f},{bny:+.2f},d={bnd:.2f})")

    # Full .50 AE Desert Eagle uncropped on gun-fire hero beats (Shot 1 & Shot 6B start)
    if f in (22, 68, 1146):
        yl = C.Y_LANE1 if f < 100 else C.Y_LANE2
        rx, ry_ndc, rd = _proj((-0.453, yl, 0.0), pose)
        mx, _, md = _proj((C.X_MUZZLE, yl, 0.0), pose)
        if rd < MIN_DEPTH_M or md < MIN_DEPTH_M or abs(rx) > 0.85 or abs(mx) > 0.85 or ry_ndc < -0.44:
            failures.append(f"gun_crop rear=({rx:+.2f},{ry_ndc:+.2f}) muz={mx:+.2f}")

    # Zero-parallax Vernier caliper alignment, separated numeral bottom (Z=-0.114m) & raised Gold Gate Header (Z=+0.168m)
    if f in (510, 660, 862, 1296):
        cal = C.caliper_state_at(float(f))
        yl = C.Y_LANE1 if cal["active_lane"] == 1 else C.Y_LANE2
        ry_w = C.Y_RAIL1_FRONT if cal["active_lane"] == 1 else C.Y_RAIL2_FRONT
        bnx, _, _ = _proj((cal["nose_x"], yl, 0.0), pose)
        snx, _, snd = _proj((cal["nose_x"], ry_w, C.Z_RAIL_CTR), pose)
        _, num_bot_y, _ = _proj((cal["nose_x"], ry_w, C.CALIPER_NUM_Z_BOT), pose)
        _, gate_top_y, gtd = _proj((cal["nose_x"], yl, C.GATE_HEADER_Z_MAX), pose)
        min_cal_y = -0.375 if f in (862, 1296) else -0.400  # >=180px above -0.562 on Gold 16 & Gold 26 locks
        if snd < MIN_DEPTH_M or abs(bnx - snx) > 0.015:
            failures.append(f"parallax_f{f} dx={abs(bnx - snx):.4f}>0.015")
        if num_bot_y < min_cal_y:
            failures.append(f"caliper_num_sub_f{f} botY={num_bot_y:+.3f}<{min_cal_y:+.3f}")
        if f in (862, 1296) and (gtd < MIN_DEPTH_M or gate_top_y > 0.78):
            failures.append(f"gate_hdr_crop_f{f} topY={gate_top_y:+.3f}>+0.78")

    # Shot 6B pass-16 (f=1214): raised Gold 16 Gate across both lanes + Bullet 2 unclipped + near-zero pan velocity
    if f == 1214:
        for yl in (C.Y_LANE1, C.Y_LANE2):
            gx, gy, gd = _proj((C.LANE1_STOP_X, yl, C.GATE_HEADER_Z_MAX), pose)
            if gd < MIN_DEPTH_M or abs(gx) > 0.85 or not (-0.42 <= gy <= 0.78):
                failures.append(f"pass16_gate_crop=({gx:+.2f},{gy:+.2f})")
        p_next = C.camera_pose_at(1215.0)
        pan_v = max(math.dist(loc, p_next["loc"]), math.dist(tgt, p_next["tgt"]))
        if pan_v > 0.003:
            failures.append(f"pass16_pan_blur_vel={pan_v:.4f}>0.003m/f")

    # Shot 7B diagonal payoff (f >= 1346): BOTH Gold 16 & Gold 26 Gates unclipped + true diagonal vertical sweep
    if f >= 1346:
        g16_pts = [_proj((C.LANE1_STOP_X, y, z), pose) for y in (C.Y_LANE1, C.Y_LANE2) for z in (C.Z_RAIL_BOT, C.GATE_HEADER_Z_MAX)]
        g26_pts = [_proj((C.LANE2_STOP_X, C.Y_LANE2, z), pose) for z in (C.Z_RAIL_BOT, C.GATE_HEADER_Z_MAX)]
        for gt_tag, pts in (("gate16", g16_pts), ("gate26", g26_pts)):
            gxs, gys, gds = [p[0] for p in pts], [p[1] for p in pts], [p[2] for p in pts]
            if min(gds) < MIN_DEPTH_M or max(abs(min(gxs)), abs(max(gxs))) > 0.85 or min(gys) < -0.42 or max(gys) > 0.72:
                failures.append(f"payoff_{gt_tag}_crop X=[{min(gxs):+.2f},{max(gxs):+.2f}] Y=[{min(gys):+.2f},{max(gys):+.2f}]")
        diag_dy = max(p[1] for p in g26_pts) - min(p[1] for p in g16_pts)
        if diag_dy < 0.45:
            failures.append(f"payoff_flat_ribbon diag_dY={diag_dy:.3f}<0.45")

    # GOYAL S MO 3D nameplate clip audit on Shot 2 (f=128), diagonal payoff (f=1416) & half-clip check on all QA frames
    if f in C.QA_HERO_FRAMES:
        for b_tag, bpos, hx, hz, exp_vis, lim_x in (
            ("front", C.BRAND_POS, C.BRAND_PLATE_HALF_X, C.BRAND_PLATE_HALF_Z, f == 128, 0.80),
            ("payoff", C.BRAND_PAYOFF_POS, C.BRAND_PAYOFF_HALF_X, C.BRAND_PAYOFF_HALF_Z, f == 1416, 0.82),
        ):
            corners = [_proj((bpos[0] + dx, bpos[1], bpos[2] + dz), pose) for dx in (-hx, hx) for dz in (-hz, hz)]
            bxs, bys, bds = [p[0] for p in corners], [p[1] for p in corners], [p[2] for p in corners]
            any_in = min(bds) > 0.10 and max(bxs) > -1.01 and min(bxs) < 1.01 and max(bys) > -1.01 and min(bys) < 1.01
            if exp_vis and (min(bds) < 0.10 or max(abs(min(bxs)), abs(max(bxs))) > lim_x or min(bys) < -0.44):
                failures.append(f"brand_{b_tag}_clip X=[{min(bxs):+.2f},{max(bxs):+.2f}] Y=[{min(bys):+.2f},{max(bys):+.2f}]")
            elif (not exp_vis) and any_in and (max(abs(min(bxs)), abs(max(bxs))) > 0.86 or min(bys) < -0.46):
                failures.append(f"brand_{b_tag}_halfclip X=[{min(bxs):+.2f},{max(bxs):+.2f}]")

    advisories: list[str] = []
    fdist = C.focus_distance_at(float(f), loc, tgt)
    dof = QA.audit_macro_dof_sharpness(fdist, lens, fstop, box["depth_span_m"])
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
    cont_issues = _check_camera_continuity_and_cuts()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    bar = "=" * 116
    print(bar)
    print(f"9:16 FRAMING, ZERO-PARALLAX & CONTINUITY QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} | {len(results)} checks")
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
    print(f"PASSED: 100% ({len(results)}/{len(results)}) 9:16 NDC, AABB, parallax, branding, continuity & DoF QA in {elapsed_ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
