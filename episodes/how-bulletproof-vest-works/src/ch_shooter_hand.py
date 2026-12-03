"""
ch_shooter_hand.py — Tactical-gloved `Shooter_Hand` builder for
`how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Any

import bpy
from mathutils import Euler, Quaternion, Vector

_THIS_DIR = Path(__file__).resolve().parent
_REPO_SRC_DIR = _THIS_DIR.parent.parent.parent / "src"
for _p in (str(_THIS_DIR), str(_REPO_SRC_DIR), "/opt/newton_repo/src"):
    if _p not in sys.path and os.path.isdir(_p):
        sys.path.insert(0, _p)

import mpfb_characters as mpfb  # noqa: E402
import vest_contract as C  # noqa: E402
from ch_mpfb_skin import (  # noqa: E402
    _apply_underclothes_shrink,
    _multiply_obj_base_color,
    _warm_grade_mpfb_skin,
)
from ch_rig_utils import (  # noqa: E402
    TARGET_HEIGHT_M,
    _collect_descendants,
    _keyframe_visibility_schedule,
    _link_hierarchy_to_collection,
    _smoothstep,
    _yaw_deg_from_minus_y,
)
from ch_shooter_mats import (  # noqa: E402
    _assign_material_to_all_slots,
    _build_tactical_glove_material,
    _build_tactical_sleeve_material,
)
from ch_shooter_pose import (  # noqa: E402
    _align_shooter_right_arm_to_pistol,
    _find_knuckle_and_index_world,
    _find_thumb_tip_world,
    _pose_pistol_grip_hand,
    _snap_shooter_hand_to_pistol,
)

__all__ = [
    "_align_shooter_right_arm_to_pistol",
    "_pose_pistol_grip_hand",
    "_find_knuckle_and_index_world",
    "_find_thumb_tip_world",
    "_build_shooter_hand",
]


def _build_shooter_hand(
    col: bpy.types.Collection,
    gun_info: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Build tactical-gloved `Shooter_Hand` gripping the 4K tactical P320 with a true high-undercut
    beavertail seat, pebbled matte-black tactical combat glove PBR shader, and empirical `+rz`
    downward trigger-pad hook. Visible on Beat 1A (`1..54`), CONSTANT-hidden from `f=55` onward.
    """
    shooter_cfg: dict[str, Any] = {
        "gender": 1.0,
        "age": 0.55,
        "muscle": 0.50,
        "weight": 0.42,
        "height": 0.58,
        "target_height_m": TARGET_HEIGHT_M,
        "skin_assets": ["young_caucasian_male.mhmat", "middleage_caucasian_male.mhmat"],
        "hair_assets": ["short04.mhclo"],
        "hair_tint_rgb": (0.05, 0.03, 0.018),
        "hair_tint_fac": 0.82,
        "shirt_assets": ["mindfront_lusekofta.mhclo", "elvs_male_shirt_untucked_bd1.mhclo"],
        "shirt_tint_rgb": (0.06, 0.065, 0.075),
        "shirt_tint_fac": 0.88,
        "shirt_roughness": 0.82,
        "pants_assets": ["elvs_emt_uniform_pants_male.mhclo", "elvs_cargo_pants.mhclo"],
        "pants_tint_rgb": (0.08, 0.09, 0.11),
        "pants_tint_fac": 0.74,
        "shoe_assets": ["mindfront_shoes_biker_boots_male.mhclo", "toigo_ankle_boots_male.mhclo"],
        "shoe_tint_rgb": (0.07, 0.07, 0.08),
        "shoe_tint_fac": 0.68,
    }
    shooter_actor = mpfb.create_realistic_scientist(
        name="Shooter_Hand",
        floor_z=0.0,
        start_xy=(0.0, 0.0),
        yaw_deg=0.0,
        cfg=shooter_cfg,
    )
    s_rig = shooter_actor["rig"]
    s_body = shooter_actor["body"]
    s_equipped = shooter_actor.get("equipped", {}) or {}

    try:
        HumanService, _TargetService, AssetService, _HOP = mpfb.enable_mpfb2()
        glove_path, _ = mpfb._find_best_asset(
            AssetService, ("clothes",), ["toigo_gloves_short.mhclo", "toigo_gloves_short"]
        )
        if glove_path:
            s_glove_obj = HumanService.add_mhclo_asset(
                glove_path,
                s_body,
                asset_type="Clothes",
                subdiv_levels=0,
                material_type="MAKESKIN",
                set_up_rigging=True,
                interpolate_weights=True,
            )
            s_equipped["Gloves"] = s_glove_obj
            glove_mat = _build_tactical_glove_material("Mat_Shooter_TacticalGlove")
            _assign_material_to_all_slots(s_glove_obj, glove_mat)
    except Exception as gerr:
        print(f"[Characters MPFB2 Warning] Shooter tactical gloves skipped: {gerr}")

    _warm_grade_mpfb_skin(s_body, gamma=1.24, hue=0.495, sat=1.18, val=0.78)
    _apply_underclothes_shrink(
        s_body,
        include_upper_body=True,
        include_hands=bool(s_equipped.get("Gloves")),
    )

    if s_equipped.get("Shirt") is not None:
        sleeve_mat = _build_tactical_sleeve_material("Mat_Shooter_TacticalSleeve")
        _assign_material_to_all_slots(s_equipped["Shirt"], sleeve_mat)
    if s_equipped.get("Pants") is not None:
        _multiply_obj_base_color(
            s_equipped["Pants"],
            (0.08, 0.09, 0.11, 1.0),
            0.78,
            roughness=0.78,
            sheen_weight=0.04,
            tag="ShooterPolish_Pants",
        )

    s_root = bpy.data.objects.new("Shooter_Hand_Root", None)
    s_root.empty_display_type = "PLAIN_AXES"
    s_root.empty_display_size = 0.15
    col.objects.link(s_root)
    s_rig.parent = s_root
    _link_hierarchy_to_collection(s_root, col)

    s_yaw = _yaw_deg_from_minus_y(C.SHOOTER_FWD_XY)
    s_root.rotation_mode = "XYZ"
    s_root.rotation_euler = Euler((0.0, 0.0, math.radians(s_yaw)), "XYZ")
    s_root.location = Vector(C.SHOOTER_POS)
    bpy.context.view_layer.update()

    f_1a_end = C.SUB_SHOTS["1A_gun_aim_fire"][1]  # 54
    f_trig = C.EV["trigger_pull"]                 # 30
    f_shot = C.EV["gunshot"]                      # 33
    f_sback = C.EV["slide_max_back"]              # 38
    f_sret = C.EV["slide_return"]                 # 46

    recoil_frames = sorted(
        f
        for f in (
            {1, 18, f_trig - 2, f_trig, f_shot - 1, f_shot, f_shot + 1, f_shot + 2, f_shot + 3, f_shot + 4}
            | {f_sback, f_sback + 2, f_sback + 4, f_sret - 2, f_sret, f_sret + 4, f_1a_end - 1, f_1a_end}
        )
        if 1 <= f <= f_1a_end
    )

    prev_quats: dict[str, Quaternion] = {}
    for f in recoil_frames:
        bpy.context.scene.frame_set(f)
        mpfb.apply_natural_stance(s_rig, frame=f, weight_shift=0.0, breath_phase=0.0, knee_bend=0.05)
        rec = C.glock_recoil_at(float(f))
        _align_shooter_right_arm_to_pistol(s_rig, float(rec["pitch_deg"]), prev_quats, frame=f)
        mpfb.apply_arm_with_clavicle(s_rig, "l", (48.0, 26.0, -22.0), (24.0, 0.0, 0.0), frame=f)
        mpfb.apply_hand_gesture(s_rig, "l", "relaxed", frame=f)
        trig_sq = (
            _smoothstep(float(f_trig - 2), float(f_shot), float(f))
            * (1.0 - _smoothstep(float(f_sback + 2), float(f_sret), float(f)))
        )
        _pose_pistol_grip_hand(s_rig, frame=f, trigger_squeeze=trig_sq)

    snap_report = _snap_shooter_hand_to_pistol(s_root, s_rig, s_equipped, recoil_frames, gun_info)

    shooter_hide_frame = f_1a_end + 1  # 55
    shooter_all = _collect_descendants(s_root)
    _keyframe_visibility_schedule(
        shooter_all,
        (
            (1, False),
            (f_1a_end, False),
            (shooter_hide_frame, True),
            (C.TOTAL_FRAMES, True),
        ),
    )

    s_meshes = [o for o in shooter_all if o.type == "MESH"]
    return {
        "root": s_root,
        "armature": s_rig,
        "meshes": s_meshes,
        "snap_report": snap_report,
    }
