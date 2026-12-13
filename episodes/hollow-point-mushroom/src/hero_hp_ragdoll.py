"""hero_hp_ragdoll.py — Beat-4 Grounded Comedic Ragdoll, Floor Dust Puffs & Contact Snap (R14)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hollowpoint_contract as C
import hollowpoint_mat_vfx as MVFX
import studio_animation as SA
import studio_rig_ik as RIK

KNEE_R_BEND, FINGER_CURL_SIGN, GROUND_EPS = 0.09, 1.0, 0.002  # R-knee bend (m, local y), finger curl sign, floor contact gap (m)
_YAW_R = math.radians(C.ACTOR_YAW_DEG)
_BACK_W = Vector((-math.sin(_YAW_R), math.cos(_YAW_R), 0.0))
_LEFT_W = Vector((math.cos(_YAW_R), math.sin(_YAW_R), 0.0))


def _set_rot(arm: Any, bname: str, rx: float, ry: float, rz: float, frame: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is None:
        return
    eul = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
    if pb.rotation_mode == "QUATERNION":
        pb.rotation_quaternion = eul.to_quaternion(); pb.keyframe_insert("rotation_quaternion", frame=frame)
    else:
        pb.rotation_euler = eul; pb.keyframe_insert("rotation_euler", frame=frame)


def _set_loc(arm: Any, bname: str, loc: tuple[float, float, float], frame: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is not None:
        pb.location = loc; pb.keyframe_insert("location", frame=frame)


def _set_char_loc(arm: Any, bname: str, dx: float, dy: float, dz: float, frame: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is not None:
        pb.location = arm.data.bones[bname].matrix_local.to_3x3().inverted() @ Vector((dx, dy, dz))
        pb.keyframe_insert("location", frame=frame)


def lock_object_to_thorax_bone(obj: Any, arm: Any, ref_frame: int = 540, bone_name: str = "DEF-spine.004") -> None:
    """Rigidly bone-parent `obj` to actor's thoracic bone preserving exact `ref_frame` Beat-3 world transform."""
    pb = arm.pose.bones.get(bone_name)
    if pb is None or obj is None:
        return
    bpy.context.scene.frame_set(ref_frame); bpy.context.view_layer.update()
    orig_mw = obj.matrix_world.copy()
    parent_world = (arm.matrix_world @ pb.matrix) @ Matrix.Translation((0.0, pb.bone.length, 0.0))
    obj.parent, obj.parent_type, obj.parent_bone = arm, "BONE", bone_name
    obj.matrix_parent_inverse, obj.matrix_basis = Matrix.Identity(4), parent_world.inverted() @ orig_mw
    bpy.context.view_layer.update()


def _eval_part_min_z(arm: Any, meshes: list[Any], deps: Any, shoes_only: bool = False) -> dict[str, float]:
    """Evaluate exact world minZ of pelvis, upper_back, shoe_L, shoe_R, hand_L, hand_R and overall actor."""
    suit = next((o for o in meshes if o and "suit" in o.name.lower()), None)
    body = next((o for o in meshes if o and o.name.lower() == "human"), None)
    shoe = next((o for o in meshes if o and "shoe" in o.name.lower()), None)
    out = {"pelvis": 9.0, "back": 9.0, "shoe_L": 9.0, "shoe_R": 9.0, "hand_L": 9.0, "hand_R": 9.0, "head": 9.0, "all": 9.0}
    def _scan(obj: Any, checks: tuple[tuple[str, Vector, float], ...], split_lr: tuple[Vector, Vector] | None = None) -> None:
        if obj is None:
            return
        eo = obj.evaluated_get(deps); me, mw = eo.to_mesh(), eo.matrix_world
        for v in me.vertices:
            wp = mw @ v.co
            if wp.z < out["all"]:
                out["all"] = wp.z
            if split_lr is not None:
                k = "shoe_L" if (wp - split_lr[0]).length < (wp - split_lr[1]).length else "shoe_R"
                if wp.z < out[k]:
                    out[k] = wp.z
            for k, bp, rad in checks:
                if (wp - bp).length < rad and wp.z < out[k]:
                    out[k] = wp.z
        eo.to_mesh_clear()
    if shoes_only:
        suit = body = None
    _scan(suit, (("pelvis", arm.matrix_world @ arm.pose.bones["DEF-spine"].head, 0.22), ("back", arm.matrix_world @ arm.pose.bones["DEF-spine.003"].head, 0.24)))
    _scan(shoe, (), split_lr=(arm.matrix_world @ arm.pose.bones["DEF-foot.L"].head, arm.matrix_world @ arm.pose.bones["DEF-foot.R"].head))
    _scan(body, (("hand_L", arm.matrix_world @ arm.pose.bones["DEF-hand.L"].head, 0.16), ("hand_R", arm.matrix_world @ arm.pose.bones["DEF-hand.R"].head, 0.16), ("head", arm.matrix_world @ ((arm.pose.bones["DEF-spine.006"].head + arm.pose.bones["DEF-spine.006"].tail) * 0.5), 0.115)))
    return out


def _pose_ragdoll_frame(arm: Any, f: int, prev_q: dict[str, Any], corr: tuple[float, ...] = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)) -> None:
    """3-phase comedic collapse: natural 38-52 deg recoil (830) -> asymmetric tumble (885..915) -> Z=0.0 sprawl (915..960)."""
    z_c, fz_l, fz_r, hz_l, hz_r, hd = corr  # hd = head/neck pitch correction (deg) so the skull rests on the floor
    ff = float(f)
    u_shk = C.smoothstep(774.0, 840.0, ff)
    u_b4 = C.smoothstep(792.0, 822.0, ff)
    t_f = C.clamp((ff - 840.0) / 75.0, 0.0, 1.0)
    u_drop, u_tip, u_gnd = t_f ** 1.72, t_f ** 1.95, C.smoothstep(900.0, 915.0, ff)
    u_asym = math.sin(math.pi * C.clamp((ff - 842.0) / 73.0, 0.0, 1.0))
    u_lag = math.sin(math.pi * C.clamp((ff - 850.0) / 68.0, 0.0, 1.0))
    dt_b = max(0.0, ff - 915.0)
    bounce = 0.022 * math.exp(-dt_b / 5.5) * math.sin(min(dt_b * 0.42, 2.0 * math.pi)) if 915.0 <= ff <= 936.0 else 0.0

    rec0 = C.actor_recoil_t(760.0)
    ty = 0.020 * rec0 + 0.165 * (u_shk ** 1.35) + 0.425 * (t_f ** 1.15)
    tz = -0.011 * rec0 - 0.045 * (u_shk ** 1.50) - 0.785 * u_drop + bounce + z_c * u_gnd
    t_rx = (-2.5 - 3.8 * rec0) - 14.5 * u_shk - 70.3 * u_tip + 3.0 * (bounce / 0.022)
    _set_loc(arm, "torso", (0.015 * u_tip, ty, tz), f)
    _set_rot(arm, "torso", t_rx, 3.0 * u_shk + 5.0 * u_asym + 3.5 * u_tip, (6.0 + 2.8 * rec0) + 6.0 * u_shk + 6.0 * u_asym - 6.0 * u_tip, f)
    # Break symmetry @ f=885..915: +14 deg pelvis yaw twist with chest counter-twist!
    _set_rot(arm, "hips", 4.0 * u_shk + 2.0 * u_gnd, -4.0 * u_asym - 2.0 * u_gnd, 14.0 * u_asym + 3.0 * u_gnd, f)
    _set_rot(arm, "chest", (3.0 - 11.5 * rec0) - 8.5 * u_shk * (1.0 - 0.85 * u_gnd) + 3.5 * u_gnd, 2.0 * u_shk * (1.0 - u_gnd) - 5.0 * u_asym, (-5.0 + 7.0 * rec0) * (1.0 - 0.6 * u_gnd) - 8.0 * u_asym, f)
    _set_rot(arm, "spine_fk.003", (2.0 - 5.5 * rec0) * (1.0 - 0.8 * u_gnd), -3.0 * u_asym, -4.0 * u_asym, f)
    u_flat = C.smoothstep(900.0, 922.0, ff)

    # Head tilted back-right with ~8f neck lag during tumble
    whip = math.sin(math.pi * t_f)
    _set_rot(arm, "neck", (2.0 - 9.5 * rec0) - 7.0 * u_shk + 16.0 * whip + 10.0 * u_lag + (14.0 + 0.45 * hd) * u_gnd, 6.0 * u_lag + 4.0 * u_gnd, -4.0 + 4.5 * rec0 + 8.0 * u_lag + 8.0 * u_gnd, f)
    _set_rot(arm, "head", (3.0 - 14.5 * rec0) - 8.0 * u_shk + 18.0 * whip + 16.0 * u_lag + (22.0 + 0.55 * hd) * u_gnd - 4.0 * (bounce / 0.022), (-3.5 * rec0) + 6.0 * u_shk + 14.0 * u_lag + 9.0 * u_gnd, (-12.0 + 6.5 * rec0) + 8.0 * u_shk + 18.0 * u_lag + 22.0 * u_gnd, f)
    # Scapulohumeral clavicle elevation coupled with arm abduction -> relaxes heavily onto floor on f=920..960
    elev_l = -6.0 - 8.0 * rec0 + (18.5 + 4.5 * u_asym) * u_b4 - 4.0 * u_gnd - 9.0 * u_flat
    elev_r = -3.0 - 7.0 * rec0 + (19.5 + 8.5 * u_asym) * u_b4 - 4.0 * u_gnd - 6.0 * u_flat
    _set_rot(arm, "shoulder.L", elev_l, 0.0, -18.0 - 12.0 * rec0 + 24.0 * u_b4 + 6.0 * u_gnd - 8.0 * u_flat, f)
    _set_rot(arm, "shoulder.R", elev_r, 0.0, 6.0 + 10.0 * rec0 - 18.0 * u_b4 - 6.0 * u_gnd + 6.0 * u_flat, f)

    # Asymmetric knee buckle @ f=885..915 (right knee high, left trails low) -> relaxed supine heels-down KO @ f=915..960
    u_kick = math.sin(math.pi * C.clamp((ff - 846.0) / 69.0, 0.0, 1.0))
    _set_loc(arm, "foot_ik.L", (0.12 * u_tip, -0.20 * u_tip, 0.025 * u_kick + 0.015 * u_gnd + fz_l), f)
    _set_rot(arm, "foot_ik.L", -10.0 * u_kick - 40.0 * u_gnd, -10.0 * u_gnd, 20.0 * u_gnd, f)
    _set_loc(arm, "foot_ik.R", (-0.14 * u_tip, -0.14 * u_tip + KNEE_R_BEND * u_gnd, 0.285 * u_kick + 0.015 * u_gnd + fz_r * u_gnd), f)
    _set_rot(arm, "foot_ik.R", -32.0 * u_kick - 38.0 * u_gnd, 12.0 * u_gnd, -22.0 * u_gnd, f)
    _set_loc(arm, "thigh_ik_target.L", (0.16 * u_tip + 0.04 * u_kick, -0.18 * u_tip, -0.34 * u_tip - 0.18 * u_kick), f)
    _set_loc(arm, "thigh_ik_target.R", (-0.20 * u_tip, -0.14 * u_tip, -0.22 * u_tip + 0.28 * u_kick), f)
    bpy.context.view_layer.update()

    # Natural recoil @ f=830 -> asymmetric tumble @ f=895 -> heavy floor-collapsed supine arms @ f=920..960 (0 inverted-V elbow!)
    sh_l, sh_r = arm.matrix_world @ arm.pose.bones["upper_arm_fk.L"].head, arm.matrix_world @ arm.pose.bones["upper_arm_fk.R"].head
    lh_mid = sh_l + _LEFT_W * (0.20 * (1.0 - 0.25 * (1.0 - u_gnd)) + 0.10 * u_gnd) + _BACK_W * (-0.06 * u_b4 * (1.0 - u_gnd) - 0.10 * u_asym + 0.06 * u_gnd) + Vector((0.0, 0.0, (-0.30 - 0.20 * u_asym) * (1.0 - u_gnd)))
    lh_flat = Vector((sh_l.x, sh_l.y, 0.0)) + _LEFT_W * 0.34 - _BACK_W * 0.34 + Vector((0.0, 0.0, 0.072 + hz_l + 0.35 * bounce))
    lh_loc = lh_mid.lerp(lh_flat, u_flat); lh_loc.z = max(0.004, C.lerp(lh_loc.z, 0.072 + hz_l + 0.35 * bounce, u_gnd))
    lp_mid = sh_l + _LEFT_W * 0.22 + _BACK_W * (0.20 - 0.08 * u_gnd) + Vector((0.0, 0.0, (-0.18 - 0.08 * u_asym) * (1.0 - u_gnd) + 0.04))
    lp_flat = Vector((sh_l.x, sh_l.y, 0.030)) + _LEFT_W * 0.44 - _BACK_W * 0.08
    lp_loc = lp_mid.lerp(lp_flat, u_flat)
    rh_mid = sh_r - _LEFT_W * (0.26 * (1.0 - 0.30 * (1.0 - u_gnd)) + 0.08 * u_gnd) + _BACK_W * (0.04 * u_b4 + 0.14 * u_asym + 0.08 * u_gnd) + Vector((0.0, 0.0, (-0.26 + 0.44 * u_asym) * (1.0 - u_gnd)))
    rh_flat = Vector((sh_r.x, sh_r.y, 0.0)) - _LEFT_W * 0.36 + _BACK_W * 0.28 + Vector((0.0, 0.0, 0.072 + hz_r + 0.35 * bounce))
    rh_loc = rh_mid.lerp(rh_flat, u_flat); rh_loc.z = max(0.004, C.lerp(rh_loc.z, 0.072 + hz_r + 0.35 * bounce, u_gnd))
    rp_mid = sh_r - _LEFT_W * 0.30 + _BACK_W * (0.24 + 0.06 * u_asym) + Vector((0.0, 0.0, (-0.14 + 0.24 * u_asym) * (1.0 - u_gnd) + 0.04))
    rp_flat = Vector((sh_r.x, sh_r.y, 0.045)) - _LEFT_W * 0.44 + _BACK_W * 0.06
    rp_loc = rp_mid.lerp(rp_flat, u_flat)
    RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.L", "forearm_fk.L", "hand_fk.L", tuple(lh_loc), tuple(lp_loc), prev_quats=prev_q, frame=f)
    RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.R", "forearm_fk.R", "hand_fk.R", tuple(rh_loc), tuple(rp_loc), prev_quats=prev_q, frame=f)
    _set_rot(arm, "hand_fk.L", -3.0 * (u_gnd - u_flat), 0.0, 6.0 * u_gnd, f); _set_rot(arm, "hand_fk.R", -3.0 * (u_gnd - u_flat), 0.0, -6.0 * u_gnd, f)
    for side, amp in (("L", 1.0), ("R", 1.55)):  # asymmetric relaxed finger curl (R hand curled tighter) once on floor
        for fi, fn in enumerate(("index", "middle", "ring", "pinky")):
            for seg in (1, 2, 3):
                _set_rot(arm, f"f_{fn}.0{seg}.{side}", FINGER_CURL_SIGN * (10.0 + 6.0 * fi + 4.0 * seg) * amp * u_flat, 0.0, 0.0, f)
        _set_rot(arm, f"thumb.0{2}.{side}", FINGER_CURL_SIGN * 14.0 * amp * u_flat, 0.0, 0.0, f)

    u_gasp = C.smoothstep(772.0, 822.0, ff)
    RIK.apply_calibrated_face_preset(arm, "shock_gasp", intensity=1.08 * u_gasp, frame=f, rig_type="rigify")
    pb_j = arm.pose.bones.get("jaw_master")
    if pb_j is not None:
        pb_j.rotation_mode, pb_j.rotation_euler = "XYZ", (math.radians(min(9.8, C.lerp(4.4, 9.6, u_gasp) - 1.8 * u_gnd)), 0.0, 0.0)
        pb_j.keyframe_insert("rotation_euler", frame=f)
    _set_char_loc(arm, "lid.T.L.002", 0.0, 0.0, 0.0036 * u_gasp + 0.0014 * u_gnd, f); _set_char_loc(arm, "lid.T.R.002", 0.0, 0.0, 0.0036 * u_gasp + 0.0008 * u_gnd, f)
    _set_char_loc(arm, "eye.L", -0.005 * u_gnd, 0.0, 0.011 * u_gnd, f); _set_char_loc(arm, "eye.R", 0.006 * u_gnd, 0.0, 0.013 * u_gnd, f)


def animate_beat4_ragdoll(arm: Any, meshes: list[Any], prev_q: dict[str, Any]) -> None:
    """Bake Beat-4 collapse (f=760..960) with individual auto-calibrated Z=0.0 grounding for torso, shoes & hands."""
    for f0 in (1, 759):
        for bn in ("hips", "foot_ik.L", "foot_ik.R", "thigh_ik_target.L", "thigh_ik_target.R", "eye.L", "eye.R", "hand_fk.L", "hand_fk.R"):
            _set_loc(arm, bn, (0.0, 0.0, 0.0), f0); _set_rot(arm, bn, 0.0, 0.0, 0.0, f0)
    kfs = (768, 785, 805, 822, 830, 845, 862, 878, 895, 906, 915, 922, 930, 938, 945, 954, C.TOTAL_FRAMES)
    for f in kfs:
        _pose_ragdoll_frame(arm, f, prev_q)
    deps, corr, ge = bpy.context.evaluated_depsgraph_get(), [0.0, 0.0, 0.0, 0.0, 0.0, 0.0], C.FLOOR_Z + GROUND_EPS
    hz_prev, hd_prev = (None, 0.0), 0.0
    for it in range(8):
        bpy.context.scene.frame_set(945); bpy.context.view_layer.update(); deps.update()
        zs = _eval_part_min_z(arm, meshes, deps)
        corr[0] += (ge + 0.001) - min(zs["pelvis"], zs["back"])
        corr[1] += ge - zs["shoe_L"]; corr[2] += ge - zs["shoe_R"]
        corr[3] += 0.90 * ((ge + 0.012) - zs["hand_L"]); corr[4] += 0.90 * ((ge + 0.012) - zs["hand_R"])
        if it >= 1:  # secant solve of head pitch: skull-centre sphere (r=0.115) min-Z -> floor contact
            dz = zs["head"] - hz_prev[1]
            if abs(corr[5] - hd_prev) > 1e-6 and abs(dz) > 1e-5:
                slope = dz / (corr[5] - hd_prev)
                hd_new = corr[5] + max(-18.0, min(18.0, (ge + 0.004 - zs["head"]) / slope)) if abs(slope) > 2e-4 else corr[5]
            else:
                hd_new = corr[5] - 6.0 * (1 if zs["head"] > ge + 0.01 else 0)
        else:
            hd_new = corr[5] - 8.0
        hz_prev, hd_prev, corr[5] = (None, zs["head"]), corr[5], max(-45.0, min(25.0, hd_new))
        for f in kfs:
            if f >= 895:
                _pose_ragdoll_frame(arm, f, prev_q, corr=tuple(corr))
    # Left heel-drag contact: per-keyframe snap of the planted left shoe to the floor through the whole collapse (f=862..915)
    snap_l = {f: corr[1] for f in kfs if f >= 915}
    for f in (f for f in kfs if 862 <= f < 915):
        sl = 0.0
        for _ in range(3):
            _pose_ragdoll_frame(arm, f, prev_q, corr=(corr[0], sl, corr[2], corr[3], corr[4], corr[5]))
            bpy.context.scene.frame_set(f); bpy.context.view_layer.update(); deps.update()
            sl += ge - _eval_part_min_z(arm, meshes, deps, shoes_only=True)["shoe_L"]
        snap_l[f] = sl = max(-0.30, min(0.30, sl))
    for f in kfs:
        if f >= 862:
            _pose_ragdoll_frame(arm, f, prev_q, corr=(corr[0], snap_l.get(f, 0.0), corr[2], corr[3], corr[4], corr[5]))
    bpy.context.scene.frame_set(945); bpy.context.view_layer.update(); deps.update()
    zf = _eval_part_min_z(arm, meshes, deps)
    print(f"[Ragdoll] V4.4 f=945 grounded: pelv={zf['pelvis']:+.4f} back={zf['back']:+.4f} shoeL={zf['shoe_L']:+.4f} shoeR={zf['shoe_R']:+.4f} handL={zf['hand_L']:+.4f} handR={zf['hand_R']:+.4f} head={zf['head']:+.4f} corr={[round(c, 4) for c in corr]} | L-drag snap={ {k: round(v, 3) for k, v in snap_l.items() if k < 915} }", flush=True)


def _build_kinetic_ripple_mat(hero: Any) -> Any:
    """Subtle translucent AgX amber-red kinetic energy shock ripple (ZERO Voronoi)."""
    mat, nt, out = MVFX.new_mat("Mat_HP_Kinetic_Dump_Ripple")
    val = nt.nodes.new("ShaderNodeValue"); val.name = val.label = "RippleAlpha"; val.outputs[0].default_value = 0.0
    turb = MVFX.domain_warped_noise(nt, MVFX.obj_vec(nt, hero), 32.0, 0.016, 68.0, detail=6.0, rough=0.60, dist=1.15)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.44
    fres = MVFX.math_n(nt, "POWER", lw.outputs["Facing"], v1=2.6, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MVFX.mix_n(nt, "RGBA", MVFX.map_range(nt, turb, 0.25, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (0.58, 0.04, 0.01, 1.0), (0.98, 0.26, 0.03, 1.0)), em.inputs["Color"])
    nt.links.new(MVFX.math_n(nt, "MULTIPLY", val.outputs[0], MVFX.map_range(nt, fres, 0.0, 1.0, 0.45, 2.40)), em.inputs["Strength"])
    vis = MVFX.math_n(nt, "MULTIPLY", val.outputs[0], MVFX.math_n(nt, "MULTIPLY", fres, MVFX.map_range(nt, turb, 0.22, 0.82, 0.35, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"); tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for s, d in ((vis, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(s, d)
    MVFX.shadow_bypass(nt, mx.outputs["Shader"], out); return mat


def _build_floor_puff_mat() -> Any:
    """Soft spherical-gradient concrete dust mist: `Gradient(SPHERICAL)^2.8`, cool-grey `(0.58,0.56,0.54)`, opacity <= 0.16."""
    mat, nt, out = MVFX.new_mat("Mat_HP_Ragdoll_FloorPuff")
    val = nt.nodes.new("ShaderNodeValue"); val.name = val.label = "PuffAlpha"; val.outputs[0].default_value = 0.0
    tc, grad = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexGradient"); grad.gradient_type = "SPHERICAL"
    nt.links.new(tc.outputs["Object"], grad.inputs["Vector"])
    sph = MVFX.math_n(nt, "POWER", grad.outputs["Fac"], v1=2.8, clamp=True)
    wisp = MVFX.map_range(nt, MVFX.noise(nt, tc.outputs["Object"], 2.8, detail=3.0, rough=0.50).outputs["Fac"], 0.22, 0.82, 0.58, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.45
    edge = MVFX.math_n(nt, "POWER", MVFX.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.35, clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    MVFX.set_bsdf(bsdf, ((("Base Color",), (0.58, 0.56, 0.54, 1.0)), (("Roughness",), 0.98), (("Specular IOR Level",), 0.02), (("Emission Color", "Emission"), (0.58, 0.56, 0.54, 1.0)), (("Emission Strength",), 0.04)))
    vis = MVFX.math_n(nt, "MULTIPLY", MVFX.math_n(nt, "MULTIPLY", val.outputs[0], v1=0.155, clamp=True), MVFX.math_n(nt, "MULTIPLY", sph, MVFX.math_n(nt, "MULTIPLY", wisp, edge, clamp=True), clamp=True), clamp=True)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"); tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for s, d in ((vis, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (bsdf.outputs["BSDF"], mx.inputs[2])):
        nt.links.new(s, d)
    MVFX.shadow_bypass(nt, mx.outputs["Shader"], out); return mat


def _mk_mesh_obj(name: str, bm: Any, mat: Any, col: Any, parent: Any) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for fc in bm.faces:
        fc.smooth = True
    mesh = bpy.data.meshes.new(f"{name}_Mesh"); mesh.materials.append(mat); bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh); obj.parent, obj.visible_shadow = parent, False; col.objects.link(obj); return obj


def build_beat4_vfx(col: Any, xray_root: Any, hero_parent: Any, arm: Any = None) -> dict[str, Any]:
    """Thoracic kinetic dump ripples (ending @ f=814) + 6 soft feathered concrete mist plumes strictly behind torso perimeter."""
    tf, ripples, puffs = C.TOTAL_FRAMES, [], []
    bpy.context.scene.frame_set(540); bpy.context.view_layer.update()
    stop_local = xray_root.matrix_world.inverted() @ Vector((C.BULLET_STOP_X - 0.010, C.BORE_Y, C.BORE_Z))
    for idx, (f0, f1, r_max) in enumerate(((756, 808, 0.082), (772, 814, 0.088))):
        mat_r = _build_kinetic_ripple_mat(hero_parent); mat_r.name = f"Mat_HP_Kinetic_Dump_Ripple_{idx}"
        val_r, bm = mat_r.node_tree.nodes.get("RippleAlpha"), bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * 0.92, v.co.y * 0.72, v.co.z * 1.05))
        ro = _mk_mesh_obj(f"VFX_Kinetic_Dump_Ripple_{idx}", bm, mat_r, col, xray_root)
        ro.location = tuple(stop_local)
        for f in range(f0, f1 + 1, 4):
            u = C.clamp((f - f0) / float(f1 - f0), 0.0, 1.0)
            rad = C.lerp(0.018, r_max, 1.0 - (1.0 - u) ** 2.2)
            ro.scale = (rad, rad, rad); ro.keyframe_insert("scale", frame=f)
            val_r.outputs[0].default_value = 0.44 * C.smoothstep(0.0, 0.16, u) * (1.0 - C.smoothstep(0.45, 1.0, u))
            val_r.outputs[0].keyframe_insert("default_value", frame=f)
        val_r.outputs[0].default_value = 0.0; val_r.outputs[0].keyframe_insert("default_value", frame=1)
        SA.set_fcurve_interp(ro, interp="LINEAR", data_paths=("scale",)); SA.set_fcurve_interp(mat_r.node_tree, interp="LINEAR")
        SA.keyframe_visibility(ro, [(f0, f1)], total_frames=tf); ripples.append(ro)

    mat_p = _build_floor_puff_mat(); val_p = mat_p.node_tree.nodes.get("PuffAlpha")
    for f, a in ((1, 0.0), (913, 0.0), (920, 0.96), (935, 0.85), (945, 0.72), (tf, 0.40)):
        val_p.outputs[0].default_value = a; val_p.outputs[0].keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(mat_p.node_tree, interp="LINEAR")
    back_p, pelv_p = Vector((1.05, 0.65, 0.09)), Vector((0.80, 0.48, 0.08))
    if arm is not None:
        bpy.context.scene.frame_set(915); bpy.context.view_layer.update()
        pb_b, pb_p = arm.pose.bones.get("DEF-spine.003"), arm.pose.bones.get("DEF-spine")
        if pb_b is not None:
            wp = arm.matrix_world @ pb_b.head; back_p = Vector((wp.x, wp.y, 0.08))
        if pb_p is not None:
            wp = arm.matrix_world @ pb_p.head; pelv_p = Vector((wp.x, wp.y, 0.07))
    specs = ((back_p, Vector((0.18, 0.54, 0.07)), 0.24), (back_p, Vector((0.06, 0.58, 0.07)), 0.24), (back_p, Vector((-0.10, 0.52, 0.08)), 0.26), (pelv_p, Vector((0.08, 0.48, 0.08)), 0.26), (pelv_p, Vector((-0.20, 0.46, 0.08)), 0.24), (back_p, Vector((-0.02, 0.62, 0.07)), 0.26))
    for i, (ctr, drift, r_end) in enumerate(specs):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        po = _mk_mesh_obj(f"VFX_Ragdoll_FloorPuff_{i}", bm, mat_p, col, hero_parent)
        for f in (914, 922, 934, 945, tf):
            u = C.clamp((f - 914.0) / float(tf - 914), 0.0, 1.0)
            sc = C.lerp(0.14, r_end, u ** 0.65)
            po.location, po.scale = tuple(ctr + drift * (0.35 + 0.85 * (1.0 - (1.0 - u) ** 1.7))), (sc * 1.15, sc * 1.10, sc * 0.68)
            po.keyframe_insert("location", frame=f); po.keyframe_insert("scale", frame=f)
        SA.set_fcurve_interp(po, interp="LINEAR", data_paths=("location", "scale")); SA.keyframe_visibility(po, [(914, tf)], total_frames=tf); puffs.append(po)
    return {"kinetic_ripples": ripples, "floor_puffs": puffs}
