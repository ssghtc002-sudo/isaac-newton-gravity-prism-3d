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
from ch_officer_face import apply_officer_face_frame, collect_officer_face_bones
from ch_rig_pose import (
    _char_basis_in_armature,
    _pose_fk_arm_chain,
    _pose_rigify_fingers,
    _set_rig_bone_arm_euler,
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
    Keyframe `Target_Officer` across ALL V6 Cinema Master beats (1560 frames @ 60fps / 26.0s):
      - Beat 1 (`1..144`) & Beat 2A (`145..238`): Officer turns LEFT toward the P320 gun (`head_yaw=-54°`)
        and reacts with a natural shocked gasp (`jaw_master` local `+X` `11.5°`, subtle brows/lids).
      - Beat 2B (`239..294`): Direct vest chest impact jolt (`EV["vest_chest_hit"] = 255`).
      - Beat 3..5 (`295..1260`): Hidden (`CONSTANT` pre-match at `1260`).
      - Beat 6 (`1261..1560`): Kinetic recoil (`1272`) -> mid-chest grab (`1400`) -> hero nod (`1430`)
        -> brisk wrist flick (`1460 -> 1480`) + quirky asymmetric sarcastic smirk (`1456..1560`)
        -> crisp left-eye wink (`1494..1538`, peak `1506..1524`) in the hero close-up!
    """
    b2_1 = C.BEATS["beat2_bullet_hit"][1]     # 294
    b5_1 = C.BEATS["beat5_net_stop"][1]       # 1260
    b6_0 = C.BEATS["beat6_hero_throw"][0]     # 1261
    b6_1 = C.TOTAL_FRAMES                     # 1560

    f_hit = C.EV["vest_chest_hit"]            # 255
    f_punch = C.EV["defender_punch"]          # 1272
    f_reach = C.EV["slug_reach_start"]        # 1345
    f_pluck = C.EV["slug_pluck"]              # 1400
    f_inspect = C.EV["slug_inspect_peak"]     # 1430
    f_flick = C.EV["slug_flick"]              # 1460
    f_throw_end = C.EV["slug_throw_end"]      # 1528

    frames_set: set[int] = {
        1, 18, 29, 31, 32, 33, 34, 35, 36, 38, 42, 48, 54, 55, 95, 130, 144, 145, 185, 205, 220, 238, 239,
        f_hit - 1, f_hit, 258, b2_1,
        b5_1, b6_0, f_punch - 1, f_punch, 1284, 1290, 1292, 1296, 1306, 1326, 1330, 1335, 1338, 1339,
        f_reach, 1365, 1388, 1392, f_pluck - 1, f_pluck, 1408, 1410, 1412, 1418, 1422, 1424,
        f_inspect, 1432, 1434, 1438, 1448, 1449, 1453, 1456, f_flick - 1, f_flick, 1474, 1480,
        1492, 1494, 1502, 1504, 1506, 1518, 1524, f_throw_end, 1532, 1538, 1545, 1554, b6_1,
    }
    frames_set.update(range(1, b2_1 + 1, 6))
    frames_set.update(range(28, 56, 2))
    frames_set.update(range(220, f_hit + 1, 4))
    frames_set.update(range(f_hit - 2, b2_1 + 1, 2))
    frames_set.update(range(b6_0, 1336, 2))
    frames_set.update(range(1336, 1506, 4))
    frames_set.update(range(1384, f_pluck + 12, 2))
    frames_set.update(range(1414, 1450, 3))
    frames_set.update(range(1452, 1544, 2))
    frames_set.update(range(1544, b6_1 + 1, 4))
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
    sh_l = _find_bone_name(arm, ("shoulder.L", "clavicle.L"))
    sh_r = _find_bone_name(arm, ("shoulder.R", "clavicle.R"))
    face_bones = collect_officer_face_bones(arm)

    # Natural relaxed tactical guard (elbows softly bent, zero stiff T-pose, black POLICE vest 100% clear!)
    guard_l_ua, guard_l_fa, guard_l_ha = (0.04, -0.24, -0.97), (0.46, -0.14, -0.88), (0.58, -0.08, -0.81)
    guard_r_ua, guard_r_fa, guard_r_ha = (0.04, 0.24, -0.97), (0.48, 0.14, -0.87), (0.60, 0.08, -0.80)

    # Natural defensive startle flinch (bent elbows tucking slightly up & wide, never stiff straight arms!)
    brace_l_ua, brace_l_fa, brace_l_ha = (0.10, -0.34, -0.93), (0.74, -0.26, -0.62), (0.80, -0.18, -0.57)
    brace_r_ua, brace_r_fa, brace_r_ha = (0.10, 0.34, -0.93), (0.76, 0.26, -0.59), (0.82, 0.18, -0.54)

    startled_l_ua = _lerp3(guard_l_ua, brace_l_ua, 0.65)
    startled_l_fa = _lerp3(guard_l_fa, brace_l_fa, 0.65)
    startled_l_ha = _lerp3(guard_l_ha, brace_l_ha, 0.65)
    startled_r_ua = _lerp3(guard_r_ua, brace_r_ua, 0.65)
    startled_r_fa = _lerp3(guard_r_fa, brace_r_fa, 0.65)
    startled_r_ha = _lerp3(guard_r_ha, brace_r_ha, 0.65)

    recoil_l_ua, recoil_l_fa, recoil_l_ha = (-0.18, -0.38, -0.91), (0.52, -0.22, -0.82), (0.62, -0.14, -0.77)
    recoil_r_ua, recoil_r_fa, recoil_r_ha = (-0.16, 0.38, -0.91), (0.54, 0.22, -0.81), (0.64, 0.14, -0.75)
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
        neck_yaw = -30.0
        head_pitch = -1.5
        head_yaw = -54.0
        head_roll = 0.0
        jaw_deg = 0.0
        shock = 0.0
        smirk = 0.0
        sarc_smile = 0.0
        wink = 0.0
        eye_df, eye_dr, eye_du = 0.0, 0.022, -0.048
        sh_brace = 0.0
        sh_protract = 0.0
        r_sh_elev = 0.0

        l_ua, l_fa, l_ha = guard_l_ua, guard_l_fa, guard_l_ha
        r_ua, r_fa, r_ha = guard_r_ua, guard_r_fa, guard_r_ha
        l_curl, r_curl = 30.0, 32.0
        r_pinch = False
        r_hand_twist = 0.0

        if ef < float(f_hit):
            shock = _smoothstep(f_shot - 1.5, f_shot + 3.0, ef)
            shot_jolt = _smoothstep(f_shot - 1.0, f_shot + 3.5, ef) * (
                1.0 - 0.50 * _smoothstep(f_shot + 8.0, 85.0, ef)
            )
            u_track = _smoothstep(55.0, 225.0, ef)
            brace = max(0.65 * shock, _smoothstep(55.0, float(f_hit - 1), ef))

            # Rigify head is independent of chest_yaw: head_yaw=-54° turns face unmistakably LEFT at P320!
            chest_yaw = _lerp(-16.0, -4.0, u_track)
            neck_yaw = _lerp(-30.0, -6.0, u_track)
            head_yaw = _lerp(-54.0, -14.0, u_track)
            head_roll = 2.0 * shot_jolt

            chest_pitch = 2.0 - 2.6 * shot_jolt + 2.2 * u_track - 1.1 * breath * (1.0 - shock)
            torso_pitch = 1.5 - 1.2 * shot_jolt + 1.5 * u_track
            neck_pitch = -1.5 + 1.8 * shot_jolt - 1.0 * u_track
            head_pitch = -1.5 + 3.2 * shot_jolt - 1.5 * u_track

            # Natural subtle human open-mouth gasp via jaw_master local +X ONLY (ZERO vertical lip tearing!)
            jaw_deg = 11.5 * shock
            eye_df = 0.0
            eye_dr = _lerp(0.022, 0.0, u_track)
            eye_du = -0.048 + 0.005 * shot_jolt

            sh_brace = 4.2 * shock
            sh_protract = 2.8 * shock
            arm_blend = 0.65 * brace
            l_ua = _lerp3(guard_l_ua, brace_l_ua, arm_blend)
            l_fa = _lerp3(guard_l_fa, brace_l_fa, arm_blend)
            l_ha = _lerp3(guard_l_ha, brace_l_ha, arm_blend)
            r_ua = _lerp3(guard_r_ua, brace_r_ua, arm_blend)
            r_fa = _lerp3(guard_r_fa, brace_r_fa, arm_blend)
            r_ha = _lerp3(guard_r_ha, brace_r_ha, arm_blend)
            l_curl = _lerp(30.0, 14.0, shock) + 14.0 * u_track
            r_curl = _lerp(32.0, 14.0, shock) + 14.0 * u_track

        elif ef <= float(b2_1):
            hit_u = _smoothstep(float(f_hit), float(f_hit + 28), ef)
            head_hit = _smoothstep(float(f_hit + 3), float(f_hit + 34), ef)
            shock = 1.0
            chest_pitch = 4.2 - 11.5 * hit_u
            chest_yaw = -4.0 + 4.5 * hit_u
            chest_roll = 2.0 * hit_u
            torso_pitch = 3.0 - 5.2 * hit_u
            neck_pitch = -2.5 - 3.0 * head_hit
            head_pitch = -3.0 + 6.5 * head_hit
            head_yaw = -14.0 + 5.0 * head_hit
            head_roll = -2.0 * head_hit
            jaw_deg = 11.5
            eye_df, eye_dr, eye_du = 0.0, 0.0, -0.046
            sh_brace = 4.2 * (1.0 - 0.5 * hit_u)
            sh_protract = 2.8 * (1.0 - 0.5 * hit_u)
            l_ua = _lerp3(startled_l_ua, recoil_l_ua, 0.65 * hit_u)
            l_fa = _lerp3(startled_l_fa, recoil_l_fa, 0.65 * hit_u)
            l_ha = _lerp3(startled_l_ha, recoil_l_ha, 0.65 * hit_u)
            r_ua = _lerp3(startled_r_ua, recoil_r_ua, 0.65 * hit_u)
            r_fa = _lerp3(startled_r_fa, recoil_r_fa, 0.65 * hit_u)
            r_ha = _lerp3(startled_r_ha, recoil_r_ha, 0.65 * hit_u)
            l_curl = _lerp(28.0, 16.0, hit_u)
            r_curl = _lerp(28.0, 16.0, hit_u)

        elif ef >= float(b6_0):
            recoil_env = _smoothstep(float(f_punch - 1), float(f_punch + 12), ef) * (
                1.0 - _smoothstep(float(f_punch + 18), 1326.0, ef)
            )
            head_recoil = _smoothstep(float(f_punch + 2), float(f_punch + 16), ef) * (
                1.0 - _smoothstep(float(f_punch + 22), 1330.0, ef)
            )
            look_chest = _smoothstep(1296.0, 1335.0, ef) * (1.0 - _smoothstep(1408.0, 1432.0, ef))
            smirk = _smoothstep(1410.0, 1434.0, ef)
            sarc_smile = _smoothstep(float(f_flick - 4), float(f_flick + 14), ef)
            wink = _smoothstep(1494.0, 1506.0, ef) * (1.0 - _smoothstep(1524.0, 1538.0, ef))
            hero_nod = _smoothstep(1424.0, 1438.0, ef) * (1.0 - _smoothstep(1438.0, 1456.0, ef))
            flick_body = _smoothstep(float(f_flick - 2), float(f_flick + 14), ef) * (
                1.0 - _smoothstep(float(f_flick + 32), 1532.0, ef)
            )
            finale_settle = _smoothstep(1502.0, 1545.0, ef)

            chest_pitch = -11.5 * recoil_env + 3.4 * look_chest - 0.9 * breath
            chest_yaw = -3.0 + 5.5 * recoil_env - 2.0 * look_chest + 4.5 * smirk + 2.5 * flick_body
            chest_roll = 2.5 * recoil_env - 1.2 * flick_body
            torso_pitch = -3.5 * recoil_env + 1.0 * look_chest

            neck_pitch = 5.5 * head_recoil - 6.5 * look_chest - 1.2 * smirk - 1.2 * hero_nod
            neck_yaw = -2.0 + 3.0 * recoil_env + 5.5 * smirk
            head_pitch = (
                7.0 * head_recoil - 11.5 * look_chest - 3.2 * smirk
                - 3.2 * hero_nod - 2.0 * sarc_smile - 1.8 * wink
            )
            head_yaw = -5.0 + 4.0 * head_recoil + 2.0 * look_chest + 12.5 * smirk - 2.2 * flick_body
            head_roll = (
                -3.0 * head_recoil
                + 2.6 * smirk * (1.0 - 0.45 * finale_settle)
                + 3.4 * sarc_smile
                + 2.4 * wink
            )

            jaw_deg = 7.5 * head_recoil

            eye_down_in = _smoothstep(1292.0, 1306.0, ef)
            eye_cam = _smoothstep(1412.0, 1422.0, ef)
            eye_du = _lerp(_lerp(-0.042, -0.088, eye_down_in), -0.052, eye_cam)
            eye_dr = _lerp(-0.004 * eye_cam, 0.0, sarc_smile)

            l_settle = _smoothstep(float(f_punch + 35), float(f_reach + 20), ef)
            l_ua = _lerp3(_lerp3(guard_l_ua, relax_l_ua, l_settle), recoil_l_ua, recoil_env)
            l_fa = _lerp3(_lerp3(guard_l_fa, relax_l_fa, l_settle), recoil_l_fa, recoil_env)
            l_ha = _lerp3(_lerp3(guard_l_ha, relax_l_ha, l_settle), recoil_l_ha, recoil_env)
            l_curl = _lerp(30.0, 26.0, l_settle) - 12.0 * recoil_env

            r_ua, r_fa, r_ha, r_curl, r_pinch, r_hand_twist, r_sh_elev = solve_beat6_right_arm(ef, recoil_env)

        _set_rig_bone_arm_euler(arm, torso_b, basis, pitch_deg=torso_pitch, yaw_deg=0.0, roll_deg=0.0, frame=f)
        _set_rig_bone_arm_euler(arm, chest_b, basis, pitch_deg=chest_pitch, yaw_deg=chest_yaw, roll_deg=chest_roll, frame=f)
        _set_rig_bone_arm_euler(arm, neck_b, basis, pitch_deg=neck_pitch, yaw_deg=neck_yaw, roll_deg=0.0, frame=f)
        _set_rig_bone_arm_euler(arm, head_b, basis, pitch_deg=head_pitch, yaw_deg=head_yaw, roll_deg=head_roll, frame=f)

        _set_rig_bone_arm_euler(arm, sh_l, basis, pitch_deg=0.0, yaw_deg=-sh_protract, roll_deg=-2.0 + sh_brace, frame=f)
        _set_rig_bone_arm_euler(
            arm, sh_r, basis, pitch_deg=0.0, yaw_deg=sh_protract, roll_deg=2.0 - sh_brace - r_sh_elev, frame=f
        )

        apply_officer_face_frame(
            arm,
            basis,
            face_bones,
            jaw_deg=jaw_deg,
            shock=shock,
            smirk=smirk,
            sarc_smile=sarc_smile,
            wink=wink,
            eye_df=eye_df,
            eye_dr=eye_dr,
            eye_du=eye_du,
            frame=f,
        )

        _pose_fk_arm_chain(arm, "L", basis, l_ua, l_fa, l_ha, frame=f)
        _pose_fk_arm_chain(arm, "R", basis, r_ua, r_fa, r_ha, hand_twist_deg=r_hand_twist, frame=f)
        _pose_rigify_fingers(arm, "L", curl_deg=l_curl, thumb_curl_deg=16.0, pinch_index=False, frame=f)
        _pose_rigify_fingers(arm, "R", curl_deg=r_curl, thumb_curl_deg=18.0, pinch_index=r_pinch, frame=f)

    _set_fcurve_constant_at_frames(arm, {b2_1, b5_1})
