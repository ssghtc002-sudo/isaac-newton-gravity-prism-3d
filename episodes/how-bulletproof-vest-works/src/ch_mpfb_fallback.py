"""
ch_mpfb_fallback.py — Automatic MPFB2 SWAT/Police Officer fallback & acting
for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Any

import bpy
from mathutils import Euler, Vector

_THIS_DIR = Path(__file__).resolve().parent
_REPO_SRC_DIR = _THIS_DIR.parent.parent.parent / "src"
for _p in (str(_THIS_DIR), str(_REPO_SRC_DIR), "/opt/newton_repo/src"):
    if _p not in sys.path and os.path.isdir(_p):
        sys.path.insert(0, _p)

import mpfb_characters as mpfb  # noqa: E402
import vest_contract as C  # noqa: E402
from ch_mpfb_skin import (  # noqa: E402
    _apply_underclothes_shrink,
    _polish_mpfb_officer_look,
    _warm_grade_mpfb_skin,
)
from ch_rig_utils import (  # noqa: E402
    TARGET_HEIGHT_M,
    _lerp,
    _link_hierarchy_to_collection,
    _set_fcurve_constant_at_frames,
    _smoothstep,
    _visible_human_meshes,
    _yaw_deg_from_minus_y,
)


def _build_mpfb_officer_fallback(
    col: bpy.types.Collection,
    world_pos: tuple[float, float, float],
    target_fwd_xy: tuple[float, float],
) -> dict[str, Any]:
    """Automatic MPFB2 tactical SWAT/Police Officer fallback dressed in real MakeHuman `.mhclo` gear."""
    target_cfg: dict[str, Any] = {
        "gender": 1.0,
        "age": 0.56,
        "muscle": 0.62,
        "weight": 0.50,
        "height": 0.60,
        "target_height_m": TARGET_HEIGHT_M,
        "skin_assets": ["middleage_caucasian_male.mhmat", "young_caucasian_male.mhmat"],
        "hair_assets": ["short04.mhclo", "short02.mhclo"],
        "hair_tint_rgb": (0.05, 0.03, 0.018),
        "hair_tint_fac": 0.82,
        "beard_assets": ["goatee01.mhclo", "beard01.mhclo"],
        "beard_tint_fac": 0.72,
        "iris_major_rgb": (0.28, 0.52, 0.62),
        "iris_minor_rgb": (0.12, 0.24, 0.32),
        "vest_assets": ["mindfront_tactical_vest_male.mhclo", "mindfront_tactical_vest.mhclo"],
        "vest_tint_rgb": (0.09, 0.10, 0.12),
        "vest_tint_fac": 0.72,
        "vest_roughness": 0.74,
        "shirt_assets": ["elvs_male_shirt_untucked_bd1.mhclo", "mindfront_lusekofta.mhclo"],
        "shirt_tint_rgb": (0.09, 0.11, 0.14),
        "shirt_tint_fac": 0.72,
        "pants_assets": ["elvs_emt_uniform_pants_male.mhclo", "elvs_cargo_pants.mhclo"],
        "pants_tint_rgb": (0.09, 0.10, 0.12),
        "pants_tint_fac": 0.68,
        "shoe_assets": ["mindfront_shoes_biker_boots_male.mhclo", "toigo_ankle_boots_male.mhclo"],
    }

    actor = mpfb.create_realistic_scientist(
        name="Target_Officer_MPFB",
        floor_z=0.0,
        start_xy=(0.0, 0.0),
        yaw_deg=0.0,
        cfg=target_cfg,
    )
    rig = actor["rig"]
    body = actor["body"]
    equipped = actor["equipped"]

    try:
        HumanService, _TargetService, AssetService, _HOP = mpfb.enable_mpfb2()
        glove_path, _ = mpfb._find_best_asset(
            AssetService, ("clothes",), ["toigo_gloves_short.mhclo", "toigo_gloves_short"]
        )
        if glove_path:
            glove_obj = HumanService.add_mhclo_asset(
                glove_path,
                body,
                asset_type="Clothes",
                subdiv_levels=0,
                material_type="MAKESKIN",
                set_up_rigging=True,
                interpolate_weights=True,
            )
            equipped["Gloves"] = glove_obj
            mpfb._tint_asset_material(glove_obj, tint_rgb=(0.08, 0.08, 0.09), mix_fac=0.75, roughness_override=0.68)
    except Exception as gerr:
        print(f"[Characters MPFB2 Warning] Officer gloves skipped: {gerr}")

    _warm_grade_mpfb_skin(body, gamma=1.22, hue=0.496, sat=1.16, val=0.80)
    _apply_underclothes_shrink(body, include_upper_body=True, include_hands=bool(equipped.get("Gloves")))
    _polish_mpfb_officer_look(actor)

    root = bpy.data.objects.new("Target_Officer_Root", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.15
    col.objects.link(root)
    rig.parent = root
    _link_hierarchy_to_collection(root, col)

    t_yaw = _yaw_deg_from_minus_y(target_fwd_xy)
    root.rotation_mode = "XYZ"
    root.rotation_euler = Euler((0.0, 0.0, math.radians(t_yaw)), "XYZ")
    root.location = Vector(world_pos)
    bpy.context.view_layer.update()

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
    f_hold_ready = f_pluck + 18               # 1418
    f_flick_peak = f_flick + 20               # 1480
    f_lower_start = f_flick + 44              # 1504
    f_lower_end = min(b6_1, f_lower_start + 50)  # 1554

    mpfb_frames = sorted(
        f for f in {
            1, 18, 36, 54, 55, 95, 130, 144, 185, 205, 220, f_hit - 1, f_hit, 258, 282, b2_1,
            b5_1, b6_0, f_punch - 1, f_punch, f_punch + 12, f_punch + 18, f_punch + 24, f_punch + 54,
            f_reach, f_reach + 20, f_pluck - 12, f_pluck - 8, f_pluck,
            f_pluck + 8, f_hold_ready, f_inspect, f_inspect + 8, f_flick - 12, f_flick - 7,
            f_flick, f_flick_peak, f_lower_start, f_throw_end, f_lower_end, b6_1,
        }
        if 1 <= f <= b6_1
    )
    for f in mpfb_frames:
        ef = float(b6_0) if f == b5_1 else float(f)
        off = C.target_body_recoil_at(ef)
        root.location = Vector((world_pos[0] + off[0], world_pos[1] + off[1], world_pos[2] + off[2]))
        root.keyframe_insert("location", frame=f)

        brace_u = _smoothstep(55.0, float(f_hit - 1), ef) if ef < float(f_hit) else 0.0
        gasp_u = _smoothstep(220.0, float(f_hit - 1), ef) if ef < float(f_hit) else 0.0
        hit_u = _smoothstep(float(f_hit), float(f_hit + 28), ef) if float(f_hit) <= ef <= float(b2_1) else 0.0
        recoil_env = (
            _smoothstep(float(f_punch - 1), float(f_punch + 12), ef)
            * (1.0 - _smoothstep(float(f_punch + 18), float(f_punch + 54), ef))
            if ef >= float(b6_0)
            else hit_u * 0.65
        )
        look_chest = (
            _smoothstep(float(f_punch + 24), float(f_reach - 10), ef)
            * (1.0 - _smoothstep(float(f_pluck + 8), float(f_inspect + 2), ef))
            if ef >= float(b6_0)
            else 0.0
        )
        pluck_u = _smoothstep(float(f_reach), float(f_pluck), ef) if ef >= float(b6_0) else 0.0
        hold_u = _smoothstep(float(f_pluck), float(f_hold_ready), ef) if ef >= float(b6_0) else 0.0
        flick_u = _smoothstep(float(f_flick), float(f_flick_peak), ef) if ef >= float(b6_0) else 0.0
        lower_u = _smoothstep(float(f_lower_start), float(f_lower_end), ef) if ef >= float(b6_0) else 0.0
        smirk = _smoothstep(float(f_pluck + 10), float(f_inspect + 4), ef) if ef >= float(b6_0) else 0.0
        jaw_open = (
            0.8 + 1.7 * brace_u + 3.0 * gasp_u
            if ef < float(f_hit)
            else (5.5 + 4.5 * hit_u if ef <= float(b2_1) else 8.5 * recoil_env)
        )

        mpfb.apply_natural_stance(rig, frame=f, weight_shift=0.18, breath_phase=(ef / float(C.FPS)) * 2.2, knee_bend=0.06)
        mpfb.set_bone_char_rot(rig, "spine02", 3.5 * brace_u - 10.0 * recoil_env, 0.0, 0.0, frame=f)
        mpfb.set_bone_char_rot(
            rig,
            "head",
            2.5 * brace_u - 6.5 * recoil_env + 12.0 * look_chest,
            0.0,
            -9.0 * (1.0 - smirk) + 10.0 * smirk,
            frame=f,
        )
        mpfb.apply_facial_acting(
            rig,
            t=ef / float(C.FPS),
            frame=f,
            jaw_open_deg=jaw_open,
            brow_lift=-0.25 * (1.0 - smirk) + 0.15 * smirk,
            smile=0.48 * smirk,
            eye_yaw_deg=0.0 if ef <= float(b2_1) else 6.0 * smirk,
            eye_pitch_deg=9.0 * look_chest + 3.0 * (1.0 - look_chest),
        )
        # Left arm low & wide of chest (unobstructed black POLICE vest!)
        mpfb.apply_arm_with_clavicle(
            rig, "l", (-10.0, -32.0 - 6.0 * brace_u + 10.0 * recoil_env, 6.0), (-26.0, 0.0, 12.0), frame=f
        )

        # Right arm: low guard -> mid-chest open-then-pinch grab -> forward hold -> outward flick -> relaxed hero
        if ef < float(f_reach):
            r_ua = (-10.0, 32.0 + 6.0 * brace_u - 10.0 * recoil_env, -6.0)
            r_la = (-26.0, 0.0, -12.0)
            r_pose = "shock" if recoil_env > 0.5 else "relaxed"
        elif ef <= float(f_pluck):
            r_ua = (_lerp(-10.0, -38.0, pluck_u), _lerp(32.0, 22.0, pluck_u), _lerp(-6.0, 14.0, pluck_u))
            r_la = (_lerp(-26.0, -68.0, pluck_u), 0.0, _lerp(-12.0, -32.0, pluck_u))
            r_pose = "point" if ef >= float(f_pluck - 8) else "relaxed"
        elif ef < float(f_flick):
            r_ua = (_lerp(-38.0, -60.0, hold_u), _lerp(22.0, 16.0, hold_u), _lerp(14.0, 6.0, hold_u))
            r_la = (_lerp(-68.0, -52.0, hold_u), 0.0, _lerp(-32.0, -10.0, hold_u))
            r_pose = "point"
        elif ef <= float(f_lower_start):
            r_ua = (_lerp(-60.0, -56.0, flick_u), _lerp(16.0, 38.0, flick_u), _lerp(6.0, -18.0, flick_u))
            r_la = (_lerp(-52.0, -28.0, flick_u), 0.0, _lerp(-10.0, 22.0, flick_u))
            r_pose = "present"
        else:
            r_ua = (_lerp(-56.0, -8.0, lower_u), _lerp(38.0, 26.0, lower_u), _lerp(-18.0, -4.0, lower_u))
            r_la = (_lerp(-28.0, -18.0, lower_u), 0.0, _lerp(22.0, -8.0, lower_u))
            r_pose = "relaxed"

        mpfb.apply_arm_with_clavicle(rig, "r", r_ua, r_la, frame=f)
        mpfb.apply_hand_gesture(rig, "l", "shock" if recoil_env > 0.5 else "relaxed", frame=f)
        mpfb.apply_hand_gesture(rig, "r", r_pose, frame=f)

    _set_fcurve_constant_at_frames(root, {b2_1, b5_1})
    _set_fcurve_constant_at_frames(rig, {b2_1, b5_1})

    visible_meshes = _visible_human_meshes(root, set())
    return {
        "root": root,
        "armature": rig,
        "meshes": visible_meshes,
        "hidden_weapons": [],
        "backend": "mpfb2_fallback",
    }
