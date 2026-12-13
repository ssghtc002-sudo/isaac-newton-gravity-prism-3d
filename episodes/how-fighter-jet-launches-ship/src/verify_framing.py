#!/usr/bin/env python3
"""verify_framing.py — Pure-Python (`ZERO bpy`) 9:16 NDC & Subtitle QA for `how-fighter-jet-launches-ship`."""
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

import catapult_contract as C  # noqa: E402
import cinema_camera as CAM  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))

HARD_MAX_ABS_X = 0.86
HARD_MIN_CY = -0.52  # Clear of pixel-locked subtitle zone (NDC Y = -0.562)
HARD_MAX_CY = 0.72
MIN_DEPTH_M = 0.25


def _evaluate_frame(tag: str, f: int) -> dict[str, Any]:
    pose = CAM.effective_camera_pose(float(f))
    loc, tgt = pose["loc"], pose["tgt"]
    lens, fstop, roll = float(pose["lens"]), float(pose["fstop"]), float(pose["roll_deg"])

    tx, ty, td = QA.project_world_to_ndc(
        tgt, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
    )
    a0, a1 = C.hero_aabb_at(float(f))
    ctr = (0.5 * (a0[0] + a1[0]), 0.5 * (a0[1] + a1[1]), 0.5 * (a0[2] + a1[2]))
    cx, cy, cd = QA.project_world_to_ndc(
        ctr, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
    )
    box = QA.check_aabb_8corners(
        a0, a1, loc, tgt, lens, roll,
        max_abs_x=HARD_MAX_ABS_X, min_y=HARD_MIN_CY, max_y=HARD_MAX_CY,
        min_depth=MIN_DEPTH_M, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
    )

    failures: list[str] = []
    if td < MIN_DEPTH_M or cd < MIN_DEPTH_M or box["min_depth"] < MIN_DEPTH_M:
        failures.append(f"depth<min (tgt={td:.2f}, ctr={cd:.2f}, min={box['min_depth']:.2f})")
    if abs(tx) > 0.35 or not (-0.24 <= ty <= 0.60):
        failures.append(f"tgt NDC=({tx:+.2f},{ty:+.2f}) out of center band")
    if abs(cx) > HARD_MAX_ABS_X:
        failures.append(f"|ctr_X|={abs(cx):.3f}>{HARD_MAX_ABS_X}")
    if not (HARD_MIN_CY <= cy <= HARD_MAX_CY):
        failures.append(f"ctr_Y={cy:+.3f} outside [{HARD_MIN_CY},{HARD_MAX_CY}] (subtitle risk)")
    if not box["passed"]:
        failures.append(f"8-corner AABB: {'; '.join(box['violations'])}")
    if float(loc[1]) >= 0.0:
        failures.append(f"180deg axis violated cam_y={loc[1]:+.3f}>=0")
    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=0.01)
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}>0.01")

    dof = QA.audit_macro_dof_sharpness(math.dist(loc, tgt), lens, fstop, box["depth_span_m"])
    if not dof["passed"]:
        failures.append(
            f"macro_dof={dof['dof_m']*1000:.0f}mm<span({box['depth_span_m']*1000:.0f}mm, "
            f"cov={dof['coverage']:.2f}, rec f/{dof['recommended_fstop']:.1f})"
        )

    return {
        "tag": tag,
        "frame": f,
        "subshot": str(pose["subshot"]),
        "tgt": (tx, ty, td),
        "ctr": (cx, cy, cd),
        "max_x": box["max_abs_x"],
        "y_rng": (box["min_y"], box["max_y"]),
        "min_d": box["min_depth"],
        "lens": lens,
        "fstop": fstop,
        "passed": not failures,
        "failures": failures,
    }


def _collect_samples() -> list[tuple[str, int]]:
    samples: list[tuple[str, int]] = []
    for name, f0, f1 in C.SUBSHOTS:
        samples.append((f"{name}:start", int(f0)))
        samples.append((f"{name}:mid", (int(f0) + int(f1)) // 2))
        samples.append((f"{name}:end", int(f1)))
    for ev_k in ("shuttle_lock", "holdback_pin", "jbd_locked", "afterburner_ignite", "steam_valve_open",
                 "pressure_spike", "holdback_pop", "piston_rocket", "catapult_blast", "water_brake_hit",
                 "shuttle_stop", "jet_liftoff"):
        samples.append((f"EV:{ev_k}", int(C.EV[ev_k])))
    for f in C.QA_HERO_FRAMES:
        samples.append((f"QA_HERO_f{f}", int(f)))
    return samples


def main() -> int:
    t0 = time.perf_counter()
    samples = _collect_samples()
    results = [_evaluate_frame(tag, f) for tag, f in samples]
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    bar = "=" * 116
    print(bar)
    print(
        f"9:16 FRAMING, 8-CORNER & HARD DoF QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} "
        f"(AUTO sensor {SENSOR_W_MM:.2f}x{SENSOR_H_MM:.1f}mm) | {len(results)} checks"
    )
    print(bar)
    print(
        f"{'STAT':4s} | {'SAMPLE':28s} | {'FR':>4s} | {'CTR(X,Y)':13s} | "
        f"{'|AABB_X|':>8s} | {'AABB_Y':13s} | {'DMIN':>5s} | {'LENS/F':10s}"
    )
    print("-" * 116)

    failed: list[dict[str, Any]] = []
    for r in results:
        stat = "PASS" if r["passed"] else "FAIL"
        cx, cy, _ = r["ctr"]
        y0, y1 = r["y_rng"]
        print(
            f"{stat:4s} | {r['tag']:28s} | {r['frame']:4d} | "
            f"({cx:+.2f},{cy:+.2f})  | {r['max_x']:8.3f} | [{y0:+.2f},{y1:+.2f}] | "
            f"{r['min_d']:5.2f} | {r['lens']:4.1f}mm/{r['fstop']:.1f}"
        )
        if not r["passed"]:
            failed.append(r)

    print(bar)
    if failed:
        print(f"FAILED: {len(failed)}/{len(results)} checks failed ({elapsed_ms:.1f} ms):")
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        return 1

    print(
        f"PASSED: 100% ({len(results)}/{len(results)}) 9:16 NDC (|X|<={HARD_MAX_ABS_X}, "
        f"Y in [{HARD_MIN_CY},{HARD_MAX_CY}]), HARD macro DoF, subtitle & 180-deg axis QA in {elapsed_ms:.1f} ms."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
