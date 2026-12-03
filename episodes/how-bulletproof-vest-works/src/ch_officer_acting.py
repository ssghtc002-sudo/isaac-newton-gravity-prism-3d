"""
ch_officer_acting.py — `Target_Officer` Rigify Animation Across Beats 1–6
for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

import vest_contract as C
from ch_officer_b6_arm import solve_beat6_right_arm
from ch_rig_pose import (
    _char_basis_in_armature,
    _pose_fk_arm_chain,
    _pose_rigify_fingers,
    _set_rig_bone_arm_euler,
    _set_rig_bone_arm_loc,
)
from ch_rig_utils import (
    _find_bone_name,
    _lerp,
    _lerp3,
    _set_fcurve_constant_at_frames,
    _smoothstep,
)


def _animate_officer_rigify(
    root: bpy.types.Object,
    arm: bpy.types.Object | None,
    world_fwd_xy: tuple[float, float],
    base_pos: tuple[float, float, float],
) -> None:
    """
    Keyframe `Target_Officer` across ALL V5 Cinema Master beats (1800 frames @ 60fps):
      - Beat 1 (`1..144`) & Beat 2A (`145..238`): Officer's head, glasses, and eyes visibly turned
        LEFT toward the P320 gun (`-70°` total yaw: `-16°` chest, `-20°` neck, `-34°` head) in
        `f=1..54`, tracking the incoming round (`55..225`), with a natural symmetric `9.2°` shocked
        open-mouth gasp (zero inward lip pinching, zero asymmetric `lip.T.L` / `lip.B.L`) and natural
        bent-elbow human startle (`0.45 * brace`).
      - Beat 2B (`239..294`): Direct vest chest impact jolt (`EV["vest_chest_hit"] = 255`).
      - Beat 3..5 (`295..1260`): Hidden (`CONSTANT` pre-match at `1260`).
      - Beat 6 (`1261..1800`): Kinetic recoil (`1274`) -> mid-chest grab (`1455`) -> smirk & nod
        (`1515`) -> brisk wrist flick (`1565 -> 1585`) -> composed hero finish (`1620..1800`).
    """
    b2_1 = C.BEATS["beat2_bullet_hit"][1]     # 294
    b5_1 = C.BEATS["beat5_net_stop"][1]       # 1260
    b6_0 = C.BEATS["beat6_hero_throw"][0]     # 1261
    b6_1 = C.TOTAL_FRAMES                     # 1800

    f_hit = C.EV["vest_chest_hit"]            # 255
    f_punch = C.EV["defender_punch"]          # 1274
    f_reach = C.EV["slug_reach_start"]        # 1380
    f_pluck = C.EV["slug_pluck"]              # 1455
    f_inspect = C.EV["slug_inspect_peak"]     # 1510
    f_flick = C.EV["slug_flick"]              # 1565
    f_throw_end = C.EV["slug_throw_end"]      # 1655

    frames_set: set[int] = {
        1, 18, 29, 31, 32, 33, 34, 35, 36, 38, 42, 48, 54, 55, 95, 130, 144, 145, 185, 205, 220, 238, 239,
        f_hit - 1, f_hit, 258, b2_1,
        b5_1, b6_0, f_punch - 1, f_punch, 1300, 1315, 1345, f_reach, 1405, 1442, 1444, 1446, f_pluck,
        1456, 1468, 1475, 1482, 1485, 1498, f_inspect, 1515, 1532, 1545, 1550, 1556,
        f_flick - 1, f_flick, 1575, 1584, 1585, 1600, 1610, 1620, 1635, f_throw_end, 1700, 1740, b6_1,
    }
    frames_set.update(range(1, b2_1 + 1, 6))
    frames_set.update(range(28, 56, 2))
    frames_set.update(range(220, f_hit + 1, 4))
    frames_set.update(range(f_hit - 2, b2_1 + 1, 2))
    frames_set.update(range(b6_0, 1346, 2))
    frames_set.update(range(1346, 1636, 4))
    frames_set.update(range(1440, f_pluck + 12, 2))
    frames_set.update(range(1474, 1488, 2))
    frames_set.update(range(1498, 1552, 3))
    frames_set.update(range(1555, 1621, 2))
    frames_set.update(range(1636, b6_1 + 1, 8))
    frames = sorted(f for f in frames_set if 1 <= f <= b6_1)

    for f in frames:
        eff_f = float(b6_0) if f == b5_1 else float(f)
        off = C.target_body_recoil_at(eff_f)
        root.location = Vector((base_pos[0] + off[0], base_pos[1] + off[1], base_pos[2] + off[2]))
        root.keyframe_insert("location", frame=f)
    _set_fcurve_constant_at_frames(root, {b2_1, b5_1})

    if arm is None:
        return

    basis = _char_basis_in_armature(arm, world_fwd_xy)
    chest_b = _find_bone_name(arm, ("chest", "spine_fk.003", "spine_fk.002", "DEF-spine.003", "spine03"))
    torso_b = _find_bone_name(arm, ("torso", "spine_fk.001", "DEF-spine.001", "spine01"))
    neck_b = _find_bone_name(arm, ("neck", "DEF-spine.004", "spine.004", "neck01"))
    head_b = _find_bone_name(arm, ("head", "DEF-spine.006", "spine.006", "Head"))
    jaw_b = _find_bone_name(arm, ("jaw_master", "jaw", "DEF-jaw"))
    sh_l = _find_bone_name(arm, ("shoulder.L", "clavicle.L"))
    sh_r = _find_bone_name(arm, ("shoulder.R", "clavicle.R"))
    eyes_b = _find_bone_name(arm, ("eyes",))
    lip_l = _find_bone_name(arm, ("lip.L", "lips.L"))
    lip_r = _find_bone_name(arm, ("lip.R", "lips.R"))
    # Strictly use exact center lip bones ONLY (never asymmetric lip.T.L / lip.B.L!)
    lip_t = _find_bone_name(arm, ("lip.T", "lips.T"))
    lip_b = _find_bone_name(arm, ("lip.B", "lips.B"))
    brow_bones = [
        b for b in (
            "brow.T.L", "brow.T.L.001", "brow.T.L.002", "brow.T.L.003",
            "brow.T.R", "brow.T.R.001", "brow.T.R.002", "brow.T.R.003",
            "brow.B.L", "brow.B.L.002", "brow.B.R", "brow.B.R.002",
        )
        if b in arm.pose.bones
    ]
    upper_lid_bones = [
        b for b in (
            "lid.T.L", "lid.T.L.001", "lid.T.L.002", "lid.T.L.003",
            "lid.T.R", "lid.T.R.001", "lid.T.R.002", "lid.T.R.003",
        )
        if b in arm.pose.bones
    ]

    guard_l_ua, guard_l_fa, guard_l_ha = (-0.08, -0.36, -0.93), (0.50, -0.22, -0.83), (0.62, -0.14, -0.77)
    guard_r_ua, guard_r_fa, guard_r_ha = (-0.06, 0.36, -0.93), (0.54, 0.22, -0.81), (0.66, 0.14, -0.74)

    brace_l_ua, brace_l_fa, brace_l_ha = (-0.10, -0.50, -0.86), (0.62, -0.36, -0.70), (0.72, -0.28, -0.63)
    brace_r_ua, brace_r_fa, brace_r_ha = (-0.08, 0.50, -0.86), (0.64, 0.36, -0.68), (0.74, 0.28, -0.61)

    startled_l_ua = _lerp3(guard_l_ua, brace_l_ua, 0.45)
    startled_l_fa = _lerp3(guard_l_fa, brace_l_fa, 0.45)
    startled_l_ha = _lerp3(guard_l_ha, brace_l_ha, 0.45)
    startled_r_ua = _lerp3(guard_r_ua, brace_r_ua, 0.45)
    startled_r_fa = _lerp3(guard_r_fa, brace_r_fa, 0.45)
    startled_r_ha = _lerp3(guard_r_ha, brace_r_ha, 0.45)

    recoil_l_ua, recoil_l_fa, recoil_l_ha = (-0.24, -0.48, -0.84), (0.48, -0.26, -0.84), (0.60, -0.16, -0.78)
    recoil_r_ua, recoil_r_fa, recoil_r_ha = (-0.22, 0.48, -0.85), (0.50, 0.26, -0.83), (0.62, 0.16, -0.77)
    relax_l_ua, relax_l_fa, relax_l_ha = (-0.03, -0.22, -0.97), (0.28, -0.10, -0.95), (0.32, -0.06, -0.95)

    f_shot = float(C.EV["gunshot"])  # 33.0

    for f in frames:
        ef = float(b6_0) if f == b5_1 else float(f)
        t_s = ef / float(C.FPS)

        if ef <= float(f_hit):
            breath = math.sin(t_s * 2.2)
        elif ef <= float(b2_1):
            breath = math.sin((float(f_hit) / float(C.FPS)) * 2.2)
        else:
            breath = math.sin((t_s - float(b6_0) / float(C.FPS)) * 2.4)

        chest_pitch = 2.0 - 1.1 * breath
        chest_yaw = -16.0
        chest_roll = 0.0
        torso_pitch = 1.5
        neck_pitch = -1.5
        neck_yaw = -20.0
        head_pitch = -1.5
        head_yaw = -34.0
        head_roll = 0.0
        jaw_deg = 0.6
        shock = 0.0
        smirk = 0.0
        eye_df, eye_dr, eye_du = 0.0, 0.026, -0.046
        sh_brace = 0.0
        sh_protract = 0.0
        r_sh_elev = 0.0

        l_ua, l_fa, l_ha = guard_l_ua, guard_l_fa, guard_l_ha
        r_ua, r_fa, r_ha = guard_r_ua, guard_r_fa, guard_r_ha
        l_curl, r_curl = 32.0, 34.0
        r_pinch = False
        r_hand_twist = 0.0

        if ef < float(f_hit):
            shock = _smoothstep(f_shot - 1.5, f_shot + 2.5, ef)
            shot_jolt = _smoothstep(f_shot - 1.0, f_shot + 3.0, ef) * (
                1.0 - 0.45 * _smoothstep(f_shot + 8.0, 85.0, ef)
            )
            u_track = _smoothstep(55.0, 225.0, ef)
            brace = max(0.72 * shock, _smoothstep(55.0, float(f_hit - 1), ef))

            # -70° total yaw (-16, -20, -34) in f=1..54 so head, glasses & eyes face LEFT toward P320!
            chest_yaw = _lerp(-16.0, -4.0, u_track)
            neck_yaw = _lerp(-20.0, -5.0, u_track)
            head_yaw = _lerp(-34.0, -10.0, u_track)
            head_roll = 2.8 * shot_jolt

            chest_pitch = 2.0 - 3.5 * shot_jolt + 2.5 * u_track - 1.1 * breath * (1.0 - shock)
            torso_pitch = 1.5 - 1.5 * shot_jolt + 1.8 * u_track
            neck_pitch = -1.5 + 2.5 * shot_jolt - 1.0 * u_track
            head_pitch = -1.5 + 4.8 * shot_jolt - 2.0 * u_track

            jaw_deg = 0.6 + 8.6 * shock  # Natural symmetric 9.2° shocked open mouth!
            eye_df = 0.0
            eye_dr = _lerp(0.026, 0.0, u_track)
            eye_du = -0.046 + 0.008 * shot_jolt

            sh_brace = 6.2 * shock
            sh_protract = 4.0 * shock
            arm_blend = 0.45 * brace  # Keep elbows naturally bent in a realistic human startle!
            l_ua = _lerp3(guard_l_ua, brace_l_ua, arm_blend)
            l_fa = _lerp3(guard_l_fa, brace_l_fa, arm_blend)
            l_ha = _lerp3(guard_l_ha, brace_l_ha, arm_blend)
            r_ua = _lerp3(guard_r_ua, brace_r_ua, arm_blend)
            r_fa = _lerp3(guard_r_fa, brace_r_fa, arm_blend)
            r_ha = _lerp3(guard_r_ha, brace_r_ha, arm_blend)
            l_curl = _lerp(32.0, 8.0, shock) + 18.0 * u_track
            r_curl = _lerp(34.0, 8.0, shock) + 18.0 * u_track

        elif ef <= float(b2_1):
            hit_u = _smoothstep(float(f_hit), float(f_hit + 28), ef)
            head_hit = _smoothstep(float(f_hit + 3), float(f_hit + 34), ef)
            shock = 1.0
            chest_pitch = 4.5 - 12.5 * hit_u
            chest_yaw = -4.0 + 4.5 * hit_u
            chest_roll = 2.0 * hit_u
            torso_pitch = 3.3 - 5.8 * hit_u
            neck_pitch = -2.5 - 3.5 * head_hit
            head_pitch = -3.5 + 7.5 * head_hit
            head_yaw = -10.0 + 4.5 * head_hit
            head_roll = -2.5 * head_hit
            jaw_deg = 0.6 + 8.6 * shock
            eye_df, eye_dr, eye_du = 0.0, 0.0, -0.044
            sh_brace = 6.2 * (1.0 - 0.5 * hit_u)
            sh_protract = 4.0 * (1.0 - 0.5 * hit_u)
            l_ua = _lerp3(startled_l_ua, recoil_l_ua, 0.65 * hit_u)
            l_fa = _lerp3(startled_l_fa, recoil_l_fa, 0.65 * hit_u)
            l_ha = _lerp3(startled_l_ha, recoil_l_ha, 0.65 * hit_u)
            r_ua = _lerp3(startled_r_ua, recoil_r_ua, 0.65 * hit_u)
            r_fa = _lerp3(startled_r_fa, recoil_r_fa, 0.65 * hit_u)
            r_ha = _lerp3(startled_r_ha, recoil_r_ha, 0.65 * hit_u)
            l_curl = _lerp(26.0, 14.0, hit_u)
            r_curl = _lerp(26.0, 14.0, hit_u)

        elif ef >= float(b6_0):
            recoil_env = _smoothstep(float(f_punch - 1), float(f_punch + 13), ef) * (
                1.0 - _smoothstep(float(f_punch + 20), 1345.0, ef)
            )
            head_recoil = _smoothstep(float(f_punch + 2), float(f_punch + 17), ef) * (
                1.0 - _smoothstep(float(f_punch + 24), 1349.0, ef)
            )
            look_chest = _smoothstep(1310.0, 1365.0, ef) * (1.0 - _smoothstep(1470.0, 1502.0, ef))
            smirk = _smoothstep(1472.0, 1502.0, ef)
            hero_nod = _smoothstep(1498.0, 1515.0, ef) * (1.0 - _smoothstep(1515.0, 1545.0, ef))
            flick_body = _smoothstep(float(f_flick - 2), float(f_flick + 18), ef) * (
                1.0 - _smoothstep(float(f_flick + 45), float(f_throw_end + 30), ef)
            )
            finale_settle = _smoothstep(1620.0, 1700.0, ef)

            chest_pitch = -11.5 * recoil_env + 3.4 * look_chest - 0.9 * breath
            chest_yaw = -3.0 + 5.5 * recoil_env - 2.0 * look_chest + 4.5 * smirk + 2.5 * flick_body
            chest_roll = 2.5 * recoil_env - 1.2 * flick_body
            torso_pitch = -3.5 * recoil_env + 1.0 * look_chest

            neck_pitch = 5.5 * head_recoil - 6.5 * look_chest - 1.2 * smirk - 1.2 * hero_nod
            neck_yaw = -2.0 + 3.0 * recoil_env + 5.5 * smirk
            head_pitch = 7.0 * head_recoil - 11.5 * look_chest - 3.2 * smirk - 3.2 * hero_nod
            head_yaw = -5.0 + 4.0 * head_recoil + 2.0 * look_chest + 12.5 * smirk - 2.2 * flick_body
            head_roll = -3.0 * head_recoil + 2.6 * smirk * (1.0 - 0.60 * finale_settle)

            jaw_deg = 9.2 * head_recoil + 0.5 * (1.0 - head_recoil)

            eye_down_in = _smoothstep(1300.0, 1315.0, ef)
            eye_cam = _smoothstep(1475.0, 1485.0, ef)
            eye_du = _lerp(_lerp(-0.042, -0.088, eye_down_in), -0.056, eye_cam)
            eye_dr = -0.004 * eye_cam

            l_settle = _smoothstep(float(f_punch + 50), float(f_reach + 30), ef)
            l_ua = _lerp3(_lerp3(guard_l_ua, relax_l_ua, l_settle), recoil_l_ua, recoil_env)
            l_fa = _lerp3(_lerp3(guard_l_fa, relax_l_fa, l_settle), recoil_l_fa, recoil_env)
            l_ha = _lerp3(_lerp3(guard_l_ha, relax_l_ha, l_settle), recoil_l_ha, recoil_env)
            l_curl = _lerp(32.0, 26.0, l_settle) - 14.0 * recoil_env

            r_ua, r_fa, r_ha, r_curl, r_pinch, r_hand_twist, r_sh_elev = solve_beat6_right_arm(ef, recoil_env)

        _set_rig_bone_arm_euler(arm, torso_b, basis, pitch_deg=torso_pitch, yaw_deg=0.0, roll_deg=0.0, frame=f)
        _set_rig_bone_arm_euler(arm, chest_b, basis, pitch_deg=chest_pitch, yaw_deg=chest_yaw, roll_deg=chest_roll, frame=f)
        _set_rig_bone_arm_euler(arm, neck_b, basis, pitch_deg=neck_pitch, yaw_deg=neck_yaw, roll_deg=0.0, frame=f)
        _set_rig_bone_arm_euler(arm, head_b, basis, pitch_deg=head_pitch, yaw_deg=head_yaw, roll_deg=head_roll, frame=f)

        _set_rig_bone_arm_euler(arm, sh_l, basis, pitch_deg=0.0, yaw_deg=-sh_protract, roll_deg=-2.0 + sh_brace, frame=f)
        _set_rig_bone_arm_euler(
            arm, sh_r, basis, pitch_deg=0.0, yaw_deg=sh_protract, roll_deg=2.0 - sh_brace - r_sh_elev, frame=f
        )

        _set_rig_bone_arm_euler(arm, jaw_b, basis, pitch_deg=-max(0.0, min(13.5, jaw_deg)), frame=f)
        _set_rig_bone_arm_loc(arm, eyes_b, basis, df=eye_df, dr=eye_dr, du=eye_du, frame=f)

        for bb in brow_bones:
            _set_rig_bone_arm_loc(arm, bb, basis, df=0.0, dr=0.0, du=0.0095 * shock, frame=f)
        for lb in upper_lid_bones:
            _set_rig_bone_arm_loc(arm, lb, basis, df=0.0, dr=0.0, du=0.0042 * shock, frame=f)
        if lip_t is not None:
            _set_rig_bone_arm_loc(arm, lip_t, basis, df=0.0, dr=0.0, du=0.0038 * shock, frame=f)
        if lip_b is not None:
            _set_rig_bone_arm_loc(arm, lip_b, basis, df=0.0, dr=0.0, du=-0.0062 * shock, frame=f)

        # Symmetric shock mouth corners (dr = 0.0 during shock so zero inward vertical-diamond pinching!)
        _set_rig_bone_arm_loc(
            arm,
            lip_l,
            basis,
            df=-0.0028 * smirk,
            dr=-0.0032 * smirk,
            du=0.0056 * smirk - 0.0012 * shock,
            frame=f,
        )
        _set_rig_bone_arm_loc(
            arm,
            lip_r,
            basis,
            df=-0.0014 * smirk,
            dr=0.0022 * smirk,
            du=0.0030 * smirk - 0.0012 * shock,
            frame=f,
        )

        _pose_fk_arm_chain(arm, "L", basis, l_ua, l_fa, l_ha, frame=f)
        _pose_fk_arm_chain(arm, "R", basis, r_ua, r_fa, r_ha, hand_twist_deg=r_hand_twist, frame=f)
        _pose_rigify_fingers(arm, "L", curl_deg=l_curl, thumb_curl_deg=16.0, pinch_index=False, frame=f)
        _pose_rigify_fingers(arm, "R", curl_deg=r_curl, thumb_curl_deg=18.0, pinch_index=r_pinch, frame=f)

    _set_fcurve_constant_at_frames(arm, {b2_1, b5_1})
