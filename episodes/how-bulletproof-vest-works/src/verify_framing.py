"""
verify_framing.py — Zero-bpy Mathematical 9:16 Projection Verifier for `how-bulletproof-vest-works`

Verifies every single one of our 15 Full HD QA frames mathematically:
  - Hero centered cleanly inside 9:16 safe bounds
  - Target Guy crown NDC Y <= 0.88 (zero head cut-off!)
  - Foreground Glock & spinning 9mm bullet & all 6 exploded layers cleanly visible
  - Zero subtitle overlap (hero NDC Y >= -0.50)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

import cinema_camera as CAM  # noqa: E402
import vest_contract as C  # noqa: E402

ASPECT = 9.0 / 16.0  # 0.5625 (1080x1920)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(v):
    L = math.sqrt(_dot(v, v))
    return (v[0] / L, v[1] / L, v[2] / L) if L > 1e-12 else (0.0, 0.0, 1.0)


def project_ndc(pt: tuple[float, float, float], pose: dict) -> tuple[float, float, float]:
    """Project 3D point into 9:16 NDC (nx in [-1,1], ny in [-1,1], depth_m)."""
    cam_pos = pose["pos"]
    fwd = _norm(_sub(pose["target"], cam_pos))
    right = _norm(_cross(fwd, (0.0, 0.0, 1.0)))
    up = _cross(right, fwd)

    rel = _sub(pt, cam_pos)
    z_d = _dot(rel, fwd)
    x_c = _dot(rel, right)
    y_c = _dot(rel, up)
    if z_d <= 1e-5:
        return (99.0, 99.0, z_d)

    # sensor_fit = VERTICAL, sensor_height = 36mm -> half_v = 18/lens, half_h = half_v * aspect
    half_v = (CAM.SENSOR_HEIGHT_MM * 0.5) / pose["lens_mm"]
    half_h = half_v * ASPECT
    nx = (x_c / z_d) / half_h
    ny = (y_c / z_d) / half_v
    return (nx, ny, z_d)


def run_qa() -> bool:
    failures: list[str] = []
    print(f"=== 9:16 Framing QA for `{C.EPISODE_SLUG}` (15 Full HD Hero Frames) ===")

    for idx, f in enumerate(C.QA_15_FRAMES, start=1):
        pose = CAM.camera_pose_at(float(f))
        shot = pose["shot"]
        checks: list[tuple[str, tuple[float, float, float], tuple[float, float], tuple[float, float]]] = []

        if shot == "1A_gun_aim_fire":
            checks.append(("Glock_Center", C.GUN_REST_POS, (-0.55, 0.55), (-0.40, 0.45)))
            checks.append(("Glock_Muzzle", C.GUN_MUZZLE_POS, (-0.85, 0.85), (-0.40, 0.50)))
        elif shot == "1B_wide_scared":
            checks.append(("Glock_Left", C.GUN_REST_POS, (-0.98, 0.05), (-0.45, 0.45)))
            checks.append(("Target_Eyes", C.TARGET_EYES_REST, (-0.15, 0.85), (0.15, 0.72)))
            checks.append(("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], 1.80), (-0.15, 0.88), (0.35, 0.88)))
            checks.append(("Target_Vest", C.TARGET_CHEST_HIT, (-0.25, 0.80), (-0.35, 0.35)))
        elif shot == "1C_scared_cu":
            checks.append(("Target_Eyes", C.TARGET_EYES_REST, (-0.45, 0.45), (-0.10, 0.58)))
            checks.append(("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], 1.80), (-0.45, 0.55), (0.20, 0.88)))
        elif shot == "2A_bullet_spin":
            bx, by, bz, _ = C.stage1_bullet_world_at(float(f))
            checks.append(("Spinning_9mm", (bx - 0.008, by, bz), (-0.45, 0.45), (-0.35, 0.35)))
        elif shot in ("3A_layers_split", "3B_layers_inspect"):
            for li in (0, 5):
                lx = C.layer_world_x_at(li, float(f))
                checks.append((f"Layer_{li+1}", (lx, 0.0, 1.35), (-0.88, 0.88), (-0.45, 0.45)))
        elif shot in ("4A_tear_l1_l2", "4B_tear_l3", "4C_mushroom_cu", "5A_net_stretch", "5B_foam_dead_stop"):
            st = C.stage2_bullet_state_at(float(f))
            checks.append(("Hero_Bullet", (st["x"] - 0.006, st["y"], st["z"]), (-0.50, 0.50), (-0.40, 0.40)))
        else:
            checks.append(("Target_Eyes", C.TARGET_EYES_REST, (-0.45, 0.45), (0.10, 0.68)))
            checks.append(("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], 1.80), (-0.45, 0.50), (0.30, 0.88)))
            checks.append(("Target_Vest", C.TARGET_CHEST_HIT, (-0.45, 0.45), (-0.40, 0.25)))

        row_parts = []
        for label, pt, (xlo, xhi), (ylo, yhi) in checks:
            nx, ny, zd = project_ndc(pt, pose)
            ok = (xlo <= nx <= xhi) and (ylo <= ny <= yhi) and (zd > 0.05)
            row_parts.append(f"{label}=({nx:+.2f},{ny:+.2f},d={zd:.2f}m)")
            if not ok:
                failures.append(
                    f"F{idx:02d} f={f} [{shot}] {label} out of bounds: nx={nx:+.3f} not in [{xlo},{xhi}] or ny={ny:+.3f} not in [{ylo},{yhi}]"
                )
        status = "OK" if not any(f"f={f} " in m for m in failures) else "FAIL"
        print(f"  [{status}] F{idx:02d} f={f:4d} ({shot:18s}): " + " | ".join(row_parts))

    if failures:
        print(f"\nFAILED ({len(failures)} issues):")
        for m in failures:
            print("  -", m)
        return False
    print("\nALL 15 FULL HD QA FRAMES PASSED 100%!")
    return True


if __name__ == "__main__":
    raise SystemExit(0 if run_qa() else 1)
