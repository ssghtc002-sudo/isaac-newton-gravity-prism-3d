"""studio_arch_kit.py — V5 Architectural Micro-Detail, Shell Bevels, 2K Framed Prints, SPOT Gobos & Kelvin Utility (Blender 5.3.0)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np
from mathutils import Euler, Matrix, Vector

_PRINT_CACHE = Path("/tmp/v5_arch_prints")


def _new_pbr(name: str, rgba: tuple[float, float, float, float], rough: float = 0.45, metal: float = 0.0, coat: float = 0.0, diff_r: float = 0.72) -> Any:
    if (m := bpy.data.materials.get(name)) is not None: return m
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, float(rough), float(metal)
    if "Coat Weight" in bsdf.inputs and coat > 0.0: bsdf.inputs["Coat Weight"].default_value = float(coat)
    if "Diffuse Roughness" in bsdf.inputs and metal < 0.2: bsdf.inputs["Diffuse Roughness"].default_value = float(diff_r)
    return mat


def _bm_obj(name: str, bm: Any, mat: Any, col: Any, smooth: bool = True) -> Any:
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat)
    if smooth:
        for f in bm.faces: f.smooth = True
    bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    return ob


def _add_box(bm: Any, loc: tuple[float, float, float], size: tuple[float, float, float], rot: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> list[Any]:
    return bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1.0)))["verts"]


def apply_shell_bevel_normal(obj: Any, radius: float = 0.003, samples: int = 4) -> int:
    """Splice ShaderNodeBevel(radius, samples) into the Normal chain of Principled BSDF materials on obj(s)."""
    objs = [obj] if isinstance(obj, bpy.types.Object) else list(obj or [])
    touched, seen = 0, set()
    for ob in objs:
        if getattr(ob, "type", "") != "MESH" or not ob.data or not ob.data.materials: continue
        for mat in ob.data.materials:
            if not mat or mat.name in seen or not mat.use_nodes or not mat.node_tree: continue
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None or "Normal" not in bsdf.inputs: continue
            seen.add(mat.name)
            bev = nt.nodes.get("V5_ShellBevel")
            if bev is None:
                bev = nt.nodes.new("ShaderNodeBevel"); bev.name = "V5_ShellBevel"
                nrm = bsdf.inputs["Normal"]
                if nrm.is_linked:
                    prev = nrm.links[0].from_socket; nt.links.remove(nrm.links[0]); nt.links.new(prev, bev.inputs["Normal"])
                nt.links.new(bev.outputs["Normal"], nrm)
            bev.samples, bev.inputs["Radius"].default_value = max(2, int(samples)), float(radius)
            touched += 1
    return touched


def _parse_bounds(rb: Any) -> tuple[float, float, float, float, float, float]:
    if isinstance(rb, dict):
        x0, x1 = rb.get("x", (rb.get("x0", -2.2), rb.get("x1", 2.2)))
        y0, y1 = rb.get("y", (rb.get("y0", -2.2), rb.get("y1", 2.2)))
        z0, z1 = rb.get("z", (rb.get("z0", 0.0), rb.get("z1", 2.8)))
        return float(x0), float(x1), float(y0), float(y1), float(z0), float(z1)
    v = [float(x) for x in rb]
    return (v[0], v[1], v[2], v[3], v[4], v[5]) if len(v) >= 6 else (v[0], v[1], v[2], v[3], 0.0, 2.8)


def _wall_yaw(wall: str) -> float:
    return {"back": 0.0, "front": math.pi, "left": -0.5 * math.pi, "right": 0.5 * math.pi}.get(wall.lower(), 0.0)


def _build_baseboards(col: Any, bnd: tuple[float, float, float, float, float, float], trim_mat: Any) -> Any:
    x0, x1, y0, y1, z0, _ = bnd; bm, w, l = bmesh.new(), x1 - x0, y1 - y0
    segs = [((0.5 * (x0 + x1), y1 - 0.009, z0), w, 0.0), ((0.5 * (x0 + x1), y0 + 0.009, z0), w, math.pi), ((x0 + 0.009, 0.5 * (y0 + y1), z0), l, -0.5 * math.pi), ((x1 - 0.009, 0.5 * (y0 + y1), z0), l, 0.5 * math.pi)]
    for (cx, cy, cz), span, yaw in segs:
        fwd = Vector((math.sin(yaw), -math.cos(yaw), 0.0))
        _add_box(bm, (cx, cy, cz + 0.0575), (span, 0.018, 0.115), (0.0, 0.0, yaw))
        _add_box(bm, tuple(Vector((cx, cy, cz + 0.124)) + fwd * 0.002), (span, 0.022, 0.018), (0.0, 0.0, yaw))
        _add_box(bm, tuple(Vector((cx, cy, cz + 0.007)) + fwd * 0.016), (span, 0.014, 0.014), (0.0, 0.0, yaw))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect="EDGES")
    return _bm_obj("V5_Arch_Baseboards", bm, trim_mat, col)


def _build_outlet(col: Any, name: str, pos: tuple[float, float, float], yaw: float, plate_mat: Any, dark_mat: Any) -> Any:
    bm = bmesh.new(); _add_box(bm, (0.0, 0.0, 0.0), (0.074, 0.007, 0.118))
    for dz in (-0.022, 0.022): _add_box(bm, (0.0, -0.004, dz), (0.032, 0.004, 0.024))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0015, segments=2, affect="EDGES")
    ob = _bm_obj(name, bm, plate_mat, col)
    bm_s = bmesh.new()
    for dz in (-0.022, 0.022):
        _add_box(bm_s, (-0.007, -0.0065, dz + 0.003), (0.003, 0.003, 0.010))
        _add_box(bm_s, (0.007, -0.0065, dz + 0.003), (0.003, 0.003, 0.008))
        _add_box(bm_s, (0.0, -0.0065, dz - 0.006), (0.004, 0.003, 0.004))
    _bm_obj(f"{name}_Slots", bm_s, dark_mat, col, smooth=False).parent = ob
    ob.location, ob.rotation_euler = Vector(pos), Euler((0.0, 0.0, yaw), "XYZ")
    return ob


def _build_switch(col: Any, name: str, pos: tuple[float, float, float], yaw: float, plate_mat: Any) -> Any:
    bm = bmesh.new(); _add_box(bm, (0.0, 0.0, 0.0), (0.074, 0.007, 0.118))
    _add_box(bm, (0.0, -0.0055, 0.0), (0.032, 0.009, 0.064), (math.radians(7.0), 0.0, 0.0))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0015, segments=2, affect="EDGES")
    ob = _bm_obj(name, bm, plate_mat, col); ob.location, ob.rotation_euler = Vector(pos), Euler((0.0, 0.0, yaw), "XYZ")
    return ob


def _build_hvac_vent(col: Any, pos: tuple[float, float, float], yaw: float, metal_mat: Any, dark_mat: Any) -> Any:
    bm, w, h, d = bmesh.new(), 0.32, 0.16, 0.014
    for loc, sz in (((0, 0, h * 0.45), (w, d, h * 0.10)), ((0, 0, -h * 0.45), (w, d, h * 0.10)), ((-w * 0.46, 0, 0), (w * 0.08, d, h)), ((w * 0.46, 0, 0), (w * 0.08, d, h))):
        _add_box(bm, loc, sz)
    for i in range(7): _add_box(bm, (0.0, -0.002, -0.054 + i * 0.018), (w * 0.84, 0.012, 0.003), (math.radians(28.0), 0.0, 0.0))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.001, segments=1, affect="EDGES")
    ob = _bm_obj("V5_Arch_HVACVent", bm, metal_mat, col)
    bm_b = bmesh.new(); _add_box(bm_b, (0.0, 0.005, 0.0), (w * 0.88, 0.004, h * 0.82))
    _bm_obj("V5_Arch_HVACPlenum", bm_b, dark_mat, col, smooth=False).parent = ob
    ob.location, ob.rotation_euler = Vector(pos), Euler((0.0, 0.0, yaw), "XYZ")
    return ob


def _build_cord(
    col: Any, name: str, p0: tuple[float, float, float], p1: tuple[float, float, float], sag: float, cord_mat: Any,
    mid: tuple[float, float, float] | None = None, plug_at: str = "start",
) -> Any:
    """Build exact world-space 16-pt POLY catenary cord (bevel_depth=1.0, pt.radius=0.0025 -> zero B5.3 1m bbox bloat)."""
    for nm in (name, f"{name}_Plug"):
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    v0, v1, sag_f, n_pts, rad, vm = Vector(p0), Vector(p1), max(0.0, float(sag)), 16, 0.0025, (Vector(mid) if mid is not None else None)
    crv = bpy.data.curves.new(f"Crv_{name}", "CURVE"); crv.dimensions, crv.bevel_depth, crv.bevel_resolution = "3D", 1.0, 4
    sp = crv.splines.new("POLY"); sp.points.add(n_pts - 1)
    for i in range(n_pts):
        if vm is None: t = i / float(n_pts - 1); pt = v0.lerp(v1, t); s_w = sag_f
        elif i <= 6: t = i / 6.0; pt = v0.lerp(vm, t); s_w = 0.25 * sag_f
        else: t = (i - 6) / float(n_pts - 7); pt = vm.lerp(v1, t); s_w = sag_f
        pt.z = max(0.004, pt.z - s_w * 4.0 * t * (1.0 - t)); sp.points[i].co, sp.points[i].radius = (pt.x, pt.y, pt.z, 1.0), rad
    ob = bpy.data.objects.new(name, crv); col.objects.link(ob); ob.data.materials.append(cord_mat)
    ob.location, ob.rotation_euler, ob.scale = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)
    bm = bmesh.new(); _add_box(bm, p1 if str(plug_at).lower() == "end" else p0, (0.022, 0.028, 0.026)); bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.003, segments=2, affect="EDGES")
    _bm_obj(f"{name}_Plug", bm, cord_mat, col).parent = ob
    return ob


def _gen_2k_print_image(name: str, style: str = "botanical", w: int = 2048, h: int = 1536) -> Any:
    """Create a genuine packed 2K gallery artwork image (PIL if available, else vectorized numpy — zero shader noise ramps)."""
    if (ex := bpy.data.images.get(name)) is not None: return ex
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / float(w - 1), 1.0 - yy / float(h - 1)
    grain = np.random.default_rng(abs(hash((name, style))) % (2**32)).normal(0.0, 0.012, (h, w, 1)).astype(np.float32)
    rgb, st = np.zeros((h, w, 3), dtype=np.float32), style.lower()
    if "land" in st or "photo" in st:
        sky = np.stack([0.16 + 0.72 * (1 - v) ** 1.7, 0.24 + 0.44 * (1 - v) ** 1.4, 0.46 + 0.22 * v], axis=-1)
        rgb = sky + np.exp(-(((u - 0.64) / 0.14) ** 2 + ((v - 0.62) / 0.18) ** 2))[..., None] * np.array([0.45, 0.26, 0.08], dtype=np.float32)
        for idx, (amp, freq, base, col) in enumerate(((0.10, 6.0, 0.46, (0.20, 0.23, 0.32)), (0.08, 10.5, 0.36, (0.12, 0.15, 0.21)), (0.05, 16.0, 0.24, (0.06, 0.08, 0.11)))):
            ridge = base + amp * np.sin(u * freq + idx * 1.9) + 0.03 * np.cos(u * freq * 2.7 + idx)
            rgb = np.where((v < ridge)[..., None], np.array(col, dtype=np.float32) * (0.75 + 0.5 * v[..., None]), rgb)
    elif "arch" in st or "modern" in st:
        rgb[:] = np.array([0.92, 0.88, 0.81], dtype=np.float32)
        arch = ((np.abs(u - 0.46) < 0.22) & (v < 0.62)) | (((u - 0.46) ** 2 + (v - 0.62) ** 2) < 0.22 ** 2)
        rgb = np.where(arch[..., None], np.array([0.15, 0.18, 0.22], dtype=np.float32), rgb)
        rgb = np.where((((u - 0.65) ** 2 + (v - 0.68) ** 2) < 0.12 ** 2)[..., None], np.array([0.78, 0.34, 0.19], dtype=np.float32), rgb)
        rgb = np.where(((np.abs(u - 0.20) < 0.045) & (v > 0.16) & (v < 0.86))[..., None], np.array([0.62, 0.53, 0.40], dtype=np.float32), rgb)
    else:
        rgb[:] = np.array([0.93, 0.90, 0.84], dtype=np.float32)
        stem = (np.abs((u - 0.50) - 0.04 * np.sin(v * 5.0)) < 0.008) & (v > 0.10) & (v < 0.84)
        rgb = np.where(stem[..., None], np.array([0.14, 0.26, 0.16], dtype=np.float32), rgb)
        for side, lv in ((-1, 0.32), (1, 0.38), (-1, 0.48), (1, 0.55), (-1, 0.64), (1, 0.70)):
            dx, dy, ang = (u - (0.50 + side * 0.13)), (v - lv), side * 0.55
            rx, ry = dx * math.cos(ang) + dy * math.sin(ang), -dx * math.sin(ang) + dy * math.cos(ang)
            shade = 0.75 + 0.35 * np.clip(1.0 - np.abs(ry) / 0.055, 0.0, 1.0)
            rgb = np.where((((rx / 0.17) ** 2 + (ry / 0.055) ** 2) < 1.0)[..., None], np.array([0.13, 0.30, 0.18], dtype=np.float32) * shade[..., None], rgb)
    rgb = np.clip(rgb * np.clip(1.0 - 0.18 * ((u - 0.5) ** 2 + (v - 0.5) ** 2), 0.75, 1.0)[..., None] + grain, 0.0, 1.0)
    try:
        from PIL import Image, ImageFilter  # type: ignore[import-not-found]
        _PRINT_CACHE.mkdir(parents=True, exist_ok=True); fp = _PRINT_CACHE / f"{name}.png"
        Image.fromarray((rgb * 255.0).astype(np.uint8), mode="RGB").filter(ImageFilter.SMOOTH_MORE).save(fp, format="PNG")
        img = bpy.data.images.load(str(fp), check_existing=True); img.name = name; img.pack()
        return img
    except Exception:
        img = bpy.data.images.new(name, width=w, height=h, alpha=False)
        buf = np.empty((h, w, 4), dtype=np.float32); buf[..., :3], buf[..., 3] = rgb[::-1], 1.0
        img.pixels.foreach_set(buf.ravel()); img.pack()
        return img


def _fresnel_glass_mat() -> Any:
    if (m := bpy.data.materials.get("Mat_V5_ArtFresnelGlass")) is not None: return m
    mat = bpy.data.materials.new("Mat_V5_ArtFresnelGlass"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tr, gl, lw, lp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeLightPath"))
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, lw.inputs["Blend"].default_value = (0.98, 0.99, 1.0, 1.0), 0.025, 0.08
    m1, m2 = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Fresnel"], m1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(gl.outputs["BSDF"], m1.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], m2.inputs["Fac"]); nt.links.new(m1.outputs["Shader"], m2.inputs[1]); nt.links.new(tr.outputs["BSDF"], m2.inputs[2])
    nt.links.new(m2.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_framed_print(col: Any, idx: int, spec: dict[str, Any], glass_mat: Any) -> Any:
    pos, (w, h) = tuple(spec.get("pos", (0.0, 2.0, 1.55))), tuple(spec.get("size", (0.64, 0.48)))
    yaw = float(spec.get("yaw", _wall_yaw(str(spec.get("wall", "back")))))
    style = str(spec.get("style", ("botanical", "landscape", "architectural")[idx % 3]))
    f_mat = _new_pbr(f"Mat_V5_ArtFrame_{idx}", tuple(spec.get("frame_color", (0.09, 0.06, 0.04, 1.0))), rough=0.34, coat=0.18, diff_r=0.55)
    m_mat = _new_pbr("Mat_V5_ArtMatBoard", (0.91, 0.89, 0.84, 1.0), rough=0.86, diff_r=0.84)
    bm, fw, fd = bmesh.new(), 0.030, 0.026
    for loc, sz in (((0, 0, 0.5 * h), (w + fw, fd, fw)), ((0, 0, -0.5 * h), (w + fw, fd, fw)), ((-0.5 * w, 0, 0), (fw, fd, h)), ((0.5 * w, 0, 0), (fw, fd, h))):
        _add_box(bm, loc, sz)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect="EDGES")
    root = _bm_obj(f"V5_Arch_ArtFrame_{idx:02d}", bm, f_mat, col)
    bm_m = bmesh.new(); _add_box(bm_m, (0.0, 0.004, 0.0), (w - 0.01, 0.004, h - 0.01))
    _bm_obj(f"V5_Arch_ArtMat_{idx:02d}", bm_m, m_mat, col, smooth=False).parent = root
    pw, ph = max(0.10, w - 0.10), max(0.10, h - 0.10)
    art_mat = bpy.data.materials.new(f"Mat_V5_ArtCanvas_{idx:02d}"); art_mat.use_nodes = True; nt = art_mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); bsdf.inputs["Roughness"].default_value = 0.78
    if "Diffuse Roughness" in bsdf.inputs: bsdf.inputs["Diffuse Roughness"].default_value = 0.76
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = _gen_2k_print_image(f"V5_Print2K_{style}_{idx:02d}", style=style)
    nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    bm_p = bmesh.new(); uv = bm_p.loops.layers.uv.new("UVMap")
    fc = bm_p.faces.new([bm_p.verts.new(c) for c in ((-0.5 * pw, -0.001, -0.5 * ph), (0.5 * pw, -0.001, -0.5 * ph), (0.5 * pw, -0.001, 0.5 * ph), (-0.5 * pw, -0.001, 0.5 * ph))])
    for lp, uvc in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uv].uv = uvc
    _bm_obj(f"V5_Arch_ArtCanvas_{idx:02d}", bm_p, art_mat, col, smooth=False).parent = root
    bm_g = bmesh.new(); _add_box(bm_g, (0.0, -0.009, 0.0), (w - 0.016, 0.002, h - 0.016))
    gl = _bm_obj(f"V5_Arch_ArtGlass_{idx:02d}", bm_g, glass_mat, col, smooth=False); gl.parent, gl.visible_shadow = root, False
    root.location, root.rotation_euler = Vector(pos), Euler((0.0, 0.0, yaw), "XYZ")
    return root


def dress_room_arch_kit(
    col: Any, room_bounds: Any, trim_mat: Any = None,
    outlets: list[dict[str, Any]] | None = None, switches: list[dict[str, Any]] | None = None,
    cords: list[dict[str, Any] | tuple[Any, ...]] | None = None, art_specs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Dress room with 2-step baseboards+shoe, duplex outlets (Z=0.32m), rocker switches (Z=1.18m), HVAC vent, draped cords & 2K framed prints."""
    tcol, bnd = col or bpy.context.scene.collection, _parse_bounds(room_bounds)
    x0, x1, y0, y1, z0, _ = bnd; cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    t_mat = trim_mat or _new_pbr("Mat_V5_ArchTrim", (0.82, 0.80, 0.76, 1.0), rough=0.38, coat=0.10, diff_r=0.72)
    p_mat = _new_pbr("Mat_V5_WallPlate", (0.86, 0.85, 0.82, 1.0), rough=0.32, coat=0.15, diff_r=0.60)
    d_mat = _new_pbr("Mat_V5_RecessDark", (0.015, 0.015, 0.018, 1.0), rough=0.72, diff_r=0.80)
    m_mat = _new_pbr("Mat_V5_HVACSteel", (0.68, 0.69, 0.70, 1.0), rough=0.34, metal=1.0)
    c_mat = _new_pbr("Mat_V5_PowerCord", (0.018, 0.018, 0.020, 1.0), rough=0.56, diff_r=0.70)
    g_mat = _fresnel_glass_mat()
    bb = _build_baseboards(tcol, bnd, t_mat)
    o_specs = outlets if outlets is not None else [{"pos": (cx - 0.85, y1 - 0.005, z0 + 0.32), "wall": "back"}, {"pos": (x0 + 0.005, cy + 0.35, z0 + 0.32), "wall": "left"}]
    s_specs = switches if switches is not None else [{"pos": (x0 + 0.005, cy - 0.45, z0 + 1.18), "wall": "left"}]
    o_objs = [_build_outlet(tcol, f"V5_Arch_Outlet_{i:02d}", tuple(s["pos"]), float(s.get("yaw", _wall_yaw(s.get("wall", "back")))), p_mat, d_mat) for i, s in enumerate(o_specs)]
    s_objs = [_build_switch(tcol, f"V5_Arch_Switch_{i:02d}", tuple(s["pos"]), float(s.get("yaw", _wall_yaw(s.get("wall", "left")))), p_mat) for i, s in enumerate(s_specs)]
    vent = _build_hvac_vent(tcol, (x1 - 0.008, cy + 0.40, z0 + 0.24), _wall_yaw("right"), m_mat, d_mat)
    c_specs = cords if cords is not None else [((cx - 0.85, y1 - 0.02, z0 + 0.32), (cx - 0.42, y1 - 0.08, z0 + 0.01), 0.14)]
    c_objs = [_build_cord(tcol, f"V5_Arch_Cord_{i:02d}", tuple(cs["start"] if isinstance(cs, dict) else cs[0]), tuple(cs["end"] if isinstance(cs, dict) else cs[1]), float(cs.get("sag", 0.14) if isinstance(cs, dict) else (cs[2] if len(cs) > 2 else 0.14)), c_mat, mid=(tuple(cs["mid"]) if isinstance(cs, dict) and cs.get("mid") is not None else None), plug_at=(str(cs.get("plug_at", "start")) if isinstance(cs, dict) else "start")) for i, cs in enumerate(c_specs)]
    a_specs = art_specs if art_specs is not None else [{"pos": (cx - 0.55, y1 - 0.016, z0 + 1.56), "size": (0.60, 0.46), "wall": "back", "style": "botanical"}, {"pos": (cx + 0.55, y1 - 0.016, z0 + 1.56), "size": (0.60, 0.46), "wall": "back", "style": "landscape"}]
    return {"baseboards": bb, "outlets": o_objs, "switches": s_objs, "vent": vent, "cords": c_objs, "art": [_build_framed_print(tcol, i, sp, g_mat) for i, sp in enumerate(a_specs)]}


def add_spot_gobo_light(
    col: Any, name: str, loc: tuple[float, float, float], target: tuple[float, float, float],
    energy: float, kelvin: float = 6500.0, pattern: str = "blinds", soft_size: float = 0.025,
    spot_size_deg: float = 55.0, spot_blend: float = 0.85,
) -> Any:
    """Create a zero-geometry Cycles SPOT Gobo light (TexCoord.Normal -> Mapping -> Pattern -> MapRange -> Emission + Kelvin)."""
    tcol = col or bpy.context.scene.collection
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    ld = bpy.data.lights.new(name, "SPOT")
    ld.energy, ld.spot_size, ld.spot_blend, ld.shadow_soft_size = float(energy), math.radians(float(spot_size_deg)), float(spot_blend), float(soft_size)
    if hasattr(ld, "use_temperature"): ld.use_temperature, ld.temperature, ld.color = True, float(kelvin), (1.0, 1.0, 1.0)
    ld.use_nodes = True; nt = ld.node_tree; nt.nodes.clear()
    out, em, tc, mp, mr = (nt.nodes.new(t) for t in ("ShaderNodeOutputLight", "ShaderNodeEmission", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeMapRange"))
    em.inputs["Color"].default_value, mr.clamp = (1.0, 1.0, 1.0, 1.0), True
    nt.links.new(tc.outputs["Normal"], mp.inputs["Vector"])
    pk = pattern.lower()
    if pk in ("canopy", "foliage", "leaves"):
        pat = nt.nodes.new("ShaderNodeTexNoise"); pat.inputs["Scale"].default_value, pat.inputs["Detail"].default_value = 6.5, 5.0
        nt.links.new(mp.outputs["Vector"], pat.inputs["Vector"]); nt.links.new(pat.outputs["Fac"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.42, 0.62, 0.06, 1.0
    elif pk in ("mullions", "window", "grille"):
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(mp.outputs["Vector"], sep.inputs["Vector"])
        ax, ay, mx, my, mn = (nt.nodes.new("ShaderNodeMath") for _ in range(5))
        ax.operation = ay.operation = "ABSOLUTE"; mx.operation = my.operation = "GREATER_THAN"; mn.operation = "MINIMUM"
        mx.inputs[1].default_value = my.inputs[1].default_value = 0.055
        nt.links.new(sep.outputs["X"], ax.inputs[0]); nt.links.new(sep.outputs["Y"], ay.inputs[0])
        nt.links.new(ax.outputs["Value"], mx.inputs[0]); nt.links.new(ay.outputs["Value"], my.inputs[0])
        nt.links.new(mx.outputs["Value"], mn.inputs[0]); nt.links.new(my.outputs["Value"], mn.inputs[1])
        nt.links.new(mn.outputs["Value"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.0, 1.0, 0.05, 1.0
    else:
        pat = nt.nodes.new("ShaderNodeTexWave"); pat.wave_type, pat.bands_direction = "BANDS", "Y"
        pat.inputs["Scale"].default_value, pat.inputs["Distortion"].default_value = 6.5, 0.0
        nt.links.new(mp.outputs["Vector"], pat.inputs["Vector"]); nt.links.new(pat.outputs["Fac"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.34, 0.56, 0.04, 1.0
    nt.links.new(mr.outputs["Result"], em.inputs["Strength"]); nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    ob = bpy.data.objects.new(name, ld); tcol.objects.link(ob)
    ob.location, ob.rotation_euler = Vector(loc), (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def apply_kelvin_to_lights(kelvin_map: dict[str, float] | None = None, default_warm: float = 2700.0, default_cool: float = 6500.0) -> dict[str, float]:
    """Convert standard scene lights to native Blender 5.3 Kelvin blackbody (use_temperature=True; color=(1,1,1))."""
    kmap, applied = kelvin_map or {}, {}
    skip_neon = ("neon", "laser", "magenta", "pink", "cyber", "led_red", "led_green")
    warm_t = ("warm", "lamp", "tungsten", "candle", "fire", "muzzle", "sun", "gold", "sconce", "pendant", "banker", "bulb", "amber", "key", "accent")
    cool_t = ("cool", "moon", "sky", "rim", "fill", "bounce", "window", "portal", "security", "fluoro", "office", "eye", "catch")
    for ob in bpy.data.objects:
        if ob.type != "LIGHT" or not ob.data or not hasattr(ob.data, "use_temperature"): continue
        ld, nm, nl = ob.data, ob.name, ob.name.lower()
        k = kmap.get(nm) if nm in kmap else next((float(v) for mk, v in kmap.items() if mk.lower() in nl), None)
        if k is None:
            if any(t in nl for t in skip_neon): continue
            r, b = float(ld.color[0]), float(ld.color[2])
            if any(t in nl for t in ("muzzle", "candle", "sconce")): k = 2400.0
            elif "sun" in nl: k = 3600.0
            elif "eye" in nl or "catch" in nl: k = 5800.0
            elif r >= b + 0.08 or any(t in nl for t in warm_t): k = float(default_warm)
            elif b >= r + 0.05 or any(t in nl for t in cool_t): k = float(default_cool)
            elif not ld.use_temperature: k = 5400.0
            else: continue
        ld.use_temperature, ld.temperature, ld.color = True, float(k), (1.0, 1.0, 1.0)
        applied[nm] = float(k)
    return applied
