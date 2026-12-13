#!/usr/bin/env python3
"""verify_framing.py — Pure-Python (`ZERO bpy`) 9:16 NDC & Hard DoF QA for `how-molotov-cocktail-explodes` (<= 175 lines)."""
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
import molotov_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))
TGT_MAX_ABS_X, TGT_MIN_Y, TGT_MAX_Y = 0.45, -0.24, 0.60
CTR_MIN_Y, CTR_MAX_Y, MIN_DEPTH_M = -0.52, 0.72, 0.12


def _evaluate_frame(tag: str, f: int) -> dict[str, Any]:
    pose = CAM.camera_pose_at(float(f))
    loc, tgt = pose["loc"], pose["tgt"]
    lens, fstop, roll = float(pose["lens"]), float(pose["fstop"]), float(pose["roll_deg"])

    tx, ty, td = QA.project_world_to_ndc(tgt, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)
    a0, a1, ctr = CAM.hero_focus_aabb_at(float(f))
    cx, cy, cd = QA.project_world_to_ndc(ctr, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)

    corners = [(x, y, z) for x in (a0[0], a1[0]) for y in (a0[1], a1[1]) for z in (a0[2], a1[2])]
    proj = [QA.project_world_to_ndc(c, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM) for c in corners]
    min_x, max_x = min(p[0] for p in proj), max(p[0] for p in proj)
    min_y, max_y = min(p[1] for p in proj), max(p[1] for p in proj)
    min_d, max_d = min(p[2] for p in proj), max(p[2] for p in proj)

    failures: list[str] = []
    if abs(tx) > TGT_MAX_ABS_X:
        failures.append(f"tgt|X|={abs(tx):.3f}>{TGT_MAX_ABS_X}")
    if not (TGT_MIN_Y <= ty <= TGT_MAX_Y):
        failures.append(f"tgtY={ty:+.3f} not in [{TGT_MIN_Y},{TGT_MAX_Y}]")
    if td < MIN_DEPTH_M or min_d < MIN_DEPTH_M:
        failures.append(f"depth(tgt={td:.3f},min={min_d:.3f})<{MIN_DEPTH_M}")
    if cy < CTR_MIN_Y:
        failures.append(f"ctrY={cy:+.3f}<{CTR_MIN_Y} (subtitle zone)")
    if cy > CTR_MAX_Y:
        failures.append(f"ctrY={cy:+.3f}>{CTR_MAX_Y} (top crop)")
    if max(abs(min_x), abs(max_x)) > 0.86:
        failures.append(f"8-corner |NDC X|={max(abs(min_x), abs(max_x)):.3f}>0.86")
    if min_y < -0.52 or max_y > 0.72:
        failures.append(f"8-corner NDC Y=[{min_y:+.3f},{max_y:+.3f}] outside [-0.52,+0.72]")
    if float(loc[1]) >= 0.0:
        failures.append(f"180deg axis cam_y={loc[1]:+.3f}>=0")
    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=max(0.05, float(tgt[1]) + 0.02))
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}")

    # Hard thin-lens macro DoF sharpness gate (ZERO blurry macro cutaways!)
    focus_d = max(0.12, math.dist(loc, tgt))
    span_m = max(0.02, max_d - min_d)
    dof = QA.audit_macro_dof_sharpness(focus_d, lens, fstop, span_m, min_coverage_ratio=0.75)
    if not dof["passed"]:
        failures.append(
            f"HARD_DOF fail: dof={dof['dof_m']*1000:.1f}mm vs span={span_m*1000:.1f}mm "
            f"(cov={dof['coverage']:.2f} @ {lens:.0f}mm f/{fstop:.1f} -> rec f/{dof['recommended_fstop']:.1f})"
        )

    return {
        "tag": tag, "frame": f, "tgt": (tx, ty, td), "ctr": (cx, cy, cd),
        "aabb_x": (min_x, max_x), "aabb_y": (min_y, max_y), "min_d": min_d,
        "fstop": fstop, "dof_cov": dof["coverage"], "passed": not failures, "failures": failures,
    }


def _verify_physics_invariants() -> list[str]:
    errs: list[str] = []
    # Cutaway MUST be 100% sealed on intact shots & before robotic bottle toss
    for f_chk in (1, 190, C.EV["cutaway_close"], C.EV["bottle_toss"], C.EV["glass_shatter"]):
        cv = C.cutaway_and_headspace_state(float(f_chk))["cutaway"]
        if cv > 1e-4:
            errs.append(f"cutaway={cv:.3f} != 0 at sealed frame f={f_chk}")
    # Cutaway MUST be fully open on Beat 1B & 1C hero frames
    for f_open in (300, 620):
        cv = C.cutaway_and_headspace_state(float(f_open))["cutaway"]
        if cv < 0.98:
            errs.append(f"cutaway={cv:.3f} < 0.98 at cutaway hero frame f={f_open}")
    # Bottle intact before shatter and shattered at EV["glass_shatter"]
    if not C.bottle_kinematics_at(float(C.EV["glass_shatter"] - 1))["intact"]:
        errs.append("bottle must remain intact until frame before glass_shatter")
    if C.bottle_kinematics_at(float(C.EV["glass_shatter"]))["intact"]:
        errs.append("bottle must shatter at EV['glass_shatter']")
    # Exact 300ms (18f) digital BGM silence window
    sil_f = C.EV["bgm_resume"] - C.EV["bgm_silence_start"]
    if sil_f != 18:
        errs.append(f"BGM silence window {sil_f}f != 18f (300ms)")
    # Verify "GOYAL S MO" bottle emboss readable inside Shot 1A frame (f=54)
    p54 = CAM.camera_pose_at(54.0)
    b_world = tuple(C.BOTTLE_HOLD_POS[i] + C.BRAND_BOTTLE_LOCAL[i] for i in range(3))
    bx, by, bd = QA.project_world_to_ndc(b_world, p54["loc"], p54["tgt"], p54["lens"], p54["roll_deg"], SENSOR_H_MM, SENSOR_W_MM)
    if abs(bx) > 0.72 or not (-0.42 <= by <= 0.62) or bd < 0.12:
        errs.append(f"f=54 bottle emboss NDC=({bx:+.3f},{by:+.3f}) d={bd:.3f}m out of safe frame")
    # Verify ENTIRE bottle (base z=1.32 to flame tip z=1.825) inside NDC Y=[-0.45, +0.78] on f=300, and macro neck/wick/flame on f=620!
    p300 = CAM.camera_pose_at(300.0)
    base_y = QA.project_world_to_ndc((0.0, 0.0, 1.32), p300["loc"], p300["tgt"], p300["lens"], p300["roll_deg"], SENSOR_H_MM, SENSOR_W_MM)[1]
    emb_y = QA.project_world_to_ndc((0.0, -0.0375, 1.466), p300["loc"], p300["tgt"], p300["lens"], p300["roll_deg"], SENSOR_H_MM, SENSOR_W_MM)[1]
    tip_y = QA.project_world_to_ndc((0.0, 0.0, 1.825), p300["loc"], p300["tgt"], p300["lens"], p300["roll_deg"], SENSOR_H_MM, SENSOR_W_MM)[1]
    if base_y < -0.45 or tip_y > 0.78 or emb_y < -0.30:
        errs.append(f"f=300 full bottle NDC Y base={base_y:+.3f} emb={emb_y:+.3f} tip={tip_y:+.3f} violates [-0.45,+0.78]")
    p620 = CAM.camera_pose_at(620.0)
    neck_y = QA.project_world_to_ndc((0.0, 0.0, 1.56), p620["loc"], p620["tgt"], p620["lens"], p620["roll_deg"], SENSOR_H_MM, SENSOR_W_MM)[1]
    wick_y = QA.project_world_to_ndc((0.0, 0.0, 1.66), p620["loc"], p620["tgt"], p620["lens"], p620["roll_deg"], SENSOR_H_MM, SENSOR_W_MM)[1]
    tip620_y = QA.project_world_to_ndc((0.0, 0.0, 1.79), p620["loc"], p620["tgt"], p620["lens"], p620["roll_deg"], SENSOR_H_MM, SENSOR_W_MM)[1]
    if neck_y < -0.50 or tip620_y > 0.85 or not (-0.20 <= wick_y <= 0.35):
        errs.append(f"f=620 macro neck/wick/flame NDC Y neck={neck_y:+.3f} wick={wick_y:+.3f} tip={tip620_y:+.3f}")
    # Verify f=855 spinning bottle + trailing flame sit cleanly inside |NDC X| <= 0.84 (ZERO left flame clip!)
    p855, bk855 = CAM.camera_pose_at(855.0), C.bottle_kinematics_at(855.0)
    bp855, rad855 = bk855["pos"], math.radians(bk855["pitch_deg"])
    fx855, fz855 = bp855[0] + 0.354 * math.sin(rad855), bp855[2] + 0.354 * math.cos(rad855)
    ft855 = (fx855 + 0.22 * math.sin(math.radians(-64.0)), 0.0, fz855 + 0.22 * math.cos(math.radians(-64.0)))
    for lbl, pt in (("base", bp855), ("flame_tip", ft855)):
        px855 = QA.project_world_to_ndc(pt, p855["loc"], p855["tgt"], p855["lens"], p855["roll_deg"], SENSOR_H_MM, SENSOR_W_MM)[0]
        if abs(px855) > 0.84:
            errs.append(f"f=855 {lbl} NDC X={px855:+.3f} exceeds |X|<=0.84")
    # Verify tumbling wick cleanly inside |NDC X| <= 0.78 on f=1215
    p1215 = CAM.camera_pose_at(1215.0)
    w1215 = C.tumbling_wick_state(1215.0)["pos"]
    twx, twy, twd = QA.project_world_to_ndc(w1215, p1215["loc"], p1215["tgt"], p1215["lens"], p1215["roll_deg"], SENSOR_H_MM, SENSOR_W_MM)
    if abs(twx) > 0.78 or not (-0.48 <= twy <= 0.72) or twd < 0.25:
        errs.append(f"f=1215 tumbling wick NDC=({twx:+.3f},{twy:+.3f}) exceeds |X|<=0.78 safe frame")
    # Verify concrete wall stencil corners unclipped in BOTH f=1215 and f=1485
    for f_st in (1215, 1485):
        ps = CAM.camera_pose_at(float(f_st))
        sx0, sy0, sz0 = C.BRAND_WALL_POS
        st_pts = [(sx0, sy0 + dy, sz0 + dz) for dy in (-0.46, 0.46) for dz in (-0.16, 0.16)]
        sproj = [QA.project_world_to_ndc(pt, ps["loc"], ps["tgt"], ps["lens"], ps["roll_deg"], SENSOR_H_MM, SENSOR_W_MM) for pt in st_pts]
        mx, my0, my1 = max(abs(p[0]) for p in sproj), min(p[1] for p in sproj), max(p[1] for p in sproj)
        if mx > 0.92 or my0 < -0.45 or my1 > 0.90:
            errs.append(f"f={f_st} wall stencil corners |X|={mx:.3f} Y=[{my0:+.3f},{my1:+.3f}] clipped")
    return errs


def _collect_samples() -> list[tuple[str, int]]:
    out = [
        (f"{n}:{k}", f)
        for n, f0, f1 in C.SUBSHOTS
        for k, f in (("start", int(f0)), ("mid", (int(f0) + int(f1)) // 2), ("end", int(f1)))
    ]
    out.extend((f"QA_HERO_f{f}", int(f)) for f in C.QA_HERO_FRAMES)
    return out


def main() -> int:
    t0 = time.perf_counter()
    results = [_evaluate_frame(tag, f) for tag, f in _collect_samples()]
    inv_errs = _verify_physics_invariants()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    bar = "=" * 124
    print(f"{bar}\n9:16 FRAMING & HARD DoF QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} ({SENSOR_W_MM:.2f}x{SENSOR_H_MM:.1f}mm) | {len(results)} checks\n{bar}")
    print(f"{'STAT':4s} | {'SAMPLE':36s} | {'FR':>4s} | {'TGT(X,Y)':13s} | {'CTR(X,Y)':13s} | {'AABB_X':13s} | {'AABB_Y':13s} | {'F/':>5s}\n" + "-" * 124)
    failed = [r for r in results if not r["passed"]]
    for r in results:
        tx, ty, _ = r["tgt"]
        cx, cy, _ = r["ctr"]
        x0, x1 = r["aabb_x"]
        y0, y1 = r["aabb_y"]
        print(f"{'PASS' if r['passed'] else 'FAIL':4s} | {r['tag']:36s} | {r['frame']:4d} | ({tx:+.2f},{ty:+.2f})  | ({cx:+.2f},{cy:+.2f})  | [{x0:+.2f},{x1:+.2f}] | [{y0:+.2f},{y1:+.2f}] | {r['fstop']:5.1f}")
    print(bar)
    if failed or inv_errs:
        for e in inv_errs:
            print(f"  [FAIL] INVARIANT: {e}")
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        return 1
    print(f"PASSED: 100% ({len(results)}/{len(results)}) 9:16 NDC, subtitle-safe, 180deg axis & HARD DoF QA in {elapsed_ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
