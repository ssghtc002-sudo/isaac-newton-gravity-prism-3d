"""
hero_gun_and_layers.py — V5 30.0s Cinema Master Hero Props for `how-bulletproof-vest-works`

1. Photoreal 4K Tactical P320 Handgun (`build_hero_glock`):
   - Primary `p320_tactical_blendkit` (`78f8c399`) -> `glock_4k_blendkit` (`177bc8a2`) -> `glock_clean_blendkit`.
   - Preserves 100% of real 4K PBR worn dark slide, stippled olive-charcoal grip, picatinny rail, trigger & sights.
   - Automatically seats any protruding magazine sub-mesh flush against the magwell (`_seat_protruding_magazine`,
     leaving a realistic `4.5 mm` baseplate lip along the ~14° grip chute with zero grip clipping).
   - Crisp `-0.034 m` slide blowback (`EV["gunshot"]..EV["slide_return"]`), recoil muzzle flip synced to
     `C.glock_recoil_at(f)`, and exact Frame-1 vertex-level `grip_center_world` / `trigger_world` bbox reporting.
2. Explosive Multi-Layer Gunfire VFX (keyed cleanly off `C.EV["gunshot"]`, visible even at 24 fps!):
   - 6-frame multi-lobe volumetric muzzle flame (`f_shot..f_shot+5`: outer 6-wing fiery star + white-gold inner jet).
   - Real fiery orange point light (`Muzzle_Flash_Light`, `0W->145W->85W->25W->0W` across `f_shot-1..f_shot+6`).
   - 4 organic displaced translucent billowing gunsmoke clouds (`f_shot+2..f_shot+37`) from muzzle & open ejection port.
3. BIG Heroic 9mm Copper Bullets & Beat 2B Vest-Impact VFX (`build_bullets`, `_build_vest_impact_vfx`):
   - Stage 1 (`2.85x`): fires from P320 -> chase -> directly strikes Officer's vest (`EV["vest_chest_hit"]..BEATS["beat2_bullet_hit"][1]`) with sparks & dust.
   - Stage 2 (`2.15x`): VISIBLE & poised spinning right in front of Layer 1 (`BEATS["beat3_layers_labels"]`) while vest layers open,
     driving seamlessly into L1 (`EV["hit_l1"]`) and progressively mushrooming across all 6 vest layers (`BEATS["beat3_layers_labels"][0]..BEATS["beat5_net_stop"][1]`).
   - Beat 6 (`2.20x`): flattened copper mushroom slug lodged on vest -> plucked -> heroically flicked away.
4. SAPI Bulletproof Vest Chest-Plate Octagon 6-Layer Stack (`build_stage2_vest_layers`):
   - Every tearable panel, deformable grid panel, and `L5_KevlarNet_3DCords` clipped cleanly to an ergonomic
     SAPI bulletproof vest chest-plate octagon silhouette with 42° tactical shoulder bevels + Beat 3 welded 3D labels.
5. Exact `0.000mm` Zero-Teleport Beat 6 Chest Grab (`attach_beat6_heroic_slug_handoff`):
   - Evaluates Officer's actual right fingertip pinch world position at `EV["slug_pluck"]` (`1455`), derives
     `lodged_base = exact_pluck_world - rec(EV["slug_pluck"])`, guaranteeing `0.000 mm` contact at `f_pluck-1 -> f_pluck`,
     glued fingertip carry `EV["slug_pluck"]..EV["slug_flick"]`, and seamless ballistic flick through `EV["slug_throw_end"]`.
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

try:
    import numpy as np  # type: ignore[import-not-found]
except ImportError:
    np = None

_THIS_DIR = Path(__file__).resolve().parent
_EPISODE_DIR = _THIS_DIR.parent
_REPO_SRC_DIR = _THIS_DIR.parent.parent.parent / "src"
for _p in (str(_THIS_DIR), str(_REPO_SRC_DIR)):
    if _p not in sys.path and os.path.isdir(_p):
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import vest_contract as C  # noqa: E402


# ─────────────────────────────────────────────────────────────────────────────
# Shared Visibility, Hierarchy & Exact Bounding-Box Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _iter_action_fcurves(act: Any) -> list[Any]:
    if act is None:
        return []
    fcs: list[Any] = []
    if hasattr(act, "layers"):
        for lyr in act.layers:
            for st in getattr(lyr, "strips", []):
                for bag in getattr(st, "channelbags", []):
                    fcs.extend(list(getattr(bag, "fcurves", [])))
    if not fcs and hasattr(act, "fcurves"):
        fcs = list(act.fcurves)
    return fcs


def _set_fcurve_interpolation(
    datablock: Any,
    data_paths: tuple[str, ...] | None = None,
    interp: str = "LINEAR",
) -> None:
    if datablock is None or not getattr(datablock, "animation_data", None):
        return
    act = datablock.animation_data.action
    for fc in _iter_action_fcurves(act):
        if data_paths is None or fc.data_path in data_paths or any(p in fc.data_path for p in data_paths):
            for kp in fc.keyframe_points:
                kp.interpolation = interp


def _set_vis_constant(obj: bpy.types.Object, hide: bool, frame: int) -> None:
    obj.hide_viewport = hide
    obj.hide_render = hide
    obj.keyframe_insert("hide_viewport", frame=frame)
    obj.keyframe_insert("hide_render", frame=frame)
    _set_fcurve_interpolation(obj, ("hide_viewport", "hide_render"), "CONSTANT")


def _set_visibility_window(obj: bpy.types.Object, start_f: int, end_f: int) -> None:
    """Show object ONLY on [start_f..end_f] using CONSTANT keyframes."""
    if start_f > 1:
        _set_vis_constant(obj, True, 1)
    _set_vis_constant(obj, False, start_f)
    if end_f < C.TOTAL_FRAMES:
        _set_vis_constant(obj, True, end_f + 1)


def _link_tree_to_col(root: bpy.types.Object, col: bpy.types.Collection) -> list[bpy.types.Object]:
    stack = [root]
    out: list[bpy.types.Object] = []
    seen: set[int] = set()
    while stack:
        o = stack.pop()
        oid = o.as_pointer() if hasattr(o, "as_pointer") else id(o)
        if oid in seen:
            continue
        seen.add(oid)
        out.append(o)
        if col not in o.users_collection:
            col.objects.link(o)
        for c in list(o.children):
            stack.append(c)
    return out


def _is_renderable_mesh(obj: bpy.types.Object) -> bool:
    if obj.type != "MESH" or not obj.data or len(obj.data.vertices) == 0:
        return False
    if obj.hide_render:
        return False
    if getattr(obj, "display_type", "TEXTURED") in ("WIRE", "BOUNDS"):
        return False
    return True


def _world_bbox(objs: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    for o in objs:
        if o.type != "MESH" or not o.data or len(o.data.vertices) == 0:
            continue
        mw = o.matrix_world
        for corner in o.bound_box:
            p = mw @ Vector(corner)
            xs.append(p.x)
            ys.append(p.y)
            zs.append(p.z)
    if not xs:
        return Vector((-0.1, -0.02, -0.06)), Vector((0.1, 0.02, 0.06))
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def _world_bbox_exact(objs: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    """Compute exact vertex-level world AABB across all meshes (sub-millimeter precision)."""
    min_x = min_y = min_z = 1e18
    max_x = max_y = max_z = -1e18
    found = False
    for o in objs:
        if o.type != "MESH" or not o.data:
            continue
        n_v = len(o.data.vertices)
        if n_v == 0:
            continue
        mw = o.matrix_world
        if np is not None:
            coords = np.empty(n_v * 3, dtype=np.float64)
            o.data.vertices.foreach_get("co", coords)
            pts = coords.reshape((n_v, 3))
            rot_scale = np.array(
                [
                    [mw[0][0], mw[0][1], mw[0][2]],
                    [mw[1][0], mw[1][1], mw[1][2]],
                    [mw[2][0], mw[2][1], mw[2][2]],
                ],
                dtype=np.float64,
            )
            trans = np.array([mw[0][3], mw[1][3], mw[2][3]], dtype=np.float64)
            w_pts = pts @ rot_scale.T + trans
            mn = w_pts.min(axis=0)
            mx = w_pts.max(axis=0)
            min_x = min(min_x, float(mn[0]))
            min_y = min(min_y, float(mn[1]))
            min_z = min(min_z, float(mn[2]))
            max_x = max(max_x, float(mx[0]))
            max_y = max(max_y, float(mx[1]))
            max_z = max(max_z, float(mx[2]))
            found = True
        else:
            step = max(1, n_v // 8000)
            for iv in range(0, n_v, step):
                p = mw @ o.data.vertices[iv].co
                min_x = min(min_x, p.x)
                min_y = min(min_y, p.y)
                min_z = min(min_z, p.z)
                max_x = max(max_x, p.x)
                max_y = max(max_y, p.y)
                max_z = max(max_z, p.z)
                found = True
    if not found:
        return _world_bbox(objs)
    return Vector((min_x, min_y, min_z)), Vector((max_x, max_y, max_z))


def _node_tree_has_image_texture(nt: Any, visited: set[int] | None = None) -> bool:
    """Recursively inspect a shader node tree (including GROUP nodes) for any TEX_IMAGE node."""
    if nt is None:
        return False
    if visited is None:
        visited = set()
    ptr = nt.as_pointer() if hasattr(nt, "as_pointer") else id(nt)
    if ptr in visited:
        return False
    visited.add(ptr)
    for node in getattr(nt, "nodes", []):
        if node.type == "TEX_IMAGE":
            return True
        if node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
            if _node_tree_has_image_texture(node.node_tree, visited):
                return True
    return False


def _mesh_has_image_texture(mesh_obj: bpy.types.Object) -> bool:
    """Return True if ANY material assigned to `mesh_obj` contains a TEX_IMAGE node."""
    if mesh_obj.type != "MESH" or not mesh_obj.data:
        return False
    mats_to_check: list[bpy.types.Material] = []
    for m in mesh_obj.data.materials:
        if m is not None and m not in mats_to_check:
            mats_to_check.append(m)
    for slot in getattr(mesh_obj, "material_slots", []):
        if slot.material is not None and slot.material not in mats_to_check:
            mats_to_check.append(slot.material)
    for mat in mats_to_check:
        if getattr(mat, "use_nodes", False) and _node_tree_has_image_texture(mat.node_tree):
            return True
    return False


def _mesh_has_real_pbr_material(mesh_obj: bpy.types.Object) -> bool:
    """
    Return True if `mesh_obj` already has an artist-authored PBR material
    (4K TEX_IMAGE maps, procedural node networks, metallic/emissive sights, or configured dark/olive shaders)
    so we NEVER overwrite real P320/Glock Blendkit textures or sight/trigger/rail materials.
    """
    if _mesh_has_image_texture(mesh_obj):
        return True
    if mesh_obj.type != "MESH" or not mesh_obj.data:
        return False
    mats_to_check: list[bpy.types.Material] = []
    for m in mesh_obj.data.materials:
        if m is not None and m not in mats_to_check:
            mats_to_check.append(m)
    for slot in getattr(mesh_obj, "material_slots", []):
        if slot.material is not None and slot.material not in mats_to_check:
            mats_to_check.append(slot.material)
    for mat in mats_to_check:
        if not getattr(mat, "use_nodes", False) or mat.node_tree is None:
            continue
        nodes = list(mat.node_tree.nodes)
        if len(nodes) >= 3:
            return True
        for n in nodes:
            if n.type in ("BSDF_GLOSSY", "EMISSION", "GROUP"):
                return True
            if n.type == "BSDF_PRINCIPLED":
                bc = n.inputs.get("Base Color")
                if bc is not None:
                    if bc.is_linked:
                        return True
                    col = bc.default_value
                    if abs(col[0] - 0.8) > 0.03 or abs(col[1] - 0.8) > 0.03 or abs(col[2] - 0.8) > 0.03:
                        return True
                met = n.inputs.get("Metallic")
                if met is not None and (met.is_linked or float(met.default_value) > 0.05):
                    return True
                em_s = n.inputs.get("Emission Strength")
                if em_s is not None and (em_s.is_linked or float(em_s.default_value) > 0.05):
                    return True
    return False


# ─────────────────────────────────────────────────────────────────────────────
# Defensive Local Fallback Materials (prefer `vest_materials.py` keys first!)
# ─────────────────────────────────────────────────────────────────────────────

def _fallback_plaque_obsidian() -> bpy.types.Material:
    name = "Mat_Plaque_Obsidian_Fallback"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.011, 0.018, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12
    lp = nt.nodes.new("ShaderNodeLightPath")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _fallback_emissive_mat(name: str, rgba: tuple[float, float, float, float], strength: float) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = 0.24
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = rgba
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = strength
    lp = nt.nodes.new("ShaderNodeLightPath")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _fallback_impact_dust() -> bpy.types.Material:
    name = "Mat_Impact_Dust_Fallback"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.16, 0.18, 0.21, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mix_vis.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_vis.inputs[2])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _fallback_muzzle_flame(name: str, rgba: tuple[float, float, float, float], strength: float, blend: float) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = blend
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = rgba
    em.inputs["Strength"].default_value = strength
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mix_vis.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], mix_vis.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_vis.inputs[2])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _fallback_gunsmoke_puff() -> bpy.types.Material:
    name = "Mat_Gunsmoke_Puff_Fallback"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.58, 0.60, 0.64, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.05
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 8.0
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.55
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.90
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.use_clamp = True
    nt.links.new(mr.outputs["Result"], mul.inputs[0])
    nt.links.new(noise.outputs["Fac"], mul.inputs[1])
    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    mul2.use_clamp = True
    mul2.inputs[1].default_value = 0.65
    nt.links.new(mul.outputs["Value"], mul2.inputs[0])
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul2.outputs["Value"], mix_vis.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_vis.inputs[2])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_fading_gunsmoke_material(
    base_mat: bpy.types.Material,
    mat_name: str,
    fade_keys: list[tuple[int, float]],
) -> bpy.types.Material:
    """
    Create a lightweight animated copy of `mats['gunsmoke_puff']` with a clamped LINEAR
    `Smoke_Fade` transparency dissolve right before Output Surface (so clouds expand while
    fading cleanly to 0% opacity with zero shadows!).
    """
    mat = base_mat.copy()
    mat.name = mat_name
    mat.use_nodes = True
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None or not out.inputs["Surface"].is_linked:
        return mat

    prev_link = out.inputs["Surface"].links[0]
    prev_sock = prev_link.from_socket
    nt.links.remove(prev_link)

    fade_node = nt.nodes.new("ShaderNodeValue")
    fade_node.name = "Smoke_Fade"
    fade_node.location = (out.location.x - 240, out.location.y + 180)

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.location = (out.location.x - 240, out.location.y - 120)

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (out.location.x - 60, out.location.y)
    nt.links.new(fade_node.outputs[0], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(prev_sock, mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    for f, alpha_v in fade_keys:
        fade_node.outputs[0].default_value = float(C.clamp(alpha_v, 0.0, 1.0))
        fade_node.outputs[0].keyframe_insert("default_value", frame=int(f))
    _set_fcurve_interpolation(nt, ("Smoke_Fade", "default_value"), "LINEAR")
    return mat



# ─────────────────────────────────────────────────────────────────────────────
# 1. Real 4K Textured Blendkit Glock 9x19 (Preserves Real 4K PBR Textures!)
# ─────────────────────────────────────────────────────────────────────────────

def _align_glock_to_plus_x(root: bpy.types.Object, meshes: list[bpy.types.Object]) -> None:
    """
    Guarantee the imported Glock points muzzle -> +X, top sights -> +Z, grip -> -Z,
    scaled to exact Glock-19 real length (0.192 m) and centered cleanly at world (0,0,0).
    """
    bpy.context.view_layer.update()
    bmin, bmax = _world_bbox_exact(meshes)
    ext = bmax - bmin
    # Map longest axis -> X (length), 2nd longest -> Z (height), thinnest -> Y (width)
    axes = sorted([(ext.x, 0), (ext.y, 1), (ext.z, 2)], reverse=True)
    len_ax = axes[0][1]
    h_ax = axes[1][1]

    basis_map = [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))]
    v_len = basis_map[len_ax]
    v_h = basis_map[h_ax]
    v_w = v_h.cross(v_len).normalized()
    root.rotation_mode = "XYZ"
    cur_rot = root.rotation_euler.to_matrix()
    rot_m = Matrix((v_len, v_w, v_h)) @ cur_rot
    root.rotation_euler = rot_m.to_euler("XYZ")
    bpy.context.view_layer.update()

    # Step 1: Ensure slide is ALWAYS on TOP (+Z) and grip points DOWN (-Z).
    bmin, bmax = _world_bbox_exact(meshes)
    h = max(1e-5, bmax.z - bmin.z)
    z_top_thresh = bmax.z - 0.30 * h
    z_bot_thresh = bmin.z + 0.30 * h
    top_xs: list[float] = []
    bot_xs: list[float] = []
    for m in meshes:
        if not _is_renderable_mesh(m):
            continue
        mw = m.matrix_world
        n_v = len(m.data.vertices)
        step = max(1, n_v // 4000)
        for _iv in range(0, n_v, step):
            p = mw @ m.data.vertices[_iv].co
            if p.z > z_top_thresh:
                top_xs.append(p.x)
            elif p.z < z_bot_thresh:
                bot_xs.append(p.x)

    flipped_x = False
    top_x_range = (max(top_xs) - min(top_xs)) if top_xs else 0.0
    bot_x_range = (max(bot_xs) - min(bot_xs)) if bot_xs else 0.0
    if bot_x_range > top_x_range:
        rot_m = Matrix.Rotation(math.pi, 3, "X") @ root.rotation_euler.to_matrix()
        root.rotation_euler = rot_m.to_euler("XYZ")
        bpy.context.view_layer.update()
        flipped_x = True

    # Step 2: Ensure grip sits at rear (-X) and muzzle points forward (+X).
    bmin, bmax = _world_bbox_exact(meshes)
    h = max(1e-5, bmax.z - bmin.z)
    mid_x = 0.5 * (bmin.x + bmax.x)
    z_grip_thresh = bmin.z + 0.30 * h
    grip_xs: list[float] = []
    for m in meshes:
        if not _is_renderable_mesh(m):
            continue
        mw = m.matrix_world
        n_v = len(m.data.vertices)
        step = max(1, n_v // 4000)
        for _iv in range(0, n_v, step):
            p = mw @ m.data.vertices[_iv].co
            if p.z < z_grip_thresh:
                grip_xs.append(p.x)

    flipped_z = False
    avg_grip_x = (sum(grip_xs) / len(grip_xs)) if grip_xs else mid_x
    if grip_xs and avg_grip_x > mid_x:
        rot_m = Matrix.Rotation(math.pi, 3, "Z") @ root.rotation_euler.to_matrix()
        root.rotation_euler = rot_m.to_euler("XYZ")
        bpy.context.view_layer.update()
        flipped_z = True

    print(
        f"[Hero Glock Align] top_x_range={top_x_range:.4f} bot_x_range={bot_x_range:.4f} "
        f"flipped_x={flipped_x} avg_grip_x={avg_grip_x:.4f} mid_x={mid_x:.4f} flipped_z={flipped_z}"
    )

    # Uniform scale to exact Glock-19 length = 0.192 m (preserving any pre-existing root scale factor)
    bmin, bmax = _world_bbox_exact(meshes)
    cur_len = max(1e-4, bmax.x - bmin.x)
    sc = 0.192 / cur_len
    root.scale = Vector((root.scale.x * sc, root.scale.y * sc, root.scale.z * sc))
    bpy.context.view_layer.update()

    # Seat any protruding magazine sub-mesh flush against the magwell BEFORE final world bbox centering!
    _seat_protruding_magazine(meshes)

    # Center exact world bbox at (0, 0, 0) before parenting under glock_outer
    bmin, bmax = _world_bbox_exact(meshes)
    center = 0.5 * (bmin + bmax)
    root.location -= Vector((center.x, center.y, center.z))
    bpy.context.view_layer.update()


def _has_ancestor_in(obj: bpy.types.Object, obj_set: set[bpy.types.Object]) -> bool:
    cur = obj.parent
    while cur is not None:
        if cur in obj_set:
            return True
        cur = cur.parent
    return False


def _seat_protruding_magazine(meshes: list[bpy.types.Object]) -> bool:
    """
    Universal topological `bmesh` connected-island magazine seating across ALL `render_meshes`.
    Handles unified single-mesh firearms (e.g. Blendkit P320 `78f8c399` where slide, frame, trigger,
    and magazine are disconnected `bmesh` islands inside 1 `Mesh`), unnamed magazine sub-meshes,
    multi-island magazines (baseplate + separate mag tube), and welded 1-island manifold meshes.
    Slides the protruding magazine upward along the ~14° P320 grip chute (`delta_w = (0.24 * dz, 0, dz)`)
    leaving a crisp `3.5 mm` flush baseplate lip beneath the magwell!
    """
    bpy.context.view_layer.update()
    render_meshes = [m for m in meshes if _is_renderable_mesh(m)]
    if not render_meshes:
        return False

    overall_bmin, overall_bmax = _world_bbox_exact(render_meshes)
    gun_len = max(1e-5, float(overall_bmax.x - overall_bmin.x))
    gun_h = max(1e-5, float(overall_bmax.z - overall_bmin.z))

    mesh_bms: list[tuple[bpy.types.Object, bmesh.types.BMesh]] = []
    all_islands: list[dict[str, Any]] = []

    try:
        for mesh_idx, m in enumerate(render_meshes):
            bm = bmesh.new()
            bm.from_mesh(m.data)
            bm.verts.ensure_lookup_table()
            mesh_bms.append((m, bm))

            mw = m.matrix_world.copy()
            n_verts = len(bm.verts)
            visited = bytearray(n_verts)
            for v0 in bm.verts:
                i0 = v0.index
                if visited[i0]:
                    continue
                visited[i0] = 1
                comp_indices = [i0]
                q_head = 0
                pw0 = mw @ v0.co
                ix0 = ix1 = float(pw0.x)
                iy0 = iy1 = float(pw0.y)
                iz0 = iz1 = float(pw0.z)
                while q_head < len(comp_indices):
                    vi = comp_indices[q_head]
                    q_head += 1
                    v_cur = bm.verts[vi]
                    for e in v_cur.link_edges:
                        v_nb = e.other_vert(v_cur)
                        ni = v_nb.index
                        if not visited[ni]:
                            visited[ni] = 1
                            comp_indices.append(ni)
                            pw = mw @ v_nb.co
                            px, py, pz = float(pw.x), float(pw.y), float(pw.z)
                            if px < ix0:
                                ix0 = px
                            elif px > ix1:
                                ix1 = px
                            if py < iy0:
                                iy0 = py
                            elif py > iy1:
                                iy1 = py
                            if pz < iz0:
                                iz0 = pz
                            elif pz > iz1:
                                iz1 = pz
                all_islands.append(
                    {
                        "id": len(all_islands),
                        "mesh_idx": mesh_idx,
                        "vert_indices": comp_indices,
                        "imin": Vector((ix0, iy0, iz0)),
                        "imax": Vector((ix1, iy1, iz1)),
                    }
                )

        if not all_islands:
            return False

        # Fallback if the entire gun is 1 single welded manifold island: smoothly tuck narrow
        # protruding magazine stick-out below the flared magwell lip (z < bmin.z + 12mm -> bmin.z + 10mm)
        if len(all_islands) == 1:
            m0, bm0 = mesh_bms[0]
            mw0 = m0.matrix_world.copy()
            try:
                inv_mw3 = mw0.to_3x3().inverted()
            except ValueError:
                return False
            z_lip = float(overall_bmin.z) + 0.012
            z_target_floor = float(overall_bmin.z) + 0.010
            x_grip_limit = float(overall_bmin.x) + 0.55 * gun_len
            tucked_verts = 0
            for v in bm0.verts:
                pw = mw0 @ v.co
                if pw.z < z_lip and pw.x < x_grip_limit:
                    u = max(0.0, min(1.0, (float(pw.z) - float(overall_bmin.z)) / 0.012))
                    z_new = z_target_floor + u * (z_lip - z_target_floor)
                    dz_v = z_new - float(pw.z)
                    if dz_v > 1e-6:
                        v.co += inv_mw3 @ Vector((0.24 * dz_v, 0.0, dz_v))
                        tucked_verts += 1
            if tucked_verts > 0:
                bm0.to_mesh(m0.data)
                m0.data.update()
                bpy.context.view_layer.update()
                print(
                    f"[Hero Gun MagSeat] Seated welded 1-island manifold mag stick-out "
                    f"({tucked_verts} verts tucked up to +10.0mm along ~14 deg chute)"
                )
                return True
            return False

        # Primary topological check: bottom magazine / baseplate island(s) (< 55% gun barrel-to-beavertail X length)
        mag_ids: set[int] = set()
        for isl in all_islands:
            isl_dx = float(isl["imax"].x - isl["imin"].x)
            if float(isl["imin"].z) <= float(overall_bmin.z) + 0.002 and isl_dx < 0.55 * gun_len:
                mag_ids.add(isl["id"])

        if not mag_ids:
            return False

        # Include co-axial internal mag-tube/spring islands resting right inside a separate floorplate
        bp_islands = [isl for isl in all_islands if isl["id"] in mag_ids]
        bp_min_x = min(float(isl["imin"].x) for isl in bp_islands)
        bp_max_x = max(float(isl["imax"].x) for isl in bp_islands)
        bp_dx = max(1e-5, bp_max_x - bp_min_x)
        bp_dy = max(float(isl["imax"].y - isl["imin"].y) for isl in bp_islands)

        for isl in all_islands:
            if isl["id"] in mag_ids:
                continue
            isl_dx = float(isl["imax"].x - isl["imin"].x)
            isl_dy = float(isl["imax"].y - isl["imin"].y)
            if (
                isl_dx < 0.55 * gun_len
                and float(isl["imin"].z) <= float(overall_bmin.z) + 0.0065
                and isl_dy <= bp_dy * 1.05
                and float(isl["imin"].x) >= bp_min_x - 0.005
                and float(isl["imax"].x) <= bp_max_x + 0.035
            ):
                mag_ids.add(isl["id"])

        other_grip_zs: list[float] = []
        for isl in all_islands:
            if isl["id"] in mag_ids:
                continue
            isl_dx = float(isl["imax"].x - isl["imin"].x)
            isl_dy = float(isl["imax"].y - isl["imin"].y)
            in_grip_region = float(isl["imax"].z) > float(overall_bmin.z) + 0.20 * gun_h
            is_flared_magwell = (
                float(isl["imin"].z) > float(overall_bmin.z) + 0.007
                and isl_dx > bp_dx * 1.10
                and isl_dy > bp_dy * 1.08
            )
            if in_grip_region or is_flared_magwell:
                other_grip_zs.append(float(isl["imin"].z))

        if not other_grip_zs:
            return False

        non_mag_min_z = min(other_grip_zs)
        if non_mag_min_z - float(overall_bmin.z) <= 0.0045:
            return False

        dz = min(0.022, (non_mag_min_z - 0.0035) - float(overall_bmin.z))
        if dz <= 0.0:
            return False

        delta_w = Vector((0.24 * dz, 0.0, dz))
        islands_by_mesh: dict[int, list[dict[str, Any]]] = {}
        for isl in all_islands:
            if isl["id"] in mag_ids:
                islands_by_mesh.setdefault(int(isl["mesh_idx"]), []).append(isl)

        updated_data_ptrs: set[int] = set()
        for mesh_idx, mesh_isls in islands_by_mesh.items():
            m_obj, bm_obj = mesh_bms[mesh_idx]
            d_ptr = m_obj.data.as_pointer() if hasattr(m_obj.data, "as_pointer") else id(m_obj.data)
            if d_ptr in updated_data_ptrs:
                continue
            updated_data_ptrs.add(d_ptr)
            try:
                delta_local = m_obj.matrix_world.to_3x3().inverted() @ delta_w
            except ValueError:
                continue
            for isl in mesh_isls:
                for vi in isl["vert_indices"]:
                    bm_obj.verts[vi].co += delta_local
            bm_obj.to_mesh(m_obj.data)
            m_obj.data.update()

        bpy.context.view_layer.update()
        print(
            f"[Hero Gun MagSeat] Seated bmesh magazine island(s) by dz=+{dz * 1000.0:.1f}mm "
            f"(dx=+{0.24 * dz * 1000.0:.1f}mm, islands={len(mag_ids)}/{len(all_islands)})"
        )
        return True
    finally:
        for _, bm_cleanup in mesh_bms:
            bm_cleanup.free()


def _split_and_style_glock_slide(
    glock_outer: bpy.types.Object,
    meshes: list[bpy.types.Object],
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """
    Create a dedicated `Glock_Slide_Mover` child Empty directly under `glock_outer` (unit-scale aligned +X!)
    and rig/split upper slide geometry for crisp `-0.034 m` recoil blowback.

    CRITICAL — REAL 4K PBR TEXTURE & MATERIAL PRESERVATION:
      - If a mesh already has ANY artist-authored PBR material (`TEX_IMAGE` maps or configured
        worn slide / olive-charcoal stippled grip / picatinny rail / trigger / sights shader),
        PRESERVE 100% of its original materials & UVs untouched!
      - When splitting a unified textured mesh into slide vs frame, copy `m.data.materials` into
        `slide_mesh.materials` BEFORE `bm_slide.to_mesh(slide_mesh)` so every face keeps its exact UV texture!
      - Apply fallback `mats["glock_slide"]` / `mats["glock_polymer"]` ONLY when a mesh has ZERO real materials.
    """
    slide_mover = bpy.data.objects.new("Glock_Slide_Mover", None)
    slide_mover.empty_display_type = "PLAIN_AXES"
    slide_mover.empty_display_size = 0.04
    col.objects.link(slide_mover)
    slide_mover.parent = glock_outer
    slide_mover.location = Vector((0.0, 0.0, 0.0))

    bpy.context.view_layer.update()
    bmin, bmax = _world_bbox_exact(meshes)
    z_split = bmin.z + 0.68 * (bmax.z - bmin.z)  # Top 32% = slide + sights

    slide_assigned = 0
    preserved_4k_count = 0
    fallback_styled_count = 0
    slide_candidates: list[bpy.types.Object] = []

    _SLIDE_TOKENS = ("slide", "sight", "ejector", "extractor", "striker", "breech", "optic", "rear_plate")
    _FRAME_TOKENS = (
        "frame", "grip", "trigger", "rail", "mag", "lower", "body",
        "guard", "pin", "catch", "lever", "beavertail", "takedown", "spring", "rod",
    )

    for m in list(meshes):
        if not _is_renderable_mesh(m):
            continue
        low = m.name.lower()
        has_pbr = _mesh_has_real_pbr_material(m)
        mb_min, mb_max = _world_bbox_exact([m])

        is_slide_tok = any(tok in low for tok in _SLIDE_TOKENS)
        is_frame_tok = any(tok in low for tok in _FRAME_TOKENS)
        is_barrel_tok = "barrel" in low

        # Case A: Dedicated slide / sight / ejector / barrel mesh
        if is_slide_tok or is_barrel_tok or (mb_min.z >= z_split - 0.008 and not is_frame_tok):
            if has_pbr:
                preserved_4k_count += 1
            else:
                m.data.materials.clear()
                m.data.materials.append(mats["glock_slide"])
                for p in m.data.polygons:
                    p.material_index = 0
                fallback_styled_count += 1
            if not is_barrel_tok and not is_frame_tok:
                slide_candidates.append(m)

        # Case B: Unified mesh containing BOTH slide and frame -> split cleanly at z_split!
        elif not is_frame_tok and mb_max.z > z_split + 0.008 and mb_min.z < z_split - 0.015:
            bm_slide = bmesh.new()
            bm_frame = bmesh.new()
            bm_src = bmesh.new()
            bm_src.from_mesh(m.data)
            mw = m.matrix_world.copy()
            bm_src.faces.ensure_lookup_table()
            slide_face_ids = set()
            for f in bm_src.faces:
                fc_w = mw @ f.calc_center_median()
                if fc_w.z >= z_split:
                    slide_face_ids.add(f.index)

            if slide_face_ids and len(slide_face_ids) < len(bm_src.faces):
                orig_mats = list(m.data.materials)
                orig_obj_slots = [
                    (i, s.link, s.material)
                    for i, s in enumerate(m.material_slots)
                    if s.link == "OBJECT" and s.material is not None
                ]

                # Build split slide mesh (preserving UVs & original 4K materials!)
                bm_slide.from_mesh(m.data)
                bm_slide.faces.ensure_lookup_table()
                bmesh.ops.delete(
                    bm_slide,
                    geom=[f for f in bm_slide.faces if f.index not in slide_face_ids],
                    context="FACES",
                )
                slide_mesh = bpy.data.meshes.new(f"{m.name}_SlideSplit")
                if has_pbr:
                    # Append ALL original materials BEFORE to_mesh so every face keeps exact 4K UV texture!
                    for orig_mat in orig_mats:
                        slide_mesh.materials.append(orig_mat)
                    bm_slide.to_mesh(slide_mesh)
                    preserved_4k_count += 1
                else:
                    for f in bm_slide.faces:
                        f.material_index = 0
                    slide_mesh.materials.append(mats["glock_slide"])
                    bm_slide.to_mesh(slide_mesh)
                    for p in slide_mesh.polygons:
                        p.use_smooth = True
                    fallback_styled_count += 1

                slide_obj = bpy.data.objects.new(f"{m.name}_SlideSplit", slide_mesh)
                col.objects.link(slide_obj)
                if has_pbr and orig_obj_slots:
                    for slot_idx, link_mode, slot_mat in orig_obj_slots:
                        if slot_idx < len(slide_obj.material_slots):
                            slide_obj.material_slots[slot_idx].link = link_mode
                            slide_obj.material_slots[slot_idx].material = slot_mat
                slide_obj.parent = slide_mover
                slide_obj.matrix_world = mw

                # Rebuild lower frame mesh in-place (preserving original 4K materials & UVs!)
                bm_frame.from_mesh(m.data)
                bm_frame.faces.ensure_lookup_table()
                bmesh.ops.delete(
                    bm_frame,
                    geom=[f for f in bm_frame.faces if f.index in slide_face_ids],
                    context="FACES",
                )
                if has_pbr:
                    bm_frame.to_mesh(m.data)
                else:
                    for f in bm_frame.faces:
                        f.material_index = 0
                    m.data.materials.clear()
                    m.data.materials.append(mats["glock_polymer"])
                    bm_frame.to_mesh(m.data)
                    for p in m.data.polygons:
                        p.use_smooth = True
                slide_assigned += 1
            else:
                if has_pbr:
                    preserved_4k_count += 1
                else:
                    m.data.materials.clear()
                    m.data.materials.append(mats["glock_polymer"])
                    for p in m.data.polygons:
                        p.material_index = 0
                    fallback_styled_count += 1

            bm_slide.free()
            bm_frame.free()
            bm_src.free()

        # Case C: Lower frame / grip / trigger / picatinny rail / magazine mesh
        else:
            if has_pbr:
                preserved_4k_count += 1
            else:
                m.data.materials.clear()
                m.data.materials.append(mats["glock_polymer"])
                for p in m.data.polygons:
                    p.material_index = 0
                fallback_styled_count += 1

    # Re-parent dedicated slide meshes cleanly to slide_mover (skipping children of already-selected slide parts)
    slide_cand_set = set(slide_candidates)
    for m in slide_candidates:
        if _has_ancestor_in(m, slide_cand_set):
            continue
        mw = m.matrix_world.copy()
        m.parent = slide_mover
        m.matrix_world = mw
        slide_assigned += 1

    # Enrich gunmetal contrast & clamp minimum roughness (>= 0.34) across slide + frame
    all_styled_meshes = list(meshes) + [c for c in slide_mover.children if _is_renderable_mesh(c)]
    _enrich_gunmetal_contrast(all_styled_meshes)

    print(
        f"[Hero Handgun] Preserved 4K PBR materials on {preserved_4k_count} mesh(es), "
        f"fallback-styled {fallback_styled_count} untextured mesh(es), "
        f"rigged {slide_assigned} animated slide part(s)."
    )
    return slide_mover


def _node_tree_is_emissive(nt: Any, visited: set[int] | None = None) -> bool:
    """Return True if `nt` actively emits light (e.g. glowing tritium iron sights / optic reticle)."""
    if nt is None:
        return False
    if visited is None:
        visited = set()
    ptr = nt.as_pointer() if hasattr(nt, "as_pointer") else id(nt)
    if ptr in visited:
        return False
    visited.add(ptr)
    for node in getattr(nt, "nodes", []):
        if node.type == "EMISSION":
            s_in = node.inputs.get("Strength")
            c_in = node.inputs.get("Color")
            s_on = s_in is not None and (s_in.is_linked or float(s_in.default_value) > 0.02)
            c_on = c_in is not None and (
                c_in.is_linked
                or max(float(c_in.default_value[0]), float(c_in.default_value[1]), float(c_in.default_value[2])) > 0.02
            )
            if s_on and c_on:
                return True
        elif node.type == "BSDF_PRINCIPLED":
            es_in = node.inputs.get("Emission Strength")
            ec_in = node.inputs.get("Emission Color") or node.inputs.get("Emission")
            s_on = es_in is not None and (es_in.is_linked or float(es_in.default_value) > 0.02)
            c_on = ec_in is not None and (
                ec_in.is_linked
                or max(float(ec_in.default_value[0]), float(ec_in.default_value[1]), float(ec_in.default_value[2])) > 0.02
            )
            if s_on and c_on:
                return True
        elif node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
            if _node_tree_is_emissive(node.node_tree, visited):
                return True
    return False


def _is_linked_base_color_bright(bc_in: Any, bsdf_node: Any) -> bool:
    """Detect overly bright linked 4K albedo maps or procedural silver/grey metal graphs."""
    queue: list[Any] = [lk.from_node for lk in bc_in.links]
    seen_nodes: set[int] = set()
    tex_imgs: list[Any] = []
    has_bright_stop = False

    while queue and len(seen_nodes) < 28:
        cur = queue.pop(0)
        if cur is None:
            continue
        nid = cur.as_pointer() if hasattr(cur, "as_pointer") else id(cur)
        if nid in seen_nodes:
            continue
        seen_nodes.add(nid)
        if cur.type == "TEX_IMAGE" and getattr(cur, "image", None) is not None:
            tex_imgs.append(cur.image)
        elif cur.type == "VALTORGB" and getattr(cur, "color_ramp", None) is not None:
            for elem in cur.color_ramp.elements:
                if max(float(elem.color[0]), float(elem.color[1]), float(elem.color[2])) > 0.35:
                    has_bright_stop = True
        else:
            for inp in getattr(cur, "inputs", []):
                if not inp.is_linked and inp.type == "RGBA":
                    dv = inp.default_value
                    if max(float(dv[0]), float(dv[1]), float(dv[2])) > 0.35:
                        has_bright_stop = True
        for inp in getattr(cur, "inputs", []):
            for lk in inp.links:
                queue.append(lk.from_node)

    if tex_imgs:
        checked_any = False
        for img in tex_imgs:
            w, h = int(img.size[0]), int(img.size[1])
            ch = int(getattr(img, "channels", 4) or 4)
            if np is not None and 0 < w * h <= 4096 * 4096 and ch >= 3:
                try:
                    buf = np.empty(w * h * ch, dtype=np.float32)
                    img.pixels.foreach_get(buf)
                    rgb = buf.reshape((-1, ch))
                    sub = rgb[:: max(1, len(rgb) // 2048), :3]
                    mx_c = sub.max(axis=1)
                    act = mx_c[mx_c > 0.015]
                    mean_act = float(act.mean()) if len(act) > 0 else float(mx_c.mean())
                    checked_any = True
                    if mean_act > 0.18:
                        return True
                except Exception:  # noqa: BLE001
                    pass
        if checked_any:
            return False

    if has_bright_stop:
        return True
    met_in = bsdf_node.inputs.get("Metallic")
    if met_in is not None and (met_in.is_linked or float(met_in.default_value) > 0.35):
        return True
    return False


def _enrich_gunmetal_contrast(meshes: list[bpy.types.Object]) -> None:
    """
    Prevent sky-dome specular glare washout on tactical P320 dark nitride slide & matte charcoal frame:
      - Leaves emissive materials (glowing tritium sights / optic dots) 100% untouched.
      - Clamps `Roughness >= 0.34` (`MAXIMUM` math node when linked, floor when unlinked).
      - Multiplies unlinked light-grey (`> 0.35`) or overly bright linked `Base Color` by
        `(0.38, 0.40, 0.44, 1.0)` with idempotent `"VestGunmetal_Contrast"` node tag.
    """
    unique_mats: list[bpy.types.Material] = []
    seen_mat_ptrs: set[int] = set()
    for m in meshes:
        if m is None or m.type != "MESH" or not m.data:
            continue
        cand_mats = list(m.data.materials) + [s.material for s in getattr(m, "material_slots", [])]
        for mat in cand_mats:
            if mat is None or not getattr(mat, "use_nodes", False) or mat.node_tree is None:
                continue
            mp = mat.as_pointer() if hasattr(mat, "as_pointer") else id(mat)
            if mp not in seen_mat_ptrs:
                seen_mat_ptrs.add(mp)
                unique_mats.append(mat)

    adjusted_count = 0
    visited_trees: set[int] = set()

    def _polish_tree(nt: Any) -> bool:
        t_ptr = nt.as_pointer() if hasattr(nt, "as_pointer") else id(nt)
        if t_ptr in visited_trees:
            return False
        visited_trees.add(t_ptr)
        changed = False

        for node in list(nt.nodes):
            if node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
                if _polish_tree(node.node_tree):
                    changed = True
            elif node.type == "BSDF_GLOSSY":
                r_g = node.inputs.get("Roughness")
                if r_g is not None and not r_g.is_linked and float(r_g.default_value) < 0.34:
                    r_g.default_value = 0.34
                    changed = True
            elif node.type == "BSDF_PRINCIPLED":
                # 1. Clamp Roughness floor >= 0.34 to stop sky-dome mirror washout
                r_in = node.inputs.get("Roughness")
                if r_in is not None:
                    if r_in.is_linked:
                        if not getattr(r_in.links[0].from_node, "name", "").startswith("VestGunmetal_RoughFloor"):
                            src_sock = r_in.links[0].from_socket
                            nt.links.remove(r_in.links[0])
                            rmax = nt.nodes.new("ShaderNodeMath")
                            rmax.name = f"VestGunmetal_RoughFloor_{node.name}"
                            rmax.operation = "MAXIMUM"
                            rmax.location = (node.location.x - 220, node.location.y - 140)
                            rmax.inputs[1].default_value = 0.34
                            nt.links.new(src_sock, rmax.inputs[0])
                            nt.links.new(rmax.outputs[0], r_in)
                            changed = True
                    elif float(r_in.default_value) < 0.34:
                        r_in.default_value = 0.34
                        changed = True

                cw_in = node.inputs.get("Coat Weight")
                cr_in = node.inputs.get("Coat Roughness")
                if cw_in is not None and cr_in is not None and (cw_in.is_linked or float(cw_in.default_value) > 0.05):
                    if not cr_in.is_linked and float(cr_in.default_value) < 0.32:
                        cr_in.default_value = 0.32
                        changed = True

                # 2. Darken unlinked light-grey (> 0.35) or overly bright Base Color -> dark gunmetal
                bc_in = node.inputs.get("Base Color")
                if bc_in is not None:
                    already_tagged = bc_in.is_linked and getattr(
                        bc_in.links[0].from_node, "name", ""
                    ).startswith("VestGunmetal_Contrast")
                    if not already_tagged:
                        if not bc_in.is_linked:
                            dv = bc_in.default_value
                            should_darken = max(float(dv[0]), float(dv[1]), float(dv[2])) > 0.35
                        else:
                            should_darken = _is_linked_base_color_bright(bc_in, node)

                        if should_darken:
                            mix = nt.nodes.new("ShaderNodeMix")
                            mix.name = f"VestGunmetal_Contrast_{node.name}"
                            mix.data_type = "RGBA"
                            mix.blend_type = "MULTIPLY"
                            mix.location = (node.location.x - 220, node.location.y + 80)
                            rgba_in = [s for s in mix.inputs[2:] if s.type == "RGBA"]
                            rgba_out = [s for s in mix.outputs if s.type == "RGBA"]
                            mix.inputs[0].default_value = 1.0
                            rgba_in[1].default_value = (0.38, 0.40, 0.44, 1.0)
                            if bc_in.is_linked:
                                src_link = bc_in.links[0]
                                src_sock = src_link.from_socket
                                nt.links.remove(src_link)
                                nt.links.new(src_sock, rgba_in[0])
                            else:
                                rgba_in[0].default_value = tuple(bc_in.default_value)
                            nt.links.new(rgba_out[0], bc_in)
                            changed = True
        return changed

    for mat in unique_mats:
        if _node_tree_is_emissive(mat.node_tree):
            continue
        if _polish_tree(mat.node_tree):
            adjusted_count += 1

    if adjusted_count > 0:
        print(
            f"[Hero Handgun] Enriched gunmetal contrast & roughness>=0.34 on "
            f"{adjusted_count}/{len(unique_mats)} non-emissive material(s)"
        )


def _build_procedural_glock_fallback(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Safety fallback only if all Blendkit downloads are unreachable."""
    root = bpy.data.objects.new("Hero_Glock_Root", None)
    col.objects.link(root)
    slide_mover = bpy.data.objects.new("Glock_Slide_Mover", None)
    col.objects.link(slide_mover)
    slide_mover.parent = root

    # Slide block
    bm = bmesh.new()
    bmesh.ops.create_cube(
        bm,
        size=1.0,
        matrix=Matrix.Diagonal((0.186, 0.026, 0.028, 1.0)) @ Matrix.Translation((0.0, 0.0, 0.022)),
    )
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect="EDGES")
    sm = bpy.data.meshes.new("Glock_Slide_Fallback")
    sm.materials.append(mats["glock_slide"])
    bm.to_mesh(sm)
    bm.free()
    so = bpy.data.objects.new("Glock_Slide_Fallback", sm)
    col.objects.link(so)
    so.parent = slide_mover

    # Frame + grip
    bm2 = bmesh.new()
    bmesh.ops.create_cube(
        bm2,
        size=1.0,
        matrix=Matrix.Diagonal((0.180, 0.025, 0.022, 1.0)) @ Matrix.Translation((-0.002, 0.0, -0.002)),
    )
    bmesh.ops.create_cube(
        bm2,
        size=1.0,
        matrix=Matrix.Translation((-0.058, 0.0, -0.056))
        @ Matrix.Rotation(math.radians(-18.0), 4, "Y")
        @ Matrix.Diagonal((0.044, 0.026, 0.098, 1.0)),
    )
    bmesh.ops.bevel(bm2, geom=list(bm2.edges), offset=0.002, segments=2, affect="EDGES")
    fm = bpy.data.meshes.new("Glock_Frame_Fallback")
    fm.materials.append(mats["glock_polymer"])
    bm2.to_mesh(fm)
    bm2.free()
    fo = bpy.data.objects.new("Glock_Frame_Fallback", fm)
    col.objects.link(fo)
    fo.parent = root
    return root, slide_mover


def build_hero_glock(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    """
    Load photoreal 4K Tactical P320 Handgun (`p320_tactical_blendkit` primary -> `glock_4k_blendkit` ->
    `glock_clean_blendkit`), preserve 100% of real 4K PBR worn dark slide, stippled olive-charcoal grip,
    picatinny rail, trigger & sights, align +X, seat protruding magazine flush against magwell, rig
    `-0.034 m` slide blowback, report exact vertex-level Frame-1 `grip_center_world` / `trigger_world`,
    and build V5 explosive multi-layer gunfire VFX keyed cleanly off `C.EV["gunshot"]`.
    """
    glock_outer = bpy.data.objects.new("Hero_Glock_Anchor", None)
    glock_outer.empty_display_type = "PLAIN_AXES"
    glock_outer.empty_display_size = 0.06
    col.objects.link(glock_outer)

    loaded_root = None
    slide_mover = None
    loaded_key = "procedural_fallback"
    for aid_key in ("p320_tactical_blendkit", "glock_4k_blendkit", "glock_clean_blendkit"):
        aid = C.ASSET_IDS.get(aid_key)
        if not aid:
            continue
        try:
            res = cc0.load_blendkit_model(
                aid,
                root_name=f"Blendkit_{aid_key}",
                collection=col,
            )
            if res is not None:
                loaded_root = res if isinstance(res, bpy.types.Object) else res.get("root")
                if loaded_root is not None:
                    loaded_key = aid_key
                    print(f"[Hero Handgun] Loaded real Blendkit tactical handgun ({aid_key}: {aid[:8]})")
                    break
        except Exception as exc:  # noqa: BLE001
            print(f"[Hero Handgun Notice] {aid_key} skipped: {exc}")

    if loaded_root is not None:
        all_objs = _link_tree_to_col(loaded_root, col)
        meshes = [o for o in all_objs if _is_renderable_mesh(o)]
        _align_glock_to_plus_x(loaded_root, meshes)
        # Re-parent under glock_outer preserving aligned & flush-mag-seated local transform
        loaded_root.parent = glock_outer
        slide_mover = _split_and_style_glock_slide(glock_outer, meshes, col, mats)
    else:
        loaded_root, slide_mover = _build_procedural_glock_fallback(col, mats)
        loaded_root.parent = glock_outer

    # Place handgun at exact Frame-1 rest pose & measure exact vertex-level grip, trigger & muzzle coords!
    glock_outer.rotation_mode = "XYZ"
    glock_outer.location = Vector(C.GUN_REST_POS)
    glock_outer.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    if slide_mover is not None:
        slide_mover.location = Vector((0.0, 0.0, 0.0))
    bpy.context.view_layer.update()

    all_glock_objs = _link_tree_to_col(glock_outer, col)
    render_glock_meshes = [o for o in all_glock_objs if _is_renderable_mesh(o)]
    bmin_w, bmax_w = _world_bbox_exact(render_glock_meshes)

    grip_center_world = Vector((
        bmin_w.x + 0.24 * (bmax_w.x - bmin_w.x),
        0.5 * (bmin_w.y + bmax_w.y),
        bmin_w.z + 0.34 * (bmax_w.z - bmin_w.z),
    ))
    trigger_world = Vector((
        bmin_w.x + 0.48 * (bmax_w.x - bmin_w.x),
        0.5 * (bmin_w.y + bmax_w.y),
        bmin_w.z + 0.55 * (bmax_w.z - bmin_w.z),
    ))
    muzzle_tip_world = Vector((
        bmax_w.x + 0.002,
        0.5 * (bmin_w.y + bmax_w.y),
        max(C.GUN_MUZZLE_POS[2], bmin_w.z + 0.78 * (bmax_w.z - bmin_w.z)),
    ))
    muzzle_local = glock_outer.matrix_world.inverted() @ muzzle_tip_world
    print(
        f"[Hero Handgun Frame-1 Bounds ({loaded_key})] bmin={tuple(round(v, 4) for v in bmin_w)} "
        f"bmax={tuple(round(v, 4) for v in bmax_w)} "
        f"grip={tuple(round(v, 4) for v in grip_center_world)} "
        f"trigger={tuple(round(v, 4) for v in trigger_world)} "
        f"muzzle={tuple(round(v, 4) for v in muzzle_tip_world)}"
    )

    f_shot = int(C.EV["gunshot"])                       # 33
    f_slide_ret = int(C.EV["slide_return"])             # 46
    f_1a_end = int(C.SUB_SHOTS["1A_gun_aim_fire"][1])   # 54 (exact match to Shooter_Hand hide frame!)
    f_b1_end = int(C.BEATS["beat1_shoot_wide"][1])      # 144
    qa_b1 = {qf for qf in C.QA_KEY_FRAMES if 1 <= qf <= f_b1_end}

    # Animate handgun recoil muzzle flip (synced 1:1 to C.glock_recoil_at) & -0.034m slide blowback
    peak_slide_abs = abs(float(C.glock_recoil_at(float(C.EV["slide_max_back"]))["slide_dx"])) or 0.032
    slide_scale = max(1.0, 0.034 / peak_slide_abs)
    rx_base, rz_base = 0.0, 0.0
    sample_frames = sorted(
        set(range(1, f_slide_ret + 24, 2))
        | set(range(max(1, f_shot - 1), f_slide_ret + 18))
        | {1, int(C.EV["trigger_pull"]), f_1a_end, f_b1_end}
        | qa_b1
    )
    for f in sample_frames:
        rec = C.glock_recoil_at(float(f))
        pitch_deg = float(rec["pitch_deg"])
        glock_outer.location = Vector((
            C.GUN_REST_POS[0] + float(rec["kick_dx"]),
            C.GUN_REST_POS[1],
            C.GUN_REST_POS[2] + 0.004 * (pitch_deg / 9.5),
        ))
        glock_outer.rotation_euler = Euler((rx_base, math.radians(-pitch_deg), rz_base), "XYZ")
        glock_outer.keyframe_insert("location", frame=f)
        glock_outer.keyframe_insert("rotation_euler", frame=f)

        if slide_mover is not None:
            # Slide blows back exact -0.034 m along aligned -X of glock_outer across EV["gunshot"]..EV["slide_return"]!
            slide_mover.location = Vector((float(rec["slide_dx"]) * slide_scale, 0.0, 0.0))
            slide_mover.keyframe_insert("location", frame=f)

    # Show handgun ONLY across Beat 1A (`1..f_1a_end`), matching Shooter_Hand hide frame (`f=55`) so zero unheld pistol floats!
    for obj in all_glock_objs:
        if obj.type == "MESH" and not _is_renderable_mesh(obj):
            continue
        _set_visibility_window(obj, 1, f_1a_end)

    # ── Ejecting 9mm Brass Shell Casing (`EV["shell_eject_start"]..min(EV["shell_eject_end"], f_1a_end + 38)`) ──
    f_ej_0 = int(C.EV["shell_eject_start"])
    f_ej_1 = min(int(C.EV["shell_eject_end"]), f_1a_end + 38)
    casing_obj = _build_brass_casing(col, mats)
    casing_obj.rotation_mode = "XYZ"
    casing_frames = sorted(
        set(range(f_ej_0, f_ej_1 + 1, 2))
        | {f_ej_0, f_shot + 3, f_slide_ret, f_1a_end, f_ej_1}
        | {qf for qf in qa_b1 if f_ej_0 <= qf <= f_ej_1}
    )
    for f in casing_frames:
        cx, cy, cz, rx, ry, rz = C.shell_casing_world_at(float(f))
        casing_obj.location = Vector((cx, cy, cz))
        casing_obj.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
        casing_obj.keyframe_insert("location", frame=f)
        casing_obj.keyframe_insert("rotation_euler", frame=f)
    _set_visibility_window(casing_obj, f_ej_0, f_ej_1)

    # ── Explosive Multi-Layer Gunfire VFX (keyed cleanly off `C.EV["gunshot"]`) ──
    flame_vfx = _build_muzzle_flame_vfx(col, mats, glock_outer, muzzle_local)
    flash_light = _build_muzzle_flash_light(col)
    gunsmoke_vfx = _build_gunsmoke_plume(col, mats)

    return {
        "anchor": glock_outer,
        "slide": slide_mover,
        "casing": casing_obj,
        "flash": flame_vfx["outer"],
        "flash_core": flame_vfx["core"],
        "flash_root": flame_vfx["root"],
        "flash_light": flash_light,
        "gunsmoke": gunsmoke_vfx,
        "grip_center_world": grip_center_world,
        "trigger_world": trigger_world,
        "muzzle_world": muzzle_tip_world,
        "bmin_world": bmin_w,
        "bmax_world": bmax_w,
    }


def _build_brass_casing(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Clean rimmed 9x19mm brass shell casing (1.65x heroic scale for crisp readability in 9:16)."""
    bm = bmesh.new()
    scale_f = 1.65
    L = 0.019 * scale_f
    R = 0.00495 * scale_f
    profile = [
        (0.0, 0.0005),
        (0.0, R),
        (0.0014 * scale_f, R),
        (0.0017 * scale_f, R * 0.86),
        (0.0029 * scale_f, R * 0.86),
        (0.0033 * scale_f, R * 0.99),
        (L, R * 0.96),
        (L, R * 0.84),
        (L * 0.25, R * 0.82),
        (L * 0.25, 0.0004),
    ]
    n_seg = 28
    rings = []
    for x_p, r_p in profile:
        ring = []
        for i in range(n_seg):
            ang = 2.0 * math.pi * i / n_seg
            v = bm.verts.new((x_p - 0.5 * L, r_p * math.cos(ang), r_p * math.sin(ang)))
            ring.append(v)
        rings.append(ring)
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm.faces.new((r0[i], r1[i], r1[ni], r0[ni]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Brass_9mm_Casing")
    mesh.materials.append(mats["brass_casing"])
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("Brass_9mm_Casing", mesh)
    col.objects.link(obj)
    return obj


def _build_muzzle_flame_vfx(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    glock_outer: bpy.types.Object,
    muzzle_local: Vector,
) -> dict[str, bpy.types.Object]:
    """
    6-Frame Multi-Lobe Volumetric Muzzle Flame (`f_shot..f_shot+5`, catches Q2 `f_shot+3` AND 24fps frames!):
      1. `Muzzle_Flame_Outer_Star` (`mats["muzzle_flash"]`):
         6-wing radial fiery star blast + 6-fluted organic volumetric forward fireball plume.
      2. `Muzzle_Flame_Inner_Jet` (`mats["muzzle_flame_core"]`):
         Blazing incandescent white-gold supersonic Mach-diamond core spear + 6 inner hot darts.
    """
    f_shot = int(C.EV["gunshot"])   # 33
    f_end = f_shot + 5              # 38

    outer_mat = mats.get("muzzle_flash") or _fallback_muzzle_flame(
        "Mat_MuzzleFlash_Fallback", (1.0, 0.44, 0.06, 1.0), 16.0, 0.48
    )
    core_mat = mats.get("muzzle_flame_core") or _fallback_muzzle_flame(
        "Mat_MuzzleFlameCore_Fallback", (1.0, 0.92, 0.62, 1.0), 28.0, 0.35
    )

    flame_root = bpy.data.objects.new("Muzzle_Flame_Root", None)
    flame_root.empty_display_type = "PLAIN_AXES"
    flame_root.empty_display_size = 0.03
    col.objects.link(flame_root)
    flame_root.parent = glock_outer
    flame_root.location = muzzle_local.copy()
    flame_root.rotation_mode = "XYZ"

    # ── 1. Outer 6-Wing Volumetric Fiery Star + Fluted Forward Fireball Plume ──
    bm_out = bmesh.new()

    # 1a. Forward volumetric 6-fluted blast plume (x = 0.000 .. 0.105 m)
    plume_stations = [
        (0.000, 0.0065, 0.10),
        (0.012, 0.0185, 0.32),
        (0.028, 0.0310, 0.46),
        (0.050, 0.0335, 0.42),
        (0.074, 0.0225, 0.38),
        (0.092, 0.0105, 0.30),
        (0.106, 0.0018, 0.15),
    ]
    n_seg = 36
    rings = []
    v_back = bm_out.verts.new((-0.002, 0.0, 0.0))
    for st_idx, (xp, rp, flute_amp) in enumerate(plume_stations):
        ring = []
        twist = 0.28 * st_idx
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            lobe = (
                1.0
                + flute_amp * math.cos(6.0 * ang + twist)
                + 0.12 * math.sin(3.0 * ang - 0.5 * st_idx)
            )
            r_cur = max(0.0012, rp * lobe)
            ring.append(bm_out.verts.new((xp, r_cur * math.cos(ang), r_cur * math.sin(ang))))
        rings.append(ring)
    v_front = bm_out.verts.new((0.112, 0.0, 0.0))

    for j in range(n_seg):
        nj = (j + 1) % n_seg
        bm_out.faces.new((v_back, rings[0][nj], rings[0][j]))
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for j in range(n_seg):
            nj = (j + 1) % n_seg
            bm_out.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
    for j in range(n_seg):
        nj = (j + 1) % n_seg
        bm_out.faces.new((rings[-1][j], rings[-1][nj], v_front))

    # 1b. 6 Sculpted Volumetric Radial Fiery Star Wings right outside muzzle crown
    n_wings = 6
    for w_idx in range(n_wings):
        ang = 2.0 * math.pi * (w_idx / n_wings) + 0.18 * math.sin(w_idx * 1.7)
        wing_len = 0.056 + 0.012 * (0.5 + 0.5 * math.cos(w_idx * 2.3 + 0.4))
        fwd_sweep = 0.022 + 0.008 * (w_idx % 2)
        dir_r = Vector((fwd_sweep, wing_len * math.cos(ang), wing_len * math.sin(ang)))
        axis_u = dir_r.normalized()
        side_t = Vector((0.0, -math.sin(ang), math.cos(ang))).normalized()
        side_n = axis_u.cross(side_t).normalized()

        base_pt = Vector((0.008, 0.005 * math.cos(ang), 0.005 * math.sin(ang)))
        w_stations = [
            (0.00, 0.0075, 0.0065),
            (0.32, 0.0145, 0.0095),
            (0.68, 0.0105, 0.0068),
            (0.92, 0.0040, 0.0028),
        ]
        n_wseg = 8
        w_rings = []
        v_wbase = bm_out.verts.new(base_pt - axis_u * 0.003)
        for u_s, rt, rn in w_stations:
            ctr = base_pt + dir_r * u_s
            wr = []
            for j in range(n_wseg):
                ph = 2.0 * math.pi * j / n_wseg
                pt = ctr + side_t * (rt * math.cos(ph)) + side_n * (rn * math.sin(ph))
                wr.append(bm_out.verts.new(pt))
            w_rings.append(wr)
        v_wtip = bm_out.verts.new(base_pt + dir_r * 1.04)

        for j in range(n_wseg):
            nj = (j + 1) % n_wseg
            bm_out.faces.new((v_wbase, w_rings[0][nj], w_rings[0][j]))
        for k in range(len(w_rings) - 1):
            r0, r1 = w_rings[k], w_rings[k + 1]
            for j in range(n_wseg):
                nj = (j + 1) % n_wseg
                bm_out.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
        for j in range(n_wseg):
            nj = (j + 1) % n_wseg
            bm_out.faces.new((w_rings[-1][j], w_rings[-1][nj], v_wtip))

    bmesh.ops.recalc_face_normals(bm_out, faces=bm_out.faces)
    outer_mesh = bpy.data.meshes.new("Muzzle_Flame_Outer_Star")
    outer_mesh.materials.append(outer_mat)
    bm_out.to_mesh(outer_mesh)
    bm_out.free()
    for p in outer_mesh.polygons:
        p.use_smooth = True

    outer_obj = bpy.data.objects.new("Muzzle_Flame_Outer_Star", outer_mesh)
    col.objects.link(outer_obj)
    outer_obj.parent = flame_root
    outer_obj.rotation_mode = "XYZ"
    outer_obj.visible_shadow = False

    # ── 2. Blazing White-Gold Supersonic Inner Core Jet + 6 Hot Inner Star Darts ──
    bm_core = bmesh.new()
    core_stations = [
        (-0.002, 0.0045),
        (0.010, 0.0125),
        (0.024, 0.0175),
        (0.040, 0.0110),  # Mach shock pinch
        (0.054, 0.0145),  # Secondary bright Mach diamond
        (0.068, 0.0068),
        (0.078, 0.0012),
    ]
    n_cseg = 24
    c_rings = []
    v_cback = bm_core.verts.new((-0.004, 0.0, 0.0))
    for xp, rp in core_stations:
        cr = []
        for j in range(n_cseg):
            ang = 2.0 * math.pi * j / n_cseg
            lobe = 1.0 + 0.14 * math.cos(6.0 * ang)
            cr.append(bm_core.verts.new((xp, rp * lobe * math.cos(ang), rp * lobe * math.sin(ang))))
        c_rings.append(cr)
    v_ctip = bm_core.verts.new((0.084, 0.0, 0.0))

    for j in range(n_cseg):
        nj = (j + 1) % n_cseg
        bm_core.faces.new((v_cback, c_rings[0][nj], c_rings[0][j]))
    for k in range(len(c_rings) - 1):
        r0, r1 = c_rings[k], c_rings[k + 1]
        for j in range(n_cseg):
            nj = (j + 1) % n_cseg
            bm_core.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
    for j in range(n_cseg):
        nj = (j + 1) % n_cseg
        bm_core.faces.new((c_rings[-1][j], c_rings[-1][nj], v_ctip))

    # 6 compact white-hot inner radial darts nestled inside the outer star wings
    for w_idx in range(n_wings):
        ang = 2.0 * math.pi * (w_idx / n_wings) + 0.18 * math.sin(w_idx * 1.7)
        dart_len = 0.026 + 0.005 * (w_idx % 2)
        dir_d = Vector((0.011, dart_len * math.cos(ang), dart_len * math.sin(ang)))
        axis_u = dir_d.normalized()
        side_t = Vector((0.0, -math.sin(ang), math.cos(ang))).normalized()
        side_n = axis_u.cross(side_t).normalized()
        base_pt = Vector((0.005, 0.003 * math.cos(ang), 0.003 * math.sin(ang)))
        mid_pt = base_pt + dir_d * 0.42
        v_db = bm_core.verts.new(base_pt)
        ring_d = [
            bm_core.verts.new(mid_pt + side_t * 0.0055),
            bm_core.verts.new(mid_pt + side_n * 0.0045),
            bm_core.verts.new(mid_pt - side_t * 0.0055),
            bm_core.verts.new(mid_pt - side_n * 0.0045),
        ]
        v_dt = bm_core.verts.new(base_pt + dir_d)
        for j in range(4):
            nj = (j + 1) % 4
            bm_core.faces.new((v_db, ring_d[nj], ring_d[j]))
            bm_core.faces.new((ring_d[j], ring_d[nj], v_dt))

    bmesh.ops.recalc_face_normals(bm_core, faces=bm_core.faces)
    core_mesh = bpy.data.meshes.new("Muzzle_Flame_Inner_Jet")
    core_mesh.materials.append(core_mat)
    bm_core.to_mesh(core_mesh)
    bm_core.free()
    for p in core_mesh.polygons:
        p.use_smooth = True

    core_obj = bpy.data.objects.new("Muzzle_Flame_Inner_Jet", core_mesh)
    col.objects.link(core_obj)
    core_obj.parent = flame_root
    core_obj.rotation_mode = "XYZ"
    core_obj.visible_shadow = False

    # Dynamic 6-frame scale & fiery roll pulse across f_shot..f_shot+5 (peaking on f_shot+1..f_shot+3 for Q2 & 24fps!)
    pulse_schedule = [
        # (frame, outer_sc_xyz, core_sc_xyz, roll_deg)
        (f_shot + 0, (0.96, 0.92, 0.92), (1.12, 1.08, 1.08), 0.0),
        (f_shot + 1, (1.26, 1.24, 1.24), (1.32, 1.26, 1.26), 18.0),
        (f_shot + 2, (1.34, 1.30, 1.30), (1.22, 1.18, 1.18), -14.0),
        (f_shot + 3, (1.24, 1.20, 1.20), (1.12, 1.08, 1.08), 24.0),  # Q2 HERO (f=36)!
        (f_shot + 4, (0.90, 0.86, 0.86), (0.74, 0.70, 0.70), -10.0),
        (f_shot + 5, (0.54, 0.50, 0.50), (0.38, 0.35, 0.35), 16.0),
    ]
    for f, osc, csc, rdeg in pulse_schedule:
        outer_obj.scale = Vector(osc)
        outer_obj.rotation_euler = Euler((math.radians(rdeg), 0.0, 0.0), "XYZ")
        outer_obj.keyframe_insert("scale", frame=f)
        outer_obj.keyframe_insert("rotation_euler", frame=f)

        core_obj.scale = Vector(csc)
        core_obj.rotation_euler = Euler((math.radians(-0.7 * rdeg), 0.0, 0.0), "XYZ")
        core_obj.keyframe_insert("scale", frame=f)
        core_obj.keyframe_insert("rotation_euler", frame=f)

    for obj in (flame_root, outer_obj, core_obj):
        _set_visibility_window(obj, f_shot, f_end)

    return {"root": flame_root, "outer": outer_obj, "core": core_obj}


def _build_muzzle_flash_light(col: bpy.types.Collection) -> bpy.types.Object:
    """
    Real fiery orange Cycles point light (`Muzzle_Flash_Light`) casting warm orange firelight
    onto the P320 slide, barrel, and shooter's fingers:
      - Pos: `GUN_MUZZLE_POS + (0.045, -0.02, 0.005)`, Color: `(1.0, 0.55, 0.14)`
      - Energy keyed cleanly off `f_shot = C.EV["gunshot"]`:
        `0W` @ `f_shot-1`, `145W` @ `f_shot..f_shot+2`, `85W` @ `f_shot+3..f_shot+4`,
        `25W` @ `f_shot+5`, `0W` @ `f_shot+6`.
    """
    f_shot = int(C.EV["gunshot"])                   # 33
    f_end = f_shot + 5                              # 38
    f_b1_end = int(C.BEATS["beat1_shoot_wide"][1])  # 144

    light_data = bpy.data.lights.new(name="Muzzle_Flash_Light", type="POINT")
    light_data.color = (1.0, 0.55, 0.14)
    light_data.energy = 0.0
    light_data.shadow_soft_size = 0.045

    light_obj = bpy.data.objects.new(name="Muzzle_Flash_Light", object_data=light_data)
    col.objects.link(light_obj)
    light_obj.location = Vector((
        C.GUN_MUZZLE_POS[0] + 0.045,
        C.GUN_MUZZLE_POS[1] - 0.020,
        C.GUN_MUZZLE_POS[2] + 0.005,
    ))

    energy_keys = [
        (1, 0.0),
        (f_shot - 1, 0.0),
        (f_shot + 0, 145.0),
        (f_shot + 1, 145.0),
        (f_shot + 2, 145.0),
        (f_shot + 3, 85.0),
        (f_shot + 4, 85.0),
        (f_shot + 5, 25.0),
        (f_shot + 6, 0.0),
        (f_b1_end, 0.0),
    ]
    for f, watts in energy_keys:
        light_data.energy = watts
        light_data.keyframe_insert("energy", frame=f)
    _set_fcurve_interpolation(light_data, ("energy",), "LINEAR")
    _set_visibility_window(light_obj, f_shot, f_end)
    return light_obj


def _build_gunsmoke_plume(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> list[bpy.types.Object]:
    """
    Billowing Gunsmoke Plume (`f_shot+2 .. f_shot+37`):
    4 organic multi-harmonic displaced translucent smoke clouds using `mats["gunsmoke_puff"]`
    (with clamped LINEAR `Smoke_Fade` dissolve), expanding & drifting forward-up from the
    muzzle AND curling upward from the open slide ejection port!
    """
    f_shot = int(C.EV["gunshot"])       # 33
    f_smoke_0 = f_shot + 2              # 35
    f_smoke_0b = f_shot + 3             # 36
    f_smoke_1 = f_shot + 37             # 70

    base_smoke_mat = mats.get("gunsmoke_puff") or _fallback_gunsmoke_puff()
    mx, my, mz = C.GUN_MUZZLE_POS
    ex, ey, ez = C.GUN_EJECT_PORT

    cloud_specs = [
        # (name, seed, f_start, f_end, base_r, start_pos, end_pos, sc_start, sc_end, rot_end_deg)
        (
            "Gunsmoke_Puff_1_MuzzleLead",
            11,
            f_smoke_0,
            f_smoke_1,
            0.032,
            (mx + 0.016, my - 0.002, mz + 0.004),
            (mx + 0.165, my - 0.020, mz + 0.072),
            0.34,
            2.15,
            (42.0, -28.0, 55.0),
        ),
        (
            "Gunsmoke_Puff_2_MuzzleRise",
            23,
            f_smoke_0b,
            f_smoke_1,
            0.028,
            (mx + 0.004, my - 0.008, mz + 0.010),
            (mx + 0.095, my - 0.028, mz + 0.105),
            0.28,
            1.95,
            (-36.0, 48.0, -40.0),
        ),
        (
            "Gunsmoke_Puff_3_MuzzleVortex",
            37,
            f_smoke_0,
            f_smoke_1,
            0.029,
            (mx + 0.028, my + 0.010, mz - 0.006),
            (mx + 0.135, my + 0.018, mz + 0.044),
            0.30,
            1.88,
            (30.0, 38.0, 62.0),
        ),
        (
            "Gunsmoke_Puff_4_EjectPort",
            53,
            f_smoke_0b,
            f_smoke_1,
            0.021,
            (ex + 0.004, ey - 0.006, ez + 0.006),
            (ex - 0.020, ey - 0.034, ez + 0.096),
            0.26,
            1.72,
            (-45.0, -26.0, 48.0),
        ),
    ]

    built: list[bpy.types.Object] = []
    for name, seed, f0, f1, base_r, p0, p1, sc0, sc1, rot1 in cloud_specs:
        # Build organic displaced volumetric cloud mesh (multi-harmonic billowing lobes)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=base_r)
        for v in bm.verts:
            co = v.co
            n = co.normalized()
            lobe = (
                1.0
                + 0.24 * math.sin(3.0 * n.x + 2.5 * n.y + seed * 0.7)
                + 0.18 * math.cos(4.0 * n.y - 3.2 * n.z + seed * 1.3)
                + 0.14 * math.sin(5.0 * n.z + 2.8 * n.x - seed * 0.9)
            )
            # Slightly elongated billow along flow direction
            v.co = Vector((co.x * lobe * 1.18, co.y * lobe * 0.95, co.z * lobe * 0.98))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

        span_f = max(8, f1 - f0)
        fade_keys = [
            (f0 - 1, 0.00),
            (f0, 0.65),
            (min(f0 + 3, f1), 1.00),
            (f0 + int(round(0.37 * span_f)), 0.84),
            (f0 + int(round(0.65 * span_f)), 0.44),
            (f0 + int(round(0.85 * span_f)), 0.14),
            (f1, 0.00),
        ]
        puff_mat = _make_fading_gunsmoke_material(base_smoke_mat, f"Mat_{name}", fade_keys)

        mesh = bpy.data.meshes.new(name)
        mesh.materials.append(puff_mat)
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True

        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)
        obj.rotation_mode = "XYZ"
        obj.visible_shadow = False

        kf_list = sorted(
            set(range(f0, f1 + 1, 4))
            | {f0, f_shot + 3, f_shot + 5, f_shot + 11, int(C.SUB_SHOTS["1A_gun_aim_fire"][1]), f1}
        )
        for f in kf_list:
            if f < f0 or f > f1:
                continue
            u = C.clamp((f - f0) / max(1.0, float(f1 - f0)), 0.0, 1.0)
            # Snappy initial muzzle blast expansion easing smoothly into lazy upward drift!
            u_pos = math.pow(u, 0.62)
            u_sc = math.pow(u, 0.54)
            obj.location = Vector((
                C.lerp(p0[0], p1[0], u_pos),
                C.lerp(p0[1], p1[1], u_pos),
                C.lerp(p0[2], p1[2], u_pos),
            ))
            sc = C.lerp(sc0, sc1, u_sc)
            obj.scale = Vector((sc * 1.08, sc, sc * 0.96))
            obj.rotation_euler = Euler((
                math.radians(rot1[0] * u),
                math.radians(rot1[1] * u),
                math.radians(rot1[2] * u),
            ), "XYZ")
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("scale", frame=f)
            obj.keyframe_insert("rotation_euler", frame=f)

        _set_visibility_window(obj, f0, f1)
        built.append(obj)

    return built



# ─────────────────────────────────────────────────────────────────────────────
# 2. BIG Heroic 9mm Copper Bullets + Beat 2B Vest-Impact Spark & Dust VFX
# ─────────────────────────────────────────────────────────────────────────────

def _create_round_nose_9mm_bullet_mesh(
    name: str,
    mat: bpy.types.Material,
    scale_mult: float = 2.15,
    with_mushroom_keys: bool = False,
) -> bpy.types.Object:
    """
    Create an exact smooth round-curved 9x19mm FMJ copper bullet pointing +X:
      - Origin sits at the NOSE TIP (x=0.0) so impact X coordinates are 0.000mm exact!
      - Rear flat beveled base sits at x = -length.
      - Optional Shape Keys (`Mushroom_Mid`, `Mushroom_Flat`) morph the front half into
        an organic flattened copper flower-pancake matching @zackdfilms macro reference!
    """
    L = 0.0156 * scale_mult   # Real 9mm FMJ length 15.6mm * heroic macro scale
    R = 0.00451 * scale_mult  # Real 9mm FMJ radius 4.51mm * heroic macro scale

    n_theta = 48
    s_vals = [0.0, 0.015, 0.05] + [0.08 + 0.92 * (i / 28.0) for i in range(1, 29)]

    def _profile_radius(s: float) -> tuple[float, float]:
        if s <= 0.015:
            return (-L, R * 0.86)
        if s <= 0.05:
            u = (s - 0.015) / 0.035
            return (-L * (1.0 - s), R * (0.86 + 0.14 * u))
        if s <= 0.44:
            return (-L * (1.0 - s), R)
        u = (s - 0.44) / 0.56
        r = R * math.sqrt(max(0.0, 1.0 - u * u))
        return (-L * (1.0 - s), max(0.00018 * scale_mult, r))

    bm = bmesh.new()
    rings = []
    v_base_center = bm.verts.new((-L, 0.0, 0.0))
    for s in s_vals:
        x_p, r_p = _profile_radius(s)
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            ring.append(bm.verts.new((x_p, r_p * math.cos(th), r_p * math.sin(th))))
        rings.append(ring)
    v_tip_center = bm.verts.new((0.0, 0.0, 0.0))

    r_first = rings[0]
    for j in range(n_theta):
        nj = (j + 1) % n_theta
        bm.faces.new((v_base_center, r_first[nj], r_first[j]))
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for j in range(n_theta):
            nj = (j + 1) % n_theta
            bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
    r_last = rings[-1]
    for j in range(n_theta):
        nj = (j + 1) % n_theta
        bm.faces.new((r_last[j], r_last[nj], v_tip_center))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)

    if with_mushroom_keys:
        sk_basis = obj.shape_key_add(name="Basis", from_mix=False)
        sk_mid = obj.shape_key_add(name="Mushroom_Mid", from_mix=False)
        sk_flat = obj.shape_key_add(name="Mushroom_Flat", from_mix=False)

        for idx, v in enumerate(mesh.vertices):
            co = v.co.copy()
            s = C.clamp(1.0 + co.x / L, 0.0, 1.0)
            rad = math.hypot(co.y, co.z)
            th = math.atan2(co.z, co.y)

            lobe = (
                1.0
                + 0.19 * math.sin(5.0 * th + 0.35)
                + 0.12 * math.cos(7.0 * th - 0.70)
                + 0.09 * math.sin(3.0 * th + 1.10)
            )
            ripple = 0.0005 * scale_mult * math.sin(9.0 * th + s * 10.0)

            # Mushroom_Mid (early flattening at Layer 3)
            if s > 0.45:
                u = (s - 0.45) / 0.55
                new_x = C.lerp(co.x, -0.20 * L, u * 0.65)
                flare = 1.0 + 0.52 * math.sin(u * math.pi * 0.85) * (0.85 + 0.15 * lobe)
                sk_mid.data[idx].co = Vector((new_x, co.y * flare, co.z * flare))
            else:
                sk_mid.data[idx].co = Vector((co.x * 0.90, co.y, co.z))

            # Mushroom_Flat (full iconic copper mushroom flower-pancake)
            if s <= 0.36:
                new_x = -L * (0.58 - 0.24 * (s / 0.36))
                sk_flat.data[idx].co = Vector((new_x, co.y * 1.03, co.z * 1.03))
            else:
                u = (s - 0.36) / 0.64
                curl_back = -0.14 * L * math.sin(u * math.pi) * (0.4 + 0.6 * u)
                new_x = C.lerp(-0.34 * L, -0.015 * L, math.pow(u, 0.45)) + curl_back + ripple
                bell = math.sin(min(1.0, u * 1.15) * math.pi * 0.78)
                target_r = R * (1.03 + 1.48 * bell * lobe)
                if rad > 1e-6:
                    scale_r = target_r / rad
                    sk_flat.data[idx].co = Vector((new_x, co.y * scale_r, co.z * scale_r))
                else:
                    sk_flat.data[idx].co = Vector((-0.012 * L, 0.0, 0.0))

        sk_basis.value = 1.0
        sk_mid.value = 0.0
        sk_flat.value = 0.0

    return obj


def _build_vest_impact_vfx(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    """
    Beat 2B Vest-Impact VFX at `C.TARGET_CHEST_HIT` (`EV["vest_chest_hit"]..EV["vest_hit_spark_end"]`):
      1. Hot copper/white micro-flash core right at bullet nose impact (`f_start..f_start+18`).
      2. 20 crisp radial copper/white ballistic spark needles bursting outward across YZ & rebounding -X.
      3. Subtle expanding charcoal fabric dust puff ring billowing off the Cordura vest chest.
    """
    f_start = int(C.EV["vest_chest_hit"])        # 255
    f_end = int(C.EV["vest_hit_spark_end"])      # 290
    qa_imp = {qf for qf in C.QA_KEY_FRAMES if f_start <= qf <= f_end}

    spark_mat = mats.get("impact_spark") or _fallback_emissive_mat(
        "Mat_Impact_Spark_Fallback", (1.0, 0.76, 0.30, 1.0), 16.0
    )
    dust_mat = mats.get("impact_dust") or _fallback_impact_dust()

    # Anchor moves synchronously with Officer chest recoil on Beat 2B
    vfx_root = bpy.data.objects.new("Vest_Impact_VFX_Root", None)
    vfx_root.empty_display_type = "PLAIN_AXES"
    vfx_root.empty_display_size = 0.05
    col.objects.link(vfx_root)
    root_frames = sorted(
        set(range(f_start - 1, f_end + 2, 2))
        | {f_start, f_start + 3, f_start + 9, f_start + 20, f_end}
        | qa_imp
    )
    for f in root_frames:
        rec = C.target_body_recoil_at(float(f))
        vfx_root.location = Vector((
            C.TARGET_CHEST_HIT[0] + rec[0],
            C.TARGET_CHEST_HIT[1] + rec[1],
            C.TARGET_CHEST_HIT[2] + rec[2],
        ))
        vfx_root.keyframe_insert("location", frame=f)

    # ── 1. Crisp Radial Impact Flash Core (peaks sharply on f_start..f_start+5, fades by f_start+18) ──
    bm_core = bmesh.new()
    n_rays = 10
    n_ring = n_rays * 2
    v_ctr = bm_core.verts.new((-0.008, 0.0, 0.0))
    ring_v = []
    for i in range(n_ring):
        ang = 2.0 * math.pi * i / n_ring
        rad = 0.026 if (i % 2 == 0) else 0.009
        ring_v.append(bm_core.verts.new((-0.005, rad * math.cos(ang), rad * math.sin(ang))))
    for i in range(n_ring):
        ni = (i + 1) % n_ring
        bm_core.faces.new((v_ctr, ring_v[i], ring_v[ni]))
    bmesh.ops.recalc_face_normals(bm_core, faces=bm_core.faces)
    core_mesh = bpy.data.meshes.new("Vest_Impact_Spark_Core")
    core_mesh.materials.append(spark_mat)
    bm_core.to_mesh(core_mesh)
    bm_core.free()
    core_obj = bpy.data.objects.new("Vest_Impact_Spark_Core", core_mesh)
    col.objects.link(core_obj)
    core_obj.parent = vfx_root
    core_obj.visible_shadow = False

    core_scales = [
        (f_start, 0.85),
        (f_start + 2, 1.35),
        (f_start + 3, 1.20),
        (f_start + 7, 0.72),
        (f_start + 13, 0.25),
        (min(f_end, f_start + 18), 0.01),
    ]
    for f, sc in core_scales:
        core_obj.scale = Vector((sc, sc, sc))
        core_obj.keyframe_insert("scale", frame=f)
    _set_visibility_window(core_obj, f_start, min(f_end, f_start + 18))

    # ── 2. 20 Crisp Radial Copper/White Spark Streaks (fast ballistic burst via Shape Key!) ──
    bm_sp = bmesh.new()
    spark_meta: list[tuple[Vector, Vector, float, float]] = []  # (dir_vec, start_pos, travel_dist, streak_len)
    vert_spark_id: list[int] = []

    n_sparks = 20
    for i in range(n_sparks):
        ang = 2.0 * math.pi * (i / n_sparks) + 0.19 * math.sin(i * 3.7)
        # Rebound slightly backward (-X) and radially outward in YZ plane across the vest
        rebound_x = -(0.22 + 0.34 * (0.5 + 0.5 * math.sin(i * 2.3 + 0.6)))
        dir_v = Vector((rebound_x, math.cos(ang), math.sin(ang))).normalized()
        up_ref = Vector((1.0, 0.0, 0.0))
        side1 = dir_v.cross(up_ref)
        if side1.length < 1e-4:
            side1 = Vector((0.0, 1.0, 0.0))
        side1.normalize()
        side2 = dir_v.cross(side1).normalized()

        r0 = 0.008 + 0.004 * (i % 3)
        streak_len = 0.016 + 0.018 * (0.5 + 0.5 * math.cos(i * 4.1))
        thick = 0.00095 + 0.00055 * (i % 2)
        travel = 0.065 + 0.075 * (0.5 + 0.5 * math.sin(i * 1.9 + 0.4))

        p_tail = Vector((-0.004, r0 * math.cos(ang), r0 * math.sin(ang)))
        p_mid = p_tail + dir_v * (0.42 * streak_len)
        p_head = p_tail + dir_v * streak_len

        vt = bm_sp.verts.new(p_tail)
        vm0 = bm_sp.verts.new(p_mid + side1 * thick)
        vm1 = bm_sp.verts.new(p_mid + side2 * thick)
        vm2 = bm_sp.verts.new(p_mid - side1 * thick)
        vm3 = bm_sp.verts.new(p_mid - side2 * thick)
        vh = bm_sp.verts.new(p_head)

        mids = (vm0, vm1, vm2, vm3)
        for k in range(4):
            nk = (k + 1) % 4
            bm_sp.faces.new((vt, mids[nk], mids[k]))
            bm_sp.faces.new((mids[k], mids[nk], vh))

        spark_meta.append((dir_v, p_tail, travel, streak_len))
        vert_spark_id.extend([i] * 6)

    bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
    sp_mesh = bpy.data.meshes.new("Vest_Impact_Sparks_Streaks")
    sp_mesh.materials.append(spark_mat)
    bm_sp.to_mesh(sp_mesh)
    bm_sp.free()

    sp_obj = bpy.data.objects.new("Vest_Impact_Sparks_Streaks", sp_mesh)
    col.objects.link(sp_obj)
    sp_obj.parent = vfx_root
    sp_obj.visible_shadow = False

    sk_sp_b = sp_obj.shape_key_add(name="Basis", from_mix=False)
    sk_sp_burst = sp_obj.shape_key_add(name="Burst", from_mix=False)
    for v_idx, v in enumerate(sp_mesh.vertices):
        sid = vert_spark_id[v_idx]
        dir_v, _, travel, _ = spark_meta[sid]
        # Slight downward gravity arc as sparks fly out
        grav_z = -0.024 * (travel / 0.14)
        sk_sp_burst.data[v_idx].co = v.co + dir_v * travel + Vector((0.0, 0.0, grav_z))
    sk_sp_b.value = 1.0
    sk_sp_burst.value = 0.0

    for f in range(f_start, f_end + 1, 2):
        u = C.clamp((f - f_start) / max(1.0, float(f_end - f_start)), 0.0, 1.0)
        # Snappy ballistic ease-out so Q5 (f_start+3) already shows dramatic 3-6cm spark spray!
        burst_val = math.pow(u, 0.42)
        sk_sp_burst.value = burst_val
        sk_sp_burst.keyframe_insert("value", frame=f)
        # Gently taper spark thickness/scale down during burn-out
        fade = 1.0 - C.smoothstep(float(f_end - 18), float(f_end), float(f))
        sc = max(0.05, 0.45 + 0.55 * fade)
        sp_obj.scale = Vector((sc, sc, sc))
        sp_obj.keyframe_insert("scale", frame=f)
    # Explicitly guarantee exact Q5 (f_start+3) & end keyframes
    for f_exact in sorted({f_start, f_start + 3, f_end} | qa_imp):
        u = C.clamp((f_exact - f_start) / max(1.0, float(f_end - f_start)), 0.0, 1.0)
        sk_sp_burst.value = math.pow(u, 0.42)
        sk_sp_burst.keyframe_insert("value", frame=f_exact)
    _set_visibility_window(sp_obj, f_start, f_end)

    # ── 3. Subtle Expanding Charcoal Fabric Dust Puff Ring (Organic Multi-Lobe Billow) ──
    bm_puff = bmesh.new()
    n_maj = 28
    n_min = 12
    r_maj = 0.022
    r_min = 0.0085
    rings_p = []
    for i in range(n_maj):
        th = 2.0 * math.pi * i / n_maj
        # Organic cloud puff billows around circumference
        lobe_r = 1.0 + 0.24 * math.sin(5.0 * th + 0.4) + 0.14 * math.cos(8.0 * th - 0.9)
        lobe_t = 1.0 + 0.28 * math.sin(7.0 * th + 1.2)
        ring = []
        for j in range(n_min):
            ph = 2.0 * math.pi * j / n_min
            rad_loc = r_min * lobe_t
            px = -0.006 + rad_loc * 0.72 * math.sin(ph)
            dr = rad_loc * math.cos(ph)
            py = (r_maj * lobe_r + dr) * math.cos(th)
            pz = (r_maj * lobe_r + dr) * math.sin(th)
            ring.append(bm_puff.verts.new((px, py, pz)))
        rings_p.append(ring)

    for i in range(n_maj):
        ni = (i + 1) % n_maj
        for j in range(n_min):
            nj = (j + 1) % n_min
            bm_puff.faces.new((rings_p[i][j], rings_p[ni][j], rings_p[ni][nj], rings_p[i][nj]))
    bmesh.ops.recalc_face_normals(bm_puff, faces=bm_puff.faces)
    puff_mesh = bpy.data.meshes.new("Vest_Impact_Fabric_Puff")
    puff_mesh.materials.append(dust_mat)
    bm_puff.to_mesh(puff_mesh)
    bm_puff.free()
    for p in puff_mesh.polygons:
        p.use_smooth = True

    puff_obj = bpy.data.objects.new("Vest_Impact_Fabric_Puff", puff_mesh)
    col.objects.link(puff_obj)
    puff_obj.parent = vfx_root
    puff_obj.visible_shadow = False

    puff_frames = sorted(
        set(range(f_start, f_end + 1, 3))
        | {f_start, f_start + 3, f_start + 10, max(f_start, f_end - 12), f_end}
        | qa_imp
    )
    for f in puff_frames:
        u = C.clamp((f - f_start) / max(1.0, float(f_end - f_start)), 0.0, 1.0)
        eased = math.pow(u, 0.45)
        sc_yz = C.lerp(0.45, 2.25, eased)
        # Puff flattens slightly along X as it expands and dissipates at end
        dissipate = 1.0 - 0.65 * C.smoothstep(0.68, 1.0, u)
        sc_x = C.lerp(0.55, 1.35, eased) * dissipate
        puff_obj.scale = Vector((sc_x, sc_yz, sc_yz))
        puff_obj.location = Vector((-0.004 - 0.022 * eased, 0.0, 0.0))
        puff_obj.keyframe_insert("scale", frame=f)
        puff_obj.keyframe_insert("location", frame=f)
    _set_visibility_window(puff_obj, f_start, f_end)

    return {
        "root": vfx_root,
        "core": core_obj,
        "sparks": sp_obj,
        "fabric_puff": puff_obj,
    }


def build_bullets(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    """
    Build ALL V5 30.0s Cinema Master BIG heroic bullets + Beat 2B Vest-Impact VFX:
      1. `Bullet_9mm_Stage1` (`scale_mult=2.85`): P320 exit -> bullet-tail chase -> direct vest hit
         (`EV["gunshot"]..BEATS["beat2_bullet_hit"][1]`).
      2. `_build_vest_impact_vfx`: crisp radial copper/white sparks + expanding charcoal fabric puff
         (`EV["vest_chest_hit"]..EV["vest_hit_spark_end"]`).
      3. `Bullet_9mm_Stage2_Hero` (`scale_mult=2.15`): VISIBLE & poised spinning right in front of Layer 1
         at `(layer1_x(f) - 0.048, oy, oz)` during Beat 3 (`s2_0..b3_1`), then driving seamlessly into L1
         (`b3_1+1..EV["hit_l1"]`) and progressively mushrooming across all 6 vest layers (`b3_1+1..s2_1`).
      4. `Bullet_9mm_Heroic_Beat6` (`scale_mult=2.20`, `Mushroom_Flat=1.0`): Beat 6 vest lodged -> pluck -> throw
         (`BEATS["beat6_hero_throw"][0]..EV["slug_throw_end"]`).
    """
    f_shot = int(C.EV["gunshot"])                               # 33
    f_1a_end = int(C.SUB_SHOTS["1A_gun_aim_fire"][1])           # 54
    f_b1_end = int(C.BEATS["beat1_shoot_wide"][1])              # 144
    f_2a_end = int(C.SUB_SHOTS["2A_bullet_spin"][1])            # 238
    f_vest_hit = int(C.EV["vest_chest_hit"])                    # 255
    s1_1 = int(C.BEATS["beat2_bullet_hit"][1])                  # 294

    s2_0 = int(C.BEATS["beat3_layers_labels"][0])               # 295
    b3_1 = int(C.BEATS["beat3_layers_labels"][1])               # 582
    b4_0 = int(C.BEATS["beat4_tear_mushroom"][0])               # 583
    b4b_1 = int(C.SUB_SHOTS["4B_tear_l3"][1])                   # 854
    b4c_0, b4c_1 = C.SUB_SHOTS["4C_mushroom_cu"]                # 855, 954
    b5_0 = int(C.BEATS["beat5_net_stop"][0])                    # 955
    s2_1 = int(C.BEATS["beat5_net_stop"][1])                    # 1260

    b6_0 = int(C.BEATS["beat6_hero_throw"][0])                  # 1261
    f_throw_end = int(C.EV["slug_throw_end"])                   # 1655

    # 1. Stage 1 BIG 2.85x clean spinning copper 9mm bullet (Beat 1A..Beat 2B — Shots Q2, Q3, Q4, Q5!)
    b1 = _create_round_nose_9mm_bullet_mesh(
        "Bullet_9mm_Stage1",
        mats["copper_clean"],
        scale_mult=2.85,
        with_mushroom_keys=False,
    )
    col.objects.link(b1)
    b1.rotation_mode = "XYZ"
    s1_frames = sorted(
        set(range(f_shot, s1_1 + 1, 2))
        | set(range(f_shot, f_1a_end + 2))
        | set(range(max(f_shot, f_vest_hit - 7), s1_1 + 1))
        | {f_shot + 3, f_1a_end, f_b1_end, f_2a_end, f_vest_hit, f_vest_hit + 3, s1_1}
        | {qf for qf in C.QA_KEY_FRAMES if f_shot <= qf <= s1_1}
    )
    for f in s1_frames:
        x, y, z, spin = C.stage1_bullet_world_at(float(f))
        b1.location = Vector((x, y, z))
        b1.rotation_euler = Euler((math.radians(spin), 0.0, 0.0), "XYZ")
        b1.keyframe_insert("location", frame=f)
        b1.keyframe_insert("rotation_euler", frame=f)
    _set_visibility_window(b1, f_shot, s1_1)

    # 1b. Beat 2B Direct Vest-Impact Sparks + Fabric Dust Ring (`EV["vest_chest_hit"]..EV["vest_hit_spark_end"]`)
    impact_vfx = _build_vest_impact_vfx(col, mats)

    # 2. Stage 2 BIG 2.15x copper 9mm bullet — POISED in front of L1 during Beat 3 (`s2_0..b3_1`),
    #    driving seamlessly into L1 (`b4_0..EV["hit_l1"]`) & mushrooming through all 6 vest layers (`b4_0..s2_1`)!
    b2 = _create_round_nose_9mm_bullet_mesh(
        "Bullet_9mm_Stage2_Hero",
        mats["copper_mushroom"],
        scale_mult=2.15,
        with_mushroom_keys=True,
    )
    col.objects.link(b2)
    b2.rotation_mode = "XYZ"
    sks = b2.data.shape_keys.key_blocks
    oy_s2, oz_s2 = C.STAGE2_IMPACT_YZ
    f_hit_l1 = int(C.EV["hit_l1"])  # 628
    x_poised_b3_end = C.layer_world_x_at(0, float(b3_1)) - 0.048
    x_hit_l1 = float(C.stage2_bullet_state_at(float(f_hit_l1))["x"])

    s2_ev_frames = {
        int(v) for v in C.EV.values() if s2_0 <= int(v) <= s2_1
    } | {qf for qf in C.QA_KEY_FRAMES if s2_0 <= qf <= s2_1}
    s2_frames = sorted(
        set(range(s2_0, b4_0, 4))
        | set(range(b4_0, s2_1 + 1, 3))
        | {
            s2_0, b3_1, b4_0, int(C.SUB_SHOTS["3A_layers_open"][1]),
            int(C.SUB_SHOTS["4A_tear_l1_l2"][1]), b4b_1, b4c_0, b4c_1,
            b5_0, int(C.SUB_SHOTS["5A_net_stretch"][1]), s2_1,
        }
        | s2_ev_frames
    )
    for f in s2_frames:
        st = C.stage2_bullet_state_at(float(f))
        if f <= b3_1:
            # Hovering & spinning dramatically 4.8cm in front of Layer 1 while vest layers open behind it!
            bx = C.layer_world_x_at(0, float(f)) - 0.048
            by, bz = oy_s2, oz_s2
            # Smooth slow-mo forward spin arriving cleanly at 0.0 deg at b3_1 (0.000 deg jump into Beat 4!)
            spin_deg = (float(f) - float(b3_1)) * 10.0
            mush_mid_v = 0.0
            mush_flat_v = 0.0
        elif f < f_hit_l1:
            # Seamless ballistic surge from exact poised b3_1 X straight into Layer 1 nose strike at EV["hit_l1"]!
            u_in = (float(f) - float(b3_1)) / max(1.0, float(f_hit_l1 - b3_1))
            bx = C.lerp(x_poised_b3_end, x_hit_l1, u_in)
            by, bz = float(st["y"]), float(st["z"])
            spin_deg = float(st["spin_deg"])
            mush_mid_v = float(st["mush_mid"]) * (1.0 - float(st["mush_flat"]))
            mush_flat_v = float(st["mush_flat"])
        else:
            bx, by, bz = float(st["x"]), float(st["y"]), float(st["z"])
            spin_deg = float(st["spin_deg"])
            mush_mid_v = float(st["mush_mid"]) * (1.0 - float(st["mush_flat"]))
            mush_flat_v = float(st["mush_flat"])

        b2.location = Vector((bx, by, bz))
        b2.rotation_euler = Euler((math.radians(spin_deg), 0.0, 0.0), "XYZ")
        b2.keyframe_insert("location", frame=f)
        b2.keyframe_insert("rotation_euler", frame=f)

        sks["Mushroom_Mid"].value = mush_mid_v
        sks["Mushroom_Flat"].value = mush_flat_v
        sks["Mushroom_Mid"].keyframe_insert("value", frame=f)
        sks["Mushroom_Flat"].keyframe_insert("value", frame=f)
    _set_visibility_window(b2, s2_0, s2_1)

    # 3. Beat 6 BIG 2.20x Heroic Flattened Copper Slug (lodged -> plucked -> heroically flicked!)
    b6 = _create_round_nose_9mm_bullet_mesh(
        "Bullet_9mm_Heroic_Beat6",
        mats["copper_mushroom"],
        scale_mult=2.20,
        with_mushroom_keys=True,
    )
    col.objects.link(b6)
    b6.data.shape_keys.key_blocks["Mushroom_Flat"].value = 1.0
    b6.rotation_mode = "XYZ"
    b6.rotation_euler = Euler((0.0, 0.0, math.radians(26.0)), "XYZ")
    f_punch = int(C.EV["defender_punch"])
    f_pluck = int(C.EV["slug_pluck"])
    f_flick = int(C.EV["slug_flick"])
    # Default lodged animation (overridden with exact 0.000mm fingertip anchor by attach_beat6_heroic_slug_handoff)
    for f in sorted({b6_0, f_punch, f_punch + 15, f_punch + 35, int(C.SUB_SHOTS["6A_vest_punch"][1]), f_pluck - 1, f_flick, f_throw_end}):
        rec = C.target_body_recoil_at(float(f))
        b6.location = Vector((
            C.TARGET_CHEST_HIT[0] + rec[0],
            C.TARGET_CHEST_HIT[1] + rec[1],
            C.TARGET_CHEST_HIT[2] + rec[2],
        ))
        b6.keyframe_insert("location", frame=f)
    _set_visibility_window(b6, b6_0, f_throw_end)

    return {
        "stage1": b1,
        "stage2": b2,
        "beat6_lodged": b6,
        "beat6_heroic": b6,
        "impact_vfx": impact_vfx,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 3. Beat 3 Crisp 3D Layer Labels (`_build_beat3_layer_labels`)
# ─────────────────────────────────────────────────────────────────────────────

def _load_bold_label_font() -> bpy.types.VectorFont | None:
    """Load bundled DejaVuSans-Bold.ttf with safe fallback to system font or Blender built-in font."""
    candidates = (
        _EPISODE_DIR / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        _EPISODE_DIR.parent.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    )
    for p in candidates:
        if p.is_file():
            try:
                return bpy.data.fonts.load(str(p), check_existing=True)
            except Exception as exc:  # noqa: BLE001
                print(f"[Beat 3 Labels Notice] Could not load font {p}: {exc}")
    return None


def _build_beat3_layer_labels(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> list[dict[str, Any]]:
    """
    Build 4 HUGE, razor-sharp, mobile-readable velvety matte obsidian chamfered pill plaques
    with 1.8mm luminous colored top accent bars above the 6 separated vest layers using
    `C.LAYER_LABEL_SPECS`, bold `DejaVuSans-Bold.ttf` 3D text (`size=0.0155`), and sleek 3D cyan
    leader pins (`r=0.0014m`) dynamically welded `0.000mm` to the top edge of their target layers.
    Visible ONLY on `C.EV["labels_appear"]..C.EV["labels_hide"]` (`355..578`) with crisp pop-in (`f_appear..f_appear+12`).
    """
    ox, oy, oz = C.STAGE2_ORIGIN
    f_appear = int(C.EV["labels_appear"])          # 355
    f_hide = int(C.EV["labels_hide"])              # 578
    f_pop_end = f_appear + 12                      # 367
    f_split_full = int(C.EV["layers_split_full"])  # 385
    f_settle_0 = int(C.EV["layers_settle_impact"]) - 42  # 540
    qa_lbl = {qf for qf in C.QA_KEY_FRAMES if f_appear <= qf <= f_hide}

    plaque_mat = mats.get("plaque_obsidian") or _fallback_plaque_obsidian()
    pin_mat = mats.get("leader_pin_cyan") or _fallback_emissive_mat(
        "Mat_Leader_Pin_Cyan_Fallback", (0.25, 0.85, 1.0, 1.0), 1.45
    )
    accent_fallbacks: dict[str, tuple[float, float, float, float]] = {
        "silver": (0.94, 0.96, 1.0, 1.0),
        "gold": (1.0, 0.78, 0.25, 1.0),
        "cyan": (0.32, 0.88, 1.0, 1.0),
    }

    font_db = _load_bold_label_font()
    # Slight tilt & yaw to face the Beat 3 front-left-elevated camera cleanly (+Z local -> camera)
    plaque_rot = Euler((math.radians(86.0), 0.0, math.radians(-10.0)), "XYZ")

    built_labels: list[dict[str, Any]] = []

    for spec in C.LAYER_LABEL_SPECS:
        lbl_id = str(spec["id"])
        text_str = str(spec["text"])
        accent = str(spec.get("accent", "silver"))
        plaque_dx = float(spec["plaque_dx"])
        plaque_dz = float(spec["plaque_dz"])
        pin_target_dx = float(spec["pin_target_dx"])
        layer_indices = tuple(int(i) for i in spec["layer_indices"])

        # Match target layer spec closest to `pin_target_dx` for exact top-edge tracking
        target_layer_idx = min(
            layer_indices,
            key=lambda i: abs(float(C.LAYER_SPECS[i]["open_dx"]) - pin_target_dx),
        )
        t_layer_spec = C.LAYER_SPECS[target_layer_idx]
        layer_top_dz = 0.5 * float(t_layer_spec["height_z"])
        layer_closed_dx = float(t_layer_spec["closed_dx"])
        layer_open_dx = float(t_layer_spec["open_dx"])

        # All 4 plaques sit cleanly on the Y=0 plane (`row_y = 0.0`) with generous 140mm max text width
        row_y = 0.0
        max_text_w = 0.125

        text_mat = mats.get(f"plaque_text_{accent}") or _fallback_emissive_mat(
            f"Mat_Plaque_Text_{accent}_Fallback",
            accent_fallbacks.get(accent, (0.94, 0.96, 1.0, 1.0)),
            1.70,
        )

        # Parent anchor for plaque + luminous top accent bar + bold 3D text
        plaque_root = bpy.data.objects.new(f"{lbl_id}_Root", None)
        plaque_root.empty_display_type = "PLAIN_AXES"
        plaque_root.empty_display_size = 0.02
        col.objects.link(plaque_root)
        plaque_root.location = Vector((ox + plaque_dx, oy + row_y, oz + plaque_dz))
        plaque_root.rotation_mode = "XYZ"
        plaque_root.rotation_euler = plaque_rot

        # 1. HUGE Bold 3D Typography (`DejaVuSans-Bold.ttf`, 2.0x mobile-readable size!)
        txt_data = bpy.data.curves.new(name=f"{lbl_id}_Text", type="FONT")
        txt_data.body = text_str
        if font_db is not None:
            txt_data.font = font_db
        txt_data.align_x = "CENTER"
        txt_data.align_y = "CENTER"
        txt_data.size = 0.0155
        txt_data.space_character = 0.96
        txt_data.extrude = 0.0009
        txt_data.bevel_depth = 0.00022
        txt_data.bevel_resolution = 2
        txt_data.materials.append(text_mat)

        txt_obj = bpy.data.objects.new(f"{lbl_id}_Text", txt_data)
        col.objects.link(txt_obj)
        txt_obj.visible_shadow = False
        bpy.context.view_layer.update()

        measured_w = max(float(txt_obj.dimensions.x), len(text_str) * txt_data.size * 0.62)
        if measured_w > max_text_w:
            txt_data.size *= (max_text_w / measured_w)
            bpy.context.view_layer.update()
            measured_w = max(float(txt_obj.dimensions.x), max_text_w)
        measured_h = max(float(txt_obj.dimensions.y), txt_data.size * 0.78)

        txt_obj.parent = plaque_root
        # Slight -0.7mm optical vertical offset to balance neatly beneath the 1.8mm luminous top bar
        txt_obj.location = Vector((0.0, -0.0007, 0.0006))

        # 2. Sleek Wider Chamfered Matte Obsidian Backing Pill
        plaque_w = measured_w + 0.020
        plaque_h = max(measured_h + 0.014, 0.028)
        plaque_d = 0.0042
        bm_pl = bmesh.new()
        bmesh.ops.create_cube(
            bm_pl,
            size=1.0,
            matrix=Matrix.Diagonal((plaque_w, plaque_h, plaque_d, 1.0)),
        )
        bmesh.ops.bevel(bm_pl, geom=list(bm_pl.edges), offset=0.0015, segments=2, affect="EDGES")
        bmesh.ops.recalc_face_normals(bm_pl, faces=bm_pl.faces)
        pl_mesh = bpy.data.meshes.new(f"{lbl_id}_Plaque")
        pl_mesh.materials.append(plaque_mat)
        bm_pl.to_mesh(pl_mesh)
        bm_pl.free()
        for p in pl_mesh.polygons:
            p.use_smooth = True

        pl_obj = bpy.data.objects.new(f"{lbl_id}_Plaque", pl_mesh)
        col.objects.link(pl_obj)
        pl_obj.parent = plaque_root
        pl_obj.location = Vector((0.0, 0.0, -0.0022))
        pl_obj.visible_shadow = False

        # 2b. Thin Luminous 1.8mm Colored Top Accent Bar along the top edge of the obsidian pill
        bar_w = max(0.024, plaque_w - 0.0044)
        bar_h = 0.0018
        bar_d = 0.0026
        bm_bar = bmesh.new()
        bmesh.ops.create_cube(
            bm_bar,
            size=1.0,
            matrix=Matrix.Diagonal((bar_w, bar_h, bar_d, 1.0)),
        )
        bmesh.ops.bevel(bm_bar, geom=list(bm_bar.edges), offset=0.0004, segments=2, affect="EDGES")
        bmesh.ops.recalc_face_normals(bm_bar, faces=bm_bar.faces)
        bar_mesh = bpy.data.meshes.new(f"{lbl_id}_AccentBar")
        bar_mesh.materials.append(text_mat)
        bm_bar.to_mesh(bar_mesh)
        bm_bar.free()
        for p in bar_mesh.polygons:
            p.use_smooth = True

        bar_obj = bpy.data.objects.new(f"{lbl_id}_AccentBar", bar_mesh)
        col.objects.link(bar_obj)
        bar_obj.parent = plaque_root
        bar_obj.location = Vector((0.0, 0.5 * plaque_h - 0.5 * bar_h, -0.0004))
        bar_obj.visible_shadow = False

        # 3. Sleek 3D Cyan Leader Pin (`r=0.0014m`) connecting plaque bottom -> target layer top edge!
        pin_origin_w = Vector((ox + plaque_dx, oy + row_y, oz + plaque_dz - 0.5 * plaque_h))
        # Local endpoints relative to pin_origin_w for Closed (ef=0) and Open (ef=1) states
        bot_closed_loc = Vector((layer_closed_dx - plaque_dx, 0.0, layer_top_dz - (plaque_dz - 0.5 * plaque_h)))
        bot_open_loc = Vector((layer_open_dx - plaque_dx, 0.0, layer_top_dz - (plaque_dz - 0.5 * plaque_h)))

        bm_pin = bmesh.new()
        pin_r = 0.0014
        n_pin_seg = 10
        top_ring = []
        bot_ring = []
        for k in range(n_pin_seg):
            ang = 2.0 * math.pi * k / n_pin_seg
            rx, ry = pin_r * math.cos(ang), pin_r * math.sin(ang)
            top_ring.append(bm_pin.verts.new((rx, ry, 0.0)))
            bot_ring.append(bm_pin.verts.new((bot_closed_loc.x + rx, bot_closed_loc.y + ry, bot_closed_loc.z)))
        for k in range(n_pin_seg):
            nk = (k + 1) % n_pin_seg
            bm_pin.faces.new((top_ring[k], bot_ring[k], bot_ring[nk], top_ring[nk]))
        bm_pin.faces.new(top_ring)
        bm_pin.faces.new(list(reversed(bot_ring)))

        # Crisp glowing anchor dot right on the target layer's top edge
        bmesh.ops.create_icosphere(
            bm_pin,
            subdivisions=2,
            radius=0.0026,
            matrix=Matrix.Translation(bot_closed_loc),
        )
        bmesh.ops.recalc_face_normals(bm_pin, faces=bm_pin.faces)

        pin_mesh = bpy.data.meshes.new(f"{lbl_id}_LeaderPin")
        pin_mesh.materials.append(pin_mat)
        bm_pin.to_mesh(pin_mesh)
        bm_pin.free()
        for p in pin_mesh.polygons:
            p.use_smooth = True

        pin_obj = bpy.data.objects.new(f"{lbl_id}_LeaderPin", pin_mesh)
        col.objects.link(pin_obj)
        pin_obj.location = pin_origin_w
        pin_obj.visible_shadow = False

        # Shape key keeps leader pin 0.000mm welded: top ring stays at plaque bottom (z=0),
        # while ONLY bottom vertices + anchor dot (z < -0.010) track moving vest layer across f_appear..f_hide!
        sk_p_basis = pin_obj.shape_key_add(name="Basis", from_mix=False)
        sk_p_open = pin_obj.shape_key_add(name="Open", from_mix=False)
        delta_open = bot_open_loc - bot_closed_loc
        for v_idx, v in enumerate(pin_mesh.vertices):
            if v.co.z < -0.010:
                sk_p_open.data[v_idx].co = v.co + delta_open
            else:
                sk_p_open.data[v_idx].co = v.co.copy()
        sk_p_basis.value = 1.0
        sk_p_open.value = 0.0

        pin_sync_frames = sorted(
            set(range(f_appear, f_hide + 1, 4))
            | {f_appear, f_split_full, 460, f_settle_0, f_hide}
            | qa_lbl
        )
        for f in pin_sync_frames:
            sk_p_open.value = C.explode_factor_at(float(f))
            sk_p_open.keyframe_insert("value", frame=f)

        # Crisp pop-in scale (`f_appear..f_appear+12`), hold (`..f_hide-8`), quick tuck-out (`f_hide-8..f_hide`)
        scale_keys = [
            (f_appear, 0.01),
            (f_appear + 8, 1.06),
            (f_pop_end, 1.00),
            (f_hide - 8, 1.00),
            (f_hide, 0.01),
        ]
        for f, sc in scale_keys:
            plaque_root.scale = Vector((sc, sc, sc))
            plaque_root.keyframe_insert("scale", frame=f)
            pin_sc = min(1.0, sc)
            pin_obj.scale = Vector((1.0, 1.0, max(0.01, pin_sc)))
            pin_obj.keyframe_insert("scale", frame=f)

        # Visibility strictly `f_appear..f_hide` (100% hidden before Beat 4 impact!)
        for obj in (plaque_root, pl_obj, bar_obj, txt_obj, pin_obj):
            _set_visibility_window(obj, f_appear, f_hide)

        built_labels.append({
            "id": lbl_id,
            "root": plaque_root,
            "plaque": pl_obj,
            "accent_bar": bar_obj,
            "text": txt_obj,
            "pin": pin_obj,
        })

    print(
        f"[Beat 3 Labels] Built {len(built_labels)} large mobile-readable obsidian 3D plaques + "
        f"1.8mm colored top accent bars + welded cyan leader pins (visible f={f_appear}..{f_hide})."
    )
    return built_labels


# ─────────────────────────────────────────────────────────────────────────────
# 4. 6-Layer 3D Exploding SAPI Bulletproof Vest Stack (Zero-Occlusion Beat 4C & Beat 5!)
# ─────────────────────────────────────────────────────────────────────────────

def _sapi_plate_dims(width_y: float, height_z: float) -> tuple[float, float, float, float, float, float]:
    """
    Canonical ergonomic SAPI / Bulletproof Vest Chest-Plate Octagon parameters:
      - Upper left & right tactical shoulder bevels: `z > 0.12 * height_z` tapers inward cleanly
        from full chest width (`0.50 * width_y`) to collar width (`0.24 * width_y`) at ~34-42° vest cut!
      - Subtle ergonomic lower waist bevels (`z < -0.40 * height_z` to `0.40 * width_y`) complete
        the iconic 8-sided ballistic chest-plate silhouette.
    Returns `(hy, hz, y_top, z_sh, y_bot, z_bot)`.
    """
    hy = 0.5 * width_y
    hz = 0.5 * height_z
    y_top = 0.24 * width_y
    z_sh = 0.12 * height_z
    y_bot = 0.40 * width_y
    z_bot = -0.40 * height_z
    return (hy, hz, y_top, z_sh, y_bot, z_bot)


def _sapi_max_y_at_z(z: float, width_y: float, height_z: float) -> float:
    """Exact half-width `|y|` of the SAPI bulletproof vest chest-plate octagon at height `z`."""
    hy, hz, y_top, z_sh, y_bot, z_bot = _sapi_plate_dims(width_y, height_z)
    if z > z_sh:
        u = C.clamp((z - z_sh) / max(1e-6, hz - z_sh), 0.0, 1.0)
        return C.lerp(hy, y_top, u)
    if z < z_bot:
        u = C.clamp((z_bot - z) / max(1e-6, z_bot + hz), 0.0, 1.0)
        return C.lerp(hy, y_bot, u)
    return hy


def _sapi_z_bounds_at_y(y: float, width_y: float, height_z: float) -> tuple[float, float]:
    """Exact `(z_min, z_max)` vertical span inside the SAPI vest chest-plate octagon at horizontal `y`."""
    hy, hz, y_top, z_sh, y_bot, z_bot = _sapi_plate_dims(width_y, height_z)
    ay = abs(y)
    if ay <= y_top:
        z_max = hz
    else:
        u_top = C.clamp((ay - y_top) / max(1e-6, hy - y_top), 0.0, 1.0)
        z_max = C.lerp(hz, z_sh, u_top)
    if ay <= y_bot:
        z_min = -hz
    else:
        u_bot = C.clamp((ay - y_bot) / max(1e-6, hy - y_bot), 0.0, 1.0)
        z_min = C.lerp(-hz, z_bot, u_bot)
    return (z_min, z_max)


def _sapi_perimeter_points_32(width_y: float, height_z: float) -> list[tuple[float, float]]:
    """
    Generate 32 strictly CCW perimeter `(y, z)` vertices along the exact 8-sided SAPI
    bulletproof vest chest-plate octagon, hitting ALL 8 sharp tactical bevel corners cleanly
    with zero rounding (`32 = 8 tear petals * 4 sub-arcs`).
    """
    hy, hz, y_top, z_sh, y_bot, z_bot = _sapi_plate_dims(width_y, height_z)
    corners: list[tuple[float, float]] = [
        (hy, z_bot),     # 0: Right waist knee
        (hy, z_sh),      # 1: Right shoulder bevel start
        (y_top, hz),     # 2: Top-right collar corner
        (-y_top, hz),    # 3: Top-left collar corner
        (-hy, z_sh),     # 4: Left shoulder bevel start
        (-hy, z_bot),    # 5: Left waist knee
        (-y_bot, -hz),   # 6: Bottom-left hem corner
        (y_bot, -hz),    # 7: Bottom-right hem corner
    ]
    # Segment counts summing to 32 (left-right symmetric, uniform angular density!)
    seg_counts = (4, 4, 4, 4, 4, 2, 8, 2)
    pts: list[tuple[float, float]] = []
    n_c = len(corners)
    for idx, n_seg in enumerate(seg_counts):
        p0 = corners[idx]
        p1 = corners[(idx + 1) % n_c]
        for s in range(n_seg):
            t = s / float(n_seg)
            pts.append((C.lerp(p0[0], p1[0], t), C.lerp(p0[1], p1[1], t)))
    return pts


def _build_tearable_panel(
    name: str,
    mat: bpy.types.Material,
    width_y: float,
    height_z: float,
    thickness: float,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Build a curved ergonomic SAPI Bulletproof Vest Chest-Plate layer (8-sided tactical vest
    octagon silhouette with 42° shoulder bevels) featuring a high-detail 8-petal polar tear zone
    at the impact center (Y=0, Z=0). At `Tear = 0.0` it is 100% seamless; at `Tear = 1.0` the 8
    jagged Cordura/Kevlar petals violently peel forward (+X) and outward around the punched hole!
    """
    n_petals = 8
    sub_per_petal = 4
    r_hole = 0.0195   # Wide enough for 2.15x bullet (R=9.7mm) with zero clipping!
    r_outer = 0.036

    bm = bmesh.new()
    half_y = 0.5 * width_y

    def _curve_x(y: float) -> float:
        return 0.014 * ((y / half_y) ** 2)

    # Exact 32 CCW SAPI vest chest-plate octagon outer perimeter vertices
    outer_pts = _sapi_perimeter_points_32(width_y, height_z)
    n_ring = len(outer_pts)  # 32 = n_petals * sub_per_petal
    ring_angles = [math.atan2(zo, yo) for yo, zo in outer_pts]

    ring_inner = []
    ring_outer = []
    for i in range(n_ring):
        yo, zo = outer_pts[i]
        ang = ring_angles[i]
        ca, sa = math.cos(ang), math.sin(ang)
        yi, zi = r_outer * ca, r_outer * sa
        ring_inner.append(bm.verts.new((_curve_x(yi), yi, zi)))
        ring_outer.append(bm.verts.new((_curve_x(yo), yo, zo)))

    ring_mid = []
    for i in range(n_ring):
        yi = 0.5 * (ring_inner[i].co.y + ring_outer[i].co.y)
        zi = 0.5 * (ring_inner[i].co.z + ring_outer[i].co.z)
        ring_mid.append(bm.verts.new((_curve_x(yi), yi, zi)))

    for i in range(n_ring):
        ni = (i + 1) % n_ring
        bm.faces.new((ring_inner[i], ring_mid[i], ring_mid[ni], ring_inner[ni]))
        bm.faces.new((ring_mid[i], ring_outer[i], ring_outer[ni], ring_mid[ni]))

    ring_hole = []
    for i in range(n_ring):
        ang = ring_angles[i]
        yh, zh = r_hole * math.cos(ang), r_hole * math.sin(ang)
        ring_hole.append(bm.verts.new((_curve_x(yh), yh, zh)))

    for i in range(n_ring):
        ni = (i + 1) % n_ring
        bm.faces.new((ring_hole[i], ring_inner[i], ring_inner[ni], ring_hole[ni]))

    # 8 separate triangular tear petals attached ONLY at r_hole (4 smooth sub-arcs per petal!)
    bm.verts.ensure_lookup_table()
    r_m = r_hole * 0.52
    for p_idx in range(n_petals):
        base_i = p_idx * sub_per_petal
        idx_seq = [(base_i + k) % n_ring for k in range(sub_per_petal + 1)]
        v_h = [ring_hole[idx] for idx in idx_seq]
        a_seq = [ring_angles[idx] for idx in idx_seq]
        v_m = [
            bm.verts.new((_curve_x(r_m * math.cos(ak)), r_m * math.cos(ak), r_m * math.sin(ak)))
            for ak in a_seq
        ]
        a_mid = a_seq[sub_per_petal // 2]
        v_tip = bm.verts.new((0.0, 0.0005 * math.cos(a_mid), 0.0005 * math.sin(a_mid)))

        for k in range(sub_per_petal):
            bm.faces.new((v_h[k], v_m[k], v_m[k + 1], v_h[k + 1]))
            bm.faces.new((v_m[k], v_tip, v_m[k + 1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)

    sk_basis = obj.shape_key_add(name="Basis", from_mix=False)
    sk_tear = obj.shape_key_add(name="Tear", from_mix=False)
    for idx, v in enumerate(mesh.vertices):
        co = v.co.copy()
        rad = math.hypot(co.y, co.z)
        ang = math.atan2(co.z, co.y)
        if rad < r_hole - 1e-4:
            frac = 1.0 - (rad / r_hole)
            jagged = 1.0 + 0.25 * math.sin(ang * 5.0 + 0.7)
            push_x = (0.020 * frac + 0.005 * frac * frac) * jagged
            new_r = r_hole + 0.0072 * frac * jagged
            sk_tear.data[idx].co = Vector((co.x + push_x, new_r * math.cos(ang), new_r * math.sin(ang)))
        elif rad < r_outer + 0.005:
            u = 1.0 - C.clamp((rad - r_hole) / (r_outer - r_hole), 0.0, 1.0)
            sk_tear.data[idx].co = Vector((co.x + 0.010 * u * u, co.y * (1.0 + 0.08 * u), co.z * (1.0 + 0.08 * u)))
        else:
            sk_tear.data[idx].co = co
    sk_basis.value = 1.0
    sk_tear.value = 0.0

    sol = obj.modifiers.new(name="Solidify", type="SOLIDIFY")
    sol.thickness = thickness
    sol.offset = 0.0
    sol.use_even_offset = True
    return obj


def _build_frayed_strands(
    name: str,
    mat: bpy.types.Material,
    n_strands: int,
    seed: int,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Create 3D frayed fiber/yarn tufts bursting around a torn bullet hole (scales 0->1 on tear)."""
    curve_data = bpy.data.curves.new(name=name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 0.00080
    curve_data.bevel_resolution = 2
    curve_data.materials.append(mat)

    for i in range(n_strands):
        ang = 2.0 * math.pi * (i / n_strands) + 0.31 * math.sin(i * 2.7 + seed)
        r0 = 0.0165 + 0.003 * math.cos(i * 1.9 + seed)
        L = 0.018 + 0.012 * (0.5 + 0.5 * math.sin(i * 3.1 + seed))
        curl = 0.0055 * math.cos(i * 4.3 + seed)

        sp = curve_data.splines.new("POLY")
        sp.points.add(3)
        pts = [
            (0.0, r0 * math.cos(ang), r0 * math.sin(ang), 1.0),
            (0.38 * L, (r0 + 0.0035) * math.cos(ang), (r0 + 0.0035) * math.sin(ang), 0.9),
            (0.76 * L, (r0 + 0.008) * math.cos(ang + 0.14), (r0 + 0.008) * math.sin(ang + 0.14) + curl, 0.55),
            (1.05 * L, (r0 + 0.012) * math.cos(ang + 0.25), (r0 + 0.012) * math.sin(ang + 0.25) + curl * 1.5, 0.18),
        ]
        for k, (px, py, pz, rad_k) in enumerate(pts):
            sp.points[k].co = (px, py, pz, 1.0)
            sp.points[k].radius = rad_k

    obj = bpy.data.objects.new(name, curve_data)
    col.objects.link(obj)
    return obj


def _build_deformable_grid_panel(
    name: str,
    mat: bpy.types.Material,
    width_y: float,
    height_z: float,
    thickness: float,
    grid_n: int,
    shape_name: str,
    max_depth_x: float,
    cone_radius: float,
    pull_inward: float,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Build a high-resolution curved ergonomic SAPI Bulletproof Vest Chest-Plate panel (100% pure-quad
    exact SAPI octagon with razor-sharp shoulder bevels matching Layers 1-3 to 0.000mm!) with smooth
    impact deformation Shape Key:
      - Layer 4 (Kevlar 3): deep impact crater pocket cradling the 2.15x mushroomed copper flower!
      - Layer 5 (Catch Mesh): deep 4.6cm soccer-net trampoline cone + radial pull wrinkles!
      - Layer 6 (Trauma Foam): soft broad cushion depression absorbing the net bulge!
    """
    bm = bmesh.new()
    verts_grid = []
    half_y, half_z, _, z_sh, _, z_bot = _sapi_plate_dims(width_y, height_z)

    # Piecewise-linear Z rows landing EXACTLY on `z_bot` and `z_sh` so all 8 SAPI corners stay razor-crisp!
    n_bot = max(4, int(round(grid_n * 0.10)))
    n_top = max(12, int(round(grid_n * 0.38)))
    n_mid = max(8, grid_n - n_bot - n_top)
    z_rows: list[float] = []
    for k in range(n_bot):
        z_rows.append(C.lerp(-half_z, z_bot, k / float(n_bot)))
    for k in range(n_mid):
        z_rows.append(C.lerp(z_bot, z_sh, k / float(n_mid)))
    for k in range(n_top + 1):
        z_rows.append(C.lerp(z_sh, half_z, k / float(n_top)))

    n_z_quads = len(z_rows) - 1
    for vz in z_rows:
        row = []
        row_hy = _sapi_max_y_at_z(vz, width_y, height_z)
        for iy in range(grid_n + 1):
            vy = -row_hy + 2.0 * row_hy * (iy / float(grid_n))
            vx = 0.014 * ((vy / half_y) ** 2)
            row.append(bm.verts.new((vx, vy, vz)))
        verts_grid.append(row)

    for iz in range(n_z_quads):
        for iy in range(grid_n):
            bm.faces.new((
                verts_grid[iz][iy],
                verts_grid[iz][iy + 1],
                verts_grid[iz + 1][iy + 1],
                verts_grid[iz + 1][iy],
            ))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)

    sk_basis = obj.shape_key_add(name="Basis", from_mix=False)
    sk_def = obj.shape_key_add(name=shape_name, from_mix=False)

    for idx, v in enumerate(mesh.vertices):
        co = v.co.copy()
        r = math.hypot(co.y, co.z)
        ang = math.atan2(co.z, co.y)
        if r < cone_radius:
            u = 1.0 - (r / cone_radius)
            cone = u ** 1.65
            fold = 1.0 + 0.07 * math.cos(4.0 * ang) * math.sin(u * math.pi)
            dx = max_depth_x * cone * fold
            radial_pull = 1.0 - pull_inward * (u * (1.0 - 0.55 * u))
            sk_def.data[idx].co = Vector((co.x + dx, co.y * radial_pull, co.z * radial_pull))
        else:
            sk_def.data[idx].co = co

    sk_basis.value = 1.0
    sk_def.value = 0.0

    sol = obj.modifiers.new(name="Solidify", type="SOLIDIFY")
    sol.thickness = thickness
    sol.offset = 0.0
    sol.use_even_offset = True
    return obj


def _build_kevlar_net_overlay_cords(
    parent_panel: bpy.types.Object,
    mat: bpy.types.Material,
    width_y: float,
    height_z: float,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Overlay real 3D warp & weft braided Kevlar cords across Layer 5 (Catch Mesh), clipped
    precisely to the ergonomic SAPI bulletproof vest chest-plate octagon silhouette with matching
    `Net_Stretch` Shape Key so every thread stretches like a net cone inside the vest outline!
    """
    bm = bmesh.new()
    n_lines = 13
    n_pts = 32
    w_in = width_y * 0.94
    h_in = height_z * 0.94
    half_y = 0.5 * w_in
    half_z = 0.5 * h_in
    half_r = 0.00068

    def _add_cord(pts_3d: list[Vector]) -> None:
        prev_ring = None
        for idx_p, p in enumerate(pts_3d):
            if idx_p < len(pts_3d) - 1:
                tang = (pts_3d[idx_p + 1] - p).normalized()
            else:
                tang = (p - pts_3d[idx_p - 1]).normalized()
            n1 = Vector((1.0, 0.0, 0.0))
            n2 = tang.cross(n1).normalized()
            ring = [
                bm.verts.new(p + n1 * half_r),
                bm.verts.new(p + n2 * half_r),
                bm.verts.new(p - n1 * half_r),
                bm.verts.new(p - n2 * half_r),
            ]
            if prev_ring is not None:
                for k in range(4):
                    nk = (k + 1) % 4
                    bm.faces.new((prev_ring[k], ring[k], ring[nk], prev_ring[nk]))
            prev_ring = ring

    for i in range(n_lines):
        t = -1.0 + 2.0 * (i / (n_lines - 1))

        # Vertical warp cord clipped cleanly to SAPI shoulder & waist bevels
        vy = t * half_y
        z_lo, z_hi = _sapi_z_bounds_at_y(vy, w_in, h_in)
        if z_hi - z_lo > 0.012:
            vx_base = 0.014 * ((vy / (0.5 * width_y)) ** 2) - 0.0032
            pts_v = [Vector((vx_base, vy, C.lerp(z_lo, z_hi, k / float(n_pts - 1)))) for k in range(n_pts)]
            _add_cord(pts_v)

        # Horizontal weft cord clipped cleanly to exact SAPI row width at vz
        vz = t * half_z
        row_hy = _sapi_max_y_at_z(vz, w_in, h_in)
        if row_hy > 0.012:
            pts_h = []
            for k in range(n_pts):
                yy = -row_hy + 2.0 * row_hy * (k / float(n_pts - 1))
                xx = 0.014 * ((yy / (0.5 * width_y)) ** 2) - 0.0035
                pts_h.append(Vector((xx, yy, vz)))
            _add_cord(pts_h)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("L5_KevlarNet_3DCords")
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("L5_KevlarNet_3DCords", mesh)
    col.objects.link(obj)
    obj.parent = parent_panel

    sk_b = obj.shape_key_add(name="Basis", from_mix=False)
    sk_s = obj.shape_key_add(name="Net_Stretch", from_mix=False)
    cone_r = 0.092
    for idx, v in enumerate(mesh.vertices):
        co = v.co.copy()
        r = math.hypot(co.y, co.z)
        ang = math.atan2(co.z, co.y)
        if r < cone_r:
            u = 1.0 - (r / cone_r)
            dx = 0.046 * (u ** 1.65) * (1.0 + 0.07 * math.cos(4.0 * ang) * math.sin(u * math.pi))
            radial_pull = 1.0 - 0.18 * (u * (1.0 - 0.55 * u))
            sk_s.data[idx].co = Vector((co.x + dx, co.y * radial_pull, co.z * radial_pull))
        else:
            sk_s.data[idx].co = co
    sk_b.value = 1.0
    sk_s.value = 0.0
    return obj


def _vest_mix_rgba(
    nt: Any,
    fac_sock: Any,
    col_a: tuple[float, float, float, float],
    col_b: tuple[float, float, float, float],
    blend_type: str = "MIX",
    fac_val: float = 0.5,
) -> Any:
    """Blender 5.3 safe RGBA ShaderNodeMix (`inputs[0]=Fac`, `[6]=A`, `[7]=B`, `outputs[2]=Result`)."""
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = blend_type
    mix.clamp_factor = True
    mix.clamp_result = True
    mix.inputs[0].default_value = float(fac_val)
    mix.inputs[6].default_value = col_a
    mix.inputs[7].default_value = col_b
    if fac_sock is not None:
        nt.links.new(fac_sock, mix.inputs[0])
    return mix


def _get_vest_detail_materials(mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Material]:
    """
    Build or retrieve local-space PBR tactical detail materials for the Stage 2 vest carrier,
    MOLLE webbing, Velcro chest patch, lock-stitching, and Kevlar sheet perimeter binding frames.
    """
    out_mats: dict[str, bpy.types.Material] = {}

    # 1. Heavy Matte-Black Ribbed Cordura Binding Collar (Layer 1 rim)
    m_bind = mats.get("vest_binding_black") or bpy.data.materials.get("Mat_Vest_Cordura_Binding")
    if m_bind is None:
        m_bind = bpy.data.materials.new("Mat_Vest_Cordura_Binding")
        m_bind.use_nodes = True
        nt = m_bind.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type = "BANDS"
        w.bands_direction = "Z"
        w.wave_profile = "SIN"
        w.inputs["Scale"].default_value = 140.0
        w.inputs["Distortion"].default_value = 0.15
        nt.links.new(tc.outputs["Object"], w.inputs["Vector"])

        mix_c = _vest_mix_rgba(nt, w.outputs["Fac"], (0.011, 0.013, 0.017, 1.0), (0.028, 0.032, 0.040, 1.0))
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.05
        mr_ao = nt.nodes.new("ShaderNodeMapRange")
        mr_ao.clamp = True
        mr_ao.inputs["To Min"].default_value = 0.65
        mr_ao.inputs["To Max"].default_value = 1.0
        nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"])
        mix_ao = _vest_mix_rgba(nt, None, (1.0, 1.0, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0), blend_type="MULTIPLY", fac_val=0.35)
        nt.links.new(mix_c.outputs[2], mix_ao.inputs[6])
        nt.links.new(mr_ao.outputs["Result"], mix_ao.inputs[7])
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.34
        bump.inputs["Distance"].default_value = 0.0005
        nt.links.new(w.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.70
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.26
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.08
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    out_mats["binding_black"] = m_bind

    # 2. Raised Matte-Black Mil-Spec MOLLE Webbing Straps (slight tonal separation over Cordura shell)
    m_molle = mats.get("vest_molle_black") or bpy.data.materials.get("Mat_Vest_MOLLE_Webbing")
    if m_molle is None:
        m_molle = bpy.data.materials.new("Mat_Vest_MOLLE_Webbing")
        m_molle.use_nodes = True
        nt = m_molle.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type = "BANDS"
        w.bands_direction = "Y"
        w.wave_profile = "SIN"
        w.inputs["Scale"].default_value = 165.0
        w.inputs["Distortion"].default_value = 0.18
        nt.links.new(tc.outputs["Object"], w.inputs["Vector"])

        mix_c = _vest_mix_rgba(nt, w.outputs["Fac"], (0.020, 0.023, 0.030, 1.0), (0.046, 0.050, 0.060, 1.0))
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.035
        mr_ao = nt.nodes.new("ShaderNodeMapRange")
        mr_ao.clamp = True
        mr_ao.inputs["To Min"].default_value = 0.58
        mr_ao.inputs["To Max"].default_value = 1.0
        nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"])
        mix_ao = _vest_mix_rgba(nt, None, (1.0, 1.0, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0), blend_type="MULTIPLY", fac_val=0.40)
        nt.links.new(mix_c.outputs[2], mix_ao.inputs[6])
        nt.links.new(mr_ao.outputs["Result"], mix_ao.inputs[7])
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.42
        bump.inputs["Distance"].default_value = 0.0005
        nt.links.new(w.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.65
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.30
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.10
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    out_mats["molle_black"] = m_molle

    # 3. Dark Velvety Fuzzy Velcro Loop Chest Patch Panel
    m_vel = mats.get("vest_velcro_loop") or bpy.data.materials.get("Mat_Vest_Velcro_Loop")
    if m_vel is None:
        m_vel = bpy.data.materials.new("Mat_Vest_Velcro_Loop")
        m_vel.use_nodes = True
        nt = m_vel.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tc = nt.nodes.new("ShaderNodeTexCoord")

        n_fuzz = nt.nodes.new("ShaderNodeTexNoise")
        n_fuzz.inputs["Scale"].default_value = 640.0
        n_fuzz.inputs["Detail"].default_value = 9.0
        n_fuzz.inputs["Roughness"].default_value = 0.72
        nt.links.new(tc.outputs["Object"], n_fuzz.inputs["Vector"])

        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "F1"
        vor.inputs["Scale"].default_value = 880.0
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

        m_h = nt.nodes.new("ShaderNodeMath")
        m_h.operation = "MULTIPLY_ADD"
        m_h.use_clamp = True
        m_h.inputs[1].default_value = 0.55
        nt.links.new(n_fuzz.outputs["Fac"], m_h.inputs[0])
        nt.links.new(vor.outputs["Distance"], m_h.inputs[2])

        mix_c = _vest_mix_rgba(nt, m_h.outputs["Value"], (0.008, 0.010, 0.014, 1.0), (0.020, 0.023, 0.030, 1.0))
        nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.54
        bump.inputs["Distance"].default_value = 0.0006
        nt.links.new(m_h.outputs["Value"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.92
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.14
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.26
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    out_mats["velcro_loop"] = m_vel

    # 4. Crisp Gunmetal-Charcoal Tactical Lock-Stitch Thread
    m_st = mats.get("vest_stitch_dark") or bpy.data.materials.get("Mat_Vest_Stitch_Thread")
    if m_st is None:
        m_st = bpy.data.materials.new("Mat_Vest_Stitch_Thread")
        m_st.use_nodes = True
        nt = m_st.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.078, 0.085, 0.098, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.56
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.34
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    out_mats["stitch_dark"] = m_st

    # 5. Burnished Dark Bronze-Charcoal Aramid Edge-Sealing Tape (Layers 2-4 Kevlar frames)
    m_kb = mats.get("kevlar_edge_binding") or bpy.data.materials.get("Mat_Kevlar_EdgeBinding")
    if m_kb is None:
        m_kb = bpy.data.materials.new("Mat_Kevlar_EdgeBinding")
        m_kb.use_nodes = True
        nt = m_kb.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type = "BANDS"
        w.bands_direction = "Z"
        w.wave_profile = "SIN"
        w.inputs["Scale"].default_value = 110.0
        w.inputs["Distortion"].default_value = 0.16
        nt.links.new(tc.outputs["Object"], w.inputs["Vector"])

        mix_c = _vest_mix_rgba(nt, w.outputs["Fac"], (0.030, 0.022, 0.010, 1.0), (0.072, 0.050, 0.018, 1.0))
        nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.36
        bump.inputs["Distance"].default_value = 0.0005
        nt.links.new(w.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        bsdf.inputs["Metallic"].default_value = 0.03
        bsdf.inputs["Roughness"].default_value = 0.62
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.28
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.12
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    out_mats["kevlar_binding"] = m_kb

    # 6. Golden Aramid Perimeter Lock-Stitch Thread (Layers 2-4)
    m_ks = mats.get("kevlar_gold_stitch") or bpy.data.materials.get("Mat_Kevlar_GoldStitch")
    if m_ks is None:
        m_ks = bpy.data.materials.new("Mat_Kevlar_GoldStitch")
        m_ks.use_nodes = True
        nt = m_ks.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.76, 0.49, 0.055, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.05
        bsdf.inputs["Roughness"].default_value = 0.46
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.38
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    out_mats["kevlar_stitch"] = m_ks

    return out_mats


def _build_sapi_binding_collar(
    name: str,
    width_y: float,
    height_z: float,
    thickness: float,
    front_proud: float,
    back_proud: float,
    band_w: float,
    out_ext: float,
    chamfer: float,
    binding_mat: bpy.types.Material,
    stitch_mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Sweep a watertight beveled perimeter binding collar around the exact 32-point curved SAPI
    octagon silhouette (conforming to `x = 0.014 * (y / half_y)^2`) plus crisp 3D dashed
    lock-stitching along the front inner seam.
    """
    half_y = 0.5 * width_y
    outer_pts = _sapi_perimeter_points_32(width_y, height_z)
    n_ring = len(outer_pts)

    # Compute exact CCW mitered inward normals in YZ so all 8 SAPI bevel corners stay razor-uniform!
    miters: list[tuple[float, float]] = []
    for i in range(n_ring):
        p_prev = outer_pts[(i - 1) % n_ring]
        p_cur = outer_pts[i]
        p_next = outer_pts[(i + 1) % n_ring]
        e0y, e0z = p_cur[0] - p_prev[0], p_cur[1] - p_prev[1]
        e1y, e1z = p_next[0] - p_cur[0], p_next[1] - p_cur[1]
        l0 = max(1e-8, math.hypot(e0y, e0z))
        l1 = max(1e-8, math.hypot(e1y, e1z))
        n0y, n0z = -e0z / l0, e0y / l0
        n1y, n1z = -e1z / l1, e1y / l1
        by, bz = n0y + n1y, n0z + n1z
        bl = math.hypot(by, bz)
        if bl < 1e-6:
            miters.append((n1y, n1z))
        else:
            by /= bl
            bz /= bl
            cos_h = max(0.60, by * n1y + bz * n1z)
            miters.append((by / cos_h, bz / cos_h))

    xf = -(0.5 * thickness + front_proud)
    xb = +(0.5 * thickness + back_proud)
    s_out = -out_ext
    s_in = +band_w
    ch = min(chamfer, 0.30 * (s_in - s_out), 0.30 * (xb - xf))

    # 8-vertex chamfered closed cross-section profile: (inward_offset_s, rel_x)
    profile: tuple[tuple[float, float], ...] = (
        (s_out + ch, xf),
        (s_in - ch, xf),
        (s_in, xf + ch),
        (s_in, xb - ch),
        (s_in - ch, xb),
        (s_out + ch, xb),
        (s_out, xb - ch),
        (s_out, xf + ch),
    )
    n_prof = len(profile)

    bm = bmesh.new()
    rings: list[list[Any]] = []
    for i in range(n_ring):
        yo, zo = outer_pts[i]
        my, mz = miters[i]
        ring_v = []
        for s_val, dx_rel in profile:
            py = yo + s_val * my
            pz = zo + s_val * mz
            px = 0.014 * ((py / half_y) ** 2) + dx_rel
            ring_v.append(bm.verts.new((px, py, pz)))
        rings.append(ring_v)

    for i in range(n_ring):
        ni = (i + 1) % n_ring
        for k in range(n_prof):
            nk = (k + 1) % n_prof
            face = bm.faces.new((rings[i][k], rings[i][nk], rings[ni][nk], rings[ni][k]))
            face.material_index = 0

    # Add crisp 3D dashed perimeter lock-stitches (`material_index = 1`) along the front collar seam!
    s_stitch = max(0.0020, band_w - 0.0030)
    seam_pts = [
        (outer_pts[i][0] + s_stitch * miters[i][0], outer_pts[i][1] + s_stitch * miters[i][1])
        for i in range(n_ring)
    ]
    hl_base = 0.0018
    hw = 0.00045
    st_proud = 0.00045
    st_embed = 0.00025

    for i in range(n_ring):
        p0 = seam_pts[i]
        p1 = seam_pts[(i + 1) % n_ring]
        dy, dz = p1[0] - p0[0], p1[1] - p0[1]
        seg_l = math.hypot(dy, dz)
        if seg_l < 0.004:
            continue
        ty, tz = dy / seg_l, dz / seg_l
        ny, nz = -tz, ty
        n_st = max(1, int(round(seg_l / 0.0072)))
        hl = min(hl_base, 0.28 * (seg_l / n_st))
        for j in range(n_st):
            u_c = (j + 0.5) / float(n_st)
            cy = p0[0] + dy * u_c
            cz = p0[1] + dz * u_c
            x_surf = 0.014 * ((cy / half_y) ** 2) + xf
            x_f = x_surf - st_proud
            x_b = x_surf + st_embed
            corners_yz = (
                (cy - ty * hl - ny * hw, cz - tz * hl - nz * hw),
                (cy + ty * hl - ny * hw, cz + tz * hl - nz * hw),
                (cy + ty * hl + ny * hw, cz + tz * hl + nz * hw),
                (cy - ty * hl + ny * hw, cz - tz * hl + nz * hw),
            )
            vf = [bm.verts.new((x_f, qy, qz)) for qy, qz in corners_yz]
            vb = [bm.verts.new((x_b, qy, qz)) for qy, qz in corners_yz]
            st_faces = [
                bm.faces.new((vf[0], vf[1], vf[2], vf[3])),
                bm.faces.new((vb[3], vb[2], vb[1], vb[0])),
            ]
            for k in range(4):
                nk = (k + 1) % 4
                st_faces.append(bm.faces.new((vf[k], vb[k], vb[nk], vf[nk])))
            for sf in st_faces:
                sf.material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(binding_mat)
    mesh.materials.append(stitch_mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _add_curved_front_strip(
    bm: Any,
    width_y: float,
    thickness: float,
    y_lo: float,
    y_hi: float,
    z_lo: float,
    z_hi: float,
    x_embed: float,
    x_proud: float,
    chamfer: float,
    n_seg_y: int = 12,
    mat_idx: int = 0,
) -> None:
    """
    Append a watertight 4-sided chamfered curved tactical webbing strap / Velcro patch / bar-tack
    conforming precisely to the Layer 1 SAPI front `-X` chest curvature (`x_front = 0.014*(y/hy)^2 - t/2`).
    """
    if y_hi <= y_lo + 1e-4 or z_hi <= z_lo + 1e-4:
        return
    half_y = 0.5 * width_y
    ch_y = min(chamfer, 0.25 * (y_hi - y_lo))
    ch_z = min(chamfer, 0.28 * (z_hi - z_lo))
    ch_x = min(chamfer, 0.42 * x_proud)

    y_vals: list[float] = [y_lo, y_lo + ch_y]
    span_in = (y_hi - ch_y) - (y_lo + ch_y)
    steps = max(1, int(n_seg_y))
    for k in range(1, steps):
        y_vals.append((y_lo + ch_y) + span_in * (k / float(steps)))
    y_vals.extend([y_hi - ch_y, y_hi])

    rings: list[list[Any]] = []
    n_rings = len(y_vals)
    for r_idx, vy in enumerate(y_vals):
        is_end = (r_idx == 0) or (r_idx == n_rings - 1)
        x_front_base = 0.014 * ((vy / half_y) ** 2) - 0.5 * thickness
        x_b = x_front_base + x_embed
        x_f = x_front_base - x_proud + (ch_x if is_end else 0.0)
        z0 = z_lo + (ch_z if is_end else 0.0)
        z1 = z_hi - (ch_z if is_end else 0.0)
        x_f_in = min(x_b - 1e-4, x_f + (0.0 if is_end else ch_x))
        z0_in = min(0.5 * (z0 + z1) - 1e-5, z0 + (0.0 if is_end else ch_z))
        z1_in = max(0.5 * (z0 + z1) + 1e-5, z1 - (0.0 if is_end else ch_z))

        prof = (
            (x_b, z0),
            (x_f_in, z0),
            (x_f, z0_in),
            (x_f, z1_in),
            (x_f_in, z1),
            (x_b, z1),
        )
        rings.append([bm.verts.new((px, vy, pz)) for px, pz in prof])

    n_p = 6
    for i in range(n_rings - 1):
        for k in range(n_p):
            nk = (k + 1) % n_p
            f = bm.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
            f.material_index = mat_idx

    f_start = bm.faces.new(list(reversed(rings[0])))
    f_start.material_index = mat_idx
    f_end = bm.faces.new(rings[-1])
    f_end.material_index = mat_idx


def _build_l1_vest_carrier_details(
    panel: bpy.types.Object,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """
    Build parented 3D tactical bulletproof jacket carrier front details on Layer 1 (`L1_OuterFabric`),
    moving 100% synchronously with Layer 1 and sharing its exact visibility window (`s2_0..b4b_1`):
      a) 3.5mm raised beveled matte-black stitched Cordura perimeter binding collar around SAPI rim.
      b) 3 horizontal raised matte-black MOLLE webbing straps (`z = -0.072, -0.044, +0.056`),
         split cleanly around the central `r = 0.036 m` tear impact zone so the bullet tears unobstructed!
      c) Dark velvety Velcro chest patch panel (`z = +0.056..+0.088`) matching the Officer's POLICE vest.
    """
    spec0 = C.LAYER_SPECS[0]
    w_y = float(spec0["width_y"])
    h_z = float(spec0["height_z"])
    thick = float(spec0["thickness"])
    dmats = _get_vest_detail_materials(mats)
    details: list[bpy.types.Object] = []

    # (a) 3.5mm Beveled Matte-Black Stitched Cordura Perimeter Binding Collar
    collar = _build_sapi_binding_collar(
        name="L1_Vest_BindingCollar",
        width_y=w_y,
        height_z=h_z,
        thickness=thick,
        front_proud=0.0035,
        back_proud=0.0022,
        band_w=0.0105,
        out_ext=0.0022,
        chamfer=0.0010,
        binding_mat=dmats["binding_black"],
        stitch_mat=dmats["stitch_dark"],
        col=col,
    )
    collar.parent = panel
    collar.location = Vector((0.0, 0.0, 0.0))
    details.append(collar)

    # (b) 3 Horizontal Raised Matte-Black MOLLE Webbing Straps (`z = -0.072, -0.044, +0.056`) + PALS bar-tacks
    bm_molle = bmesh.new()
    collar_inset = 0.0100
    molle_proud = 0.0026

    # Strap 1: Lower-bottom full curved MOLLE row (`z = -0.072`, h=16mm -> r_min = 0.064m >> 0.036m)
    z1_lo, z1_hi = -0.080, -0.064
    y1_lim = min(_sapi_max_y_at_z(z1_lo, w_y, h_z), _sapi_max_y_at_z(z1_hi, w_y, h_z)) - collar_inset
    _add_curved_front_strip(
        bm_molle, w_y, thick, -y1_lim, +y1_lim, z1_lo, z1_hi,
        x_embed=0.0006, x_proud=molle_proud, chamfer=0.00065, n_seg_y=16, mat_idx=0,
    )
    for bt_y in (-0.064, -0.032, 0.0, 0.032, 0.064):
        if abs(bt_y) < y1_lim - 0.006:
            _add_curved_front_strip(
                bm_molle, w_y, thick, bt_y - 0.0011, bt_y + 0.0011, z1_lo + 0.0014, z1_hi - 0.0014,
                x_embed=-0.0020, x_proud=molle_proud + 0.00055, chamfer=0.00025, n_seg_y=2, mat_idx=1,
            )

    # Strap 2: Mid-lower MOLLE row (`z = -0.044`, h=15mm) — SPLIT cleanly around central `r = 0.036m` tear zone!
    z2_lo, z2_hi = -0.0515, -0.0365
    y2_lim = min(_sapi_max_y_at_z(z2_lo, w_y, h_z), _sapi_max_y_at_z(z2_hi, w_y, h_z)) - collar_inset
    split_gap = 0.0385  # Strictly clear of central r=0.036m impact & 8-petal tear expansion!
    for y_a, y_b in ((-y2_lim, -split_gap), (+split_gap, +y2_lim)):
        _add_curved_front_strip(
            bm_molle, w_y, thick, y_a, y_b, z2_lo, z2_hi,
            x_embed=0.0006, x_proud=molle_proud, chamfer=0.00065, n_seg_y=8, mat_idx=0,
        )
    for bt_y in (-0.066, -split_gap - 0.0022, +split_gap + 0.0022, +0.066):
        _add_curved_front_strip(
            bm_molle, w_y, thick, bt_y - 0.0011, bt_y + 0.0011, z2_lo + 0.0014, z2_hi - 0.0014,
            x_embed=-0.0020, x_proud=molle_proud + 0.00055, chamfer=0.00025, n_seg_y=2, mat_idx=1,
        )

    # Strap 3: Upper chest curved MOLLE row (`z = +0.056`, h=14mm -> r_min = 0.049m > 0.036m)
    z3_lo, z3_hi = +0.0490, +0.0630
    y3_lim = min(_sapi_max_y_at_z(z3_lo, w_y, h_z), _sapi_max_y_at_z(z3_hi, w_y, h_z)) - collar_inset
    _add_curved_front_strip(
        bm_molle, w_y, thick, -y3_lim, +y3_lim, z3_lo, z3_hi,
        x_embed=0.0006, x_proud=molle_proud, chamfer=0.00060, n_seg_y=14, mat_idx=0,
    )
    for bt_y in (-0.058, +0.058):
        if abs(bt_y) < y3_lim - 0.004:
            _add_curved_front_strip(
                bm_molle, w_y, thick, bt_y - 0.0011, bt_y + 0.0011, z3_lo + 0.0014, z3_hi - 0.0014,
                x_embed=-0.0020, x_proud=molle_proud + 0.00055, chamfer=0.00025, n_seg_y=2, mat_idx=1,
            )

    bmesh.ops.recalc_face_normals(bm_molle, faces=bm_molle.faces)
    molle_mesh = bpy.data.meshes.new("L1_Vest_MOLLE_Webbing")
    molle_mesh.materials.append(dmats["molle_black"])
    molle_mesh.materials.append(dmats["stitch_dark"])
    bm_molle.to_mesh(molle_mesh)
    bm_molle.free()
    for p in molle_mesh.polygons:
        p.use_smooth = True

    molle_obj = bpy.data.objects.new("L1_Vest_MOLLE_Webbing", molle_mesh)
    col.objects.link(molle_obj)
    molle_obj.parent = panel
    molle_obj.location = Vector((0.0, 0.0, 0.0))
    details.append(molle_obj)

    # (c) Dark Velcro Chest Patch Panel (`z = +0.056..+0.088`) matching Officer's black POLICE vest
    bm_vel = bmesh.new()
    zv_lo, zv_hi = 0.056, 0.088
    yv_half = min(0.048, _sapi_max_y_at_z(zv_hi, w_y, h_z) - collar_inset - 0.0055)
    vel_proud = 0.0036  # 1.0mm proud of upper MOLLE strap so zero Z-fighting where they meet!
    _add_curved_front_strip(
        bm_vel, w_y, thick, -yv_half, +yv_half, zv_lo, zv_hi,
        x_embed=0.0005, x_proud=vel_proud, chamfer=0.00075, n_seg_y=12, mat_idx=0,
    )
    # Crisp sewn perimeter stitch border inset 2.4mm inside the Velcro chest patch
    sb_in = 0.0024
    sb_w = 0.0011
    sb_proud = vel_proud + 0.00042
    _add_curved_front_strip(
        bm_vel, w_y, thick, -yv_half + sb_in, +yv_half - sb_in, zv_hi - sb_in - sb_w, zv_hi - sb_in,
        x_embed=-0.0030, x_proud=sb_proud, chamfer=0.00022, n_seg_y=10, mat_idx=1,
    )
    _add_curved_front_strip(
        bm_vel, w_y, thick, -yv_half + sb_in, +yv_half - sb_in, zv_lo + sb_in, zv_lo + sb_in + sb_w,
        x_embed=-0.0030, x_proud=sb_proud, chamfer=0.00022, n_seg_y=10, mat_idx=1,
    )
    _add_curved_front_strip(
        bm_vel, w_y, thick, -yv_half + sb_in, -yv_half + sb_in + sb_w, zv_lo + sb_in, zv_hi - sb_in,
        x_embed=-0.0030, x_proud=sb_proud, chamfer=0.00022, n_seg_y=2, mat_idx=1,
    )
    _add_curved_front_strip(
        bm_vel, w_y, thick, +yv_half - sb_in - sb_w, +yv_half - sb_in, zv_lo + sb_in, zv_hi - sb_in,
        x_embed=-0.0030, x_proud=sb_proud, chamfer=0.00022, n_seg_y=2, mat_idx=1,
    )

    bmesh.ops.recalc_face_normals(bm_vel, faces=bm_vel.faces)
    vel_mesh = bpy.data.meshes.new("L1_Vest_VelcroPatch")
    vel_mesh.materials.append(dmats["velcro_loop"])
    vel_mesh.materials.append(dmats["stitch_dark"])
    bm_vel.to_mesh(vel_mesh)
    bm_vel.free()
    for p in vel_mesh.polygons:
        p.use_smooth = True

    vel_obj = bpy.data.objects.new("L1_Vest_VelcroPatch", vel_mesh)
    col.objects.link(vel_obj)
    vel_obj.parent = panel
    vel_obj.location = Vector((0.0, 0.0, 0.0))
    details.append(vel_obj)

    # Share exact Layer 1 visibility window (`s2_0..b4b_1`)!
    s2_0 = int(C.BEATS["beat3_layers_labels"][0])  # 295
    b4b_1 = int(C.SUB_SHOTS["4B_tear_l3"][1])      # 854
    for det_obj in details:
        _set_visibility_window(det_obj, s2_0, b4b_1)

    return details


def _build_kevlar_perimeter_binding(
    panel: bpy.types.Object,
    layer_key: str,
    width_y: float,
    height_z: float,
    thickness: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Add a thin stitched dark-bronze & golden aramid perimeter binding frame around the SAPI octagon
    rim of Layers 2-4 (`L2_Kevlar1`, `L3_Kevlar2`, `L4_Kevlar3`) so every sheet reads as a real
    manufactured ballistic Kevlar panel with crisp silhouette separation.
    """
    dmats = _get_vest_detail_materials(mats)
    frame = _build_sapi_binding_collar(
        name=f"{layer_key}_PerimeterBinding",
        width_y=width_y,
        height_z=height_z,
        thickness=thickness,
        front_proud=0.0016,
        back_proud=0.0014,
        band_w=0.0075,
        out_ext=0.0014,
        chamfer=0.00050,
        binding_mat=dmats["kevlar_binding"],
        stitch_mat=dmats["kevlar_stitch"],
        col=col,
    )
    frame.parent = panel
    frame.location = Vector((0.0, 0.0, 0.0))
    return frame


def _trauma_pad_relief_x(y: float, z: float, width_y: float, height_z: float) -> float:
    """
    Sculpted 3x4 vertical/horizontal ribbed shock-absorption channel relief for the front `-X` face
    of Layer 6 (`L6_TraumaFoam`). Positive X carves smooth recessed flex channels (+2.8mm inward),
    while negative X subtly pillows the 12 (3x4) cushion islands (-0.75mm proud) inside a clean
    molded SAPI perimeter frame.
    """
    max_y = _sapi_max_y_at_z(z, width_y, height_z)
    half_z = 0.5 * height_z
    edge_margin = min((max_y - abs(y)) * 0.85, half_z - abs(z))
    # Outer 8.5mm molded lip stays flush (0.0); perimeter relief groove frames the 3x4 shock cells
    lip_mask = C.smoothstep(0.0085, 0.0135, edge_margin)
    perim_groove = 1.0 - C.smoothstep(0.0022, 0.0062, abs(edge_margin - 0.0135))

    # 3 columns (vertical grooves at y = -0.033, +0.033) x 4 rows (horizontal grooves at z = -0.050, 0.000, +0.050)
    dv = min(abs(y + 0.033), abs(y - 0.033))
    dh = min(abs(z + 0.050), abs(z), abs(z - 0.050))
    g_v = 1.0 - C.smoothstep(0.0024, 0.0068, dv)
    g_h = 1.0 - C.smoothstep(0.0024, 0.0068, dh)

    groove = max(perim_groove * 0.82, max(g_v, g_h) * lip_mask)
    island_mask = lip_mask * (1.0 - groove)
    pillow = -0.00075 * island_mask * C.smoothstep(0.005, 0.016, min(dv, dh))
    return 0.0028 * groove + pillow


def _build_sculpted_trauma_foam_panel(
    name: str,
    mat: bpy.types.Material,
    width_y: float,
    height_z: float,
    thickness: float,
    grid_n: int,
    shape_name: str,
    max_depth_x: float,
    cone_radius: float,
    pull_inward: float,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Build Layer 6 (`L6_TraumaFoam`) as a watertight solid sculpted SAPI trauma-pad slab with
    a crisp 3x4 vertical/horizontal ribbed shock-absorption channel relief carved directly into
    the front `-X` vertices in BOTH `Basis` and `Foam_Cushion` Shape Keys (plus molded chamfered
    rim walls & realistic closed-cell thickness compression on impact with zero Solidify foldover!).
    """
    bm = bmesh.new()
    half_y, half_z, _, z_sh, _, z_bot = _sapi_plate_dims(width_y, height_z)
    half_t = 0.5 * thickness

    # Piecewise-linear Z rows landing EXACTLY on `z_bot` and `z_sh` for razor-crisp SAPI bevels
    n_bot = max(6, int(round(grid_n * 0.10)))
    n_top = max(16, int(round(grid_n * 0.38)))
    n_mid = max(12, grid_n - n_bot - n_top)
    z_rows: list[float] = []
    for k in range(n_bot):
        z_rows.append(C.lerp(-half_z, z_bot, k / float(n_bot)))
    for k in range(n_mid):
        z_rows.append(C.lerp(z_bot, z_sh, k / float(n_mid)))
    for k in range(n_top + 1):
        z_rows.append(C.lerp(z_sh, half_z, k / float(n_top)))

    n_z_quads = len(z_rows) - 1
    front_grid: list[list[Any]] = []
    back_grid: list[list[Any]] = []

    for iz, vz in enumerate(z_rows):
        row_f = []
        row_b = []
        row_hy = _sapi_max_y_at_z(vz, width_y, height_z)
        is_z_edge = (iz == 0) or (iz == n_z_quads)
        for iy in range(grid_n + 1):
            vy = -row_hy + 2.0 * row_hy * (iy / float(grid_n))
            vx_mid = 0.014 * ((vy / half_y) ** 2)
            is_edge = is_z_edge or (iy == 0) or (iy == grid_n)
            relief = 0.0 if is_edge else _trauma_pad_relief_x(vy, vz, width_y, height_z)
            row_f.append(bm.verts.new((vx_mid - half_t + relief, vy, vz)))
            row_b.append(bm.verts.new((vx_mid + half_t, vy, vz)))
        front_grid.append(row_f)
        back_grid.append(row_b)

    # Front `-X` sculpted 3x4 ribbed surface faces & smooth ergonomic back `+X` faces
    for iz in range(n_z_quads):
        for iy in range(grid_n):
            bm.faces.new((
                front_grid[iz][iy],
                front_grid[iz][iy + 1],
                front_grid[iz + 1][iy + 1],
                front_grid[iz + 1][iy],
            ))
            bm.faces.new((
                back_grid[iz][iy],
                back_grid[iz + 1][iy],
                back_grid[iz + 1][iy + 1],
                back_grid[iz][iy + 1],
            ))

    # Watertight molded beveled perimeter rim wall stitching front & back SAPI boundaries
    front_rim: list[Any] = []
    back_rim: list[Any] = []
    for iy in range(grid_n):
        front_rim.append(front_grid[0][iy])
        back_rim.append(back_grid[0][iy])
    for iz in range(n_z_quads):
        front_rim.append(front_grid[iz][grid_n])
        back_rim.append(back_grid[iz][grid_n])
    for iy in range(grid_n, 0, -1):
        front_rim.append(front_grid[n_z_quads][iy])
        back_rim.append(back_grid[n_z_quads][iy])
    for iz in range(n_z_quads, 0, -1):
        front_rim.append(front_grid[iz][0])
        back_rim.append(back_grid[iz][0])

    n_rim = len(front_rim)
    rim_f_mid: list[Any] = []
    rim_b_mid: list[Any] = []
    for k in range(n_rim):
        vf_co = front_rim[k].co
        vb_co = back_rim[k].co
        rad_yz = Vector((0.0, vf_co.y, vf_co.z))
        if rad_yz.length > 1e-6:
            rad_yz.normalize()
        rim_f_mid.append(bm.verts.new((vf_co.x + 0.0018, vf_co.y + 0.0010 * rad_yz.y, vf_co.z + 0.0010 * rad_yz.z)))
        rim_b_mid.append(bm.verts.new((vb_co.x - 0.0018, vb_co.y + 0.0010 * rad_yz.y, vb_co.z + 0.0010 * rad_yz.z)))

    for k in range(n_rim):
        nk = (k + 1) % n_rim
        bm.faces.new((front_rim[k], rim_f_mid[k], rim_f_mid[nk], front_rim[nk]))
        bm.faces.new((rim_f_mid[k], rim_b_mid[k], rim_b_mid[nk], rim_f_mid[nk]))
        bm.faces.new((rim_b_mid[k], back_rim[k], back_rim[nk], rim_b_mid[nk]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)

    # Basis & Foam_Cushion Shape Keys: preserve the 3x4 front relief while compressing foam on impact!
    sk_basis = obj.shape_key_add(name="Basis", from_mix=False)
    sk_def = obj.shape_key_add(name=shape_name, from_mix=False)

    for idx, v in enumerate(mesh.vertices):
        co = v.co.copy()
        r = math.hypot(co.y, co.z)
        ang = math.atan2(co.z, co.y)
        if r < cone_radius:
            u = 1.0 - (r / cone_radius)
            cone = u ** 1.65
            fold = 1.0 + 0.07 * math.cos(4.0 * ang) * math.sin(u * math.pi)
            dx = max_depth_x * cone * fold
            vx_mid = 0.014 * ((co.y / half_y) ** 2)
            # Front `-X` sculpted vertices indent full 22mm while back `+X` bulges 78% (real foam compression!)
            comp_mult = 1.0 if co.x < vx_mid else 0.78
            radial_pull = 1.0 - pull_inward * (u * (1.0 - 0.55 * u))
            sk_def.data[idx].co = Vector((co.x + dx * comp_mult, co.y * radial_pull, co.z * radial_pull))
        else:
            sk_def.data[idx].co = co

    sk_basis.value = 1.0
    sk_def.value = 0.0
    return obj


def build_stage2_vest_layers(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    """
    Build all 6 animated 3D bulletproof vest layers + tactical vest carrier details + Kevlar perimeter
    binding frames + sculpted 3x4 trauma pad + frayed fiber tufts + Beat 3 crisp 3D labels:
      - Stage 2 active `s2_0..s2_1` (`295..1260`: Beat 3, Beat 4, Beat 5).
      - ZERO OCCLUSION visibility cuts:
        * `L1` (+ binding collar, MOLLE straps, Velcro patch), `L2, L3` (+ perimeter bindings & strands):
          visible `s2_0..b4b_1` (`295..854`), hidden on `4C_mushroom_cu` (`855..954`) & `5A/5B` (`955..1260`).
        * `L4` (+ perimeter binding): visible through `4C_mushroom_cu` (`s2_0..b4c_1` = `295..954`),
          hidden on `5A/5B` (`955..1260`).
        * `L5` (+ 3D braided overlay cords) & `L6` (sculpted 3x4 trauma pad): visible across all of Stage 2 (`s2_0..s2_1`).
    """
    ox, oy, oz = C.STAGE2_ORIGIN
    s2_0 = int(C.BEATS["beat3_layers_labels"][0])       # 295
    b3_1 = int(C.BEATS["beat3_layers_labels"][1])       # 582
    b4_0 = int(C.BEATS["beat4_tear_mushroom"][0])       # 583
    b4b_1 = int(C.SUB_SHOTS["4B_tear_l3"][1])           # 854
    b4c_0, b4c_1 = C.SUB_SHOTS["4C_mushroom_cu"]        # 855, 954
    b5_0 = int(C.BEATS["beat5_net_stop"][0])            # 955
    s2_1 = int(C.BEATS["beat5_net_stop"][1])            # 1260

    f_settle_impact = int(C.EV["layers_settle_impact"]) # 582
    f_settle_end = f_settle_impact + 4                  # 586

    layers: list[bpy.types.Object] = []
    strands_list: list[bpy.types.Object | None] = []
    l1_details: list[bpy.types.Object] = []
    kevlar_bindings: list[bpy.types.Object] = []
    net_cords: bpy.types.Object | None = None

    sep_frames = sorted(
        set(range(s2_0, f_settle_end + 4, 4))
        | {
            s2_0, int(C.EV["layers_split_start"]), int(C.EV["labels_appear"]),
            int(C.EV["layers_split_full"]), int(C.SUB_SHOTS["3A_layers_open"][1]),
            f_settle_impact - 42, int(C.EV["labels_hide"]), b3_1, b4_0, f_settle_end,
            b4b_1, b4c_1, s2_1,
        }
        | {qf for qf in C.QA_KEY_FRAMES if s2_0 <= qf <= s2_1}
    )

    for idx, spec in enumerate(C.LAYER_SPECS):
        key = spec["key"]
        mat = mats[spec["kind"]]
        w_y, h_z, thick = float(spec["width_y"]), float(spec["height_z"]), float(spec["thickness"])

        if idx in (0, 1, 2):
            panel = _build_tearable_panel(key, mat, w_y, h_z, thick, col)
            strand_mat = mats["nylon"] if idx == 0 else mats["kevlar_strand"]
            strands = _build_frayed_strands(f"{key}_FrayedStrands", strand_mat, 22 if idx > 0 else 16, idx + 11, col)
            strands.parent = panel
            strands.location = Vector((0.0, 0.0, 0.0))
            strands_list.append(strands)
            if idx == 0:
                # Layer 1: True tactical bulletproof jacket carrier front (binding collar, 3 MOLLE straps, Velcro patch)
                l1_details = _build_l1_vest_carrier_details(panel, mats, col)
            else:
                # Layers 2-3: Stitched golden/dark perimeter binding frame matching parent panel visibility
                kb = _build_kevlar_perimeter_binding(panel, key, w_y, h_z, thick, mats, col)
                _set_visibility_window(kb, s2_0, b4b_1)
                kevlar_bindings.append(kb)
        elif idx == 3:
            # Layer 4: Kevlar 3 — hero mushroom impact crater pocket (Shot Q9!) + perimeter binding
            panel = _build_deformable_grid_panel(
                key, mat, w_y, h_z, thick, grid_n=48,
                shape_name="Dent_Impact", max_depth_x=0.030, cone_radius=0.068, pull_inward=0.11, col=col,
            )
            kb4 = _build_kevlar_perimeter_binding(panel, key, w_y, h_z, thick, mats, col)
            _set_visibility_window(kb4, s2_0, b4c_1)
            kevlar_bindings.append(kb4)
            strands_list.append(None)
        elif idx == 4:
            # Layer 5: Dense Kevlar Catch Mesh — deep 4.6cm trampoline net cone (Shot Q10!)
            panel = _build_deformable_grid_panel(
                key, mat, w_y, h_z, thick, grid_n=52,
                shape_name="Net_Stretch", max_depth_x=0.046, cone_radius=0.092, pull_inward=0.18, col=col,
            )
            net_cords = _build_kevlar_net_overlay_cords(panel, mats["kevlar_strand"], w_y, h_z, col)
            strands_list.append(None)
        else:
            # Layer 6: Sculpted 3x4 Ribbed Shock-Absorbing EVA Trauma Foam Pad!
            panel = _build_sculpted_trauma_foam_panel(
                key, mat, w_y, h_z, thick, grid_n=56,
                shape_name="Foam_Cushion", max_depth_x=0.022, cone_radius=0.076, pull_inward=0.04, col=col,
            )
            strands_list.append(None)

        layers.append(panel)

        # Animate X separation synced cleanly to `C.layer_world_x_at` across s2_0..s2_1
        for f in sep_frames:
            lx = C.layer_world_x_at(idx, float(f))
            panel.location = Vector((lx, oy, oz))
            panel.keyframe_insert("location", frame=f)

        # Zero-occlusion per-layer visibility windows!
        if idx in (0, 1, 2):
            # Visible Beat 3 + 4A/4B (s2_0..b4b_1); HIDDEN on 4C_mushroom_cu (b4c_0..b4c_1) & 5A/5B (b5_0..s2_1)!
            _set_visibility_window(panel, s2_0, b4b_1)
            if strands_list[idx] is not None:
                _set_visibility_window(strands_list[idx], b4_0, b4b_1)
        elif idx == 3:
            # Layer 4 visible Beat 3 + 4A/4B/4C (s2_0..b4c_1); HIDDEN on 5A/5B (b5_0..s2_1) for clear net cone!
            _set_visibility_window(panel, s2_0, b4c_1)
        else:
            # Layers 5 & 6 visible across all of Stage 2 (s2_0..s2_1)
            _set_visibility_window(panel, s2_0, s2_1)

    if net_cords is not None:
        _set_visibility_window(net_cords, s2_0, s2_1)

    # Animate Shape Keys synced cleanly to `C.stage2_bullet_state_at` across s2_0..s2_1
    s2_ev_frames = {
        int(v) for v in C.EV.values() if s2_0 <= int(v) <= s2_1
    } | {qf for qf in C.QA_KEY_FRAMES if s2_0 <= qf <= s2_1}
    anim_frames = sorted(
        set(range(b3_1, s2_1 + 1, 4))
        | {
            s2_0, b3_1, b4_0, int(C.SUB_SHOTS["4A_tear_l1_l2"][1]),
            b4b_1, b4c_0, b4c_1, b5_0, int(C.SUB_SHOTS["5A_net_stretch"][1]), s2_1,
        }
        | s2_ev_frames
    )
    for f in anim_frames:
        st = C.stage2_bullet_state_at(float(f))

        for i, key_name in ((0, "tear_l1"), (1, "tear_l2"), (2, "tear_l3")):
            val = st[key_name]
            sk = layers[i].data.shape_keys.key_blocks["Tear"]
            sk.value = val
            sk.keyframe_insert("value", frame=f)
            if strands_list[i] is not None:
                sc = max(0.001, val)
                strands_list[i].scale = Vector((sc, sc, sc))
                strands_list[i].keyframe_insert("scale", frame=f)

        sk4 = layers[3].data.shape_keys.key_blocks["Dent_Impact"]
        sk4.value = st["dent_l4"]
        sk4.keyframe_insert("value", frame=f)

        sk5 = layers[4].data.shape_keys.key_blocks["Net_Stretch"]
        sk5.value = st["net_stretch"]
        sk5.keyframe_insert("value", frame=f)
        if net_cords is not None:
            sk5c = net_cords.data.shape_keys.key_blocks["Net_Stretch"]
            sk5c.value = st["net_stretch"]
            sk5c.keyframe_insert("value", frame=f)

        sk6 = layers[5].data.shape_keys.key_blocks["Foam_Cushion"]
        sk6.value = st["foam_dent"]
        sk6.keyframe_insert("value", frame=f)

    # Beat 3 crisp 3D labels above the 6 separated vest layers (`EV["labels_appear"]..EV["labels_hide"]` ONLY!)
    labels = _build_beat3_layer_labels(col, mats)

    return {
        "layers": layers,
        "strands": strands_list,
        "l1_details": l1_details,
        "kevlar_bindings": kevlar_bindings,
        "net_cords": net_cords,
        "labels": labels,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 5. Beat 6 Heroic Pluck & Throw World-Space Handoff (`attach_beat6_heroic_slug_handoff`)
# ─────────────────────────────────────────────────────────────────────────────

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
      1. Evaluate the Officer's ACTUAL right fingertip pinch world position AT `f = EV["slug_pluck"]` (`1455`)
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
    f_punch = int(C.EV["defender_punch"])          # 1274
    f_reach = int(C.EV["slug_reach_start"])        # 1380
    f_pluck = int(C.EV["slug_pluck"])              # 1455
    f_inspect = int(C.EV["slug_inspect_peak"])     # 1510
    f_flick = int(C.EV["slug_flick"])              # 1565
    f_throw_end = int(C.EV["slug_throw_end"])      # 1655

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
        set(range(f_start, min(f_pluck, f_punch + 82), 3))
        | {
            f_start, f_punch, f_punch + 15, f_punch + 35,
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
        | {f_pluck, f_pluck + 1, f_pluck + 28, f_inspect, f_flick - 1, f_flick}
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
        u_rot = C.smoothstep(float(f_pluck), float(f_pluck + 26), float(f))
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
        set(range(f_flick + 1, f_throw_end + 1, 2))
        | {f_flick + 1, f_flick + 20, f_flick + 35, f_throw_end}
        | {qf for qf in C.QA_KEY_FRAMES if f_flick < qf <= f_throw_end}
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


def build_all_hero_props(mats: dict[str, bpy.types.Material]) -> dict[str, Any]:
    col = bpy.data.collections.get("Hero_Props") or bpy.data.collections.new("Hero_Props")
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)

    glock = build_hero_glock(col, mats)
    bullets = build_bullets(col, mats)
    stage2 = build_stage2_vest_layers(col, mats)
    return {
        "glock": glock,
        "bullets": bullets,
        "stage2": stage2,
    }
