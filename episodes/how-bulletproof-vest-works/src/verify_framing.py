"""
verify_framing.py — Zero-bpy Mathematical 9:16 Projection & Ray-Clearance Verifier
Episode: `how-bulletproof-vest-works` V7 26.5s Cinema Master (26.5s, 1590 frames @ 60fps)

Verifies all 12 V7 `C.QA_KEY_FRAMES` `(18, 36, 130, 258, 330, 460, 905, 1140, 1268, 1388, 1450, 1540)`
+ `END f=1580` + V7 7-cut continuity `(54, 238, 294, 582, 854, 954, 1206)` + Beat 3 sleek capsule
clearance + Stage 2 curved-panel 3D ray clearance in <0.1s using `framing_math.py`.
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
from framing_math import (  # noqa: E402, F401
    ASPECT, PLAQUE_HALF_HEIGHT_M, STAGE1_BULLET_LEN_M, STAGE2_BULLET_LEN_M,
    _check_beat3_plaque_clearance, _ray_y_at_x, _sub, _vlen, check_stage2_ray_clearance, project_ndc,
)

EXPECTED_HARD_CUTS: tuple[int, ...] = (54, 238, 294, 582, 854, 954, 1206)


def _capsule_half_width_m(text: str) -> float:
    """Half-width for V7 sleek rounded-capsule Beat 3 callout labels (Title Case + numbered dot)."""
    return max(0.044, 0.5 * (min(0.092, len(text) * 0.0112 * 0.60) + 0.020))


def _front_facing_dot(cam_pos: tuple[float, float, float], hero_pt: tuple[float, float, float]) -> float:
    """Cosine between Officer's `TARGET_FWD_XY` and XY vector from hero toward camera (`1.0` = dead front-on)."""
    vx, vy = cam_pos[0] - hero_pt[0], cam_pos[1] - hero_pt[1]
    mag, (fx, fy) = math.hypot(vx, vy), C.TARGET_FWD_XY
    fmag = math.hypot(fx, fy)
    return 0.0 if mag < 1e-6 else ((vx / mag) * (fx / fmag)) + ((vy / mag) * (fy / fmag))


def _check_v7_continuity() -> tuple[list[str], str]:
    """Verify exact V7 7-cut list `(54, 238, 294, 582, 854, 954, 1206)` & smooth non-cut motion across 1..1590."""
    errs: list[str] = []
    if tuple(CAM.HARD_CUT_PRE_FRAMES) != EXPECTED_HARD_CUTS:
        errs.append(f"HARD_CUT_PRE_FRAMES mismatch: got {CAM.HARD_CUT_PRE_FRAMES}, expected {EXPECTED_HARD_CUTS}")
    cut_set = set(CAM.HARD_CUT_PRE_FRAMES)
    max_dp, max_dt, max_dr = (0.0, 0), (0.0, 0), (0.0, 0)
    prev = CAM.camera_pose_at(1.0)
    for f in range(2, C.TOTAL_FRAMES + 1):
        cur = CAM.camera_pose_at(float(f))
        if (f - 1) not in cut_set:
            dp = _vlen(_sub(cur["pos"], prev["pos"]))
            dt = _vlen(_sub(cur["target"], prev["target"]))
            dr = abs(float(cur.get("roll_deg", 0.0)) - float(prev.get("roll_deg", 0.0)))
            max_dp = (dp, f) if dp > max_dp[0] else max_dp
            max_dt = (dt, f) if dt > max_dt[0] else max_dt
            max_dr = (dr, f) if dr > max_dr[0] else max_dr
            if dp > 0.050 or dt > 0.080 or dr > 1.50:
                errs.append(f"Non-cut jump f={f-1}->{f}: d_pos={dp*1000:.1f}mm, d_tgt={dt*1000:.1f}mm, d_roll={dr:.2f}deg")
        prev = cur
    summary = (
        f"Continuity OK: {len(cut_set)} hard cuts {CAM.HARD_CUT_PRE_FRAMES}, "
        f"max non-cut step d_pos={max_dp[0]*1000:.1f}mm @f={max_dp[1]}, "
        f"d_tgt={max_dt[0]*1000:.1f}mm @f={max_dt[1]}, d_roll={max_dr[0]:.2f}deg @f={max_dr[1]}"
    )
    return errs, summary


def verify_all_frames() -> bool:
    """Run full V7 continuity + 12 QA hero keyframe + `END f=1580` framing & 3D ray-clearance checks."""
    failures: list[str] = []
    n_total = len(C.QA_KEY_FRAMES)
    print(
        f"=== 9:16 Framing & Ray-Clearance QA for `{C.EPISODE_SLUG}` V7 "
        f"({n_total} Key Hero Frames, {C.TOTAL_FRAMES}f / {C.DURATION_S:.1f}s) ==="
    )

    cont_errs, cont_summary = _check_v7_continuity()
    failures.extend(cont_errs)
    print(f"  [{'OK' if not cont_errs else 'FAIL'}] {cont_summary}")

    shooter_torso_pt = (C.SHOOTER_POS[0], C.SHOOTER_POS[1], 1.30)
    gun_rear_pt = (-0.51, -0.14, 1.33)
    gun_gripmag_pt = (-0.49, -0.14, 1.22)
    muzzle_flame_tip_pt = (C.GUN_MUZZLE_POS[0] + 0.065, C.GUN_MUZZLE_POS[1], C.GUN_MUZZLE_POS[2])
    target_crown_pt = (C.TARGET_POS[0], C.TARGET_POS[1], C.TARGET_HEIGHT_M)
    target_belly_pt = (C.TARGET_CHEST_HIT[0] + 0.03, C.TARGET_CHEST_HIT[1], 1.18)

    for idx, f in enumerate(C.QA_KEY_FRAMES, start=1):
        pose = CAM.camera_pose_at(float(f))
        shot = pose["shot"]
        roll_deg = float(pose.get("roll_deg", 0.0))
        checks: list[tuple[str, tuple[float, float, float], tuple[float, float], tuple[float, float]]] = []
        extra_notes: list[str] = []

        if shot == "1A_gun_aim_fire":
            checks.extend([
                ("P320_Rear", gun_rear_pt, (-0.82, -0.20), (-0.50, 0.55)),
                ("P320_GripMag", gun_gripmag_pt, (-0.80, -0.20), (-0.50, 0.35)),
                ("P320_Center", C.GUN_REST_POS, (-0.75, -0.20), (-0.50, 0.55)),
                ("P320_Muzzle", C.GUN_MUZZLE_POS, (-0.60, -0.15), (-0.50, 0.55)),
            ])
            if f >= C.EV["gunshot"]:
                bx, by, bz, _ = C.stage1_bullet_world_at(float(f))
                cx, cy, cz, *_ = C.shell_casing_world_at(float(f))
                checks.extend([
                    ("Muzzle_Flame", muzzle_flame_tip_pt, (-0.88, 0.88), (-0.50, 0.72)),
                    ("Exit_Bullet", (bx, by, bz), (-0.88, 0.88), (-0.50, 0.72)),
                    ("Brass_Shell", (cx, cy, cz), (-0.88, 0.88), (-0.50, 0.72)),
                ])
            checks.extend([
                ("Target_Vest", C.TARGET_CHEST_HIT, (0.42, 0.72), (-0.25, 0.35)),
                ("Target_Eyes", C.TARGET_EYES_REST, (0.45, 0.74), (0.15, 0.36)),
                ("Target_Crown", target_crown_pt, (0.46, 0.76), (0.25, 0.45)),
            ])
            st_nx, _, st_depth = project_ndc(shooter_torso_pt, pose)
            sl_nx, _, _ = project_ndc((-0.55, -0.16, 1.29), pose)
            gr_nx, _, _ = project_ndc(gun_rear_pt, pose)
            extra_notes.append(
                f"f/{pose['fstop']:.1f} fd={pose['focus_dist']:.2f}m roll={roll_deg:+.1f}deg "
                f"Sleeve_nx={sl_nx:+.2f} Shooter_Torso_nx={st_nx:+.2f}"
            )
            if st_depth > 0.0 and st_nx > -2.0:
                failures.append(f"Q{idx:02d} f={f} [{shot}] Shooter_Torso visible on screen: nx={st_nx:+.2f} (need < -2.0)")
            if sl_nx >= gr_nx - 0.05:
                failures.append(f"Q{idx:02d} f={f} [{shot}] Forearm sleeve ({sl_nx:+.2f}) occludes P320_Rear ({gr_nx:+.2f})")
            if pose["fstop"] < 5.0:
                failures.append(f"Q{idx:02d} f={f} [{shot}] fstop={pose['fstop']:.1f} too shallow (need >= 5.0)")

        elif shot in ("1B_whip_to_chase", "1B_bullet_chase", "2A_bullet_chase_close"):
            bx, by, bz, _ = C.stage1_bullet_world_at(float(f))
            checks.extend([
                ("Bullet_Nose", (bx, by, bz), (-0.72, 0.28), (-0.35, 0.25)),
                ("Bullet_Mid", (bx - 0.5 * STAGE1_BULLET_LEN_M, by, bz), (-0.72, 0.28), (-0.35, 0.25)),
                ("Bullet_Tail", (bx - STAGE1_BULLET_LEN_M, by, bz), (-0.72, 0.28), (-0.35, 0.25)),
                ("Target_Eyes", C.TARGET_EYES_REST, (-0.15, 0.72), (0.42, 0.58)),
                ("Target_Crown", target_crown_pt, (-0.45, 0.72), (0.52, 0.78)),
                ("Target_Vest", C.TARGET_CHEST_HIT, (-0.15, 0.75), (-0.40, 0.25)),
            ])
            extra_notes.append(f"f/{pose['fstop']:.1f} fd={pose['focus_dist']:.2f}m roll={roll_deg:+.1f}deg")
            if pose["fstop"] < 5.0:
                failures.append(f"Q{idx:02d} f={f} [{shot}] fstop={pose['fstop']:.1f} too shallow (need >= 5.0)")

        elif shot == "2B_vest_impact":
            bx, by, bz, _ = C.stage1_bullet_world_at(float(f))
            checks.extend([
                ("Impact_Bullet", (bx, by, bz), (-0.35, 0.35), (-0.30, 0.30)),
                ("Target_Vest", C.TARGET_CHEST_HIT, (-0.35, 0.35), (-0.30, 0.30)),
            ])
            fdot = _front_facing_dot(pose["pos"], C.TARGET_CHEST_HIT)
            extra_notes.append(f"front_dot={fdot:.2f} roll={roll_deg:+.1f}deg")
            if fdot < 0.75:
                failures.append(f"Q{idx:02d} f={f} [{shot}] Impact angle too oblique: front_dot={fdot:.2f} < 0.75")

        elif shot in ("3A_layers_open", "3B_layers_labels"):
            ox, oy, oz = C.STAGE2_ORIGIN
            for li, spec in enumerate(C.LAYER_SPECS):
                lx = C.layer_world_x_at(li, float(f))
                hz = 0.5 * spec["height_z"]
                checks.append((f"L{li+1}_Ctr", (lx, oy, oz), (-0.88, 0.88), (-0.44, 0.88)))
                if li in (0, 5):
                    checks.append((f"L{li+1}_Bot", (lx, oy, oz - hz), (-0.88, 0.88), (-0.44, 0.88)))
                    checks.append((f"L{li+1}_Top", (lx, oy, oz + hz), (-0.88, 0.88), (-0.44, 0.88)))
            bx_poised = C.layer_world_x_at(0, float(f)) - 0.048
            checks.append(("Poised_Nose", (bx_poised, oy, oz), (-0.88, 0.88), (-0.44, 0.88)))
            checks.append(("Poised_Tail", (bx_poised - STAGE2_BULLET_LEN_M, oy, oz), (-0.88, 0.88), (-0.44, 0.88)))

            plaque_boxes: list[tuple[str, float, float, float, float, float]] = []
            for lbl in C.LAYER_LABEL_SPECS:
                lid = lbl["id"]
                ldx, ldz, ptx = float(lbl["plaque_dx"]), float(lbl["plaque_dz"]), float(lbl["pin_target_dx"])
                px, pz, hw = ox + ldx, oz + ldz, _capsule_half_width_m(lbl["text"])
                checks.extend([
                    (f"{lid}_Ctr", (px, oy, pz), (-0.88, 0.88), (-0.44, 0.88)),
                    (f"{lid}_L", (px - hw, oy, pz), (-0.88, 0.88), (-0.44, 0.88)),
                    (f"{lid}_R", (px + hw, oy, pz), (-0.88, 0.88), (-0.44, 0.88)),
                    (f"{lid}_Top", (px, oy, pz + PLAQUE_HALF_HEIGHT_M), (-0.88, 0.88), (-0.44, 0.88)),
                ])
                plaque_boxes.append((lid, ldx, ldz, hw, PLAQUE_HALF_HEIGHT_M, ptx))
            plq_errs, plq_note = _check_beat3_plaque_clearance(idx, f, shot, roll_deg, plaque_boxes)
            failures.extend(plq_errs)
            extra_notes.append(plq_note)

        elif shot in ("4A_tear_l1_l2", "4B_tear_l3"):
            st = C.stage2_bullet_state_at(float(f))
            bx, by, bz = st["x"], st["y"], st["z"]
            checks.append(("Hero_Bullet", (bx - 0.008, by, bz), (-0.50, 0.50), (-0.40, 0.40)))
            occ_n, clr_n = check_stage2_ray_clearance(float(f), pose["pos"], (bx, by, bz))
            occ_m, clr_m = check_stage2_ray_clearance(float(f), pose["pos"], (bx - 0.008, by, bz))
            occ_all = sorted(set(occ_n) | set(occ_m))
            extra_notes.append(f"gap_clr=({clr_n:+.1f},{clr_m:+.1f})mm roll={roll_deg:+.1f}deg")
            if occ_all or min(clr_n, clr_m) <= 0.0:
                failures.append(f"Q{idx:02d} f={f} [{shot}] Curved-panel ray occluded by {occ_all}")

        elif shot == "4C_mushroom_cu":
            st = C.stage2_bullet_state_at(float(f))
            bx, by, bz = st["x"], st["y"], st["z"]
            checks.append(("Hero_Mushroom", (bx - 0.008, by, bz), (-0.35, 0.35), (-0.30, 0.30)))
            margin_mm = (C.layer_world_x_at(3, float(f)) - pose["pos"][0]) * 1000.0
            extra_notes.append(f"front_L4_margin={margin_mm:.1f}mm roll={roll_deg:+.1f}deg")
            if margin_mm < 30.0:
                failures.append(f"Q{idx:02d} f={f} [{shot}] Camera not cleanly in front of L4 (margin={margin_mm:.1f}mm)")

        elif shot in ("5A_net_stretch", "5B_foam_dead_stop"):
            st = C.stage2_bullet_state_at(float(f))
            bx, by, bz = st["x"], st["y"], st["z"]
            x_l5, x_l6 = C.layer_world_x_at(4, float(f)), C.layer_world_x_at(5, float(f))
            checks.extend([
                ("Hero_Mushroom", (bx - 0.008, by, bz), (-0.55, 0.45), (-0.35, 0.35)),
                ("L5_CatchNet", (x_l5, by, bz), (-0.88, 0.40), (-0.40, 0.40)),
                ("L6_TraumaFoam", (x_l6, by, bz), (-0.45, 0.75), (-0.40, 0.40)),
            ])
            occ56, clr56 = check_stage2_ray_clearance(
                float(f), pose["pos"], (bx - 0.008, by, bz), active_layers=(4, 5), include_l5_cone_deform=True
            )
            extra_notes.append(f"front_L5_cone_clr={clr56:+.1f}mm roll={roll_deg:+.1f}deg")
            if occ56 or clr56 <= 0.0:
                failures.append(f"Q{idx:02d} f={f} [{shot}] Front-3/4 ray occluded by layers {occ56} (clr={clr56:+.1f}mm)")

        elif shot.startswith("6"):
            if shot == "6A_vest_crater":
                ref_pt = C.TARGET_CHEST_HIT
                checks.extend([
                    ("Target_Eyes", C.TARGET_EYES_REST, (-0.35, 0.35), (0.20, 0.55)),
                    ("Target_Crown", target_crown_pt, (-0.35, 0.35), (0.40, 0.78)),
                    ("Target_Vest", C.TARGET_CHEST_HIT, (-0.35, 0.35), (-0.32, 0.20)),
                ])
            elif shot == "6B_pluck_swallow":
                ref_pt = C.TARGET_MOUTH_REST
                checks.extend([
                    ("Target_Eyes", C.TARGET_EYES_REST, (-0.35, 0.35), (0.24, 0.46)),
                    ("Target_Mouth", C.TARGET_MOUTH_REST, (-0.35, 0.35), (0.08, 0.30)),
                    ("Target_Crown", target_crown_pt, (-0.35, 0.35), (0.40, 0.72)),
                    ("Target_Vest", C.TARGET_CHEST_HIT, (-0.35, 0.35), (-0.45, 0.10)),
                ])
            elif shot == "6C_belly_blast":
                ref_pt = C.TARGET_CHEST_HIT
                checks.extend([
                    ("Target_Belly", target_belly_pt, (-0.40, 0.40), (-0.48, 0.05)),
                    ("Target_Vest", C.TARGET_CHEST_HIT, (-0.35, 0.35), (-0.32, 0.15)),
                    ("Target_Mouth", C.TARGET_MOUTH_REST, (-0.35, 0.35), (0.05, 0.38)),
                    ("Target_Eyes", C.TARGET_EYES_REST, (-0.35, 0.35), (0.18, 0.52)),
                    ("Target_Crown", target_crown_pt, (-0.35, 0.35), (0.40, 0.76)),
                ])
            else:
                ref_pt = C.TARGET_EYES_REST
                checks.extend([
                    ("Target_Eyes", C.TARGET_EYES_REST, (-0.28, 0.28), (0.25, 0.42)),
                    ("Target_Mouth", C.TARGET_MOUTH_REST, (-0.28, 0.28), (0.05, 0.28)),
                    ("Target_Crown", target_crown_pt, (-0.30, 0.30), (0.45, 0.74)),
                    ("Target_Vest", C.TARGET_CHEST_HIT, (-0.35, 0.35), (-0.46, 0.05)),
                ])
            fdot = _front_facing_dot(pose["pos"], ref_pt)
            note = f"front_dot={fdot:.2f} roll={roll_deg:+.1f}deg"
            if shot == "6D_confused_cu":
                note = f"front_dot={fdot:.2f} lens={pose['lens_mm']:.1f}mm f/{pose['fstop']:.1f} roll={roll_deg:+.1f}deg"
            extra_notes.append(note)
            if fdot < 0.85:
                failures.append(f"Q{idx:02d} f={f} [{shot}] Not front-3/4 on Officer: front_dot={fdot:.2f} < 0.85")

        row_parts = []
        for label, pt, (xlo, xhi), (ylo, yhi) in checks:
            nx, ny, zd = project_ndc(pt, pose)
            ok = (xlo <= nx <= xhi) and (ylo <= ny <= yhi) and (zd > 0.05)
            if not ok or not label.endswith(("_L", "_R", "_Top")) or shot not in ("3A_layers_open", "3B_layers_labels"):
                row_parts.append(f"{label}=({nx:+.2f},{ny:+.2f})")
            if not ok:
                failures.append(
                    f"Q{idx:02d} f={f} [{shot}] {label} out of bounds: "
                    f"nx={nx:+.3f} not in [{xlo},{xhi}] or ny={ny:+.3f} not in [{ylo},{yhi}]"
                )
        if shot in ("3A_layers_open", "3B_layers_labels"):
            extra_notes.append("checked_6_layers+poised+4_capsules(|nx|<=0.88)")
        row_parts.extend(extra_notes)
        status = "OK" if not any(f"Q{idx:02d} f={f} " in m for m in failures) else "FAIL"
        print(f"  [{status}] Q{idx:02d} f={f:4d} ({shot:21s}): " + " | ".join(row_parts))

    # Dedicated check for final Beat 6D comedic confused-smile hero close-up at END=1580!
    f_end = 1580
    pose_end = CAM.camera_pose_at(float(f_end))
    end_parts, end_errs = [], []
    for label, pt, (xlo, xhi), (ylo, yhi) in (
        ("Target_Eyes", C.TARGET_EYES_REST, (-0.25, 0.25), (0.25, 0.42)),
        ("Target_Mouth", C.TARGET_MOUTH_REST, (-0.25, 0.25), (0.05, 0.28)),
        ("Target_Crown", target_crown_pt, (-0.30, 0.30), (0.45, 0.74)),
        ("Target_Vest", C.TARGET_CHEST_HIT, (-0.35, 0.35), (-0.46, 0.05)),
    ):
        nx, ny, zd = project_ndc(pt, pose_end)
        end_parts.append(f"{label}=({nx:+.2f},{ny:+.2f})")
        if not ((xlo <= nx <= xhi) and (ylo <= ny <= yhi) and (zd > 0.05)):
            end_errs.append(f"END f={f_end} [6D_confused_cu] {label} out of bounds: ({nx:+.3f},{ny:+.3f})")
    end_roll, end_fdot = float(pose_end.get("roll_deg", 0.0)), _front_facing_dot(pose_end["pos"], C.TARGET_EYES_REST)
    if abs(end_roll) > 1e-4:
        end_errs.append(f"END f={f_end} [6D_confused_cu] Expected 0.0 deg roll, got {end_roll:+.2f}deg")
    if not (48.0 <= pose_end["lens_mm"] <= 52.5):
        end_errs.append(f"END f={f_end} [6D_confused_cu] lens={pose_end['lens_mm']:.1f}mm outside [48,52.5]")
    if end_fdot < 0.85:
        end_errs.append(f"END f={f_end} [6D_confused_cu] front_dot={end_fdot:.2f} < 0.85")
    failures.extend(end_errs)
    end_parts.append(f"front_dot={end_fdot:.2f} lens={pose_end['lens_mm']:.1f}mm f/{pose_end['fstop']:.1f} roll={end_roll:+.1f}deg")
    print(f"  [{'OK' if not end_errs else 'FAIL'}] END f={f_end:4d} ({'6D_confused_cu':21s}): " + " | ".join(end_parts))

    if failures:
        print(f"\nFAILED ({len(failures)} issues):")
        for m in failures:
            print("  -", m)
        return False
    print(f"\nALL {n_total}/{n_total} V7 QA KEY FRAMES + FINAL HERO CLOSE-UP (f={f_end}) PASSED 100%!")
    return True


run_qa = verify_all_frames

if __name__ == "__main__":
    raise SystemExit(0 if verify_all_frames() else 1)
