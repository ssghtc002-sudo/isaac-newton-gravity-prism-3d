#!/usr/bin/env python3
"""verify_framing.py — Pure-Python (`ZERO bpy`) 9:16 NDC, Corridor & Hard DoF QA for `how-smoke-grenade-works` (<= 175 lines)."""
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
import smoke_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))
TGT_MAX_ABS_X, TGT_MIN_Y, TGT_MAX_Y = 0.45, -0.24, 0.60
AABB_MAX_ABS_X, AABB_MIN_Y, AABB_MAX_Y = 0.84, -0.45, 0.72
CORRIDOR_Y_MIN, CORRIDOR_Y_MAX = -5.20, -0.15
MIN_DEPTH_M = 0.12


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
    if cy < -0.52:
        failures.append(f"ctrY={cy:+.3f}<-0.52 (subtitle zone)")
    if cy > AABB_MAX_Y:
        failures.append(f"ctrY={cy:+.3f}>{AABB_MAX_Y} (top crop)")
    if max(abs(min_x), abs(max_x)) > AABB_MAX_ABS_X:
        failures.append(f"8-corner |NDC X|={max(abs(min_x), abs(max_x)):.3f}>{AABB_MAX_ABS_X}")
    if min_y < AABB_MIN_Y or max_y > AABB_MAX_Y:
        failures.append(f"8-corner NDC Y=[{min_y:+.3f},{max_y:+.3f}] outside [{AABB_MIN_Y:+.2f},{AABB_MAX_Y:+.2f}]")
    if not (CORRIDOR_Y_MIN <= float(loc[1]) <= CORRIDOR_Y_MAX):
        failures.append(f"corridor cam_y={loc[1]:+.3f} outside [{CORRIDOR_Y_MIN},{CORRIDOR_Y_MAX}]")
    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=max(0.05, float(tgt[1]) + 0.02))
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}")

    # Hard thin-lens macro DoF sharpness gate (ZERO soft macro cutaways!)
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
    # 1. Cutaway MUST be 100% sealed on intact Beats 1 & 4
    for f_chk in (1, 42, 138, 270, 395, C.EV["cutaway_close"], 1266, 1314, 1476):
        cv = C.cutaway_state(float(f_chk))
        if cv > 1e-4:
            errs.append(f"cutaway={cv:.3f} != 0 at sealed frame f={f_chk}")
    # 2. Cutaway MUST be fully open on Beat 2 & 3 cutaway hero frames
    for f_open in (510, 738, 948, 1146):
        cv = C.cutaway_state(float(f_open))
        if cv < 0.98:
            errs.append(f"cutaway={cv:.3f} < 0.98 at cutaway hero frame f={f_open}")
    # 3. Exact 300ms (18f) digital BGM silence window right before 4-port vent eruption
    sil_f = C.EV["bgm_resume"] - C.EV["bgm_silence_start"]
    if sil_f != 18:
        errs.append(f"BGM silence window {sil_f}f != 18f (300ms)")
    # 4. Physical stencil "M18 // GOYAL S MO" cleanly inside Shot 1A frame (f=42)
    p42 = CAM.camera_pose_at(42.0)
    bx, by, bd = QA.project_world_to_ndc(
        C.BRAND_LOCAL_OFFSET, p42["loc"], p42["tgt"], p42["lens"], p42["roll_deg"], SENSOR_H_MM, SENSOR_W_MM,
    )
    if abs(bx) > 0.65 or not (-0.38 <= by <= 0.58) or bd < 0.12:
        errs.append(f"f=42 stencil NDC=({bx:+.3f},{by:+.3f}) d={bd:.3f}m out of safe frame")
    # 5. Vent jets zero before eruption and strong by f=948; smoke wall strong by f=1476
    if C.smoke_mechanism_state(float(C.EV["vent_eruption"] - 5))["vent_jet_power"] > 1e-4:
        errs.append("vent_jet_power must stay 0 before EV['vent_eruption']")
    if C.smoke_mechanism_state(948.0)["vent_jet_power"] < 0.80:
        errs.append("vent_jet_power must erupt cleanly by f=948")
    if C.smoke_mechanism_state(1476.0)["smoke_wall_growth"] < 0.85:
        errs.append("smoke_wall_growth must reach full billow by f=1476")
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
        print(
            f"{'PASS' if r['passed'] else 'FAIL':4s} | {r['tag']:36s} | {r['frame']:4d} "
            f"| ({tx:+.2f},{ty:+.2f})  | ({cx:+.2f},{cy:+.2f})  | [{x0:+.2f},{x1:+.2f}] | [{y0:+.2f},{y1:+.2f}] | {r['fstop']:5.1f}"
        )
    print(bar)
    if failed or inv_errs:
        for e in inv_errs:
            print(f"  [FAIL] INVARIANT: {e}")
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        return 1
    print(f"PASSED: 100% ({len(results)}/{len(results)}) 9:16 NDC, subtitle-safe, -Y corridor & HARD DoF QA in {elapsed_ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
