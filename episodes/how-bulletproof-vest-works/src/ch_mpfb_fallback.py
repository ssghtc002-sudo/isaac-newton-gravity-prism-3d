"""
ch_mpfb_fallback.py — Automatic V7 MPFB2 SWAT/Police Officer fallback & acting
for `how-bulletproof-vest-works` (1590f / 26.5s).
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
        "gender": 1.0, "age": 0.56, "muscle": 0.62, "weight": 0.50, "height": 0.60,
        "target_height_m": TARGET_HEIGHT_M,
        "skin_assets": ["middleage_caucasian_male.mhmat", "young_caucasian_male.mhmat"],
        "hair_assets": ["short04.mhclo", "short02.mhclo"],
        "hair_tint_rgb": (0.05, 0.03, 0.018), "hair_tint_fac": 0.82,
        "beard_assets": ["goatee01.mhclo", "beard01.mhclo"], "beard_tint_fac": 0.72,
        "iris_major_rgb": (0.28, 0.52, 0.62), "iris_minor_rgb": (0.12, 0.24, 0.32),
        "vest_assets": ["mindfront_tactical_vest_male.mhclo", "mindfront_tactical_vest.mhclo"],
        "vest_tint_rgb": (0.09, 0.10, 0.12), "vest_tint_fac": 0.72, "vest_roughness": 0.74,
        "shirt_assets": ["elvs_male_shirt_untucked_bd1.mhclo", "mindfront_lusekofta.mhclo"],
        "shirt_tint_rgb": (0.09, 0.11, 0.14), "shirt_tint_fac": 0.72,
        "pants_assets": ["elvs_emt_uniform_pants_male.mhclo", "elvs_cargo_pants.mhclo"],
        "pants_tint_rgb": (0.09, 0.10, 0.12), "pants_tint_fac": 0.68,
        "shoe_assets": ["mindfront_shoes_biker_boots_male.mhclo", "toigo_ankle_boots_male.mhclo"],
    }

    actor = mpfb.create_realistic_scientist(
        name="Target_Officer_MPFB", floor_z=0.0, start_xy=(0.0, 0.0), yaw_deg=0.0, cfg=target_cfg,
    )
    rig, body, equipped = actor["rig"], actor["body"], actor["equipped"]

    try:
        HumanService, _TargetService, AssetService, _HOP = mpfb.enable_mpfb2()
        glove_path, _ = mpfb._find_best_asset(
            AssetService, ("clothes",), ["toigo_gloves_short.mhclo", "toigo_gloves_short"]
        )
        if glove_path:
            glove_obj = HumanService.add_mhclo_asset(
                glove_path, body, asset_type="Clothes", subdiv_levels=0,
                material_type="MAKESKIN", set_up_rigging=True, interpolate_weights=True,
            )
            equipped["Gloves"] = glove_obj
            mpfb._tint_asset_material(glove_obj, tint_rgb=(0.08, 0.08, 0.09), mix_fac=0.75, roughness_override=0.68)
    except Exception as gerr:
        print(f"[Characters MPFB2 Warning] Officer gloves skipped: {gerr}")

    _warm_grade_mpfb_skin(body, gamma=1.22, hue=0.496, sat=1.16, val=0.80)
    _apply_underclothes_shrink(body, include_upper_body=True, include_hands=bool(equipped.get("Gloves")))
    _polish_mpfb_officer_look(actor)

    root = bpy.data.objects.new("Target_Officer_Root", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.15
    col.objects.link(root)
    rig.parent = root
    _link_hierarchy_to_collection(root, col)

    root.rotation_mode = "XYZ"
    root.rotation_euler = Euler((0.0, 0.0, math.radians(_yaw_deg_from_minus_y(target_fwd_xy))), "XYZ")
    root.location = Vector(world_pos)
    bpy.context.view_layer.update()

    b2_1 = int(C.BEATS["beat2_bullet_hit"][1])
    b5_1 = int(C.BEATS["beat5_net_stop"][1])
    b6_0 = int(C.BEATS["beat6_hero_throw"][0])
    b6_1 = int(C.TOTAL_FRAMES)
    ev = C.EV
    f_shot, f_hit = int(ev["gunshot"]), int(ev["vest_chest_hit"])
    f_punch, f_reach = int(ev["defender_punch"]), int(ev["slug_reach_start"])
    f_pluck, f_inspect = int(ev["slug_pluck"]), int(ev["slug_inspect_peak"])
    f_mouth, f_swallow = int(ev["slug_mouth"]), int(ev["slug_swallow"])
    f_blast, f_smoke, f_confused = int(ev["belly_blast"]), int(ev["smoke_puff"]), int(ev["confused_smile"])

    mpfb_frames = sorted(
        f for f in (
            {
                1, 18, f_shot - 1, f_shot, f_shot + 3, 54, 55, 95, 130, 144, 185, 225,
                f_hit - 1, f_hit, 258, 282, b2_1, b5_1, b6_0,
                f_punch - 1, f_punch, f_punch + 12, f_punch + 20, f_punch + 50,
                1268, f_reach, f_reach + 18, f_pluck - 8, f_pluck, f_inspect,
                f_mouth - 8, f_mouth, 1388, 1394, f_swallow, f_blast - 2, f_blast,
                f_smoke, 1450, f_blast + 38, 1488, f_confused, 1540, b6_1,
            }
            | {qf for qf in C.QA_KEY_FRAMES if 1 <= qf <= b6_1}
        )
        if 1 <= f <= b6_1
    )
    for f in mpfb_frames:
        ef = float(b6_0) if f == b5_1 else float(f)
        off = C.target_body_recoil_at(ef)
        root.location = Vector((world_pos[0] + off[0], world_pos[1] + off[1], world_pos[2] + off[2]))
        root.keyframe_insert("location", frame=f)

        shock = _smoothstep(float(f_shot) - 1.5, float(f_shot) + 3.0, ef) if ef <= float(b2_1) else 0.0
        brace_u = _smoothstep(54.0, float(f_hit - 1), ef) if ef < float(f_hit) else 0.0
        hit_u = _smoothstep(float(f_hit), float(f_hit + 28), ef) if float(f_hit) <= ef <= float(b2_1) else 0.0
        recoil_env = (
            _smoothstep(float(f_punch - 1), float(f_punch + 12), ef)
            * (1.0 - _smoothstep(float(f_punch + 18), float(f_punch + 54), ef))
            if ef >= float(b6_0) else hit_u * 0.65
        )
        look_chest = (
            _smoothstep(float(f_punch + 28), float(f_reach - 10), ef)
            * (1.0 - _smoothstep(float(f_pluck + 6), float(f_inspect + 4), ef))
            if ef >= float(b6_0) else 0.0
        )
        swallow_u = (
            _smoothstep(float(f_inspect + 4), float(f_mouth), ef)
            * (1.0 - _smoothstep(float(f_swallow + 4), float(f_blast - 8), ef))
            if ef >= float(b6_0) else 0.0
        )
        blast_u = (
            _smoothstep(float(f_blast - 2), float(f_blast + 5), ef)
            * (1.0 - _smoothstep(float(f_blast + 16), float(f_blast + 42), ef))
            if ef >= float(b6_0) else 0.0
        )
        conf_u = _smoothstep(1486.0, float(f_confused + 10), ef) if ef >= float(b6_0) else 0.0
        jaw_open = 12.0 * shock if ef <= float(b2_1) else max(8.5 * recoil_env, 12.5 * swallow_u, 4.5 * blast_u)

        mpfb.apply_natural_stance(rig, frame=f, weight_shift=0.18, breath_phase=(ef / float(C.FPS)) * 2.2, knee_bend=0.06)
        mpfb.set_bone_char_rot(rig, "spine02", 3.5 * brace_u - 10.0 * recoil_env - 8.0 * blast_u, 0.0, 0.0, frame=f)
        mpfb.set_bone_char_rot(
            rig, "head",
            -3.0 * shock - 6.5 * recoil_env + 11.0 * look_chest - 10.5 * swallow_u + 3.0 * conf_u,
            7.5 * conf_u, -8.0 * (1.0 - conf_u) + 16.0 * conf_u, frame=f,
        )
        mpfb.apply_facial_acting(
            rig, t=ef / float(C.FPS), frame=f, jaw_open_deg=jaw_open,
            brow_lift=0.35 * shock - 0.30 * blast_u + 0.18 * conf_u,
            smile=0.32 * conf_u,
            eye_yaw_deg=0.0 if ef <= float(b2_1) else 4.0 * conf_u,
            eye_pitch_deg=9.0 * look_chest - 4.0 * swallow_u,
        )
        mpfb.apply_arm_with_clavicle(
            rig, "l", (-10.0, -32.0 - 8.0 * brace_u + 10.0 * recoil_env - 12.0 * blast_u, 6.0), (-26.0, 0.0, 12.0), frame=f
        )

        if ef < float(f_reach):
            r_ua, r_la = (-10.0, 32.0 + 8.0 * brace_u - 10.0 * recoil_env, -6.0), (-26.0, 0.0, -12.0)
            r_pose = "shock" if (recoil_env > 0.5 or shock > 0.5) else "relaxed"
        elif ef <= float(f_pluck):
            u = _smoothstep(float(f_reach), float(f_pluck), ef)
            r_ua = (_lerp(-10.0, -38.0, u), _lerp(32.0, 22.0, u), _lerp(-6.0, 14.0, u))
            r_la = (_lerp(-26.0, -68.0, u), 0.0, _lerp(-12.0, -32.0, u))
            r_pose = "point" if ef >= float(f_pluck - 6) else "relaxed"
        elif ef <= float(f_mouth):
            u = _smoothstep(float(f_pluck), float(f_mouth), ef)
            r_ua = (_lerp(-38.0, -76.0, u), _lerp(22.0, 18.0, u), _lerp(14.0, 18.0, u))
            r_la = (_lerp(-68.0, -112.0, u), 0.0, _lerp(-32.0, -36.0, u))
            r_pose = "point"
        elif ef <= float(f_blast - 2):
            u = _smoothstep(float(f_swallow), float(f_blast - 2), ef)
            r_ua = (_lerp(-76.0, -8.0, u), _lerp(18.0, 24.0, u), _lerp(18.0, -4.0, u))
            r_la = (_lerp(-112.0, -18.0, u), 0.0, _lerp(-36.0, -8.0, u))
            r_pose = "relaxed"
        else:
            r_ua, r_la = (-8.0, 24.0 + 18.0 * blast_u, -4.0), (-18.0 - 16.0 * blast_u, 0.0, -8.0)
            r_pose = "shock" if blast_u > 0.35 else "relaxed"

        mpfb.apply_arm_with_clavicle(rig, "r", r_ua, r_la, frame=f)
        mpfb.apply_hand_gesture(rig, "l", "shock" if (recoil_env > 0.5 or blast_u > 0.35) else "relaxed", frame=f)
        mpfb.apply_hand_gesture(rig, "r", r_pose, frame=f)

    _set_fcurve_constant_at_frames(root, {b2_1, b5_1})
    _set_fcurve_constant_at_frames(rig, {b2_1, b5_1})

    return {
        "root": root,
        "armature": rig,
        "meshes": _visible_human_meshes(root, set()),
        "hidden_weapons": [],
        "backend": "mpfb2_fallback",
    }
