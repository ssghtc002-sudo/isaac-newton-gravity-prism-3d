"""
characters.py — Thin facade for AAA V5 Photoreal Characters in `how-bulletproof-vest-works`
("How a Bulletproof Vest Works" — 30.0s, 1800 frames @ 60fps).

Modular architecture (`<= 340` lines per module):
  - `ch_rig_utils.py`: Slotted-Action F-curves, hierarchy cleanup, weapon stripping & rest-facing detection
  - `ch_rig_pose.py`: Roll-proof Rigify FK arm/finger posing & MPFB2 absolute rig-space alignment
  - `ch_officer_b6_arm.py`: Beat 6 heroic slug pluck, presentation & wrist-flick arm solver
  - `ch_officer_acting.py`: Full 6-beat PKO Rigify acting (`-70°` gun-facing yaw, `9.2°` shocked gasp)
  - `ch_mpfb_skin.py`: AgX warm skin grading, underclothes shrink & MakeHuman pack installer
  - `ch_mpfb_fallback.py`: Automatic MPFB2 tactical SWAT/Police Officer fallback & acting
  - `ch_officer_loader.py`: Blendkit PKO Rigify Officer loader & height normalization
  - `ch_shooter_mats.py`: Tactical glove/sleeve PBR shaders & P320/Glock grip/trigger resolver
  - `ch_shooter_pose.py`: Shooter arm alignment, combat-grip finger posing & 0.000mm recoil grip-snap
  - `ch_shooter_hand.py`: Tactical-gloved `Shooter_Hand` builder
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import bpy

_THIS_DIR = Path(__file__).resolve().parent
_REPO_SRC_DIR = _THIS_DIR.parent.parent.parent / "src"
for _p in (str(_THIS_DIR), str(_REPO_SRC_DIR), "/opt/newton_repo/src"):
    if _p not in sys.path and os.path.isdir(_p):
        sys.path.insert(0, _p)

from ch_mpfb_fallback import _build_mpfb_officer_fallback  # noqa: E402, F401
from ch_mpfb_skin import (  # noqa: E402, F401
    _apply_underclothes_shrink,
    _ensure_makehuman_packs,
    _multiply_obj_base_color,
    _polish_mpfb_officer_look,
    _warm_grade_mpfb_skin,
)
from ch_officer_acting import _animate_officer_rigify  # noqa: E402, F401
from ch_officer_b6_arm import solve_beat6_right_arm  # noqa: E402, F401
from ch_officer_loader import (  # noqa: E402, F401
    _build_target_officer,
    _renormalize_human_height_and_ground,
)
from ch_rig_pose import (  # noqa: E402, F401
    _basis_from_dir_pole,
    _char_basis_in_armature,
    _char_dir_to_arm,
    _pose_fk_arm_chain,
    _pose_mpfb_bone_abs_rig,
    _pose_rigify_fingers,
    _set_pose_quat_cont,
    _set_rig_bone_arm_euler,
    _set_rig_bone_arm_loc,
    _switch_rigify_arms_to_fk,
)
from ch_rig_utils import (  # noqa: E402, F401
    OFFICER_ASSET_ID,
    TARGET_HEIGHT_M,
    _clear_imported_actions_and_reset_pose,
    _collect_descendants,
    _detect_rest_forward_xy,
    _find_bone_name,
    _find_primary_armature,
    _hide_embedded_weapons,
    _is_embedded_weapon_mesh,
    _is_widget_object,
    _keyframe_visibility_schedule,
    _lerp,
    _lerp3,
    _link_hierarchy_to_collection,
    _set_eye_and_lash_shadow_flags,
    _set_fcurve_constant,
    _set_fcurve_constant_at_frames,
    _smoothstep,
    _visible_human_meshes,
    _world_bounds_of_meshes,
    _yaw_deg_from_minus_y,
    _yaw_rad_from_rest_to_target,
    iter_action_fcurves,
)
from ch_shooter_hand import _build_shooter_hand  # noqa: E402, F401
from ch_shooter_mats import (  # noqa: E402, F401
    _assign_material_to_all_slots,
    _build_tactical_glove_material,
    _build_tactical_sleeve_material,
    _resolve_glock_grip_and_trigger,
)
from ch_shooter_pose import (  # noqa: E402, F401
    _align_shooter_right_arm_to_pistol,
    _find_knuckle_and_index_world,
    _find_thumb_tip_world,
    _pose_pistol_grip_hand,
    _snap_shooter_hand_to_pistol,
)


def build_characters(gun_info: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    Build the complete V5 cast (30.0s, 1800 frames @ 60fps):
      1. `Target_Officer` (AAA 4K Blendkit PKO Rigify SWAT/Police Officer in black vest with
         automatic MPFB2 fallback) visible on Beats 1–2 (`1..294`), hidden on Beats 3–5
         (`295..1260`), returning on Beat 6 (`1261..1800`).
      2. `Shooter_Hand` (sculpted matte-black tactical glove + dark sleeve zero-gap high-tang
         pistol grip, visible on Beat 1A `1..54` and CONSTANT-hidden from `f=55` onward).
    """
    col = bpy.data.collections.get("Characters") or bpy.data.collections.new("Characters")
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)

    _ensure_makehuman_packs()

    officer = _build_target_officer(col)
    shooter = _build_shooter_hand(col, gun_info=gun_info)

    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    return {
        "target_root": officer["root"],
        "target_rig": officer["armature"],
        "target_armature": officer["armature"],
        "target_meshes": officer["meshes"],
        "target_backend": officer["backend"],
        "target_right_hand_bone": officer["right_hand_bone"],
        "target_pinch_bone": officer["pinch_bone"],
        "shooter_root": shooter["root"],
        "shooter_rig": shooter["armature"],
        "shooter_armature": shooter["armature"],
        "shooter_meshes": shooter["meshes"],
        "grip_snap_report": shooter["snap_report"],
    }


build_all_characters = build_characters
