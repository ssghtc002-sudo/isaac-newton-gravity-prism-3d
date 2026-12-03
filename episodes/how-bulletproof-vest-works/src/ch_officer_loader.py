"""
ch_officer_loader.py — Blendkit PKO Rigify Police/SWAT Officer loader & height
normalization for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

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

import cc0_assets as cc0  # noqa: E402
import cc0_clean_cache  # noqa: E402
import vest_contract as C  # noqa: E402
import vest_materials  # noqa: E402
from ch_mpfb_fallback import _build_mpfb_officer_fallback  # noqa: E402
from ch_officer_acting import _animate_officer_rigify  # noqa: E402
from ch_rig_pose import _switch_rigify_arms_to_fk  # noqa: E402
from ch_rig_utils import (  # noqa: E402
    OFFICER_ASSET_ID,
    TARGET_HEIGHT_M,
    _clear_imported_actions_and_reset_pose,
    _detect_rest_forward_xy,
    _find_bone_name,
    _find_primary_armature,
    _hide_embedded_weapons,
    _keyframe_visibility_schedule,
    _set_eye_and_lash_shadow_flags,
    _visible_human_meshes,
    _world_bounds_of_meshes,
    _yaw_rad_from_rest_to_target,
)


def _renormalize_human_height_and_ground(
    root: bpy.types.Object,
    meshes: list[bpy.types.Object],
    target_height_m: float = TARGET_HEIGHT_M,
) -> float:
    """
    Re-normalize vertical height strictly from visible human meshes (after stripping rifles &
    clearing imported actions) so standing height equals `target_height_m` (1.80 m),
    feet rest cleanly at `Z = 0.0`, and torso XY centers on `(0, 0)` under `root`.
    """
    if not meshes:
        return target_height_m

    root.location = Vector((0.0, 0.0, 0.0))
    root.rotation_mode = "XYZ"
    root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()

    min_v, max_v = _world_bounds_of_meshes(meshes)
    cur_h = max_v.z - min_v.z
    if 0.25 < cur_h < 6.0 and abs(cur_h - target_height_m) > 1e-4:
        mul = target_height_m / cur_h
        root.scale = Vector((root.scale.x * mul, root.scale.y * mul, root.scale.z * mul))
        bpy.context.view_layer.update()
        min_v, max_v = _world_bounds_of_meshes(meshes)

    cx = 0.5 * (min_v.x + max_v.x)
    cy = 0.5 * (min_v.y + max_v.y)
    cz = min_v.z
    sx = root.scale.x if abs(root.scale.x) > 1e-6 else 1.0
    sy = root.scale.y if abs(root.scale.y) > 1e-6 else 1.0
    sz = root.scale.z if abs(root.scale.z) > 1e-6 else 1.0

    for child in list(root.children):
        child.location.x -= cx / sx
        child.location.y -= cy / sy
        child.location.z -= cz / sz

    bpy.context.view_layer.update()
    min_v2, max_v2 = _world_bounds_of_meshes(meshes)
    final_h = max_v2.z - min_v2.z
    print(
        f"[Characters Scale] '{root.name}': height={final_h:.3f}m "
        f"(z=[{min_v2.z:.3f}, {max_v2.z:.3f}], cx={0.5 * (min_v2.x + max_v2.x):.3f}, cy={0.5 * (min_v2.y + max_v2.y):.3f})"
    )
    return final_h


def _build_target_officer(col: bpy.types.Collection) -> dict[str, Any]:
    """
    Build `Target_Officer` using Blendkit PKO Studio 4K Rigify Police/SWAT Officer
    (`b176584e-0412-4876-80b2-1143545e09b6`), polished via
    `vest_materials.polish_pko_officer_materials(t_root)`, with automatic MPFB2 fallback.
    """
    world_pos = C.TARGET_POS
    target_fwd_xy = C.TARGET_FWD_XY

    loaded_ok = False
    t_root: bpy.types.Object | None = None
    try:
        raw_path = cc0.fetch_blendkit_asset(OFFICER_ASSET_ID, asset_type="model")
        clean_path = cc0_clean_cache.resolve_clean_blend_path(
            raw_path,
            OFFICER_ASSET_ID,
            cache_root=raw_path.parent.parent,
        )
        if clean_path != raw_path and clean_path.is_file():
            try:
                t_root = cc0.import_3d_asset(
                    clean_path,
                    root_name="Target_Officer_Root",
                    collection=col,
                    target_max_dim_m=TARGET_HEIGHT_M,
                    ground_z0=True,
                )
            except Exception as clean_err:
                print(f"[Characters CleanCache] Clean blend load failed ({clean_err}); falling back to raw!")
                t_root = None
        if t_root is None:
            t_root = cc0.import_3d_asset(
                raw_path,
                root_name="Target_Officer_Root",
                collection=col,
                target_max_dim_m=TARGET_HEIGHT_M,
                ground_z0=True,
            )
    except Exception as err:
        print(f"[Characters Fallback] Clean/raw import failed ({err}); retrying via load_blendkit_model...")
        try:
            t_root = cc0.load_blendkit_model(
                OFFICER_ASSET_ID,
                root_name="Target_Officer_Root",
                collection=col,
                target_max_dim_m=TARGET_HEIGHT_M,
                ground_z0=True,
            )
        except Exception as err2:
            print(f"[Characters Fallback] Blendkit PKO Officer '{OFFICER_ASSET_ID}' failed ({err2}); switching to MPFB2!")
    loaded_ok = t_root is not None

    if not loaded_ok or t_root is None:
        officer = _build_mpfb_officer_fallback(col, world_pos, target_fwd_xy)
    else:
        # 1. Strip embedded sniper rifles (`TAC_50` / `Rifle` / `Scop` / `Magazine`) & Rigify widgets
        hidden_weapons = _hide_embedded_weapons(t_root)
        excluded_ptrs = {o.as_pointer() for o in hidden_weapons}

        # 2. Clear imported T-pose/stray actions and reset pose bones
        arm = _find_primary_armature(t_root)
        _clear_imported_actions_and_reset_pose(t_root, arm)
        bpy.context.view_layer.update()

        # 3. Re-normalize standing height (1.80 m) & ground feet at Z=0 strictly from visible human meshes
        visible_meshes = _visible_human_meshes(t_root, excluded_ptrs)
        if not visible_meshes:
            print(f"[Characters Fallback] Blendkit '{OFFICER_ASSET_ID}' yielded 0 visible human meshes; switching to MPFB2!")
            officer = _build_mpfb_officer_fallback(col, world_pos, target_fwd_xy)
        else:
            _renormalize_human_height_and_ground(t_root, visible_meshes, target_height_m=TARGET_HEIGHT_M)
            _set_eye_and_lash_shadow_flags(t_root, excluded_ptrs)

            # 4. Detect rest facing direction & orient root cleanly toward `C.TARGET_FWD_XY` at `C.TARGET_POS`
            rest_fwd_xy = _detect_rest_forward_xy(t_root, arm, visible_meshes)
            yaw_rad = _yaw_rad_from_rest_to_target(rest_fwd_xy, target_fwd_xy)
            t_root.rotation_mode = "XYZ"
            t_root.rotation_euler = Euler((0.0, 0.0, yaw_rad), "XYZ")
            t_root.location = Vector(world_pos)
            bpy.context.view_layer.update()

            # 5. Polish AAA 4K PKO officer materials (matte tactical black vest, skin warmth, eye depth)
            if hasattr(vest_materials, "polish_pko_officer_materials"):
                try:
                    vest_materials.polish_pko_officer_materials(t_root)
                except Exception as err:
                    print(f"[Characters Warning] vest_materials.polish_pko_officer_materials failed: {err}")

            # 6. Switch Rigify arms cleanly to FK (`IK_FK = 1.0`) & animate across ALL V5 beats!
            _switch_rigify_arms_to_fk(arm)
            _animate_officer_rigify(t_root, arm, target_fwd_xy, world_pos)

            officer = {
                "root": t_root,
                "armature": arm,
                "meshes": visible_meshes,
                "hidden_weapons": hidden_weapons,
                "backend": "blendkit_pko",
            }

    # Hide `Target_Officer` 100% during Beat 3..5 (`f=295..1260`) using CONSTANT keyframes!
    # Exclude permanently hidden embedded weapons & Rigify widgets so they NEVER unhide!
    b2_1 = C.BEATS["beat2_bullet_hit"][1]     # 294
    b3_0 = C.BEATS["beat3_layers_labels"][0]  # 295
    b5_1 = C.BEATS["beat5_net_stop"][1]       # 1260
    b6_0 = C.BEATS["beat6_hero_throw"][0]     # 1261

    officer_vis_objs: list[bpy.types.Object] = list(officer["meshes"])
    if officer["armature"] is not None:
        officer_vis_objs.append(officer["armature"])
    officer_vis_objs.append(officer["root"])

    _keyframe_visibility_schedule(
        officer_vis_objs,
        (
            (1, False),
            (b2_1, False),
            (b3_0, True),
            (b5_1, True),
            (b6_0, False),
            (C.TOTAL_FRAMES, False),
        ),
    )

    arm_ref = officer["armature"]
    officer["right_hand_bone"] = _find_bone_name(
        arm_ref, ("hand_fk.R", "DEF-hand.R", "wrist.R", "hand.R")
    )
    officer["pinch_bone"] = _find_bone_name(
        arm_ref, ("f_index.03.R", "f_index.02.R", "finger2-3.R", "hand_fk.R", "wrist.R")
    )

    print(
        f"[Characters Officer] backend={officer['backend']} | visible_meshes={len(officer['meshes'])} | "
        f"stripped_weapons={len(officer['hidden_weapons'])} | hidden f={b3_0}..{b5_1} | "
        f"hand_bone={officer['right_hand_bone']} pinch_bone={officer['pinch_bone']}",
        flush=True,
    )
    return officer
