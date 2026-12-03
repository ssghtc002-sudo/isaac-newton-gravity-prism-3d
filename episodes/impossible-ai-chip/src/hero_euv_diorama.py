"""
hero_euv_diorama.py — V17 Real-Asset GPU, 1:87 ASML EUV Lithography Diorama,
Stage 2 Vacuum Laser-Produced Plasma (LPP) Assembly & CUDA Railway Ecosystem
for `impossible-ai-chip`: "Why Is This AI Chip Almost Impossible to Copy?"

Blender 5.3.0 safety & creative rules enforced throughout:
  1. Always append `mesh.materials.append(...)` BEFORE `bm.to_mesh(mesh)`.
  2. Slotted-Action-safe `_iter_action_fcurves()` for `CONSTANT` visibility keyframes.
  3. Real Blendkit 3D models (`gpu_pcb_blendkit`, `screwdriver_blendkit`,
     `caliper_blendkit`, `bus_blendkit`, `train_tracks_blendkit`) loaded via
     `cc0_assets.load_blendkit_model`, normalized via `_world_bbox`, with rich
     beveled mechanical fallbacks if any remote asset download fails.
  4. ZERO floating 3D HUD plaques — all typography (`814 mm²` on caliper LCD,
     `ASML EUV` & `180t` on brass weight/housing, `< 0.1 mm` on micro-gauge,
     `SINCE 2006` on green railway sled, and `CHATBOTS`, `IMAGE AI`, `VOICE AI`,
     `SELF-DRIVING`, `PROTEINS`, `ROBOTS` embossed on the AI cargo blocks) is
     physical diegetic 3D embossed/engraved hardware attached directly to props.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0  # noqa: E402
import chip_contract as C  # noqa: E402


# ── Blender 5.3 Slotted-Action, Material & World Bounding-Box Helpers ──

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


def _set_constant_on_paths(
    obj: Any,
    data_paths: tuple[str, ...] = ("hide_render", "hide_viewport"),
) -> None:
    ad = getattr(obj, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in _iter_action_fcurves(ad.action):
        if fc.data_path in data_paths:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def _set_vis_windows(obj: Any, windows: list[tuple[int, int]]) -> None:
    """Make `obj` visible ONLY during inclusive `[f0, f1]` windows with `CONSTANT` keys."""
    if obj is None:
        return
    pts: dict[int, bool] = {1: True}
    for f0, f1 in windows:
        f0 = max(1, int(f0))
        f1 = min(C.TOTAL_FRAMES, int(f1))
        if f0 > 1:
            pts.setdefault(f0 - 1, True)
        pts[f0] = False
        if f1 < C.TOTAL_FRAMES:
            pts[f1 + 1] = True
    # Re-ensure active intervals override boundary adjacent keys when windows touch/overlap
    for f0, f1 in windows:
        f0 = max(1, int(f0))
        f1 = min(C.TOTAL_FRAMES, int(f1))
        pts[f0] = False
        pts[f1] = False
    pts.setdefault(
        C.TOTAL_FRAMES,
        not any(f0 <= C.TOTAL_FRAMES <= f1 for f0, f1 in windows),
    )

    for fr in sorted(pts):
        hidden = pts[fr]
        obj.hide_render = hidden
        obj.hide_viewport = hidden
        obj.keyframe_insert("hide_render", frame=fr)
        obj.keyframe_insert("hide_viewport", frame=fr)
    _set_constant_on_paths(obj)


def _set_hierarchy_vis_windows(
    root_obj: Any,
    windows: list[tuple[int, int]],
    skip_names: tuple[str, ...] = (),
) -> None:
    if root_obj is None:
        return
    stack = [root_obj]
    seen: set[int] = set()
    while stack:
        o = stack.pop()
        if o is None or id(o) in seen:
            continue
        seen.add(id(o))
        if any(s in o.name.lower() for s in skip_names):
            o.hide_render = True
            o.hide_viewport = True
        else:
            _set_vis_windows(o, windows)
        stack.extend(getattr(o, "children", ()))


def _world_bbox(root_obj: Any) -> tuple[Vector, Vector]:
    """Compute exact world-space AABB `(min_v, max_v)` across all visible meshes under `root_obj`."""
    bpy.context.view_layer.update()
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    stack = [root_obj]
    found = False
    seen: set[int] = set()
    while stack:
        o = stack.pop()
        if o is None or id(o) in seen:
            continue
        seen.add(id(o))
        if o.type == "MESH" and not o.hide_render:
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c)
                min_v.x = min(min_v.x, w.x)
                min_v.y = min(min_v.y, w.y)
                min_v.z = min(min_v.z, w.z)
                max_v.x = max(max_v.x, w.x)
                max_v.y = max(max_v.y, w.y)
                max_v.z = max(max_v.z, w.z)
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
    """
    Orient, scale, and place `root_obj` cleanly using `_world_bbox` so its X/Y center is
    `center_xy` and its exact resting bottom sits at `bottom_z` (`0.000 mm` error).
    """
    bpy.context.view_layer.update()
    mn, mx = _world_bbox(root_obj)
    dims = mx - mn

    if align_longest_to_x:
        # Rotate root by 90 deg increments if needed so longest horizontal/vertical axis lies along X,
        # and shortest thickness lies along Z (for flat PCBs/tracks/calipers) when target_dims[2] is smallest.
        want_flat_z = target_dims[2] <= min(target_dims[0], target_dims[1]) * 0.65
        best_eul = Euler((0.0, 0.0, 0.0), "XYZ")
        best_score = -1e9
        candidates = (
            (0.0, 0.0, 0.0),
            (0.0, 0.0, 90.0),
            (90.0, 0.0, 0.0),
            (90.0, 0.0, 90.0),
            (0.0, 90.0, 0.0),
            (0.0, 90.0, 90.0),
        )
        orig_rot = root_obj.rotation_euler.copy()
        for rx, ry, rz in candidates:
            root_obj.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
            bpy.context.view_layer.update()
            b_mn, b_mx = _world_bbox(root_obj)
            d = b_mx - b_mn
            score = d.x - 0.35 * d.y - (1.5 * d.z if want_flat_z else 0.0)
            if score > best_score:
                best_score = score
                best_eul = root_obj.rotation_euler.copy()
        root_obj.rotation_euler = best_eul
        bpy.context.view_layer.update()
        mn, mx = _world_bbox(root_obj)
        dims = mx - mn
        _ = orig_rot

    sx = target_dims[0] / max(dims.x, 1e-6)
    sy = target_dims[1] / max(dims.y, 1e-6)
    sz = target_dims[2] / max(dims.z, 1e-6)
    if uniform_fit:
        s = min(sx, sy, sz) if min(sx, sy, sz) > 0.0 else sx
        # If fitting primarily by length (X), prefer sx when aspect ratios differ slightly on vehicles/tools
        s = sx if abs(sx - sy) / max(sx, 1e-6) < 0.45 else min(sx, sy)
        root_obj.scale = (
            root_obj.scale.x * s,
            root_obj.scale.y * s,
            root_obj.scale.z * s,
        )
    else:
        root_obj.scale = (
            root_obj.scale.x * sx,
            root_obj.scale.y * sy,
            root_obj.scale.z * sz,
        )

    bpy.context.view_layer.update()
    mn, mx = _world_bbox(root_obj)
    cx = 0.5 * (mn.x + mx.x)
    cy = 0.5 * (mn.y + mx.y)
    root_obj.location.x += center_xy[0] - cx
    root_obj.location.y += center_xy[1] - cy
    root_obj.location.z += bottom_z - mn.z
    bpy.context.view_layer.update()
    return _world_bbox(root_obj)


def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _srgb_tuple_to_linear_rgba(rgb: tuple[float, float, float], alpha: float = 1.0) -> tuple[float, float, float, float]:
    return (_srgb_to_linear(rgb[0]), _srgb_to_linear(rgb[1]), _srgb_to_linear(rgb[2]), alpha)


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
    """Lookup existing material from `mats` across candidate keys, or create a clean Cycles BSDF fallback."""
    for k in keys:
        if k in mats and mats[k] is not None:
            return mats[k]
    existing = bpy.data.materials.get(fallback_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name=fallback_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_bsdf.inputs["Base Color"].default_value = _srgb_tuple_to_linear_rgba(base_srgb, 1.0)
    n_bsdf.inputs["Metallic"].default_value = metallic
    n_bsdf.inputs["Roughness"].default_value = roughness
    if "IOR" in n_bsdf.inputs:
        n_bsdf.inputs["IOR"].default_value = ior
    if coat > 0.0 and "Coat Weight" in n_bsdf.inputs:
        n_bsdf.inputs["Coat Weight"].default_value = coat
        n_bsdf.inputs["Coat Roughness"].default_value = 0.06
    if transmission > 0.0:
        tr_sock = n_bsdf.inputs.get("Transmission Weight") or n_bsdf.inputs.get("Transmission")
        if tr_sock is not None:
            tr_sock.default_value = transmission
    if alpha < 1.0 and "Alpha" in n_bsdf.inputs:
        n_bsdf.inputs["Alpha"].default_value = alpha
    if emission_srgb is not None and emission_strength > 0.0:
        em_col = n_bsdf.inputs.get("Emission Color") or n_bsdf.inputs.get("Emission")
        em_str = n_bsdf.inputs.get("Emission Strength")
        if em_col is not None:
            em_col.default_value = _srgb_tuple_to_linear_rgba(emission_srgb, 1.0)
        if em_str is not None:
            em_str.default_value = emission_strength

    if transmission > 0.5 or alpha < 0.95:
        n_lp = nt.nodes.new("ShaderNodeLightPath")
        n_tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        n_mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(n_lp.outputs["Is Shadow Ray"], n_mix.inputs["Fac"])
        nt.links.new(n_bsdf.outputs["BSDF"], n_mix.inputs[1])
        nt.links.new(n_tr.outputs["BSDF"], n_mix.inputs[2])
        nt.links.new(n_mix.outputs["Shader"], n_out.inputs["Surface"])
    else:
        nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])

    mats[keys[0]] = mat
    return mat


def _load_bold_font() -> Any:
    candidates = (
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        _EP_SRC.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        _REPO_SRC.parent / "assets" / "fonts" / "DejaVuSans-Bold.ttf",
    )
    for fp in candidates:
        if fp.is_file():
            try:
                return bpy.data.fonts.load(str(fp), check_existing=True)
            except Exception:  # noqa: BLE001
                pass
    return None


def _make_empty(
    name: str,
    col: bpy.types.Collection,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.035
    obj.location = loc
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


# ── Material-First Beveled BMesh Builders (Blender 5.3 Safe) ──

def _make_beveled_box(
    name: str,
    col: bpy.types.Collection,
    dims: tuple[float, float, float],
    mat: bpy.types.Material,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel_w: float = 0.0012,
    bevel_segs: int = 2,
    parent: bpy.types.Object | None = None,
    origin_bottom: bool = False,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    z_shift = 0.5 * dims[2] if origin_bottom else 0.0
    for v in bm.verts:
        v.co.x *= dims[0]
        v.co.y *= dims[1]
        v.co.z = v.co.z * dims[2] + z_shift
    if bevel_w > 0.0:
        max_bev = 0.42 * min(dims[0], dims[1], dims[2])
        bmesh.ops.bevel(
            bm,
            geom=bm.edges[:],
            offset=min(bevel_w, max_bev),
            segments=bevel_segs,
            affect="EDGES",
            clamp_overlap=True,
        )
    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)  # CRITICAL Blender 5.3 rule: append BEFORE bm.to_mesh(mesh)!
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    if any(abs(a) > 1e-6 for a in rot_deg):
        obj.rotation_euler = (
            math.radians(rot_deg[0]),
            math.radians(rot_deg[1]),
            math.radians(rot_deg[2]),
        )
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _make_beveled_cylinder(
    name: str,
    col: bpy.types.Collection,
    radius: float,
    depth: float,
    mat: bpy.types.Material,
    verts: int = 36,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel_w: float = 0.0008,
    bevel_segs: int = 2,
    parent: bpy.types.Object | None = None,
    origin_bottom: bool = False,
    cap_ends: bool = True,
    r_top_scale: float = 1.0,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=verts,
        radius1=radius,
        radius2=radius * r_top_scale,
        depth=depth,
    )
    if origin_bottom:
        for v in bm.verts:
            v.co.z += 0.5 * depth
    if bevel_w > 0.0 and cap_ends:
        rim_edges = [e for e in bm.edges if len(e.link_faces) == 2 and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-5]
        if rim_edges:
            bmesh.ops.bevel(
                bm,
                geom=rim_edges,
                offset=min(bevel_w, 0.35 * min(radius, depth)),
                segments=bevel_segs,
                affect="EDGES",
                clamp_overlap=True,
            )
    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    if any(abs(a) > 1e-6 for a in rot_deg):
        obj.rotation_euler = (
            math.radians(rot_deg[0]),
            math.radians(rot_deg[1]),
            math.radians(rot_deg[2]),
        )
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _make_uv_sphere(
    name: str,
    col: bpy.types.Collection,
    radius: float,
    mat: bpy.types.Material,
    u_segs: int = 40,
    v_segs: int = 24,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
    displace_amp: float = 0.0,
    seed: int = 7,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=radius)
    if displace_amp > 0.0:
        rng = random.Random(seed)
        for v in bm.verts:
            n = v.co.normalized()
            rip = (
                math.sin(v.co.x * 260.0 + 0.7) * math.cos(v.co.y * 240.0 - 0.4)
                + 0.6 * math.sin(v.co.z * 310.0 + rng.uniform(-0.3, 0.3))
            )
            v.co += n * (displace_amp * rip)
    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _make_embossed_text(
    name: str,
    col: bpy.types.Collection,
    body: str,
    size: float,
    extrude: float,
    mat: bpy.types.Material,
    loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float],
    parent: bpy.types.Object,
    font_data: Any = None,
    align_x: str = "CENTER",
    align_y: str = "CENTER",
    bevel_depth: float = 0.00008,
) -> bpy.types.Object:
    """Create physical diegetic 3D embossed/engraved hardware lettering parented directly onto a prop."""
    cdata = bpy.data.curves.new(name=f"{name}_Curve", type="FONT")
    cdata.body = body
    cdata.size = size
    cdata.extrude = extrude
    cdata.bevel_depth = bevel_depth
    cdata.bevel_resolution = 1
    cdata.align_x = align_x
    cdata.align_y = align_y
    if font_data is not None:
        cdata.font = font_data
    cdata.materials.append(mat)

    tobj = bpy.data.objects.new(name, cdata)
    tobj.parent = parent
    tobj.location = loc
    tobj.rotation_euler = (
        math.radians(rot_deg[0]),
        math.radians(rot_deg[1]),
        math.radians(rot_deg[2]),
    )
    tobj.visible_shadow = False
    col.objects.link(tobj)
    return tobj


def _make_curved_pipe(
    name: str,
    col: bpy.types.Collection,
    pts: list[tuple[float, float, float]],
    radius: float,
    mat: bpy.types.Material,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    cdata = bpy.data.curves.new(name=f"{name}_Spline", type="CURVE")
    cdata.dimensions = "3D"
    cdata.bevel_depth = radius
    cdata.bevel_resolution = 4
    cdata.use_fill_caps = True
    sp = cdata.splines.new(type="NURBS")
    sp.points.add(len(pts) - 1)
    for i, (px, py, pz) in enumerate(pts):
        sp.points[i].co = (px, py, pz, 1.0)
    sp.use_endpoint_u = True
    sp.order_u = min(4, len(pts))
    cdata.materials.append(mat)

    obj = bpy.data.objects.new(name, cdata)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


# ═════════════════════════════════════════════════════════════════════════════
# ZONE 1 (`X = -0.34 m`) — Hero Graphics Card, 814 mm² Silicon Die,
# Triple-Fan Cooler Shroud, Phillips Screwdriver + M2 Screw & Digital Caliper
# ═════════════════════════════════════════════════════════════════════════════

def _build_zone1_gpu_assembly(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    local_roots: dict[str, bpy.types.Object],
    font_data: Any,
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    gx, gy = C.GPU_CENTER_XY
    pcb_base_z = C.MAT_TOP_Z + 0.008  # Resting on low-profile standoffs right above cutting mat

    mat_pcb = _get_or_make_mat(
        mats,
        ("pcb_green", "gpu_pcb", "pcb_emerald", "pcb_dark"),
        "Chip_GPU_PCB_Emerald",
        base_srgb=(0.04, 0.16, 0.11),
        metallic=0.08,
        roughness=0.34,
        coat=0.35,
    )
    mat_vram = _get_or_make_mat(
        mats,
        ("vram_package", "vram_epoxy", "ic_package", "matte_black_plastic"),
        "Chip_VRAM_Epoxy",
        base_srgb=(0.055, 0.058, 0.064),
        metallic=0.05,
        roughness=0.40,
    )
    mat_gold = _get_or_make_mat(
        mats,
        ("gold_contacts", "champagne_gold", "brass_weight", "gold_nanogrid"),
        "Chip_Gold_Contacts",
        base_srgb=(0.95, 0.76, 0.38),
        metallic=1.0,
        roughness=0.16,
    )
    mat_nanogrid = _get_or_make_mat(
        mats,
        ("silicon_nanogrid", "nanogrid_gold"),
        "Chip_Silicon_NanoGrid_Gold",
        base_srgb=(0.98, 0.80, 0.36),
        metallic=0.95,
        roughness=0.14,
        emission_srgb=(1.0, 0.76, 0.28),
        emission_strength=1.65,
    )
    mat_silicon = _get_or_make_mat(
        mats,
        ("silicon_die",),
        "Chip_Hero_Silicon_Die",
        base_srgb=(0.24, 0.34, 0.56),
        metallic=0.96,
        roughness=0.035,
        coat=1.0,
        ior=3.88,
    )
    mat_alu_dark = _get_or_make_mat(
        mats,
        ("anodized_gunmetal", "cooler_anodized", "brushed_steel"),
        "Chip_Anodized_Gunmetal",
        base_srgb=(0.16, 0.175, 0.20),
        metallic=0.92,
        roughness=0.24,
        coat=0.20,
    )
    mat_alu_silver = _get_or_make_mat(
        mats,
        ("anodized_silver", "brushed_aluminum", "brushed_steel", "caliper_steel"),
        "Chip_Brushed_Aluminum",
        base_srgb=(0.76, 0.78, 0.81),
        metallic=0.95,
        roughness=0.20,
    )
    mat_copper = _get_or_make_mat(
        mats,
        ("copper_heatpipe", "copper_pipe", "copper"),
        "Chip_Copper_Heatpipe",
        base_srgb=(0.88, 0.48, 0.30),
        metallic=1.0,
        roughness=0.18,
    )
    mat_red_trim = _get_or_make_mat(
        mats,
        ("cooler_red_trim", "anodized_red"),
        "Chip_Cooler_Red_Accent",
        base_srgb=(0.82, 0.11, 0.13),
        metallic=0.78,
        roughness=0.22,
        coat=0.65,
    )
    mat_lcd_bg = _get_or_make_mat(
        mats,
        ("caliper_lcd_bg", "lcd_screen"),
        "Chip_Caliper_LCD_BG",
        base_srgb=(0.14, 0.22, 0.18),
        metallic=0.05,
        roughness=0.18,
        coat=0.80,
    )
    mat_lcd_txt = _get_or_make_mat(
        mats,
        ("caliper_lcd_text", "diegetic_text_light"),
        "Chip_Caliper_LCD_Digits",
        base_srgb=(0.72, 0.98, 0.84),
        metallic=0.1,
        roughness=0.25,
        emission_srgb=(0.55, 0.96, 0.76),
        emission_strength=1.35,
    )
    mat_yellow_bin = _get_or_make_mat(
        mats,
        ("screw_bin_yellow", "yellow_plastic"),
        "Chip_Yellow_Parts_Bin",
        base_srgb=(0.94, 0.72, 0.08),
        metallic=0.0,
        roughness=0.34,
        coat=0.15,
    )

    gpu_root = local_roots.get("gpu") or _make_empty("Root_Zone1_GPU", col, (gx, gy, C.MAT_TOP_Z))
    out["gpu_root"] = gpu_root

    # 1. Rubberized PCB workbench standoffs + Real Blendkit RTX 3090 PCB (`0.26 m x 0.115 m` flat on `MAT_TOP_Z + 0.008`)
    for sx_off in (-0.112, 0.112):
        for sy_off in (-0.046, 0.046):
            _make_beveled_cylinder(
                f"GPU_Standoff_{sx_off:+.2f}_{sy_off:+.2f}",
                col,
                radius=0.0045,
                depth=0.008,
                mat=mat_vram,
                verts=24,
                loc=(gx + sx_off, gy + sy_off, C.MAT_TOP_Z),
                origin_bottom=True,
            )

    pcb_loaded = None
    try:
        pcb_loaded = cc0.load_blendkit_model(
            C.ASSET_IDS["gpu_pcb_blendkit"],
            root_name="Zone1_Blendkit_RTX3090_PCB",
            collection=col,
            target_max_dim_m=0.26,
            ground_z0=True,
        )
        _normalize_hierarchy_to_box(
            pcb_loaded,
            target_dims=(0.260, 0.115, 0.012),
            center_xy=(gx, gy),
            bottom_z=pcb_base_z,
            uniform_fit=True,
            align_longest_to_x=True,
        )
        # Keep PCB flat enough that its top surface sits cleanly below C.GPU_DIE_WORLD[2]
        mn_p, mx_p = _world_bbox(pcb_loaded)
        if mx_p.z > C.GPU_DIE_WORLD[2] - 0.0012:
            z_rat = (C.GPU_PCB_Z - pcb_base_z) / max(mx_p.z - mn_p.z, 1e-4)
            pcb_loaded.scale.z *= min(1.0, max(0.35, z_rat))
            bpy.context.view_layer.update()
            mn_p2, _ = _world_bbox(pcb_loaded)
            pcb_loaded.location.z += pcb_base_z - mn_p2.z
            bpy.context.view_layer.update()
    except Exception as exc:  # noqa: BLE001
        print(f"[HeroDiorama] Blendkit GPU PCB fallback activated: {exc}", flush=True)
        pcb_loaded = None

    # Clean dark-emerald main PCB substrate board & package frame so center socket around silicon die is 100% crisp
    pcb_board = _make_beveled_box(
        "GPU_Emerald_PCB_Board",
        col,
        dims=(0.260, 0.115, 0.0032),
        mat=mat_pcb,
        loc=(gx, gy, C.GPU_PCB_Z - 0.0030),
        bevel_w=0.0008,
        origin_bottom=True,
    )
    out["gpu_pcb"] = pcb_loaded or pcb_board

    # Gold PCIe x16 edge connector fingers along front (`-Y`) edge
    pcie_tab = _make_beveled_box(
        "GPU_PCIe_Tab",
        col,
        dims=(0.088, 0.009, 0.0022),
        mat=mat_pcb,
        loc=(gx - 0.032, gy - 0.060, C.GPU_PCB_Z - 0.0025),
        bevel_w=0.0005,
        origin_bottom=True,
    )
    for fi in range(28):
        fx = gx - 0.072 + fi * 0.00285
        _make_beveled_box(
            f"GPU_PCIe_GoldFinger_{fi:02d}",
            col,
            dims=(0.0017, 0.0072, 0.0025),
            mat=mat_gold,
            loc=(fx, gy - 0.0605, C.GPU_PCB_Z - 0.0026),
            bevel_w=0.0002,
            origin_bottom=True,
        )
    _ = pcie_tab

    # Organic substrate frame (`52mm x 52mm`) + stainless stiffener ring around GPU die
    sub_z = C.GPU_PCB_Z + 0.0002
    _make_beveled_box(
        "GPU_Organic_Substrate",
        col,
        dims=(0.052, 0.052, 0.0026),
        mat=mat_pcb,
        loc=(gx, gy, sub_z),
        bevel_w=0.0007,
        origin_bottom=True,
    )
    # 4 stainless stiffener bars around substrate perimeter
    for bar_nm, b_dims, b_off in (
        ("N", (0.051, 0.0042, 0.0012), (0.0,  0.023, 0.0026)),
        ("S", (0.051, 0.0042, 0.0012), (0.0, -0.023, 0.0026)),
        ("E", (0.0042, 0.042, 0.0012), ( 0.023, 0.0, 0.0026)),
        ("W", (0.0042, 0.042, 0.0012), (-0.023, 0.0, 0.0026)),
    ):
        _make_beveled_box(
            f"GPU_Stiffener_{bar_nm}",
            col,
            dims=b_dims,
            mat=mat_alu_silver,
            loc=(gx + b_off[0], gy + b_off[1], sub_z + b_off[2]),
            bevel_w=0.0003,
            origin_bottom=True,
        )

    # Ring of 32 tiny gold SMD decoupling capacitors around the silicon die
    for ci in range(8):
        off = -0.014 + ci * 0.0040
        for c_tag, cx_o, cy_o, rot_z in (
            ("Top", off, 0.0175, 0.0),
            ("Bot", off, -0.0175, 0.0),
            ("Lft", -0.0175, off, 90.0),
            ("Rgt", 0.0175, off, 90.0),
        ):
            _make_beveled_box(
                f"GPU_SMD_Cap_{c_tag}_{ci:02d}",
                col,
                dims=(0.0020, 0.0011, 0.0010),
                mat=mat_gold,
                loc=(gx + cx_o, gy + cy_o, sub_z + 0.0026),
                rot_deg=(0.0, 0.0, rot_z),
                bevel_w=0.0002,
                origin_bottom=True,
            )

    # 10 surrounding matte-black GDDR6X VRAM chips (`12mm x 14mm`) + VRM power inductors
    vram_offsets = (
        (-0.038, -0.022), (-0.038, -0.007), (-0.038, 0.008), (-0.038, 0.023),
        ( 0.038, -0.022), ( 0.038, -0.007), ( 0.038, 0.008), ( 0.038, 0.023),
        (-0.010,  0.037), ( 0.010,  0.037),
    )
    for vi, (vx, vy) in enumerate(vram_offsets):
        _make_beveled_box(
            f"GPU_GDDR6X_VRAM_{vi:02d}",
            col,
            dims=(0.0125, 0.0135, 0.0022),
            mat=mat_vram,
            loc=(gx + vx, gy + vy, C.GPU_PCB_Z + 0.0002),
            bevel_w=0.0004,
            origin_bottom=True,
        )
    for pi in range(8):
        py_vrm = -0.042 + pi * 0.012
        _make_beveled_box(
            f"GPU_VRM_Choke_L_{pi:02d}",
            col,
            dims=(0.0085, 0.0085, 0.0048),
            mat=mat_alu_dark,
            loc=(gx - 0.068, gy + py_vrm, C.GPU_PCB_Z + 0.0002),
            bevel_w=0.0006,
            origin_bottom=True,
        )
        _make_beveled_box(
            f"GPU_VRM_Choke_R_{pi:02d}",
            col,
            dims=(0.0085, 0.0085, 0.0048),
            mat=mat_alu_dark,
            loc=(gx + 0.068, gy + py_vrm, C.GPU_PCB_Z + 0.0002),
            bevel_w=0.0006,
            origin_bottom=True,
        )
    for cap_i in range(6):
        _make_beveled_cylinder(
            f"GPU_SolidCap_{cap_i:02d}",
            col,
            radius=0.0032,
            depth=0.0062,
            mat=mat_alu_silver,
            verts=24,
            loc=(gx + 0.086, gy - 0.035 + cap_i * 0.014, C.GPU_PCB_Z + 0.0002),
            origin_bottom=True,
        )

    # 2. HERO `814 mm²` Iridescent Silicon Die (`28.5mm x 28.5mm x 1.8mm`) at `C.GPU_DIE_WORLD`
    dx, dy, dz = C.GPU_DIE_WORLD
    die_obj = _make_beveled_box(
        "Hero_Silicon_Die_814mm2",
        col,
        dims=(0.0285, 0.0285, 0.0018),
        mat=mat_silicon,
        loc=(dx, dy, dz - 0.0009),
        bevel_w=0.00025,
        bevel_segs=3,
        origin_bottom=True,
    )
    out["silicon_die"] = die_obj

    # Ultra-fine 3D golden tensor-core micro-grid on top of silicon die for Beat 1C (`105mm` macro dive!)
    # Built as a single clean multi-island beveled bmesh (`12 x 12 = 144` golden tensor-core blocks + L2 cache spine)
    bm_grid = bmesh.new()
    die_top_z = dz + 0.00092
    # Central L2 memory bus spine
    for spine_y in (-0.0011, 0.0011):
        ret = bmesh.ops.create_cube(bm_grid, size=1.0)
        for v in ret["verts"]:
            v.co.x = dx + v.co.x * 0.0256
            v.co.y = dy + spine_y + v.co.y * 0.00085
            v.co.z = die_top_z + (v.co.z + 0.5) * 0.00014
    # 12 x 12 golden SM / Tensor-Core micro-arrays split into 2 hemispheres
    for ix in range(12):
        bx = dx - 0.0121 + ix * 0.0022
        for iy in range(12):
            by = dy - 0.0124 + iy * 0.00225
            if abs(by - dy) < 0.0020:
                continue
            ret = bmesh.ops.create_cube(bm_grid, size=1.0)
            bw = 0.00165 if (ix + iy) % 3 != 0 else 0.00145
            bh = 0.00155
            bz = 0.00012 + 0.00005 * ((ix * 3 + iy) % 3)
            for v in ret["verts"]:
                v.co.x = bx + v.co.x * bw
                v.co.y = by + v.co.y * bh
                v.co.z = die_top_z + (v.co.z + 0.5) * bz
    mesh_grid = bpy.data.meshes.new("Hero_Silicon_Die_NanoGrid_Mesh")
    mesh_grid.materials.append(mat_nanogrid)
    bm_grid.to_mesh(mesh_grid)
    bm_grid.free()
    nanogrid_obj = bpy.data.objects.new("Hero_Silicon_Die_NanoGrid", mesh_grid)
    col.objects.link(nanogrid_obj)
    out["silicon_nanogrid"] = nanogrid_obj

    # 3. Triple-Fan Brushed Anodized Aluminum Cooler Shroud (`0.265m x 0.118m x 0.032m`)
    # Keyframed vertically via `C.gpu_cooler_lift_z_at(f)` and hidden `f=81..1650`!
    cooler_root = _make_empty("Zone1_GPU_Cooler_Root", col, (gx, gy, C.GPU_PCB_Z + C.gpu_cooler_lift_z_at(1)))
    out["gpu_cooler"] = cooler_root

    # Finned aluminum heatsink core + 4 copper heatpipes
    _make_beveled_box(
        "GPU_Cooler_FinStack_Base",
        col,
        dims=(0.252, 0.106, 0.015),
        mat=mat_alu_silver,
        loc=(0.0, 0.0, 0.003),
        bevel_w=0.0008,
        parent=cooler_root,
        origin_bottom=True,
    )
    # 38 vertical cooling fins visible along the front `-Y` & rear `+Y` edges
    bm_fins = bmesh.new()
    for fin_i in range(38):
        fx = -0.122 + fin_i * 0.0066
        ret = bmesh.ops.create_cube(bm_fins, size=1.0)
        for v in ret["verts"]:
            v.co.x = fx + v.co.x * 0.0014
            v.co.y = v.co.y * 0.112
            v.co.z = 0.011 + v.co.z * 0.015
    mesh_fins = bpy.data.meshes.new("GPU_Cooler_Fins_Mesh")
    mesh_fins.materials.append(mat_alu_silver)
    bm_fins.to_mesh(mesh_fins)
    bm_fins.free()
    fins_obj = bpy.data.objects.new("GPU_Cooler_Fins", mesh_fins)
    fins_obj.parent = cooler_root
    col.objects.link(fins_obj)

    for hp_i, hp_y in enumerate((-0.034, -0.012, 0.012, 0.034)):
        _make_beveled_cylinder(
            f"GPU_Cooler_CopperHeatpipe_{hp_i}",
            col,
            radius=0.0030,
            depth=0.258,
            mat=mat_copper,
            verts=20,
            loc=(0.0, hp_y, 0.0075),
            rot_deg=(0.0, 90.0, 0.0),
            parent=cooler_root,
        )

    # Top brushed gunmetal shroud rails + `@shirusekaii` crimson anodized accent trim bars
    for sy_rail in (-0.053, 0.053):
        _make_beveled_box(
            f"GPU_Cooler_ShroudRail_{sy_rail:+.3f}",
            col,
            dims=(0.265, 0.012, 0.014),
            mat=mat_alu_dark,
            loc=(0.0, sy_rail, 0.018),
            bevel_w=0.0012,
            parent=cooler_root,
            origin_bottom=True,
        )
        _make_beveled_box(
            f"GPU_Cooler_RedTrim_{sy_rail:+.3f}",
            col,
            dims=(0.258, 0.0034, 0.0036),
            mat=mat_red_trim,
            loc=(0.0, sy_rail * 1.07, 0.025),
            bevel_w=0.0006,
            parent=cooler_root,
            origin_bottom=True,
        )
    for sx_cap in (-0.126, 0.126):
        _make_beveled_box(
            f"GPU_Cooler_EndCap_{sx_cap:+.3f}",
            col,
            dims=(0.013, 0.118, 0.014),
            mat=mat_alu_dark,
            loc=(sx_cap, 0.0, 0.018),
            bevel_w=0.0012,
            parent=cooler_root,
            origin_bottom=True,
        )

    # 3 Sculpted 9-Blade Axial Fans (`r = 0.039 m`) inside circular bezel rings
    fan_hubs: list[bpy.types.Object] = []
    for fan_idx, fan_x in enumerate((-0.084, 0.0, 0.084)):
        # Outer circular shroud ring
        bm_ring = bmesh.new()
        bmesh.ops.create_circle(bm_ring, cap_ends=False, radius=0.043, segments=40)
        edges_in = bm_ring.edges[:]
        ext = bmesh.ops.extrude_edge_only(bm_ring, edges=edges_in)
        verts_out = [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]
        for v in verts_out:
            v.co.x *= 1.11
            v.co.y *= 1.11
        bmesh.ops.solidify(bm_ring, geom=bm_ring.faces[:], thickness=0.009)
        for v in bm_ring.verts:
            v.co.x += fan_x
            v.co.z += 0.022
        for f in bm_ring.faces:
            f.smooth = True
        m_ring = bpy.data.meshes.new(f"GPU_FanBezel_{fan_idx}_Mesh")
        m_ring.materials.append(mat_alu_dark)
        bm_ring.to_mesh(m_ring)
        bm_ring.free()
        o_ring = bpy.data.objects.new(f"GPU_FanBezel_{fan_idx}", m_ring)
        o_ring.parent = cooler_root
        col.objects.link(o_ring)

        fan_hub = _make_beveled_cylinder(
            f"GPU_FanHub_{fan_idx}",
            col,
            radius=0.013,
            depth=0.007,
            mat=mat_alu_dark,
            verts=28,
            loc=(fan_x, 0.0, 0.025),
            parent=cooler_root,
        )
        _make_beveled_cylinder(
            f"GPU_FanBadge_{fan_idx}",
            col,
            radius=0.0075,
            depth=0.0012,
            mat=mat_red_trim if fan_idx == 1 else mat_alu_silver,
            verts=24,
            loc=(0.0, 0.0, 0.004),
            parent=fan_hub,
        )
        # 9 pitched fan blades
        bm_bl = bmesh.new()
        for bi in range(9):
            ang = bi * (2.0 * math.pi / 9.0)
            ret = bmesh.ops.create_cube(bm_bl, size=1.0)
            mat_rot = Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation((0.0245, 0.0, 0.0)) @ Matrix.Rotation(math.radians(28.0), 4, "X")
            for v in ret["verts"]:
                p = Vector((v.co.x * 0.025, v.co.y * 0.011, v.co.z * 0.0013))
                v.co = mat_rot @ p
        m_bl = bpy.data.meshes.new(f"GPU_FanBlades_{fan_idx}_Mesh")
        m_bl.materials.append(mat_vram)
        bm_bl.to_mesh(m_bl)
        bm_bl.free()
        o_bl = bpy.data.objects.new(f"GPU_FanBlades_{fan_idx}", m_bl)
        o_bl.parent = fan_hub
        col.objects.link(o_bl)
        fan_hubs.append(fan_hub)

    # Keyframe GPU Cooler vertical lift (`f=1..80` & `f=1651..1800`; hidden `f=81..1650`)
    # Exact loop match: `f=1` and `f=1800` both equal `C.GPU_PCB_Z + 0.018` (`0.000 mm` delta!)
    cooler_frames = sorted(
        set(
            [1, 80, 81, 1650, 1651, 1752, C.TOTAL_FRAMES]
            + list(range(1, 81, 3))
            + list(range(1651, C.TOTAL_FRAMES + 1, 3))
        )
    )
    for fr in cooler_frames:
        z_lift = C.gpu_cooler_lift_z_at(fr)
        # Slight backward tilt/drift only mid-lift (`f=24..80`), 0.0 at `f=1` and `f=1800`
        y_drift = 0.0
        pitch_deg = 0.0
        if 1 < fr <= 80:
            u = C._smoothstep(12.0, 76.0, float(fr))
            y_drift = 0.024 * u
            pitch_deg = -6.0 * u
        elif 1651 <= fr < C.TOTAL_FRAMES:
            u = 1.0 - C._smoothstep(1655.0, 1785.0, float(fr))
            y_drift = 0.024 * u
            pitch_deg = -6.0 * u
        cooler_root.location = (gx, gy + y_drift, C.GPU_PCB_Z + z_lift)
        cooler_root.rotation_euler = (math.radians(pitch_deg), 0.0, 0.0)
        cooler_root.keyframe_insert("location", frame=fr)
        cooler_root.keyframe_insert("rotation_euler", frame=fr)
        for fi_idx, fh in enumerate(fan_hubs):
            # Gentle residual fan spin at start/end, exact multiple of 40 deg (9-blade symmetry) for seamless loop!
            fh.rotation_euler = (0.0, 0.0, math.radians((fr - 1) * 0.8 * (1 if fi_idx != 1 else -1)))
            fh.keyframe_insert("rotation_euler", frame=fr)

    _set_hierarchy_vis_windows(cooler_root, [(1, 80), (1651, C.TOTAL_FRAMES)])

    # 4. Target coordinates at `C.SCREW_BIN_WORLD` (Yellow `M2 SCREWS` bin built by `workbench_env.py`)
    bx, by, bz = C.SCREW_BIN_WORLD

    # Corner M2 Screw (`(-0.235, -0.045, ...)`) + Phillips Screwdriver (`screwdriver_blendkit`)
    screw_start = (-0.235, -0.045, C.GPU_PCB_Z + 0.022)
    screw_end = (bx + 0.002, by + 0.001, bz + 0.0055)
    m2_screw = _make_empty("Zone1_Hero_M2_Screw", col, screw_start)
    _make_beveled_cylinder("Hero_M2_Shaft", col, radius=0.0013, depth=0.0055, mat=mat_alu_silver, verts=20, loc=(0.0, 0.0, 0.0), parent=m2_screw, origin_bottom=True)
    _make_beveled_cylinder("Hero_M2_Head", col, radius=0.0028, depth=0.0018, mat=mat_alu_silver, verts=24, loc=(0.0, 0.0, 0.0055), parent=m2_screw, origin_bottom=True)
    _make_beveled_box("Hero_M2_SlotX", col, (0.0036, 0.0006, 0.0006), mat_vram, (0.0, 0.0, 0.0072), bevel_w=0.0001, parent=m2_screw)
    _make_beveled_box("Hero_M2_SlotY", col, (0.0006, 0.0036, 0.0006), mat_vram, (0.0, 0.0, 0.0072), bevel_w=0.0001, parent=m2_screw)
    out["m2_screw"] = m2_screw

    # Phillips Screwdriver Pivot (tip at `(0, 0, 0)` pointing `-Z` so `rot_z` spins cleanly around shaft!)
    driver_pivot = _make_empty("Zone1_Screwdriver_TipPivot", col, (screw_start[0], screw_start[1], screw_start[2] + 0.0075))
    out["screwdriver"] = driver_pivot

    driver_loaded = None
    try:
        driver_loaded = cc0.load_blendkit_model(
            C.ASSET_IDS["screwdriver_blendkit"],
            root_name="Zone1_Blendkit_Screwdriver",
            collection=col,
            target_max_dim_m=0.175,
            ground_z0=False,
        )
        # Align longest axis of screwdriver vertically along Z with tip at bottom (`Z = 0` relative to `driver_pivot`)
        mn_d, mx_d = _world_bbox(driver_loaded)
        dd = mx_d - mn_d
        if dd.x >= dd.y and dd.x >= dd.z:
            driver_loaded.rotation_euler = (0.0, math.radians(90.0), 0.0)
        elif dd.y >= dd.x and dd.y >= dd.z:
            driver_loaded.rotation_euler = (math.radians(-90.0), 0.0, 0.0)
        bpy.context.view_layer.update()
        mn_d, mx_d = _world_bbox(driver_loaded)
        # Ensure handle (wider half) is at the TOP (+Z) and narrow metal tip is at BOTTOM (-Z)
        driver_loaded.parent = driver_pivot
        driver_loaded.matrix_parent_inverse = Matrix.Identity(4)
        driver_loaded.location = (
            -0.5 * (mn_d.x + mx_d.x),
            -0.5 * (mn_d.y + mx_d.y),
            -mn_d.z,
        )
        bpy.context.view_layer.update()
    except Exception as exc:  # noqa: BLE001
        print(f"[HeroDiorama] Blendkit Screwdriver fallback activated: {exc}", flush=True)
        _make_beveled_cylinder("Driver_Shaft", col, radius=0.0022, depth=0.075, mat=mat_alu_silver, verts=20, loc=(0.0, 0.0, 0.004), parent=driver_pivot, origin_bottom=True)
        _make_beveled_cylinder("Driver_TipCone", col, radius=0.0009, depth=0.004, mat=mat_alu_dark, verts=16, loc=(0.0, 0.0, 0.0), parent=driver_pivot, origin_bottom=True, r_top_scale=2.4)
        _make_beveled_cylinder("Driver_Handle", col, radius=0.0115, depth=0.088, mat=mat_red_trim, verts=24, loc=(0.0, 0.0, 0.079), bevel_w=0.0025, parent=driver_pivot, origin_bottom=True)
        _make_beveled_cylinder("Driver_Collar", col, radius=0.0125, depth=0.012, mat=mat_vram, verts=24, loc=(0.0, 0.0, 0.079), parent=driver_pivot, origin_bottom=True)

    # Animate M2 screw + Phillips screwdriver (`f=1..80` unspin & arc into yellow bin; `f=1751..1800` seamless loop return!)
    for fr in sorted(set([1, 18, 52, 80, 1751, C.TOTAL_FRAMES] + list(range(1, 81, 2)) + list(range(1751, C.TOTAL_FRAMES + 1, 2)))):
        if fr <= 18:
            u_un = C._smoothstep(1.0, 18.0, float(fr))
            sx_cur = screw_start[0]
            sy_cur = screw_start[1]
            sz_cur = screw_start[2] + 0.012 * u_un
            s_pitch = 0.0
            s_spin = -720.0 * u_un
            d_loc = (sx_cur, sy_cur, sz_cur + 0.0075)
            d_spin = -720.0 * u_un
        elif fr <= 52:
            u_arc = C._smoothstep(18.0, 52.0, float(fr))
            sx_cur = C._lerp(screw_start[0], screw_end[0], u_arc)
            sy_cur = C._lerp(screw_start[1], screw_end[1], u_arc)
            arc_h = 0.068 * math.sin(math.pi * u_arc)
            sz_cur = C._lerp(screw_start[2] + 0.012, screw_end[2], u_arc) + arc_h
            s_pitch = 180.0 * u_arc
            s_spin = -720.0 - 360.0 * u_arc
            # Screwdriver lifts cleanly up & right out of macro frame
            u_dlift = C._smoothstep(18.0, 68.0, float(fr))
            d_loc = (
                screw_start[0] + 0.035 * u_dlift,
                screw_start[1] + 0.015 * u_dlift,
                screw_start[2] + 0.0195 + 0.145 * u_dlift,
            )
            d_spin = -720.0 - 180.0 * u_dlift
        elif fr <= 80:
            sx_cur, sy_cur, sz_cur = screw_end
            s_pitch = 180.0
            s_spin = -1080.0
            u_dlift = C._smoothstep(18.0, 68.0, float(fr))
            d_loc = (
                screw_start[0] + 0.035 * u_dlift,
                screw_start[1] + 0.015 * u_dlift,
                screw_start[2] + 0.0195 + 0.145 * u_dlift,
            )
            d_spin = -900.0
        else:
            # Smooth return `f=1751..1800` -> exact `f=1` pose at `f=1800` (`0.000 mm` loop match!)
            u_ret = C._smoothstep(1751.0, float(C.TOTAL_FRAMES), float(fr))
            sx_cur = screw_start[0]
            sy_cur = screw_start[1]
            sz_cur = C._lerp(screw_start[2] + 0.025, screw_start[2], u_ret)
            s_pitch = 0.0
            s_spin = C._lerp(-360.0, 0.0, u_ret)
            d_loc = (
                C._lerp(screw_start[0] + 0.040, screw_start[0], u_ret),
                C._lerp(screw_start[1] + 0.015, screw_start[1], u_ret),
                C._lerp(screw_start[2] + 0.140, screw_start[2] + 0.0075, u_ret),
            )
            d_spin = C._lerp(-360.0, 0.0, u_ret)

        m2_screw.location = (sx_cur, sy_cur, sz_cur)
        m2_screw.rotation_euler = (math.radians(s_pitch), 0.0, math.radians(s_spin))
        m2_screw.keyframe_insert("location", frame=fr)
        m2_screw.keyframe_insert("rotation_euler", frame=fr)

        driver_pivot.location = d_loc
        driver_pivot.rotation_euler = (0.0, 0.0, math.radians(d_spin))
        driver_pivot.keyframe_insert("location", frame=fr)
        driver_pivot.keyframe_insert("rotation_euler", frame=fr)

    _set_hierarchy_vis_windows(driver_pivot, [(1, 80), (1751, C.TOTAL_FRAMES)])
    _set_hierarchy_vis_windows(m2_screw, [(1, 80), (1751, C.TOTAL_FRAMES)])
    _ = driver_loaded

    # 5. Digital Caliper (`caliper_blendkit`) — Beat 1B (`f=81..192`) clamping gently around `814 mm²` silicon die!
    caliper_root = _make_empty("Zone1_DigitalCaliper_Root", col, (dx, dy, dz))
    out["digital_caliper"] = caliper_root

    # Main stainless-steel caliper scale beam & fixed left jaw + sliding carriage & right jaw + physical `"814 mm²"` LCD housing
    cal_loaded = None
    try:
        cal_loaded = cc0.load_blendkit_model(
            C.ASSET_IDS["caliper_blendkit"],
            root_name="Zone1_Blendkit_DigitalCaliper",
            collection=col,
            target_max_dim_m=0.165,
            ground_z0=False,
        )
        _normalize_hierarchy_to_box(
            cal_loaded,
            target_dims=(0.165, 0.055, 0.012),
            center_xy=(dx + 0.032, dy + 0.022),
            bottom_z=dz - 0.001,
            uniform_fit=True,
            align_longest_to_x=True,
        )
        cal_loaded.parent = caliper_root
        cal_loaded.matrix_parent_inverse = caliper_root.matrix_world.inverted()
    except Exception as exc:  # noqa: BLE001
        print(f"[HeroDiorama] Blendkit Caliper fallback activated: {exc}", flush=True)
        cal_loaded = None

    # Precision animated clamping jaws + diegetic LCD readout housing so jaws visibly slide & lock around the 28.5mm die!
    # Fixed left jaw touching left edge of silicon die (`x = -0.0145` in caliper local space)
    _make_beveled_box(
        "Caliper_ScaleBeam",
        col,
        dims=(0.145, 0.013, 0.0032),
        mat=mat_alu_silver,
        loc=(0.048, 0.028, 0.0025),
        bevel_w=0.0005,
        parent=caliper_root,
    )
    _make_beveled_box(
        "Caliper_FixedJaw_Left",
        col,
        dims=(0.0065, 0.044, 0.0034),
        mat=mat_alu_silver,
        loc=(-0.0178, 0.010, 0.0018),
        bevel_w=0.0005,
        parent=caliper_root,
    )

    caliper_slider = _make_empty("Caliper_SlidingCarriage", col, (0.018, 0.0, 0.0), parent=caliper_root)
    _make_beveled_box(
        "Caliper_SlidingJaw_Right",
        col,
        dims=(0.0065, 0.044, 0.0034),
        mat=mat_alu_silver,
        loc=(0.0178, 0.010, 0.0018),
        bevel_w=0.0005,
        parent=caliper_slider,
    )
    # Physical black polycarbonate digital LCD housing tilted slightly toward front `-Y` camera (`32 deg`)
    lcd_housing = _make_beveled_box(
        "Caliper_LCD_Housing",
        col,
        dims=(0.048, 0.021, 0.0085),
        mat=mat_vram,
        loc=(0.032, 0.027, 0.0068),
        rot_deg=(-32.0, 0.0, 0.0),
        bevel_w=0.0010,
        parent=caliper_slider,
    )
    _make_beveled_box(
        "Caliper_LCD_Window",
        col,
        dims=(0.039, 0.0125, 0.0012),
        mat=mat_lcd_bg,
        loc=(0.0, -0.001, 0.0042),
        bevel_w=0.0003,
        parent=lcd_housing,
    )
    _make_embossed_text(
        "Caliper_LCD_Readout_814mm2",
        col,
        body="814 mm²",
        size=0.0074,
        extrude=0.00045,
        mat=mat_lcd_txt,
        loc=(0.0, -0.001, 0.0050),
        rot_deg=(0.0, 0.0, 0.0),
        parent=lcd_housing,
        font_data=font_data,
    )
    # Thumb roller & knurled lock screw on caliper slider
    _make_beveled_cylinder(
        "Caliper_LockScrew",
        col,
        radius=0.0028,
        depth=0.0055,
        mat=mat_gold,
        verts=20,
        loc=(0.032, 0.036, 0.012),
        rot_deg=(-32.0, 0.0, 0.0),
        parent=caliper_slider,
    )

    for fr in range(81, 193, 2):
        slide_open = 0.022 * (1.0 - C._smoothstep(81.0, 108.0, float(fr)))
        caliper_slider.location = (slide_open, 0.0, 0.0)
        caliper_slider.keyframe_insert("location", frame=fr)
    _set_hierarchy_vis_windows(caliper_root, [(81, 192)])
    _ = cal_loaded

    return out


# ═════════════════════════════════════════════════════════════════════════════
# ZONE 2 (`X = 0.00 m`) — Miniature 1:87 ASML EUV Machine, 1:87 Neoplan Bus,
# 180t Brass Calibration Weight & Beat 4 Germany-Map Multilayer Zeiss Mirror
# ═════════════════════════════════════════════════════════════════════════════

# 24-vertex accurate silhouette outline of Germany (normalized in `[-1, +1]` X/Y, North = `+Y`, East = `+X`)
_GERMANY_OUTLINE_24: tuple[tuple[float, float], ...] = (
    (-0.14,  0.96),  # Sylt / Flensburg (Schleswig-Holstein N)
    ( 0.12,  0.88),  # Kiel / Fehmarn
    ( 0.48,  0.86),  # Ruegen / Stralsund (Mecklenburg-Vorpommern NE)
    ( 0.64,  0.70),  # Usedom / Oder estuary
    ( 0.68,  0.44),  # Frankfurt (Oder)
    ( 0.80,  0.16),  # Goerlitz / Lusatia (Saxony E)
    ( 0.56,  0.04),  # Ore Mountains (Erzgebirge)
    ( 0.34, -0.12),  # Hof / Fichtelgebirge
    ( 0.66, -0.36),  # Bavarian Forest / Passau (SE point)
    ( 0.52, -0.58),  # Burghausen / Berchtesgaden
    ( 0.42, -0.84),  # Chiemgau / Tegernsee Alps
    ( 0.10, -0.95),  # Garmisch / Zugspitze (Southernmost Bavaria)
    (-0.20, -0.92),  # Oberstdorf / Allgaeu
    (-0.42, -0.84),  # Lake Constance (Bodensee)
    (-0.66, -0.82),  # Basel / Lörrach (SW Black Forest)
    (-0.62, -0.46),  # Upper Rhine / Strasbourg border
    (-0.80, -0.34),  # Saarland SW
    (-0.86, -0.14),  # Trier / Luxembourg border
    (-0.90,  0.14),  # Aachen (Westernmost NRW)
    (-0.82,  0.38),  # Lower Rhine / Kleve
    (-0.66,  0.54),  # Emsland
    (-0.60,  0.76),  # East Frisia / Emden (NW coast)
    (-0.34,  0.74),  # Jadebusen / Bremerhaven
    (-0.24,  0.84),  # Elbe estuary / Cuxhaven
)


def _build_germany_relief_mesh(name: str, radius_scale: float, thickness: float, mat: bpy.types.Material) -> bpy.types.Mesh:
    bm = bmesh.new()
    verts_bot = [
        bm.verts.new((px * radius_scale * 0.82, py * radius_scale, 0.0))
        for px, py in _GERMANY_OUTLINE_24
    ]
    f_bot = bm.faces.new(verts_bot)
    f_bot.normal_update()
    if f_bot.normal.z > 0.0:
        f_bot.normal_flip()

    ext = bmesh.ops.extrude_face_region(bm, geom=[f_bot])
    verts_top = [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]
    for v in verts_top:
        v.co.z += thickness

    rim_edges = [
        e for e in bm.edges
        if len(e.link_faces) == 2 and abs(e.verts[0].co.z - thickness) < 1e-5 and abs(e.verts[1].co.z - thickness) < 1e-5
    ]
    if rim_edges:
        bmesh.ops.bevel(bm, geom=rim_edges, offset=0.00035, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    for f in bm.faces:
        f.smooth = True

    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def _build_zone2_euv_and_mirror(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    local_roots: dict[str, bpy.types.Object],
    font_data: Any,
) -> dict[str, Any]:
    out: dict[str, Any] = {}

    mat_cleanroom_white = _get_or_make_mat(
        mats,
        ("euv_cleanroom_white", "cleanroom_white"),
        "Chip_ASML_Cleanroom_White",
        base_srgb=(0.91, 0.93, 0.95),
        metallic=0.12,
        roughness=0.22,
        coat=0.65,
    )
    mat_asml_blue = _get_or_make_mat(
        mats,
        ("asml_blue", "anodized_blue"),
        "Chip_ASML_Accent_Blue",
        base_srgb=(0.08, 0.30, 0.68),
        metallic=0.65,
        roughness=0.24,
        coat=0.50,
    )
    mat_steel = _get_or_make_mat(
        mats,
        ("brushed_steel", "euv_steel", "steel_rail"),
        "Chip_EUV_Brushed_Steel",
        base_srgb=(0.68, 0.71, 0.75),
        metallic=0.95,
        roughness=0.22,
    )
    mat_dark_ch = _get_or_make_mat(
        mats,
        ("vacuum_titanium", "cooler_anodized", "anodized_gunmetal"),
        "Chip_EUV_Internal_Chamber",
        base_srgb=(0.11, 0.13, 0.16),
        metallic=0.90,
        roughness=0.28,
    )
    mat_copper = _get_or_make_mat(
        mats,
        ("copper_heatpipe", "copper_pipe"),
        "Chip_EUV_Cryo_Copper",
        base_srgb=(0.88, 0.50, 0.30),
        metallic=1.0,
        roughness=0.17,
    )
    mat_brass = _get_or_make_mat(
        mats,
        ("brass_weight", "champagne_gold", "gold_contacts"),
        "Chip_Turned_Brass_180T",
        base_srgb=(0.92, 0.73, 0.34),
        metallic=1.0,
        roughness=0.18,
    )
    mat_zeiss = _get_or_make_mat(
        mats,
        ("zeiss_mirror",),
        "Chip_Zeiss_Multilayer_Mirror",
        base_srgb=(0.76, 0.93, 0.99),
        metallic=1.0,
        roughness=0.012,
        coat=1.0,
    )
    mat_zeiss_relief = _get_or_make_mat(
        mats,
        ("zeiss_germany_relief",),
        "Chip_Zeiss_Germany_Relief",
        base_srgb=(0.45, 0.88, 0.98),
        metallic=0.96,
        roughness=0.025,
        coat=1.0,
        emission_srgb=(0.22, 0.72, 0.95),
        emission_strength=0.35,
    )
    mat_euv_violet = _get_or_make_mat(
        mats,
        ("euv_beam_violet", "euv_plasma"),
        "Chip_EUV_13_5nm_Violet_Glow",
        base_srgb=(0.62, 0.28, 1.0),
        metallic=0.0,
        roughness=0.15,
        emission_srgb=(0.64, 0.32, 1.0),
        emission_strength=5.2,
        transmission=0.65,
        alpha=0.55,
    )
    mat_led_green = _get_or_make_mat(
        mats,
        ("status_led_green", "cuda_green"),
        "Chip_Status_LED_Green",
        base_srgb=(0.18, 0.92, 0.42),
        emission_srgb=(0.18, 0.95, 0.42),
        emission_strength=2.8,
    )
    mat_silicon = _get_or_make_mat(mats, ("silicon_die",), "Chip_Hero_Silicon_Die")

    # 1. Miniature `1:87` ASML TWINSCAN EXE/NXE EUV Lithography Machine (`0.175m x 0.115m x 0.110m`)
    ex, ey, ez = C.EUV_MINI_CENTER
    euv_root = local_roots.get("euv") or _make_empty("Zone2_ASML_EUV_Root", col, (ex, ey, ez))
    out["euv_machine"] = euv_root

    # Heavy vibration-isolated metrology base plinth (`175mm x 115mm x 12mm`)
    _make_beveled_box("EUV_Base_Plinth", col, (0.175, 0.115, 0.012), mat_dark_ch, (0.0, 0.0, 0.0), bevel_w=0.0014, parent=euv_root, origin_bottom=True)
    # 6 leveling isolation feet
    for fx_foot in (-0.076, 0.0, 0.076):
        for fy_foot in (-0.048, 0.048):
            _make_beveled_cylinder(f"EUV_Foot_{fx_foot:+.2f}_{fy_foot:+.2f}", col, 0.0055, 0.004, mat_brass, 20, (fx_foot, fy_foot, 0.0), parent=euv_root, origin_bottom=True)

    # Left Source / CO2 Laser Drive Cabinet (`x = -0.060`, `48mm` wide)
    _make_beveled_box("EUV_SourceCabinet_L", col, (0.048, 0.108, 0.094), mat_cleanroom_white, (-0.061, 0.0, 0.012), bevel_w=0.0018, parent=euv_root, origin_bottom=True)
    _make_beveled_box("EUV_SourceLouver_L", col, (0.034, 0.003, 0.052), mat_steel, (-0.061, -0.0545, 0.026), bevel_w=0.0005, parent=euv_root, origin_bottom=True)
    # Status tower LEDs + ASML blue stripe along top cornice
    _make_beveled_box("EUV_TopCornice", col, (0.173, 0.112, 0.006), mat_asml_blue, (0.0, 0.0, 0.104), bevel_w=0.0010, parent=euv_root, origin_bottom=True)
    _make_beveled_cylinder("EUV_StatusTower", col, 0.0032, 0.014, mat_led_green, 18, (-0.074, -0.044, 0.110), parent=euv_root, origin_bottom=True)

    # Right Wafer Handler / Track Interface Module (`x = +0.066`, `38mm` wide)
    _make_beveled_box("EUV_WaferHandler_R", col, (0.038, 0.108, 0.092), mat_cleanroom_white, (0.066, 0.0, 0.012), bevel_w=0.0018, parent=euv_root, origin_bottom=True)
    # FOUP wafer carrier pod mounted on right load port
    _make_beveled_box("EUV_FOUP_Pod", col, (0.018, 0.036, 0.034), mat_steel, (0.088, -0.018, 0.034), bevel_w=0.0012, parent=euv_root, origin_bottom=True)

    # Center Cutaway Vacuum Exposure Bay (`x = -0.036..+0.046`, open front `-Y` revealed when door slides!)
    _make_beveled_box("EUV_Bay_BackWall", col, (0.084, 0.014, 0.092), mat_dark_ch, (0.005, 0.047, 0.012), bevel_w=0.0012, parent=euv_root, origin_bottom=True)
    _make_beveled_box("EUV_Bay_Ceiling", col, (0.084, 0.106, 0.008), mat_steel, (0.005, 0.0, 0.096), bevel_w=0.0010, parent=euv_root, origin_bottom=True)
    _make_beveled_box("EUV_Bay_Floor", col, (0.084, 0.104, 0.006), mat_steel, (0.005, 0.0, 0.012), bevel_w=0.0008, parent=euv_root, origin_bottom=True)

    # Internal EUV Vacuum Optics: Miniature Wafer Stage + 300mm Rainbow Wafer + 3 Curved Zeiss Mirrors + Glowing 13.5nm Beam!
    _make_beveled_box("EUV_Internal_WaferChuck", col, (0.034, 0.034, 0.009), mat_brass, (0.016, 0.002, 0.018), bevel_w=0.0008, parent=euv_root, origin_bottom=True)
    _make_beveled_cylinder("EUV_Internal_300mmWafer", col, 0.0135, 0.0012, mat_silicon, 36, (0.016, 0.002, 0.0272), parent=euv_root, origin_bottom=True)

    # Internal LPP plasma spark + multi-bounce 13.5nm violet EUV light path inside chamber
    _make_uv_sphere("EUV_Internal_PlasmaSpark", col, 0.0055, mat_euv_violet, 20, 14, (-0.020, 0.005, 0.046), parent=euv_root)
    for m_idx, (mx_i, my_i, mz_i, m_rot) in enumerate((
        (-0.022, 0.014, 0.068, (28.0, 18.0, 0.0)),
        ( 0.004, 0.010, 0.082, (-18.0, -14.0, 0.0)),
        ( 0.018, 0.006, 0.060, (16.0, 12.0, 0.0)),
    )):
        _make_beveled_cylinder(
            f"EUV_Internal_ZeissMirror_{m_idx}",
            col,
            radius=0.0095,
            depth=0.0024,
            mat=mat_zeiss,
            verts=28,
            loc=(mx_i, my_i, mz_i),
            rot_deg=m_rot,
            parent=euv_root,
        )
    # Luminous internal violet EUV zig-zag cone/beam connecting source -> mirrors -> wafer
    _make_curved_pipe(
        "EUV_Internal_13_5nm_Beam",
        col,
        pts=[
            (-0.020, 0.005, 0.046),
            (-0.021, 0.012, 0.067),
            ( 0.004, 0.009, 0.080),
            ( 0.017, 0.005, 0.059),
            ( 0.016, 0.002, 0.028),
        ],
        radius=0.0022,
        mat=mat_euv_violet,
        parent=euv_root,
    )

    # Gold/copper external cryo-pipes & vacuum manifolds routed cleanly across upper/side housing
    for p_idx, p_pts in enumerate((
        [(-0.072, -0.056, 0.032), (-0.072, -0.058, 0.088), (-0.038, -0.058, 0.088)],
        [(-0.050, -0.056, 0.028), (-0.050, -0.058, 0.076), (-0.038, -0.058, 0.076)],
        [( 0.054, -0.056, 0.030), ( 0.054, -0.058, 0.084), ( 0.078, -0.058, 0.084)],
    )):
        _make_curved_pipe(
            f"EUV_CryoPipe_{p_idx}",
            col,
            pts=p_pts,
            radius=0.0018,
            mat=mat_copper if p_idx != 1 else mat_brass,
            parent=euv_root,
        )

    # Front-facing (`-Y`) Sliding Housing Cutaway Panel (`slides +0.088 m` along `+X` via `C.euv_door_slide_x_at(f)`)
    euv_door = _make_empty("EUV_Sliding_Cutaway_Door", col, (0.005, -0.053, 0.014), parent=euv_root)
    _make_beveled_box(
        "EUV_Sliding_Door_Panel",
        col,
        dims=(0.084, 0.0065, 0.086),
        mat=mat_cleanroom_white,
        loc=(0.0, 0.0, 0.0),
        bevel_w=0.0012,
        parent=euv_door,
        origin_bottom=True,
    )
    _make_beveled_box(
        "EUV_Sliding_Door_Handle",
        col,
        dims=(0.0045, 0.0045, 0.032),
        mat=mat_steel,
        loc=(-0.032, -0.0042, 0.028),
        bevel_w=0.0008,
        parent=euv_door,
        origin_bottom=True,
    )
    _make_beveled_box(
        "EUV_Sliding_Door_AccentStripe",
        col,
        dims=(0.078, 0.0015, 0.005),
        mat=mat_asml_blue,
        loc=(0.0, -0.0038, 0.068),
        bevel_w=0.0004,
        parent=euv_door,
        origin_bottom=True,
    )
    _make_embossed_text(
        "EUV_Door_Embossed_Badge",
        col,
        body="ASML EUV",
        size=0.0095,
        extrude=0.0008,
        mat=mat_asml_blue,
        loc=(0.0, -0.0042, 0.052),
        rot_deg=(90.0, 0.0, 0.0),
        parent=euv_door,
        font_data=font_data,
    )

    # Animate EUV drop (`f=304..328`) + sliding cutaway door (`f=475..545`), visible `f=301..1760`
    for fr in sorted(set([301, 304, 332, 474, 546, 1760] + list(range(301, 336)) + list(range(474, 550, 2)))):
        dz_drop = C.spring_drop_z_offset(fr, 304.0, 24.0, 0.22)
        euv_root.location = (ex, ey, ez + dz_drop)
        euv_root.keyframe_insert("location", frame=fr)

        dx_slide = C.euv_door_slide_x_at(fr)
        euv_door.location = (0.005 + dx_slide, -0.053 - (0.006 if dx_slide > 0.002 else 0.0), 0.014)
        euv_door.keyframe_insert("location", frame=fr)

    _set_hierarchy_vis_windows(euv_root, [(301, 1760)])

    # 2. `1:87` Neoplan Double-Decker Scale Bus (`C.ASSET_IDS["bus_blendkit"]`) at `C.BUS_MINI_CENTER`
    bus_x, bus_y, bus_z = C.BUS_MINI_CENTER
    bus_root = _make_empty("Zone2_ScaleBus_Root", col, (bus_x, bus_y, bus_z))
    out["scale_bus"] = bus_root

    try:
        bus_loaded = cc0.load_blendkit_model(
            C.ASSET_IDS["bus_blendkit"],
            root_name="Zone2_Blendkit_Neoplan_Bus",
            collection=col,
            target_max_dim_m=0.135,
            ground_z0=True,
        )
        _normalize_hierarchy_to_box(
            bus_loaded,
            target_dims=(0.135, 0.032, 0.046),
            center_xy=(bus_x, bus_y),
            bottom_z=bus_z,
            uniform_fit=True,
            align_longest_to_x=True,
        )
        bus_loaded.parent = bus_root
        bus_loaded.matrix_parent_inverse = bus_root.matrix_world.inverted()
        # Slight 3/4 parking angle (`16 deg` yaw) so front windshield & side double-decker windows read clearly!
        bus_root.rotation_euler = (0.0, 0.0, math.radians(16.0))
    except Exception as exc:  # noqa: BLE001
        print(f"[HeroDiorama] Blendkit Scale Bus fallback activated: {exc}", flush=True)
        mat_bus_yellow = _get_or_make_mat(mats, ("bus_body",), "Chip_Bus_Coach_Yellow", base_srgb=(0.92, 0.68, 0.12), metallic=0.35, roughness=0.22, coat=0.85)
        mat_bus_glass = _get_or_make_mat(mats, ("bus_glass",), "Chip_Bus_Glass", base_srgb=(0.08, 0.12, 0.16), metallic=0.1, roughness=0.06, coat=1.0)
        _make_beveled_box("Bus_Fallback_Body", col, (0.135, 0.030, 0.042), mat_bus_yellow, (0.0, 0.0, 0.005), bevel_w=0.0025, parent=bus_root, origin_bottom=True)
        _make_beveled_box("Bus_Fallback_UpperGlass", col, (0.126, 0.031, 0.012), mat_bus_glass, (0.0, 0.0, 0.031), bevel_w=0.0008, parent=bus_root, origin_bottom=True)
        _make_beveled_box("Bus_Fallback_LowerGlass", col, (0.122, 0.031, 0.011), mat_bus_glass, (0.0, 0.0, 0.014), bevel_w=0.0008, parent=bus_root, origin_bottom=True)
        for wx in (-0.042, 0.032, 0.046):
            for wy in (-0.014, 0.014):
                _make_beveled_cylinder(f"Bus_Wheel_{wx:+.2f}_{wy:+.2f}", col, 0.0062, 0.004, mat_dark_ch, 20, (wx, wy, 0.0062), rot_deg=(90.0, 0.0, 0.0), parent=bus_root)
        bus_root.rotation_euler = (0.0, 0.0, math.radians(16.0))

    for fr in sorted(set([334, 336, 366, 1760] + list(range(335, 366)))):
        bz_drop = C.spring_drop_z_offset(fr, 336.0, 22.0, 0.19)
        bus_root.location = (bus_x, bus_y, bus_z + bz_drop)
        bus_root.keyframe_insert("location", frame=fr)
    _set_hierarchy_vis_windows(bus_root, [(335, 1760)])

    # 3. Heavy Turned-Brass `180t` Calibration Weight (`r=0.026 m, h=0.044 m`) at `C.WEIGHT_180T_CENTER`
    wx, wy, wz = C.WEIGHT_180T_CENTER
    weight_root = _make_empty("Zone2_BrassWeight_180t_Root", col, (wx, wy, wz))
    out["weight_180t"] = weight_root

    _make_beveled_cylinder(
        "Weight180t_MainBody",
        col,
        radius=0.026,
        depth=0.033,
        mat=mat_brass,
        verts=48,
        loc=(0.0, 0.0, 0.0),
        bevel_w=0.0018,
        parent=weight_root,
        origin_bottom=True,
    )
    _make_beveled_cylinder(
        "Weight180t_Neck",
        col,
        radius=0.0095,
        depth=0.0055,
        mat=mat_brass,
        verts=32,
        loc=(0.0, 0.0, 0.033),
        bevel_w=0.0006,
        parent=weight_root,
        origin_bottom=True,
    )
    _make_beveled_cylinder(
        "Weight180t_KnurledKnob",
        col,
        radius=0.0155,
        depth=0.0065,
        mat=mat_brass,
        verts=36,
        loc=(0.0, 0.0, 0.038),
        bevel_w=0.0012,
        parent=weight_root,
        origin_bottom=True,
    )
    # Recessed dark brass nameplate band on front `-Y` face + crisp embossed `"180t"` brass lettering
    _make_beveled_box(
        "Weight180t_FrontPlate",
        col,
        dims=(0.031, 0.003, 0.014),
        mat=mat_dark_ch,
        loc=(0.0, -0.0248, 0.0165),
        bevel_w=0.0006,
        parent=weight_root,
    )
    _make_embossed_text(
        "Weight180t_EmbossedText",
        col,
        body="180t",
        size=0.0096,
        extrude=0.0009,
        mat=mat_brass,
        loc=(0.0, -0.0266, 0.0165),
        rot_deg=(90.0, 0.0, 0.0),
        parent=weight_root,
        font_data=font_data,
    )

    for fr in sorted(set([346, 348, 376, 1760] + list(range(347, 376)))):
        wz_drop = C.spring_drop_z_offset(fr, 348.0, 22.0, 0.20)
        weight_root.location = (wx, wy, wz + wz_drop)
        weight_root.keyframe_insert("location", frame=fr)
    _set_hierarchy_vis_windows(weight_root, [(347, 1760)])

    # 4. Beat 4 (`f=1051..1760`) Tabletop Germany-Map Multilayer Zeiss Mirror (`C.GERMANY_MIRROR_CENTER`)
    # `0.130 m` diameter circular `zeiss_mirror` optical disc tilted `12°` toward front `-Y` camera!
    gmx, gmy, gmz = C.GERMANY_MIRROR_CENTER
    gm_root = _make_empty("Zone2_GermanyMirror_Root", col, (gmx, gmy, gmz + 0.012))
    gm_root.rotation_euler = (math.radians(-12.0), 0.0, 0.0)  # Tilts top normal `+Z` by `12 deg` toward `-Y` camera!
    out["germany_mirror"] = gm_root

    # Precision machined dark-anodized optical cradle ring supporting the tilted Zeiss mirror
    _make_beveled_cylinder(
        "GermanyMirror_OpticalMountBase",
        col,
        radius=0.068,
        depth=0.008,
        mat=mat_dark_ch,
        verts=64,
        loc=(0.0, 0.0, -0.008),
        bevel_w=0.0012,
        parent=gm_root,
        origin_bottom=True,
    )
    # `0.130 m` diameter (`r = 0.065 m`) ultra-flat circular `zeiss_mirror` substrate disc
    _make_beveled_cylinder(
        "GermanyMirror_ZeissDisc",
        col,
        radius=0.065,
        depth=0.0065,
        mat=mat_zeiss,
        verts=72,
        loc=(0.0, 0.0, 0.0),
        bevel_w=0.0006,
        parent=gm_root,
        origin_bottom=True,
    )

    # Raised polished 24-vertex silhouette border of Germany (`2.5 mm` extrusion on top of disc!)
    gm_mesh = _build_germany_relief_mesh(
        "GermanyMirror_MapRelief_Mesh",
        radius_scale=0.052,
        thickness=0.0025,
        mat=mat_zeiss_relief,
    )
    gm_relief_obj = bpy.data.objects.new("GermanyMirror_MapRelief", gm_mesh)
    gm_relief_obj.parent = gm_root
    gm_relief_obj.location = (0.0, 0.0, 0.0065)
    col.objects.link(gm_relief_obj)

    # Tiny microscopic reference speck (`r = 0.0009 m`) near central Germany + Brass Micrometer Bridge (`< 0.1 mm`)
    _make_uv_sphere(
        "GermanyMirror_MicroSpeck",
        col,
        radius=0.00095,
        mat=mat_brass,
        u_segs=16,
        v_segs=12,
        loc=(0.004, -0.006, 0.0094),
        parent=gm_root,
    )
    gauge_bridge = _make_empty("GermanyMirror_MicroGauge_Bridge", col, (0.004, -0.006, 0.0090), parent=gm_root)
    # Two brass bridge feet straddling the speck + crossbeam + vertical micrometer feeler pin + engraved `"0.1 mm"` dial plate
    _make_beveled_box("MicroGauge_LegL", col, (0.004, 0.006, 0.013), mat_brass, (-0.020, 0.0, 0.0), bevel_w=0.0004, parent=gauge_bridge, origin_bottom=True)
    _make_beveled_box("MicroGauge_LegR", col, (0.004, 0.006, 0.013), mat_brass, ( 0.020, 0.0, 0.0), bevel_w=0.0004, parent=gauge_bridge, origin_bottom=True)
    _make_beveled_box("MicroGauge_CrossBeam", col, (0.046, 0.0065, 0.0045), mat_brass, (0.0, 0.0, 0.013), bevel_w=0.0005, parent=gauge_bridge, origin_bottom=True)
    _make_beveled_cylinder("MicroGauge_FeelerPin", col, 0.0008, 0.014, mat_steel, 16, (0.0, 0.0, 0.0012), parent=gauge_bridge, origin_bottom=True)
    _make_beveled_cylinder("MicroGauge_Thimble", col, 0.0032, 0.008, mat_brass, 24, (0.0, 0.0, 0.0175), parent=gauge_bridge, origin_bottom=True)
    # Diegetic brass scale housing attached directly to micrometer crossbeam showing `"0.1 mm"`
    gauge_plate = _make_beveled_box(
        "MicroGauge_ReadoutPlate",
        col,
        dims=(0.032, 0.0035, 0.0095),
        mat=mat_dark_ch,
        loc=(0.0, -0.0038, 0.0185),
        rot_deg=(-18.0, 0.0, 0.0),
        bevel_w=0.0005,
        parent=gauge_bridge,
    )
    _make_embossed_text(
        "MicroGauge_Embossed_0_1mm",
        col,
        body="0.1 mm",
        size=0.0062,
        extrude=0.0005,
        mat=mat_brass,
        loc=(0.0, -0.0020, 0.0),
        rot_deg=(90.0, 0.0, 0.0),
        parent=gauge_plate,
        font_data=font_data,
    )

    # Subtle `13.5 nm` violet EUV test beam striking the mirror & reflecting cleanly upward (`Beat 4` only!)
    gm_beam = _make_curved_pipe(
        "GermanyMirror_13_5nm_Beam",
        col,
        pts=[(-0.048, -0.012, 0.072), (-0.008, -0.012, 0.0095), (0.036, -0.022, 0.078)],
        radius=0.0018,
        mat=mat_euv_violet,
        parent=gm_root,
    )
    _set_vis_windows(gm_beam, [(1051, 1350)])

    for fr in sorted(set([1051, 1054, 1082, 1760] + list(range(1051, 1082)))):
        gz_drop = C.spring_drop_z_offset(fr, 1054.0, 22.0, 0.16)
        gm_root.location = (gmx, gmy, gmz + 0.012 + gz_drop)
        gm_root.keyframe_insert("location", frame=fr)
    _set_hierarchy_vis_windows(gm_root, [(1051, 1760)])
    # Re-apply tighter Beat-4-only window on the diagnostic violet reflection ray so wide shot stays super clean
    _set_vis_windows(gm_beam, [(1051, 1350)])

    return out


# ═════════════════════════════════════════════════════════════════════════════
# STAGE 2 (`X = 40.0 m`, `C.DROPLET_IMPACT_WORLD`) — Beat 3 (`f=631..1050`)
# Hero Vacuum Laser-Produced Plasma (LPP) Assembly
# ═════════════════════════════════════════════════════════════════════════════

def _build_stage2_vacuum_plasma(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    local_roots: dict[str, bpy.types.Object],
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    ix, iy, iz = C.DROPLET_IMPACT_WORLD  # (40.000, 0.000, 1.200)

    mat_tin = _get_or_make_mat(
        mats,
        ("molten_tin",),
        "Chip_Molten_Tin_LiquidMirror",
        base_srgb=(0.93, 0.95, 0.97),
        metallic=1.0,
        roughness=0.018,
        coat=0.40,
    )
    mat_laser_red = _get_or_make_mat(
        mats,
        ("laser_beam_red",),
        "Chip_CO2_Laser_Pulse_Red",
        base_srgb=(1.0, 0.14, 0.08),
        emission_srgb=(1.0, 0.16, 0.08),
        emission_strength=14.0,
        transmission=0.55,
        alpha=0.80,
    )
    mat_plasma = _get_or_make_mat(
        mats,
        ("euv_plasma",),
        "Chip_220000C_EUV_Plasma_Star",
        base_srgb=(0.82, 0.90, 1.0),
        emission_srgb=(0.58, 0.78, 1.0),
        emission_strength=24.0,
    )
    mat_plasma_halo = _get_or_make_mat(
        mats,
        ("euv_plasma_halo", "euv_beam_violet"),
        "Chip_EUV_Plasma_Violet_Halo",
        base_srgb=(0.56, 0.28, 1.0),
        emission_srgb=(0.56, 0.28, 1.0),
        emission_strength=7.5,
        transmission=0.80,
        alpha=0.28,
    )
    mat_euv_cone = _get_or_make_mat(
        mats,
        ("euv_beam_violet",),
        "Chip_EUV_13_5nm_CollectorCone",
        base_srgb=(0.58, 0.30, 1.0),
        emission_srgb=(0.58, 0.32, 1.0),
        emission_strength=4.2,
        transmission=0.82,
        alpha=0.22,
    )
    mat_zeiss = _get_or_make_mat(
        mats,
        ("zeiss_mirror",),
        "Chip_Zeiss_Multilayer_Mirror",
        base_srgb=(0.76, 0.93, 0.99),
        metallic=1.0,
        roughness=0.012,
        coat=1.0,
    )
    mat_ti = _get_or_make_mat(
        mats,
        ("vacuum_titanium", "brushed_steel"),
        "Chip_Vacuum_Titanium_Nozzle",
        base_srgb=(0.38, 0.41, 0.46),
        metallic=0.95,
        roughness=0.22,
    )
    mat_copper = _get_or_make_mat(mats, ("copper_heatpipe", "copper_pipe"), "Chip_Stage2_Copper")

    s2_root = local_roots.get("stage2") or _make_empty("Root_Stage2_LPP", col, (ix, iy, iz))
    out["stage2_root"] = s2_root

    # 1. Upper Molten-Tin Capillary Generator Nozzle at `(40.0, 0.0, 1.295)`
    nozzle_root = _make_empty("Stage2_TinNozzle_Assembly", col, (ix, iy, 1.295))
    _make_beveled_cylinder("Stage2_Nozzle_UpperBody", col, 0.016, 0.042, mat_ti, 36, (0.0, 0.0, 0.018), bevel_w=0.0012, parent=nozzle_root, origin_bottom=True)
    _make_beveled_cylinder("Stage2_Nozzle_PiezoRing", col, 0.0185, 0.010, mat_copper, 36, (0.0, 0.0, 0.024), bevel_w=0.0008, parent=nozzle_root, origin_bottom=True)
    _make_beveled_cylinder("Stage2_Nozzle_TipCone", col, 0.0038, 0.018, mat_ti, 32, (0.0, 0.0, 0.0), bevel_w=0.0004, parent=nozzle_root, origin_bottom=True, r_top_scale=3.4)
    out["tin_nozzle"] = nozzle_root

    # Vertical stream of 14 gleaming `molten_tin` micro-droplets (`r = 0.0022 m`) marching smoothly down `-Z`
    stream_root = _make_empty("Stage2_TinMicroStream_Root", col, (ix, iy, 1.292))
    pitch_z = 0.0125
    for di in range(14):
        dz_off = -di * pitch_z
        # Skip the central impact pocket around Z = 1.200 (`dz_off` near `-0.092`) so Hero Droplet commands focus!
        if -0.106 <= dz_off <= -0.076:
            continue
        _make_uv_sphere(
            f"Stage2_TinMicroDrop_{di:02d}",
            col,
            radius=0.0022,
            mat=mat_tin,
            u_segs=20,
            v_segs=14,
            loc=(0.0, 0.0, dz_off),
            parent=stream_root,
        )
    for fr in range(631, 1051, 2):
        # Continuous high-speed 50 kHz stroboscopic downward march
        phase = ((fr - 631) % 6) / 6.0
        stream_root.location = (ix, iy, 1.292 - phase * pitch_z)
        stream_root.keyframe_insert("location", frame=fr)

    # 2. HERO Center Molten Tin Droplet (`r = 0.014 m` macro scale at `(40.0, 0.0, 1.200)`):
    #    - `f=631..742`: falls smoothly from nozzle crosshairs into `(40.0, 0.0, 1.200)` as a liquid-mercury sphere
    #    - `f=742..762`: Laser Pulse 1 flattens sphere (`scale_x=0.22, scale_y=1.85, scale_z=1.85`) into tilted silver pancake!
    #    - `f=878`: vaporized by Laser Pulse 2 (hidden cleanly at `f >= 878` as EUV Plasma Star erupts!)
    hero_drop = _make_uv_sphere(
        "Stage2_Hero_TinDroplet",
        col,
        radius=0.014,
        mat=mat_tin,
        u_segs=48,
        v_segs=32,
        loc=(ix, iy, iz + 0.065),
    )
    out["hero_tin_droplet"] = hero_drop

    for fr in sorted(set([631, 742, 762, 877] + list(range(631, 878, 2)))):
        u_fall = C._smoothstep(631.0, 736.0, float(fr))
        z_cur = C._lerp(iz + 0.068, iz, u_fall)
        pf = C.tin_droplet_pancake_factor_at(fr)
        sx = C._lerp(1.0, 0.22, pf)
        sy = C._lerp(1.0, 1.85, pf)
        sz = C._lerp(1.0, 1.85, pf)
        # Slight camera-readable tilt (`-18 deg` yaw, `10 deg` pitch) so the mirror-flat silver pancake catches specular highlights!
        hero_drop.location = (ix + 0.0025 * pf, iy, z_cur)
        hero_drop.scale = (sx, sy, sz)
        hero_drop.rotation_euler = (math.radians(8.0 * pf), math.radians(10.0 * pf), math.radians(-22.0 * pf))
        hero_drop.keyframe_insert("location", frame=fr)
        hero_drop.keyframe_insert("scale", frame=fr)
        hero_drop.keyframe_insert("rotation_euler", frame=fr)

    _set_vis_windows(hero_drop, [(631, 877)])

    # 3. Dual CO2 Laser Pulses from `X = 39.80 -> 40.00`:
    #    - Laser Pulse 1 (`f=744..758`): crimson pre-pulse flattening the tin droplet
    #    - Laser Pulse 2 (`f=874..892`): high-power main CO2 pulse igniting `220,000°C` plasma
    laser_p1 = _make_beveled_cylinder(
        "Stage2_LaserPulse1_Beam",
        col,
        radius=0.0032,
        depth=0.22,
        mat=mat_laser_red,
        verts=24,
        loc=(ix - 0.11, iy, iz),
        rot_deg=(0.0, 90.0, 0.0),
        bevel_w=0.0,
        cap_ends=False,
    )
    laser_p1.visible_shadow = False
    _set_vis_windows(laser_p1, [(744, 758)])
    out["laser_pulse_1"] = laser_p1

    laser_p2 = _make_beveled_cylinder(
        "Stage2_LaserPulse2_MainBeam",
        col,
        radius=0.0062,
        depth=0.24,
        mat=mat_laser_red,
        verts=28,
        loc=(ix - 0.12, iy, iz),
        rot_deg=(0.0, 90.0, 0.0),
        bevel_w=0.0,
        cap_ends=False,
    )
    laser_p2.visible_shadow = False
    _set_vis_windows(laser_p2, [(874, 892)])
    out["laser_pulse_2"] = laser_p2

    # 4. HERO `220,000°C` `13.5 nm` EUV Plasma Star (`r = 0.042 m` displaced core + outer violet halo + 18 plasma micro-filaments)
    plasma_root = local_roots.get("plasma") or _make_empty("Stage2_EUV_PlasmaStar_Root", col, (ix, iy, iz))
    out["euv_plasma_star"] = plasma_root

    plasma_core = _make_uv_sphere(
        "Stage2_Plasma_DisplacedCore",
        col,
        radius=0.042,
        mat=mat_plasma,
        u_segs=48,
        v_segs=32,
        loc=(0.0, 0.0, 0.0),
        parent=plasma_root,
        displace_amp=0.0042,
        seed=42,
    )
    plasma_core.visible_shadow = False

    plasma_halo = _make_uv_sphere(
        "Stage2_Plasma_OuterHalo",
        col,
        radius=0.066,
        mat=mat_plasma_halo,
        u_segs=36,
        v_segs=24,
        loc=(0.0, 0.0, 0.0),
        parent=plasma_root,
        displace_amp=0.0025,
        seed=99,
    )
    plasma_halo.visible_shadow = False

    # 18 glowing 3D solar/plasma micro-filaments radiating from the `220,000°C` core
    rng_fil = random.Random(2026)
    golden_angle = math.pi * (3.0 - math.sqrt(5.0))
    for fi_idx in range(18):
        z_u = 1.0 - (2.0 * (fi_idx + 0.5) / 18.0)
        r_xy = math.sqrt(max(0.0, 1.0 - z_u * z_u))
        theta = fi_idx * golden_angle
        dir_v = Vector((r_xy * math.cos(theta), r_xy * math.sin(theta), z_u)).normalized()
        ortho = Vector((-dir_v.y, dir_v.x, 0.25)).normalized()
        pts_fil = [
            tuple(dir_v * 0.018),
            tuple(dir_v * 0.036 + ortho * rng_fil.uniform(-0.008, 0.008)),
            tuple(dir_v * 0.056 + ortho * rng_fil.uniform(-0.012, 0.012)),
            tuple(dir_v * rng_fil.uniform(0.068, 0.082)),
        ]
        fil_obj = _make_curved_pipe(
            f"Stage2_Plasma_Filament_{fi_idx:02d}",
            col,
            pts=pts_fil,
            radius=0.0011,
            mat=mat_plasma if fi_idx % 2 == 0 else mat_plasma_halo,
            parent=plasma_root,
        )
        fil_obj.visible_shadow = False

    # Luminous violet `13.5 nm` EUV light cone connecting Plasma Star `(40.0, 0.0, 1.200)` -> Collector Mirror `(40.045, 0.065, 1.215)`
    collector_pos = Vector((40.045, 0.065, 1.215))
    cone_vec = collector_pos - Vector((ix, iy, iz))
    cone_len = cone_vec.length
    euv_cone = _make_beveled_cylinder(
        "Stage2_EUV_13_5nm_LightCone",
        col,
        radius=0.095,
        depth=cone_len,
        mat=mat_euv_cone,
        verts=40,
        loc=tuple(0.5 * (Vector((ix, iy, iz)) + collector_pos)),
        bevel_w=0.0,
        cap_ends=False,
        r_top_scale=0.18,
    )
    # Orient cone so narrow tip (`radius2`) sits at plasma `(ix, iy, iz)` and wide base (`radius1 = 0.095m`) fills Zeiss dish!
    euv_cone.rotation_euler = (-cone_vec).normalized().to_track_quat("Z", "Y").to_euler("XYZ")
    euv_cone.visible_shadow = False
    out["euv_light_cone"] = euv_cone

    for fr in sorted(set([873, 874, 886, 1050] + list(range(874, 1051, 2)))):
        p_str = max(0.02, C.plasma_explosion_strength_at(fr))
        shimmer = 1.0 + 0.045 * math.sin((fr - 874) * 0.55)
        sc = p_str * shimmer
        plasma_root.scale = (sc, sc, sc)
        plasma_root.rotation_euler = (0.0, math.radians((fr - 874) * 0.6), math.radians((fr - 874) * 1.1))
        plasma_root.keyframe_insert("scale", frame=fr)
        plasma_root.keyframe_insert("rotation_euler", frame=fr)

    _set_hierarchy_vis_windows(plasma_root, [(874, 1050)])
    _set_vis_windows(euv_cone, [(876, 1050)])

    # 5. Curved Carl Zeiss Multilayer Collector Mirror (`dish radius = 0.115 m`) at `(40.045, 0.065, 1.215)` facing camera-front-left!
    bm_dish = bmesh.new()
    n_rings = 14
    n_seg = 56
    dish_r = 0.115
    focal_sag = 0.028  # Concave parabolic optical curvature
    ring_verts: list[list[bmesh.types.BMVert]] = []
    # Inner grazing/laser aperture hole (`r_inner = 0.016 m`, authentic ASML CO2 laser feed-through!)
    r_inner = 0.016
    for ri in range(n_rings + 1):
        u_r = ri / float(n_rings)
        rr = C._lerp(r_inner, dish_r, u_r)
        zz = focal_sag * (u_r * u_r)
        row: list[bmesh.types.BMVert] = []
        for si in range(n_seg):
            ang = si * (2.0 * math.pi / n_seg)
            row.append(bm_dish.verts.new((rr * math.cos(ang), rr * math.sin(ang), zz)))
        ring_verts.append(row)
    for ri in range(n_rings):
        for si in range(n_seg):
            sn = (si + 1) % n_seg
            bm_dish.faces.new((ring_verts[ri][si], ring_verts[ri][sn], ring_verts[ri + 1][sn], ring_verts[ri + 1][si]))
    bmesh.ops.solidify(bm_dish, geom=bm_dish.faces[:], thickness=0.0085)
    for f in bm_dish.faces:
        f.smooth = True

    m_dish = bpy.data.meshes.new("Stage2_Zeiss_CollectorDish_Mesh")
    m_dish.materials.append(mat_zeiss)
    bm_dish.to_mesh(m_dish)
    bm_dish.free()

    collector_obj = bpy.data.objects.new("Stage2_Zeiss_CollectorMirror", m_dish)
    collector_obj.location = tuple(collector_pos)
    # Aim concave `+Z` optical axis straight toward front-left between plasma `(40.0, 0.0, 1.20)` and camera `(39.92, -0.38, 1.25)`
    aim_dir = (Vector((39.975, -0.095, 1.205)) - collector_pos).normalized()
    collector_obj.rotation_euler = aim_dir.to_track_quat("Z", "Y").to_euler("XYZ")
    col.objects.link(collector_obj)

    # Brushed titanium backing ring around collector dish
    _make_beveled_cylinder(
        "Stage2_Zeiss_CollectorFrameRing",
        col,
        radius=0.121,
        depth=0.012,
        mat=mat_ti,
        verts=56,
        loc=(0.0, 0.0, -0.006),
        bevel_w=0.0015,
        parent=collector_obj,
    )
    out["zeiss_collector_stage2"] = collector_obj

    # Keep Stage 2 props visible strictly during Beat 3 (`f=631..1050`)
    _set_hierarchy_vis_windows(nozzle_root, [(631, 1050)])
    _set_hierarchy_vis_windows(stream_root, [(631, 1050)])
    _set_hierarchy_vis_windows(collector_obj, [(631, 1050)])

    return out


# ═════════════════════════════════════════════════════════════════════════════
# ZONE 3 (`X = +0.34 m`) — Beat 5 (`f=1351..1760`) Quartz Sand Mound +
# Anodized NVIDIA-Green `SINCE 2006` CUDA Steel Railway + 6 AI Cargo Blocks
# ═════════════════════════════════════════════════════════════════════════════

def _build_zone3_cuda_railway(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    local_roots: dict[str, bpy.types.Object],
    font_data: Any,
) -> dict[str, Any]:
    out: dict[str, Any] = {}

    mat_sand = _get_or_make_mat(
        mats,
        ("quartz_sand",),
        "Chip_Sparkling_Quartz_Sand",
        base_srgb=(0.86, 0.79, 0.65),
        metallic=0.04,
        roughness=0.58,
        coat=0.25,
    )
    mat_die_dead = _get_or_make_mat(
        mats,
        ("silicon_die_unpowered", "silicon_die"),
        "Chip_Unpowered_Silicon_Wafer",
        base_srgb=(0.26, 0.29, 0.34),
        metallic=0.88,
        roughness=0.14,
    )
    mat_cuda_green = _get_or_make_mat(
        mats,
        ("cuda_green", "nvidia_green"),
        "Chip_Anodized_NVIDIA_Green",
        base_srgb=(0.46, 0.72, 0.04),
        metallic=0.82,
        roughness=0.22,
        coat=0.45,
    )
    mat_steel_rail = _get_or_make_mat(
        mats,
        ("anodized_silver", "steel_rail", "brushed_steel"),
        "Chip_CUDA_Steel_Rail",
        base_srgb=(0.74, 0.77, 0.80),
        metallic=0.96,
        roughness=0.18,
    )
    mat_sleeper = _get_or_make_mat(
        mats,
        ("vram_package", "rail_sleeper", "vram_epoxy"),
        "Chip_CUDA_Dark_Sleeper",
        base_srgb=(0.14, 0.12, 0.10),
        metallic=0.05,
        roughness=0.62,
    )
    mat_plate_dark = _get_or_make_mat(
        mats,
        ("label_ink_dark", "anodized_gunmetal", "vacuum_titanium"),
        "Chip_Nameplate_Dark",
        base_srgb=(0.09, 0.11, 0.13),
        metallic=0.85,
        roughness=0.28,
    )
    mat_letter_bright = _get_or_make_mat(
        mats,
        ("label_metal_bright", "embossed_silver", "anodized_silver"),
        "Chip_Embossed_Silver_Lettering",
        base_srgb=(0.95, 0.96, 0.98),
        metallic=0.85,
        roughness=0.18,
    )

    # 1. Sparkling Quartz Sand Mound (`r = 0.048 m, h = 0.024 m`) at `C.SAND_PILE_CENTER` (`f=1355..1760`)
    sx, sy, sz = C.SAND_PILE_CENTER
    sand_root = _make_empty("Zone3_QuartzSand_Root", col, (sx, sy, sz))
    out["quartz_sand"] = sand_root

    bm_sand = bmesh.new()
    rng_s = random.Random(1355)
    n_sr = 12
    n_ss = 40
    s_rings: list[list[bmesh.types.BMVert]] = []
    tip_v = bm_sand.verts.new((0.0, 0.0, 0.024))
    for ri in range(1, n_sr + 1):
        u = ri / float(n_sr)
        rr = 0.048 * u * (1.0 + 0.06 * math.sin(u * 9.0))
        # Natural angle-of-repose bell-cone profile grounded cleanly at Z=0
        zz = 0.024 * ((1.0 - u) ** 1.35) + (0.0008 * rng_s.uniform(-1.0, 1.0) if ri < n_sr else 0.0)
        zz = max(0.0, zz)
        row: list[bmesh.types.BMVert] = []
        for si in range(n_ss):
            ang = si * (2.0 * math.pi / n_ss)
            wob = 1.0 + (0.055 * math.sin(ang * 5.0 + u * 4.0) if ri < n_sr else 0.03 * math.cos(ang * 3.0))
            row.append(bm_sand.verts.new((rr * wob * math.cos(ang), rr * wob * math.sin(ang), 0.0 if ri == n_sr else zz)))
        s_rings.append(row)
    for si in range(n_ss):
        sn = (si + 1) % n_ss
        bm_sand.faces.new((tip_v, s_rings[0][sn], s_rings[0][si]))
    for ri in range(n_sr - 1):
        for si in range(n_ss):
            sn = (si + 1) % n_ss
            bm_sand.faces.new((s_rings[ri][si], s_rings[ri][sn], s_rings[ri + 1][sn], s_rings[ri + 1][si]))
    bm_sand.faces.new(list(reversed(s_rings[-1])))
    for f in bm_sand.faces:
        f.smooth = True
    m_sand = bpy.data.meshes.new("Zone3_QuartzSand_Mesh")
    m_sand.materials.append(mat_sand)
    bm_sand.to_mesh(m_sand)
    bm_sand.free()

    sand_mound = bpy.data.objects.new("Zone3_QuartzSand_Mound", m_sand)
    sand_mound.parent = sand_root
    col.objects.link(sand_mound)

    # 22 sparkling faceted crystalline quartz grains scattered around the mound apron
    for gi in range(22):
        g_ang = gi * 2.39996
        g_rad = 0.022 + 0.032 * ((gi % 7) / 6.0)
        gx_i = g_rad * math.cos(g_ang)
        gy_i = g_rad * math.sin(g_ang)
        gz_i = max(0.0012, 0.018 * max(0.0, 1.0 - g_rad / 0.048))
        _make_uv_sphere(
            f"QuartzGrain_{gi:02d}",
            col,
            radius=0.0016 + 0.0008 * (gi % 3),
            mat=mat_sand,
            u_segs=8,
            v_segs=6,
            loc=(gx_i, gy_i, gz_i),
            parent=sand_root,
        )

    # Bare unpowered silicon die resting half-buried on the quartz sand slope ("expensive sand"!)
    _make_beveled_box(
        "Zone3_Buried_Silicon_Die",
        col,
        dims=(0.026, 0.026, 0.0018),
        mat=mat_die_dead,
        loc=(-0.012, -0.016, 0.0135),
        rot_deg=(-24.0, 14.0, -18.0),
        bevel_w=0.00025,
        parent=sand_root,
    )

    for fr in sorted(set([1355, 1378, 1760] + list(range(1355, 1379)))):
        sz_drop = C.spring_drop_z_offset(fr, 1355.0, 20.0, 0.14)
        sc_pop = C._lerp(0.65, 1.0, C._smoothstep(1355.0, 1368.0, float(fr)))
        sand_root.location = (sx, sy, sz + sz_drop)
        sand_root.scale = (sc_pop, sc_pop, sc_pop)
        sand_root.keyframe_insert("location", frame=fr)
        sand_root.keyframe_insert("scale", frame=fr)
    _set_hierarchy_vis_windows(sand_root, [(1355, 1760)])

    # 2. Anodized NVIDIA-Green `SINCE 2006` CUDA Steel Railway Track Gauge (`0.24 m x 0.13 m x 0.014 m`)
    rx, ry, rz = C.CUDA_RAIL_CENTER
    rail_root = local_roots.get("cuda_rail") or _make_empty("Zone3_CUDA_Railway_Root", col, (rx, ry, rz))
    out["cuda_railway"] = rail_root

    # Beveled anodized NVIDIA-green base sled (`0.24 m x 0.13 m x 0.014 m`)
    _make_beveled_box(
        "CUDA_Green_BaseSled",
        col,
        dims=(0.240, 0.130, 0.014),
        mat=mat_cuda_green,
        loc=(0.0, 0.0, 0.0),
        bevel_w=0.0020,
        bevel_segs=3,
        parent=rail_root,
        origin_bottom=True,
    )
    # Physical front metal nameplate (`-Y` edge) with crisp embossed `"SINCE 2006"` lettering
    sled_plate = _make_beveled_box(
        "CUDA_Front_Nameplate",
        col,
        dims=(0.118, 0.0035, 0.0105),
        mat=mat_plate_dark,
        loc=(0.0, -0.0652, 0.0070),
        bevel_w=0.0006,
        parent=rail_root,
    )
    _make_embossed_text(
        "CUDA_Embossed_SINCE_2006",
        col,
        body="SINCE 2006",
        size=0.0076,
        extrude=0.0008,
        mat=mat_letter_bright,
        loc=(0.0, -0.0020, 0.0),
        rot_deg=(90.0, 0.0, 0.0),
        parent=sled_plate,
        font_data=font_data,
    )

    # Real Blendkit `train_tracks_blendkit` mounted along X on top of the sled (`Z = 0.014`), plus precision steel I-rails!
    rail_top_z = 0.025  # Exact railhead top Z in `rail_root` local space (`0.014` sled + `0.011` sleepers+rails)
    rail_gauge_half_y = 0.020
    tracks_loaded = None
    try:
        tracks_loaded = cc0.load_blendkit_model(
            C.ASSET_IDS["train_tracks_blendkit"],
            root_name="Zone3_Blendkit_TrainTracks",
            collection=col,
            target_max_dim_m=0.232,
            ground_z0=True,
        )
        _normalize_hierarchy_to_box(
            tracks_loaded,
            target_dims=(0.232, 0.066, 0.010),
            center_xy=(rx, ry),
            bottom_z=rz + 0.014,
            uniform_fit=True,
            align_longest_to_x=True,
        )
        tracks_loaded.parent = rail_root
        tracks_loaded.matrix_parent_inverse = rail_root.matrix_world.inverted()
    except Exception as exc:  # noqa: BLE001
        print(f"[HeroDiorama] Blendkit Train Tracks fallback activated: {exc}", flush=True)
        tracks_loaded = None

    # Always guarantee crisp wooden/dark sleepers + gleaming twin steel I-beam rails at exact gauge `Y = +-0.020 m, top Z = 0.025 m`
    for sl_i in range(13):
        sl_x = -0.108 + sl_i * 0.018
        _make_beveled_box(
            f"CUDA_Sleeper_{sl_i:02d}",
            col,
            dims=(0.0085, 0.068, 0.0045),
            mat=mat_sleeper,
            loc=(sl_x, 0.0, 0.014),
            bevel_w=0.0005,
            parent=rail_root,
            origin_bottom=True,
        )
    for r_side, r_y in (("Front", -rail_gauge_half_y), ("Back", rail_gauge_half_y)):
        # Rail foot + web + gleaming railhead (`top = 0.025 m`)
        _make_beveled_box(f"CUDA_RailFoot_{r_side}", col, (0.232, 0.0065, 0.0018), mat_steel_rail, (0.0, r_y, 0.0185), bevel_w=0.0003, parent=rail_root, origin_bottom=True)
        _make_beveled_box(f"CUDA_RailWeb_{r_side}", col, (0.232, 0.0024, 0.0032), mat_steel_rail, (0.0, r_y, 0.0200), bevel_w=0.0002, parent=rail_root, origin_bottom=True)
        _make_beveled_box(f"CUDA_RailHead_{r_side}", col, (0.232, 0.0048, 0.0022), mat_steel_rail, (0.0, r_y, 0.0228), bevel_w=0.0005, parent=rail_root, origin_bottom=True)
    _ = tracks_loaded

    for fr in sorted(set([1410, 1412, 1440, 1760] + list(range(1411, 1441)))):
        rz_drop = C.spring_drop_z_offset(fr, 1412.0, 22.0, 0.20)
        rail_root.location = (rx, ry, rz + rz_drop)
        rail_root.keyframe_insert("location", frame=fr)
    _set_hierarchy_vis_windows(rail_root, [(1411, 1760)])

    # 3. 6 Color-Coded Anodized AI Ecosystem Cargo Blocks (`C.AI_BLOCKS`):
    #    Each block `0.082 m x 0.058 m x 0.024 m`, beveled `2.5 mm`, flanged steel rail wheels on bottom row,
    #    crisp front + top embossed lettering, dropping at `blk["drop_f"]` and gliding `+0.025 m` along rails (`f=1565..1645`)!
    ai_block_objs: dict[str, bpy.types.Object] = {}
    wheel_clearance = 0.0065  # Flanged wheel assembly height underneath row-0 blocks (`rail_top_z = 0.025 -> row0_z = 0.0315`)
    block_h = 0.0240

    for blk in C.AI_BLOCKS:
        slug = str(blk["slug"])
        label = str(blk["label"])
        col_srgb = tuple(blk["col_srgb"])
        slot_x, slot_y, row_idx = blk["slot"]
        drop_f = int(blk["drop_f"])

        mat_blk = _get_or_make_mat(
            mats,
            (f"ai_block_{slug}",),
            f"Chip_AIBlock_Anodized_{slug}",
            base_srgb=col_srgb,  # type: ignore[arg-type]
            metallic=0.78,
            roughness=0.22,
            coat=0.55,
        )

        # Start slightly left (`-0.0125m`) so when the whole stack glides `+0.025m` along `+X` (`f=1565..1645`) it stays centered on the sled!
        rest_x_local = float(slot_x) - 0.0125
        rest_y_local = float(slot_y)
        rest_z_local = rail_top_z + wheel_clearance + int(row_idx) * (block_h + 0.0006)

        blk_root = _make_empty(
            f"CUDA_AIBlock_{slug}_Root",
            col,
            loc=(rx + rest_x_local, ry + rest_y_local, rz + rest_z_local),
        )
        _make_beveled_box(
            f"CUDA_AIBlock_{slug}_Body",
            col,
            dims=(0.082, 0.058, block_h),
            mat=mat_blk,
            loc=(0.0, 0.0, 0.0),
            bevel_w=0.0025,
            bevel_segs=3,
            parent=blk_root,
            origin_bottom=True,
        )
        # Subtle stacking alignment pins on top corners
        for px_pin in (-0.032, 0.032):
            for py_pin in (-0.021, 0.021):
                _make_beveled_cylinder(
                    f"CUDA_AIBlock_{slug}_Pin_{px_pin:+.2f}_{py_pin:+.2f}",
                    col,
                    radius=0.0022,
                    depth=0.0016,
                    mat=mat_steel_rail,
                    verts=16,
                    loc=(px_pin, py_pin, block_h),
                    parent=blk_root,
                    origin_bottom=True,
                )

        # Crisp front (`-Y`) + top (`+Z`) physical 3D embossed lettering
        f_size = 0.0072 if len(label) >= 10 else 0.0088
        _make_embossed_text(
            f"CUDA_AIBlock_{slug}_FrontText",
            col,
            body=label,
            size=f_size,
            extrude=0.0008,
            mat=mat_letter_bright,
            loc=(0.0, -0.0294, 0.5 * block_h),
            rot_deg=(90.0, 0.0, 0.0),
            parent=blk_root,
            font_data=font_data,
        )
        _make_embossed_text(
            f"CUDA_AIBlock_{slug}_TopText",
            col,
            body=label,
            size=f_size * 0.95,
            extrude=0.0006,
            mat=mat_letter_bright,
            loc=(0.0, 0.0, block_h + 0.0003),
            rot_deg=(0.0, 0.0, 0.0),
            parent=blk_root,
            font_data=font_data,
        )

        # Flanged steel rail wheels + axles underneath bottom-row blocks (`row_idx == 0`)
        blk_wheels: list[bpy.types.Object] = []
        if int(row_idx) == 0:
            for wx_axle in (-0.026, 0.026):
                axle = _make_empty(
                    f"CUDA_AIBlock_{slug}_Axle_{wx_axle:+.2f}",
                    col,
                    loc=(wx_axle, 0.0, -0.0022),
                    parent=blk_root,
                )
                _make_beveled_cylinder(
                    f"CUDA_AIBlock_{slug}_AxleRod_{wx_axle:+.2f}",
                    col,
                    radius=0.0016,
                    depth=0.044,
                    mat=mat_plate_dark,
                    verts=16,
                    loc=(0.0, 0.0, 0.0),
                    rot_deg=(90.0, 0.0, 0.0),
                    parent=axle,
                )
                for wy_side in (-rail_gauge_half_y, rail_gauge_half_y):
                    flange_y = wy_side * 0.90
                    _make_beveled_cylinder(
                        f"CUDA_AIBlock_{slug}_WheelTread_{wx_axle:+.2f}_{wy_side:+.2f}",
                        col,
                        radius=0.0043,
                        depth=0.0032,
                        mat=mat_steel_rail,
                        verts=24,
                        loc=(0.0, wy_side, 0.0),
                        rot_deg=(90.0, 0.0, 0.0),
                        parent=axle,
                    )
                    _make_beveled_cylinder(
                        f"CUDA_AIBlock_{slug}_WheelFlange_{wx_axle:+.2f}_{wy_side:+.2f}",
                        col,
                        radius=0.0058,
                        depth=0.0012,
                        mat=mat_steel_rail,
                        verts=24,
                        loc=(0.0, flange_y, 0.0),
                        rot_deg=(90.0, 0.0, 0.0),
                        parent=axle,
                    )
                blk_wheels.append(axle)

        anim_frames = sorted(
            set(
                [drop_f - 1, drop_f, drop_f + 24, 1564, 1646, 1760]
                + list(range(drop_f, drop_f + 25))
                + list(range(1565, 1647, 2))
            )
        )
        for fr in anim_frames:
            bz_off = C.spring_drop_z_offset(fr, float(drop_f), 20.0, 0.17)
            glide_x = 0.025 * C._smoothstep(1565.0, 1645.0, float(fr))
            blk_root.location = (
                rx + rest_x_local + glide_x,
                ry + rest_y_local,
                rz + rest_z_local + bz_off,
            )
            blk_root.keyframe_insert("location", frame=fr)
            for ax in blk_wheels:
                # Rolling angle = `glide_x / wheel_radius` around `Y`
                ax.rotation_euler = (0.0, glide_x / 0.0043, 0.0)
                ax.keyframe_insert("rotation_euler", frame=fr)

        _set_hierarchy_vis_windows(blk_root, [(drop_f, 1760)])
        ai_block_objs[slug] = blk_root

    out["ai_blocks"] = ai_block_objs
    return out


# ═════════════════════════════════════════════════════════════════════════════
# PUBLIC API
# ═════════════════════════════════════════════════════════════════════════════

def build_hero_assets(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    local_roots: dict[str, bpy.types.Object],
) -> dict[str, Any]:
    """
    Build all 4 rich hero assemblies for `impossible-ai-chip`:
      1. Zone 1 (`X = -0.34 m`): RTX 3090 PCB, `814 mm²` rainbow silicon die + golden nano-grid,
         lifting triple-fan anodized cooler shroud, Phillips screwdriver + M2 screw, and digital caliper (`814 mm²`).
      2. Zone 2 (`X =  0.00 m`): Miniature `1:87` ASML EUV machine with sliding cutaway door,
         `1:87` Neoplan double-decker bus, `180t` brass calibration weight, and Beat 4 Germany-map Zeiss mirror (`0.1 mm`).
      3. Stage 2 (`X = 40.0 m`): Vacuum LPP molten-tin nozzle & stream, flattening silver pancake (`Pulse 1`),
         `220,000°C` `13.5 nm` EUV plasma star (`Pulse 2`), and curved Carl Zeiss collector mirror.
      4. Zone 3 (`X = +0.34 m`): Sparkling quartz sand mound + bare die, `SINCE 2006` anodized green CUDA railway,
         and 6 flanged color-coded AI cargo blocks (`CHATBOTS`, `IMAGE AI`, `VOICE AI`, `SELF-DRIVING`, `PROTEINS`, `ROBOTS`).
    """
    font_data = _load_bold_font()
    assets: dict[str, Any] = {}

    z1 = _build_zone1_gpu_assembly(col, mats, local_roots, font_data)
    assets.update(z1)

    z2 = _build_zone2_euv_and_mirror(col, mats, local_roots, font_data)
    assets.update(z2)

    s2 = _build_stage2_vacuum_plasma(col, mats, local_roots)
    assets.update(s2)

    z3 = _build_zone3_cuda_railway(col, mats, local_roots, font_data)
    assets.update(z3)

    return assets
