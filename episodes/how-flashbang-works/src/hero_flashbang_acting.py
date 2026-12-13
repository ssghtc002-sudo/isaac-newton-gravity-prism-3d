"""hero_flashbang_acting.py — Expressive Rigify Facial Emotions, Shield-Flinch IK, Ear-Clutch IK & Grounded Mat Sprawl."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import flashbang_contract as C
import studio_animation as SA
import studio_rig_ik as RIK


def _rot(arm: Any, bname: str, rx: float, ry: float, rz: float, f: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is None:
        return
    eul = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
    if pb.rotation_mode == "QUATERNION":
        pb.rotation_quaternion = eul.to_quaternion()
        pb.keyframe_insert("rotation_quaternion", frame=f)
    else:
        pb.rotation_euler = eul
        pb.keyframe_insert("rotation_euler", frame=f)


def _set_rot_now(arm: Any, bname: str, rx: float, ry: float, rz: float) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is None:
        return
    eul = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
    if pb.rotation_mode == "QUATERNION":
        pb.rotation_quaternion = eul.to_quaternion()
    else:
        pb.rotation_euler = eul


def _loc(arm: Any, bname: str, dx: float, dy: float, dz: float, f: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is None:
        return
    m_inv = arm.data.bones[bname].matrix_local.to_3x3().inverted()
    pb.location = m_inv @ Vector((dx, dy, dz))
    pb.keyframe_insert("location", frame=f)


def _eval_min_z(obj: Any) -> float:
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me, mw = ev.to_mesh(), ev.matrix_world
    mz = min((mw @ v.co).z for v in me.vertices) if me.vertices else 0.0
    ev.to_mesh_clear()
    return mz


def _apply_rigify_expression(arm: Any, f: int, jaw_deg: float, squint: float, brow_furrow: float, brow_lift: float, grimace: float, in_ear: bool = False) -> None:
    """Drive full Rigify face (calibrated preset + sealed outer eye corners + surgical in_ear teeth/brow polish; 1072 untouched)."""
    jaw, sq, gr = C.clamp(jaw_deg, 0.0, 9.2), C.clamp(squint, 0.0, 0.85), C.clamp(grimace, 0.0, 1.0)
    if in_ear:
        RIK.apply_calibrated_face_preset(arm, "pain_wince", intensity=C.clamp(0.42 * (sq / 0.50), 0.0, 0.44), frame=f, rig_type="rigify")
        _rot(arm, "jaw_master", jaw, 0.0, 0.0, f)
        for s, sgn in (("L", 1.0), ("R", -1.0)):
            # Non-pinching squint (tapered outer/inner corners -> ZERO folded black eyeliner-wing crease!)
            for idx, sw in (("001", 0.42), ("002", 1.0), ("003", 0.45)):
                _loc(arm, f"lid.T.{s}.{idx}", 0.0, 0.0, -0.0024 * sq * sw, f)
                _loc(arm, f"lid.B.{s}.{idx}", 0.0, 0.0, 0.0018 * sq * sw, f)
            # Anatomical furrow: glabella pulls in/down (003), mid-brow gentle (002), lateral tail relaxed/lifted (001) -> crisp 3D brow hairs!
            for idx, dx_w, dz_v in (("001", 0.0, 0.0007), ("002", 0.36, -0.0013), ("003", 1.0, -0.0032)):
                _loc(arm, f"brow.T.{s}.{idx}", -sgn * 0.0020 * brow_furrow * dx_w, 0.0, dz_v * brow_furrow, f)
                _loc(arm, f"brow.B.{s}.{idx}", -sgn * 0.0016 * brow_furrow * dx_w, 0.0, dz_v * 0.80 * brow_furrow, f)
            _loc(arm, f"cheek.T.{s}.001", 0.0, -0.0010 * sq, 0.0036 * sq + 0.0012 * gr, f)
            _loc(arm, f"lip_end.{s}.001", sgn * 0.0034 * gr, 0.0012 * gr, -0.0012 * gr, f)
            _loc(arm, f"lip.T.{s}.001", 0.0, -0.0004 * gr, 0.0026 * gr, f)
            _loc(arm, f"lip.B.{s}.001", 0.0, -0.0004 * gr, -0.0014 * gr, f)
        _loc(arm, "lip.T", 0.0, -0.0004 * gr, 0.0024 * gr, f)
        _loc(arm, "lip.B", 0.0, -0.0005 * gr, -0.0018 * gr, f)
        # Seat FULL curved upper dental arch cleanly into view (x=845..968, y=1205..1235) with lower arch softly below (ZERO half-denture cliff!)
        _loc(arm, "teeth.T", 0.0, -0.0028 * gr, -0.0050 * gr, f)
        _loc(arm, "teeth.B", 0.0, -0.0020 * gr, -0.0012 * gr, f)
        return
    if sq >= 0.45:
        RIK.apply_calibrated_face_preset(arm, "pain_wince", intensity=C.clamp(0.55 + 0.38 * sq, 0.0, 0.92), frame=f, rig_type="rigify")
    elif brow_lift >= 0.35 or jaw >= 3.4:
        RIK.apply_calibrated_face_preset(arm, "shock_gasp", intensity=C.clamp(0.18 + 0.14 * brow_lift, 0.0, 0.28), frame=f, rig_type="rigify")
    else:
        RIK.apply_calibrated_face_preset(arm, "pain_wince", intensity=0.0, frame=f, rig_type="rigify")
    _rot(arm, "jaw_master", jaw, 0.0, 0.0, f)
    lid_t_open, lid_b_open = 0.0004 * brow_lift, -0.00015 * brow_lift
    lid_t_sq, lid_b_sq = -0.0040 * sq, 0.0030 * sq
    brow_dz = 0.0056 * brow_lift - 0.0058 * brow_furrow
    for s, sgn in (("L", 1.0), ("R", -1.0)):
        for idx, open_w in (("001", 0.55), ("002", 1.0), ("003", 0.0)):
            _loc(arm, f"lid.T.{s}.{idx}", 0.0, 0.0, lid_t_open * open_w + lid_t_sq, f)
            _loc(arm, f"lid.B.{s}.{idx}", 0.0, 0.0, lid_b_open * open_w + lid_b_sq, f)
            _loc(arm, f"brow.T.{s}.{idx}", -sgn * 0.0022 * brow_furrow, 0.0, brow_dz, f)
            _loc(arm, f"brow.B.{s}.{idx}", -sgn * 0.0018 * brow_furrow, 0.0, brow_dz * 0.85, f)
        _loc(arm, f"cheek.T.{s}.001", 0.0, -0.0014 * sq, 0.0046 * sq + 0.0016 * gr, f)
        _loc(arm, f"lip_end.{s}.001", sgn * (0.0048 * gr + 0.0022 * (jaw / 9.0)), 0.0028 * gr, -0.0020 * gr, f)
        _loc(arm, f"lip.T.{s}.001", 0.0, 0.0, 0.0, f)
        _loc(arm, f"lip.B.{s}.001", 0.0, 0.0, 0.0, f)
    _loc(arm, "lip.T", 0.0, -0.0005 * gr, 0.0008 * gr, f)
    _loc(arm, "lip.B", 0.0, -0.0007 * gr, -0.0016 * gr, f)
    _loc(arm, "teeth.T", 0.0, 0.0, 0.0, f)
    _loc(arm, "teeth.B", 0.0, 0.0, 0.0, f)


def animate_eye_bleach_sheen(eye_meshes: list[Any]) -> None:
    """Animate shocked pupil constriction + pupil-masked iris emission (keeping pupil 100% pitch black at f=1072!)."""
    for obj in eye_meshes:
        if "default simple" not in obj.name.lower() or not obj.data.materials:
            continue
        for mat in obj.data.materials:
            if mat is None or not mat.use_nodes:
                continue
            nt = mat.node_tree
            pc = nt.nodes.get("PupilConstrict")
            if pc is not None:
                for f, pv in ((1, 1.0), (1033, 0.80), (1034, 0.80), (1055, 1.04), (1072, 1.24), (1095, 1.38), (1110, 1.48), (1111, 1.0), (C.TOTAL_FRAMES, 1.0)):
                    pc.outputs[0].default_value = float(pv)
                    pc.outputs[0].keyframe_insert("default_value", frame=f)
            eg = nt.nodes.get("IrisEmitGain")
            if eg is not None:
                for f, ev in ((1, 0.024), (801, 0.024), (806, 0.042), (1033, 0.024), (1034, 0.068), (1072, 0.095), (1096, 0.14), (1108, 0.26), (1111, 0.024), (C.TOTAL_FRAMES, 0.024)):
                    eg.outputs[0].default_value = float(ev)
                    eg.outputs[0].keyframe_insert("default_value", frame=f)
                continue
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None or "Emission Strength" not in bsdf.inputs or bsdf.inputs["Emission Strength"].is_linked:
                continue
            em_in = bsdf.inputs["Emission Strength"]
            for f, v in ((1, 0.018), (801, 0.018), (806, 0.07), (920, 0.035), (1033, 0.018), (1034, 0.020), (1072, 0.024), (1096, 0.14), (1108, 0.36), (1111, 0.018), (C.TOTAL_FRAMES, 0.018)):
                em_in.default_value = float(v)
                em_in.keyframe_insert("default_value", frame=f)


def _solve_arm_quats(arm: Any, side: str, tgt: tuple[float, float, float], pole: tuple[float, float, float]) -> dict[str, Any]:
    up, lo, hd = f"upper_arm_fk.{side}", f"forearm_fk.{side}", f"hand_fk.{side}"
    q_hist: dict[str, Any] = {}
    RIK.solve_two_bone_ik_world(arm, up, lo, hd, tgt, pole, prev_quats=q_hist)
    return {bn: arm.pose.bones[bn].rotation_quaternion.copy() for bn in (up, lo) if bn in arm.pose.bones}


def animate_character_acting(arm: Any, pivot_root: Any, contact_objs: list[Any]) -> float:
    """Animate full arc: alert -> B3A clear-stencil flinch -> B3B eye ECU -> B4A ear-cup (+2.2cm clear) -> B4C grounded kneel."""
    RIK.force_rigify_fk_arms(arm)
    kfs = SA.collect_adaptive_keyframes(
        C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=12,
        dense_windows=((800, 860), (1032, 1112), (1314, 1432), (1651, 1785)),
    )
    for f in kfs:
        ff = float(f)
        dp = C.dummy_drop_pose(ff)
        crouch_u = C.smoothstep(1698.0, 1741.0, ff)
        stag_u = C.smoothstep(1665.0, 1702.0, ff)
        blast_u = C.smoothstep(802.0, 818.0, ff) * (1.0 - C.smoothstep(960.0, 1033.0, ff)) if (802 <= f <= 1033) else 0.0
        recoil_y = 0.055 * blast_u
        ear_jolt_x = 0.008 * math.sin((ff - 1315.0) * 0.42) * (1.0 if 1315 <= f <= 1430 else 0.0)
        dizzy_x = 0.018 * math.sin((ff - 1741.0) * 0.14) * crouch_u if ff > 1741.0 else 0.0
        loc_x = C.lerp(dp["com_offset"][0] * (1.0 - crouch_u) + ear_jolt_x + 0.10 * blast_u, 0.10, crouch_u) + dizzy_x
        loc_y = C.lerp(C.DUMMY_STAND_POS[1] + 0.14 * stag_u + recoil_y, 2.30, crouch_u)
        loc_z = C.FLOOR_Z
        rx_d = C.lerp(-dp["tip_pitch_deg"] * 0.25, 4.0, crouch_u) if ff >= 1665.0 else 0.0
        ry_d = C.lerp(dp["sway_roll_deg"] * 0.35, 3.0 * math.sin((ff - 1740.0) * 0.16), crouch_u) if ff >= 1665.0 else 0.0
        rz_d = C.lerp(8.0 * stag_u, 28.0, crouch_u) if ff >= 1665.0 else 0.0
        pivot_root.location = (loc_x, loc_y, loc_z)
        pivot_root.rotation_euler = Euler((math.radians(rx_d), math.radians(ry_d), math.radians(rz_d)), "XYZ")
        pivot_root.keyframe_insert("location", frame=f)
        pivot_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(pivot_root, interp="LINEAR", data_paths=("location", "rotation_euler"))

    # Standing IK solutions: ear-cup offset +2.2cm outward from ears (ZERO white sliver clip!); blast arm lowered clear of stencil!
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    ear_arm_quats = {
        **_solve_arm_quats(arm, "L", (0.140, 1.876, 1.648), (0.36, 1.74, 1.36)),
        **_solve_arm_quats(arm, "R", (-0.138, 1.872, 1.642), (-0.33, 1.80, 1.32)),
    }
    blast_arm_quats = {
        **_solve_arm_quats(arm, "L", (-0.042, 1.720, 1.585), (0.26, 1.62, 1.46)),
        **_solve_arm_quats(arm, "R", (0.056, 1.725, 1.360), (-0.24, 1.78, 1.30)),
    }

    # Solve BOTH ear-covering hands directly in the BOTH-KNEES-ON-FLOOR kneeling pose at f=1755!
    bpy.context.scene.frame_set(1755)
    for bn, rx, ry, rz in (
        ("thigh_fk.L", -14.0,  4.0, -10.0), ("thigh_fk.R", -14.0, -4.0, 10.0),
        ("shin_fk.L",  116.0,  0.0,   0.0), ("shin_fk.R",  116.0,  0.0,  0.0),
        ("foot_fk.L",   48.0,  0.0,   0.0), ("foot_fk.R",   48.0,  0.0,  0.0),
        ("chest",       26.0,  3.0,  -3.0), ("neck",        14.0,  0.0,  0.0), ("head", 16.0, 4.0, -3.0),
        ("shoulder.L",   0.0,  0.0,  14.0), ("shoulder.R",   0.0,  0.0, -14.0),
    ):
        _set_rot_now(arm, bn, rx, ry, rz)
    bpy.context.view_layer.update()
    ear_r_w = (arm.matrix_world @ arm.pose.bones["ear.R"].head) if "ear.R" in arm.pose.bones else Vector((-0.02, 2.26, 0.96))
    ear_l_w = (arm.matrix_world @ arm.pose.bones["ear.L"].head) if "ear.L" in arm.pose.bones else Vector((0.22, 2.26, 0.96))
    sh_r_w = arm.matrix_world @ arm.pose.bones["upper_arm_fk.R"].head
    sh_l_w = arm.matrix_world @ arm.pose.bones["upper_arm_fk.L"].head
    crouch_arm_quats = {
        **_solve_arm_quats(arm, "R", (ear_r_w.x - 0.048, ear_r_w.y - 0.022, ear_r_w.z - 0.012), (sh_r_w.x - 0.24, sh_r_w.y - 0.24, sh_r_w.z - 0.22)),
        **_solve_arm_quats(arm, "L", (ear_l_w.x + 0.048, ear_l_w.y - 0.022, ear_l_w.z - 0.012), (sh_l_w.x + 0.24, sh_l_w.y - 0.24, sh_l_w.z - 0.22)),
    }

    pose_kfs = sorted(set(
        [1, 790, 801, 804, 812, 825, 845, 880, 940, 1033, 1034, 1052, 1072, 1085, 1086, 1096, 1110, 1111, 1314]
        + list(range(1315, 1431, 10)) + [1430, 1431, 1650, 1651]
        + list(range(1656, 1796, 6)) + [1741, 1755, C.TOTAL_FRAMES]
    ))
    for f in pose_kfs:
        ff = float(f)
        dp = C.dummy_drop_pose(ff)
        fl, sw = dp["arm_flail_deg"], dp["sway_roll_deg"]
        dz, cr = C.smoothstep(1651.0, 1694.0, ff), C.smoothstep(1698.0, 1741.0, ff)
        breath = 2.0 * math.sin((ff - 1740.0) * 0.16) * cr
        shake = 4.5 * math.sin((ff - 1742.0) * 0.20) * cr
        in_blast, in_eye, in_ear = (802 <= f <= 1033), (1034 <= f <= 1110), (1315 <= f <= 1430)
        b_u = C.smoothstep(802.0, 816.0, ff) * (1.0 - 0.20 * C.smoothstep(940.0, 1033.0, ff)) if in_blast else 0.0
        a_u = C.smoothstep(1315.0, 1335.0, ff) if in_ear else 0.0
        vib = math.sin(ff * 0.65)

        if in_blast:
            ch_rx, ch_ry, ch_rz = 8.0 * b_u, -6.0 * b_u, -14.0 * b_u
            nk_rx, nk_ry = 4.0 * b_u, 4.0 * b_u
            hd_rx, hd_ry, hd_rz = 6.0 * b_u, 8.0 * b_u, -10.0 * b_u
            jaw_d = C.lerp(6.4, 4.8, C.smoothstep(812.0, 860.0, ff)) * b_u
            sq_v = C.smoothstep(812.0, 836.0, ff) * 0.78
            br_f, br_l, gr_v = 0.80 * sq_v, 0.80 * (1.0 - sq_v) * b_u, 0.58 * b_u
        elif in_eye:
            ch_rx = ch_ry = ch_rz = nk_ry = 0.0
            nk_rx, hd_rx, hd_ry, hd_rz = -1.0, -1.5, 0.6 * vib, -0.5
            if f <= 1085:
                u_o = C.smoothstep(1034.0, 1085.0, ff)
                jaw_d, sq_v, br_f, br_l, gr_v = C.lerp(2.6, 3.4, u_o), C.lerp(0.02, 0.06, u_o), 0.08, 0.58, 0.14
            else:
                u_s = C.smoothstep(1086.0, 1108.0, ff)
                jaw_d, sq_v, br_f, br_l, gr_v = C.lerp(3.4, 5.4, u_s), C.lerp(0.06, 0.72, u_s), C.lerp(0.08, 0.80, u_s), C.lerp(0.58, 0.0, u_s), C.lerp(0.14, 0.68, u_s)
        elif in_ear:
            ch_rx, ch_ry, ch_rz, nk_rx, nk_ry = 4.5 * a_u, 0.0, 0.0, 3.5 * a_u, 0.0
            hd_rx, hd_ry, hd_rz = 4.0 * a_u, -5.0 * a_u + 1.6 * vib, -6.0 * a_u + 1.4 * vib
            jaw_d, sq_v, br_f, br_l, gr_v = 5.0 * a_u, 0.50 * a_u, 0.58 * a_u, 0.0, 0.72 * a_u
        elif f >= 1651:
            ch_rx, ch_ry, ch_rz = C.lerp(8.0 * dz, 26.0 + breath, cr), C.lerp(0.20 * sw, 3.0, cr), C.lerp(0.0, -3.0, cr)
            nk_rx, nk_ry = C.lerp(6.0 * dz, 14.0, cr), C.lerp(-0.18 * sw, shake * 0.4, cr)
            hd_rx, hd_ry, hd_rz = C.lerp(8.0 * dz, 16.0, cr), C.lerp(-0.22 * sw, 4.0 + shake, cr), -3.0 * cr
            jaw_d, sq_v, br_f, br_l, gr_v = C.clamp(6.0 * dz, 0.0, 6.4), 0.76 * dz, 0.84 * dz, 0.0, 0.72 * dz
        else:
            ch_rx = ch_ry = ch_rz = nk_rx = nk_ry = hd_rx = hd_ry = hd_rz = jaw_d = sq_v = br_f = br_l = gr_v = 0.0

        _rot(arm, "chest", ch_rx, ch_ry, ch_rz, f)
        _rot(arm, "neck", nk_rx, nk_ry, 0.0, f)
        _rot(arm, "head", hd_rx, hd_ry, hd_rz, f)
        _rot(arm, "shoulder.L", 0.0, 0.0, 10.0 * b_u + 10.0 * a_u + 14.0 * cr, f)
        _rot(arm, "shoulder.R", 0.0, 0.0, -8.0 * b_u - 10.0 * a_u - 14.0 * cr, f)
        _apply_rigify_expression(arm, f, jaw_d, sq_v, br_f, br_l, gr_v, in_ear=in_ear)

        if in_blast:
            for bn, qv in blast_arm_quats.items():
                pb = arm.pose.bones[bn]; pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", qv.copy(); pb.keyframe_insert("rotation_quaternion", frame=f)
            _rot(arm, "hand_fk.L", -12.0 * b_u, 18.0 * b_u, -10.0 * b_u, f)
            _rot(arm, "hand_fk.R", 14.0 * b_u, -12.0 * b_u, 12.0 * b_u, f)
        elif in_ear:
            for bn, qv in ear_arm_quats.items():
                pb = arm.pose.bones[bn]; pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", qv.copy(); pb.keyframe_insert("rotation_quaternion", frame=f)
            _rot(arm, "hand_fk.L", -8.0, 10.0, 0.0, f)
            _rot(arm, "hand_fk.R", 14.0, 8.0, -18.0, f)
        elif f >= 1704:
            for bn, qv in crouch_arm_quats.items():
                pb = arm.pose.bones[bn]; pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", qv.copy(); pb.keyframe_insert("rotation_quaternion", frame=f)
            _rot(arm, "hand_fk.R", 12.0, 8.0, -16.0, f)
            _rot(arm, "hand_fk.L", 12.0, -8.0, 16.0, f)
        else:
            for bn, rx, ry, rz in (
                ("upper_arm_fk.L", 12.0 + 0.40 * fl, 0.0, -70.0 + 0.35 * abs(fl)),
                ("upper_arm_fk.R", 12.0 - 0.40 * fl, 0.0,  70.0 - 0.35 * abs(fl)),
                ("forearm_fk.L", 18.0 + 28.0 * dz, 0.0, 0.0), ("forearm_fk.R", 18.0 + 28.0 * dz, 0.0, 0.0),
                ("hand_fk.L", 0.0, 0.0, 0.0), ("hand_fk.R", 0.0, 0.0, 0.0),
            ):
                _rot(arm, bn, rx, ry, rz, f)

        # True both-knees-on-floor kneeling drop: knees & combat boot toes planted simultaneously at Z=0.000m!
        for bn, rx, ry, rz in (
            ("thigh_fk.L", C.lerp(-10.0 * dz, -14.0, cr),  4.0 * cr, C.lerp(-6.0 * dz, -10.0, cr)),
            ("thigh_fk.R", C.lerp(-10.0 * dz, -14.0, cr), -4.0 * cr, C.lerp( 6.0 * dz,  10.0, cr)),
            ("shin_fk.L",  C.lerp( 24.0 * dz, 116.0, cr),  0.0, 0.0),
            ("shin_fk.R",  C.lerp( 24.0 * dz, 116.0, cr),  0.0, 0.0),
            ("foot_fk.L",  C.lerp(  6.0 * dz,  48.0, cr),  0.0, 0.0),
            ("foot_fk.R",  C.lerp(  6.0 * dz,  48.0, cr),  0.0, 0.0),
        ):
            _rot(arm, bn, rx, ry, rz, f)
        c_f = 68.0 if in_blast else (28.0 if (in_ear or f >= 1704) else 18.0)
        for sd in ("L", "R"):
            for fn in ("f_index", "f_middle", "f_ring", "f_pinky"):
                _rot(arm, f"{fn}.01_master.{sd}", c_f, 0.0, 0.0, f)
                _rot(arm, f"{fn}.02.{sd}", c_f * 0.85, 0.0, 0.0, f)
                _rot(arm, f"{fn}.03.{sd}", c_f * 0.65, 0.0, 0.0, f)
            _rot(arm, f"thumb.01_master.{sd}", c_f * 0.50, 0.0, 0.0, f)

    SA.set_fcurve_interp(arm, interp="BEZIER", handle_type="AUTO_CLAMPED")
    # Exact per-keyframe grounding across BOTH boots AND knees (pants) onto concrete floor Z = FLOOR_Z (0.000m!)
    dz_1755 = 0.0
    ground_objs = [o for o in contact_objs if o is not None]
    if ground_objs:
        for f in sorted(set([f for f in kfs if f >= 1651] + [1755])):
            bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
            b_min = min(_eval_min_z(o) for o in ground_objs)
            dz = C.FLOOR_Z - b_min
            if f == 1755: dz_1755 = dz
            pivot_root.location.z = pivot_root.location.z + dz
            pivot_root.keyframe_insert("location", index=2, frame=f)
        SA.set_fcurve_interp(pivot_root, interp="LINEAR", data_paths=("location",))
    return dz_1755
