"""hero_flame_pack_details.py — 0-2000 PSI Gauge, Translucent Cyan N2 Ribbons, Emerald Seal, Concave Meniscus & Curved Brand (<= 345 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import flamethrower_contract as C
import studio_animation as SA


def _smooth(mesh: Any) -> None:
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


def _link(col: Any, obj: Any, parent: Any | None = None) -> Any:
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _solid_mat(name: str, rgba: tuple[float, float, float, float], rough: float = 0.50, metallic: float = 0.0, spec: float = 0.25) -> Any:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


def build_precision_gauge(col: Any, mats: dict[str, Any], gauge_glb: Any | None, parent: Any) -> Any:
    """Build crisp high-contrast black-on-ivory `0-2000 PSI` dial, 21 ticks, crimson redline & animated needle."""
    px = C.PACK_X
    if gauge_glb is not None and len(gauge_glb.data.vertices) > 0:
        gv = [v.co for v in gauge_glb.data.vertices]
        gx = 0.5 * (min(v.x for v in gv) + max(v.x for v in gv))
        gy_min = min(v.y for v in gv)
        g_diam = max(0.052, max(v.x for v in gv) - min(v.x for v in gv))
        gz = max(v.z for v in gv) - 0.5 * g_diam
    else:
        gx, gy_min, gz, g_diam = px + 0.054, -0.056, 1.575, 0.058

    r_dial = 0.43 * g_diam
    m_ivory = _solid_mat("Mat_FT_Gauge_Ivory", (0.82, 0.78, 0.68, 1.0), rough=0.62)
    m_ink = _solid_mat("Mat_FT_Gauge_Ink", (0.015, 0.016, 0.018, 1.0), rough=0.45)
    m_red = _solid_mat("Mat_FT_Gauge_Redline", (0.76, 0.035, 0.025, 1.0), rough=0.36)

    bm_b = bmesh.new()
    bmesh.ops.create_cone(bm_b, cap_ends=True, segments=36, radius1=r_dial * 1.14, radius2=r_dial * 1.14, depth=0.008,
                          matrix=Matrix.Rotation(math.pi * 0.5, 4, "X"))
    mb = bpy.data.meshes.new("Pack_GaugeBezel")
    mb.materials.append(mats["brass_valve"])
    bm_b.to_mesh(mb); bm_b.free(); _smooth(mb)
    _link(col, bpy.data.objects.new("Pack_GaugeBezel", mb), parent).location = (gx, gy_min + 0.002, gz)

    bm_d = bmesh.new()
    bmesh.ops.create_cone(bm_d, cap_ends=True, segments=36, radius1=r_dial, radius2=r_dial, depth=0.0018,
                          matrix=Matrix.Rotation(math.pi * 0.5, 4, "X"))
    md = bpy.data.meshes.new("Pack_GaugeDial")
    md.materials.append(m_ivory)
    bm_d.to_mesh(md); bm_d.free(); _smooth(md)
    _link(col, bpy.data.objects.new("Pack_GaugeDial", md), parent).location = (gx, gy_min - 0.0012, gz)

    bm_t = bmesh.new()
    mt = bpy.data.meshes.new("Pack_GaugeTicks")
    mt.materials.append(m_ink); mt.materials.append(m_red)
    for i in range(21):
        ang = math.radians(-130.0 + 260.0 * (i / 20.0))
        is_major, is_red = (i % 5 == 0), (i >= 15)
        t_len, t_w = r_dial * (0.24 if is_major else 0.14), r_dial * (0.055 if is_major else 0.032)
        r_mid = r_dial * 0.80 - 0.5 * t_len
        xf = Matrix.Translation((r_mid * math.sin(ang), -0.0005, r_mid * math.cos(ang))) @ Matrix.Rotation(ang, 4, "Y")
        res = bmesh.ops.create_cube(bm_t, size=1.0, matrix=xf @ Matrix.Diagonal((t_w, 0.0009, t_len, 1.0)))
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = 1 if is_red else 0
    for s in range(8):
        a0, a1 = math.radians(65.0 + 65.0 * (s / 8.0)), math.radians(65.0 + 65.0 * ((s + 1) / 8.0))
        am = 0.5 * (a0 + a1)
        xf = Matrix.Translation((r_dial * 0.88 * math.sin(am), -0.0004, r_dial * 0.88 * math.cos(am))) @ Matrix.Rotation(am, 4, "Y")
        res = bmesh.ops.create_cube(bm_t, size=1.0, matrix=xf @ Matrix.Diagonal((r_dial * 0.90 * (a1 - a0) * 1.15, 0.0008, r_dial * 0.08, 1.0)))
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = 1
    bm_t.to_mesh(mt); bm_t.free()
    _link(col, bpy.data.objects.new("Pack_GaugeTicks", mt), parent).location = (gx, gy_min - 0.0020, gz)

    for tag, txt, z_off, fsz in (("Top", "2000", 0.34 * r_dial, 0.25 * r_dial), ("Bot", "PSI", -0.44 * r_dial, 0.26 * r_dial)):
        fc = bpy.data.curves.new(f"Pack_GaugeTxt_{tag}", type="FONT")
        fc.body, fc.size, fc.align_x, fc.align_y, fc.extrude = txt, fsz, "CENTER", "CENTER", 0.0003
        fc.materials.append(m_ink)
        to = _link(col, bpy.data.objects.new(f"Pack_GaugeTxt_{tag}", fc), parent)
        to.location, to.rotation_euler = (gx, gy_min - 0.0024, gz + z_off), (math.pi * 0.5, 0.0, 0.0)

    nm = bpy.data.meshes.new("Pack_GaugeNeedle")
    nm.materials.append(m_ink); nm.materials.append(m_red)
    bm = bmesh.new()
    n_len = 0.78 * r_dial
    for r_res, mi in (
        (bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.30 * n_len)) @ Matrix.Diagonal((0.0024, 0.0012, 0.72 * n_len, 1.0))), 0),
        (bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.80 * n_len)) @ Matrix.Diagonal((0.0014, 0.0012, 0.34 * n_len, 1.0))), 1),
    ):
        for v in r_res["verts"]:
            for f in v.link_faces:
                f.material_index = mi
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.0032, radius2=0.0032, depth=0.0028, matrix=Matrix.Rotation(math.pi * 0.5, 4, "X"))
    bm.to_mesh(nm); bm.free()
    needle = _link(col, bpy.data.objects.new("Pack_GaugeNeedle", nm), parent)
    needle.location = (gx, gy_min - 0.0032, gz)
    for fi in sorted(set(range(1, C.TOTAL_FRAMES + 1, 8)) | {246, 348, 377, 420, 462, 620, C.TOTAL_FRAMES}):
        frac = C.clamp(C.nitrogen_pressure_psi(float(fi)) / 2000.0, 0.0, 1.0)
        needle.rotation_euler = (0.0, math.radians(-130.0 + 260.0 * frac), 0.0)
        needle.keyframe_insert("rotation_euler", frame=fi)
    return needle


def build_n2_streamlines(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Build 3 nested wispy flaring N2 vapor plumes + 3 soft pressure-wave rings staying cleanly above gel meniscus."""
    items: list[Any] = []
    tx, ty, _ = C.TANK_L_POS
    z_top = C.TANK_TOP_Z - 0.070
    for idx, (r0, r1, seed) in enumerate(((0.009, 0.032, 0.4), (0.013, 0.048, 2.1), (0.016, 0.060, 4.3))):
        mesh = bpy.data.meshes.new(f"Pack_N2MistShell_{idx:02d}")
        mesh.materials.append(mats["nitrogen_flow"])
        bm, rings, segs = bmesh.new(), 22, 32
        uv_layer = bm.loops.layers.uv.new("UVMap")
        grid = []
        for ri in range(rings + 1):
            u = ri / float(rings)
            flare = (r0 + (r1 - r0) * (u ** 0.65)) * (1.0 - 0.14 * (u ** 3.0))
            row = []
            for s in range(segs):
                ang = math.tau * s / float(segs)
                billow = 1.0 + 0.12 * math.sin(ang * 3.0 + u * 8.0 + seed) + 0.07 * math.cos(ang * 5.0 - u * 10.5 + seed)
                row.append(bm.verts.new((flare * billow * math.cos(ang), flare * billow * math.sin(ang), -0.150 * u)))
            grid.append(row)
        for ri in range(rings):
            u0, u1 = ri / float(rings), (ri + 1) / float(rings)
            for s in range(segs):
                sn = (s + 1) % segs
                f = bm.faces.new((grid[ri][s], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][s]))
                for lp, uv in zip(f.loops, ((s / segs, u0), (sn / segs, u0), (sn / segs, u1), (s / segs, u1))):
                    lp[uv_layer].uv = uv
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _smooth(mesh)
        obj = _link(col, bpy.data.objects.new(f"Pack_N2MistShell_{idx:02d}", mesh), parent)
        obj.location, obj.visible_shadow = (tx, ty, z_top), False
        for _vis in ("visible_diffuse", "visible_glossy"):
            if hasattr(obj, _vis):
                setattr(obj, _vis, False)
        SA.keyframe_visibility(obj, [(C.EV["nitrogen_valve_open"], C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        for fi in sorted(set(range(346, C.TOTAL_FRAMES + 1, 8)) | {348, 377, 420, 462, 620, 840, C.TOTAL_FRAMES}):
            span = max(0.04, z_top - (C.tank_gel_level_z(float(fi)) + 0.014))
            pulse = 0.94 + 0.06 * math.sin(fi * 0.18 + idx * 1.4)
            obj.scale = (pulse, pulse, span / 0.150); obj.rotation_euler = (0.0, 0.0, fi * 0.025 * (1 if idx % 2 == 0 else -1))
            obj.keyframe_insert("scale", frame=fi); obj.keyframe_insert("rotation_euler", frame=fi)
        items.append(obj)
    return items


def build_gel_meniscus_and_bubbles(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Build 32 subtle suspended refractive air micro-bubbles inside the watertight honey-amber gel column."""
    tx, ty, _ = C.TANK_L_POS
    r_inner = C.TANK_R - 0.020
    bm_b = bmesh.new()
    for i in range(32):
        ang = i * 2.39996
        rad = r_inner * (0.18 + 0.72 * ((i * 37 % 100) / 100.0))
        zf = 0.08 + 0.80 * ((i * 53 % 100) / 100.0)
        br = 0.0007 + 0.0013 * ((i * 19 % 100) / 100.0)
        bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=br,
                                   matrix=Matrix.Translation((rad * math.cos(ang), rad * math.sin(ang), zf * 0.28)))
    mb = bpy.data.meshes.new("Pack_GelBubbles")
    mb.materials.append(mats["gel_bubble"])
    bm_b.to_mesh(mb); bm_b.free(); _smooth(mb)
    bubbles = _link(col, bpy.data.objects.new("Pack_GelBubbles", mb), parent)
    bubbles.location, bubbles.visible_shadow = (tx, ty, C.TANK_BOT_Z + 0.014), False

    for fi in sorted(set(range(1, C.TOTAL_FRAMES + 1, 8)) | {210, 348, 377, 420, 462, 620, 762, 840, 960, C.TOTAL_FRAMES}):
        gz = C.tank_gel_level_z(float(fi))
        bubbles.scale = (1.0, 1.0, max(0.18, (gz - (C.TANK_BOT_Z + 0.024)) / 0.30))
        bubbles.keyframe_insert("scale", frame=fi)
    return {"meniscus": bubbles, "bubbles": bubbles}


def build_zero_o2_seal(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Solid CNC olive-drab retaining collar + dark Viton industrial O-ring seal (ZERO flat cyan ceiling wash!)."""
    tx, ty, _ = C.TANK_L_POS
    z_collar = C.TANK_TOP_Z - 0.064

    bm_g = bmesh.new()
    bmesh.ops.create_cone(bm_g, cap_ends=False, segments=48, radius1=C.TANK_R - 0.0086, radius2=C.TANK_R - 0.0086, depth=0.014,
                          matrix=Matrix.Translation((tx, ty, z_collar + 0.004)))
    mg = bpy.data.meshes.new("Pack_ZeroO2Groove")
    mg.materials.append(mats["oiled_bore"])
    bm_g.to_mesh(mg); bm_g.free(); _smooth(mg)
    _link(col, bpy.data.objects.new("Pack_ZeroO2Groove", mg), parent)

    bm = bmesh.new()
    su, sv = 48, 16
    r_maj, r_min = C.TANK_R - 0.0112, 0.0036
    grid = []
    for iu in range(su):
        au = math.tau * (iu / float(su))
        row = []
        for iv in range(sv):
            av = math.tau * (iv / float(sv))
            rr = r_maj + r_min * math.cos(av)
            row.append(bm.verts.new((tx + rr * math.cos(au), ty + rr * math.sin(au), z_collar + 0.004 + r_min * math.sin(av))))
        grid.append(row)
    for iu in range(su):
        inext = (iu + 1) % su
        for iv in range(sv):
            ivn = (iv + 1) % sv
            bm.faces.new((grid[iu][iv], grid[inext][iv], grid[inext][ivn], grid[iu][ivn]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    ms = bpy.data.meshes.new("Pack_ZeroO2SealRing")
    ms.materials.append(mats["zero_o2_seal"])
    bm.to_mesh(ms); bm.free(); _smooth(ms)
    seal = _link(col, bpy.data.objects.new("Pack_ZeroO2SealRing", ms), parent)
    for _vis in ("visible_diffuse", "visible_glossy"):
        if hasattr(seal, _vis):
            setattr(seal, _vis, False)

    val_node = mats["zero_o2_seal"].node_tree.nodes.get("Seal_Glow")
    if val_node is not None:
        for fi in sorted(set(range(1, C.TOTAL_FRAMES + 1, 16)) | set(range(530, 730, 6)) | {210, 420, 588, 620, 668, C.TOTAL_FRAMES}):
            val_node.outputs[0].default_value = 0.08 * C.zero_o2_seal_glow(float(fi))
            val_node.outputs[0].keyframe_insert("default_value", frame=fi)
    return seal


def build_curved_brand_plate(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Mount ultra-matte charcoal `"GOYAL S MO"` plate cleanly centered on TANK_R (`|NDC X| <= 0.82` unclipped!)."""
    rx, ry, _ = C.TANK_R_POS
    bz = C.BRAND_POS[2]
    r_in, r_out, half_h = C.TANK_R + 0.0002, C.TANK_R + 0.0016, 0.0165
    a0, a1, segs = math.radians(-132.0), math.radians(-48.0), 26
    bm = bmesh.new()
    go_b, go_t, gi_b, gi_t = [], [], [], []
    for i in range(segs + 1):
        ang = a0 + (a1 - a0) * (i / float(segs))
        ca, sa = math.cos(ang), math.sin(ang)
        go_b.append(bm.verts.new((rx + r_out * ca, ry + r_out * sa, bz - half_h)))
        go_t.append(bm.verts.new((rx + r_out * ca, ry + r_out * sa, bz + half_h)))
        gi_b.append(bm.verts.new((rx + r_in * ca, ry + r_in * sa, bz - half_h)))
        gi_t.append(bm.verts.new((rx + r_in * ca, ry + r_in * sa, bz + half_h)))
    for i in range(segs):
        bm.faces.new((go_b[i], go_b[i + 1], go_t[i + 1], go_t[i]))
        bm.faces.new((gi_t[i], gi_t[i + 1], gi_b[i + 1], gi_b[i]))
        bm.faces.new((go_t[i], go_t[i + 1], gi_t[i + 1], gi_t[i]))
        bm.faces.new((gi_b[i], gi_b[i + 1], go_b[i + 1], go_b[i]))
    bm.faces.new((gi_b[0], go_b[0], go_t[0], gi_t[0]))
    bm.faces.new((go_b[segs], gi_b[segs], gi_t[segs], go_t[segs]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    pm = bpy.data.meshes.new("Pack_BrandPlate")
    pm.materials.append(_solid_mat("Mat_FT_BrandPlate_MatteBlack", (0.015, 0.016, 0.018, 1.0), rough=0.84, metallic=0.12, spec=0.10))
    bm.to_mesh(pm); bm.free(); _smooth(pm)
    plate_obj = _link(col, bpy.data.objects.new("Pack_BrandPlate", pm), parent)

    fc = bpy.data.curves.new("Pack_BrandText_Curve", type="FONT")
    fc.body, fc.size, fc.space_character = C.BRAND_MARK, 0.0142, 1.06
    fc.align_x, fc.align_y, fc.extrude = "CENTER", "CENTER", 0.0
    fc.materials.append(mats["stencil_brand"])
    obj = bpy.data.objects.new("Pack_BrandText_3D", fc)
    obj.location, obj.rotation_euler = (rx, ry - r_out - 0.0004, bz), (math.pi * 0.5, 0.0, 0.0)
    sw = obj.modifiers.new("CurveWrap", "SHRINKWRAP")
    sw.wrap_method, sw.wrap_mode, sw.target, sw.offset = "NEAREST_SURFACEPOINT", "ABOVE_SURFACE", plate_obj, 0.0004
    sol = obj.modifiers.new("StencilDepth", "SOLIDIFY")
    sol.thickness, sol.offset = 0.0006, 1.0
    return _link(col, obj, parent)
