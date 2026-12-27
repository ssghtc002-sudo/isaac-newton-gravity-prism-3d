"""studio_v4_gun_mount.py — Cinema-grade CNC Steel Ransom-Rest Ballistic Mount for GOYAL S MO Glock."""
from __future__ import annotations

import math
from typing import Any, Sequence

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
import studio_animation as SA  # type: ignore[import-not-found]

_GRIP_SLANT = math.radians(18.0)


def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(obj, a, v); obj.keyframe_insert(a, frame=int(fr))


def _resolve_gun_roots(gun_root: Any) -> tuple[Any, Matrix, Any]:
    """Return `(recoil_root, rest_world_matrix, frame_mesh_for_vis_sync)` for Glock root or GunRoot."""
    bpy.context.view_layer.update()
    recoil = next((c for c in gun_root.children if "GunRoot" in c.name), gun_root) if gun_root.name.startswith("GOYAL_ZEV_GLOCK") else gun_root
    has_gpar = bool(recoil.parent and recoil.parent.name.startswith("GOYAL_ZEV_GLOCK"))
    rest_mtx = recoil.parent.matrix_world.copy() if has_gpar else recoil.matrix_world.copy()
    frame = next((c for c in recoil.children if "GlockFrame" in c.name), None) or next((c for c in recoil.children if c.type == "MESH"), None)
    return recoil, rest_mtx, frame


def _clear_vis_drivers(obj: Any) -> None:
    for prop in ("hide_render", "hide_viewport"):
        try: obj.driver_remove(prop)
        except Exception: pass


def _sync_visibility(
    objs: Sequence[Any], recoil: Any, frame: Any, hide_after_frame: int | None = None, total_frames: int = 1800
) -> None:
    """Sync visibility to Glock via built-in safe MAX drivers, or explicit `hide_after_frame` keyframes."""
    if hide_after_frame is not None:
        tf = max(int(total_frames), int(hide_after_frame) + 1)
        for o in objs: _clear_vis_drivers(o); SA.keyframe_visibility(o, [(1, int(hide_after_frame))], total_frames=tf)
        return
    gpar = recoil.parent if (recoil.parent and recoil.parent.name.startswith("GOYAL_ZEV_GLOCK")) else None
    srcs = [s for s in (recoil, frame, gpar) if s is not None]
    for o in objs:
        _clear_vis_drivers(o)
        for prop in ("hide_render", "hide_viewport"):
            drv = o.driver_add(prop).driver; drv.type = "MAX"
            for i, src in enumerate(srcs):
                var = drv.variables.new(); var.name, var.type = f"v{i}", "SINGLE_PROP"
                var.targets[0].id_type, var.targets[0].id, var.targets[0].data_path = "OBJECT", src, prop


def _make_pbr_mat(
    name: str, ref: Any, c0: tuple[float, ...], c1: tuple[float, ...],
    met: float, r0: float, r1: float, n_sc: float, bmp_s: float, bmp_d: float,
    aniso: float = 0.0, sss: float = 0.0, sheen: float = 0.0, vor_sc: float = 0.0, ao_d: float = 0.018,
    f82: tuple[float, ...] | None = None, coat: float = 0.0, coat_r: tuple[float, float] = (0.08, 0.22),
    tan_mode: str = "RADIAL", tan_axis: str = "Z", bevel_r: float = 0.0012,
    edge_c: tuple[float, ...] | None = None, diff_r: float = 0.0,
) -> bpy.types.Material:
    """Local-space Blender 5.3 V5 PBR shader: binary M, Tangent, Gabor milling, Bevel+edge-wear, oil smudges & AO."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, ns, ns_oil, m_col, ao, ao_mr, m_ao, r_mr, bmp = (
        nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeMapRange", "ShaderNodeBump")
    )
    if ref is not None: tc.object = ref
    vec, is_met = tc.outputs["Object"], (met >= 0.5)
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = n_sc, 6.0, 0.58
    ns_oil.inputs["Scale"].default_value, ns_oil.inputs["Detail"].default_value, ns_oil.inputs["Roughness"].default_value = 14.0, 4.0, 0.55
    nt.links.new(vec, ns.inputs["Vector"]); nt.links.new(vec, ns_oil.inputs["Vector"]); h_sock = ns.outputs["Fac"]
    if is_met:
        try:
            gb, mx_g = nt.nodes.new("ShaderNodeTexGabor"), nt.nodes.new("ShaderNodeMix")
            if hasattr(gb, "gabor_type"): gb.gabor_type = "3D"
            nt.links.new(vec, gb.inputs["Vector"])
            for k, v in (("Scale", max(25.0, n_sc * 0.45)), ("Frequency", 2.0), ("Anisotropy", 0.92)):
                if k in gb.inputs: gb.inputs[k].default_value = v
            mx_g.data_type, mx_g.clamp_factor, mx_g.clamp_result, mx_g.inputs[0].default_value = "FLOAT", True, True, 0.55
            nt.links.new(h_sock, mx_g.inputs[2]); nt.links.new(gb.outputs["Value"], mx_g.inputs[3]); h_sock = mx_g.outputs[0]
        except Exception:
            pass
    if vor_sc > 0.0:
        vor, mx_f = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeMix")
        mx_f.data_type, mx_f.clamp_factor, mx_f.clamp_result, vor.inputs["Scale"].default_value, mx_f.inputs[0].default_value = "FLOAT", True, True, vor_sc, 0.42
        nt.links.new(vec, vor.inputs["Vector"]); nt.links.new(h_sock, mx_f.inputs[2]); nt.links.new(vor.outputs["Distance"], mx_f.inputs[3]); h_sock = mx_f.outputs[0]

    # Bevel(4) micro-edge normal + convex edge-wear bare-metal mask
    bev, geom, vdot, sub_e, curv_mr, w_mr, w_mul = (nt.nodes.new(t) for t in ("ShaderNodeBevel", "ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMath"))
    bev.samples, bev.inputs["Radius"].default_value = 4, float(bevel_r)
    vdot.operation, sub_e.operation, sub_e.use_clamp, sub_e.inputs[0].default_value = "DOT_PRODUCT", "SUBTRACT", True, 1.0
    curv_mr.clamp, curv_mr.inputs["From Min"].default_value, curv_mr.inputs["From Max"].default_value = True, 0.015, 0.18
    w_mr.clamp, w_mr.inputs["From Min"].default_value, w_mr.inputs["From Max"].default_value, w_mul.operation, w_mul.use_clamp = True, 0.30, 0.76, "MULTIPLY", True
    for s_a, s_b in ((bev.outputs["Normal"], vdot.inputs[0]), (geom.outputs["Normal"], vdot.inputs[1]), (vdot.outputs["Value"], sub_e.inputs[1]), (sub_e.outputs["Value"], curv_mr.inputs["Value"]), (ns_oil.outputs["Fac"], w_mr.inputs["Value"]), (curv_mr.outputs["Result"], w_mul.inputs[0]), (w_mr.outputs["Result"], w_mul.inputs[1]), (bev.outputs["Normal"], bmp.inputs["Normal"])):
        nt.links.new(s_a, s_b)

    # Direct RGBA albedo -> edge-wear bare metal -> local crevice AO multiply (NEVER through ao.Color!)
    m_col.data_type, m_col.blend_type, m_col.clamp_factor, m_col.clamp_result, m_col.inputs[6].default_value, m_col.inputs[7].default_value = "RGBA", "MIX", True, True, c0, c1
    col_sock = m_col.outputs[2]
    if is_met:
        m_edge = nt.nodes.new("ShaderNodeMix"); m_edge.data_type, m_edge.clamp_factor, m_edge.clamp_result = "RGBA", True, True
        m_edge.inputs[7].default_value = edge_c or (min(1.0, c1[0] + 0.16), min(1.0, c1[1] + 0.16), min(1.0, c1[2] + 0.16), 1.0)
        nt.links.new(w_mul.outputs["Value"], m_edge.inputs[0]); nt.links.new(col_sock, m_edge.inputs[6]); col_sock = m_edge.outputs[2]
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, ao_d
    ao_mr.clamp, ao_mr.inputs["To Min"].default_value, ao_mr.inputs["To Max"].default_value = True, 0.54, 1.0
    m_ao.data_type, m_ao.blend_type, m_ao.clamp_factor, m_ao.clamp_result, m_ao.inputs[0].default_value = "RGBA", "MULTIPLY", True, True, 1.0

    # 3-layer roughness: base finish + Noise(14) oil smudges - edge-wear polish
    r_mr.clamp, r_mr.inputs["From Min"].default_value, r_mr.inputs["From Max"].default_value, r_mr.inputs["To Min"].default_value, r_mr.inputs["To Max"].default_value = True, 0.20, 0.80, r0, r1
    oil_mr, r_add, r_sub, r_cl = (nt.nodes.new(t) for t in ("ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange"))
    oil_mr.clamp, oil_mr.inputs["From Min"].default_value, oil_mr.inputs["From Max"].default_value, oil_mr.inputs["To Min"].default_value, oil_mr.inputs["To Max"].default_value = True, 0.28, 0.72, -0.045, 0.065
    r_add.operation, r_sub.operation, r_sub.inputs[1].default_value = "ADD", "MULTIPLY_ADD", -0.08
    r_cl.clamp, r_cl.inputs["From Min"].default_value, r_cl.inputs["From Max"].default_value, r_cl.inputs["To Min"].default_value, r_cl.inputs["To Max"].default_value = True, 0.04, 0.96, 0.04, 0.96
    for s_a, s_b in ((h_sock, m_col.inputs[0]), (ao.outputs["AO"], ao_mr.inputs["Value"]), (col_sock, m_ao.inputs[6]), (ao_mr.outputs["Result"], m_ao.inputs[7]), (m_ao.outputs[2], bsdf.inputs["Base Color"]), (h_sock, r_mr.inputs["Value"]), (ns_oil.outputs["Fac"], oil_mr.inputs["Value"]), (r_mr.outputs["Result"], r_add.inputs[0]), (oil_mr.outputs["Result"], r_add.inputs[1]), (w_mul.outputs["Value"], r_sub.inputs[0]), (r_add.outputs["Value"], r_sub.inputs[2]), (r_sub.outputs["Value"], r_cl.inputs["Value"]), (r_cl.outputs["Result"], bsdf.inputs["Roughness"]), (h_sock, bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])):
        nt.links.new(s_a, s_b)

    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = c0, (1.0 if is_met else 0.0), bmp_s, bmp_d
    if aniso > 0.0 and "Tangent" in bsdf.inputs:
        tan = nt.nodes.new("ShaderNodeTangent"); tan.direction_type = "UV_MAP" if str(tan_mode).upper() == "UV_MAP" else "RADIAL"
        if tan.direction_type == "RADIAL": tan.axis = str(tan_axis).upper()
        nt.links.new(tan.outputs["Tangent"], bsdf.inputs["Tangent"])
    if f82 is not None and "Specular Tint" in bsdf.inputs: bsdf.inputs["Specular Tint"].default_value = f82
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = float(coat)
        if "Coat IOR" in bsdf.inputs: bsdf.inputs["Coat IOR"].default_value = 1.48
        if "Coat Roughness" in bsdf.inputs:
            cr_mr = nt.nodes.new("ShaderNodeMapRange"); cr_mr.clamp = True; cr_mr.inputs["From Min"].default_value, cr_mr.inputs["From Max"].default_value, cr_mr.inputs["To Min"].default_value, cr_mr.inputs["To Max"].default_value = 0.24, 0.76, float(coat_r[0]), float(coat_r[1])
            nt.links.new(ns_oil.outputs["Fac"], cr_mr.inputs["Value"]); nt.links.new(cr_mr.outputs["Result"], bsdf.inputs["Coat Roughness"])
    elif "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.0
    for k, v in (("Anisotropic", aniso), ("Sheen Weight", sheen), ("Diffuse Roughness", diff_r), ("Specular IOR Level", 0.50 if is_met else 0.36)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    if sss > 0.0 and "Subsurface Weight" in bsdf.inputs: bsdf.inputs["Subsurface Weight"].default_value = sss
    return mat


def _bm_box(bm: Any, c: Sequence[float], s: Sequence[float], bev: float, mi: int, rot_y: float = 0.0) -> None:
    xf = Matrix.Translation(c) @ Matrix.Rotation(rot_y, 4, "Y") @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
    vs = set(bmesh.ops.create_cube(bm, size=1.0, matrix=xf)["verts"])
    es = [e for e in bm.edges if e.verts[0] in vs and e.verts[1] in vs]
    for f in list(bm.faces):
        if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, False
    if bev > 0.0:
        for f in bmesh.ops.bevel(bm, geom=es, offset=bev, segments=2, affect="EDGES", clamp_overlap=True).get("faces", ()):
            f.material_index, f.smooth = mi, True


def _bm_cyl(bm: Any, p0: Sequence[float], p1: Sequence[float], r0: float, r1: float, segs: int, mi: int) -> None:
    v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0
    if dv.length < 1e-6: return
    xf = Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
    vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=dv.length, matrix=xf)["verts"])
    for f in list(bm.faces):
        if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, (len(f.verts) <= 4)


def _bm_loft(bm: Any, pts: Sequence[tuple[Vector, float, float]], segs: int, mi: int, up: Vector = Vector((0.0, 0.0, 1.0))) -> None:
    """Loft a smooth circular/elliptical tube along `(center, rx, ry)` rings with end caps."""
    n, rings, prev_u = len(pts), [], None
    if n < 2: return
    for i, (c, rx, ry) in enumerate(pts):
        t = (pts[1][0] - pts[0][0]) if i == 0 else ((pts[-1][0] - pts[-2][0]) if i == n - 1 else (pts[i + 1][0] - pts[i - 1][0]))
        t = t.normalized() if t.length > 1e-6 else Vector((1.0, 0.0, 0.0))
        u = (up if abs(t.dot(up.normalized())) < 0.92 else Vector((0.0, 1.0, 0.0))).cross(t).normalized()
        prev_u = -u if (prev_u is not None and u.dot(prev_u) < 0.0) else u; v = t.cross(prev_u).normalized()
        rings.append([bm.verts.new(c + (rx * math.cos(a)) * prev_u + (ry * math.sin(a)) * v) for k in range(segs) for a in (2.0 * math.pi * k / segs,)])
    for i in range(n - 1):
        for k in range(segs):
            f = bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % segs], rings[i][(k + 1) % segs]))
            f.material_index, f.smooth = mi, True
    for ring, rev in ((rings[0], True), (rings[-1], False)):
        f = bm.faces.new(list(reversed(ring)) if rev else ring); f.material_index, f.smooth = mi, True


def _finish_mesh(name: str, bm: Any, mats: Sequence[Any], col: Any, parent: Any = None) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh()
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.parent, obj.visible_shadow = parent, True
    if hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"): obj.cycles.use_motion_blur = False
    col.objects.link(obj); return obj


def _make_empty(name: str, loc: Sequence[float], col: Any, parent: Any = None) -> bpy.types.Object:
    e = bpy.data.objects.new(name, None); e.empty_display_type, e.empty_display_size = "PLAIN_AXES", 0.012
    e.parent, e.location = parent, Vector(loc); col.objects.link(e); return e


def _animate_pull_x(obj: Any, fire_frames: Sequence[int], pull_dx: float = -0.0040, tf: int = 1800) -> None:
    """Keyframe `-4mm` steel Bowden trigger hook pull across `f-2..f` and release across `f+4..f+13`."""
    rest, ffs = Vector(obj.location), sorted({int(f) for f in fire_frames if int(f) >= 1})
    for fr in sorted({1, tf} | {f for f0 in ffs for f in range(f0 - 3, f0 + 16) if 1 <= f <= tf}):
        sq = max((SA.smoothstep(f0 - 2.0, float(f0), float(fr)) * (1.0 - SA.smoothstep(f0 + 4.0, f0 + 13.0, float(fr))) for f0 in ffs), default=0.0)
        _kf(obj, fr, location=rest + Vector((pull_dx * sq, 0.0, 0.0)))
    SA.set_fcurve_interp(obj, "BEZIER", handle_type="AUTO_CLAMPED")


def attach_ransom_rest_mount(
    gun_root: Any, fire_frames: Sequence[int], table_z: float | None = None,
    col: Any = None, name_prefix: str = "V4_RansomRest",
) -> dict[str, Any]:
    """Attach a cinema-grade CNC Steel Ransom-Rest fixture with recoiling jaws, hydraulic shock & Bowden trigger."""
    recoil, rest_mtx, frame = _resolve_gun_roots(gun_root)
    tcol = col or (recoil.users_collection[0] if recoil.users_collection else bpy.context.scene.collection)
    # Grip base is at Z=-0.0664m; when table_z is None extend -0.384m below grip (-0.450m) so column never floats.
    z_base = min(-0.142, float(table_z) - float((rest_mtx @ Vector()).z)) if table_z is not None else -0.450
    tf = max(int(getattr(bpy.context.scene, "frame_end", 1800)), max((int(f) for f in fire_frames), default=60) + 30)

    # 1. Stationary CNC Baseplate, Telescoping Column, Yoke, Micrometer Dials & Bowden Sheath (World-anchored)
    bbm = bmesh.new()
    _bm_box(bbm, (-0.095, 0.0, z_base + 0.0015), (0.180, 0.132, 0.003), 0.0007, 3)
    _bm_box(bbm, (-0.095, 0.0, z_base + 0.0105), (0.176, 0.128, 0.016), 0.0024, 0)
    for bx in (-0.163, -0.027):
        for by in (-0.048, 0.048):
            _bm_cyl(bbm, (bx, by, z_base + 0.018), (bx, by, z_base + 0.021), 0.0080, 0.0080, 32, 1)
            _bm_cyl(bbm, (bx, by, z_base + 0.021), (bx, by, z_base + 0.027), 0.0056, 0.0052, 6, 1)
    if z_base < -0.172:
        zm = max(z_base + 0.064, -0.196)
        for z0, z1, r0, r1, mi in (
            (z_base + 0.018, z_base + 0.036, 0.036, 0.027, 0), (z_base + 0.032, zm - 0.010, 0.0225, 0.022, 0),
            (zm - 0.013, zm - 0.004, 0.0275, 0.0270, 2), (zm - 0.004, zm + 0.004, 0.0258, 0.0258, 2),
            (zm + 0.004, zm + 0.013, 0.0270, 0.0275, 2), (zm + 0.010, -0.134, 0.0165, 0.0165, 1),
        ):
            _bm_cyl(bbm, (-0.092, 0.0, z0), (-0.092, 0.0, z1), r0, r1, 36, mi)
        for k in range(4):
            a = 0.25 * math.pi + 0.5 * math.pi * k; fx, fy = -0.092 + 0.030 * math.cos(a), 0.030 * math.sin(a)
            _bm_cyl(bbm, (fx, fy, z_base + 0.026), (fx, fy, z_base + 0.032), 0.0042, 0.0038, 6, 1)
        _bm_cyl(bbm, (-0.092, -0.024, zm), (-0.092, -0.048, zm), 0.0040, 0.0040, 24, 1)
        _bm_cyl(bbm, (-0.092, -0.046, zm), (-0.092, -0.054, zm), 0.0074, 0.0068, 32, 2)
        for rz in (-0.174, -0.158, -0.144): _bm_cyl(bbm, (-0.092, 0.0, rz), (-0.092, 0.0, rz + 0.0018), 0.0170, 0.0170, 36, 0)
    else:
        _bm_box(bbm, (-0.092, 0.0, 0.5 * (z_base + 0.018 - 0.134)), (0.072, 0.058, max(0.012, -0.134 - z_base - 0.018)), 0.0020, 0)

    _bm_box(bbm, (-0.096, 0.0, -0.128), (0.116, 0.066, 0.020), 0.0022, 0)
    _bm_box(bbm, (-0.156, 0.0, -0.116), (0.020, 0.028, 0.018), 0.0016, 0)
    _bm_cyl(bbm, (-0.156, -0.017, -0.114), (-0.156, 0.017, -0.114), 0.0042, 0.0042, 24, 1)
    for sy in (-0.0260, 0.0260):
        _bm_box(bbm, (-0.080, sy, -0.111), (0.044, 0.011, 0.032), 0.0018, 0)
        _bm_cyl(bbm, (-0.080, sy - 0.006, -0.104), (-0.080, sy + 0.006, -0.104), 0.0145, 0.0145, 36, 0)
        _bm_box(bbm, (-0.096, sy * 1.24, -0.119), (0.110, 0.0036, 0.0036), 0.0006, 1)
    _bm_cyl(bbm, (-0.080, -0.040, -0.104), (-0.080, 0.040, -0.104), 0.0070, 0.0070, 36, 1)
    for p0, p1, r0, r1, sg, mi in (
        ((-0.080, -0.0375, -0.104), (-0.080, -0.032, -0.104), 0.0104, 0.0104, 32, 2), ((-0.080, 0.032, -0.104), (-0.080, 0.0375, -0.104), 0.0104, 0.0104, 32, 2),
        ((-0.080, -0.042, -0.104), (-0.080, -0.0385, -0.104), 0.0064, 0.0060, 6, 1), ((-0.080, 0.0385, -0.104), (-0.080, 0.042, -0.104), 0.0060, 0.0064, 6, 1),
        ((-0.060, -0.033, -0.128), (-0.060, -0.053, -0.128), 0.0052, 0.0052, 32, 1), ((-0.152, 0.0, -0.128), (-0.177, 0.0, -0.128), 0.0052, 0.0052, 32, 1),
        ((-0.020, -0.017, -0.0145), (-0.020, -0.017, -0.0085), 0.0042, 0.0034, 32, 2),
    ):
        _bm_cyl(bbm, p0, p1, r0, r1, sg, mi)
    for k in range(4):
        _bm_cyl(bbm, (-0.060, -0.041 - 0.0029 * k, -0.128), (-0.060, -0.0433 - 0.0029 * k, -0.128), 0.0102, 0.0096, 36, 2)
        _bm_cyl(bbm, (-0.161 - 0.0032 * k, 0.0, -0.128), (-0.1635 - 0.0032 * k, 0.0, -0.128), 0.0112, 0.0106, 36, 2)
    _bm_loft(bbm, [(Vector(p), 0.0026, 0.0026) for p in ((-0.058, -0.033, -0.121), (-0.042, -0.035, -0.095), (-0.027, -0.030, -0.060), (-0.020, -0.023, -0.028), (-0.020, -0.017, -0.012))], 16, 3, Vector((1.0, 0.0, 0.0)))

    anchor = _make_empty(f"{name_prefix}_Anchor", (0.0, 0.0, 0.0), tcol); anchor.matrix_world = rest_mtx
    mats = [
        _make_pbr_mat(f"Mat_{name_prefix}_Steel", anchor, (0.045, 0.050, 0.058, 1.0), (0.072, 0.078, 0.090, 1.0), 1.0, 0.24, 0.36, 420.0, 0.07, 0.00014, aniso=0.52, f82=(0.900, 0.910, 0.920, 1.0), coat=0.12, coat_r=(0.08, 0.22), tan_mode="RADIAL", tan_axis="Z", bevel_r=0.0012, edge_c=(0.560, 0.570, 0.580, 1.0)),
        _make_pbr_mat(f"Mat_{name_prefix}_Chrome", anchor, (0.660, 0.688, 0.706, 1.0), (0.752, 0.770, 0.780, 1.0), 1.0, 0.08, 0.18, 280.0, 0.035, 0.00009, aniso=0.58, f82=(0.940, 0.950, 0.960, 1.0), tan_mode="RADIAL", tan_axis="Z", bevel_r=0.0012, edge_c=(0.820, 0.840, 0.855, 1.0)),
        _make_pbr_mat(f"Mat_{name_prefix}_Brass", anchor, (0.860, 0.720, 0.380, 1.0), (0.940, 0.800, 0.450, 1.0), 1.0, 0.16, 0.26, 340.0, 0.12, 0.00018, aniso=0.48, vor_sc=1050.0, f82=(0.980, 0.970, 0.920, 1.0), tan_mode="RADIAL", tan_axis="Y", bevel_r=0.0012, edge_c=(0.960, 0.845, 0.510, 1.0)),
        _make_pbr_mat(f"Mat_{name_prefix}_Neoprene", anchor, (0.012, 0.012, 0.014, 1.0), (0.022, 0.022, 0.026, 1.0), 0.0, 0.76, 0.88, 520.0, 0.22, 0.00038, sheen=0.14, vor_sc=1150.0, bevel_r=0.0008, diff_r=0.55),
    ]
    base_obj = _finish_mesh(f"{name_prefix}_Base", bbm, mats, tcol, anchor)

    # 2. Recoiling Hinged CNC Cradle & Neoprene Grip Jaws (parented to recoil; zero Glock/branding clip!)
    cbm = bmesh.new()
    _bm_cyl(cbm, (-0.080, -0.0195, -0.104), (-0.080, 0.0195, -0.104), 0.0126, 0.0126, 36, 0)
    _bm_box(cbm, (-0.082, 0.0, -0.086), (0.072, 0.039, 0.026), 0.0020, 0)
    _bm_box(cbm, (-0.078, 0.0, -0.0725), (0.042, 0.022, 0.0018), 0.0005, 3)
    _bm_box(cbm, (-0.121, 0.0, -0.055), (0.012, 0.032, 0.044), 0.0016, 0, rot_y=_GRIP_SLANT)
    _bm_box(cbm, (-0.1135, 0.0, -0.053), (0.0038, 0.022, 0.034), 0.0007, 3, rot_y=_GRIP_SLANT)
    _bm_cyl(cbm, (-0.122, -0.017, -0.044), (-0.122, 0.017, -0.044), 0.0040, 0.0040, 24, 1)
    for sy in (-1.0, 1.0):
        _bm_box(cbm, (-0.077, sy * 0.0190, -0.044), (0.052, 0.0076, 0.050), 0.0018, 0, rot_y=_GRIP_SLANT)
        _bm_box(cbm, (-0.077, sy * 0.0230, -0.044), (0.036, 0.0024, 0.038), 0.0009, 0, rot_y=_GRIP_SLANT)
        _bm_box(cbm, (-0.077, sy * 0.0134, -0.044), (0.046, 0.0032, 0.046), 0.0007, 3, rot_y=_GRIP_SLANT)
        for bx, bz in ((-0.086, -0.058), (-0.078, -0.043), (-0.071, -0.029)):
            _bm_cyl(cbm, (bx, sy * 0.0235, bz), (bx, sy * 0.0252, bz), 0.0062, 0.0062, 24, 1)
            _bm_cyl(cbm, (bx, sy * 0.0250, bz), (bx, sy * 0.0290, bz), 0.0048, 0.0044, 6, 1)
    for bx in (-0.104, -0.060): _bm_cyl(cbm, (bx, -0.0235, -0.084), (bx, 0.0235, -0.084), 0.0035, 0.0035, 24, 1)
    cradle_obj = _finish_mesh(f"{name_prefix}_Cradle", cbm, mats, tcol, recoil)

    # 3. Telescopic Rear Hydraulic Recoil Damper + Animated Steel Bowden Trigger Pull Hook
    c_base, c_crad = _make_empty(f"{name_prefix}_BaseClevis", (-0.156, 0.0, -0.114), tcol, anchor), _make_empty(f"{name_prefix}_PistonClevis", (-0.122, 0.0, -0.044), tcol, recoil)
    sbm, rbm, tbm = bmesh.new(), bmesh.new(), bmesh.new()
    for p0, p1, r0, r1, sg, mi in (
        ((0.0, 0.0, -0.004), (0.0, 0.0, 0.006), 0.0076, 0.0076, 32, 1), ((0.0, 0.0, 0.004), (0.0, 0.0, 0.048), 0.0094, 0.0094, 36, 0),
        ((0.0, 0.0, 0.046), (0.0, 0.0, 0.054), 0.0112, 0.0104, 36, 2), ((0.0, 0.0, 0.054), (0.0, 0.0, 0.0565), 0.0064, 0.0060, 32, 1),
    ):
        _bm_cyl(sbm, p0, p1, r0, r1, sg, mi)
    shock_cyl = _finish_mesh(f"{name_prefix}_ShockBarrel", sbm, mats, tcol, c_base)
    c1 = shock_cyl.constraints.new("DAMPED_TRACK"); c1.target, c1.track_axis = c_crad, "TRACK_Z"

    for p0, p1, r0, r1, mi in (((0.0, 0.0, 0.0), (0.0, 0.0, -0.062), 0.0044, 0.0044, 1), ((0.0, 0.0, -0.005), (0.0, 0.0, 0.005), 0.0076, 0.0076, 2), ((0.0, 0.0, -0.012), (0.0, 0.0, -0.006), 0.0078, 0.0078, 3)):
        _bm_cyl(rbm, p0, p1, r0, r1, 32, mi)
    piston_rod = _finish_mesh(f"{name_prefix}_ShockPiston", rbm, mats, tcol, c_crad)
    c2 = piston_rod.constraints.new("DAMPED_TRACK"); c2.target, c2.track_axis = c_base, "TRACK_NEGATIVE_Z"

    _bm_loft(tbm, [(Vector(p), 0.0011, 0.0011) for p in ((-0.020, -0.0170, -0.009), (-0.0185, -0.0178, 0.004), (-0.0130, -0.0170, 0.011), (-0.0102, -0.0110, 0.011), (-0.0102, 0.0020, 0.011))], 14, 1)
    trig_hook = _finish_mesh(f"{name_prefix}_TrigHook", tbm, mats, tcol, recoil); _animate_pull_x(trig_hook, fire_frames, -0.0040, tf)

    meshes = [base_obj, cradle_obj, shock_cyl, piston_rod, trig_hook]
    _sync_visibility(meshes, recoil, frame)
    return {
        "root": anchor, "base": base_obj, "cradle": cradle_obj, "shock_barrel": shock_cyl,
        "shock_piston": piston_rod, "trigger_hook": trig_hook, "meshes": meshes,
        "objects": [anchor, c_base, c_crad, *meshes],
    }


def attach_tactical_shooter_hands(
    gun_root: Any, fire_frames: Sequence[int], glove_style: str = "tactical_black",
    col: Any = None, name_prefix: str = "V4_RansomRest",
) -> dict[str, Any]:
    """Compat wrapper: routes all legacy `hands` calls to the photoreal CNC Ransom-Rest ballistic fixture."""
    _ = glove_style
    res = attach_ransom_rest_mount(gun_root, fire_frames, table_z=None, col=col, name_prefix=name_prefix)
    res.update({"right_hand": res["cradle"], "left_hand": res["base"], "trigger_finger": res["trigger_hook"], "sleeves": res["shock_barrel"]})
    return res


def auto_ground_episode_gun(
    scene: Any, gun_root: Any, fire_frames: Sequence[int], mode: str = "hands",
    glove_style: str = "tactical_black", table_z: float | None = None, hide_after_frame: int | None = None,
) -> dict[str, Any]:
    """1-line episode helper to ground any Glock on the photoreal CNC Ransom-Rest (`mode='hands'|'ransom_rest'`)."""
    _, _ = mode, glove_style
    recoil, _rm, frame = _resolve_gun_roots(gun_root)
    col = recoil.users_collection[0] if recoil.users_collection else scene.collection
    res = attach_ransom_rest_mount(gun_root, fire_frames, table_z=table_z, col=col)
    if hide_after_frame is not None:
        _sync_visibility(res["meshes"], recoil, frame, hide_after_frame=hide_after_frame, total_frames=int(getattr(scene, "frame_end", 1800)))
    return res
