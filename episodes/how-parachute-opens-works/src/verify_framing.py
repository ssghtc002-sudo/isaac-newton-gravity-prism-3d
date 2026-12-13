#!/usr/bin/env python3
"""verify_framing.py — Pure-Python (`ZERO bpy`) 9:16 NDC & Hard DoF QA for `how-parachute-opens-works` (<= 200 lines)."""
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
import parachute_contract as C  # noqa: E402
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

    # Hard optical thin-lens macro DoF sharpness gate (ZERO blurry slider/ripcord macros!)
    focus_d = max(0.20, math.dist(loc, tgt))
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
    # 1. Exact 300ms (18f) digital BGM silence window right before slider descent
    sil_f = C.EV["bgm_resume"] - C.EV["bgm_silence_start"]
    if sil_f != 18:
        errs.append(f"BGM silence window {sil_f}f != 18f (300ms)")
    # 2. Slider pinned high during Beat 2B/3A, descends smoothly to SLIDER_BOTTOM_Z by Beat 4
    st_pin = C.slider_and_canopy_state(float(C.EV["wind_pins_slider"]))
    st_end = C.slider_and_canopy_state(float(C.EV["canopy_bloom_wide"] + 25))
    if abs(st_pin["slider_z"] - C.SLIDER_TOP_Z) > 0.05:
        errs.append(f"Slider not pinned high at wind_pins_slider: z={st_pin['slider_z']:.3f}m")
    if abs(st_end["slider_z"] - C.SLIDER_BOTTOM_Z) > 0.05:
        errs.append(f"Slider did not reach bottom by canopy bloom: z={st_end['slider_z']:.3f}m")
    if st_end["canopy_inflate"] < 0.95:
        errs.append(f"Canopy did not inflate by bloom+25: {st_end['canopy_inflate']:.3f}")
    # 3. Skydiver transitions from belly-to-earth (0 deg) to upright glide (>= 78 deg)
    st_b1 = C.slider_and_canopy_state(120.0)
    st_b4 = C.slider_and_canopy_state(float(C.TOTAL_FRAMES))
    if st_b1["skydiver_pitch_deg"] > 1.0 or st_b4["skydiver_pitch_deg"] < 78.0:
        errs.append(f"Skydiver pitch invalid: b1={st_b1['skydiver_pitch_deg']:.1f} b4={st_b4['skydiver_pitch_deg']:.1f}")
    # 4. Physical brand stencils readable inside Shot 1A (f=96 pack) and Shot 2B (f=924 slider) — canopy inlet text deleted
    for tag, f_chk, pt in (
        ("pack", 96, C.BRAND_PACK_OFFSET),
        ("slider", 924, C.BRAND_SLIDER_OFFSET),
    ):
        p = CAM.camera_pose_at(float(f_chk))
        bx, by, bd = QA.project_world_to_ndc(pt, p["loc"], p["tgt"], p["lens"], p["roll_deg"], SENSOR_H_MM, SENSOR_W_MM)
        if abs(bx) > 0.80 or not (-0.45 <= by <= 0.65) or bd < 0.15:
            errs.append(f"f={f_chk} {tag} brand NDC=({bx:+.3f},{by:+.3f}) d={bd:.2f}m out of safe frame")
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
