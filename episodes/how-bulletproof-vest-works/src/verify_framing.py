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


def check_stage2_ray_clearance(
    f: float,
    cam_pos: tuple[float, float, float],
    pt: tuple[float, float, float],
    active_layers: tuple[int, ...] = (0, 1, 2, 3, 4, 5),
    panel_curve_x: float = 0.014,
) -> tuple[list[int], float]:
    """
    Cast exact 3D camera->hero ray against all active curved armor panels
    (`x_surf(y) = layer_x + panel_curve_x * (y / half_y)^2`, +/- half-thickness).
    Returns `(occluding_layer_1based_indices, min_clearance_mm)`.
    """
    cx, cy, cz = cam_pos
    px, py, pz = pt
    oz = C.STAGE2_ORIGIN[2]
    occluders: list[int] = []
    min_clr_m = 999.0

    for li in active_layers:
        spec = C.LAYER_SPECS[li]
        lx = C.layer_world_x_at(li, f)
        hy = 0.5 * spec["width_y"]
        hz = 0.5 * spec["height_z"]
        ht = 0.5 * spec["thickness"]
        prev_side: int | None = None

        for k in range(250):
            t = (k / 250.0) * 0.99
            rx = cx + t * (px - cx)
            ry = cy + t * (py - cy)
            rz = cz + t * (pz - cz)
            if -hy <= ry <= hy and -hz <= (rz - oz) <= hz:
                # Ignore interior of blown-open tear hole on L1..L3
                if li <= 2 and math.hypot(ry, rz - oz) < 0.014:
                    continue
                px_surf = lx + panel_curve_x * ((ry / hy) ** 2)
                dist = rx - px_surf
                side = 1 if dist > 0.0 else -1
                min_clr_m = min(min_clr_m, abs(dist) - ht)
                if abs(dist) < ht or (prev_side is not None and side != prev_side):
                    occluders.append(li + 1)
                    break
                prev_side = side

    return (occluders, min_clr_m * 1000.0)


def run_qa() -> bool:
    failures: list[str] = []
    print(f"=== 9:16 Framing & Ray-Clearance QA for `{C.EPISODE_SLUG}` (15 Full HD Hero Frames) ===")

    shooter_torso_pt = (-0.95, 0.04, 1.30)

    for idx, f in enumerate(C.QA_15_FRAMES, start=1):
        pose = CAM.camera_pose_at(float(f))
        shot = pose["shot"]
        checks: list[tuple[str, tuple[float, float, float], tuple[float, float], tuple[float, float]]] = []
        extra_notes: list[str] = []

        if shot == "1A_gun_aim_fire":
            checks.append(("Glock_Center", C.GUN_REST_POS, (-0.35, 0.35), (-0.35, 0.35)))
            checks.append(("Glock_Muzzle", C.GUN_MUZZLE_POS, (-0.85, 0.85), (-0.35, 0.45)))
            st_nx, _, _ = project_ndc(shooter_torso_pt, pose)
            extra_notes.append(f"Shooter_Torso_nx={st_nx:+.2f}")
            if st_nx > -1.15:
                failures.append(
                    f"F{idx:02d} f={f} [{shot}] Shooter_Torso intrudes on left edge: nx={st_nx:+.3f} (need <= -1.15)"
                )
        elif shot == "1B_wide_scared":
            checks.append(("Glock_Left", C.GUN_REST_POS, (-0.88, -0.60), (-0.35, 0.35)))
            checks.append(("Target_Eyes", C.TARGET_EYES_REST, (0.20, 0.58), (0.15, 0.70)))
            checks.append(("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], 1.80), (0.20, 0.72), (0.30, 0.85)))
            checks.append(("Target_Vest", C.TARGET_CHEST_HIT, (0.10, 0.65), (-0.30, 0.30)))
            st_nx, _, _ = project_ndc(shooter_torso_pt, pose)
            extra_notes.append(f"Shooter_Torso_nx={st_nx:+.2f}")
            if st_nx > -1.15:
                failures.append(
                    f"F{idx:02d} f={f} [{shot}] Shooter_Torso intrudes on left edge: nx={st_nx:+.3f} (need <= -1.15)"
                )
        elif shot == "1C_scared_cu":
            checks.append(("Target_Eyes", C.TARGET_EYES_REST, (-0.45, 0.45), (-0.10, 0.58)))
            checks.append(("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], 1.80), (-0.45, 0.55), (0.20, 0.88)))
        elif shot == "2A_bullet_spin":
            bx, by, bz, _ = C.stage1_bullet_world_at(float(f))
            checks.append(("Spinning_9mm", (bx - 0.008, by, bz), (-0.15, 0.15), (-0.15, 0.15)))
            extra_notes.append(f"f/{pose['fstop']:.1f}")
            if pose["fstop"] < 3.0:
                failures.append(f"F{idx:02d} f={f} [{shot}] fstop={pose['fstop']:.1f} too shallow (need >= 3.0)")
        elif shot in ("3A_layers_split", "3B_layers_inspect"):
            for li in (0, 5):
                lx = C.layer_world_x_at(li, float(f))
                checks.append((f"Layer_{li+1}", (lx, 0.0, 1.35), (-0.88, 0.88), (-0.45, 0.45)))
        elif shot in ("4A_tear_l1_l2", "4B_tear_l3", "4C_mushroom_cu", "5A_net_stretch", "5B_foam_dead_stop"):
            st = C.stage2_bullet_state_at(float(f))
            bx, by, bz = st["x"], st["y"], st["z"]
            checks.append(("Hero_Bullet", (bx - 0.006, by, bz), (-0.50, 0.50), (-0.40, 0.40)))

            # Verify 3D curved-panel ray clearance on Stage 2 hero frames!
            if shot == "4C_mushroom_cu":
                # L1..L3 hidden during f=1081..1200; camera sits cleanly in front (-X) of Layer 4
                x_l4 = C.layer_world_x_at(3, float(f))
                margin_mm = (x_l4 - pose["pos"][0]) * 1000.0
                extra_notes.append(f"front_L4_margin={margin_mm:.1f}mm")
                if margin_mm < 30.0:
                    failures.append(
                        f"F{idx:02d} f={f} [{shot}] Camera not cleanly in front of L4 (margin={margin_mm:.1f}mm)"
                    )
            elif f <= 875:
                # L1 is frontmost; verify bullet body is unobstructed by all panels
                occ, clr_mm = check_stage2_ray_clearance(float(f), pose["pos"], (bx - 0.006, by, bz))
                extra_notes.append(f"ray_clr={clr_mm:+.1f}mm")
                if occ:
                    failures.append(f"F{idx:02d} f={f} [{shot}] Ray occluded by layers {occ}")
            else:
                # F10 (L2), F11 (L3), F13 (L5), F14 (L6): side-profile gap must be 100% clear of ALL 6 curved layers!
                occ_n, clr_n = check_stage2_ray_clearance(float(f), pose["pos"], (bx, by, bz))
                occ_m, clr_m = check_stage2_ray_clearance(float(f), pose["pos"], (bx - 0.006, by, bz))
                occ_all = sorted(set(occ_n) | set(occ_m))
                extra_notes.append(f"gap_clr=({clr_n:+.1f},{clr_m:+.1f})mm")
                if occ_all:
                    failures.append(
                        f"F{idx:02d} f={f} [{shot}] Curved-panel ray occluded by layers {occ_all} (nose={occ_n}, mid={occ_m})"
                    )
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
        row_parts.extend(extra_notes)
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
