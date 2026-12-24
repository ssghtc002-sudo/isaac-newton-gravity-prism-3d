#!/usr/bin/env python3
"""verify_framing_v21.py — Pure-Python (ZERO bpy) S3-11 V21 9:16 NDC, Wall Clearance & Macro DoF QA (<= 350 lines)."""
from __future__ import annotations
import math, sys, time
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src"):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_framing_qa as QA, v21_tp_contract as C  # noqa: E402

SENSOR_H_MM, SENSOR_W_MM = C.SENSOR_H_MM, C.SENSOR_W_MM
Vec3 = tuple[float, float, float]

def _pose(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    p = C.camera_pose_at(float(f))
    return (p["loc"], p["tgt"], float(p["lens_mm"]), float(p["fstop"]), float(p["focus_dist"]), float(p["roll_deg"]))

def _ray_hits_aabb(p0: Vec3, p1: Vec3, bmin: Vec3, bmax: Vec3) -> bool:
    tmin, tmax = 0.0, 1.0
    for i in range(3):
        d = p1[i] - p0[i]
        if abs(d) < 1e-12:
            if p0[i] < bmin[i] or p0[i] > bmax[i]: return False
        else:
            t1, t2 = (bmin[i] - p0[i]) / d, (bmax[i] - p0[i]) / d
            if t1 > t2: t1, t2 = t2, t1
            tmin, tmax = max(tmin, t1), min(tmax, t2)
            if tmin > tmax: return False
    return True

def _ray_hits_solid_door_wall(p0: Vec3, p1: Vec3) -> bool:
    dx = p1[0] - p0[0]
    if abs(dx) < 1e-9: return False
    t = (C.BATH_DOOR_WALL_X - p0[0]) / dx
    return (0.0 < t < 1.0) and not (C.DOOR_OPEN_Y0 <= p0[1] + t * (p1[1] - p0[1]) <= C.DOOR_OPEN_Y1)

def _xray_fov_mm(f: float) -> tuple[float, float, float, float]:
    loc, tgt, lens, _, _, _ = _pose(f); dist = math.dist(loc, tgt)
    vw, vh = 2.0 * dist * (SENSOR_W_MM * 0.5) / lens, 2.0 * dist * (SENSOR_H_MM * 0.5) / lens
    return (dist * 1000.0, vw * 1000.0, vh * 1000.0, C.XRAY_CIRCLE_RAD / (0.5 * vw))

def _check_walls_and_cuts() -> list[str]:
    issues, cuts, prev_loc = [], set(C.HARD_CUT_PRE_FRAMES), None
    for fr in range(1, C.TOTAL_FRAMES + 1):
        loc, tgt, _, _, _, _ = _pose(float(fr))
        if loc[1] >= 0.0: issues.append(f"f={fr}: 180deg axis cam_y={loc[1]:+.3f}>=0")
        if loc[1] < C.BATH_CAM_WALL_Y + 0.10 or loc[1] > C.BATH_SIDE_WALL_Y - 0.10: issues.append(f"f={fr}: cam_y={loc[1]:+.3f} clips Y walls")
        if loc[2] < C.BATH_FLOOR_Z + 0.10 or loc[2] > C.BATH_CEIL_Z - 0.10: issues.append(f"f={fr}: cam_z={loc[2]:+.3f} clips floor/ceil")
        if loc[0] > C.BATH_BACK_WALL_X - 0.02: issues.append(f"f={fr}: cam_x={loc[0]:+.3f} clips back wall")
        if loc[0] < -2.150: issues.append(f"f={fr}: cam_x={loc[0]:+.3f} clips hallway back wall")
        if C.BATH_DOOR_WALL_X - 0.020 < loc[0] < C.BATH_DOOR_WALL_X + 0.020: issues.append(f"f={fr}: cam_x={loc[0]:+.3f} inside door buffer")
        if _ray_hits_solid_door_wall(loc, tgt): issues.append(f"f={fr}: ray cam->tgt clips solid door wall")
        if tgt[0] >= C.BATH_BACK_WALL_X or tgt[1] >= C.BATH_SIDE_WALL_Y: issues.append(f"f={fr}: tgt outside interior room")
        if prev_loc is not None and (fr - 1) not in cuts:
            if (prev_loc[0] - C.BATH_DOOR_WALL_X) * (loc[0] - C.BATH_DOOR_WALL_X) < 0.0:
                issues.append(f"f={fr}: crossed door wall without HARD_CUT_PRE_FRAMES at {fr-1}")
            elif math.dist(prev_loc, loc) > 0.25:
                issues.append(f"f={fr}: unflagged cam jump {math.dist(prev_loc, loc):.3f}m at {fr-1}")
        prev_loc = loc
    return issues[:20]

def _ray_hits_roll_cyl(p0: Vec3, p1: Vec3, xc: float, z0: float, z1: float, rad: float, back_half_only: bool = False) -> bool:
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    a, b, c = dx * dx + dy * dy, 2.0 * ((p0[0] - xc) * dx + p0[1] * dy), (p0[0] - xc) ** 2 + p0[1] ** 2 - rad * rad
    disc = b * b - 4.0 * a * c
    if a < 1e-12 or disc < 0.0: return False
    sq = math.sqrt(disc); t0, t1 = max(0.0, (-b - sq) / (2.0 * a)), min(1.0, (-b + sq) / (2.0 * a))
    if t0 > t1: return False
    for t in (t0, 0.5 * (t0 + t1), t1):
        z, y = p0[2] + t * dz, p0[1] + t * dy
        if z0 <= z <= z1 and (not back_half_only or y >= 0.0): return True
    return False

def _check_physics_and_continuity() -> tuple[list[str], dict[str, float]]:
    issues, total_f = _check_walls_and_cuts(), int(C.TOTAL_FRAMES)
    # 1. Forehead static & dynamic dome+kick clearances, gun doorway gap/vis, slide recoil & bulk box clearance
    static_gap = C.CHAR_FOREHEAD_SKIN_X - C.STACK_X1
    if abs(static_gap - 0.0106) > 1e-6: issues.append(f"static_gap={static_gap*1000:.2f}mm != 10.60mm")
    if C.BATH_DOOR_WALL_X - C.X_MUZZLE < 0.109: issues.append(f"gun_door_gap={(C.BATH_DOOR_WALL_X-C.X_MUZZLE)*1000:.1f}mm < 110mm")
    if any(a <= 600 <= b for a, b in C.GUN_VIS_WINDOWS): issues.append("gun_vis_pokes_f600")
    if C.gun_slide_recoil(3.0) > -0.0374 or C.gun_slide_recoil(611.0) > -0.0374: issues.append("gun_slide_recoil_too_slow")
    if C.BULK_BOX_POS[0] + 0.5 * C.BULK_BOX_SIZE[0] > -0.100 or C.BULK_BOX_POS[1] - 0.5 * C.BULK_BOX_SIZE[1] < 0.290 or C.BULK_BOX_POS[1] + 0.5 * C.BULK_BOX_SIZE[1] > 0.560:
        issues.append("bulk_box_boot_or_wall_clearance_err")
    if C.SUBTITLE_SPEC.get("margin_v") != 388: issues.append(f"subtitle_margin_v={C.SUBTITLE_SPEC.get('margin_v')}!=388")
    if not (0.78 <= C.box_lid_open(455.0) <= 0.90): issues.append(f"box_lid_f455={C.box_lid_open(455.0):.2f}")
    min_fh_gap, min_fh_f, min_eye_gap = 999.0, 1, 999.0
    for fr in range(1, total_f + 1):
        rear_x = C.STACK_X1 + C.dome_bulge_m(fr) + C.stack_kick_x(fr)
        fh_gap = C.CHAR_FOREHEAD_SKIN_X - rear_x
        if fh_gap < min_fh_gap: min_fh_gap, min_fh_f = fh_gap, fr
        min_eye_gap = min(min_eye_gap, C.CHAR_EYES_WORLD[0] - rear_x)
    if min_fh_gap < 0.0020: issues.append(f"dyn_fh_gap={min_fh_gap*1000:.2f}mm < 2.0mm @f={min_fh_f}")
    if min_eye_gap < 0.015 or C.NOSE_BELOW_STACK_M < 0.040: issues.append("eye/nose gap err")

    # 2. Bullet monotonicity, EV/QA3 anchors, 0.35x damped spin, mushroom ramp, dome bulge & f>=1105 visibility cutoff
    for lbl, rng, dec in (("shot1", range(1, 261), False), ("rewind", range(336, 436), True), ("shot2", range(610, 1043), False)):
        xs = [C.bullet_x(fr) for fr in rng]
        if not all((xs[i + 1] <= xs[i] + 1e-9) if dec else (xs[i + 1] >= xs[i] - 1e-9) for i in range(len(xs) - 1)):
            issues.append(f"{lbl}_bullet_x_monotonicity_fail")
    for fr, exp in (
        (2, C.X_MUZZLE), (156, -0.2780), (168, C.SINGLE_ROLL_X), (172, -0.1320), (200, 0.1750), (220, C.CHAR_FOREHEAD_WORLD[0]),
        (224, 0.3280), (252, C.CHAR_SKULL_EXIT_WORLD[0]), (260, 0.5920), (345, 0.5740), (366, 0.2860), (394, -0.2850),
        (425, -1.3900), (430, C.X_MUZZLE), (435, C.BULLET_SPAWN_X), (610, C.X_MUZZLE), (633, -1.1120), (876, C.STACK_X0),
        (1005, 0.2800), (1008, 0.2846), (1042, C.BULLET_PEAK_X), (1062, C.STACK_STOP_X),
    ):
        if abs(C.bullet_x(float(fr)) - exp) > 1e-4: issues.append(f"bullet_x({fr})={C.bullet_x(float(fr)):.4f}!={exp:.4f}")
    if C.bullet_y(255.0) != 0.0 or abs(C.bullet_y(285.0) - 0.082) > 1e-6 or abs(C.bullet_y(315.0) - 0.082) > 1e-6 or C.bullet_y(344.0) != 0.0 or C.bullet_y(345.0) != 0.0:
        issues.append("bullet_y_deflection_err")
    if abs(C.bullet_tilt_rad(285.0)[1] - math.radians(48.0)) > 1e-6 or abs(C.bullet_tilt_rad(315.0)[1] - math.radians(48.0)) > 1e-6 or C.bullet_tilt_rad(345.0) != (0.0, 0.0):
        issues.append("bullet_ballistic_yaw_err")
    for fa, fb in ((29, 30), (632, 633)):
        r_act = (C.bullet_spin_rad(fb) - C.bullet_spin_rad(fa)) / ((C.bullet_x(fb) - C.bullet_x(fa)) / 0.16 * 2.0 * math.pi)
        if abs(r_act - 0.35) > 1e-4: issues.append(f"bullet_spin_damp_f{fb}={r_act:.3f}!=0.35")
    if C.bullet_visible(1) or not C.bullet_visible(3) or C.bullet_visible(530) or not C.bullet_visible(611) or not C.bullet_visible(1104) or any(C.bullet_visible(fr) for fr in range(1105, total_f + 1)):
        issues.append("bullet_visible_window_err")
    for fr, ms in ((876, 1.44), (942, 1.46), (975, 1.47), (1005, 1.48), (1062, 1.48)):
        if abs(C.bullet_mushroom_scale(fr)[1] - ms) > 1e-4: issues.append(f"mushroom_f{fr}={C.bullet_mushroom_scale(fr)[1]:.3f}!={ms}")
    if C.dome_bulge_m(1004.0) != 0.0 or abs(C.dome_bulge_m(1008.0) - 0.0018) > 0.0002 or abs(C.dome_bulge_m(1042.0) - C.DOME_BULGE_MAX_M) > 1e-6:
        issues.append(f"dome_bulge_err f1008={C.dome_bulge_m(1008.0)*1000:.2f}mm")

    # 3. Eye-pop, single roll arc, zero-collision vertical drop-in stack SSOT, active hole seal, cutaway, BGM & QA count
    if C.eye_pop_factor(82) != 0.0 or abs(C.eye_pop_factor(92) - 1.0) > 1e-6 or C.eye_pop_factor(102) != 0.0 or C.eye_pop_factor(99.75) < 0.08:
        issues.append("eye_pop_curve_err")
    if math.dist(C.single_roll_pos(1), C.HOLDER_POS) > 1e-6 or math.dist(C.single_roll_pos(156), (C.SINGLE_ROLL_X, 0.0, 0.0)) > 1e-6 or C.single_roll_pos(128)[2] <= 0.0 or math.dist(C.single_roll_pos(440), C.HOLDER_POS) > 1e-6:
        issues.append("single_roll_arc_err")
    if C.stack_roll_progress(0, 471) != 0.0 or not all(0.02 < C.stack_roll_progress(i, f) < 0.995 for i, f in ((0, 485), (4, 515), (8, 530), (12, 570))) or C.stack_roll_progress(15, 574) != 1.0:
        issues.append("stack_roll_progress_err")
    if not (0.005 <= C.stack_roll_pos(0, 485)[2] <= 0.045 and -0.45 <= C.stack_roll_pos(4, 515)[2] <= -0.12 and C.stack_roll_pos(8, 530)[2] - C.ROLL_HALF_H > C.BULK_BOX_TOP_Z + 0.04 and 0.02 <= C.stack_roll_pos(12, 570)[2] <= 0.09):
        issues.append("pack_dynamic_height_separation_err")
    if any(math.dist(C.stack_roll_pos(i, 574.0), (C.roll_center_x(i), 0.0, 0.0)) > 1e-6 for i in range(C.STACK_N)) or any(C.active_pack_hand_targets(f)[2] != p for f, p in ((485, 0), (488, 0), (515, 1), (530, 2), (570, 3), (585, -1))):
        issues.append("pack_slide_or_hand_target_err")
    for idx in range(C.STACK_N):
        max_z = -9.0
        for fr in range(470, 585):
            rx, ry, rz = C.stack_roll_pos(idx, float(fr))
            max_z = max(max_z, rz)
            if 0.0 < C.stack_roll_progress(idx, float(fr)) < 1.0 and abs(ry) < 0.089 and -0.0665 < (rz + C.ROLL_HALF_H) and (rz - C.ROLL_HALF_H) < -0.0415:
                issues.append(f"roll_{idx}_tray_clip_f{fr} y={ry:.3f} z={rz:.3f}"); break
        if not (0.088 <= max_z <= 0.112): issues.append(f"roll_{idx}_arc_max_z={max_z:.3f}")
    for fr in range(470, 575):
        pts = [C.stack_roll_pos(i, float(fr)) for i in range(C.STACK_N)]
        if any(a // 4 != b // 4 and fr > C.pack_t0(a) and fr > C.pack_t0(b) and math.hypot(pts[a][0] - pts[b][0], pts[a][1] - pts[b][1]) < C.ROLL_DIAM - 0.002 and abs(pts[a][2] - pts[b][2]) < 2.0 * C.ROLL_HALF_H - 0.002 for a in range(C.STACK_N) for b in range(a + 1, C.STACK_N)):
            issues.append(f"roll_pack_collision_f{fr}"); break
    if C.hole_open_weight(219) != 0.0 or C.hole_open_weight(256) != 1.0 or not (0.45 <= C.hole_open_weight(366) <= 0.55) or C.hole_open_weight(376) != 0.0:
        issues.append(f"hole_open_weight_err f366={C.hole_open_weight(366):.3f}")
    if C.hl_2ply_strength(696) < 0.99 or C.hl_1ply_strength(812) < 0.99 or C.cutaway_open_weight(942) < 0.99 or C.cutaway_open_weight(1062) < 0.99:
        issues.append("highlight_or_cutaway_err")
    if C.EV["bgm_resume"] - C.EV["bgm_silence_start"] != 18 or len(C.QA_HERO_FRAMES) != 48:
        issues.append("bgm_or_qa_count_err")

    # 4. Exact d(cam - bullet)/df == 0 lock on Shot 1/2 Bullet-Cam + smooth progressive push-in on Cutaway + zero gun occlusion
    gun_min, gun_max = (C.GUN_X0, -0.018, -0.132), (C.GUN_X1, 0.018, 0.026)
    for f0, f1 in ((15, 47), (619, 645)):
        p0 = _pose(f0)[0]; off0 = (p0[0] - C.bullet_x(f0), p0[1], p0[2])
        for fr in range(f0, f1 + 1):
            loc = _pose(fr)[0]
            if max(abs((loc[0] - C.bullet_x(fr)) - off0[0]), abs(loc[1] - off0[1]), abs(loc[2] - off0[2])) > 1e-6:
                issues.append(f"bullet_lock_drift_f{fr}"); break
            if _ray_hits_aabb(loc, (C.bullet_x(fr), 0.0, 0.0), gun_min, gun_max):
                issues.append(f"bullet_cam_gun_occ_f{fr}"); break
    for fr in range(877, 1005):
        la, lb = _pose(fr - 1)[0], _pose(fr)[0]
        if max(abs((lb[0] - C.bullet_x(fr)) - (la[0] - C.bullet_x(fr - 1))), abs(lb[1] - la[1]), abs(lb[2] - la[2])) > 0.0005:
            issues.append(f"cutaway_push_step_f{fr}"); break

    # 5. QA8 checks: Shot-1 door-clear (f30), sharp yawed rear freeze (285/315), elevated 7b + locked f600, inside-door 8a & jamb-clear 8b
    l30, t30, ln30, _, _, _ = _pose(30); bx30 = C.bullet_x(30.0)
    jn30 = QA.project_world_to_ndc((-1.270, 0.400, 0.0), l30, t30, ln30, 0.0, SENSOR_H_MM, SENSOR_W_MM)[0]
    dn30 = QA.project_world_to_ndc((-0.7934, 0.580, 0.0), l30, t30, ln30, 0.0, SENSOR_H_MM, SENSOR_W_MM)[0]
    tn30 = QA.project_world_to_ndc((bx30 - C.BULLET_LEN, 0.0, 0.0), l30, t30, ln30, 0.0, SENSOR_H_MM, SENSOR_W_MM)[0]
    x_wall_n30 = l30[0] + (0.580 - l30[1]) / (0.0 - l30[1]) * (bx30 - l30[0])
    if l30[0] <= bx30 + 0.015 or jn30 > -1.10 or (tn30 - dn30) < 0.12 or (x_wall_n30 - (-0.7934)) < 0.11:
        issues.append(f"shot1_f30_door_clear_err locx={l30[0]:.3f} dn={dn30:+.2f} tn={tn30:+.2f} xw={x_wall_n30:.3f}")
    for fr in (285, 315):
        loc, _, ln_f, fs_f, fd_f, _ = _pose(fr); bx_f, by_f = C.bullet_x(fr), C.bullet_y(fr)
        y_ray = loc[1] + (-loc[1]) * (loc[0] - bx_f) / max(1e-6, loc[0] - C.CHAR_SKULL_EXIT_WORLD[0])
        nm_f, fm_f, _ = QA.compute_dof_slab_m(fd_f, ln_f, fs_f)
        db_f, dh_f = math.dist(loc, (bx_f - 0.013, by_f, 0.0)), math.dist(loc, C.CHAR_SKULL_EXIT_WORLD)
        if not (0.880 <= loc[0] <= 0.898 and -0.075 <= loc[1] <= -0.055 and fs_f >= 21.5 and by_f >= 0.078 and abs(by_f - y_ray) >= 0.070 and nm_f <= db_f <= fm_f and nm_f <= dh_f <= fm_f):
            issues.append(f"skull_rear_f{fr} loc={loc} by={by_f:.3f} DoF=[{nm_f:.3f},{fm_f:.3f}] db={db_f:.3f} dh={dh_f:.3f}")
    for fr, drop_z in ((530, 0.0), (598, 0.0), (611, 0.0), (1008, 0.0), (1062, 0.0), (1155, C.STACK_PAYOFF_DROP_Z), (1360, C.STACK_PAYOFF_DROP_Z)):
        loc, _, ln_f, _, _, _ = _pose(fr); cut_mode = (876 <= fr <= 1104)
        eye_pts = ((0.460, -0.124, -0.015), (0.443, -0.069, -0.001)) if fr == 611 else tuple((C.CHAR_EYES_WORLD[0], dy, C.CHAR_EYES_WORLD[2]) for dy in (0.0, -0.032, 0.032))
        if any(_ray_hits_roll_cyl(loc, ep, C.roll_center_x(i), -C.ROLL_HALF_H + drop_z, C.ROLL_HALF_H + drop_z, C.ROLL_RAD, cut_mode) for ep in eye_pts for i in range(C.STACK_N)):
            issues.append(f"eye_occluded_by_stack_f{fr}")
        if fr == 611:
            y_elb = loc[1] + (-0.300 - loc[1]) * (-1.350 - loc[0]) / (0.410 - loc[0])
            if loc[1] < -0.360 or loc[2] < 0.240 or ln_f < 25.5 or y_elb <= -0.390 or any(_ray_hits_roll_cyl(loc, (C.CHAR_FOREHEAD_WORLD[0], 0.0, 0.045), C.roll_center_x(i), -C.ROLL_HALF_H, C.ROLL_HALF_H, C.ROLL_RAD) for i in range(C.STACK_N)):
                issues.append(f"shot2_f611_doorway_or_stack_err loc={loc} y_elb={y_elb:+.3f}")
    l530, t530, ln530, _, _, _ = _pose(530); l600, t600, ln600, _, _, _ = _pose(600)
    dl_ny = min(QA.project_world_to_ndc((cx, -0.392, 1.343), *_pose(fr)[:3], 0.0, SENSOR_H_MM, SENSOR_W_MM)[1] for fr in (485, 515, 530, 570, 600) for cx in (0.14, -0.72))
    if _pose(366)[0][0] > -0.15 or abs(_pose(366)[4] - math.dist(_pose(366)[0], C.CHAR_FOREHEAD_WORLD)) > 0.001 or _pose(455)[0][0] > -0.75 or l530[2] < 0.55 or math.dist(l600, (-0.411739, -2.489783, 0.214348)) > 0.002 or dl_ny < 1.05:
        issues.append(f"b6a_b7a_b7b_elev_or_dl_err z530={l530[2]:+.3f} l600={l600} dl_ny={dl_ny:+.2f}")
    l633, t633, ln633, fs633, fd633, _ = _pose(633)
    j633 = QA.project_world_to_ndc((-1.270, 0.400, 0.0), l633, t633, ln633, 0.0, SENSOR_H_MM, SENSOR_W_MM)[0]
    if fs633 < 13.5 or j633 >= -1.10 or abs(fd633 - math.dist(l633, (C.bullet_x(633.0) + 0.016, -0.018, 0.0))) > 0.002:
        issues.append(f"b8b_f633_jamb_or_focus_err f/{fs633:.1f} jamb={j633:+.2f} fd={fd633:.4f}")
    for fr, e_exp in ((1275, (0.3249, 0.0231, -0.0428)), (1305, (0.3528, -0.0673, -0.0304)), (1415, (0.3415, -0.0701, -0.0382))):
        l14, _, _, _, fd14, _ = _pose(fr)
        if abs(fd14 - math.dist(l14, e_exp)) > 0.0012: issues.append(f"b14_eye_focus_err_f{fr} err={abs(fd14 - math.dist(l14, e_exp))*1000:.1f}mm")

    # 6. X-Ray Macro FOV & zero frozen holds
    x_dist, x_vw, x_vh, x_circ = _xray_fov_mm(812.0)
    d650 = _xray_fov_mm(650.0)[0]
    for fr in (696, 812):
        loc, tgt, lens, fstop, _, roll = _pose(fr)
        dm, _, _, c_ndc = _xray_fov_mm(fr)
        if not (74.0 <= lens <= 85.0) or not (120.0 <= dm <= 145.0) or fstop < 14.0 or c_ndc > 0.86 or dm >= d650:
            issues.append(f"xray_macro_f{fr} lens={lens:.1f} d={dm:.1f}mm circ={c_ndc:.3f}")
        px, py, pd = QA.project_world_to_ndc(C.XRAY_MACRO_CENTER, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if pd < 0.10 or abs(px) > 0.12 or abs(py) > 0.12: issues.append(f"xray_center_drift_f{fr}")
    for name, f0, f1 in C.SUBSHOTS:
        if name in ("5b_skull_exit_freeze", "9a_xray_2ply_air", "9b_xray_1ply_pulp"): continue
        for fr in range(int(f0), int(f1) - 12, 24):
            a, b = _pose(fr), _pose(fr + 12)
            if math.dist(a[0], b[0]) < 0.0008 and math.dist(a[1], b[1]) < 0.0005 and abs(b[2] - a[2]) < 0.04:
                issues.append(f"frozen_hold {name} f={fr}..{fr+12}")

    return issues, {
        "static_gap_mm": static_gap * 1000.0, "dyn_fh_gap_mm": min_fh_gap * 1000.0, "dyn_fh_f": float(min_fh_f),
        "dyn_eye_gap_mm": min_eye_gap * 1000.0, "xray_dist_mm": x_dist, "xray_vw_mm": x_vw, "xray_vh_mm": x_vh, "xray_circ": x_circ,
    }

def _dof_span_for_frame(f: int, box_span: float) -> float:
    for a, b, sp in ((646, 875, 0.0020), (15, 47, 0.0112), (619, 645, 0.0085), (876, 1004, 0.018), (420, 437, 0.048), (1, 14, 0.085), (603, 618, 0.085), (1005, 1104, 0.032), (1205, 1265, 0.032), (156, 198, 0.088), (1266, C.TOTAL_FRAMES, 0.024)):
        if a <= f <= b: return sp
    return min(box_span, 0.140)

def _check_hero_anchors(f: int, proj: Any) -> list[str]:
    fails: list[str] = []
    def _req(pts: tuple[tuple[str, Vec3], ...], mx: float, y0: float, y1: float) -> None:
        for lbl, pt in pts:
            nx, ny, nd = proj(pt)
            if nd < 0.12 or abs(nx) > mx or not (y0 <= ny <= y1):
                fails.append(f"{lbl}_f{f} ({nx:+.2f},{ny:+.2f})")
    hx_b, hy_b = 0.5 * C.BULK_BOX_SIZE[0], 0.5 * C.BULK_BOX_SIZE[1]
    if f in (3, 611):
        _req((("brandL", (C.BRAND_POS[0] - C.BRAND_PLATE_HALF_X, C.BRAND_POS[1], C.BRAND_POS[2])), ("brandR", (C.BRAND_POS[0] + C.BRAND_PLATE_HALF_X, C.BRAND_POS[1], C.BRAND_POS[2])), ("muzzle", (C.X_MUZZLE, 0.0, 0.0))), 0.82, -0.50, 0.70)
        if f == 611: _req((("eyesL", (C.CHAR_EYES_WORLD[0], -0.032, C.CHAR_EYES_WORLD[2])), ("eyesC", C.CHAR_EYES_WORLD)), 0.84, -0.50, 0.70)
    elif f == 425:
        _req((("b425", (C.bullet_x(425.0), 0.0, 0.0)), ("muzzle", (C.X_MUZZLE, 0.0, 0.0))), 0.82, -0.50, 0.70)
        by425 = max(proj((C.BULK_BOX_POS[0] + sx, C.BULK_BOX_POS[1] + sy, C.BULK_BOX_TOP_Z))[1] for sx in (-hx_b, hx_b) for sy in (-hy_b, hy_b))
        if by425 > -1.08: fails.append(f"box_peek_f425 ny={by425:+.3f}")
        sgt_nx, mir_r_nx = proj((C.X_MUZZLE - 0.015, 0.0, 0.026))[0], proj((-0.140, 0.562, 0.135))[0]
        if sgt_nx - mir_r_nx < 0.10: fails.append(f"mirror_tangent_f425 sgt={sgt_nx:+.2f} mirR={mir_r_nx:+.2f}")
    elif f == 30: _req((("nose", (C.bullet_x(f), 0.0, 0.0)), ("tail", (C.bullet_x(f) - C.BULLET_LEN, 0.0, 0.0))), 0.65, -0.30, 0.45)
    elif f == 633:
        _req((("nose", (C.bullet_x(f), 0.0, 0.0)), ("tail", (C.bullet_x(f) - C.BULLET_LEN, 0.0, 0.0))), 0.72, -0.30, 0.45)
        _req((("roll0_edge", (C.STACK_X0, 0.0, 0.0)), ("badge1", (C.roll_center_x(0), -0.04655, -0.0528))), 0.85, -0.49, 0.45)
    elif f == 60: _req((("eyes", C.CHAR_EYES_WORLD), ("holder", C.HOLDER_POS), ("box", (C.BULK_BOX_POS[0], C.BULK_BOX_POS[1], C.BULK_BOX_TOP_Z)), ("stencilL", (C.BULK_BOX_POS[0] - 0.17, C.BULK_BOX_POS[1] - hy_b, -1.06))), 0.84, -0.48, 0.70)
    elif f in (92, 1155, 1360): _req((("eyes", C.CHAR_EYES_WORLD),), 0.60, -0.28, 0.55)
    elif f == 128: _req((("roll_arc", C.single_roll_pos(128.0)), ("eyes", C.CHAR_EYES_WORLD)), 0.82, -0.46, 0.68)
    elif f == 150: _req((("stencilL", (C.BULK_BOX_POS[0] - 0.17, C.BULK_BOX_POS[1] - hy_b, -1.06)),), 0.85, -0.50, 0.70)
    elif f == 172: _req((("roll", (C.SINGLE_ROLL_X, 0.0, 0.0)), ("bullet", (C.bullet_x(172.0), 0.0, 0.0))), 0.72, -0.46, 0.60)
    elif f == 200:
        bx_nx, bx_ny, bx_nd = proj((C.bullet_x(200.0), 0.0, 0.0))
        if bx_nd < 0.12 or not (-0.75 <= bx_nx <= -0.35) or not (-0.30 <= bx_ny <= 0.45): fails.append(f"b200_approach ({bx_nx:+.2f},{bx_ny:+.2f})")
    elif f in (224, 256, 366): _req((("forehead", C.CHAR_FOREHEAD_WORLD), ("bullet", (C.bullet_x(f), C.bullet_y(f), 0.0))), 0.80, -0.36, 0.60)
    elif f == 345:
        _req((("bullet345", (C.bullet_x(345.0), C.bullet_y(345.0), 0.0)), ("exit", C.CHAR_SKULL_EXIT_WORLD)), 0.82, -0.36, 0.50)
        sx, _, sd = proj((C.SINGLE_ROLL_X + C.ROLL_RAD, 0.0, 0.0))
        if sd > 0.0 and sx > -1.00: fails.append(f"single_roll_peek_f345 nx={sx:+.2f}")
    elif f == 394: _req((("b394_tail", (C.bullet_x(394.0) - C.BULLET_LEN, 0.0, 0.0)), ("roll", (C.SINGLE_ROLL_X, 0.0, 0.0)), ("rib_max", (-0.095, 0.0, 0.0))), 0.82, -0.36, 0.45)
    elif f == 530: _req((("stack0", (C.STACK_X0, 0.0, 0.0)), ("eyes", C.CHAR_EYES_WORLD), ("box", (C.BULK_BOX_POS[0], C.BULK_BOX_POS[1], C.BULK_BOX_TOP_Z))), 0.84, -0.48, 0.68)
    elif f in (696, 812):
        nx, _, nd = proj(C.CHAR_EYES_WORLD)
        if nd > 0.0 and abs(nx) < 1.50: fails.append(f"macro_face_peek_f{f}")
    elif f == 975: _req((("eyes975", C.CHAR_EYES_WORLD),), 0.85, -0.45, 0.55)
    elif f in (1008, 1062): _req((("bullet", (C.bullet_x(f), 0.0, 0.0)), ("dome", (C.STACK_X1 + C.dome_bulge_m(f), 0.0, 0.0)), ("eyeL", (C.CHAR_EYES_WORLD[0], -0.032, C.CHAR_EYES_WORLD[2])), ("eyeR", (C.CHAR_EYES_WORLD[0], 0.032, C.CHAR_EYES_WORLD[2]))), 0.84, -0.48, 0.68)
    elif f == 1120:
        bx1120 = max(proj((C.BULK_BOX_POS[0] + hx_b, C.BULK_BOX_POS[1] + sy, C.BULK_BOX_TOP_Z))[0] for sy in (-hy_b, hy_b))
        if bx1120 > -1.00: fails.append(f"bulk_box_sliver_f1120 nx={bx1120:+.3f}")
    elif f == 1244:
        _req((("empty_tube", C.HOLDER_POS),), 0.30, -0.30, 0.30)
        _, fy, fd = proj((0.04, 0.35, C.BULK_BOX_TOP_Z))
        if fd > 0.0 and fy > -1.05: fails.append(f"bulk_flap_visible_f1244 ny={fy:+.2f}")
    elif f in (1360, 1415, 1440):
        _req((("earL", (C.CHAR_HEAD_CENTER[0], -0.095, -0.025)), ("earR", (C.CHAR_HEAD_CENTER[0], 0.095, -0.025)), ("rear", (0.514, 0.0, 0.0)), ("crown", (C.CHAR_HEAD_CENTER[0], 0.0, C.CHAR_CROWN_Z))), 0.84, -0.50, 0.84)
    return fails


def _eval_frame(tag: str, f: int) -> dict[str, Any]:
    loc, tgt, lens, fstop, focus, roll = _pose(float(f))
    proj = lambda pt: QA.project_world_to_ndc(pt, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
    a0, a1 = C.hero_aabb_at(float(f))
    cx, cy, td = proj(tuple(0.5 * (a0[i] + a1[i]) for i in range(3)))
    is_macro, is_whip, is_deadpan = (646 <= f <= 875), (1205 <= f < 1216), (f >= 1266)
    min_d_req = 0.050 if is_macro else 0.12
    box = QA.check_aabb_8corners(a0, a1, loc, tgt, lens, roll, max_abs_x=0.84, min_y=-0.50, max_y=0.72, min_depth=min_d_req, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)

    fails: list[str] = []
    if td < min_d_req: fails.append(f"hero_depth={td:.3f}<{min_d_req:.3f}")
    if not is_whip:
        if is_deadpan:
            hc = tuple(0.5 * (a0[i] + a1[i]) for i in range(3)); hr = tuple(0.5 * (a1[i] - a0[i]) for i in range(3))
            es = [proj((hc[0] + hr[0] * math.sin(th) * math.cos(ph), hc[1] + hr[1] * math.sin(th) * math.sin(ph), hc[2] + hr[2] * math.cos(th))) for it in range(13) for th in (math.pi * it / 12.0,) for ip in range(24) for ph in (2.0 * math.pi * ip / 24.0,)]
            ex, ey0, ey1 = max(abs(p[0]) for p in es), min(p[1] for p in es), max(p[1] for p in es)
            box["max_abs_x"], box["min_y"], box["max_y"] = ex, ey0, ey1
            if ex > 0.89 or ey0 < -0.50 or ey1 > 0.84: fails.append(f"head_ellipsoid |X|={ex:.3f} Y[{ey0:+.3f},{ey1:+.3f}]")
        elif not box["passed"]:
            fails.extend(box["violations"])
        if not (-0.24 <= cy <= 0.60): fails.append(f"ctrY={cy:+.3f} outside [-0.24,+0.60]")
    dof_cov = 9.99
    if focus < 0.90 and not is_whip:
        span_m = _dof_span_for_frame(f, box["depth_span_m"])
        dof = QA.audit_macro_dof_sharpness(focus, lens, fstop, span_m, min_coverage_ratio=0.75)
        dof_cov = dof["coverage"]
        if not dof["passed"]:
            fails.append(f"macro_dof cov={dof_cov:.2f} ({dof['dof_m']*1000:.1f}/{span_m*1000:.1f}mm -> f/{dof['recommended_fstop']:.1f})")
    char_in = (48 <= f <= 155) or (199 <= f <= 372) or (438 <= f <= 602) or (1105 <= f <= 1204) or (1266 <= f <= C.TOTAL_FRAMES)
    crown_y = None
    if char_in:
        _, crown_y, cd = proj((C.CHAR_HEAD_CENTER[0], 0.0, C.CHAR_CROWN_Z))
        max_cr = 0.84 if f >= 1266 else (0.82 if 106 <= f <= 155 else 0.88)
        if cd < 0.12 or crown_y > max_cr: fails.append(f"crown_ndc_y={crown_y:+.3f}>{max_cr:.2f}")
    fails.extend(_check_hero_anchors(f, proj))
    return {"tag": tag, "frame": f, "ctr": (cx, cy), "crown_y": crown_y, "aabb_x": box["max_abs_x"], "aabb_y": (box["min_y"], box["max_y"]), "lens": lens, "fstop": fstop, "dof_cov": dof_cov, "passed": not fails, "failures": fails}

def main() -> int:
    t0 = time.perf_counter()
    samples: list[tuple[str, int]] = [(f"{n}:{k}", f) for n, f0, f1 in C.SUBSHOTS for k, f in (("start", int(f0)), ("mid", (int(f0) + int(f1)) // 2), ("end", int(f1)))]
    samples.extend([(f"QA_HERO_f{f}", int(f)) for f in C.QA_HERO_FRAMES] + [("SHOT2_BULLET_CAM_f632", 632), ("EMPTY_TUBE_LAND_f1216", 1216)])
    results = [_eval_frame(tag, f) for tag, f in samples]
    cont, m = _check_physics_and_continuity()
    elapsed_ms, failed, bar = (time.perf_counter() - t0) * 1000.0, [r for r in results if not r["passed"]], "=" * 118
    print(f"{bar}\nS3-11 V21 BATHROOM COMEDY MASTER FRAMING, WALL-CLEARANCE & MACRO-DOF QA — {C.EPISODE_SLUG} | {len(results)} checks\n{bar}")
    for r in results:
        y0, y1 = r["aabb_y"]
        cr = f" cr={r['crown_y']:+.2f}" if r["crown_y"] is not None else "        "
        dc = f" dof={r['dof_cov']:.2f}" if r["dof_cov"] < 9.0 else "         "
        print(f"{'PASS' if r['passed'] else 'FAIL':4s} | {r['tag']:28s} | f={r['frame']:4d} | CTR({r['ctr'][0]:+.2f},{r['ctr'][1]:+.2f}) | |X|<={r['aabb_x']:.2f} Y[{y0:+.2f},{y1:+.2f}]{cr}{dc} | {r['lens']:4.1f}mm/f{r['fstop']:4.1f}")
    print(bar)
    if failed or cont:
        for r in failed: print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        for ci in cont: print(f"  [FAIL] physics/walls: {ci}")
        return 1
    print(f"PASSED: 100% ({len(results)}/{len(results)}) | static_gap={m['static_gap_mm']:.1f}mm (dyn_fh={m['dyn_fh_gap_mm']:.2f}mm @f{int(m['dyn_fh_f'])}, dyn_eye={m['dyn_eye_gap_mm']:.1f}mm) | XRAY={m['xray_vw_mm']:.1f}x{m['xray_vh_mm']:.1f}mm @d={m['xray_dist_mm']:.1f}mm (circ={m['xray_circ']:.3f}) | {elapsed_ms:.1f} ms.")
    return 0

if __name__ == "__main__": raise SystemExit(main())
