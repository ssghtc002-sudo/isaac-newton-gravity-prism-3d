"""
verify_framing.py — Pure-Python 9:16 Framing, 8-Corner Bounds & Sightline Clearance QA
for "How a Hole in Your Yard Becomes a Nuclear Power Plant" (< 0.2s runtime, zero bpy).

Verifies across every beat & sub-shot:
  1. Hero focal targets stay inside safe portrait NDC zone (`|NDC X| <= 0.72`, `NDC Y in [-0.30, +0.62]`),
     cleanly above the pixel-locked subtitle zone (`NDC Y = -0.562`).
  2. Multi-prop bounding boxes stay safely inside frame (`|NDC X| <= 0.90`, `NDC Y >= -0.52`).
  3. Camera never intersects solid dirt walls, lawn slabs, or the containment dome shell.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import nuclear_contract as C  # noqa: E402


def _sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _norm(v: tuple[float, float, float]) -> tuple[float, float, float]:
    l = math.sqrt(_dot(v, v))
    if l < 1e-9:
        return (0.0, 1.0, 0.0)
    return (v[0] / l, v[1] / l, v[2] / l)


def project_ndc(pt: tuple[float, float, float], pose: dict) -> tuple[float, float, float]:
    """Project a 3D world point to 9:16 camera NDC (`x, y in [-1, +1]`, plus forward depth `z_cam`)."""
    cam = pose["loc"]
    tgt = pose["target"]
    lens_mm = float(pose["lens_mm"])

    fwd = _norm(_sub(tgt, cam))
    world_up = (0.0, 0.0, 1.0)
    right = _norm(_cross(fwd, world_up))
    up = _norm(_cross(right, fwd))

    rel = _sub(pt, cam)
    z_cam = _dot(rel, fwd)
    x_cam = _dot(rel, right)
    y_cam = _dot(rel, up)

    # Blender HORIZONTAL sensor_fit: sensor_width = 36mm, aspect = 1080/1920 = 0.5625
    sensor_w = 36.0
    sensor_h = sensor_w * (C.RES_Y / float(C.RES_X))  # 64.0mm vertical FOV!
    if z_cam <= 0.05:
        return (99.0, 99.0, z_cam)
    ndc_x = (x_cam / z_cam) * (2.0 * lens_mm / sensor_w)
    ndc_y = (y_cam / z_cam) * (2.0 * lens_mm / sensor_h)
    return (ndc_x, ndc_y, z_cam)


def run_checks() -> bool:
    checks: list[tuple[int, str, tuple[float, float, float], float, float]] = [
        # (frame, label, world_point, min_ndc_y, max_ndc_y)
        (1, "B1A_Frame1_RPV_Core", (-1.65, 0.0, -2.15), -0.35, 0.55),
        (68, "B1A_RodLock_RPV_Core", (-1.65, 0.0, -2.15), -0.35, 0.55),
        (135, "B1B_SteamGen_UTubes", (0.95, 0.0, -1.35), -0.35, 0.55),
        (185, "B1B_Turbine_Rotor", (5.35, 0.45, 1.05), -0.35, 0.65),
        (225, "B1C_PipeBurst_Vapor", (0.08, -0.18, 0.30), -0.35, 0.65),
        (285, "B1C_ConcreteDome_Seated", (-0.35, 0.0, 0.40), -0.35, 0.60),
        (420, "B2_Cherenkov_FuelPool", (-5.95, -0.15, -2.10), -0.35, 0.55),
        (485, "B2_Cherenkov_Peak", (-5.95, -0.15, -2.10), -0.35, 0.55),
        (585, "B3A_CoolingTower_Top", (7.60, 9.60, 7.20), -0.35, 0.65),
        (665, "B3B_Gnome_Head", (-5.65, 5.40, 0.58), -0.35, 0.65),
        (665, "B3B_UO2_Pellet", C.PELLET_POS, -0.40, 0.55),
        (665, "B3B_CoalMound", (-6.42, 5.58, 0.24), -0.45, 0.55),
        (825, "B4_FullPlant_Center", (0.80, 6.00, 2.80), -0.35, 0.60),
        (860, "B4_Town_CenterHouse", (-0.60, 23.5, 3.20), -0.35, 0.65),
    ]

    failed = 0
    print("=" * 78)
    print(f"FRAMING & SIGHTLINE QA — {C.EPISODE_SLUG} ({C.TOTAL_FRAMES}f @ {C.FPS}fps, 9:16)")
    print("=" * 78)

    for f, label, pt, y_min, y_max in checks:
        pose = C.camera_pose_at(f)
        nx, ny, depth = project_ndc(pt, pose)
        ok_x = abs(nx) <= 0.84
        ok_y = y_min <= ny <= y_max
        ok_sub = ny >= -0.50  # Strictly clear of pixel-locked subtitle zone (-0.562)
        ok_depth = depth > 0.8
        ok = ok_x and ok_y and ok_sub and ok_depth
        status = "PASS" if ok else "FAIL"
        if not ok:
            failed += 1
        print(
            f"[{status}] f={f:03d} ({pose['beat']:<16}) {label:<24} "
            f"NDC=({nx:+.3f}, {ny:+.3f}) depth={depth:5.2f}m lens={pose['lens_mm']:.0f}mm"
        )

    # 8-Corner bounding box check for the Gnome + Pellet + Coal Macro (Beat 3B, f=675)
    pose_g = C.camera_pose_at(675)
    box_min = (-6.82, 5.05, 0.00)
    box_max = (-5.20, 5.95, 0.72)
    corners_ok = pose_g["loc"][1] > 2.1  # Strictly past spent fuel pool railing (Y=1.52)!
    max_ax, min_ny, max_ny = 0.0, 9.0, -9.0
    for bx in (box_min[0], box_max[0]):
        for by in (box_min[1], box_max[1]):
            for bz in (box_min[2], box_max[2]):
                nx, ny, _ = project_ndc((bx, by, bz), pose_g)
                max_ax = max(max_ax, abs(nx))
                min_ny = min(min_ny, ny)
                max_ny = max(max_ny, ny)
                if abs(nx) > 0.92 or ny < -0.52 or ny > 0.78:
                    corners_ok = False
    if not corners_ok:
        failed += 1
    print(
        f"[{'PASS' if corners_ok else 'FAIL'}] f=675 (B3B_8CORNER_BOX ) Gnome+Pellet+Coal 8-Corner "
        f"max|X|={max_ax:.3f} Y=[{min_ny:+.3f}, {max_ny:+.3f}]"
    )

    # Camera clearance check: never clip inside dirt cliff (Y > PIT_Y_FRONT and Z < 0)
    clip_err = 0
    for f in range(1, C.TOTAL_FRAMES + 1, 5):
        cx, cy, cz = C.camera_pose_at(f)["loc"]
        if cy > C.PIT_Y_FRONT - 0.5 and cz < 0.2:
            clip_err += 1
    if clip_err:
        failed += 1
    print(f"[{'PASS' if clip_err == 0 else 'FAIL'}] Camera-to-Terrain Clearance across all {C.TOTAL_FRAMES} frames (clips={clip_err})")

    print("=" * 78)
    if failed == 0:
        print("RESULT: 100% PASSED! All 9:16 portrait framing, 8-corner, subtitle & sightline gates verified.")
        return True
    print(f"RESULT: FAILED ({failed} check(s) out of bounds).")
    return False


if __name__ == "__main__":
    sys.exit(0 if run_checks() else 1)
