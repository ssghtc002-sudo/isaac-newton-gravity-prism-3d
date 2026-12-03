"""
ch_officer_acting.py — V7 `Target_Officer` Rigify Animation Across Beats 1–6
(`how-bulletproof-vest-works`, 1590f / 26.5s).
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


def _build_officer_frames(b2_1: int, b5_1: int, b6_0: int, b6_1: int) -> list[int]:
    ev = C.EV
    f_hit = int(ev["vest_chest_hit"])
    frames_set: set[int] = {
        1, 18, 29, 31, 32, 33, 34, 35, 36, 38, 42, 48, 54, 55, 95, 130, 144, 145, 185, 225, 238, 239,
        f_hit - 1, f_hit, 258, b2_1, b5_1, b6_0,
        int(ev["defender_punch"]) - 1, int(ev["defender_punch"]), 1230, 1246, 1268, 1284,
        int(ev["slug_reach_start"]), 1306, 1326, 1331, int(ev["slug_pluck"]) - 1, int(ev["slug_pluck"]),
        int(ev["slug_inspect_peak"]), 1372, int(ev["slug_mouth"]) - 1, int(ev["slug_mouth"]), 1388, 1394,
        int(ev["slug_swallow"]) - 1, int(ev["slug_swallow"]), 1416, 1432,
        int(ev["belly_blast"]) - 1, int(ev["belly_blast"]), 1440, int(ev["smoke_puff"]), 1450, 1468, 1472,
        1488, int(ev["confused_smile"]), 1524, 1540, 1568, b6_1,
    }
    frames_set.update(qf for qf in C.QA_KEY_FRAMES if 1 <= qf <= b6_1)
    for start, stop, step in (
        (1, b2_1 + 1, 6), (28, 56, 2), (220, f_hit + 1, 4), (f_hit - 2, b2_1 + 1, 2),
        (b6_0, 1288, 2), (1288, 1324, 4), (1324, 1492, 2), (1492, 1552, 3), (1552, b6_1 + 1, 4),
    ):
        frames_set.update(range(start, stop, step))
    return sorted(f for f in frames_set if 1 <= f <= b6_1)


def _animate_officer_rigify(
    root: bpy.types.Object,
    arm: bpy.types.Object | None,
    world_fwd_xy: tuple[float, float],
    base_pos: tuple[float, float, float],
) -> None:
    """
    Keyframe `Target_Officer` across ALL V7.2 beats (1590f / 26.5s @ 60fps):
      - Beat 1A..2A (`1..254`): Front-on facing gun (`chest_yaw=-6, neck=-8, head=-12 -> 0`),
        clenched-jaw fearful flinch on gunfire (`jaw=0.0`, downturned terror frown, bent elbows).
      - Beat 2B (`255..294`): Direct chest vest impact recoil (`jaw=0.0`).
      - Beat 3..5 (`295..1206`): Hidden (`CONSTANT` pre-match at `1206`).
      - Beat 6 (`1207..1590`): Chest punch (`1218`, `jaw=0.0`) -> look at torn vest crater -> pluck
        (`1336`) -> glance (`1362`) -> lift to mouth (`1386`, `jaw<=2.5`) & gulp (`1404`) -> muffled
        belly blast (`1434`) & smoke puff (`1444..1488`) -> head turn & confused smile (`1489..1590`).
    """
    b2_1 = int(C.BEATS["beat2_bullet_hit"][1])     # 294
    b5_1 = int(C.BEATS["beat5_net_stop"][1])       # 1206
    b6_0 = int(C.BEATS["beat6_hero_throw"][0])     # 1207
    b6_1 = int(C.TOTAL_FRAMES)                     # 1590

    ev = C.EV
    f_shot, f_hit = float(ev["gunshot"]), int(ev["vest_chest_hit"])
    f_punch, f_reach = int(ev["defender_punch"]), int(ev["slug_reach_start"])
    f_pluck, f_inspect = int(ev["slug_pluck"]), int(ev["slug_inspect_peak"])
    f_mouth, f_swallow = int(ev["slug_mouth"]), int(ev["slug_swallow"])
    f_blast, f_smoke = int(ev["belly_blast"]), int(ev["smoke_puff"])

    frames = _build_officer_frames(b2_1, b5_1, b6_0, b6_1)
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

    guard_l = ((0.04, -0.22, -0.97), (0.54, -0.06, -0.84), (0.64, -0.02, -0.77))
    guard_r = ((0.04, 0.22, -0.97), (0.56, 0.06, -0.82), (0.66, 0.02, -0.75))
    brace_l = ((0.08, -0.28, -0.95), (0.80, -0.14, -0.58), (0.84, -0.08, -0.53))
    brace_r = ((0.08, 0.28, -0.95), (0.82, 0.14, -0.55), (0.86, 0.08, -0.50))
    startled_l = tuple(_lerp3(a, b, 0.65) for a, b in zip(guard_l, brace_l))
    startled_r = tuple(_lerp3(a, b, 0.65) for a, b in zip(guard_r, brace_r))
    recoil_l = ((-0.18, -0.38, -0.91), (0.52, -0.22, -0.82), (0.62, -0.14, -0.77))
    recoil_r = ((-0.16, 0.38, -0.91), (0.54, 0.22, -0.81), (0.64, 0.14, -0.75))
    relax_l = ((-0.03, -0.22, -0.97), (0.28, -0.10, -0.95), (0.32, -0.06, -0.95))
    blast_l = ((0.08, -0.44, -0.89), (0.48, -0.36, -0.80), (0.58, -0.32, -0.75))

    for f in frames:
        ef = float(b6_0) if f == b5_1 else float(f)
        t_s = ef / float(C.FPS)
        if ef <= float(f_hit):
            breath = math.sin(t_s * 2.2)
        elif ef <= float(b2_1):
            breath = math.sin((float(f_hit) / float(C.FPS)) * 2.2)
        else:
            breath = math.sin((t_s - float(b6_0) / float(C.FPS)) * 2.4)

        chest_pitch, chest_yaw, chest_roll = 2.0 - 1.1 * breath, -6.0, 0.0
        torso_pitch, neck_pitch, neck_yaw = 1.5, -1.5, -8.0
        head_pitch, head_yaw, head_roll = -2.0, -12.0, 0.0
        jaw_deg = 0.0
        shock = smirk = mouth_open = swallow = blast_wince = confused_smile = 0.0
        eye_df, eye_dr, eye_du = 0.0, 0.012, -0.044
        sh_brace = sh_protract = r_sh_elev = 0.0

        l_ua, l_fa, l_ha = guard_l
        r_ua, r_fa, r_ha = guard_r
        l_curl, r_curl, r_pinch, r_hand_twist = 30.0, 32.0, False, 0.0

        if ef < float(f_hit):
            # Beat 1A..2A: Front-on facing gun -> clenched-jaw fearful flinch on gunfire (f=33..254)
            shock = _smoothstep(31.5, 36.0, ef)
            shot_jolt = _smoothstep(f_shot - 1.0, f_shot + 3.5, ef) * (1.0 - 0.45 * _smoothstep(f_shot + 8.0, 88.0, ef))
            u_track = _smoothstep(54.0, 225.0, ef)
            brace = max(0.82 * shock, _smoothstep(54.0, float(f_hit - 1), ef))

            chest_yaw, neck_yaw, head_yaw = _lerp(-6.0, 0.0, u_track), _lerp(-8.0, 0.0, u_track), _lerp(-12.0, 0.0, u_track)
            head_roll = 2.4 * shot_jolt
            chest_pitch = 2.0 - 3.2 * shot_jolt + 2.0 * u_track - 1.1 * breath * (1.0 - shock)
            torso_pitch = 1.5 - 1.6 * shot_jolt + 1.4 * u_track
            neck_pitch = -1.5 + 2.4 * shot_jolt - 0.8 * u_track
            head_pitch = -2.0 + 5.5 * shot_jolt - 1.0 * u_track

            jaw_deg = 0.0
            eye_dr, eye_du = _lerp(0.012, 0.0, u_track), -0.044 + 0.008 * shot_jolt
            sh_brace, sh_protract = 8.5 * shock, 4.5 * shock
            arm_blend = 0.65 * brace
            l_ua, l_fa, l_ha = (_lerp3(a, b, arm_blend) for a, b in zip(guard_l, brace_l))
            r_ua, r_fa, r_ha = (_lerp3(a, b, arm_blend) for a, b in zip(guard_r, brace_r))
            l_curl = _lerp(30.0, 12.0, shock) + 12.0 * u_track
            r_curl = _lerp(32.0, 12.0, shock) + 12.0 * u_track

        elif ef <= float(b2_1):
            # Beat 2B: Direct POLICE vest chest impact recoil (clenched jaw = 0.0)
            hit_u = _smoothstep(float(f_hit), float(f_hit + 28), ef)
            head_hit = _smoothstep(float(f_hit + 3), float(f_hit + 34), ef)
            shock, jaw_deg = 1.0, 0.0
            chest_pitch, chest_yaw, chest_roll = 4.0 - 11.8 * hit_u, 4.5 * hit_u, 2.2 * hit_u
            torso_pitch, neck_pitch = 2.9 - 5.2 * hit_u, -2.3 - 3.0 * head_hit
            head_pitch, head_yaw, head_roll = -3.0 + 6.5 * head_hit, 4.0 * head_hit, -2.2 * head_hit
            eye_dr, eye_du = 0.0, -0.042
            sh_brace, sh_protract = 8.5 * (1.0 - 0.45 * hit_u), 4.5 * (1.0 - 0.45 * hit_u)
            l_ua, l_fa, l_ha = (_lerp3(a, b, 0.65 * hit_u) for a, b in zip(startled_l, recoil_l))
            r_ua, r_fa, r_ha = (_lerp3(a, b, 0.65 * hit_u) for a, b in zip(startled_r, recoil_r))
            l_curl = r_curl = _lerp(24.0, 14.0, hit_u)

        elif ef >= float(b6_0):
            # 6A (1207..1284): Heavy chest punch -> look down at torn smoking vest crater
            recoil_env = _smoothstep(float(f_punch - 1), float(f_punch + 12), ef) * (1.0 - _smoothstep(float(f_punch + 18), 1276.0, ef))
            head_recoil = _smoothstep(float(f_punch + 2), float(f_punch + 16), ef) * (1.0 - _smoothstep(float(f_punch + 22), 1280.0, ef))
            look_chest = _smoothstep(1246.0, 1278.0, ef) * (1.0 - _smoothstep(float(f_pluck + 6), float(f_inspect + 4), ef))

            # 6B (1285..1416): Pluck -> curious glance -> tilt back, subtle lip part & swallow slug
            curious_glance = _smoothstep(float(f_pluck + 8), float(f_inspect), ef) * (1.0 - _smoothstep(float(f_inspect + 6), float(f_mouth - 4), ef))
            smirk = 0.55 * curious_glance
            swallow_tilt = _smoothstep(float(f_inspect + 6), float(f_mouth + 2), ef) * (1.0 - _smoothstep(float(f_swallow + 4), 1424.0, ef))
            mouth_open = _smoothstep(float(f_mouth - 10), float(f_mouth - 2), ef) * (1.0 - _smoothstep(float(f_mouth + 7), float(f_mouth + 12), ef))
            swallow = _smoothstep(float(f_swallow - 7), float(f_swallow), ef) * (1.0 - _smoothstep(float(f_swallow + 5), 1422.0, ef))
            gulp_dip = _smoothstep(float(f_swallow - 2), float(f_swallow + 6), ef) * (1.0 - _smoothstep(float(f_swallow + 8), 1424.0, ef))

            # 6C (1417..1488): 0.3s pause -> muffled internal belly blast & mouth smoke puff
            blast_env = _smoothstep(float(f_blast - 2), float(f_blast + 5), ef) * (1.0 - _smoothstep(float(f_blast + 16), 1478.0, ef))
            blast_wince = _smoothstep(float(f_blast - 2), float(f_blast + 4), ef) * (1.0 - _smoothstep(1468.0, 1486.0, ef))
            blast_jolt = _smoothstep(float(f_blast - 1), float(f_blast + 6), ef) * (1.0 - _smoothstep(float(f_smoke - 2), 1458.0, ef))
            smoke_cough = _smoothstep(float(f_smoke - 2), float(f_smoke + 8), ef) * (1.0 - _smoothstep(1470.0, 1490.0, ef))

            # 6D (1489..1590): Turn right to camera, comedic curious head tilt & confused smile
            confused_env = _smoothstep(1486.0, 1512.0, ef)
            confused_smile = _smoothstep(1490.0, 1514.0, ef)

            torso_pitch = -3.5 * recoil_env + 1.2 * look_chest + 10.5 * blast_env
            chest_pitch = -11.0 * recoil_env + 3.2 * look_chest - 8.5 * blast_env - 0.8 * breath
            chest_yaw = -2.0 + 5.0 * recoil_env - 1.5 * look_chest + 3.5 * confused_env
            chest_roll = 2.4 * recoil_env + 1.5 * confused_env
            neck_pitch = 5.0 * head_recoil - 6.0 * look_chest + 4.0 * swallow_tilt + 2.5 * blast_jolt - 2.8 * smoke_cough - 1.2 * confused_env
            neck_yaw = 2.5 * recoil_env + 7.0 * confused_env
            head_pitch = (
                6.5 * head_recoil - 11.5 * look_chest + 11.0 * swallow_tilt
                - 3.5 * gulp_dip + 7.5 * blast_jolt - 5.5 * smoke_cough - 3.5 * confused_env
            )
            head_yaw = 3.5 * recoil_env + 1.8 * look_chest + 18.0 * confused_env
            head_roll = -2.8 * head_recoil - 2.2 * curious_glance - 2.4 * blast_jolt + 7.5 * confused_env

            jaw_deg = max(2.5 * mouth_open, 1.5 * smoke_cough)
            sh_brace, sh_protract = 7.5 * blast_env, 2.0 * blast_env

            eye_down_in = _smoothstep(1248.0, 1266.0, ef) * (1.0 - _smoothstep(1344.0, 1362.0, ef))
            eye_cam = _smoothstep(1484.0, 1506.0, ef)
            eye_du = _lerp(-0.044, -0.088, eye_down_in) + 0.008 * swallow_tilt - 0.004 * eye_cam
            eye_dr = _lerp(0.006 * curious_glance, 0.0, eye_cam)

            l_settle = _smoothstep(float(f_punch + 34), float(f_reach + 16), ef)
            l_base = tuple(_lerp3(a, b, l_settle) for a, b in zip(guard_l, relax_l))
            l_ua, l_fa, l_ha = (_lerp3(_lerp3(a, b, recoil_env), c, blast_env) for a, b, c in zip(l_base, recoil_l, blast_l))
            l_curl = _lerp(30.0, 26.0, l_settle) - 12.0 * recoil_env - 14.0 * blast_env
            r_ua, r_fa, r_ha, r_curl, r_pinch, r_hand_twist, r_sh_elev = solve_beat6_right_arm(ef, recoil_env)

        _set_rig_bone_arm_euler(arm, torso_b, basis, pitch_deg=torso_pitch, yaw_deg=0.0, roll_deg=0.0, frame=f)
        _set_rig_bone_arm_euler(arm, chest_b, basis, pitch_deg=chest_pitch, yaw_deg=chest_yaw, roll_deg=chest_roll, frame=f)
        _set_rig_bone_arm_euler(arm, neck_b, basis, pitch_deg=neck_pitch, yaw_deg=neck_yaw, roll_deg=0.0, frame=f)
        _set_rig_bone_arm_euler(arm, head_b, basis, pitch_deg=head_pitch, yaw_deg=head_yaw, roll_deg=head_roll, frame=f)
        _set_rig_bone_arm_euler(arm, sh_l, basis, pitch_deg=0.0, yaw_deg=-sh_protract, roll_deg=-2.0 + sh_brace, frame=f)
        _set_rig_bone_arm_euler(arm, sh_r, basis, pitch_deg=0.0, yaw_deg=sh_protract, roll_deg=2.0 - sh_brace - r_sh_elev, frame=f)

        apply_officer_face_frame(
            arm, basis, face_bones,
            jaw_deg=jaw_deg, shock=shock, smirk=smirk,
            mouth_open_env=mouth_open, swallow=swallow, blast_wince=blast_wince,
            confused_smile=confused_smile,
            eye_df=eye_df, eye_dr=eye_dr, eye_du=eye_du, frame=f,
        )

        _pose_fk_arm_chain(arm, "L", basis, l_ua, l_fa, l_ha, frame=f)
        _pose_fk_arm_chain(arm, "R", basis, r_ua, r_fa, r_ha, hand_twist_deg=r_hand_twist, frame=f)
        _pose_rigify_fingers(arm, "L", curl_deg=l_curl, thumb_curl_deg=16.0, pinch_index=False, frame=f)
        _pose_rigify_fingers(arm, "R", curl_deg=r_curl, thumb_curl_deg=18.0, pinch_index=r_pinch, frame=f)

    _set_fcurve_constant_at_frames(arm, {b2_1, b5_1})
