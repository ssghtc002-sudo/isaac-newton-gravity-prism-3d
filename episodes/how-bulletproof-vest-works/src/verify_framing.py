"""
verify_framing.py — Zero-bpy Mathematical 9:16 Projection & Ray-Clearance Verifier
Episode: `how-bulletproof-vest-works` V2 Director's Cut (36.0s, 2160 frames @ 60fps)

Verifies all 12 `C.QA_KEY_FRAMES` mathematically in <0.1s:
  - 1A (Q1 f=24, Q2 f=46): 4K Glock + muzzle + ejecting casing + exiting bullet framed; Shooter torso off-screen (nx <= -1.50)
  - 1B (Q3 f=115): Glock left, Officer eyes/crown right (crown ny <= 0.84), BIG 2.85x bullet between, Shooter torso off-screen (nx <= -1.15)
  - 2A (Q4 f=235): Full BIG 2.85x spinning copper bullet (nose, mid, tail) dead-center macro, fstop >= 3.0
  - 2B (Q5 f=308): Direct chest impact on Officer's bulletproof vest dead-center
  - 3B (Q6 f=520): ALL 6 separated layers AND ALL 4 `C.LAYER_LABEL_SPECS` plaque centers + left/right edges inside |nx| <= 0.86, ny in [-0.42, +0.84]
  - 4A/4B (Q7 f=760, Q8 f=935): Hero bullet centered + 100% curved-panel 3D ray clearance across all 6 layers
  - 4C (Q9 f=1075): Hero mushroom macro strictly in front of Layer 4 (L1..L3 hidden)
  - 5B (Q10 f=1335): Front-3/4 macro strictly in front of stretched L5 Kevlar catch cone (L1..L4 hidden) showing mushroom + net + L6 foam
  - 6B/6C (Q11 f=1770, Q12 f=1910): Officer eyes in [+0.20, +0.55], crown <= 0.82 (<= 0.86), chest vest + pluck/flick clear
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
STAGE1_BULLET_LEN_M = 0.0156 * 2.85  # 2.85x heroic Stage 1 9mm FMJ length (~0.0445 m)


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
    include_l5_cone_deform: bool = False,
) -> tuple[list[int], float]:
    """
    Cast exact 3D camera->hero ray against all active curved armor panels
    (`x_surf(y) = layer_x + panel_curve_x * (y / half_y)^2`, +/- half-thickness,
    plus optional L5 `Net_Stretch` trampoline cone displacement when inspecting Beat 5).
    Returns `(occluding_layer_1based_indices, min_clearance_mm)`.
    """
    cx, cy, cz = cam_pos
    px, py, pz = pt
    oz = C.STAGE2_ORIGIN[2]
    st = C.stage2_bullet_state_at(f)
    occluders: list[int] = []
    min_clr_m = 999.0

    for li in active_layers:
        spec = C.LAYER_SPECS[li]
        lx = C.layer_world_x_at(li, f)
        hy = 0.5 * spec["width_y"]
        hz = 0.5 * spec["height_z"]
        ht = 0.5 * spec["thickness"]
        prev_side: int | None = None

        for k in range(300):
            t = (k / 300.0) * 0.99
            rx = cx + t * (px - cx)
            ry = cy + t * (py - cy)
            rz = cz + t * (pz - cz)
            if -hy <= ry <= hy and -hz <= (rz - oz) <= hz:
                r = math.hypot(ry, rz - oz)
                # Ignore interior of blown-open tear hole on L1..L3 (r_hole = 0.0175m)
                if li <= 2 and r < 0.0175:
                    continue
                px_surf = lx + panel_curve_x * ((ry / hy) ** 2)
                if include_l5_cone_deform and li == 4 and r < 0.088:
                    u_cone = 1.0 - (r / 0.088)
                    px_surf += 0.048 * (u_cone ** 1.65) * st["net_stretch"]
                dist = rx - px_surf
                side = 1 if dist > 0.0 else -1
                min_clr_m = min(min_clr_m, abs(dist) - ht)
                if abs(dist) < ht or (prev_side is not None and side != prev_side):
                    occluders.append(li + 1)
                    break
                prev_side = side

    return (occluders, min_clr_m * 1000.0)


def _plaque_half_width_m(text: str) -> float:
    """Conservative half-width estimate for Beat 3 3D callout plaques (~4.4mm/char + 10mm side margin)."""
    return 0.0044 * len(text) + 0.010


def run_qa() -> bool:
    failures: list[str] = []
    n_total = len(C.QA_KEY_FRAMES)
    print(f"=== 9:16 Framing & Ray-Clearance QA for `{C.EPISODE_SLUG}` V2 ({n_total} Key Hero Frames) ===")

    shooter_torso_pt = (-0.95, 0.04, 1.30)

    for idx, f in enumerate(C.QA_KEY_FRAMES, start=1):
        pose = CAM.camera_pose_at(float(f))
        shot = pose["shot"]
        checks: list[tuple[str, tuple[float, float, float], tuple[float, float], tuple[float, float]]] = []
        extra_notes: list[str] = []

        if shot == "1A_gun_aim_fire":
            checks.append(("Glock_Center", C.GUN_REST_POS, (-0.40, 0.35), (-0.35, 0.35)))
            checks.append(("Glock_Muzzle", C.GUN_MUZZLE_POS, (-0.85, 0.85), (-0.35, 0.45)))
            if f >= C.EV["gunshot"]:
                bx, by, bz, _ = C.stage1_bullet_world_at(float(f))
                cx, cy, cz, *_ = C.shell_casing_world_at(float(f))
                checks.append(("Exit_Bullet", (bx, by, bz), (-0.40, 0.88), (-0.35, 0.45)))
                checks.append(("Brass_Shell", (cx, cy, cz), (-0.50, 0.50), (-0.20, 0.65)))
            st_nx, _, _ = project_ndc(shooter_torso_pt, pose)
            extra_notes.append(f"Shooter_Torso_nx={st_nx:+.2f}")
            if st_nx > -1.50:
                failures.append(
                    f"Q{idx:02d} f={f} [{shot}] Shooter_Torso intrudes on left edge: nx={st_nx:+.3f} (need <= -1.50)"
                )

        elif shot == "1B_wide_officer":
            bx, by, bz, _ = C.stage1_bullet_world_at(float(f))
            checks.append(("Glock_Left", C.GUN_REST_POS, (-0.90, -0.58), (-0.35, 0.35)))
            checks.append(("Flying_Bullet", (bx, by, bz), (-0.45, 0.25), (-0.30, 0.30)))
            checks.append(("Target_Eyes", C.TARGET_EYES_REST, (0.25, 0.62), (0.15, 0.70)))
            checks.append(("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], C.TARGET_HEIGHT_M), (0.25, 0.72), (0.30, 0.84)))
            checks.append(("Target_Vest", C.TARGET_CHEST_HIT, (0.15, 0.65), (-0.30, 0.30)))
            st_nx, _, _ = project_ndc(shooter_torso_pt, pose)
            extra_notes.append(f"Shooter_Torso_nx={st_nx:+.2f}")
            if st_nx > -1.15:
                failures.append(
                    f"Q{idx:02d} f={f} [{shot}] Shooter_Torso intrudes on left edge: nx={st_nx:+.3f} (need <= -1.15)"
                )

        elif shot == "2A_bullet_spin":
            bx, by, bz, _ = C.stage1_bullet_world_at(float(f))
            checks.append(("Bullet_Mid", (bx - 0.5 * STAGE1_BULLET_LEN_M, by, bz), (-0.20, 0.20), (-0.15, 0.15)))
            checks.append(("Bullet_Nose", (bx, by, bz), (0.10, 0.85), (-0.20, 0.20)))
            checks.append(("Bullet_Tail", (bx - STAGE1_BULLET_LEN_M, by, bz), (-0.88, -0.10), (-0.20, 0.20)))
            extra_notes.append(f"f/{pose['fstop']:.1f}")
            if pose["fstop"] < 3.0:
                failures.append(f"Q{idx:02d} f={f} [{shot}] fstop={pose['fstop']:.1f} too shallow (need >= 3.0)")

        elif shot == "2B_vest_impact":
            bx, by, bz, _ = C.stage1_bullet_world_at(float(f))
            checks.append(("Impact_Bullet", (bx, by, bz), (-0.45, 0.45), (-0.35, 0.35)))
            checks.append(("Target_Vest", C.TARGET_CHEST_HIT, (-0.45, 0.45), (-0.35, 0.35)))

        elif shot in ("3A_layers_open", "3B_layers_labels"):
            ox, oy, oz = C.STAGE2_ORIGIN
            # Verify ALL 6 separated vest layers (centers + top/bottom vertical extents)
            for li in range(len(C.LAYER_SPECS)):
                spec = C.LAYER_SPECS[li]
                lx = C.layer_world_x_at(li, float(f))
                hz = 0.5 * spec["height_z"]
                checks.append((f"L{li+1}_Ctr", (lx, oy, oz), (-0.86, 0.86), (-0.42, 0.84)))
                if li in (0, 5):
                    checks.append((f"L{li+1}_Bot", (lx, oy, oz - hz), (-0.86, 0.86), (-0.42, 0.84)))
                    checks.append((f"L{li+1}_Top", (lx, oy, oz + hz), (-0.86, 0.86), (-0.42, 0.84)))

            # Verify ALL 4 top 3D callout labels (`C.LAYER_LABEL_SPECS` center + left/right plaque edges!)
            for lbl in C.LAYER_LABEL_SPECS:
                lid = lbl["id"]
                px = ox + float(lbl["plaque_dx"])
                pz = oz + float(lbl["plaque_dz"])
                hw = _plaque_half_width_m(lbl["text"])
                checks.append((f"{lid}_Ctr", (px, oy, pz), (-0.86, 0.86), (-0.42, 0.84)))
                checks.append((f"{lid}_L", (px - hw, oy, pz), (-0.86, 0.86), (-0.42, 0.84)))
                checks.append((f"{lid}_R", (px + hw, oy, pz), (-0.86, 0.86), (-0.42, 0.84)))

        elif shot in ("4A_tear_l1_l2", "4B_tear_l3"):
            st = C.stage2_bullet_state_at(float(f))
            bx, by, bz = st["x"], st["y"], st["z"]
            checks.append(("Hero_Bullet", (bx - 0.008, by, bz), (-0.50, 0.50), (-0.40, 0.40)))
            occ_n, clr_n = check_stage2_ray_clearance(float(f), pose["pos"], (bx, by, bz))
            occ_m, clr_m = check_stage2_ray_clearance(float(f), pose["pos"], (bx - 0.008, by, bz))
            occ_all = sorted(set(occ_n) | set(occ_m))
            extra_notes.append(f"gap_clr=({clr_n:+.1f},{clr_m:+.1f})mm")
            if occ_all:
                failures.append(
                    f"Q{idx:02d} f={f} [{shot}] Curved-panel ray occluded by layers {occ_all} (nose={occ_n}, mid={occ_m})"
                )

        elif shot == "4C_mushroom_cu":
            st = C.stage2_bullet_state_at(float(f))
            bx, by, bz = st["x"], st["y"], st["z"]
            checks.append(("Hero_Mushroom", (bx - 0.008, by, bz), (-0.35, 0.35), (-0.30, 0.30)))
            # L1..L3 hidden during f=1006..1140; camera must sit strictly in front (-X) of Layer 4
            x_l4 = C.layer_world_x_at(3, float(f))
            margin_mm = (x_l4 - pose["pos"][0]) * 1000.0
            extra_notes.append(f"front_L4_margin={margin_mm:.1f}mm")
            if margin_mm < 30.0:
                failures.append(
                    f"Q{idx:02d} f={f} [{shot}] Camera not cleanly in front of L4 (margin={margin_mm:.1f}mm)"
                )

        elif shot in ("5A_net_stretch", "5B_foam_dead_stop"):
            st = C.stage2_bullet_state_at(float(f))
            bx, by, bz = st["x"], st["y"], st["z"]
            x_l5 = C.layer_world_x_at(4, float(f))
            x_l6 = C.layer_world_x_at(5, float(f))
            checks.append(("Hero_Mushroom", (bx - 0.008, by, bz), (-0.55, 0.45), (-0.35, 0.35)))
            checks.append(("L5_CatchNet", (x_l5, by, bz), (-0.88, 0.40), (-0.40, 0.40)))
            checks.append(("L6_TraumaFoam", (x_l6, by, bz), (-0.45, 0.75), (-0.40, 0.40)))
            # L1..L4 hidden during f=1141..1500; verify camera ray to mushroom bullet stays strictly in front of deformed L5 cone!
            occ56, clr56 = check_stage2_ray_clearance(
                float(f),
                pose["pos"],
                (bx - 0.008, by, bz),
                active_layers=(4, 5),
                include_l5_cone_deform=True,
            )
            extra_notes.append(f"front_L5_cone_clr={clr56:+.1f}mm")
            if occ56:
                failures.append(
                    f"Q{idx:02d} f={f} [{shot}] Front-3/4 ray occluded by layers {occ56} (clr={clr56:+.1f}mm)"
                )

        else:
            # Beat 6: 6A_vest_punch, 6B_hero_pluck, 6C_hero_flick
            checks.append(("Target_Eyes", C.TARGET_EYES_REST, (-0.45, 0.45), (0.20, 0.55)))
            checks.append(("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], C.TARGET_HEIGHT_M), (-0.45, 0.50), (0.30, 0.82)))
            checks.append(("Target_Vest", C.TARGET_CHEST_HIT, (-0.45, 0.45), (-0.40, 0.25)))

        row_parts = []
        for label, pt, (xlo, xhi), (ylo, yhi) in checks:
            nx, ny, zd = project_ndc(pt, pose)
            ok = (xlo <= nx <= xhi) and (ylo <= ny <= yhi) and (zd > 0.05)
            # Keep printout compact for dense multi-label Beat 3 while checking EVERY point strictly
            if not ok or not label.endswith(("_L", "_R")) or shot != "3B_layers_labels":
                row_parts.append(f"{label}=({nx:+.2f},{ny:+.2f})")
            if not ok:
                failures.append(
                    f"Q{idx:02d} f={f} [{shot}] {label} out of bounds: nx={nx:+.3f} not in [{xlo},{xhi}] or ny={ny:+.3f} not in [{ylo},{yhi}]"
                )
        if shot in ("3A_layers_open", "3B_layers_labels"):
            extra_notes.append(f"checked_4_labels_L/C/R+6_layers")
        row_parts.extend(extra_notes)
        status = "OK" if not any(f"Q{idx:02d} f={f} " in m for m in failures) else "FAIL"
        print(f"  [{status}] Q{idx:02d} f={f:4d} ({shot:18s}): " + " | ".join(row_parts))

    if failures:
        print(f"\nFAILED ({len(failures)} issues):")
        for m in failures:
            print("  -", m)
        return False
    print(f"\nALL {n_total}/{n_total} V2 DIRECTOR'S CUT QA KEY FRAMES PASSED 100%!")
    return True


if __name__ == "__main__":
    raise SystemExit(0 if run_qa() else 1)
