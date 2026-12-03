"""
verify_framing.py — Zero-bpy Mathematical 9:16 Projection & Ray-Clearance Verifier
Episode: `how-bulletproof-vest-works` V5 30s Cinema Master (30.0s, 1800 frames @ 60fps)

Verifies all 12 V5 `C.QA_KEY_FRAMES` + `END f=1765` + continuous non-cut camera motion (incl. `roll_deg`) in <0.1s:
  - 1A (Q01 f=18, Q02 f=36): True Cinematic 3/4 Over-The-Gun Downrange Tactical Action Angle + Dutch roll (`f/5.6` dual-plane focus)
      framing BOTH foreground gloved P320 (`nx in [-0.88, +0.10], ny >= -0.50`) + gunfire VFX AND downrange SWAT Officer
      (`nx in [+0.20, +0.75], Target_Crown ny <= 0.85, Target_Vest ny >= -0.25`); `Shooter_Torso` strictly behind camera (`depth < 0.0`)!
  - 1B+2A (Q03 f=130, Q04 f=205): CONTINUOUS Bullet-Tail Chase Cam (NO hard cut at 144) — BOTH spinning copper bullet
      (`nx in [-0.72, +0.28], ny in [-0.35, +0.25]`) AND Officer (`Target_Eyes nx in [-0.15, +0.72], ny in [+0.08, +0.68]`,
      `Target_Crown ny <= 0.86`, `Target_Vest` clear, `fstop >= 5.0`) framed sharp & clear simultaneously!
  - 2B (Q05 f=258): Curved low-angle crash push-in + impact roll jolt on direct bullet slam into Officer's POLICE vest (`f=255`)
  - 3B (Q06 f=460): Rich 26->7 deg 3/4 parallax crane orbit (`0.0 deg` level roll) framing ALL 6 vest-shaped armor layers
      + poised copper bullet (nose & tail) + ALL 4 BIG alternating 2x2 welded obsidian labels (`C.LAYER_LABEL_SPECS`,
      `half_w = 0.0725m`, L/C/R/Top edges + ZERO plaque overlap & >=15mm pin clearance) strictly inside `|nx| <= 0.88, ny in [-0.44, +0.88]`!
  - 4A/4B (Q07 f=670, Q08 f=815): Dynamic macro tracking glide + 100% curved-panel 3D ray clearance across all 6 layers (`gap_clr > 0`)
  - 4C (Q09 f=905): Dramatic 32-deg slow-mo orbital push-in onto copper mushroom flower strictly in front of Layer 4
  - 5B (Q10 f=1120): Sweeping front-3/4 macro arc strictly in front of stretched L5 Kevlar catch cone + L6 Trauma Foam (`front_L5_cone_clr > 0`)
  - 6B/6C (Q11 f=1455, Q12 f=1585, END f=1765): Tight hero push-in onto exact 0.000mm chest grab (Q11) + sweeping widen-arc
      tracking gloved hand & flicked copper slug across frame (Q12) + punchy 50mm f/3.0 heroic close-up push-in finale (f=1765)!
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
STAGE2_BULLET_LEN_M = 0.0156 * 2.15  # 2.15x heroic Stage 2 9mm FMJ length (~0.0335 m)
EXPECTED_HARD_CUTS: tuple[int, ...] = (54, 238, 294, 582, 854, 954, 1260)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(v):
    L = math.sqrt(_dot(v, v))
    return (v[0] / L, v[1] / L, v[2] / L) if L > 1e-12 else (0.0, 0.0, 1.0)


def _vlen(v):
    return math.sqrt(_dot(v, v))


def project_ndc(pt: tuple[float, float, float], pose: dict) -> tuple[float, float, float]:
    """
    Project 3D point into 9:16 NDC `(nx in [-1,1], ny in [-1,1], depth_m)`,
    mirroring Blender's `direction.to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), radians(roll_deg))`
    1:1 with `0.000 px` drift!
    """
    cam_pos = pose["pos"]
    fwd = _norm(_sub(pose["target"], cam_pos))
    right0 = _norm(_cross(fwd, (0.0, 0.0, 1.0)))
    up0 = _cross(right0, fwd)

    roll_rad = math.radians(float(pose.get("roll_deg", 0.0)))
    if roll_rad != 0.0:
        cr = math.cos(roll_rad)
        sr = math.sin(roll_rad)
        right = (
            cr * right0[0] + sr * up0[0],
            cr * right0[1] + sr * up0[1],
            cr * right0[2] + sr * up0[2],
        )
        up = (
            -sr * right0[0] + cr * up0[0],
            -sr * right0[1] + cr * up0[1],
            -sr * right0[2] + cr * up0[2],
        )
    else:
        right = right0
        up = up0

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
    """
    Conservative half-width for the locked alternating 2x2 Beat 3 3D callout plaques
    (matches `hero_gun_and_layers.py`: `max_text_w = 0.125` + `0.020` backing pill -> `plaque_w <= 0.145m`, `half_w = 0.0725m`).
    """
    measured_w = min(0.125, len(text) * 0.0155 * 0.62)
    return max(0.0725, 0.5 * (measured_w + 0.020))


PLAQUE_HALF_HEIGHT_M: float = 0.014  # matches `plaque_h >= 0.028m` in hero_gun_and_layers.py


def _check_continuity() -> tuple[list[str], str]:
    """Verify exact V5 hard cuts and smooth continuity across all non-cut adjacent frames (1..1800)."""
    errs: list[str] = []
    if tuple(CAM.HARD_CUT_PRE_FRAMES) != EXPECTED_HARD_CUTS:
        errs.append(
            f"HARD_CUT_PRE_FRAMES mismatch: got {CAM.HARD_CUT_PRE_FRAMES}, expected {EXPECTED_HARD_CUTS}"
        )
    cut_set = set(CAM.HARD_CUT_PRE_FRAMES)
    max_dp = (0.0, 0)
    max_dt = (0.0, 0)
    max_dr = (0.0, 0)
    prev = CAM.camera_pose_at(1.0)
    for f in range(2, C.TOTAL_FRAMES + 1):
        cur = CAM.camera_pose_at(float(f))
        if (f - 1) not in cut_set:
            dp = _vlen(_sub(cur["pos"], prev["pos"]))
            dt = _vlen(_sub(cur["target"], prev["target"]))
            dr = abs(float(cur.get("roll_deg", 0.0)) - float(prev.get("roll_deg", 0.0)))
            if dp > max_dp[0]:
                max_dp = (dp, f)
            if dt > max_dt[0]:
                max_dt = (dt, f)
            if dr > max_dr[0]:
                max_dr = (dr, f)
            if dp > 0.050 or dt > 0.080 or dr > 1.50:
                errs.append(
                    f"Unexpected non-cut camera jump at f={f-1}->{f}: "
                    f"d_pos={dp*1000:.1f}mm, d_tgt={dt*1000:.1f}mm, d_roll={dr:.2f}deg"
                )
        prev = cur
    summary = (
        f"Continuity OK: {len(cut_set)} hard cuts {CAM.HARD_CUT_PRE_FRAMES}, "
        f"max non-cut step d_pos={max_dp[0]*1000:.1f}mm @f={max_dp[1]}, "
        f"d_tgt={max_dt[0]*1000:.1f}mm @f={max_dt[1]}, "
        f"d_roll={max_dr[0]:.2f}deg @f={max_dr[1]}"
    )
    return errs, summary


def run_qa() -> bool:
    failures: list[str] = []
    n_total = len(C.QA_KEY_FRAMES)
    print(f"=== 9:16 Framing & Ray-Clearance QA for `{C.EPISODE_SLUG}` V5 ({n_total} Key Hero Frames, {C.TOTAL_FRAMES}f / {C.DURATION_S:.1f}s) ===")

    cont_errs, cont_summary = _check_continuity()
    failures.extend(cont_errs)
    print(f"  [{'OK' if not cont_errs else 'FAIL'}] {cont_summary}")

    shooter_torso_pt = (C.SHOOTER_POS[0], C.SHOOTER_POS[1], 1.30)
    gun_rear_pt = (-0.51, -0.14, 1.33)
    gun_gripmag_pt = (-0.49, -0.14, 1.22)
    muzzle_flame_tip_pt = (C.GUN_MUZZLE_POS[0] + 0.065, C.GUN_MUZZLE_POS[1], C.GUN_MUZZLE_POS[2])
    # Conservative Beat 6C flick-hand release anchor (matches hero_gun_and_layers.py fallback origin)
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
            # Foreground gloved P320 cleanly in left half (-0.88..-0.20), 100% unobstructed by forearm!
            checks.append(("P320_Rear", gun_rear_pt, (-0.88, -0.20), (-0.50, 0.55)))
            checks.append(("P320_GripMag", gun_gripmag_pt, (-0.88, -0.20), (-0.50, 0.35)))
            checks.append(("P320_Center", C.GUN_REST_POS, (-0.88, -0.20), (-0.50, 0.55)))
            checks.append(("P320_Muzzle", C.GUN_MUZZLE_POS, (-0.88, -0.10), (-0.50, 0.55)))
            if f >= C.EV["gunshot"]:
                bx, by, bz, _ = C.stage1_bullet_world_at(float(f))
                cx, cy, cz, *_ = C.shell_casing_world_at(float(f))
                checks.append(("Muzzle_Flame", muzzle_flame_tip_pt, (-0.88, 0.88), (-0.50, 0.72)))
                checks.append(("Exit_Bullet", (bx, by, bz), (-0.88, 0.88), (-0.50, 0.72)))
                checks.append(("Brass_Shell", (cx, cy, cz), (-0.88, 0.88), (-0.50, 0.72)))

            # Downrange SWAT Officer SIMULTANEOUSLY visible in right half (+0.25..+0.80), zero gun overlap!
            checks.append(("Target_Vest", C.TARGET_CHEST_HIT, (0.25, 0.80), (-0.25, 0.55)))
            checks.append(("Target_Eyes", C.TARGET_EYES_REST, (0.25, 0.80), (0.10, 0.78)))
            checks.append(("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], C.TARGET_HEIGHT_M), (0.25, 0.80), (0.25, 0.85)))

            # Shooter_Torso must stay far off-screen left (nx < -2.0 or depth < 0.0) & forearm must NOT block Gun_Rear!
            st_nx, _, st_depth = project_ndc(shooter_torso_pt, pose)
            sl_nx, _, _ = project_ndc((-0.55, -0.16, 1.29), pose)
            gr_nx, _, _ = project_ndc(gun_rear_pt, pose)
            extra_notes.append(
                f"f/{pose['fstop']:.1f} fd={pose['focus_dist']:.2f}m roll={roll_deg:+.1f}deg Sleeve_nx={sl_nx:+.2f} Shooter_Torso_nx={st_nx:+.2f}"
            )
            if st_depth > 0.0 and st_nx > -2.0:
                failures.append(
                    f"Q{idx:02d} f={f} [{shot}] Shooter_Torso visible on screen: nx={st_nx:+.2f} (need < -2.0)"
                )
            if sl_nx >= gr_nx - 0.05:
                failures.append(
                    f"Q{idx:02d} f={f} [{shot}] Forearm sleeve ({sl_nx:+.2f}) occludes P320_Rear ({gr_nx:+.2f})"
                )
            if pose["fstop"] < 5.0:
                failures.append(
                    f"Q{idx:02d} f={f} [{shot}] fstop={pose['fstop']:.1f} too shallow for dual P320+Officer sharpness (need >= 5.0)"
                )

        elif shot in ("1B_whip_to_chase", "1B_bullet_chase", "2A_bullet_chase_close"):
            bx, by, bz, _ = C.stage1_bullet_world_at(float(f))
            # Verify BOTH spinning copper bullet (Nose, Mid, Tail) AND Officer (Eyes, Crown, Vest) simultaneously!
            checks.append(("Bullet_Nose", (bx, by, bz), (-0.72, 0.28), (-0.35, 0.25)))
            checks.append(("Bullet_Mid", (bx - 0.5 * STAGE1_BULLET_LEN_M, by, bz), (-0.72, 0.28), (-0.35, 0.25)))
            checks.append(("Bullet_Tail", (bx - STAGE1_BULLET_LEN_M, by, bz), (-0.72, 0.28), (-0.35, 0.25)))
            checks.append(("Target_Eyes", C.TARGET_EYES_REST, (-0.15, 0.72), (0.08, 0.68)))
            checks.append(("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], C.TARGET_HEIGHT_M), (-0.45, 0.72), (0.25, 0.86)))
            checks.append(("Target_Vest", C.TARGET_CHEST_HIT, (-0.15, 0.78), (-0.40, 0.25)))
            extra_notes.append(f"f/{pose['fstop']:.1f} fd={pose['focus_dist']:.2f}m roll={roll_deg:+.1f}deg")
            if pose["fstop"] < 5.0:
                failures.append(
                    f"Q{idx:02d} f={f} [{shot}] fstop={pose['fstop']:.1f} too shallow for dual Bullet+Officer sharpness (need >= 5.0)"
                )

        elif shot == "2B_vest_impact":
            bx, by, bz, _ = C.stage1_bullet_world_at(float(f))
            checks.append(("Impact_Bullet", (bx, by, bz), (-0.45, 0.45), (-0.35, 0.35)))
            checks.append(("Target_Vest", C.TARGET_CHEST_HIT, (-0.45, 0.45), (-0.35, 0.35)))
            extra_notes.append(f"roll={roll_deg:+.1f}deg")

        elif shot in ("3A_layers_open", "3B_layers_labels"):
            ox, oy, oz = C.STAGE2_ORIGIN
            # Verify ALL 6 vest-shaped separated layers (centers + vertical bounds) strictly inside |nx|<=0.88
            for li in range(len(C.LAYER_SPECS)):
                spec = C.LAYER_SPECS[li]
                lx = C.layer_world_x_at(li, float(f))
                hz = 0.5 * spec["height_z"]
                checks.append((f"L{li+1}_Ctr", (lx, oy, oz), (-0.88, 0.88), (-0.44, 0.88)))
                if li in (0, 5):
                    checks.append((f"L{li+1}_Bot", (lx, oy, oz - hz), (-0.88, 0.88), (-0.44, 0.88)))
                    checks.append((f"L{li+1}_Top", (lx, oy, oz + hz), (-0.88, 0.88), (-0.44, 0.88)))

            # Verify poised copper bullet in front of L1 (nose at L1 - 0.048m matching hero_gun_and_layers.py, plus tail)
            bx_poised = C.layer_world_x_at(0, float(f)) - 0.048
            checks.append(("Poised_Nose", (bx_poised, oy, oz), (-0.88, 0.88), (-0.44, 0.88)))
            checks.append(("Poised_Tail", (bx_poised - STAGE2_BULLET_LEN_M, oy, oz), (-0.88, 0.88), (-0.44, 0.88)))

            # Verify ALL 4 BIG alternating 2x2 welded obsidian labels (`half_w = 0.0725m`) strictly inside |nx|<=0.88
            plaque_boxes: list[tuple[str, float, float, float, float, float]] = []
            for lbl in C.LAYER_LABEL_SPECS:
                lid = lbl["id"]
                ldx = float(lbl["plaque_dx"])
                ldz = float(lbl["plaque_dz"])
                ptx = float(lbl["pin_target_dx"])
                px = ox + ldx
                pz = oz + ldz
                hw = _plaque_half_width_m(lbl["text"])
                checks.append((f"{lid}_Ctr", (px, oy, pz), (-0.88, 0.88), (-0.44, 0.88)))
                checks.append((f"{lid}_L", (px - hw, oy, pz), (-0.88, 0.88), (-0.44, 0.88)))
                checks.append((f"{lid}_R", (px + hw, oy, pz), (-0.88, 0.88), (-0.44, 0.88)))
                checks.append((f"{lid}_Top", (px, oy, pz + PLAQUE_HALF_HEIGHT_M), (-0.88, 0.88), (-0.44, 0.88)))
                plaque_boxes.append((lid, ldx, ldz, hw, PLAQUE_HALF_HEIGHT_M, ptx))

            if abs(roll_deg) > 1e-4:
                failures.append(f"Q{idx:02d} f={f} [{shot}] Beat 3 labels require level 0.0 deg roll, got {roll_deg:+.2f}deg")

            # Verify ZERO 3D plaque overlap across all pairs of Beat 3 callout plaques!
            overlap_pairs: list[str] = []
            for i in range(len(plaque_boxes)):
                id1, x1, z1, hw1, hh1, _ = plaque_boxes[i]
                for j in range(i + 1, len(plaque_boxes)):
                    id2, x2, z2, hw2, hh2, _ = plaque_boxes[j]
                    ov_x = (hw1 + hw2) - abs(x1 - x2)
                    ov_z = (hh1 + hh2) - abs(z1 - z2)
                    if ov_x > 0.0 and ov_z > 0.0:
                        overlap_pairs.append(f"{id1}<->{id2}(ov_x={ov_x*1000:.1f}mm,ov_z={ov_z*1000:.1f}mm)")
                        failures.append(
                            f"Q{idx:02d} f={f} [{shot}] Plaque overlap: {id1} (dx={x1:+.3f},hw={hw1:.4f}) "
                            f"collides with {id2} (dx={x2:+.3f},hw={hw2:.4f}) at dz={z1:+.3f}/{z2:+.3f} "
                            f"(overlap_x={ov_x*1000:.1f}mm, overlap_z={ov_z*1000:.1f}mm)"
                        )

            # Verify >= 15.0 mm leader-pin clearance on the Y=0 plane!
            pin_hits: list[str] = []
            min_pin_clr_mm = 999.0
            for i, (id1, px1, pz1, _hw1, hh1, tx1) in enumerate(plaque_boxes):
                pz_bot = pz1 - hh1
                tz = 0.110
                for j, (id2, px2, pz2, hw2, hh2, _tx2) in enumerate(plaque_boxes):
                    if i == j:
                        continue
                    if tz <= pz2 <= pz_bot:
                        t = (pz2 - tz) / max(1e-6, pz_bot - tz)
                        pin_x = tx1 + t * (px1 - tx1)
                        clr_mm = (abs(pin_x - px2) - hw2) * 1000.0
                        min_pin_clr_mm = min(min_pin_clr_mm, clr_mm)
                        if clr_mm < 15.0:
                            pin_hits.append(f"{id1}_pin->{id2}({clr_mm:+.1f}mm)")
                            failures.append(
                                f"Q{idx:02d} f={f} [{shot}] Pin clearance < 15mm: {id1} pin (x={pin_x:+.3f} @ z={pz2:+.3f}) "
                                f"near {id2} [{px2-hw2:+.3f},{px2+hw2:+.3f}] (clr={clr_mm:+.1f}mm)"
                            )
            extra_notes.append(
                f"plaques_overlap=NONE pin_min_clr={min_pin_clr_mm:+.1f}mm roll={roll_deg:+.1f}deg"
                if not overlap_pairs and not pin_hits
                else "OVERLAP=" + ",".join(overlap_pairs + pin_hits)
            )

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
            # L1..L3 hidden during f=855..954; camera must sit strictly in front (-X) of Layer 4
            x_l4 = C.layer_world_x_at(3, float(f))
            margin_mm = (x_l4 - pose["pos"][0]) * 1000.0
            extra_notes.append(f"front_L4_margin={margin_mm:.1f}mm roll={roll_deg:+.1f}deg")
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
            # L1..L4 hidden during f=955..1260; verify camera ray to mushroom stays strictly in front of deformed L5 cone!
            occ56, clr56 = check_stage2_ray_clearance(
                float(f),
                pose["pos"],
                (bx - 0.008, by, bz),
                active_layers=(4, 5),
                include_l5_cone_deform=True,
            )
            extra_notes.append(f"front_L5_cone_clr={clr56:+.1f}mm roll={roll_deg:+.1f}deg")
            if occ56 or clr56 <= 0.0:
                failures.append(
                    f"Q{idx:02d} f={f} [{shot}] Front-3/4 ray occluded by layers {occ56} (clr={clr56:+.1f}mm)"
                )

        elif shot == "6B_hero_pluck":
            # Tight hero close-medium push-in on exact 0.000mm chest grab (Q11 f=1455)!
            checks.append(("Target_Eyes", C.TARGET_EYES_REST, (-0.45, 0.45), (0.20, 0.60)))
            checks.append(("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], C.TARGET_HEIGHT_M), (-0.45, 0.50), (0.30, 0.85)))
            checks.append(("Chest_Grab", C.TARGET_CHEST_HIT, (-0.45, 0.45), (-0.38, 0.25)))
            extra_notes.append(f"roll={roll_deg:+.1f}deg")

        elif shot == "6C_hero_flick":
            # Dramatic widen-and-arc tracking gloved hand & briskly flicked slug across frame (Q12 f=1585)!
            checks.append(("Target_Eyes", C.TARGET_EYES_REST, (-0.15, 0.72), (0.15, 0.60)))
            checks.append(("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], C.TARGET_HEIGHT_M), (-0.15, 0.75), (0.25, 0.85)))
            checks.append(("Target_Vest", C.TARGET_CHEST_HIT, (-0.20, 0.72), (-0.38, 0.25)))
            checks.append(("Flick_Hand", flick_origin_pt, (-0.45, 0.65), (-0.35, 0.35)))
            if f >= C.EV["slug_flick"]:
                dx, dy, dz, *_ = C.heroic_slug_throw_offset_at(float(f))
                slug_pt = (flick_origin_pt[0] + dx, flick_origin_pt[1] + dy, flick_origin_pt[2] + dz)
                checks.append(("Flick_Slug", slug_pt, (-0.86, 0.45), (-0.40, 0.40)))
            extra_notes.append(f"roll={roll_deg:+.1f}deg")

        else:
            # 6A_vest_punch fallback
            checks.append(("Target_Eyes", C.TARGET_EYES_REST, (-0.45, 0.45), (0.20, 0.60)))
            checks.append(("Target_Crown", (C.TARGET_POS[0], C.TARGET_POS[1], C.TARGET_HEIGHT_M), (-0.45, 0.50), (0.30, 0.85)))
            checks.append(("Target_Vest", C.TARGET_CHEST_HIT, (-0.45, 0.45), (-0.40, 0.25)))
            extra_notes.append(f"roll={roll_deg:+.1f}deg")

        row_parts = []
        for label, pt, (xlo, xhi), (ylo, yhi) in checks:
            nx, ny, zd = project_ndc(pt, pose)
            ok = (xlo <= nx <= xhi) and (ylo <= ny <= yhi) and (zd > 0.05)
            # Keep printout compact for dense multi-label Beat 3 while checking EVERY point strictly
            if not ok or not label.endswith(("_L", "_R", "_Top")) or shot != "3B_layers_labels":
                row_parts.append(f"{label}=({nx:+.2f},{ny:+.2f})")
            if not ok:
                failures.append(
                    f"Q{idx:02d} f={f} [{shot}] {label} out of bounds: nx={nx:+.3f} not in [{xlo},{xhi}] or ny={ny:+.3f} not in [{ylo},{yhi}]"
                )
        if shot in ("3A_layers_open", "3B_layers_labels"):
            extra_notes.append("checked_6_layers+poised_bullet+4_labels_L/C/R/Top(|nx|<=0.88)")
        row_parts.extend(extra_notes)
        status = "OK" if not any(f"Q{idx:02d} f={f} " in m for m in failures) else "FAIL"
        print(f"  [{status}] Q{idx:02d} f={f:4d} ({shot:21s}): " + " | ".join(row_parts))

    # Dedicated check for final Beat 6C heroic close-up push-in ending at f=1765!
    f_end = 1765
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
                f"END f={f_end} [6C_hero_closeup] {label} out of bounds: nx={nx:+.3f} not in [{xlo},{xhi}] or ny={ny:+.3f} not in [{ylo},{yhi}]"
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


if __name__ == "__main__":
    raise SystemExit(0 if run_qa() else 1)


