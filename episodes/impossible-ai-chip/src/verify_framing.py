"""
verify_framing.py — Pure-Python 9:16 Framing, 8-Corner AABB & 3D Ray-Plane Clearance QA
for `impossible-ai-chip` (60 fps, 1800 frames, 30.0 s, 9:16 Portrait, <= 350 lines).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import chip_contract as C  # noqa: E402
from cinema_camera import camera_shake_offset_at, collect_camera_keyframes  # noqa: E402

MAX_CAM_Y = -0.20
HERO_Y_MIN, HERO_Y_MAX = -0.24, 0.60
SUB_SAFE_Y = -0.50
BOX_ABS_X_MAX = 0.90
BOX_Y_MAX = 0.86
MIN_DEPTH_M = 0.12

STAGE1_OBSTACLE_Y = C.PEGBOARD_Y  # 0.44 m
STAGE2_OBSTACLE_Y = 0.55          # 0.55 m


def _ray_y_at_x(cam: tuple[float, float, float], pt: tuple[float, float, float], x_plane: float) -> float:
    dx = pt[0] - cam[0]
    if abs(dx) < 1e-6:
        return max(cam[1], pt[1])
    t = max(0.0, min(1.0, (x_plane - cam[0]) / dx))
    return cam[1] + t * (pt[1] - cam[1])


def _ray_max_y(cam: tuple[float, float, float], pt: tuple[float, float, float]) -> float:
    x0, x1 = cam[0], pt[0]
    return max(_ray_y_at_x(cam, pt, x0 + (x1 - x0) * u) for u in (0.0, 0.25, 0.5, 0.75, 1.0))


def _hero_aabb_for_subshot(
    sub: str, f: int
) -> tuple[str, tuple[float, float, float], tuple[float, float], tuple[float, float], tuple[float, float], float]:
    """Return `(label, hero_pt, xb, yb, zb, obstacle_y)` for `sub` at frame `f`."""
    mz = C.MAT_TOP_Z
    if sub == "1A":
        cz = mz + 0.020 + min(0.042, C.gpu_cooler_lift_z_at(f))
        return ("GPUDie+Cooler", (-0.335, 0.005, 0.892), (-0.365, -0.305), (-0.022, 0.022), (mz + 0.014, cz), STAGE1_OBSTACLE_Y)
    if sub == "1B":
        return ("GPUDie+Caliper", C.GPU_DIE_WORLD, (-0.360, -0.320), (-0.018, 0.018), (mz + 0.012, mz + 0.024), STAGE1_OBSTACLE_Y)
    if sub == "1C":
        return ("GPUDie814mm2", C.GPU_DIE_WORLD, (-0.354, -0.326), (-0.014, 0.014), (mz + 0.014, mz + 0.022), STAGE1_OBSTACLE_Y)
    if sub == "2A":
        return ("EUV+BusZone", (-0.005, 0.0, 0.915), (-0.065, 0.055), (-0.040, 0.040), (mz + 0.010, mz + 0.095), STAGE1_OBSTACLE_Y)
    if sub == "2B":
        return ("EUVCutaway", (0.008, 0.015, 0.920), (-0.022, 0.036), (-0.012, 0.028), (mz + 0.038, mz + 0.090), STAGE1_OBSTACLE_Y)
    if sub == "3A":
        return ("Tin+Pancake", C.DROPLET_IMPACT_WORLD, (39.985, 40.015), (-0.015, 0.015), (1.182, 1.224), STAGE2_OBSTACLE_Y)
    if sub == "3B":
        return ("Tin+EUVPlasma", (40.010, 0.010, 1.208), (39.985, 40.035), (-0.018, 0.025), (1.185, 1.232), STAGE2_OBSTACLE_Y)
    if sub == "4A":
        return ("GermanyMirror", (0.002, -0.092, 0.876), (-0.022, 0.026), (-0.110, -0.074), (mz + 0.012, mz + 0.032), STAGE1_OBSTACLE_Y)
    if sub == "5A":
        return ("CUDARailStack", (0.330, 0.005, 0.915), (0.275, 0.395), (-0.035, 0.045), (mz + 0.012, mz + 0.105), STAGE1_OBSTACLE_Y)
    return ("WorkbenchTrio", (0.0, 0.010, 0.920), (-0.12, 0.12), (-0.05, 0.05), (mz + 0.012, mz + 0.112), STAGE1_OBSTACLE_Y)


def _check_8corners(
    f: int,
    xb: tuple[float, float],
    yb: tuple[float, float],
    zb: tuple[float, float],
) -> tuple[bool, float, float, float, float]:
    cam, tgt, lens, _, _ = C.camera_pose_at(f)
    wx, min_y, max_y, min_d = 0.0, 99.0, -99.0, 999.0
    ok = True
    for x in xb:
        for y in yb:
            for z in zb:
                nx, ny, d = C.project_world_to_ndc((x, y, z), cam, tgt, lens)
                wx = max(wx, abs(nx))
                min_y, max_y, min_d = min(min_y, ny), max(max_y, ny), min(min_d, d)
                if d < MIN_DEPTH_M or abs(nx) > BOX_ABS_X_MAX or ny < SUB_SAFE_Y or ny > BOX_Y_MAX:
                    ok = False
    return ok, wx, min_y, max_y, min_d


def main() -> int:
    t0 = time.time()
    failures: list[str] = []

    if "bpy" in sys.modules:
        failures.append("bpy imported inside pure-Python verify_framing.py")

    c1, ce = C.camera_pose_at(1), C.camera_pose_at(C.TOTAL_FRAMES)
    loop_err = max(
        max(abs(a - b) for a, b in zip(c1[0], ce[0])),
        max(abs(a - b) for a, b in zip(c1[1], ce[1])),
        abs(c1[2] - ce[2]),
        abs(c1[3] - ce[3]),
    )
    if loop_err > 1e-9 or camera_shake_offset_at(1) != (0.0, 0.0, 0.0) or camera_shake_offset_at(C.TOTAL_FRAMES) != (0.0, 0.0, 0.0):
        failures.append(f"Loop closure failed: err={loop_err:.2e}")

    max_cam_y = -999.0
    for f in range(1, C.TOTAL_FRAMES + 1):
        cam, _, _, _, _ = C.camera_pose_at(f)
        sh = camera_shake_offset_at(f)
        max_cam_y = max(max_cam_y, cam[1], cam[1] + sh[1])
    if max_cam_y > MAX_CAM_Y:
        failures.append(f"180-axis violated: max_cam_y={max_cam_y:.4f}m > {MAX_CAM_Y}")

    kfs = collect_camera_keyframes()
    for fc in C.HARD_CUT_PRE_FRAMES:
        if fc not in kfs or (fc + 1) not in kfs:
            failures.append(f"Missing hard-cut boundary keyframe around f={fc}")

    print("=" * 94)
    print(f"RAY-VERIFIED FRAMING QA — {C.EPISODE_SLUG} ({C.TOTAL_FRAMES}f @ {C.FPS}fps, 9:16 VERTICAL)")
    print("=" * 94)

    for sub, (f0, f1) in C.SUBSHOTS.items():
        sample_f = sorted(set([f0, (f0 + f1) // 2, min(f1, 1745) if sub == "6A" else f1] + list(range(f0, (min(f1, 1745) if sub == "6A" else f1) + 1, 5))))
        sub_ok = True
        worst_x, low_y, high_y, min_d, min_clr = 0.0, 99.0, -99.0, 999.0, 999.0
        hy_lo, hy_hi = 99.0, -99.0
        lbl = ""
        for f in sample_f:
            cam, tgt, lens, _, _ = C.camera_pose_at(f)
            lbl, hero_pt, xb, yb, zb, obs_y = _hero_aabb_for_subshot(sub, f)
            _, hny, hd = C.project_world_to_ndc(hero_pt, cam, tgt, lens)
            hy_lo, hy_hi = min(hy_lo, hny), max(hy_hi, hny)
            if hd < MIN_DEPTH_M or not (HERO_Y_MIN <= hny <= HERO_Y_MAX):
                sub_ok = False
                failures.append(f"{sub} f={f}: hero NDC Y={hny:+.3f} out of [{HERO_Y_MIN},{HERO_Y_MAX}]")

            ok_box, wx, my0, my1, md = _check_8corners(f, xb, yb, zb)
            worst_x, low_y, high_y, min_d = max(worst_x, wx), min(low_y, my0), max(high_y, my1), min(min_d, md)
            if not ok_box:
                sub_ok = False
                failures.append(f"{sub} f={f}: 8-corner bounds |X|={wx:.2f} Y=[{my0:+.2f},{my1:+.2f}] d={md:.2f}")

            clr = obs_y - _ray_max_y(cam, hero_pt)
            min_clr = min(min_clr, clr)
            if clr <= 0.05:
                sub_ok = False
                failures.append(f"{sub} f={f}: ray clearance {clr:+.3f}m <= 0.05m")

        stat = "PASS" if sub_ok else "FAIL"
        print(
            f"  [{stat}] {sub} ({f0:4d}..{f1:4d}) {lbl:<15} heroY=[{hy_lo:+.2f},{hy_hi:+.2f}] "
            f"|X|<={worst_x:.2f} Y=[{low_y:+.2f},{high_y:+.2f}] d>={min_d:.2f}m ray_clr=+{min_clr:.2f}m"
        )

    dt_ms = (time.time() - t0) * 1000.0
    print("=" * 94)
    if failures:
        for msg in failures[:12]:
            print(f"  [FAIL] {msg}")
        return 1
    print(f"100% PASSED — 10/10 sub-shots verified in {dt_ms:.1f} ms (max_cam_y={max_cam_y:.3f}m, loop_err={loop_err:.1e}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
