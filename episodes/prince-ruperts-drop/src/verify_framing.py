#!/usr/bin/env python3
"""
verify_framing.py — Zero-`bpy` 9:16 Framing, Continuity, Shake & Ray-Clearance QA
for `prince-ruperts-drop`. Exits 0 on 100% PASS, 1 on any failure.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

_EPISODE_SRC = str(Path(__file__).resolve().parent)
if _EPISODE_SRC not in sys.path:
    sys.path.insert(0, _EPISODE_SRC)

import cinema_camera  # noqa: E402
import prd_contract as C  # noqa: E402
import studio_camera_presets  # noqa: E402
import studio_framing_qa  # noqa: E402

MAX_CAM_Y = -0.20
BACKDROP_Y = 0.52
MAX_RAY_Y = 0.45
SAMPLE_STEP = 3


def _hero_point_for(sub: str, f: int, fallback: tuple[float, float, float]) -> tuple[float, float, float]:
    spec: Any = C.SUBSHOT_AABBS.get(sub)
    if callable(spec):
        spec = spec(f)
    if isinstance(spec, dict) and "hero_pt" in spec:
        pt = spec["hero_pt"]
        return (float(pt[0]), float(pt[1]), float(pt[2]))
    return fallback


def _audit_shake_and_keyframes() -> tuple[list[str], int]:
    issues: list[str] = []
    zero = (0.0, 0.0, 0.0)
    kfs = cinema_camera.collect_camera_keyframes(C.TOTAL_FRAMES)
    kf_set = set(kfs)

    for label, frame in (("f=1", 1), (f"f={C.TOTAL_FRAMES}", C.TOTAL_FRAMES)):
        off = cinema_camera.camera_shake_offset_at(frame)
        if off != zero:
            issues.append(f"Shake non-zero at {label}: {off}")
        if frame not in kf_set:
            issues.append(f"Missing endpoint keyframe at {label}")

    for fc in sorted(C.HARD_CUT_PRE_FRAMES):
        off = cinema_camera.camera_shake_offset_at(fc)
        if off != zero:
            issues.append(f"Shake non-zero on hard-cut pre-frame f={fc}: {off}")
        if fc not in kf_set or (fc + 1) not in kf_set:
            issues.append(f"Missing hard-cut keyframe pair ({fc}, {fc + 1})")
    return issues, len(kfs)


def _audit_ray_clearance() -> tuple[list[str], float]:
    issues: list[str] = []
    worst_y = -999.0
    for sub, (f0, f1) in C.SUBSHOTS.items():
        frames = sorted(
            set([f0, (f0 + f1) // 2, f1] + list(range(f0, f1 + 1, SAMPLE_STEP)))
        )
        for f in frames:
            pose = C.camera_pose_at(float(f))
            cam, tgt = pose[0], pose[1]
            hero_pt = _hero_point_for(sub, f, tgt)
            res = studio_framing_qa.check_ray_clearance_y(cam, hero_pt, max_allowed_y=MAX_RAY_Y)
            worst_y = max(worst_y, float(res["worst_y"]))
            if not res["passed"]:
                issues.append(
                    f"{sub} f={f}: ray worst_y={res['worst_y']:+.3f}m > "
                    f"max_allowed_y={MAX_RAY_Y:+.3f}m (backdrop Y={BACKDROP_Y:+.2f}m)"
                )
    return issues, worst_y


def main() -> int:
    t0 = time.perf_counter()
    assert "bpy" not in sys.modules, "Zero-bpy rule violated: bpy was imported!"

    failures: list[str] = []

    # 1. Contract 9:16 NDC, subtitle floor, 8-corner AABBs, Macro-DoF, 180-deg axis & loop
    framing = studio_framing_qa.run_contract_framing_qa(
        C, subshot_aabbs=C.SUBSHOT_AABBS, max_cam_y=MAX_CAM_Y, step=SAMPLE_STEP,
    )
    failures.extend(f"[framing] {m}" for m in framing["hard_issues"])

    # 2. Motion continuity, velocity spikes, gimbal poles & loop closure
    continuity = studio_camera_presets.audit_camera_motion_continuity(
        C.camera_pose_at,
        total_frames=C.TOTAL_FRAMES,
        fps=C.FPS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
    )
    failures.extend(f"[continuity] {m}" for m in continuity["hard_issues"])

    # 3. Shake zero-gates & hard-cut keyframe pairs
    shake_issues, n_kfs = _audit_shake_and_keyframes()
    failures.extend(f"[shake/kf] {m}" for m in shake_issues)

    # 4. 3D ray-plane clearance against rear backdrop plane Y = +0.52 (max_allowed_y = 0.45)
    ray_issues, worst_ray_y = _audit_ray_clearance()
    failures.extend(f"[ray] {m}" for m in ray_issues)

    assert "bpy" not in sys.modules, "Zero-bpy rule violated after QA run!"
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    stats = continuity["stats"]
    dof_warns = framing["dof_warnings"]
    cont_warns = continuity["warnings"]

    print(f"=== {C.EPISODE_SLUG} Framing & Camera QA ({elapsed_ms:.1f} ms, zero-bpy) ===")
    print(f"  1. Framing/8-Corner/Axis : {'PASS' if framing['passed'] else 'FAIL'} "
          f"({framing['checked_frames']} frames, {len(dof_warns)} DoF warn)")
    print(f"  2. Motion Continuity     : {'PASS' if continuity['passed'] else 'FAIL'} "
          f"(max_pos={stats['max_pos_step_m']:.4f}m, max_rot={stats['max_rot_step_deg']:.2f}deg, "
          f"loop_err={stats['loop_err']:.2e})")
    print(f"  3. Shake & Cut Keyframes : {'PASS' if not shake_issues else 'FAIL'} "
          f"({n_kfs} keyframes, {len(C.HARD_CUT_PRE_FRAMES)} hard cuts)")
    print(f"  4. Ray Clearance (Y<=0.45): {'PASS' if not ray_issues else 'FAIL'} "
          f"(worst_ray_y={worst_ray_y:+.3f}m, backdrop_gap={BACKDROP_Y - worst_ray_y:+.3f}m)")
    for w in (*dof_warns, *cont_warns):
        print(f"  [WARN] {w}")

    if failures:
        print(f"FAILED ({len(failures)} issue(s)):")
        for msg in failures[:20]:
            print(f"  - {msg}")
        return 1

    print("PASSED: 100% Framing, Continuity, Shake, Keyframe & Ray-Clearance QA")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
