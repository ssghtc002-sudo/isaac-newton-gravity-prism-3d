#!/usr/bin/env python3
"""verify_framing_p12.py — Pure-Python V5 (ZERO bpy) S3-12 9:16 Framing, Ray-Clearance, Macro-DoF & Motion Continuity QA (<= 348L)."""
from __future__ import annotations

import math, sys, time
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src"):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p12_contract as C, studio_camera_presets as CP, studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]
SENSOR_H_MM, SENSOR_W_MM = C.SENSOR_H_MM, C.SENSOR_W_MM
PORTRAIT_WINDOWS: tuple[tuple[int, int], ...] = (
    C.BEATS["1B_BED_PANIC_SINGLE"], C.BEATS["1C_PILLOW_EXIT_HEAD"], C.BEATS["3_SEVEN_PILLOW_STACK"],
    C.BEATS["5_BULGE_MACRO"], C.BEATS["6A_STARE_BULGE"], C.BEATS["6C_DUVET_SLEEP"],
)

def _pose(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    p = C.camera_pose_at(float(f))
    return (p["loc"], p["tgt"], float(p["lens_mm"]), float(p["fstop"]), float(p["focus_dist"]), float(p["roll_deg"]))

def _is_portrait(f: int) -> bool:
    return any(a <= f <= b for a, b in PORTRAIT_WINDOWS)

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

def _check_room_and_continuity() -> tuple[list[str], dict[str, float]]:
    issues, cuts, min_dof_cov = [], set(C.HARD_CUT_PRE_FRAMES), 9.99
    for fr in range(1, C.TOTAL_FRAMES + 1):
        loc, tgt, lens, fstop, focus, roll = _pose(float(fr))
        if abs(loc[0]) > C.CAM_X_LIMIT: issues.append(f"f={fr}: |cam_x|={abs(loc[0]):.3f} > {C.CAM_X_LIMIT}")
        if not (C.CAM_Y_MIN <= loc[1] <= C.CAM_Y_MAX): issues.append(f"f={fr}: cam_y={loc[1]:+.3f} outside")
        if not (C.CAM_Z_MIN <= loc[2] <= C.CAM_Z_MAX): issues.append(f"f={fr}: cam_z={loc[2]:+.3f} outside")
        if not (1.4 <= fstop <= 28.0): issues.append(f"f={fr}: unrealistic aperture f/{fstop:.2f}")
        if abs(fstop - C.dof_fstop_at(fr)) > 1e-9 or abs(focus - C.dof_dist_at(fr)) > 1e-9: issues.append(f"f={fr}: dof mismatch")
        if fr % 5 == 0 and focus < 0.90 and not ((13 <= fr <= 78) or (634 <= fr <= 696)):
            a0, a1 = C.hero_aabb_at(float(fr))
            box = QA.check_aabb_8corners(a0, a1, loc, tgt, lens, roll, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)
            dof = QA.audit_macro_dof_sharpness(focus, lens, fstop, _dof_span_for_frame(fr, box["depth_span_m"]), min_coverage_ratio=0.75)
            min_dof_cov = min(min_dof_cov, float(dof["coverage"]))
            if not dof["passed"]: issues.append(f"f={fr}: macro_dof cov={dof['coverage']:.2f} < 0.75 (rec f/{dof['recommended_fstop']:.1f})")
    cont = CP.audit_camera_motion_continuity(
        lambda fr: _pose(float(fr)), total_frames=int(C.TOTAL_FRAMES), fps=int(C.FPS),
        hard_cut_pre_frames=cuts, max_pos_step_m=0.35, max_rot_step_deg=22.0,
        max_lens_step_mm=2.5, max_static_sec=2.2, check_loop_closure=False,
    )
    issues.extend(f"cam_continuity: {h}" for h in cont["hard_issues"][:12])
    issues.extend(f"cam_continuity_warn: {w}" for w in cont["warnings"][:6])
    for name, f0, f1 in C.SUBSHOTS:
        for fr in range(f0, f1 - 12, 24):
            a, b = _pose(fr), _pose(fr + 12)
            if math.dist(a[0], b[0]) < 0.0005 and math.dist(a[1], b[1]) < 0.0005 and abs(b[2] - a[2]) < 0.02:
                issues.append(f"frozen_hold {name} f={fr}..{fr+12}")
    st = dict(cont["stats"]); st["min_dof_cov"] = round(min_dof_cov, 3)
    return issues[:32], st

def _active_sub_windows() -> list[tuple[float, float]]:
    ass = _EP_SRC.parent / "subtitles" / "subtitles.ass"
    if not ass.is_file(): return []
    t = lambda s: sum(float(v) * m for v, m in zip(s.strip().split(":"), (3600.0, 60.0, 1.0)))
    return [(t(ln.split(",", 9)[1]), t(ln.split(",", 9)[2])) for ln in ass.read_text(encoding="utf-8").splitlines() if ln.startswith("Dialogue:")]

def _check_physics_and_v2_p0s() -> tuple[list[str], dict[str, float]]:
    issues, cstats = _check_room_and_continuity()
    # 1. Exact 7-pillow scalars, 71 QA frames, 300ms silence, active SUBTITLE_QA_FRAMES & curves
    if C.N_PILLOWS != 7 or abs(C.Y_STACK_BACK - (C.Y_STACK_FRONT + C.N_PILLOWS * C.PILLOW_THICK)) > 1e-9 or C.Z_STACK_BASE != 0.720 or C.Z_STACK_TOP <= C.Z_LINE + 0.035:
        issues.append("7-pillow stack grounded/height geometry mismatch")
    if C.EV["bgm_resume"] - C.EV["bgm_silence_start"] != 18 or len(C.QA_HERO_FRAMES) != 71 or len(C.SUBTITLE_QA_FRAMES) != 3:
        issues.append(f"silence/QA count mismatch (qa={len(C.QA_HERO_FRAMES)})")
    sub_wins, qa_set = _active_sub_windows(), set(C.QA_HERO_FRAMES)
    for sf in C.SUBTITLE_QA_FRAMES:
        ts = float(sf) / float(C.FPS)
        if sf not in qa_set or (sub_wins and not any(a + 0.02 <= ts <= b - 0.02 for a, b in sub_wins)):
            issues.append(f"T3_subtitle_qa_frame_f{sf}_silent_or_missing")
    if any(C.stack_pillow_progress(i, 480) != 1.0 or abs(C.stack_pillow_pos_at(i, 480)[0]) > 1e-6 for i in range(3)) or C.stack_pillow_progress(3, 476) != 0.0 or any(C.stack_pillow_progress(i, C.EV["stack_lock"]) != 1.0 for i in range(C.N_PILLOWS)):
        issues.append("stack_pillow_progress bounds error")
    if C.pillow7_bulge_at(970) != 0.0 or C.pillow7_bulge_at(C.EV["bullet_stop"]) != 1.0 or C.pillow7_bulge_at(1212) != 1.0:
        issues.append("pillow7_bulge_at curve error")
    if C.blanket_pull_at(C.EV["blanket_pull"]) != 0.0 or C.blanket_pull_at(C.EV["blanket_pull"] + 66) != 1.0:
        issues.append("blanket_pull_at curve error")

    # 2. Bullet horizontal straight path (X==0, Z==Z_LINE), crisp bore exit, monotonicity, exact hits & drag
    if any(abs(C.bullet_pos_at(fr)[0]) > 1e-9 or abs(C.bullet_pos_at(fr)[2] - C.Z_LINE) > 1e-9 for fr in range(1, C.TOTAL_FRAMES + 1)):
        issues.append("bullet_not_strictly_horizontal_on_Z_LINE")
    for lbl, rng, dec in (
        ("shot1", range(2, C.BEATS["1C_PILLOW_EXIT_HEAD"][1] + 1), False),
        ("rewind", range(C.EV["rewind_start"], C.EV["rewind_end"] + 1), True),
        ("shot2", range(C.EV["shot2_fire"], C.EV["bullet_stop"] + 1), False),
    ):
        ys = [C.bullet_pos_at(fr)[1] for fr in rng]
        if not all((ys[i + 1] <= ys[i] + 1e-9) if dec else (ys[i + 1] >= ys[i] - 1e-9) for i in range(len(ys) - 1)):
            issues.append(f"{lbl}_monotonicity_fail")
    for fr, exp_y in (
        (2, C.Y_MUZZLE), (4, C.Y_MUZZLE + 0.060), (6, C.Y_MUZZLE + 0.120),
        (C.EV["pillow1_hit"], C.Y_SINGLE_PILLOW), (C.EV["head_entry"], C.Y_FOREHEAD),
        (C.EV["head_exit"], C.Y_HEAD_EXIT), (C.EV["rewind_end"], C.Y_MUZZLE),
        (C.EV["shot2_fire"], C.Y_MUZZLE), (C.EV["stack_entry"], C.Y_STACK_FRONT), (C.EV["bullet_stop"], C.Y_BULLET_STOP),
    ):
        if abs(C.bullet_pos_at(fr)[1] - exp_y) > 1e-4:
            issues.append(f"bullet_y({fr})={C.bullet_pos_at(fr)[1]:.4f} != {exp_y:.4f}")
    vs = [C.bullet_pos_at(fr + 1)[1] - C.bullet_pos_at(fr)[1] for fr in range(C.EV["stack_entry"], C.EV["bullet_stop"])]
    if not all(vs[i + 1] <= vs[i] + 1e-7 for i in range(len(vs) - 1)):
        issues.append("shot2_drag_not_decelerating")

    # 3. Beat 1C front-3/4 (25-42deg) & Beat 2 uncropped ~32deg front-3/4 f382/f390 head+hands+SinglePillow + f460 Glock
    eyes_lr = ((-0.032, C.HERO_EYES_WORLD[1], C.HERO_EYES_WORLD[2]), (0.032, C.HERO_EYES_WORLD[1], C.HERO_EYES_WORLD[2]))
    single_min = (-C.PILLOW_HALF_X, C.Y_SINGLE_PILLOW - 0.075, 1.080 - C.PILLOW_HALF_Z)
    single_max = (C.PILLOW_HALF_X, C.Y_SINGLE_PILLOW + 0.075, 1.080 + C.PILLOW_HALF_Z)
    for fr in (205, 296, 342, 378):
        loc = _pose(float(fr))[0]
        off90 = 90.0 - math.degrees(math.atan2(abs(loc[0]), C.HERO_EYES_WORLD[1] - loc[1]))
        if not (25.0 <= off90 <= 42.0) or any(_ray_hits_aabb(loc, ep, single_min, single_max) for ep in eyes_lr):
            issues.append(f"1C_front34_or_eye_block_f{fr}: off90={off90:.1f}deg")
    for fr, bmin, bmax, tag in (
        (382, (-C.PILLOW_HALF_X, C.Y_SINGLE_PILLOW - 0.06, 0.92), (C.PILLOW_HALF_X, C.Y_HEAD_EXIT, C.HERO_CROWN_Z), "2_f382_hero_pillow_clip"),
        (390, (-C.PILLOW_HALF_X, C.Y_SINGLE_PILLOW - 0.06, 0.92), (C.PILLOW_HALF_X, C.Y_HEAD_EXIT, C.HERO_CROWN_Z), "2_f390_hero_pillow_clip"),
        (460, (-0.02, C.Y_GUN_REAR, 1.055), (0.02, C.Y_MUZZLE + 0.015, 1.195), "2_f460_glock_clip"),
    ):
        loc, tgt, lens, _, _, roll = _pose(float(fr))
        if fr in (382, 390):
            o90 = 90.0 - math.degrees(math.atan2(abs(loc[0]), C.HERO_EYES_WORLD[1] - loc[1]))
            if not (28.0 <= o90 <= 36.0): issues.append(f"2_f{fr}_off90={o90:.1f}deg")
        if not QA.check_aabb_8corners(bmin, bmax, loc, tgt, lens, roll, max_abs_x=0.84, min_y=-0.50, max_y=0.86, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)["passed"]:
            issues.append(tag)

    # 4. Beat 3 on-mattress grounded 7-pillow glide, <15% ceiling, 25-34deg front-3/4 & Pillow #7 visible at f570
    b3_0, b3_1 = C.BEATS["3_SEVEN_PILLOW_STACK"]
    b3_ceil_pct = 0.0
    for fr in range(b3_0, b3_1 + 1, 2):
        loc, tgt, lens, _, _, roll = _pose(float(fr))
        ang3 = math.degrees(math.atan2(abs(loc[0]), C.HERO_EYES_WORLD[1] - loc[1]))
        c_ys = [QA.project_world_to_ndc((x, 2.40, 2.85), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)[1] for x in (-1.4, 0.0, 0.8)]
        b3_ceil_pct = max(b3_ceil_pct, max(0.0, (1.0 - min(c_ys)) * 50.0))
        if not (25.0 <= ang3 <= 34.0) or b3_ceil_pct >= 15.0:
            issues.append(f"B3_angle_or_ceil_f{fr}: ang={ang3:.1f} ceil={b3_ceil_pct:.1f}%")
            break
        for idx in range(C.N_PILLOWS):
            px, py, pz = C.stack_pillow_pos_at(idx, float(fr))
            if abs(px) + C.PILLOW_HALF_X > 0.74 or abs(pz - C.Z_STACK_CENTER) > 1e-6:
                issues.append(f"B3_pillow_offbed_or_hover_p{idx+1}_f{fr}: x={px:+.2f} z={pz - C.PILLOW_HALF_Z:.3f}")
                break
            pmin = (px - C.PILLOW_HALF_X, py - 0.5 * C.PILLOW_THICK, pz - C.PILLOW_HALF_Z)
            pmax = (px + C.PILLOW_HALF_X, py + 0.5 * C.PILLOW_THICK, pz + C.PILLOW_HALF_Z)
            if math.dist(loc, (px, py, pz)) < 0.80 or any(_ray_hits_aabb(loc, ep, pmin, pmax) for ep in eyes_lr):
                issues.append(f"B3_pillow_cone_block_p{idx+1}_f{fr}")
                break
    loc570 = _pose(570.0)[0]
    p1_6 = [((p[0] - C.PILLOW_HALF_X, p[1] - 0.5 * C.PILLOW_THICK, p[2] - C.PILLOW_HALF_Z), (p[0] + C.PILLOW_HALF_X, p[1] + 0.5 * C.PILLOW_THICK, p[2] + C.PILLOW_HALF_Z)) for p in (C.stack_pillow_pos_at(i, 570.0) for i in range(6))]
    p7x, p7y, p7z = C.stack_pillow_pos_at(6, 570.0)
    p7_vis = sum(1 for fz in (-0.4, 0.2, 0.8) if not any(_ray_hits_aabb(loc570, (p7x + C.PILLOW_HALF_X, p7y, p7z + fz * C.PILLOW_HALF_Z), b0, b1) for b0, b1 in p1_6))
    if p7_vis < 2:
        issues.append(f"B3_pillow7_hidden_f570: vis={p7_vis}/3")

    # 5. V38 Rear-3/4 Bullet-Cam lock on Shot 1 (22..78) & Shot 2 (643..696) + 1.38x/1.00x scale + >=0.35m Pillow #1 gap
    b1a_1, (b4a_0, b4a_1) = C.BEATS["1A_GLOCK_MACRO"][1], C.BEATS["4A_SHOT2_BULLET_CAM"]
    max_lock_drift, bcam_ndc_x, bcam_ang_deg = 0.0, 0.0, 0.0
    for tag_bc, fa, fb in (("1A", 22, b1a_1), ("4A", C.EV["bullet_cam_2"], b4a_1)):
        b0, l0 = C.bullet_pos_at(float(fa)), _pose(float(fa))[0]
        off0 = (l0[0] - b0[0], l0[1] - b0[1], l0[2] - b0[2])
        ang_bc = math.degrees(math.atan2(abs(off0[0]), -off0[1]))
        bcam_ang_deg = ang_bc
        if not (18.0 <= ang_bc <= 32.0): issues.append(f"{tag_bc}_bcam_ang={ang_bc:.1f}deg outside [18,32]")
        for fr in range(fa, fb + 1):
            loc, tgt, lens, _, foc, roll = _pose(float(fr)); bp = C.bullet_pos_at(float(fr))
            max_lock_drift = max(max_lock_drift, *(abs((loc[i] - bp[i]) - off0[i]) for i in range(3)))
            nx, ny, _ = QA.project_world_to_ndc(bp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM); bcam_ndc_x = nx
            if not (-0.36 <= nx <= 0.05) or not (-0.35 <= ny <= 0.45) or abs(foc - math.dist(loc, bp)) > 0.015:
                issues.append(f"{tag_bc}_bcam_f{fr}: ndc=({nx:+.3f},{ny:+.3f}) foc_err={abs(foc-math.dist(loc,bp)):.4f}"); break
    if max_lock_drift > 1e-6: issues.append(f"bcam_drift={max_lock_drift:.2e} > 1e-6")
    if abs(C.bullet_hero_scale_at(42) - 1.38) > 1e-6 or abs(C.bullet_hero_scale_at(664) - 1.38) > 1e-6 or abs(C.bullet_hero_scale_at(796) - 1.0) > 1e-6 or abs(C.bullet_hero_scale_at(1098) - 1.0) > 1e-6:
        issues.append("v38_bullet_hero_scale_mismatch")
    if not (-4.6 <= _pose(421.0)[5] <= -4.4): issues.append(f"rewind_bank_f421={_pose(421.0)[5]:+.2f}deg")
    p1_dist_m = C.Y_STACK_FRONT - _pose(float(b4a_1))[0][1]
    if p1_dist_m < 0.35: issues.append(f"4A_pillow1_crash_f{b4a_1}: dist={p1_dist_m:.3f}m < 0.35m")

    # 6. Beat 4B centered macro X-Ray (lens>=115mm, outer bezel |NDC X|<=0.84) on +X side of Pillows #1..#6
    b4b_0, b4b_1 = C.BEATS["4B_XRAY_SNOWBALL"]
    max_xray_err = 0.0
    p7_hand_min, p7_hand_max = (-0.38, C.Y_PILLOW7_FRONT, C.Z_STACK_BASE), (0.38, C.Y_HEAD_EXIT, C.HERO_CROWN_Z)
    for fr in range(b4b_0, b4b_1 + 1):
        loc, tgt, lens, fstop, _, roll = _pose(float(fr))
        bp = C.bullet_pos_at(float(fr))
        nx, ny, nd = QA.project_world_to_ndc(bp, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        bx_rim, _, _ = QA.project_world_to_ndc((0.029, bp[1] + C.XRAY_LENS_RAD + 0.0076, C.Z_LINE), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        max_xray_err = max(max_xray_err, abs(nx), abs(ny - 0.06))
        if C.XRAY_CAM_SIDE != 1 or loc[0] < C.PILLOW_HALF_X + 0.25 or loc[1] >= C.Y_PILLOW7_FRONT or bp[1] >= C.Y_PILLOW7_FRONT or _ray_hits_aabb(loc, bp, p7_hand_min, p7_hand_max):
            issues.append(f"4B_pillow7_or_hand_block_f{fr}: by={bp[1]:.3f}"); break
        if lens < 115.0 or abs(bx_rim) > 0.84 or not (5.6 <= fstop <= 28.0) or nd < 0.20:
            issues.append(f"4B_optics_f{fr}: {lens:.0f}mm f/{fstop:.1f} rim={abs(bx_rim):.2f}"); break
    if max_xray_err > 0.005: issues.append(f"4B_xray_ndc_err={max_xray_err:.4f} > 0.005")
    # 7. Beats 5, 6A, 6C & 1B front-3/4 angle & eye ray-clearance checks
    stack_min, stack_max = (-C.PILLOW_HALF_X, C.Y_STACK_FRONT, C.Z_STACK_BASE), (C.PILLOW_HALF_X, C.Y_STACK_BACK, C.Z_STACK_TOP)
    b6a_0, b6a_1 = C.BEATS["6A_STARE_BULGE"]; stare_ang_deg = 0.0
    for fr in (b6a_0, (b6a_0 + b6a_1) // 2, b6a_1):
        loc = _pose(float(fr))[0]
        stare_ang_deg = math.degrees(math.atan2(abs(loc[0] - C.HERO_EYES_WORLD[0]), C.HERO_EYES_WORLD[1] - loc[1]))
        if not (28.0 <= stare_ang_deg <= 38.0) or any(_ray_hits_aabb(loc, ep, stack_min, stack_max) for ep in eyes_lr):
            issues.append(f"6A_angle_or_occ_f{fr}={stare_ang_deg:.1f}deg")
    b6c_0, b6c_1 = C.BEATS["6C_DUVET_SLEEP"]
    if C.STACK_DROP_FRAME >= b6c_0 or C.stack_visible_at(b6c_0): issues.append(f"6C_stack_not_dropped_before_{b6c_0}")
    for fr in (b6c_0, (b6c_0 + b6c_1) // 2, b6c_1):
        loc = _pose(float(fr))[0]
        if loc[2] < 1.35 or loc[1] > 0.35 or any(_ray_hits_aabb(loc, ep, stack_min, stack_max) for ep in eyes_lr):
            issues.append(f"6C_camera_not_clear_open_room_f{fr}")
    for fr in (90, 140, 195):
        if any(_ray_hits_aabb(_pose(float(fr))[0], ep, single_min, single_max) for ep in eyes_lr): issues.append(f"1B_eye_occluded_single_f{fr}")
    for fr in (937, 1050, C.EV["bullet_stop"], 1140):
        loc, tgt, lens, _, _, roll = _pose(float(fr))
        off90 = 90.0 - math.degrees(math.atan2(abs(loc[0]), C.HERO_EYES_WORLD[1] - loc[1]))
        b5_box = QA.check_aabb_8corners((-0.085, C.Y_STACK_BACK - 0.010, 1.135), (0.085, C.Y_HEAD_EXIT, C.HERO_CROWN_Z), loc, tgt, lens, roll, max_abs_x=0.84, min_y=-0.50, max_y=0.86, sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)
        _, tag7_y, _ = QA.project_world_to_ndc((0.257, C.pillow_stack_y(6), C.Z_STACK_CENTER + 0.44 * C.PILLOW_HALF_Z - 0.018), loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
        if not (15.0 <= off90 <= 26.0) or not b5_box["passed"] or any(_ray_hits_aabb(loc, ep, stack_min, stack_max) for ep in eyes_lr) or (fr == 1050 and tag7_y < -0.52):
            issues.append(f"5_front34_skull_tag_f{fr}: off90={off90:.1f}deg |X|={b5_box['max_abs_x']:.2f} tagY={tag7_y:+.2f}")
    return issues, {
        **cstats, "max_lock_drift": max_lock_drift, "bcam_ndc_x": bcam_ndc_x, "bcam_ang_deg": bcam_ang_deg, "p1_dist_m": p1_dist_m,
        "max_xray_err": max_xray_err, "stare_ang_deg": stare_ang_deg, "b3_ceil_pct": b3_ceil_pct, "nose_gap_mm": (C.HERO_NOSE_WORLD[1] - C.Y_BULLET_STOP) * 1000.0,
    }

def _dof_span_for_frame(f: int, box_span: float) -> float:
    for bname, sp in (("1A_GLOCK_MACRO", 0.080), ("4A_SHOT2_BULLET_CAM", 0.016), ("4B_XRAY_SNOWBALL", 0.022), ("5_BULGE_MACRO", 0.042), ("6A_STARE_BULGE", 0.095), ("6B_CLOCK_555", 0.080), ("6C_DUVET_SLEEP", 0.045)):
        a, b = C.BEATS[bname]
        if a <= f <= b: return sp
    return min(box_span, 0.140)


def _check_anchors(f: int, proj: Any) -> list[str]:
    fails: list[str] = []

    def _req(pts: tuple[tuple[str, Vec3], ...], mx: float, y0: float, y1: float) -> None:
        for lbl, pt in pts:
            nx, ny, nd = proj(pt)
            if nd < 0.12 or abs(nx) > mx or not (y0 <= ny <= y1):
                fails.append(f"{lbl}({nx:+.2f},{ny:+.2f},d={nd:.2f})")

    b, sc = C.BEATS, C.bullet_hero_scale_at(f)
    if f <= b["1A_GLOCK_MACRO"][1]:
        if f <= 12:
            _req((("brandL", (C.BRAND_POS[0], C.BRAND_POS[1] - C.BRAND_HALF_Y, C.BRAND_POS[2])),
                  ("brandR", (C.BRAND_POS[0], C.BRAND_POS[1] + C.BRAND_HALF_Y, C.BRAND_POS[2])),
                  ("muzzle", (0.0, C.Y_MUZZLE, C.Z_LINE))), 0.82, -0.48, 0.72)
        elif f >= 22:
            bp = C.bullet_pos_at(f)
            _req((("bullet_nose", bp), ("bullet_tail", (0.0, bp[1] - C.BULLET_LEN * sc, C.Z_LINE))), 0.72, -0.35, 0.45)
    elif f <= b["1B_BED_PANIC_SINGLE"][1]:
        _req((("single_pillow", (0.0, C.Y_SINGLE_PILLOW, C.Z_LINE)), ("eyes", C.HERO_EYES_WORLD)), 0.82, -0.46, 0.65)
    elif f <= b["1C_PILLOW_EXIT_HEAD"][1]:
        _req((("face_impact", C.HERO_FACE_IMPACT_WORLD), ("bullet", C.bullet_pos_at(f))), 0.84, -0.46, 0.65)
    elif f <= b["2_REWIND_TRACK"][1]:
        _req((("rewind_bullet", C.bullet_pos_at(f)),), 0.50, -0.35, 0.55)
    elif f <= b["3_SEVEN_PILLOW_STACK"][1]:
        _req((("stack_front", (0.0, C.Y_STACK_FRONT, C.Z_STACK_CENTER)), ("stack_back", (0.0, C.Y_STACK_BACK, C.Z_STACK_CENTER)), ("eyes", C.HERO_EYES_WORLD)), 0.84, -0.48, 0.68)
    elif f <= b["4A_SHOT2_BULLET_CAM"][1]:
        bp = C.bullet_pos_at(f)
        if f <= 633: _req((("muzzle", (0.0, C.Y_MUZZLE, C.Z_LINE)), ("bullet", bp)), 0.86, -0.46, 0.68)
        elif f >= 643: _req((("bullet_nose", bp), ("bullet_tail", (0.0, bp[1] - C.BULLET_LEN * sc, C.Z_LINE))), 0.72, -0.35, 0.45)
    elif f <= b["4B_XRAY_SNOWBALL"][1]:
        bx, by, bd = proj(C.bullet_pos_at(f))
        if bd < 0.20 or abs(bx) > 0.005 or abs(by - 0.06) > 0.005: fails.append(f"xray_center({bx:+.4f},{by:+.4f})")
    elif f <= b["5_BULGE_MACRO"][1]:
        _req((("bulge", (0.0, C.Y_BULLET_STOP, C.Z_LINE)), ("nose", C.HERO_NOSE_WORLD), ("eyes", C.HERO_EYES_WORLD)), 0.82, -0.46, 0.60)
    elif f <= b["6A_STARE_BULGE"][1]:
        _req((("bulge", (0.0, C.Y_BULLET_STOP, C.Z_LINE)), ("eyes", C.HERO_EYES_WORLD)), 0.82, -0.46, 0.60)
    elif f <= b["6B_CLOCK_555"][1]:
        _req((("clockL", (C.CLOCK_POS[0] - 0.08, C.CLOCK_POS[1], C.CLOCK_POS[2] + 0.045)),
              ("clockR", (C.CLOCK_POS[0] + 0.08, C.CLOCK_POS[1], C.CLOCK_POS[2] + 0.045)),
              ("lamp", (C.LAMP_POS[0], C.LAMP_POS[1], C.LAMP_POS[2] + 0.22))), 0.84, -0.48, 0.72)
    else:
        _req((("eyes", C.HERO_EYES_WORLD), ("chin_duvet", (0.0, 1.155, 1.135))), 0.78, -0.48, 0.58)
    return fails

def _eval_frame(tag: str, f: int) -> dict[str, Any]:
    loc, tgt, lens, fstop, focus, roll = _pose(float(f))
    proj = lambda pt: QA.project_world_to_ndc(pt, loc, tgt, lens, roll, SENSOR_H_MM, SENSOR_W_MM)
    a0, a1 = C.hero_aabb_at(float(f))
    cx, cy, td = proj(tuple(0.5 * (a0[i] + a1[i]) for i in range(3)))
    box = QA.check_aabb_8corners(a0, a1, loc, tgt, lens, roll, max_abs_x=0.86, min_y=-0.50,
                                 max_y=(0.86 if _is_portrait(f) else 0.72), min_depth=0.12,
                                 sensor_h_mm=SENSOR_H_MM, sensor_w_mm=SENSOR_W_MM)
    fails: list[str] = []
    if td < 0.12: fails.append(f"hero_depth={td:.3f}<0.12")
    if not box["passed"]: fails.extend(box["violations"])
    if not (-0.24 <= cy <= 0.60): fails.append(f"ctrY={cy:+.3f} outside [-0.24,+0.60]")
    eyes_y, crown_y = None, None
    if _is_portrait(f):
        ex, eyes_y, ed = proj(C.HERO_EYES_WORLD)
        _, crown_y, cd = proj(C.HERO_CROWN_WORLD)
        if ed < 0.12 or abs(ex) > 0.82 or not (-0.15 <= eyes_y <= 0.58):
            fails.append(f"eyes({ex:+.2f},{eyes_y:+.2f}) outside Y[-0.15,+0.58]")
        if cd < 0.12 or crown_y > 0.86:
            fails.append(f"crown_y={crown_y:+.2f} > 0.86")
    dof_cov, is_bcam = 9.99, ((13 <= f <= 78) or (634 <= f <= 696))
    if focus < 0.90 and not is_bcam:
        dof = QA.audit_macro_dof_sharpness(focus, lens, fstop, _dof_span_for_frame(f, box["depth_span_m"]), min_coverage_ratio=0.75)
        dof_cov = dof["coverage"]
        if not dof["passed"]: fails.append(f"macro_dof cov={dof_cov:.2f} (rec f/{dof['recommended_fstop']:.1f})")
    fails.extend(_check_anchors(f, proj))
    return {"tag": tag, "frame": f, "ctr": (cx, cy), "eyes_y": eyes_y, "crown_y": crown_y, "aabb_x": box["max_abs_x"],
            "aabb_y": (box["min_y"], box["max_y"]), "lens": lens, "fstop": fstop, "dof_cov": dof_cov, "passed": not fails, "failures": fails}

def main() -> int:
    t0 = time.perf_counter()
    samples = [(f"{n}:{k}", fr) for n, f0, f1 in C.SUBSHOTS for k, fr in (("start", int(f0)), ("mid", (int(f0) + int(f1)) // 2), ("end", int(f1)))]
    samples.extend((f"SHOT1_BCAM_f{f}", f) for f in (24, 42, 62))
    samples.extend((f"QA_HERO_f{f}", int(f)) for f in C.QA_HERO_FRAMES)
    results = [_eval_frame(tag, f) for tag, f in samples]
    phys_issues, m = _check_physics_and_v2_p0s()
    elapsed_ms, failed, bar = (time.perf_counter() - t0) * 1000.0, [r for r in results if not r["passed"]], "=" * 120
    print(f"{bar}\nS3-12 V5 PILLOWS FRAMING, RAY-CLEARANCE, MACRO-DOF & CONTINUITY QA — {C.SLUG} | {len(results)} checks\n{bar}")
    for r in results:
        y0, y1 = r["aabb_y"]
        ey = f" eye={r['eyes_y']:+.2f}" if r["eyes_y"] is not None else "         "
        cr = f" cr={r['crown_y']:+.2f}" if r["crown_y"] is not None else "        "
        dc = f" dof={r['dof_cov']:.2f}" if r["dof_cov"] < 9.0 else "         "
        print(f"{'PASS' if r['passed'] else 'FAIL':4s} | {r['tag']:26s} | f={r['frame']:4d} | CTR({r['ctr'][0]:+.2f},{r['ctr'][1]:+.2f}) | |X|<={r['aabb_x']:.2f} Y[{y0:+.2f},{y1:+.2f}]{ey}{cr}{dc} | {r['lens']:4.1f}mm/f{r['fstop']:4.1f}")
    print(bar)
    c_str = f"dpos={m['max_pos_step_m']:.3f}m drot={m['max_rot_step_deg']:.1f}deg dlens={m['max_lens_step_mm']:.2f}mm stat={m['longest_static_sec']:.2f}s min_dof={m['min_dof_cov']:.2f}"
    if failed or phys_issues:
        for r in failed: print(f"  [FAIL] {r['tag']} (f={r['frame']}): {'; '.join(r['failures'])}")
        for pi in phys_issues: print(f"  [FAIL] physics/continuity: {pi}")
        print(f"FAILED ({len(failed)} frame + {len(phys_issues)} continuity/p0) | {c_str} | {elapsed_ms:.1f} ms.")
        return 1
    print(f"PASSED: 100% ({len(results)}/{len(results)}) | {c_str} | nose_gap={m['nose_gap_mm']:.1f}mm | bcam={m['bcam_ang_deg']:.1f}deg x={m['bcam_ndc_x']:+.3f} p1_d={m['p1_dist_m']:.2f}m | xray_err={m['max_xray_err']:.4f} | {elapsed_ms:.1f} ms.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
