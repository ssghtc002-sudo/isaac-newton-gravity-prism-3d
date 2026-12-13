#!/usr/bin/env python3
"""verify_framing.py — Pure-Python (`ZERO bpy`) 9:16 Framing, 8-Corner AABB & Ray-Clearance QA (`how-flamethrower-works`)."""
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

import flamethrower_contract as C  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

SENSOR_H_MM = 36.0
SENSOR_W_MM = 36.0 * (float(C.RES_X) / float(C.RES_Y))


def _active_hero_aabb(f: float, tgt: tuple[float, float, float]) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    if 1220.0 <= f <= 1465.0:
        ut, uh = C.gel_jet_progress(f)
        if uh > ut + 0.02:
            u_tgt = C.clamp((float(tgt[0]) - C.MUZZLE_X) / max(1e-6, C.WALL_X - C.MUZZLE_X), ut, uh)
            px, py, pz = C.gel_arc_point(u_tgt)
            return ((px - 1.50, py - 0.45, pz - 0.65), (px + 1.50, py + 0.45, pz + 0.65))
    return C.hero_aabb_at(f)


def _evaluate_frame(tag: str, f: int) -> dict[str, Any]:
    pose = C.camera_pose_at(float(f))
    loc, tgt = pose["loc"], pose["tgt"]
    lens, fstop, roll = float(pose["lens"]), float(pose["fstop"]), float(pose["roll_deg"])
    tx, ty, td = QA.project_world_to_ndc(tgt, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
    a0, a1 = _active_hero_aabb(float(f), tgt)
    ctr = ((a0[0] + a1[0]) * 0.5, (a0[1] + a1[1]) * 0.5, (a0[2] + a1[2]) * 0.5)
    cx, cy, cd = QA.project_world_to_ndc(ctr, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)

    corners = [(x, y, z) for x in (a0[0], a1[0]) for y in (a0[1], a1[1]) for z in (a0[2], a1[2])]
    proj = [QA.project_world_to_ndc(c, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM) for c in corners]
    xs, ys, ds = [p[0] for p in proj], [p[1] for p in proj], [p[2] for p in proj]
    min_x, max_x, min_y, max_y, min_d, max_d = min(xs), max(xs), min(ys), max(ys), min(ds), max(ds)
    ov_x = max(0.0, min(max_x, 1.0) - max(min_x, -1.0))
    ov_y = max(0.0, min(max_y, 0.88) - max(min_y, -0.52))

    failures: list[str] = []
    if abs(tx) > 0.45:
        failures.append(f"tgt|X|={abs(tx):.3f}>0.45")
    if not (-0.24 <= ty <= 0.60):
        failures.append(f"tgtY={ty:+.3f} outside [-0.24,+0.60]")
    if td < 0.14 or min_d < 0.14:
        failures.append(f"depth_too_close (tgt={td:.3f}m, min={min_d:.3f}m)")
    if cy < -0.45 or cy > 0.72:
        failures.append(f"ctrY={cy:+.3f} outside [-0.45,+0.72]")
    if ov_x < 0.35 or ov_y < 0.16:
        failures.append(f"low_viewport_overlap ov=({ov_x:.2f},{ov_y:.2f})")
    if min_x > 0.50 or max_x < -0.50 or min_y > 0.35 or max_y < -0.35:
        failures.append(f"AABB_off_center X=[{min_x:+.2f},{max_x:+.2f}] Y=[{min_y:+.2f},{max_y:+.2f}]")
    if float(loc[1]) >= 0.0:
        failures.append(f"180deg_axis cam_y={loc[1]:+.3f}>=0")
    ray_lim = max(0.02, float(tgt[1]) + 0.02)
    ray = QA.check_ray_clearance_y(loc, tgt, max_allowed_y=ray_lim)
    if not ray["passed"]:
        failures.append(f"ray_y={ray['worst_y']:+.3f}>{ray_lim:.3f}")
    if f in (210, 420):
        bx, by, bz = C.BRAND_POS
        b_pts = [(bx + dx, by, bz + dz) for dx in (-0.052, 0.052) for dz in (-0.016, 0.016)]
        b_ndc = [QA.project_world_to_ndc(p, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM) for p in b_pts]
        b_max_x = max(abs(p[0]) for p in b_ndc)
        if b_max_x > 0.82:
            failures.append(f"brand_clipped |NDC_X|={b_max_x:.3f}>0.82")

    advisories: list[str] = []
    if min_x < -1.0 or max_x > 1.0:
        advisories.append(f"macro_crop_X=[{min_x:+.2f},{max_x:+.2f}]")
    dof = QA.audit_macro_dof_sharpness(math.dist(loc, tgt), lens, fstop, max(0.0, max_d - min_d))
    if not dof["passed"]:
        advisories.append(f"thin_dof={dof['dof_m']*1000:.1f}mm(rec f/{dof['recommended_fstop']:.1f})")
    return {
        "tag": tag, "frame": f, "tgt": (tx, ty, td), "ctr": (cx, cy, cd),
        "aabb_x": (min_x, max_x), "aabb_y": (min_y, max_y), "min_d": min_d,
        "lens": lens, "fstop": fstop, "passed": not failures, "failures": failures, "advisories": advisories,
    }


def _collect_samples() -> list[tuple[str, int]]:
    samples: list[tuple[str, int]] = []
    for name, f0, f1 in C.SUBSHOTS:
        samples.extend([(f"{name}:start", int(f0)), (f"{name}:mid", (int(f0) + int(f1)) // 2), (f"{name}:end", int(f1))])
    for f in C.QA_HERO_FRAMES:
        samples.append((f"QA_HERO_f{f}", int(f)))
    return samples


def main() -> int:
    t0 = time.perf_counter()
    results = [_evaluate_frame(tag, f) for tag, f in _collect_samples()]
    ms = (time.perf_counter() - t0) * 1000.0
    bar = "=" * 116
    print(f"{bar}\n9:16 FRAMING & RAY-CLEARANCE QA — {C.EPISODE_SLUG} | {C.RES_X}x{C.RES_Y} | {len(results)} checks\n{bar}")
    print(f"{'STAT':4s} | {'SAMPLE':36s} | {'FR':>4s} | {'TGT(X,Y)':13s} | {'CTR(X,Y)':13s} | {'AABB_X':13s} | {'AABB_Y':13s} | {'DMIN':>5s} | {'LENS/F':10s}\n{'-' * 116}")

    failed, advisories = [], []
    for r in results:
        tx, ty, _ = r["tgt"]
        cx, cy, _ = r["ctr"]
        x0, x1 = r["aabb_x"]
        y0, y1 = r["aabb_y"]
        print(
            f"{'PASS' if r['passed'] else 'FAIL':4s} | {r['tag']:36s} | {r['frame']:4d} | "
            f"({tx:+.2f},{ty:+.2f})  | ({cx:+.2f},{cy:+.2f})  | [{x0:+.2f},{x1:+.2f}] | [{y0:+.2f},{y1:+.2f}] | "
            f"{r['min_d']:5.3f} | {r['lens']:4.1f}mm/{r['fstop']:.1f}"
        )
        if not r["passed"]:
            failed.append(r)
        if r["advisories"]:
            advisories.append(r)
    print(bar)
    if advisories:
        print(f"INFO ADVISORIES ({len(advisories)}/{len(results)}, non-blocking):")
        for r in advisories:
            print(f"  [INFO] {r['tag']:36s} (f={r['frame']:4d}): {', '.join(r['advisories'])}")
        print(bar)
    if failed:
        print(f"FAILED: {len(failed)}/{len(results)} checks failed ({ms:.1f} ms):")
        for r in failed:
            print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        return 1
    print(f"PASSED: 100% ({len(results)}/{len(results)}) 9:16 target, 8-corner AABB, ray & subtitle QA in {ms:.1f} ms.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
