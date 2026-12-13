#!/usr/bin/env python3
"""verify_framing.py — Pure-Python (`ZERO bpy`) 9:16 NDC & Clearance QA for `how-old-war-cannon-works` (<= 165 lines)."""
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

import cannon_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))
TGT_MAX_ABS_X, TGT_MIN_Y, TGT_MAX_Y = 0.45, -0.24, 0.60
CTR_MAX_ABS_X, CTR_MIN_Y, CTR_MAX_Y, MIN_DEPTH_M = 0.86, -0.52, 0.72, 0.15


def _active_focus_box(f: int, tgt: tuple[float, float, float]) -> tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]:
    """Return time-exact `(aabb_min, aabb_max, hero_center)` for the active moving mechanical subject."""
    a0, a1 = C.hero_aabb_at(float(f))
    if f <= 232:
        return (a0, a1, (C.powder_bag_x(float(f)), 0.0, C.BORE_Z))
    if f <= 450:
        _, bx = C.cannonball_pose(float(f))
        return (a0, a1, (0.5 * (a0[0] + a1[0]) if f >= 390 else bx, 0.0, C.BORE_Z))
    if f <= 1002:
        ctr = (C.TOUCHHOLE_X, 0.0, C.TOUCHHOLE_TOP_Z) if f <= 660 else (0.22, 0.0, C.BORE_Z)
        return (a0, a1, ctr)
    if f <= 1046:
        _, bx = C.cannonball_pose(float(f))
        return (a0, a1, (bx, 0.0, C.BORE_Z))
    if f <= 1215:
        _, bx = C.cannonball_pose(float(f))
        cx = bx if f >= C.EV["muzzle_exit"] + 10 else max(C.MUZZLE_X, bx)
        return (a0, a1, (cx, 0.0, C.BORE_Z))
    if f <= 1266:
        rd = C.target_ragdoll_state(float(f))
        return (a0, a1, (C.TARGET_X + rd["dx"] * 0.35, 0.0, C.BORE_Z - 0.04))
    return (a0, a1, (0.5 * (a0[0] + a1[0]), 0.0, 0.56))


def _evaluate_frame(tag: str, f: int) -> dict[str, Any]:
    pose = C.camera_pose_at(float(f))
    loc, tgt = pose["loc"], pose["tgt"]
    lens, fstop, roll = float(pose["lens"]), float(pose["fstop"]), float(pose["roll_deg"])

    tx, ty, td = QA.project_world_to_ndc(tgt, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)
    a0, a1, ctr = _active_focus_box(f, tgt)
    cx, cy, cd = QA.project_world_to_ndc(ctr, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)
    box = QA.check_aabb_8corners(
        a0, a1, loc, tgt, lens, roll,
        max_abs_x=CTR_MAX_ABS_X, min_y=CTR_MIN_Y, max_y=CTR_MAX_Y,
        min_depth=MIN_DEPTH_M, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
    )
    corners = [(x, y, z) for x in (a0[0], a1[0]) for y in (a0[1], a1[1]) for z in (a0[2], a1[2])]
    proj = [QA.project_world_to_ndc(c, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM) for c in corners]
    min_x, max_x = min(p[0] for p in proj), max(p[0] for p in proj)
    min_y, max_y = box["min_y"], box["max_y"]
    min_d = box["min_depth"]

    failures: list[str] = []
    if abs(tx) > TGT_MAX_ABS_X:
        failures.append(f"tgt|X|={abs(tx):.3f}>{TGT_MAX_ABS_X}")
    if not (TGT_MIN_Y <= ty <= TGT_MAX_Y):
        failures.append(f"tgtY={ty:+.3f} not in [{TGT_MIN_Y},{TGT_MAX_Y}]")
    if td < MIN_DEPTH_M or min_d < MIN_DEPTH_M:
        failures.append(f"depth(tgt={td:.3f},min={min_d:.3f})<{MIN_DEPTH_M}")
    if abs(cx) > CTR_MAX_ABS_X:
        failures.append(f"ctr|X|={abs(cx):.3f}>{CTR_MAX_ABS_X}")
    if cy < CTR_MIN_Y or cy > CTR_MAX_Y:
        failures.append(f"ctrY={cy:+.3f} not in [{CTR_MIN_Y},{CTR_MAX_Y}]")
    if not box["passed"]:
        failures.append(f"8-corner AABB: {'; '.join(box['violations'])}")
    if float(loc[1]) >= -0.80:
        failures.append(f"180deg axis cam_y={loc[1]:+.3f}>=-0.80")
    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=max(0.05, float(tgt[1]) + 0.02))
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}")

    dof = QA.audit_macro_dof_sharpness(math.dist(loc, tgt), lens, fstop, box["depth_span_m"], min_coverage_ratio=0.75)
    if not dof["passed"]:
        failures.append(f"thin_dof cov={dof['coverage']:.2f}<0.75 ({dof['dof_m']*1000:.1f}mm vs {box['depth_span_m']*1000:.1f}mm, rec f/{dof['recommended_fstop']:.1f})")

    return {
        "tag": tag, "frame": f, "tgt": (tx, ty, td), "ctr": (cx, cy, cd),
        "aabb_x": (min_x, max_x), "aabb_y": (min_y, max_y), "min_d": min_d,
        "dof_cov": dof["coverage"], "passed": not failures, "failures": failures,
    }


def _verify_physics_invariants() -> list[str]:
    errs: list[str] = []
    if abs(C.powder_bag_x(float(C.EV["powder_ram_thud"])) - C.BAG_SEATED_X) > 1e-4:
        errs.append("powder bag not seated at EV['powder_ram_thud']=174")
    if abs(C.cannonball_pose(float(C.EV["ball_seat_clank"]))[1] - C.BALL_SEATED_X) > 1e-4:
        errs.append("iron cannonball not seated at EV['ball_seat_clank']=396")
    bag_front = C.BAG_SEATED_X + C.BAG_LEN_M * 0.5
    wad_ctr = C.BALL_SEATED_X - C.BALL_R_M - C.WADDING_GAP_BALL_M
    wad_rear, wad_front = wad_ctr - C.WADDING_LEN_M * 0.5, wad_ctr + C.WADDING_LEN_M * 0.5
    ball_rear = C.BALL_SEATED_X - C.BALL_R_M
    if wad_rear - bag_front < 0.002:
        errs.append(f"wadding penetrates/grazes bag ({(wad_rear - bag_front)*1000:.1f}mm < 2.0mm)")
    if ball_rear - wad_front < 0.0015:
        errs.append(f"wadding penetrates/grazes ball ({(ball_rear - wad_front)*1000:.1f}mm < 1.5mm)")
    max_ram_step = max(abs(C.ramrod_head_x(float(f))[1] - C.ramrod_head_x(float(f - 1))[1]) for f in range(11, 449))
    if max_ram_step > 0.22:
        errs.append(f"ramrod 1-frame teleport detected ({max_ram_step:.3f}m/f > 0.22m/f)")
    if abs(C.cannonball_pose(float(C.EV["muzzle_exit"]))[1] - C.MUZZLE_X) > 1e-4:
        errs.append(f"iron cannonball not at muzzle at EV['muzzle_exit']={C.EV['muzzle_exit']}")
    if C.cannonball_pose(1266.0)[1] <= C.MUZZLE_X + 5.0:
        errs.append("supersonic iron ball flight did not clear +5m past muzzle")
    rx_snap = C.carriage_recoil_x(float(C.EV["rope_taut_snap"]))
    if abs(rx_snap - C.RECOIL_STROKE_M) > 1e-3:
        errs.append(f"carriage recoil at rope_taut_snap={rx_snap:.3f}m != {C.RECOIL_STROKE_M:.3f}m")
    rope = C.breeching_rope_state(float(C.EV["rope_taut_snap"]))
    if rope["tension"] < 0.99 or rope["sag_m"] > 0.015:
        errs.append(f"breeching rope not taut at f=1478 (tension={rope['tension']:.2f}, sag={rope['sag_m']:.3f})")
    return errs


def _collect_samples() -> list[tuple[str, int]]:
    out = [(f"{n}:{k}", f) for n, f0, f1 in C.SUBSHOTS for k, f in (("start", int(f0)), ("mid", (int(f0) + int(f1)) // 2), ("end", int(f1)))]
    out.extend((f"QA_HERO_f{f}", int(f)) for f in C.QA_HERO_FRAMES)
    out.extend((f"EV_{k}", int(v)) for k, v in (("bag_seat", 174), ("ball_start", 240), ("ball_seat", 396), ("xray_mid", 1028), ("muzzle", C.EV["muzzle_exit"]), ("face_impact", C.TARGET_IMPACT_F), ("rope_snap", 1478)))
    return out


def main() -> int:
    t0 = time.perf_counter()
    results = [_evaluate_frame(tag, f) for tag, f in _collect_samples()]
    inv_errs = _verify_physics_invariants()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    bar = "=" * 124
    print(f"{bar}\n9:16 HARD FRAMING, 8-CORNER AABB & DoF QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} ({SENSOR_W_MM:.2f}x{SENSOR_H_MM:.1f}mm) | {len(results)} checks\n{bar}")
    print(f"{'STAT':4s} | {'SAMPLE':36s} | {'FR':>4s} | {'TGT(X,Y)':13s} | {'CTR(X,Y)':13s} | {'AABB_X':13s} | {'AABB_Y':13s} | {'DoF':>5s}\n" + "-" * 124)
    failed = [r for r in results if not r["passed"]]
    for r in results:
        tx, ty, _ = r["tgt"]
        cx, cy, _ = r["ctr"]
        x0, x1 = r["aabb_x"]
        y0, y1 = r["aabb_y"]
        cov = " inf " if math.isinf(r["dof_cov"]) else f"{r['dof_cov']:5.2f}"
        print(f"{'PASS' if r['passed'] else 'FAIL':4s} | {r['tag']:36s} | {r['frame']:4d} | ({tx:+.2f},{ty:+.2f})  | ({cx:+.2f},{cy:+.2f})  | [{x0:+.2f},{x1:+.2f}] | [{y0:+.2f},{y1:+.2f}] | {cov}")
    print(bar)
    if failed or inv_errs:
        for e in inv_errs:
            print(f"  [FAIL] INVARIANT: {e}")
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        return 1
    print(f"PASSED: 100% ({len(results)}/{len(results)}) HARD 9:16 8-corner AABB, macro DoF>=0.75, clearance & cannon physics QA in {elapsed_ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
