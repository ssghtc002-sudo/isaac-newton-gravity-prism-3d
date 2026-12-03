"""
diorama_utils.py — Shared Blender 5.3.0 Slotted-Action, World-AABB, Material &
Beveled BMesh Hardware Helpers for `impossible-ai-chip` (`<= 240` lines).
"""
from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import chip_contract as C

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"


def _iter_action_fcurves(action: Any) -> list[Any]:
    """Slotted-Action-safe FCurve iterator for Blender 5.3.0+ and legacy 4.x."""
    if action is None:
        return []
    if hasattr(action, "fcurves") and action.fcurves:
        return list(action.fcurves)
    out: list[Any] = []
    for layer in getattr(action, "layers", ()):
        for strip in getattr(layer, "strips", ()):
            for cb in getattr(strip, "channelbags", ()):
                out.extend(getattr(cb, "fcurves", ()))
    return out


def _set_vis_windows(obj: Any, windows: list[tuple[int, int]]) -> None:
    """Make `obj` visible ONLY during inclusive `[f0, f1]` windows with `CONSTANT` keys."""
    if obj is None:
        return
    pts: dict[int, bool] = {1: True}
    for f0, f1 in windows:
        f0, f1 = max(1, int(f0)), min(C.TOTAL_FRAMES, int(f1))
        if f0 > 1:
            pts.setdefault(f0 - 1, True)
        pts[f0] = False
        if f1 < C.TOTAL_FRAMES:
            pts[f1 + 1] = True
    for f0, f1 in windows:
        f0, f1 = max(1, int(f0)), min(C.TOTAL_FRAMES, int(f1))
        pts[f0] = False
        pts[f1] = False
    pts.setdefault(C.TOTAL_FRAMES, not any(f0 <= C.TOTAL_FRAMES <= f1 for f0, f1 in windows))
    for fr in sorted(pts):
        hidden = pts[fr]
        obj.hide_render = hidden
        obj.hide_viewport = hidden
        obj.keyframe_insert("hide_render", frame=fr)
        obj.keyframe_insert("hide_viewport", frame=fr)
    ad = getattr(obj, "animation_data", None)
    if ad and ad.action:
        for fc in _iter_action_fcurves(ad.action):
            if fc.data_path in ("hide_render", "hide_viewport"):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


def _set_hierarchy_vis_windows(
    root_obj: Any, windows: list[tuple[int, int]], skip_names: tuple[str, ...] = ()
) -> None:
    if root_obj is None:
        return
    stack, seen = [root_obj], set()
    while stack:
        o = stack.pop()
        if o is None or id(o) in seen:
            continue
        seen.add(id(o))
        if any(s in o.name.lower() for s in skip_names):
            o.hide_render = o.hide_viewport = True
        else:
            _set_vis_windows(o, windows)
        stack.extend(getattr(o, "children", ()))


def _world_bbox(root_obj: Any) -> tuple[Vector, Vector]:
    """Compute exact world-space AABB `(min_v, max_v)` across all visible meshes under `root_obj`."""
    bpy.context.view_layer.update()
    min_v, max_v = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    stack, seen, found = [root_obj], set(), False
    while stack:
        o = stack.pop()
        if o is None or id(o) in seen:
            continue
        seen.add(id(o))
        if o.type == "MESH" and not o.hide_render:
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c)
                min_v.x, min_v.y, min_v.z = min(min_v.x, w.x), min(min_v.y, w.y), min(min_v.z, w.z)
                max_v.x, max_v.y, max_v.z = max(max_v.x, w.x), max(max_v.y, w.y), max(max_v.z, w.z)
                found = True
        stack.extend(getattr(o, "children", ()))
    if not found:
        loc = root_obj.matrix_world.translation if root_obj is not None else Vector((0.0, 0.0, 0.0))
        return loc - Vector((0.02, 0.02, 0.02)), loc + Vector((0.02, 0.02, 0.02))
    return min_v, max_v


def _normalize_hierarchy_to_box(
    root_obj: Any,
    target_dims: tuple[float, float, float],
    center_xy: tuple[float, float] = (0.0, 0.0),
    bottom_z: float = 0.0,
    uniform_fit: bool = True,
    align_longest_to_x: bool = False,
) -> tuple[Vector, Vector]:
    """Orient, scale, and ground `root_obj` so X/Y center is `center_xy` and bottom sits at `bottom_z`."""
    mn, mx = _world_bbox(root_obj)
    dims = mx - mn
    if align_longest_to_x:
        want_flat_z = target_dims[2] <= min(target_dims[0], target_dims[1]) * 0.65
        cands = (
            ((0.0, 0.0, 0.0), (0.0, 0.0, 90.0), (90.0, 0.0, 0.0), (90.0, 0.0, 90.0), (0.0, 90.0, 0.0), (0.0, 90.0, 90.0))
            if (want_flat_z or dims.z > max(dims.x, dims.y))
            else ((0.0, 0.0, 0.0), (0.0, 0.0, 90.0))
        )
        best_eul, best_score = root_obj.rotation_euler.copy(), -1e9
        for rx, ry, rz in cands:
            root_obj.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
            b_mn, b_mx = _world_bbox(root_obj)
            d = b_mx - b_mn
            score = d.x - 0.35 * d.y - (1.5 * d.z if want_flat_z else 0.0)
            if score > best_score:
                best_score, best_eul = score, root_obj.rotation_euler.copy()
        root_obj.rotation_euler = best_eul
        mn, mx = _world_bbox(root_obj)
        dims = mx - mn

    sx, sy, sz = (target_dims[i] / max(dims[i], 1e-6) for i in range(3))
    if uniform_fit:
        if target_dims[1] >= target_dims[0] * 0.99 and target_dims[2] >= target_dims[0] * 0.99:
            s = target_dims[0] / max(dims.x, dims.y, dims.z, 1e-6)
        else:
            s = sx if abs(sx - sy) / max(sx, 1e-6) < 0.45 else min(sx, sy)
        root_obj.scale = (root_obj.scale.x * s, root_obj.scale.y * s, root_obj.scale.z * s)
    else:
        root_obj.scale = (root_obj.scale.x * sx, root_obj.scale.y * sy, root_obj.scale.z * sz)

    mn, mx = _world_bbox(root_obj)
    root_obj.location.x += center_xy[0] - 0.5 * (mn.x + mx.x)
    root_obj.location.y += center_xy[1] - 0.5 * (mn.y + mx.y)
    root_obj.location.z += bottom_z - mn.z
    return _world_bbox(root_obj)


def _srgb_lin(rgb: tuple[float, float, float], a: float = 1.0) -> tuple[float, float, float, float]:
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(rgb[0]), f(rgb[1]), f(rgb[2]), a)


def _get_or_make_mat(
    mats: dict[str, bpy.types.Material],
    keys: tuple[str, ...],
    fallback_name: str,
    base_srgb: tuple[float, float, float] = (0.65, 0.67, 0.70),
    metallic: float = 0.0,
    roughness: float = 0.35,
    coat: float = 0.0,
    emission_srgb: tuple[float, float, float] | None = None,
    emission_strength: float = 0.0,
    transmission: float = 0.0,
    ior: float = 1.48,
    alpha: float = 1.0,
) -> bpy.types.Material:
    for k in keys:
        if k in mats and mats[k] is not None:
            return mats[k]
    if fallback_name in bpy.data.materials:
        return bpy.data.materials[fallback_name]
    mat = bpy.data.materials.new(name=fallback_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    n_out, n_bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_bsdf.inputs["Base Color"].default_value = _srgb_lin(base_srgb)
    n_bsdf.inputs["Metallic"].default_value = metallic
    n_bsdf.inputs["Roughness"].default_value = roughness
    if "IOR" in n_bsdf.inputs:
        n_bsdf.inputs["IOR"].default_value = ior
    if coat > 0.0 and "Coat Weight" in n_bsdf.inputs:
        n_bsdf.inputs["Coat Weight"].default_value = coat
        n_bsdf.inputs["Coat Roughness"].default_value = 0.06
    if transmission > 0.0:
        tr = n_bsdf.inputs.get("Transmission Weight") or n_bsdf.inputs.get("Transmission")
        if tr is not None:
            tr.default_value = transmission
    if alpha < 1.0 and "Alpha" in n_bsdf.inputs:
        n_bsdf.inputs["Alpha"].default_value = alpha
    if emission_srgb is not None and emission_strength > 0.0:
        ec = n_bsdf.inputs.get("Emission Color") or n_bsdf.inputs.get("Emission")
        es = n_bsdf.inputs.get("Emission Strength")
        if ec is not None:
            ec.default_value = _srgb_lin(emission_srgb)
        if es is not None:
            es.default_value = emission_strength
    if transmission > 0.5 or alpha < 0.95:
        n_lp, n_tr, n_mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(n_lp.outputs["Is Shadow Ray"], n_mix.inputs["Fac"])
        nt.links.new(n_bsdf.outputs["BSDF"], n_mix.inputs[1])
        nt.links.new(n_tr.outputs["BSDF"], n_mix.inputs[2])
        nt.links.new(n_mix.outputs["Shader"], n_out.inputs["Surface"])
    else:
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
    mats[keys[0]] = mat
    return mat


def _load_font() -> Any:
    for fp in (
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        _EP_SRC.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        _REPO_SRC.parent / "assets" / "fonts" / "DejaVuSans-Bold.ttf",
    ):
        if fp.is_file():
            try:
                return bpy.data.fonts.load(str(fp), check_existing=True)
            except Exception:  # noqa: BLE001
                pass
    return None


def _make_empty(name: str, col: bpy.types.Collection, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), parent: Any = None) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size, obj.location = "PLAIN_AXES", 0.035, loc
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _link_mesh_obj(name: str, bm: Any, mat: bpy.types.Material, col: bpy.types.Collection, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], parent: Any) -> bpy.types.Object:
    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)  # Blender 5.3: append material BEFORE bm.to_mesh(mesh)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    if any(abs(a) > 1e-6 for a in rot_deg):
        obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _make_beveled_box(name: str, col: bpy.types.Collection, dims: tuple[float, float, float], mat: bpy.types.Material, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), bevel_w: float = 0.0012, bevel_segs: int = 2, parent: Any = None, origin_bottom: bool = False) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    z_sh = 0.5 * dims[2] if origin_bottom else 0.0
    for v in bm.verts:
        v.co.x, v.co.y, v.co.z = v.co.x * dims[0], v.co.y * dims[1], v.co.z * dims[2] + z_sh
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel_w, 0.42 * min(dims)), segments=bevel_segs, affect="EDGES", clamp_overlap=True)
    return _link_mesh_obj(name, bm, mat, col, loc, rot_deg, parent)


def _make_beveled_cylinder(name: str, col: bpy.types.Collection, radius: float, depth: float, mat: bpy.types.Material, verts: int = 36, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), bevel_w: float = 0.0008, bevel_segs: int = 2, parent: Any = None, origin_bottom: bool = False, cap_ends: bool = True, r_top_scale: float = 1.0) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap_ends, cap_tris=False, segments=verts, radius1=radius, radius2=radius * r_top_scale, depth=depth)
    if origin_bottom:
        for v in bm.verts:
            v.co.z += 0.5 * depth
    if bevel_w > 0.0 and cap_ends:
        rim = [e for e in bm.edges if len(e.link_faces) == 2 and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-5]
        if rim:
            bmesh.ops.bevel(bm, geom=rim, offset=min(bevel_w, 0.35 * min(radius, depth)), segments=bevel_segs, affect="EDGES", clamp_overlap=True)
    return _link_mesh_obj(name, bm, mat, col, loc, rot_deg, parent)


def _make_uv_sphere(name: str, col: bpy.types.Collection, radius: float, mat: bpy.types.Material, u_segs: int = 40, v_segs: int = 24, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), parent: Any = None, displace_amp: float = 0.0, seed: int = 7) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=radius)
    if displace_amp > 0.0:
        rng = random.Random(seed)
        for v in bm.verts:
            n = v.co.normalized()
            rip = math.sin(v.co.x * 260.0 + 0.7) * math.cos(v.co.y * 240.0 - 0.4) + 0.6 * math.sin(v.co.z * 310.0 + rng.uniform(-0.3, 0.3))
            v.co += n * (displace_amp * rip)
    return _link_mesh_obj(name, bm, mat, col, loc, (0.0, 0.0, 0.0), parent)


def _make_curved_pipe(name: str, col: bpy.types.Collection, pts: list[tuple[float, float, float]], radius: float, mat: bpy.types.Material, parent: Any = None) -> bpy.types.Object:
    cdata = bpy.data.curves.new(name=f"{name}_Spline", type="CURVE")
    cdata.dimensions, cdata.bevel_depth, cdata.bevel_resolution, cdata.use_fill_caps = "3D", radius, 4, True
    sp = cdata.splines.new(type="NURBS")
    sp.points.add(len(pts) - 1)
    for i, (px, py, pz) in enumerate(pts):
        sp.points[i].co = (px, py, pz, 1.0)
    sp.use_endpoint_u, sp.order_u = True, min(4, len(pts))
    cdata.materials.append(mat)
    obj = bpy.data.objects.new(name, cdata)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _make_embossed_text(name: str, col: bpy.types.Collection, body: str, size: float, extrude: float, mat: bpy.types.Material, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], parent: Any, font_data: Any = None, align_x: str = "CENTER", align_y: str = "CENTER", bevel_depth: float = 0.00008) -> bpy.types.Object:
    cdata = bpy.data.curves.new(name=f"{name}_Curve", type="FONT")
    cdata.body, cdata.size, cdata.extrude = body, size, extrude
    cdata.bevel_depth, cdata.bevel_resolution, cdata.align_x, cdata.align_y = bevel_depth, 1, align_x, align_y
    if font_data is not None:
        cdata.font = font_data
    cdata.materials.append(mat)
    tobj = bpy.data.objects.new(name, cdata)
    tobj.parent, tobj.location, tobj.visible_shadow = parent, loc, False
    tobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(tobj)
    return tobj
