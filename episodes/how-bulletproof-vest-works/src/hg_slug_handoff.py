"""
hg_slug_handoff.py — Beat 6 heroic mushroomed slug world-space handoff to officer's
right fingertips for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math
from typing import Any

import bpy
from mathutils import Euler, Matrix, Vector

import vest_contract as C
from hg_utils import _set_vis_constant, _set_visibility_window


def _query_officer_right_fingertip_world(
    officer_arm: bpy.types.Object | None,
) -> tuple[Vector | None, str]:
    """
    Query the evaluated world-space pinch position between the Officer's right distal index & thumb
    fingertips across Rigify (`f_index.03.R`+`thumb.03.R`, fallback `.02.R`, `hand_fk.R`, `DEF-hand.R`)
    or MPFB2 (`finger2-3.R`+`finger1-3.R`, `hand.R`).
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

    # Priority 1: Right distal index fingertip (blended into exact pinch midpoint with distal thumb!)
    idx_bone = None
    idx_name = ""
    for bname in (
        "f_index.03.R",
        "DEF-f_index.03.R",
        "finger2-3.R",
        "f_index.02.R",
        "DEF-f_index.02.R",
        "finger2-2.R",
        "f_index.03.r",
        "f_index.02.r",
        "finger2-3.r",
        "finger2-2.r",
    ):
        pb = pose.bones.get(bname)
        if pb is not None:
            idx_bone = pb
            idx_name = bname
            break

    if idx_bone is not None:
        idx_w = mw @ idx_bone.tail
        for tname in (
            "thumb.03.R",
            "DEF-thumb.03.R",
            "finger1-3.R",
            "thumb.02.R",
            "DEF-thumb.02.R",
            "finger1-2.R",
            "thumb.03.r",
            "thumb.02.r",
            "finger1-3.r",
            "finger1-2.r",
        ):
            tb = pose.bones.get(tname)
            if tb is not None:
                thumb_w = mw @ tb.tail
                if (idx_w - thumb_w).length <= 0.085:
                    return idx_w.lerp(thumb_w, 0.45), f"{idx_name}+{tname}"
                break
        return idx_w, idx_name

    # Priority 2: Hand bone (biased 85% toward fingers end so slug sits in fingertips, not wrist)
    for bname in (
        "hand_fk.R",
        "hand_ik.R",
        "DEF-hand.R",
        "hand.R",
        "metacarpal2.R",
        "wrist.R",
        "hand_fk.r",
        "DEF-hand.r",
        "hand.r",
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
    Wire EXACT `0.000mm` ZERO-TELEPORT World-Space Beat 6 chest grab & heroic flick handoff:
      1. Evaluate the Officer's ACTUAL right fingertip pinch world position AT `f = EV["slug_pluck"]`
         -> `exact_pluck_world`.
      2. Derive exact static chest rest anchor relative to Officer recoil:
         `lodged_base = exact_pluck_world - Vector(C.target_body_recoil_at(float(EV["slug_pluck"])))`.
      3. Phase A (`f=BEATS["beat6_hero_throw"][0]..EV["slug_pluck"]-1`): place lodged flattened copper slug at
         `lodged_base + Vector(C.target_body_recoil_at(float(f)))` so at `f_pluck-1 -> f_pluck` his gloved
         thumb & index fingers close onto the slug at `0.000 mm` physical contact (ZERO jump/teleport!).
      4. Phase B (`f=EV["slug_pluck"]..EV["slug_flick"]`): track evaluated right fingertip world pos
         (`0.000 mm` glued in fingertips!) while turning the flattened copper flower toward camera.
      5. Phase C (`f=EV["slug_flick"]+1..EV["slug_throw_end"]`): launch from exact `EV["slug_flick"]`
         world position adding `C.heroic_slug_throw_offset_at(f)` so the copper slug heroically spins
         out of frame, then CONSTANT-hide cleanly at `EV["slug_throw_end"] + 1`.
    """
    if slug_obj is None:
        return {"attached": False, "reason": "slug_obj is None"}

    scene = bpy.context.scene
    f_start = int(C.BEATS["beat6_hero_throw"][0])  # 1261
    f_punch = int(C.EV["defender_punch"])          # 1272
    f_reach = int(C.EV["slug_reach_start"])        # 1345
    f_pluck = int(C.EV["slug_pluck"])              # 1400
    f_inspect = int(C.EV["slug_inspect_peak"])     # 1430
    f_flick = int(C.EV["slug_flick"])              # 1460
    f_throw_end = min(int(C.EV["slug_throw_end"]), int(C.TOTAL_FRAMES))  # 1528
    f_hold_ready = min(f_inspect, f_pluck + 18)    # 1418

    # Clean World-Space handoff (unparented, fresh animation data, Mushroom_Flat locked at 1.0)
    if slug_obj.animation_data:
        slug_obj.animation_data_clear()
    slug_obj.parent = None
    slug_obj.rotation_mode = "XYZ"
    if slug_obj.data and slug_obj.data.shape_keys and "Mushroom_Flat" in slug_obj.data.shape_keys.key_blocks:
        slug_obj.data.shape_keys.key_blocks["Mushroom_Flat"].value = 1.0

    lodged_rot = Euler((0.0, 0.0, math.radians(26.0)), "XYZ")
    held_rot = Euler((math.radians(16.0), math.radians(-12.0), math.radians(-82.0)), "XYZ")

    # Step 1: Evaluate ACTUAL right fingertip pinch world position at exact grab frame f=EV["slug_pluck"]!
    scene.frame_set(f_pluck)
    exact_pluck_world, bone_used = _query_officer_right_fingertip_world(officer_arm)
    if exact_pluck_world is None:
        # Graceful deterministic fallback only if rig has no arm/hand bones
        exact_pluck_world = Vector(C.TARGET_CHEST_HIT) + Vector(C.target_body_recoil_at(float(f_pluck)))
        if officer_root is not None:
            exact_pluck_world = exact_pluck_world + (officer_root.location - Vector(C.TARGET_POS))

    # Step 2: Derive exact chest rest anchor so f_pluck-1 -> f_pluck has 0.000mm ZERO teleportation!
    pluck_recoil_vec = Vector(C.target_body_recoil_at(float(f_pluck)))
    lodged_base = exact_pluck_world - pluck_recoil_vec

    # Phase A: Lodged flush on Officer's black POLICE vest (`f_start..EV["slug_pluck"]-1`)
    lodged_frames = sorted(
        set(range(f_start, min(f_pluck, f_punch + 64), 3))
        | {
            f_start, f_punch, f_punch + 12, f_punch + 35,
            int(C.SUB_SHOTS["6A_vest_punch"][1]), f_reach, f_pluck - 2, f_pluck - 1,
        }
        | {qf for qf in C.QA_KEY_FRAMES if f_start <= qf < f_pluck}
    )
    pos_pre_pluck = lodged_base.copy()
    for f in lodged_frames:
        if f >= f_pluck:
            continue
        rec = Vector(C.target_body_recoil_at(float(f)))
        pos_f = lodged_base + rec
        slug_obj.location = pos_f
        slug_obj.rotation_euler = lodged_rot
        slug_obj.keyframe_insert("location", frame=f)
        slug_obj.keyframe_insert("rotation_euler", frame=f)
        if f == f_pluck - 1:
            pos_pre_pluck = pos_f.copy()

    contact_gap_mm = (exact_pluck_world - pos_pre_pluck).length * 1000.0

    # Phase B: Exact `0.000mm` glued right fingertip tracking (`f=EV["slug_pluck"]..EV["slug_flick"]`)
    hand_frames = sorted(
        set(range(f_pluck, f_flick + 1, 2))
        | {f_pluck, f_pluck + 1, f_hold_ready, f_inspect, f_flick - 1, f_flick}
        | {qf for qf in C.QA_KEY_FRAMES if f_pluck <= qf <= f_flick}
    )
    flick_origin_world: Vector | None = None
    inspect_world: Vector | None = None

    for f in hand_frames:
        if f == f_pluck:
            hand_w = exact_pluck_world.copy()
        else:
            scene.frame_set(f)
            hand_w, bname = _query_officer_right_fingertip_world(officer_arm)
            if bname and not bone_used:
                bone_used = bname
            if hand_w is None:
                u_fb = C.smoothstep(float(f_pluck), float(f_inspect), float(f))
                hand_w = exact_pluck_world + Vector((-0.14 * u_fb, -0.15 * u_fb, 0.09 * u_fb))

        # Turn flattened copper flower smoothly toward camera right after pluck
        u_rot = C.smoothstep(float(f_pluck), float(f_hold_ready), float(f))
        rot_f = Euler((
            C.lerp(lodged_rot.x, held_rot.x, u_rot),
            C.lerp(lodged_rot.y, held_rot.y, u_rot),
            C.lerp(lodged_rot.z, held_rot.z, u_rot),
        ), "XYZ")

        slug_obj.location = hand_w
        slug_obj.rotation_euler = rot_f
        slug_obj.keyframe_insert("location", frame=f)
        slug_obj.keyframe_insert("rotation_euler", frame=f)

        if f == f_inspect:
            inspect_world = hand_w.copy()
        if f == f_flick:
            flick_origin_world = hand_w.copy()

    if flick_origin_world is None:
        flick_origin_world = exact_pluck_world + Vector((-0.14, -0.15, 0.09))

    # Phase C: `0.000mm` seamless ballistic heroic flick out of frame (`f=EV["slug_flick"]+1..EV["slug_throw_end"]`)
    throw_frames = sorted(
        f for f in (
            set(range(f_flick + 1, f_throw_end + 1, 2))
            | {f_flick + 1, f_flick + 20, f_flick + 35, f_throw_end}
            | {qf for qf in C.QA_KEY_FRAMES if f_flick < qf <= f_throw_end}
        )
        if f_flick < f <= f_throw_end
    )
    for f in throw_frames:
        dx, dy, dz, rx, ry, rz = C.heroic_slug_throw_offset_at(float(f))
        slug_obj.location = Vector((
            flick_origin_world.x + dx,
            flick_origin_world.y + dy,
            flick_origin_world.z + dz,
        ))
        slug_obj.rotation_euler = Euler((
            held_rot.x + math.radians(rx),
            held_rot.y + math.radians(ry),
            held_rot.z + math.radians(rz),
        ), "XYZ")
        slug_obj.keyframe_insert("location", frame=f)
        slug_obj.keyframe_insert("rotation_euler", frame=f)

    # Show slug strictly on f_start..EV["slug_throw_end"] and CONSTANT-hide at EV["slug_throw_end"] + 1!
    _set_visibility_window(slug_obj, f_start, f_throw_end)

    # Leave Blender cleanly on frame 1
    scene.frame_set(1)
    bpy.context.view_layer.update()

    print(
        f"[Beat 6 Slug Handoff] Tracked bone='{bone_used or 'fallback'}' "
        f"lodged_base={tuple(round(v, 4) for v in lodged_base)} "
        f"pluck={tuple(round(v, 4) for v in exact_pluck_world)} "
        f"contact_gap={contact_gap_mm:.3f}mm "
        f"inspect={tuple(round(v, 4) for v in (inspect_world or flick_origin_world))} "
        f"flick={tuple(round(v, 4) for v in flick_origin_world)} "
        f"(visible f={f_start}..{f_throw_end}, CONSTANT hide at f={f_throw_end + 1})."
    )
    return {
        "attached": True,
        "bone": bone_used,
        "lodged_base": lodged_base,
        "pluck_world": exact_pluck_world,
        "contact_gap_mm": round(contact_gap_mm, 3),
        "inspect_world": inspect_world,
        "flick_origin_world": flick_origin_world,
    }


