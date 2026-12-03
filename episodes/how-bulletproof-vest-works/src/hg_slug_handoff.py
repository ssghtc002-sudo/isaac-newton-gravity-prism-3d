"""
hg_slug_handoff.py — V7 Beat 6 mushroomed slug world-space handoff:
vest crater lodged -> 0.000mm fingertip pluck -> lift to mouth -> drop & swallow!
"""
from __future__ import annotations

import math
from typing import Any

import bpy
from mathutils import Euler, Vector

import vest_contract as C
from hg_utils import _set_visibility_window


def _query_officer_right_fingertip_world(
    officer_arm: bpy.types.Object | None,
) -> tuple[Vector | None, str]:
    """
    Query evaluated world-space pinch midpoint between the Officer's right distal index & thumb
    fingertips across Rigify (`f_index.03.R`+`thumb.03.R`, fallback `hand_fk.R`) or MPFB2.
    """
    if officer_arm is None or officer_arm.type != "ARMATURE":
        return None, ""
    bpy.context.view_layer.update()
    try:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        arm_eval = officer_arm.evaluated_get(depsgraph)
    except Exception:  # noqa: BLE001
        arm_eval = officer_arm

    pose = getattr(arm_eval, "pose", None)
    if pose is None:
        return None, ""
    mw = arm_eval.matrix_world

    idx_bone = None
    idx_name = ""
    for bname in (
        "f_index.03.R", "DEF-f_index.03.R", "finger2-3.R",
        "f_index.02.R", "DEF-f_index.02.R", "finger2-2.R",
        "f_index.03.r", "f_index.02.r", "finger2-3.r", "finger2-2.r",
    ):
        pb = pose.bones.get(bname)
        if pb is not None:
            idx_bone, idx_name = pb, bname
            break

    if idx_bone is not None:
        idx_w = mw @ idx_bone.tail
        for tname in (
            "thumb.03.R", "DEF-thumb.03.R", "finger1-3.R",
            "thumb.02.R", "DEF-thumb.02.R", "finger1-2.R",
            "thumb.03.r", "thumb.02.r", "finger1-3.r", "finger1-2.r",
        ):
            tb = pose.bones.get(tname)
            if tb is not None:
                thumb_w = mw @ tb.tail
                if (idx_w - thumb_w).length <= 0.085:
                    return idx_w.lerp(thumb_w, 0.45), f"{idx_name}+{tname}"
                break
        return idx_w, idx_name

    for bname in (
        "hand_fk.R", "hand_ik.R", "DEF-hand.R", "hand.R",
        "metacarpal2.R", "wrist.R", "hand_fk.r", "DEF-hand.r", "hand.r",
    ):
        pb = pose.bones.get(bname)
        if pb is not None:
            return mw @ pb.head.lerp(pb.tail, 0.85), bname

    return None, ""


def attach_beat6_heroic_slug_handoff(
    slug_obj: bpy.types.Object | None,
    officer_arm: bpy.types.Object | None,
    officer_root: bpy.types.Object | None = None,
) -> dict[str, Any]:
    """
    Wire EXACT `0.000mm` ZERO-TELEPORT World-Space V7.2 Beat 6 pluck-and-swallow handoff:
      - Phase A (`f=1207..1335`): `1.38x` gleaming copper mushroom slug pushed `+0.022m` outward
        along `TARGET_FWD_XY` so it protrudes cleanly from the torn `POLICE` vest crater.
      - Phase B (`f=1336..1394`): Smooth 14-frame blend (`1336..1350`) from crater outward offset
        into `+0.016m` forward-left fingertip offset so at `f=1388` the `1.38x` copper mushroom
        is 100% unmistakably visible pinched in his fingers right at his mouth.
      - Phase C (`f=1395..1403`): Drops `+0.028m` straight inward into his mouth while scaling
        down (`1.0 -> 0.38`), then CONSTANT-hidden from `f=1404` onward (swallowed!).
    """
    if slug_obj is None:
        return {"attached": False, "reason": "slug_obj is None"}

    scene = bpy.context.scene
    f_start = int(C.BEATS["beat6_hero_throw"][0])  # 1207
    f_punch = int(C.EV["defender_punch"])          # 1218
    f_reach = int(C.EV["slug_reach_start"])        # 1288
    f_pluck = int(C.EV["slug_pluck"])              # 1336
    f_blend_end = f_pluck + 14                     # 1350
    f_inspect = int(C.EV["slug_inspect_peak"])     # 1362
    f_mouth = int(C.EV["slug_mouth"])              # 1386
    f_release = 1394                               # Fingertip pinch release frame
    f_swallow = int(C.EV["slug_swallow"])          # 1404
    f_last_vis = max(f_release + 1, f_swallow - 1) # 1403

    base_scale = slug_obj.scale.copy()
    if base_scale.length < 1e-4:
        base_scale = Vector((1.0, 1.0, 1.0))
    hero_scale = base_scale * 1.38

    if slug_obj.animation_data:
        slug_obj.animation_data_clear()
    slug_obj.parent = None
    slug_obj.rotation_mode = "XYZ"
    if slug_obj.data and slug_obj.data.shape_keys and "Mushroom_Flat" in slug_obj.data.shape_keys.key_blocks:
        slug_obj.data.shape_keys.key_blocks["Mushroom_Flat"].value = 1.0

    # Outward vest normal TARGET_FWD_XY = (-0.94, -0.34) & forward-left camera-side offset
    fwd_norm = Vector((C.TARGET_FWD_XY[0], C.TARGET_FWD_XY[1], 0.0)).normalized()
    lodged_out_off = fwd_norm * 0.022
    pinch_vis_off = Vector((-0.86, -0.50, 0.08)).normalized() * 0.022

    lodged_rot = Euler((0.0, 0.0, math.radians(20.0)), "XYZ")
    inspect_rot = Euler((math.radians(14.0), math.radians(-10.0), math.radians(-78.0)), "XYZ")
    mouth_rot = Euler((math.radians(22.0), math.radians(18.0), math.radians(-42.0)), "XYZ")

    # Step 1: Evaluate ACTUAL right fingertip pinch world position at exact grab frame f=1336
    scene.frame_set(f_pluck)
    exact_pluck_world, bone_used = _query_officer_right_fingertip_world(officer_arm)
    if exact_pluck_world is None:
        exact_pluck_world = Vector(C.TARGET_CHEST_HIT) + Vector(C.target_body_recoil_at(float(f_pluck)))
        if officer_root is not None:
            exact_pluck_world = exact_pluck_world + (officer_root.location - Vector(C.TARGET_POS))

    # Step 2: Push lodged_base +0.022m outward along TARGET_FWD_XY so slug protrudes from vest crater
    pluck_recoil_vec = Vector(C.target_body_recoil_at(float(f_pluck)))
    lodged_base = (exact_pluck_world - pluck_recoil_vec) + lodged_out_off

    # Phase A (`1207..1335`): Visibly protruding from torn POLICE vest crater tracking chest recoil
    lodged_frames = sorted(
        f for f in (
            set(range(f_start, min(f_pluck, f_punch + 68), 3))
            | {
                f_start, f_punch, f_punch + 12, f_punch + 34,
                int(C.SUB_SHOTS["6A_vest_punch"][1]), f_reach, f_pluck - 2, f_pluck - 1,
            }
            | {qf for qf in C.QA_KEY_FRAMES if f_start <= qf < f_pluck}
        )
        if f_start <= f < f_pluck
    )
    pos_pre_pluck = lodged_base.copy()
    for f in lodged_frames:
        rec = Vector(C.target_body_recoil_at(float(f)))
        pos_f = lodged_base + rec
        slug_obj.location = pos_f
        slug_obj.rotation_euler = lodged_rot
        slug_obj.scale = hero_scale
        slug_obj.keyframe_insert("location", frame=f)
        slug_obj.keyframe_insert("rotation_euler", frame=f)
        slug_obj.keyframe_insert("scale", frame=f)
        if f == f_pluck - 1:
            pos_pre_pluck = pos_f.copy()

    pluck_start_pos = exact_pluck_world + lodged_out_off
    contact_gap_mm = (pluck_start_pos - pos_pre_pluck).length * 1000.0

    # Phase B (`1336..1394`): Smooth 14f blend (1336..1350) into +0.016m forward-left pinch offset -> mouth
    hand_frames = sorted(
        set(range(f_pluck, f_release + 1, 2))
        | {f_pluck, f_pluck + 1, f_blend_end, f_inspect, f_mouth, 1388, f_release}
        | {qf for qf in C.QA_KEY_FRAMES if f_pluck <= qf <= f_release}
    )
    inspect_world: Vector | None = None
    mouth_origin_world: Vector | None = None
    release_world: Vector | None = None

    for f in hand_frames:
        if f == f_pluck:
            hand_w = exact_pluck_world.copy()
        else:
            scene.frame_set(f)
            hand_w, bname = _query_officer_right_fingertip_world(officer_arm)
            if bname and not bone_used:
                bone_used = bname
            if hand_w is None:
                u_fb = C.smoothstep(float(f_pluck), float(f_mouth), float(f))
                hand_w = exact_pluck_world.lerp(Vector(C.TARGET_MOUTH_REST) + Vector((-0.02, 0.0, 0.0)), u_fb)

        u_off = C.smoothstep(float(f_pluck), float(f_blend_end), float(f))
        pos_f = hand_w + lodged_out_off.lerp(pinch_vis_off, u_off)

        if f <= f_inspect:
            u_r = C.smoothstep(float(f_pluck), float(f_inspect), float(f))
            rot_f = Euler((
                C.lerp(lodged_rot.x, inspect_rot.x, u_r),
                C.lerp(lodged_rot.y, inspect_rot.y, u_r),
                C.lerp(lodged_rot.z, inspect_rot.z, u_r),
            ), "XYZ")
        elif f <= f_mouth:
            u_r = C.smoothstep(float(f_inspect), float(f_mouth), float(f))
            rot_f = Euler((
                C.lerp(inspect_rot.x, mouth_rot.x, u_r),
                C.lerp(inspect_rot.y, mouth_rot.y, u_r),
                C.lerp(inspect_rot.z, mouth_rot.z, u_r),
            ), "XYZ")
        else:
            rot_f = mouth_rot

        slug_obj.location = pos_f
        slug_obj.rotation_euler = rot_f
        slug_obj.scale = hero_scale
        slug_obj.keyframe_insert("location", frame=f)
        slug_obj.keyframe_insert("rotation_euler", frame=f)
        slug_obj.keyframe_insert("scale", frame=f)

        if f == f_inspect:
            inspect_world = pos_f.copy()
        if f == f_mouth:
            mouth_origin_world = pos_f.copy()
        if f == f_release:
            release_world = pos_f.copy()

    if mouth_origin_world is None:
        mouth_origin_world = Vector(C.TARGET_MOUTH_REST) + pinch_vis_off
    if release_world is None:
        release_world = mouth_origin_world.copy()

    # Phase C (`1395..1403`): Drop +0.028m straight inward into mouth & scale down -> hide at f=1404
    in_mouth_target = release_world - fwd_norm * 0.028 + Vector((0.0, 0.0, -0.008))
    drop_frames = list(range(f_release + 1, f_last_vis + 1))
    for f in drop_frames:
        u_drop = C.smoothstep(float(f_release), float(f_last_vis), float(f))
        pos_f = release_world.lerp(in_mouth_target, u_drop)
        pos_f.z -= 0.004 * u_drop * (1.0 - u_drop)
        sc_f = C.lerp(1.0, 0.38, u_drop)
        slug_obj.location = pos_f
        slug_obj.rotation_euler = Euler((
            mouth_rot.x + math.radians(95.0 * u_drop),
            mouth_rot.y + math.radians(65.0 * u_drop),
            mouth_rot.z - math.radians(40.0 * u_drop),
        ), "XYZ")
        slug_obj.scale = hero_scale * sc_f
        slug_obj.keyframe_insert("location", frame=f)
        slug_obj.keyframe_insert("rotation_euler", frame=f)
        slug_obj.keyframe_insert("scale", frame=f)

    # Visible strictly on 1207..1403, then CONSTANT-hidden from f=1404 onward (swallowed!)
    _set_visibility_window(slug_obj, f_start, f_last_vis)

    scene.frame_set(1)
    bpy.context.view_layer.update()

    print(
        f"[Beat 6 Slug Swallow Handoff] Tracked bone='{bone_used or 'fallback'}' "
        f"lodged_base={tuple(round(v, 4) for v in lodged_base)} "
        f"contact_gap={contact_gap_mm:.3f}mm "
        f"mouth={tuple(round(v, 4) for v in mouth_origin_world)} "
        f"(scale=1.38x, visible f={f_start}..{f_last_vis}, CONSTANT hidden from f={f_swallow})."
    )
    return {
        "attached": True,
        "bone": bone_used,
        "lodged_base": lodged_base,
        "pluck_world": exact_pluck_world,
        "contact_gap_mm": round(contact_gap_mm, 3),
        "inspect_world": inspect_world,
        "mouth_origin_world": mouth_origin_world,
        "swallow_hide_frame": f_swallow,
    }
