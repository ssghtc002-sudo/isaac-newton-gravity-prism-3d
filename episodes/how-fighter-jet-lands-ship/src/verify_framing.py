#!/usr/bin/env python3
"""verify_framing.py — Fast (<0.2s) Pure-Python 9:16 NDC & Ray-Clearance QA (`how-fighter-jet-lands-ship`)."""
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

import arrestor_contract as C  # noqa: E402
import cinema_camera as CAM  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))

HARD_MAX_ABS_X = 0.86
HARD_CTR_MIN_Y = -0.52  # Strictly clear of pixel-locked subtitle zone (NDC Y = -0.562)
HARD_CTR_MAX_Y = 0.72
TGT_MAX_ABS_X = 0.45
TGT_MIN_Y = -0.24
TGT_MAX_Y = 0.60
MIN_DEPTH_M = 1.8
MIN_OV_X = 0.45
MIN_OV_Y = 0.12


def _evaluate_frame(tag: str, f: int) -> dict[str, Any]:
    pose = CAM.effective_camera_pose_at(float(f))
    base_loc, tgt = pose["loc"], pose["tgt"]
    sh = CAM.shake_offset_at(float(f))
    loc = (float(base_loc[0]) + sh[0], float(base_loc[1]) + sh[1], float(base_loc[2]) + sh[2])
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
        max_abs_x=HARD_MAX_ABS_X, min_y=HARD_CTR_MIN_Y, max_y=HARD_CTR_MAX_Y,
        min_depth=MIN_DEPTH_M, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM,
    )
    xs = [
        QA.project_world_to_ndc((x, y, z), loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)[0]
        for x in (a0[0], a1[0]) for y in (a0[1], a1[1]) for z in (a0[2], a1[2])
    ]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y, min_d = float(box["min_y"]), float(box["max_y"]), float(box["min_depth"])
    ov_x = max(0.0, min(max_x, 1.0) - max(min_x, -1.0))
    ov_y = max(0.0, min(max_y, 0.90) - max(min_y, -0.52))

    failures: list[str] = []
    if abs(tx) > TGT_MAX_ABS_X:
        failures.append(f"tgt|X|={abs(tx):.3f}>{TGT_MAX_ABS_X}")
    if not (TGT_MIN_Y <= ty <= TGT_MAX_Y):
        failures.append(f"tgtY={ty:+.3f} outside [{TGT_MIN_Y},{TGT_MAX_Y}]")
    if abs(cx) > HARD_MAX_ABS_X:
        failures.append(f"ctr|X|={abs(cx):.3f}>{HARD_MAX_ABS_X}")
    if cy < HARD_CTR_MIN_Y:
        failures.append(f"ctrY={cy:+.3f}<{HARD_CTR_MIN_Y} (subtitle intrusion)")
    if cy > HARD_CTR_MAX_Y:
        failures.append(f"ctrY={cy:+.3f}>{HARD_CTR_MAX_Y} (upper frame clip)")
    if not box["passed"]:
        failures.extend(f"8c:{v}" for v in box["violations"])
    if td < MIN_DEPTH_M or cd < MIN_DEPTH_M or min_d < MIN_DEPTH_M:
        failures.append(f"depth(tgt={td:.2f},ctr={cd:.2f},min={min_d:.2f})<{MIN_DEPTH_M}")
    if ov_x < MIN_OV_X or ov_y < MIN_OV_Y:
        failures.append(f"low overlap ov=({ov_x:.2f},{ov_y:.2f})")
    if f >= 1729:
        if float(loc[1]) <= 1.0:
            failures.append(f"port payoff cam_y={loc[1]:+.3f}<=+1.0")
        ray = QA.check_ray_clearance_y((loc[0], -loc[1], loc[2]), (tgt[0], -tgt[1], tgt[2]), max_allowed_y=0.85)
    else:
        if float(loc[1]) >= -1.0:
            failures.append(f"180deg axis cam_y={loc[1]:+.3f}>=-1.0")
        ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=0.05)
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}")
    dof = QA.audit_macro_dof_sharpness(math.dist(loc, tgt), lens, fstop, float(box["depth_span_m"]))
    if not dof["passed"]:
        failures.append(f"dof={dof['dof_m']:.2f}m<0.75*{box['depth_span_m']:.2f}m(rec f/{dof['recommended_fstop']:.1f})")

    return {
        "tag": tag, "frame": f, "tgt": (tx, ty, td), "ctr": (cx, cy),
        "aabb_x": (min_x, max_x), "aabb_y": (min_y, max_y), "min_d": min_d,
        "lens": lens, "fstop": fstop, "passed": not failures,
        "failures": failures, "advisories": [],
    }


def _collect_samples() -> list[tuple[str, int]]:
    samples: list[tuple[str, int]] = []
    for name, f0, f1 in C.SUBSHOTS:
        samples.append((f"{name}:start", int(f0)))
        samples.append((f"{name}:mid", (int(f0) + int(f1)) // 2))
        samples.append((f"{name}:end", int(f1)))
    for bname, (f0, f1) in C.BEATS.items():
        samples.append((f"BEAT_{bname}:mid", (int(f0) + int(f1)) // 2))
    for f in C.QA_HERO_FRAMES:
        samples.append((f"QA_HERO_f{f}", int(f)))
    return samples


def main() -> int:
    t0 = time.perf_counter()
    results = [_evaluate_frame(tag, f) for tag, f in _collect_samples()]
    ms = (time.perf_counter() - t0) * 1000.0

    bar = "=" * 118
    print(bar)
    print(
        f"9:16 FRAMING & RAY-CLEARANCE QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} "
        f"({SENSOR_W_MM:.2f}x{SENSOR_H_MM:.1f}mm) | {len(results)} checks"
    )
    print(bar)
    print(
        f"{'STAT':4s} | {'SAMPLE':38s} | {'FR':>4s} | {'TGT(X,Y)':13s} | {'CTR(X,Y)':13s} | "
        f"{'AABB_X':13s} | {'AABB_Y':13s} | {'DMIN':>5s} | {'LENS/F':9s}"
    )
    print("-" * 118)

    failed = [r for r in results if not r["passed"]]
    for r in results:
        st = "PASS" if r["passed"] else "FAIL"
        tx, ty, _ = r["tgt"]
        cx, cy = r["ctr"]
        x0, x1 = r["aabb_x"]
        y0, y1 = r["aabb_y"]
        print(
            f"{st:4s} | {r['tag']:38s} | {r['frame']:4d} | ({tx:+.2f},{ty:+.2f})  | ({cx:+.2f},{cy:+.2f})  | "
            f"[{x0:+.2f},{x1:+.2f}] | [{y0:+.2f},{y1:+.2f}] | {r['min_d']:5.1f} | {r['lens']:4.1f}mm/{r['fstop']:.1f}"
        )

    print(bar)
    if failed:
        print(f"FAILED: {len(failed)}/{len(results)} checks failed ({ms:.1f} ms):")
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        return 1
    print(f"PASSED: 100% ({len(results)}/{len(results)}) 9:16 NDC, subtitle, 180deg axis & ray QA in {ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
