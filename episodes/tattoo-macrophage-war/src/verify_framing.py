#!/usr/bin/env python3
"""
verify_framing.py — Zero-`bpy` 9:16 Framing, Continuity, Shake & Ray-Clearance QA
for `tattoo-macrophage-war`. Exits 0 only on 100% PASS (0 hard issues, loop_err < 1e-4).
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
import tmw_contract as C  # noqa: E402
import studio_camera_presets  # noqa: E402
import studio_framing_qa  # noqa: E402

MAX_CAM_Y = -0.20
BACKDROP_Y = C.SKIN_Y_HALF
MAX_RAY_Y = 0.12
SAMPLE_STEP = 2
MAX_LOOP_ERR = 1e-4
PEDESTAL_LIP_Y = -0.22  # tmw_env Stage1_ExamPedestal front lip (lower box Y = 0.20 - 0.42)
SLAB_MARGIN = 0.0      # probes must sit strictly outside the frame (|NDC| > 1)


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
        frames = sorted(set([f0, (f0 + f1) // 2, f1] + list(range(f0, f1 + 1, SAMPLE_STEP))))
        for f in frames:
            cam, tgt = C.camera_pose_at(float(f))[:2]
            res = studio_framing_qa.check_ray_clearance_y(cam, _hero_point_for(sub, f, tgt), max_allowed_y=MAX_RAY_Y)
            worst_y = max(worst_y, float(res["worst_y"]))
            if not res["passed"]:
                issues.append(f"{sub} f={f}: ray worst_y={res['worst_y']:+.3f}m > {MAX_RAY_Y:+.3f}m")
    return issues, worst_y


def _slab_probe_points() -> list[tuple[float, float, float]]:
    """Bottom/back slab corners + sampled bottom-front edge + pedestal lip (must all be off-frame on 2B)."""
    xh, y0, y1, zb = C.SKIN_X_HALF, C.SKIN_CUT_Y, C.SKIN_Y_HALF, float(C.HYPODERMIS_Z[0])
    # Back-bottom corners are self-occluded by the slab body; test the visible silhouette corners only.
    pts = [(sx * xh, y0, z) for sx in (-1.0, 1.0) for z in (zb, float(C.EPIDERMIS_Z[1]))]
    pts += [(sx * xh, y1, float(C.EPIDERMIS_Z[1])) for sx in (-1.0, 1.0)]
    pts += [(-xh + 2.0 * xh * i / 12.0, y0, zb) for i in range(13)]
    pts += [(-xh + 2.0 * xh * i / 12.0, PEDESTAL_LIP_Y, zb) for i in range(13)]
    return pts


def _audit_slab_coverage() -> tuple[list[str], float]:
    """Beat 2B: every probe must satisfy `|NDC X| > 1` or `|NDC Y| > 1` (slab fills the 9:16 frame)."""
    issues: list[str] = []
    f0, f1 = C.SUBSHOTS["2B"]
    worst = 999.0  # smallest out-of-frame margin max(|x|,|y|) - 1 (must stay > 0)
    pts = _slab_probe_points()
    for f in sorted(set(range(f0, f1 + 1, SAMPLE_STEP)) | {f1}):
        cam, tgt, lens, _fs, _fd, roll = C.camera_pose_at(float(f))
        for p in pts:
            nx, ny, d = studio_framing_qa.project_world_to_ndc(p, cam, tgt, lens, roll)
            margin = max(abs(nx), abs(ny)) - 1.0 if d > 0.0 else 1.0
            worst = min(worst, margin)
            if margin <= SLAB_MARGIN:
                issues.append(f"2B f={f}: slab probe {tuple(round(v, 3) for v in p)} in frame (NDC {nx:+.2f},{ny:+.2f})")
                break
    return issues, worst


def main() -> int:
    t0 = time.perf_counter()
    assert "bpy" not in sys.modules, "Zero-bpy rule violated: bpy was imported!"
    failures: list[str] = []

    framing = studio_framing_qa.run_contract_framing_qa(
        C, subshot_aabbs=C.SUBSHOT_AABBS, max_cam_y=MAX_CAM_Y, step=SAMPLE_STEP,
    )
    failures.extend(f"[framing] {m}" for m in framing["hard_issues"])

    continuity = studio_camera_presets.audit_camera_motion_continuity(
        C.camera_pose_at, total_frames=C.TOTAL_FRAMES, fps=C.FPS, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
    )
    failures.extend(f"[continuity] {m}" for m in continuity["hard_issues"])
    loop_err = float(continuity["stats"]["loop_err"])
    if loop_err >= MAX_LOOP_ERR:
        failures.append(f"[loop] loop_err={loop_err:.2e} >= {MAX_LOOP_ERR:.0e}")

    shake_issues, n_kfs = _audit_shake_and_keyframes()
    failures.extend(f"[shake/kf] {m}" for m in shake_issues)

    ray_issues, worst_ray_y = _audit_ray_clearance()
    failures.extend(f"[ray] {m}" for m in ray_issues)

    slab_issues, slab_margin = _audit_slab_coverage()
    failures.extend(f"[slab] {m}" for m in slab_issues)

    assert "bpy" not in sys.modules, "Zero-bpy rule violated after QA run!"
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    stats, dof_warns, cont_warns = continuity["stats"], framing["dof_warnings"], continuity["warnings"]

    print(f"=== {C.EPISODE_SLUG} Framing & Camera QA ({elapsed_ms:.1f} ms, zero-bpy) ===")
    print(f"  1. Framing/8-Corner/Axis : {'PASS' if framing['passed'] else 'FAIL'} ({framing['checked_frames']} frames, {len(dof_warns)} DoF warn)")
    print(f"  2. Motion Continuity     : {'PASS' if continuity['passed'] else 'FAIL'} (max_pos={stats['max_pos_step_m']:.4f}m, max_rot={stats['max_rot_step_deg']:.2f}deg, loop_err={loop_err:.2e})")
    print(f"  3. Shake & Cut Keyframes : {'PASS' if not shake_issues else 'FAIL'} ({n_kfs} keyframes, {len(C.HARD_CUT_PRE_FRAMES)} hard cuts)")
    print(f"  4. Ray Clearance (Y<=0.12): {'PASS' if not ray_issues else 'FAIL'} (worst_ray_y={worst_ray_y:+.3f}m, rear_gap={BACKDROP_Y - worst_ray_y:+.3f}m)")
    print(f"  5. 2B Slab Fills Frame   : {'PASS' if not slab_issues else 'FAIL'} (min off-frame margin={slab_margin:+.3f} NDC)")
    for w in (*dof_warns, *cont_warns):
        print(f"  [WARN] {w}")

    if failures:
        print(f"FAILED ({len(failures)} issue(s)):")
        for msg in failures[:20]:
            print(f"  - {msg}")
        return 1

    print("PASSED: 100% Framing, Continuity, Shake, Keyframe, Ray-Clearance & 2B Slab-Coverage QA")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
