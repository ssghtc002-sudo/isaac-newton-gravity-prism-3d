"""
verify_framing.py — Zero-bpy Mathematical 9:16 Projection & Ray-Clearance Verifier
Episode: `how-bulletproof-vest-works` V5 26s Cinema Master (26.0s, 1560 frames @ 60fps)

Verifies all 12 V5 `C.QA_KEY_FRAMES` + `END f=1548` + continuous non-cut camera motion
(including `roll_deg`, Beat 3 2x2 plaque clearance, and Stage 2 curved-panel 3D ray clearance)
in <0.1s using `framing_math.py`.
"""
from __future__ import annotations

import sys
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

import cinema_camera as CAM  # noqa: E402
import vest_contract as C  # noqa: E402
from framing_math import (  # noqa: E402, F401
    ASPECT,
    EXPECTED_HARD_CUTS,
    PLAQUE_HALF_HEIGHT_M,
    STAGE1_BULLET_LEN_M,
    STAGE2_BULLET_LEN_M,
    _check_beat3_plaque_clearance,
    _check_continuity,
    _plaque_half_width_m,
    _ray_y_at_x,
    check_stage2_ray_clearance,
    project_ndc,
)


def verify_all_frames() -> bool:
    """Run full continuity + 12 QA hero keyframe + `END f=1548` framing & 3D ray-clearance checks."""
    failures: list[str] = []
    n_total = len(C.QA_KEY_FRAMES)
    print(
        f"=== 9:16 Framing & Ray-Clearance QA for `{C.EPISODE_SLUG}` V5 "
        f"({n_total} Key Hero Frames, {C.TOTAL_FRAMES}f / {C.DURATION_S:.1f}s) ==="
    )

    cont_errs, cont_summary = _check_continuity()
    failures.extend(cont_errs)
    print(f"  [{'OK' if not cont_errs else 'FAIL'}] {cont_summary}")

    shooter_torso_pt = (C.SHOOTER_POS[0], C.SHOOTER_POS[1], 1.30)
    gun_rear_pt = (-0.51, -0.14, 1.33)
    gun_gripmag_pt = (-0.49, -0.14, 1.22)
    muzzle_flame_tip_pt = (C.GUN_MUZZLE_POS[0] + 0.065, C.GUN_MUZZLE_POS[1], C.GUN_MUZZLE_POS[2])
    flick_origin_pt = (
        C.TARGET_CHEST_HIT[0] - 0.14,
        C.TARGET_CHEST_HIT[1] - 0.15,
        C.TARGET_CHEST_HIT[2] + 0.09,
    )

    for idx, f in enumerate(C.QA_KEY_FRAMES, start=1):
        pose = CAM.camera_pose_at(float(f))
        shot = pose["shot"]
        roll_deg = float(pose.get("roll_deg", 0.0))
        checks: list[tuple[str, tuple[float, float, float], tuple[float, float], tuple[float, float]]] = []
        extra_notes: list[str] = []

        if shot == "1A_gun_aim_fire":
            checks.extend([
                ("P320_Rear", gun_rear_pt, (-0.88, -0.20), (-0.50, 0.55)),
                ("P320_GripMag", gun_gripmag_pt, (-0.88, -0.20), (-0.50, 0.35)),
                ("P320_Center", C.GUN_REST_POS, (-0.88, -0.20), (-0.50, 0.55)),
                ("P320_Muzzle", C.GUN_MUZZLE_POS, (-0.88, -0.10), (-0.50, 0.55)),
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
                ("Target_Vest", C.TARGET_CHEST_HIT, (0.25, 0.80), (-0.25, 0.55)),
                ("Target_Eyes", C.TARGET_EYES_REST, (0.25, 0.80), (0.10, 0.78)),
                ("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], C.TARGET_HEIGHT_M), (0.25, 0.80), (0.25, 0.85)),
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
                ("Target_Eyes", C.TARGET_EYES_REST, (-0.15, 0.72), (0.08, 0.68)),
                ("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], C.TARGET_HEIGHT_M), (-0.45, 0.72), (0.25, 0.86)),
                ("Target_Vest", C.TARGET_CHEST_HIT, (-0.15, 0.78), (-0.40, 0.25)),
            ])
            extra_notes.append(f"f/{pose['fstop']:.1f} fd={pose['focus_dist']:.2f}m roll={roll_deg:+.1f}deg")
            if pose["fstop"] < 5.0:
                failures.append(f"Q{idx:02d} f={f} [{shot}] fstop={pose['fstop']:.1f} too shallow (need >= 5.0)")

        elif shot == "2B_vest_impact":
            bx, by, bz, _ = C.stage1_bullet_world_at(float(f))
            checks.append(("Impact_Bullet", (bx, by, bz), (-0.45, 0.45), (-0.35, 0.35)))
            checks.append(("Target_Vest", C.TARGET_CHEST_HIT, (-0.45, 0.45), (-0.35, 0.35)))
            extra_notes.append(f"roll={roll_deg:+.1f}deg")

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
                px, pz, hw = ox + ldx, oz + ldz, _plaque_half_width_m(lbl["text"])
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
                failures.append(
                    f"Q{idx:02d} f={f} [{shot}] Curved-panel ray occluded by layers {occ_all} (clr=({clr_n:+.1f},{clr_m:+.1f})mm)"
                )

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

        elif shot == "6B_hero_pluck":
            checks.extend([
                ("Target_Eyes", C.TARGET_EYES_REST, (-0.45, 0.45), (0.20, 0.60)),
                ("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], C.TARGET_HEIGHT_M), (-0.45, 0.50), (0.30, 0.85)),
                ("Chest_Grab", C.TARGET_CHEST_HIT, (-0.45, 0.45), (-0.38, 0.25)),
            ])
            extra_notes.append(f"roll={roll_deg:+.1f}deg")

        elif shot == "6C_hero_flick":
            checks.extend([
                ("Target_Eyes", C.TARGET_EYES_REST, (-0.15, 0.72), (0.15, 0.60)),
                ("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], C.TARGET_HEIGHT_M), (-0.15, 0.75), (0.25, 0.85)),
                ("Target_Vest", C.TARGET_CHEST_HIT, (-0.20, 0.72), (-0.38, 0.25)),
                ("Flick_Hand", flick_origin_pt, (-0.45, 0.65), (-0.35, 0.35)),
            ])
            if f >= C.EV["slug_flick"]:
                dx, dy, dz, *_ = C.heroic_slug_throw_offset_at(float(f))
                slug_pt = (flick_origin_pt[0] + dx, flick_origin_pt[1] + dy, flick_origin_pt[2] + dz)
                checks.append(("Flick_Slug", slug_pt, (-0.86, 0.45), (-0.40, 0.40)))
            extra_notes.append(f"roll={roll_deg:+.1f}deg")

        else:
            checks.extend([
                ("Target_Eyes", C.TARGET_EYES_REST, (-0.45, 0.45), (0.20, 0.60)),
                ("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], C.TARGET_HEIGHT_M), (-0.45, 0.50), (0.30, 0.85)),
                ("Target_Vest", C.TARGET_CHEST_HIT, (-0.45, 0.45), (-0.40, 0.25)),
            ])
            extra_notes.append(f"roll={roll_deg:+.1f}deg")

        row_parts = []
        for label, pt, (xlo, xhi), (ylo, yhi) in checks:
            nx, ny, zd = project_ndc(pt, pose)
            ok = (xlo <= nx <= xhi) and (ylo <= ny <= yhi) and (zd > 0.05)
            if not ok or not label.endswith(("_L", "_R", "_Top")) or shot != "3B_layers_labels":
                row_parts.append(f"{label}=({nx:+.2f},{ny:+.2f})")
            if not ok:
                failures.append(
                    f"Q{idx:02d} f={f} [{shot}] {label} out of bounds: "
                    f"nx={nx:+.3f} not in [{xlo},{xhi}] or ny={ny:+.3f} not in [{ylo},{yhi}]"
                )
        if shot in ("3A_layers_open", "3B_layers_labels"):
            extra_notes.append("checked_6_layers+poised_bullet+4_labels_L/C/R/Top(|nx|<=0.88)")
        row_parts.extend(extra_notes)
        status = "OK" if not any(f"Q{idx:02d} f={f} " in m for m in failures) else "FAIL"
        print(f"  [{status}] Q{idx:02d} f={f:4d} ({shot:21s}): " + " | ".join(row_parts))

    # Dedicated check for final Beat 6C heroic close-up push-in ending at f=1548!
    f_end = 1548
    pose_end = CAM.camera_pose_at(float(f_end))
    end_checks = [
        ("Target_Eyes", C.TARGET_EYES_REST, (-0.35, 0.35), (0.20, 0.60)),
        ("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], C.TARGET_HEIGHT_M), (-0.35, 0.40), (0.35, 0.85)),
        ("Target_Vest", C.TARGET_CHEST_HIT, (-0.35, 0.35), (-0.42, 0.15)),
    ]
    end_parts: list[str] = []
    end_ok = True
    for label, pt, (xlo, xhi), (ylo, yhi) in end_checks:
        nx, ny, zd = project_ndc(pt, pose_end)
        ok = (xlo <= nx <= xhi) and (ylo <= ny <= yhi) and (zd > 0.05)
        end_parts.append(f"{label}=({nx:+.2f},{ny:+.2f})")
        if not ok:
            end_ok = False
            failures.append(
                f"END f={f_end} [6C_hero_closeup] {label} out of bounds: "
                f"nx={nx:+.3f} not in [{xlo},{xhi}] or ny={ny:+.3f} not in [{ylo},{yhi}]"
            )
    end_roll = float(pose_end.get("roll_deg", 0.0))
    if abs(end_roll) > 1e-4:
        end_ok = False
        failures.append(f"END f={f_end} [6C_hero_closeup] Expected 0.0 deg heroic composure roll, got {end_roll:+.2f}deg")
    end_parts.append(f"lens={pose_end['lens_mm']:.1f}mm f/{pose_end['fstop']:.1f} roll={end_roll:+.1f}deg")
    print(f"  [{'OK' if end_ok else 'FAIL'}] END f={f_end:4d} ({'6C_hero_closeup':21s}): " + " | ".join(end_parts))

    if failures:
        print(f"\nFAILED ({len(failures)} issues):")
        for m in failures:
            print("  -", m)
        return False
    print(f"\nALL {n_total}/{n_total} QA KEY FRAMES + FINAL HERO CLOSE-UP (f={f_end}) PASSED 100%!")
    return True


run_qa = verify_all_frames

if __name__ == "__main__":
    raise SystemExit(0 if verify_all_frames() else 1)
