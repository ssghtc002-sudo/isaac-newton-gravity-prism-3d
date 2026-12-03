"""
hg_utils.py — Shared visibility, hierarchy, exact world AABB, and PBR/material checks
for `how-bulletproof-vest-works` hero handgun, bullets, VFX, and 6-layer vest stack.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import bpy
import numpy as np
from mathutils import Vector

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

import vest_contract as C  # noqa: E402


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


def _has_ancestor_in(obj: bpy.types.Object, obj_set: set[bpy.types.Object]) -> bool:
    cur = obj.parent
    while cur is not None:
        if cur in obj_set:
            return True
        cur = cur.parent
    return False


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
