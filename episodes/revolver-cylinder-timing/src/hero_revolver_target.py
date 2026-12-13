"""hero_revolver_target.py — Beat 5 Comedic Headshot Target Actor, Real .mhclo Wardrobe & Grounded Desert Sprawl (<= 295 lines)."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import hero_revolver_target_clothes as TC
import hero_revolver_target_lookdev as TL
import hero_revolver_target_props as TP
import revolver_contract as C
import studio_animation as SA
import studio_rig_ik as RIK


def _purge_rigify_widgets() -> int:
    removed = 0
    for obj in list(bpy.data.objects):
        up = obj.name.upper()
        if up.startswith(("WGT-", "WGT_", "CS_", "WGTS_")) or "WIDGET" in up:
            bpy.data.objects.remove(obj, do_unlink=True)
            removed += 1
    return removed


def _force_rigify_fk_legs(arm: Any) -> int:
    """Force Rigify legs to non-stretching FK (`IK_FK=1.0`, `IK_Stretch=0.0`) so ragdoll legs ground cleanly."""
    fixed = 0
    for pb in arm.pose.bones:
        low = pb.name.lower()
        if any(t in low for t in ("thigh", "shin", "foot", "leg")):
            if "IK_FK" in pb.keys():
                pb["IK_FK"] = 1.0
            if "IK_Stretch" in pb.keys():
                pb["IK_Stretch"] = 0.0
    ad = getattr(arm, "animation_data", None)
    if ad is not None and getattr(ad, "drivers", None):
        for drv in list(ad.drivers):
            dp = getattr(drv, "data_path", "").lower()
            if "constraints[" in dp and any(t in dp for t in ("thigh", "shin", "foot", "toe")):
                try:
                    ad.drivers.remove(drv)
                    fixed += 1
                except Exception:
                    pass
    for pb in arm.pose.bones:
        if not any(t in pb.name.lower() for t in ("thigh", "shin", "foot", "toe")):
            continue
        for con in pb.constraints:
            sub, cn = getattr(con, "subtarget", "").lower(), con.name.lower()
            if "_ik" in sub or "ik_" in sub or con.type == "IK" or ("ik" in cn and "fk" not in cn):
                con.influence, con.mute = 0.0, True
                fixed += 1
            elif "_fk" in sub or "fk_" in sub or ("fk" in cn and "ik" not in cn):
                con.influence, con.mute = 1.0, False
                fixed += 1
    return fixed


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


def _loc(arm: Any, bname: str, x: float, y: float, z: float, f: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is None:
        return
    pb.location = Vector((x, y, z))
    pb.keyframe_insert("location", frame=f)


def _orient_palm_up_hand(arm: Any, side: str, sgn: float, sprawl: float, f: int, prev_q: dict[str, Any]) -> None:
    """Orient `hand_fk.L/R` analytically palm-up/sideways & horizontal-upward during desert sprawl so zero fingers clip sand."""
    pb_f, pb_h = arm.pose.bones.get(f"forearm_fk.{side}"), arm.pose.bones.get(f"hand_fk.{side}")
    if pb_f is None or pb_h is None:
        return
    if sprawl <= 1e-4:
        q_cur = Quaternion((1.0, 0.0, 0.0, 0.0))
    else:
        m_id = (arm.matrix_world @ pb_f.matrix @ (pb_f.bone.matrix_local.inverted() @ pb_h.bone.matrix_local)).to_3x3().normalized()
        y_xy = Vector((m_id[0][1], m_id[1][1], 0.0))
        y_d = ((y_xy.normalized() if y_xy.length > 1e-4 else Vector((0.0, -sgn, 0.0))) + Vector((0.0, 0.0, 0.30))).normalized()
        z_d = Vector((0.0, 0.12 * sgn, 1.0)).normalized()
        x_d = y_d.cross(z_d).normalized()
        z_d = x_d.cross(y_d).normalized()
        rel_q = (m_id.inverted() @ Matrix((x_d, y_d, z_d)).transposed()).to_quaternion()
        q_cur = Quaternion((1.0, 0.0, 0.0, 0.0)).slerp(rel_q, sprawl)
    k = f"hand_fk.{side}"
    if k in prev_q and prev_q[k].dot(q_cur) < 0.0:
        q_cur = -q_cur
    prev_q[k] = q_cur.copy()
    if pb_h.rotation_mode == "QUATERNION":
        pb_h.rotation_quaternion = q_cur
        pb_h.keyframe_insert("rotation_quaternion", frame=f)
    else:
        pb_h.rotation_euler = q_cur.to_euler(pb_h.rotation_mode)
        pb_h.keyframe_insert("rotation_euler", frame=f)


def _animate_comedic_headshot_ragdoll(arm: Any) -> None:
    """3-phase @zackdfilms comedic headshot: wide-eyed lock (f=892) -> bonk recoil (f=902) -> grounded desert sprawl (f=952)."""
    RIK.force_rigify_fk_arms(arm)
    _force_rigify_fk_legs(arm)
    pb_t = arm.pose.bones.get("torso")
    if pb_t is not None:
        for k in ("neck_follow", "head_follow"):
            if k in pb_t.keys():
                pb_t[k] = 0.0
    for en in ("eye.L", "eye.R"):
        pb_e = arm.pose.bones.get(en)
        if pb_e is not None and "lid_follow" in pb_e.keys():
            pb_e["lid_follow"] = 0.08

    prev_q: dict[str, Any] = {}
    kfs = sorted({1, C.TARGET_SHOW_FRAME, 875, 886, 889, 892, 895, 896, 898, 902, 906, 912, 918, 924, 928, 934, 940, 946, 952, C.TOTAL_FRAMES})
    for f in kfs:
        ff = float(f)
        shock = C.smoothstep(887.0, 892.0, ff)
        hit = C.smoothstep(896.0, 902.0, ff)
        fall = C.smoothstep(900.0, 940.0, ff)
        mid_fall = fall * (1.0 - C.smoothstep(922.0, 944.0, ff))
        sprawl = C.smoothstep(926.0, 948.0, ff)
        b_u = C.clamp((ff - 940.0) / 16.0, 0.0, 1.0)
        bounce = 0.032 * math.sin(b_u * math.pi * 2.0) * math.exp(-3.6 * b_u) if ff >= 940.0 else 0.0
        breath = math.sin(2.0 * math.pi * (ff / 120.0)) * (1.0 - shock)
        wm_t = max(0.0, (ff - 896.0) / 60.0)
        wm_amp = hit * (1.0 - 0.85 * C.smoothstep(934.0, 950.0, ff))

        # 1. Torso & spine: steady standing (f=892) -> recoil (f=902) -> flush grounded desert sprawl (f=940..952, ZERO upward arch!)
        t_pitch = -1.2 * shock - 10.0 * hit * (1.0 - sprawl) - 86.0 * fall + 5.0 * bounce
        t_roll = 4.5 * hit * math.sin(wm_t * 6.0) * (1.0 - 0.85 * sprawl)
        t_yaw = 4.0 * shock - 12.0 * fall
        _loc(arm, "torso", 0.008 * math.sin(wm_t * 5.0) * wm_amp, 0.008 * shock + 0.44 * fall, 0.004 * breath + 0.006 * shock - 0.840 * fall + bounce, f)
        _rot(arm, "torso", t_pitch, t_roll, t_yaw, f)
        _rot(arm, "chest", -1.0 * shock - 8.5 * hit * (1.0 - sprawl) - 2.0 * sprawl, 2.5 * hit * (1.0 - 0.7 * sprawl), -10.0 * sprawl, f)
        _rot(arm, "spine_fk.003", -0.8 * shock - 4.5 * hit * (1.0 - sprawl), 0.0, 0.0, f)

        # 2. Head & neck: crisp f=892 -> readable f=902 bonk snap (neck -10, head -16) -> grounded head resting flush on sand
        wob = 0.0 if ff < 896.0 else 7.0 * math.sin(wm_t * 14.0) * math.exp(-1.8 * wm_t) * hit
        _rot(arm, "neck", -1.0 * shock - 9.0 * hit + 9.0 * sprawl, 0.35 * wob, -2.5 * shock - 10.0 * sprawl, f)
        _rot(arm, "head", -1.5 * shock - 14.5 * hit + 13.0 * sprawl, 5.0 * hit + wob, -3.5 * shock - 14.0 * sprawl, f)

        # 3. Facial comedy: crisp wide-eyed look (f=892) -> centered +12deg bonk gaze (f=902, iris+pupil dead-center in sclera!)
        _rot(arm, "jaw_master", C.clamp(6.8 * shock + 6.8 * hit, 0.0, 13.6), 0.0, 0.0, f)
        lid_t, lid_b = 0.0056 * shock + 0.0018 * hit, -0.0022 * shock - 0.0008 * hit
        for s in ("L", "R"):
            for i in ("001", "002", "003"):
                _loc(arm, f"lid.T.{s}.{i}", 0.0, lid_t, 0.0, f)
                _loc(arm, f"lid.B.{s}.{i}", 0.0, lid_b, 0.0, f)
                _loc(arm, f"brow.T.{s}.{i}", 0.0, 0.0068 * shock + 0.0024 * hit, 0.0, f)
        _loc(arm, "lip.L", 0.0052 * (shock + 0.3 * hit), 0.0, -0.0032 * hit, f)
        _loc(arm, "lip.R", -0.0052 * (shock + 0.3 * hit), 0.0, -0.0032 * hit, f)
        _loc(arm, "eye.L", 0.020 * shock + 0.016 * hit - 0.010 * sprawl, -0.003 * shock + 0.018 * hit - 0.015 * sprawl, 0.0, f)
        _loc(arm, "eye.R", 0.024 * shock + 0.016 * hit - 0.012 * sprawl, -0.003 * shock + 0.017 * hit - 0.015 * sprawl, 0.0, f)

        # 4. World-space 2-bone IK arms: BOTH arms flung wide at f=902 -> relaxed palm-up sprawl (wrist Z>=-1.635, ZERO finger clip!)
        _rot(arm, "shoulder.L", -5.0 * shock - 8.0 * hit + 6.0 * sprawl, 0.0, -10.0 - 12.0 * hit + 8.0 * sprawl, f)
        _rot(arm, "shoulder.R", -5.0 * shock - 8.0 * hit + 6.0 * sprawl, 0.0,  10.0 + 12.0 * hit - 8.0 * sprawl, f)
        bpy.context.view_layer.update()
        sh_l = arm.matrix_world @ arm.pose.bones["upper_arm_fk.L"].head
        sh_r = arm.matrix_world @ arm.pose.bones["upper_arm_fk.R"].head
        flail_l = 0.08 * math.sin(wm_t * 11.0) * wm_amp
        flail_r = 0.08 * math.cos(wm_t * 11.0 + 0.8) * wm_amp
        lx =  0.00 + 0.11 * hit - 0.04 * sprawl
        ly = -0.22 - 0.10 * shock - 0.18 * hit + 0.06 * sprawl
        lz = -0.44 + 0.14 * shock + 0.20 * hit - 0.18 * fall + flail_l
        rx = -0.04 - 0.22 * hit + 0.30 * fall
        ry =  0.18 + 0.06 * shock + 0.08 * hit + 0.10 * sprawl
        rz = -0.44 + 0.14 * shock + 0.22 * hit - 0.18 * fall + flail_r
        l_tgt = Vector((sh_l.x + lx, sh_l.y + ly, max(-1.635, sh_l.z + lz)))
        r_tgt = Vector((sh_r.x + rx, sh_r.y + ry, max(-1.635, sh_r.z + rz)))
        l_pole = sh_l + Vector((0.20, -0.26, -0.14))
        r_pole = sh_r + Vector((-0.16 * (1.0 - fall) + 0.20 * fall, 0.26, -0.14))
        RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.L", "forearm_fk.L", "hand_fk.L", tuple(l_tgt), tuple(l_pole), prev_quats=prev_q, frame=f)
        RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.R", "forearm_fk.R", "hand_fk.R", tuple(r_tgt), tuple(r_pole), prev_quats=prev_q, frame=f)
        bpy.context.view_layer.update()
        _orient_palm_up_hand(arm, "L",  1.0, sprawl, f, prev_q)
        _orient_palm_up_hand(arm, "R", -1.0, sprawl, f, prev_q)
        f_curl = 28.0 * (1.0 - 0.85 * shock) * (1.0 - 0.45 * hit) + 32.0 * sprawl
        for s in ("L", "R"):
            for grp in ("f_index", "f_middle", "f_ring", "f_pinky"):
                _rot(arm, f"{grp}.01_master.{s}", f_curl, 0.0, 0.0, f)

        # 5. Grounded asymmetric limp comedy sprawl legs (f=945..952: BOTH heels/calves rest flush ONTO desert floor Z=-1.720 with toes-out splay!)
        th_l_x = (-3.0 * shock - 8.0 * hit) * (1.0 - sprawl) - 34.0 * mid_fall - 2.8 * sprawl + 6.0 * math.sin(wm_t * 9.0) * wm_amp
        th_r_x = (-2.5 * shock - 10.0 * hit) * (1.0 - sprawl) - 42.0 * mid_fall - 6.8 * sprawl - 6.0 * math.cos(wm_t * 9.0) * wm_amp
        _rot(arm, "thigh_fk.L", th_l_x, -18.0 * sprawl, -14.0 * sprawl, f)
        _rot(arm, "thigh_fk.R", th_r_x,  24.0 * sprawl,  18.0 * sprawl, f)
        _rot(arm, "shin_fk.L",  (5.0 * shock + 12.0 * hit) * (1.0 - sprawl) + 42.0 * mid_fall + 4.0 * sprawl, 0.0, 0.0, f)
        _rot(arm, "shin_fk.R",  (4.0 * shock + 14.0 * hit) * (1.0 - sprawl) + 54.0 * mid_fall + 12.0 * sprawl, 0.0, 0.0, f)
        _rot(arm, "foot_fk.L",  18.0 * sprawl, -24.0 * sprawl, -14.0 * sprawl, f)
        _rot(arm, "foot_fk.R",  20.0 * sprawl,  28.0 * sprawl,  16.0 * sprawl, f)

    ad = getattr(arm, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def _eval_eyes_and_forehead_world(
    arm: Any, body_obj: Any, eye_objs: list[Any], need_bvh: bool = True,
) -> tuple[Vector, Vector, Vector, Vector, Vector]:
    """Compute exact world (eye_mid, brow_surf, fh_surf, head_fwd, head_up) via eyes + head bone (+ optional BVH)."""
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

    deps = bpy.context.evaluated_depsgraph_get()
    eye_cs: list[Vector] = []
    for eo_i in eye_objs:
        ev = eo_i.evaluated_get(deps)
        em, emw = ev.to_mesh(), ev.matrix_world
        if em.vertices:
            eye_cs.append(sum((emw @ v.co for v in em.vertices), Vector()) / float(len(em.vertices)))
        ev.to_mesh_clear()
    eye_mid = sum(eye_cs, Vector()) / float(len(eye_cs)) if eye_cs else Vector((C.TARGET_FOREHEAD_X, 0.0, -0.04))
    pb = arm.pose.bones.get("DEF-spine.006")
    hmw = (arm.matrix_world @ pb.matrix) if pb is not None else arm.matrix_world
    head_up = (hmw.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
    head_fwd = (hmw.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
    if not need_bvh or body_obj is None or body_obj.type != "MESH":
        return eye_mid, eye_mid + head_up * 0.015, eye_mid + head_up * 0.050, head_fwd, head_up
    bvh = BVHTree.FromObject(body_obj, deps)
    b_inv = body_obj.matrix_world.inverted()
    ray_dir = (b_inv.to_3x3() @ head_fwd).normalized()
    hb, _, _, _ = bvh.ray_cast(b_inv @ (eye_mid + head_up * 0.015 - head_fwd * 0.025), ray_dir)
    brow_surf = (body_obj.matrix_world @ hb) if hb is not None else (eye_mid + head_up * 0.015 + head_fwd * 0.015)
    hf, _, _, _ = bvh.ray_cast(b_inv @ (brow_surf + head_up * 0.035 - head_fwd * 0.030), ray_dir)
    fh_surf = (body_obj.matrix_world @ hf) if hf is not None else (brow_surf + head_up * 0.035)
    return eye_mid, brow_surf, fh_surf, head_fwd, head_up


def _eval_skull_top_world(body_obj: Any) -> Vector:
    deps = bpy.context.evaluated_depsgraph_get()
    eo = body_obj.evaluated_get(deps)
    me, mw = eo.to_mesh(), eo.matrix_world
    pts = [mw @ v.co for v in me.vertices]
    eo.to_mesh_clear()
    if not pts:
        return Vector((C.TARGET_FOREHEAD_X + 0.08, 0.0, 0.095))
    pts.sort(key=lambda p: p.z, reverse=True)
    top_n = pts[: max(8, len(pts) // 250)]
    return sum(top_n, Vector((0.0, 0.0, 0.0))) / float(len(top_n))


def _snap_forehead_and_sample_track(
    actor_root: Any, arm: Any, body_obj: Any, eye_objs: list[Any],
) -> tuple[Vector, Vector, dict[int, Vector], dict[int, tuple[Vector, Vector]], dict[int, tuple[float, float, float]]]:
    """Snap `actor_root` at f=896 to center forehead, sample exact midline bonk track (f=892..920) & Beat-5 face_track (f=871..960)."""
    bpy.context.scene.frame_set(C.HEAD_IMPACT_FRAME)
    bpy.context.view_layer.update()
    _, _, fh0, _, _ = _eval_eyes_and_forehead_world(arm, body_obj, eye_objs, need_bvh=True)
    actor_root.location += Vector((C.TARGET_FOREHEAD_X - fh0.x, C.TARGET_FOREHEAD_Y - fh0.y, C.TARGET_FOREHEAD_Z - fh0.z))
    bpy.context.view_layer.update()

    bpy.context.scene.frame_set(892)
    bpy.context.view_layer.update()
    skull_top_f892 = _eval_skull_top_world(body_obj)
    _, _, fh_f892, _, _ = _eval_eyes_and_forehead_world(arm, body_obj, eye_objs, need_bvh=True)

    bonk_frames = set(range(896, 921, 2)) | {892, 896, 902, 914, 920}
    bonk_track: dict[int, Vector] = {}
    bonk_axes: dict[int, tuple[Vector, Vector]] = {}
    face_track: dict[int, tuple[float, float, float]] = {}
    for f in range(871, C.TOTAL_FRAMES + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        need_bvh = f in bonk_frames
        eye_mid, _, fh_s, h_fwd, h_up = _eval_eyes_and_forehead_world(arm, body_obj, eye_objs, need_bvh=need_bvh)
        face_track[f] = (float(eye_mid.x), float(eye_mid.y), float(eye_mid.z))
        if need_bvh:
            bonk_track[f] = fh_s + h_fwd * 0.015
            bonk_axes[f] = (h_fwd.copy(), h_up.copy())
    bpy.context.scene.frame_set(C.HEAD_IMPACT_FRAME)
    bpy.context.view_layer.update()
    return fh_f892, skull_top_f892, bonk_track, bonk_axes, face_track


def build_hero_revolver_target(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Beat-5 comedic headshot actor with REAL .mhclo clothes/hair, photoreal eyes, glasses, cap & bonk VFX."""
    del mats
    tf = C.TOTAL_FRAMES
    target_parent = bpy.data.objects.new("Hero_Target_Stage_Root", None)
    target_parent.location = (0.0, 0.0, 0.0)
    col.objects.link(target_parent)
    local_roots["target"] = target_parent

    actor_root = cc0.load_blendkit_model(
        C.ASSET_IDS["actor_blendkit_id"], root_name="Target_Actor_Root", collection=col, target_max_dim_m=None, ground_z0=True,
    )
    purged = _purge_rigify_widgets()
    yaw_rad = math.radians(C.TARGET_ACTOR_YAW_DEG)
    actor_root.parent = target_parent
    actor_root.location = (C.TARGET_FOREHEAD_X + 0.08, 0.0, -1.735)
    actor_root.rotation_euler = Euler((0.0, 0.0, yaw_rad), "XYZ")
    bpy.context.view_layer.update()

    arm = next((o for o in actor_root.children_recursive if o.type == "ARMATURE"), None)
    meshes = [o for o in actor_root.children_recursive if o.type == "MESH"]
    if arm is None:
        raise RuntimeError("Blendkit Rigify target actor import produced no armature!")

    body_obj = next((o for o in meshes if o.name.lower() == "human"), None)
    meshes = TL.purge_old_clothes_and_paint_stubble(meshes, body_obj)
    mats_char = TL.grade_character_materials(meshes, body_obj)
    mhclo_garments = TC.equip_real_mhclo_wardrobe(body_obj, arm, col, mats_char)
    meshes.extend(mhclo_garments)

    _animate_comedic_headshot_ragdoll(arm)
    eye_objs = [o for o in meshes if "default simple" in o.name.lower()]
    for g in mhclo_garments:
        g.hide_viewport = True
    forehead_f892, skull_top_f892, forehead_track, forehead_axes, face_track = _snap_forehead_and_sample_track(actor_root, arm, body_obj, eye_objs)
    for g in mhclo_garments:
        g.hide_viewport = False
    eyebrows = TL.build_sculpted_eyebrows(arm, col, meshes)
    meshes.extend(eyebrows)
    props = TP.build_and_animate_range_props(col, mats_char, forehead_f892, skull_top_f892, yaw_rad)
    vfx = TP.build_bonk_vfx_and_lights(col, target_parent, forehead_track, forehead_axes=forehead_axes)

    # STRICT BEAT 1-4 ISOLATION: hide ALL character meshes on f=1..858 (ZERO impact on Beats 1-4!)
    for obj in meshes:
        if "eyebrow001" in obj.name.lower():
            obj.hide_render = obj.hide_viewport = True
            continue
        SA.keyframe_visibility(obj, [(C.TARGET_SHOW_FRAME, tf)], total_frames=tf)

    print(
        f"[Target] Built Beat-5 actor ({len(meshes)} meshes, {len(mhclo_garments)} real .mhclo garments/hair/belt, "
        f"body_mats={len(body_obj.data.materials) if body_obj else 0}, purged {purged} WGTs, "
        f"forehead={tuple(round(c, 3) for c in forehead_f892)}, skull_top={tuple(round(c, 3) for c in skull_top_f892)})",
        flush=True,
    )
    return {
        "actor_root": actor_root, "armature": arm, "body": body_obj, "suit": None,
        "meshes": meshes, "garments": mhclo_garments, "eyebrows": eyebrows, "eye_info": mats_char.get("eye_info", {}),
        "forehead_track": forehead_track, "forehead_axes": forehead_axes, "face_track": face_track, **props, **vfx,
    }
