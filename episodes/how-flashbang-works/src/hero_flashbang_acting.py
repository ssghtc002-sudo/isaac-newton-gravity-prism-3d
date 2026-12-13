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


def _apply_rigify_expression(arm: Any, f: int, jaw_deg: float, squint: float, brow_furrow: float, brow_lift: float, grimace: float) -> None:
    """Drive full Rigify face (calibrated preset + brows, upper/lower lids, cheeks, lip corners, jaw <= 9.2 deg)."""
    jaw, sq, gr = C.clamp(jaw_deg, 0.0, 9.2), C.clamp(squint, 0.0, 0.85), C.clamp(grimace, 0.0, 1.0)
    if sq >= 0.45:
        RIK.apply_calibrated_face_preset(arm, "pain_wince", intensity=C.clamp(0.55 + 0.38 * sq, 0.0, 0.92), frame=f, rig_type="rigify")
    elif brow_lift >= 0.35 or jaw >= 3.4:
        RIK.apply_calibrated_face_preset(arm, "shock_gasp", intensity=C.clamp(0.65 + 0.45 * brow_lift, 0.0, 1.20), frame=f, rig_type="rigify")
    else:
        RIK.apply_calibrated_face_preset(arm, "pain_wince", intensity=0.0, frame=f, rig_type="rigify")
    _rot(arm, "jaw_master", jaw, 0.0, 0.0, f)
    lid_t_dz = 0.0032 * brow_lift - 0.0040 * sq
    lid_b_dz = -0.0018 * brow_lift + 0.0030 * sq
    brow_dz = 0.0068 * brow_lift - 0.0058 * brow_furrow
    for s, sgn in (("L", 1.0), ("R", -1.0)):
        for idx in ("001", "002", "003"):
            _loc(arm, f"lid.T.{s}.{idx}", 0.0, 0.0, lid_t_dz, f)
            _loc(arm, f"lid.B.{s}.{idx}", 0.0, 0.0, lid_b_dz, f)
            _loc(arm, f"brow.T.{s}.{idx}", -sgn * 0.0022 * brow_furrow, 0.0, brow_dz, f)
            _loc(arm, f"brow.B.{s}.{idx}", -sgn * 0.0018 * brow_furrow, 0.0, brow_dz * 0.85, f)
        _loc(arm, f"cheek.T.{s}.001", 0.0, -0.0014 * sq, 0.0046 * sq + 0.0016 * gr, f)
        _loc(arm, f"lip_end.{s}.001", sgn * (0.0048 * gr + 0.0022 * (jaw / 9.0)), 0.0028 * gr, -0.0020 * gr, f)
    _loc(arm, "lip.T", 0.0, -0.0005 * gr, 0.0008 * gr, f)
    _loc(arm, "lip.B", 0.0, -0.0007 * gr, -0.0016 * gr, f)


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
                for f, pv in ((1, 1.0), (1033, 0.90), (1034, 0.88), (1055, 1.02), (1072, 1.12), (1095, 1.28), (1110, 1.38), (1111, 1.0), (C.TOTAL_FRAMES, 1.0)):
                    pc.outputs[0].default_value = float(pv)
                    pc.outputs[0].keyframe_insert("default_value", frame=f)
            eg = nt.nodes.get("IrisEmitGain")
            if eg is not None:
                for f, ev in ((1, 0.020), (801, 0.020), (806, 0.045), (1033, 0.020), (1034, 0.026), (1072, 0.036), (1096, 0.14), (1108, 0.34), (1111, 0.020), (C.TOTAL_FRAMES, 0.020)):
                    eg.outputs[0].default_value = float(ev)
                    eg.outputs[0].keyframe_insert("default_value", frame=f)
                continue
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None or "Emission Strength" not in bsdf.inputs or bsdf.inputs["Emission Strength"].is_linked:
                continue
            em_in = bsdf.inputs["Emission Strength"]
            for f, v in ((1, 0.022), (801, 0.022), (806, 0.10), (920, 0.05), (1033, 0.022), (1034, 0.035), (1072, 0.045), (1096, 0.24), (1108, 0.55), (1111, 0.022), (C.TOTAL_FRAMES, 0.022)):
                em_in.default_value = float(v)
                em_in.keyframe_insert("default_value", frame=f)


def _solve_arm_quats(arm: Any, side: str, tgt: tuple[float, float, float], pole: tuple[float, float, float]) -> dict[str, Any]:
    up, lo, hd = f"upper_arm_fk.{side}", f"forearm_fk.{side}", f"hand_fk.{side}"
    q_hist: dict[str, Any] = {}
    RIK.solve_two_bone_ik_world(arm, up, lo, hd, tgt, pole, prev_quats=q_hist)
    return {bn: arm.pose.bones[bn].rotation_quaternion.copy() for bn in (up, lo) if bn in arm.pose.bones}


def animate_character_acting(arm: Any, pivot_root: Any, contact_objs: list[Any]) -> float:
    """Animate full arc: alert -> B3A asymmetric shield flinch -> B3B wide-open eye ECU -> B4A ear-cup -> B4C grounded side-sprawl."""
    RIK.force_rigify_fk_arms(arm)
    kfs = SA.collect_adaptive_keyframes(
        C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=12,
        dense_windows=((800, 860), (1032, 1112), (1314, 1432), (1651, 1785)),
    )
    base_lift = 0.125
    for f in kfs:
        ff = float(f)
        dp = C.dummy_drop_pose(ff)
        drop_u = C.smoothstep(1708.0, 1741.0, ff)
        stag_u = C.smoothstep(1672.0, 1708.0, ff)
        bounce = (0.024 * abs(math.sin(math.pi * 2.0 * C.clamp((ff - 1741.0) / 59.0, 0.0, 1.0))) * math.exp(-5.4 * C.clamp((ff - 1741.0) / 59.0, 0.0, 1.0))) if ff > 1741.0 else 0.0
        recoil_y = 0.055 * C.smoothstep(802.0, 818.0, ff) * (1.0 - C.smoothstep(940.0, 1030.0, ff))
        ear_jolt_x = 0.010 * math.sin((ff - 1315.0) * 0.42) * (1.0 if 1315 <= f <= 1430 else 0.0)
        # True horizontal side-sprawl collapse (rx_d=-90.0 deg) flush on dark crash mat (Z=0.085m)
        loc_x = C.lerp(dp["com_offset"][0] * (1.0 - drop_u) + ear_jolt_x, -0.44, drop_u)
        loc_y = C.lerp(C.DUMMY_STAND_POS[1] + 0.14 * stag_u + recoil_y, 3.36, drop_u)
        loc_z = C.FLOOR_Z + base_lift * drop_u + bounce
        rx_d = -C.lerp(dp["tip_pitch_deg"], 90.0, drop_u) if ff >= 1672.0 else -dp["tip_pitch_deg"]
        ry_d = C.lerp(dp["sway_roll_deg"], 22.0, drop_u) if ff >= 1672.0 else 0.0
        rz_d = C.lerp(-18.0 * stag_u, -124.0, drop_u) if ff >= 1672.0 else 0.0
        pivot_root.location = (loc_x, loc_y, loc_z)
        pivot_root.rotation_euler = Euler((math.radians(rx_d), math.radians(ry_d), math.radians(rz_d)), "XYZ")
        pivot_root.keyframe_insert("location", frame=f)
        pivot_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(pivot_root, interp="LINEAR", data_paths=("location", "rotation_euler"))

    # Standing IK solutions (f=1 standing transform):
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    # (1) f=1378 ear-cup: hand_fk.R lowered forward-below jawline/earlobe so bulky green sleeve clears lower-left third!
    ear_arm_quats = {
        **_solve_arm_quats(arm, "L", (0.115, 1.885, 1.648), (0.34, 1.72, 1.38)),
        **_solve_arm_quats(arm, "R", (-0.106, 1.846, 1.594), (-0.28, 1.86, 1.30)),
    }
    # (2) f=845 true asymmetric tactical shield flinch: left forearm tightly shielding brow/eyes, right arm tucked low across chest!
    blast_arm_quats = {
        **_solve_arm_quats(arm, "L", (-0.022, 1.740, 1.720), (0.28, 1.64, 1.66)),
        **_solve_arm_quats(arm, "R", (0.048, 1.728, 1.380), (-0.24, 1.78, 1.32)),
    }

    # (3) f=1755 LYING-POSE IK: solve right ear-clutching arm & left mat-bracing arm cleanly IN LYING POSE!
    bpy.context.scene.frame_set(1755)
    _set_rot_now(arm, "chest", 10.0, -12.0, 16.0)
    _set_rot_now(arm, "neck", 8.0, -10.0, 4.0)
    _set_rot_now(arm, "head", 10.0, -12.0, 8.0)
    _set_rot_now(arm, "shoulder.R", 0.0, 0.0, -10.0)
    _set_rot_now(arm, "shoulder.L", 0.0, 0.0, 6.0)
    bpy.context.view_layer.update()
    ear_r_w = (arm.matrix_world @ arm.pose.bones["ear.R"].head) if "ear.R" in arm.pose.bones else Vector((-0.02, 2.38, 0.22))
    sh_r_w = arm.matrix_world @ arm.pose.bones["upper_arm_fk.R"].head
    sh_l_w = arm.matrix_world @ arm.pose.bones["upper_arm_fk.L"].head
    lying_r_tgt = (ear_r_w.x - 0.032, ear_r_w.y - 0.028, max(C.MAT_TOP_Z + 0.06, ear_r_w.z + 0.012))
    lying_r_pole = (sh_r_w.x - 0.14, sh_r_w.y - 0.26, C.MAT_TOP_Z + 0.12)
    lying_l_tgt = (sh_l_w.x - 0.24, sh_l_w.y - 0.28, C.MAT_TOP_Z + 0.032)
    lying_l_pole = (sh_l_w.x + 0.20, sh_l_w.y - 0.18, C.MAT_TOP_Z + 0.040)
    lying_arm_quats = {
        **_solve_arm_quats(arm, "R", lying_r_tgt, lying_r_pole),
        **_solve_arm_quats(arm, "L", lying_l_tgt, lying_l_pole),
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
        dz, sup = C.smoothstep(1651.0, 1688.0, ff), C.smoothstep(1714.0, 1744.0, ff)
        breath = 1.8 * math.sin((ff - 1740.0) * 0.14) * sup
        shake = 5.0 * math.sin((ff - 1742.0) * 0.22) * sup
        in_blast, in_eye, in_ear = (802 <= f <= 1033), (1034 <= f <= 1110), (1315 <= f <= 1430)
        b_u = C.smoothstep(802.0, 816.0, ff) * (1.0 - 0.20 * C.smoothstep(940.0, 1033.0, ff)) if in_blast else 0.0
        a_u = C.smoothstep(1315.0, 1335.0, ff) if in_ear else 0.0
        vib = math.sin(ff * 0.65)

        if in_blast:
            ch_rx, ch_ry, ch_rz = -10.0 * b_u, -8.0 * b_u, -16.0 * b_u
            nk_rx, nk_ry = -5.0 * b_u, 5.0 * b_u
            hd_rx, hd_ry, hd_rz = -9.0 * b_u, 9.0 * b_u, -12.0 * b_u
            jaw_d = C.lerp(6.4, 4.8, C.smoothstep(812.0, 860.0, ff)) * b_u
            sq_v = C.smoothstep(812.0, 836.0, ff) * 0.78
            br_f, br_l, gr_v = 0.80 * sq_v, 0.80 * (1.0 - sq_v) * b_u, 0.58 * b_u
        elif in_eye:
            ch_rx = ch_ry = ch_rz = nk_ry = 0.0
            nk_rx, hd_rx, hd_ry, hd_rz = -1.0, -1.5, 0.6 * vib, -0.5
            if f <= 1085:
                u_o = C.smoothstep(1034.0, 1085.0, ff)
                jaw_d, sq_v, br_f, br_l, gr_v = C.lerp(3.4, 4.2, u_o), C.lerp(0.04, 0.10, u_o), 0.10, 0.82, 0.18
            else:
                u_s = C.smoothstep(1086.0, 1108.0, ff)
                jaw_d, sq_v, br_f, br_l, gr_v = C.lerp(4.2, 5.8, u_s), C.lerp(0.10, 0.76, u_s), C.lerp(0.10, 0.82, u_s), C.lerp(0.82, 0.0, u_s), C.lerp(0.18, 0.72, u_s)
        elif in_ear:
            ch_rx, ch_ry, ch_rz, nk_rx, nk_ry = 4.5 * a_u, 0.0, 0.0, 3.5 * a_u, 0.0
            hd_rx, hd_ry, hd_rz = 4.0 * a_u, -5.0 * a_u + 1.6 * vib, -6.0 * a_u + 1.4 * vib
            jaw_d, sq_v, br_f, br_l, gr_v = 6.8 * a_u, 0.72 * a_u, 0.88 * a_u, 0.0, 0.76 * a_u
        elif f >= 1651:
            ch_rx, ch_ry, ch_rz = C.lerp(-4.0 * dz, 10.0 + breath, sup), C.lerp(0.35 * sw, -12.0, sup), C.lerp(0.0, 16.0, sup)
            nk_rx, nk_ry = C.lerp(-6.0 * dz, 8.0, sup), C.lerp(-0.30 * sw, -10.0 + shake * 0.5, sup)
            hd_rx, hd_ry, hd_rz = C.lerp(-10.0 * dz, 10.0, sup), C.lerp(-0.40 * sw, -12.0 + shake, sup), 8.0 * sup
            jaw_d, sq_v, br_f, br_l, gr_v = C.clamp(6.4 * dz, 0.0, 6.8), 0.72 * dz, 0.78 * dz, 0.0, 0.68 * dz
        else:
            ch_rx = ch_ry = ch_rz = nk_rx = nk_ry = hd_rx = hd_ry = hd_rz = jaw_d = sq_v = br_f = br_l = gr_v = 0.0

        _rot(arm, "chest", ch_rx, ch_ry, ch_rz, f)
        _rot(arm, "neck", nk_rx, nk_ry, 4.0 * sup, f)
        _rot(arm, "head", hd_rx, hd_ry, hd_rz, f)
        _rot(arm, "shoulder.L", 0.0, 0.0, 14.0 * b_u + 10.0 * a_u + 6.0 * sup, f)
        _rot(arm, "shoulder.R", 0.0, 0.0, -8.0 * b_u - 10.0 * a_u - 10.0 * sup, f)
        _apply_rigify_expression(arm, f, jaw_d, sq_v, br_f, br_l, gr_v)

        if in_blast:
            for bn, qv in blast_arm_quats.items():
                pb = arm.pose.bones[bn]
                pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", qv.copy()
                pb.keyframe_insert("rotation_quaternion", frame=f)
            _rot(arm, "hand_fk.L", -12.0 * b_u, 18.0 * b_u, -10.0 * b_u, f)
            _rot(arm, "hand_fk.R", 14.0 * b_u, -12.0 * b_u, 12.0 * b_u, f)
        elif in_ear:
            for bn, qv in ear_arm_quats.items():
                pb = arm.pose.bones[bn]
                pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", qv.copy()
                pb.keyframe_insert("rotation_quaternion", frame=f)
            _rot(arm, "hand_fk.L", -12.0, 14.0, 0.0, f)
            _rot(arm, "hand_fk.R", 26.0, 12.0, -28.0, f)
        elif f >= 1720:
            for bn, qv in lying_arm_quats.items():
                pb = arm.pose.bones[bn]
                pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", qv.copy()
                pb.keyframe_insert("rotation_quaternion", frame=f)
            _rot(arm, "hand_fk.R", 16.0, 10.0, -18.0, f)
            _rot(arm, "hand_fk.L", -10.0, 8.0, 6.0, f)
        else:
            for bn, rx, ry, rz in (
                ("upper_arm_fk.L", 12.0 + 0.50 * fl, 0.0, -70.0 + 0.40 * abs(fl)),
                ("upper_arm_fk.R", 12.0 - 0.50 * fl, 0.0,  70.0 - 0.40 * abs(fl)),
                ("forearm_fk.L", 18.0 + 22.0 * dz, 0.0, 0.0),
                ("forearm_fk.R", 18.0 + 22.0 * dz, 0.0, 0.0),
                ("hand_fk.L", 0.0, 0.0, 0.0), ("hand_fk.R", 0.0, 0.0, 0.0),
            ):
                _rot(arm, bn, rx, ry, rz, f)

        # Asymmetric collapsed bent legs resting flush on mat (-rx = hip fwd, +rx = knee bend, -rz = L abd)
        for bn, rx, ry, rz in (
            ("thigh_fk.L", C.lerp(-8.0 * dz, -38.0, sup),   8.0 * sup, C.lerp(-6.0 * dz, -14.0, sup)),
            ("thigh_fk.R", C.lerp(-10.0 * dz, -58.0, sup), -10.0 * sup, C.lerp( 6.0 * dz, -12.0, sup)),
            ("shin_fk.L",  C.lerp(14.0 * dz,  52.0, sup), 0.0, 0.0),
            ("shin_fk.R",  C.lerp(18.0 * dz,  78.0, sup), 0.0, 0.0),
            ("foot_fk.L",  22.0 * sup, -6.0 * sup, -6.0 * sup),
            ("foot_fk.R",  26.0 * sup,  6.0 * sup,  6.0 * sup),
        ):
            _rot(arm, bn, rx, ry, rz, f)
        c_f = 68.0 if in_blast else (48.0 if (in_ear or f >= 1720) else 18.0)
        for sd in ("L", "R"):
            for fn in ("f_index", "f_middle", "f_ring", "f_pinky"):
                _rot(arm, f"{fn}.01_master.{sd}", c_f, 0.0, 0.0, f)
                _rot(arm, f"{fn}.02.{sd}", c_f * 0.85, 0.0, 0.0, f)
                _rot(arm, f"{fn}.03.{sd}", c_f * 0.65, 0.0, 0.0, f)
            _rot(arm, f"thumb.01_master.{sd}", c_f * 0.55, 0.0, 0.0, f)

    SA.set_fcurve_interp(arm, interp="BEZIER", handle_type="AUTO_CLAMPED")
    bpy.context.scene.frame_set(1755)
    bpy.context.view_layer.update()
    dz_fix = (C.MAT_TOP_Z - 0.004) - min(_eval_min_z(o) for o in contact_objs if o is not None)
    if abs(dz_fix) > 0.002:
        for f in kfs:
            ff = float(f)
            drop_u = C.smoothstep(1708.0, 1741.0, ff)
            bounce = (0.024 * abs(math.sin(math.pi * 2.0 * C.clamp((ff - 1741.0) / 59.0, 0.0, 1.0))) * math.exp(-5.4 * C.clamp((ff - 1741.0) / 59.0, 0.0, 1.0))) if ff > 1741.0 else 0.0
            pivot_root.location.z = C.FLOOR_Z + (base_lift + dz_fix) * drop_u + bounce
            pivot_root.keyframe_insert("location", index=2, frame=f)
    return dz_fix
