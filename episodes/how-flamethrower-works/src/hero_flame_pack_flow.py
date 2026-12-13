"""hero_flame_pack_flow.py — Machined Lower Regulator Manifold, Cutaway Dip-Tube Flow & N2 Chevrons (<= 260 lines)."""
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


def _make_tube_curve(name: str, pts: list[tuple[float, float, float]], radius: float, mat: Any, col: Any, parent: Any) -> Any:
    curve = bpy.data.curves.new(name, type="CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.use_fill_caps = "3D", radius, 10, True
    curve.materials.append(mat)
    sp = curve.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    return _link(col, bpy.data.objects.new(name, curve), parent)


def _make_chevron_mesh(name: str, width: float, height: float, thick: float, up: bool, mat: Any, col: Any, parent: Any) -> Any:
    """Crisp 3D V-shaped flow chevron pointing +Z (up=True) or -Z (up=False), facing -Y camera."""
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    s = 1.0 if up else -1.0
    hw, hh, tw = 0.5 * width, 0.5 * height, 0.28 * height
    pts_2d = [(-hw, -s * hh), (0.0, s * hh), (hw, -s * hh), (hw - tw * 0.85, -s * (hh + tw * 0.65)),
              (0.0, s * (hh - tw * 1.15)), (-hw + tw * 0.85, -s * (hh + tw * 0.65))]
    vf = [bm.verts.new((x, -0.5 * thick, z)) for x, z in pts_2d]
    vb = [bm.verts.new((x, +0.5 * thick, z)) for x, z in pts_2d]
    for a, b, c, d in ((0, 1, 4, 5), (1, 2, 3, 4)):
        bm.faces.new((vf[a], vf[b], vf[c], vf[d]))
        bm.faces.new((vb[d], vb[c], vb[b], vb[a]))
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vf[i], vb[i], vb[j], vf[j]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh); bm.free(); _smooth(mesh)
    obj = _link(col, bpy.data.objects.new(name, mesh), parent)
    obj.visible_shadow = False
    return obj


def build_lower_regulator_manifold(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Machined pressure-regulator & distribution manifold block + hex bolts + braided hoses beneath N2 sphere."""
    px, xf_x, xf_y = C.PACK_X, Matrix.Rotation(math.pi * 0.5, 4, "Y"), Matrix.Rotation(math.pi * 0.5, 4, "X")
    bm = bmesh.new()
    me = bpy.data.meshes.new("Pack_LowerRegulatorManifold")
    for k in ("wand_gunmetal", "brass_valve", "tank_cut"):
        me.materials.append(mats[k])

    def _tag(res: dict[str, Any], mi: int) -> None:
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = mi

    # Machined mounting bracket plate & gusseted twin ribs bolted to M2 rear frame
    _tag(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((px, 0.068, 1.195)) @ Matrix.Diagonal((0.128, 0.016, 0.195, 1.0))), 0)
    for sx in (-0.054, 0.054):
        _tag(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((px + sx, 0.044, 1.195)) @ Matrix.Diagonal((0.014, 0.062, 0.175, 1.0))), 0)
    # Main machined distribution manifold block + lower step collar
    _tag(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((px, 0.018, 1.185)) @ Matrix.Diagonal((0.082, 0.056, 0.076, 1.0))), 0)
    _tag(bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=0.028, radius2=0.024, depth=0.042, matrix=Matrix.Translation((px, 0.018, 1.248))), 0)
    # Brass secondary regulator bonnet, relief valve tower, side hex unions & knurled handwheel
    _tag(bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.022, radius2=0.022, depth=0.018, matrix=Matrix.Translation((px, 0.018, 1.276))), 1)
    _tag(bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=0.017, radius2=0.015, depth=0.032, matrix=Matrix.Translation((px, 0.018, 1.300))), 1)
    _tag(bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.021, radius2=0.019, depth=0.024, matrix=Matrix.Translation((px, -0.020, 1.185)) @ xf_y), 1)
    _tag(bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.025, radius2=0.025, depth=0.012, matrix=Matrix.Translation((px, -0.036, 1.185)) @ xf_y), 1)
    for sx in (-1.0, 1.0):
        _tag(bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.013, radius2=0.013, depth=0.016, matrix=Matrix.Translation((px + sx * 0.050, 0.016, 1.185)) @ xf_x), 1)
        _tag(bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.009, radius2=0.009, depth=0.014, matrix=Matrix.Translation((px + sx * 0.062, 0.016, 1.185)) @ xf_x), 1)
    _tag(bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.016, radius2=0.016, depth=0.018, matrix=Matrix.Translation((px, 0.018, 1.135))), 1)
    _tag(bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.014, radius2=0.014, depth=0.048, matrix=Matrix.Translation((px, 0.018, 1.100))), 0)
    # 8 stainless machined hex mounting bolts on front & bracket flanges
    for bx, by, bz in (
        (px - 0.032, -0.012, 1.212), (px + 0.032, -0.012, 1.212), (px - 0.032, -0.012, 1.158), (px + 0.032, -0.012, 1.158),
        (px - 0.054, 0.012, 1.258), (px + 0.054, 0.012, 1.258), (px - 0.054, 0.012, 1.132), (px + 0.054, 0.012, 1.132),
    ):
        _tag(bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.0048, radius2=0.0048, depth=0.007, matrix=Matrix.Translation((bx, by, bz)) @ xf_y), 2)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0010, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me); bm.free(); _smooth(me)
    man_obj = _link(col, bpy.data.objects.new("Pack_LowerRegulatorManifold", me), parent)

    # Twin braided flexible high-pressure lines curving cleanly from manifold block to left & right tank lower fittings
    hose_l = _make_tube_curve("Pack_RegBraidedHose_L", [
        (px - 0.064, 0.016, 1.185), (px - 0.115, 0.008, 1.170), (px - 0.145, -0.004, 1.115), (C.TANK_L_POS[0] + 0.055, -0.010, 1.072),
    ], 0.0072, mats["braided_hose"], col, parent)
    hose_r = _make_tube_curve("Pack_RegBraidedHose_R", [
        (px + 0.064, 0.016, 1.185), (px + 0.115, 0.008, 1.170), (px + 0.145, -0.004, 1.115), (C.TANK_R_POS[0] - 0.055, -0.010, 1.072),
    ], 0.0072, mats["braided_hose"], col, parent)
    return [man_obj, hose_l, hose_r]


def build_cutaway_dip_tube_and_flow(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Hero machined dip-tube with front vertical sight cutaway, amber upward chevrons & 4 symmetric laminar intake ribbons."""
    tx, ty = C.TANK_L_POS[0] + 0.018, C.TANK_L_POS[1] - 0.030
    cut_z0 = C.TANK_BOT_Z + 0.048
    z_bot, z_top = cut_z0 + 0.010, C.TANK_TOP_Z - 0.068
    r_out, r_in, segs, rings = 0.0112, 0.0082, 32, 16
    a0, a1 = math.radians(-26.0), math.radians(206.0)

    me = bpy.data.meshes.new("Pack_StainlessSiphonTube")
    me.materials.append(mats["tank_cut"]); me.materials.append(mats["oiled_bore"]); me.materials.append(mats["brass_valve"])
    bm, go, gi = bmesh.new(), [], []
    for ri in range(rings + 1):
        zv = z_bot + 0.010 + (z_top - z_bot - 0.010) * (ri / float(rings))
        ro, r_i = [], []
        for si in range(segs + 1):
            ang = a0 + (a1 - a0) * (si / float(segs)); ca, sa = math.cos(ang), math.sin(ang)
            ro.append(bm.verts.new((tx + r_out * ca, ty + r_out * sa, zv)))
            r_i.append(bm.verts.new((tx + r_in * ca, ty + r_in * sa, zv)))
        go.append(ro); gi.append(r_i)
    for ri in range(rings):
        for si in range(segs):
            bm.faces.new((go[ri][si], go[ri][si + 1], go[ri + 1][si + 1], go[ri + 1][si])).material_index = 0
            bm.faces.new((gi[ri][si + 1], gi[ri][si], gi[ri + 1][si], gi[ri + 1][si + 1])).material_index = 1
        bm.faces.new((gi[ri][0], go[ri][0], go[ri + 1][0], gi[ri + 1][0])).material_index = 0
        bm.faces.new((go[ri][segs], gi[ri][segs], gi[ri + 1][segs], go[ri + 1][segs])).material_index = 0
    # Flared machined brass bottom intake strainer bell sitting cleanly visible above cutaway window sill
    res_bell = bmesh.ops.create_cone(bm, cap_ends=False, segments=32, radius1=0.0170, radius2=r_out + 0.001, depth=0.018,
                                     matrix=Matrix.Translation((tx, ty, z_bot + 0.006)))
    for v in res_bell["verts"]:
        for f in v.link_faces:
            f.material_index = 2
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me); bm.free(); _smooth(me)
    dip_obj = _link(col, bpy.data.objects.new("Pack_StainlessSiphonTube", me), parent)

    cm = bpy.data.meshes.new("Pack_DipTubeGelCore"); cm.materials.append(mats["barrel_gel_fuel"])
    bm_c = bmesh.new()
    bmesh.ops.create_cone(bm_c, cap_ends=True, segments=32, radius1=0.0072, radius2=0.0072, depth=z_top - z_bot,
                          matrix=Matrix.Translation((tx, ty, 0.5 * (z_bot + z_top))))
    bm_c.to_mesh(cm); bm_c.free(); _smooth(cm)
    core_obj = _link(col, bpy.data.objects.new("Pack_DipTubeGelCore", cm), parent)
    core_obj.visible_shadow = False
    SA.keyframe_visibility(core_obj, [(700, 1645)], total_frames=C.TOTAL_FRAMES)

    objs: list[Any] = [dip_obj, core_obj]
    for ci in range(6):
        ch = _make_chevron_mesh(f"Pack_DipChevron_{ci:02d}", 0.0145, 0.016, 0.0026, True, mats["diegetic_amber"], col, parent)
        for _vis in ("visible_diffuse", "visible_glossy"):
            if hasattr(ch, _vis): setattr(ch, _vis, False)
        SA.keyframe_visibility(ch, [(700, 1140)], total_frames=C.TOTAL_FRAMES)
        for fi in sorted(set(range(700, 1141, 6)) | {762, 840, 960, 1040, 1110}):
            cyc = ((fi - 700 + ci * 12) % 72) / 72.0
            ch.location = (tx, ty - 0.006, C.lerp(z_bot + 0.022, z_top - 0.035, cyc))
            fade = math.sin(math.pi * cyc)
            ch.scale = (0.85 + 0.25 * fade, 1.0, 0.85 + 0.25 * fade)
            ch.keyframe_insert("location", frame=fi); ch.keyframe_insert("scale", frame=fi)
        objs.append(ch)

    # 4 non-intersecting laminar Bezier streamlines (front-symmetric outer pair + recessed inner pair) sweeping UNDER bell rim INTO open mouth
    cx_t, cy_t, z_bell_bot = C.TANK_L_POS[0], C.TANK_L_POS[1], cut_z0 + 0.007
    stream_mat = mats.get("intake_stream", mats["diegetic_amber"])

    def _bez(p0: tuple[float, float, float], p1: tuple[float, float, float], p2: tuple[float, float, float], p3: tuple[float, float, float], n: int) -> list[Vector]:
        return [Vector(tuple((1 - k / n) ** 3 * p0[j] + 3 * (1 - k / n) ** 2 * (k / n) * p1[j] + 3 * (1 - k / n) * (k / n) ** 2 * p2[j] + (k / n) ** 3 * p3[j] for j in range(3))) for k in range(n + 1)]

    def _laminar_pts(st: tuple[float, float, float], kn: tuple[float, float, float], un: tuple[float, float, float], mo: tuple[float, float, float]) -> list[Vector]:
        c1a = (st[0], st[1], C.lerp(st[2], kn[2], 0.58))
        c1b = (C.lerp(st[0], kn[0], 0.45), C.lerp(st[1], kn[1], 0.55), kn[2])
        c2a = (C.lerp(kn[0], un[0], 0.60), C.lerp(kn[1], un[1], 0.60), kn[2])
        return _bez(st, c1a, c1b, kn, 18)[:-1] + _bez(kn, c2a, (mo[0], mo[1], un[2]), mo, 18)

    stream_specs = (
        ((cx_t - 0.055, ty - 0.004, cut_z0 + 0.068), (tx - 0.042, ty - 0.004, cut_z0 + 0.0005), (tx - 0.009, ty - 0.003, cut_z0 + 0.0005), (tx - 0.0042, ty - 0.002, z_bell_bot + 0.0045)),
        ((cx_t - 0.032, ty + 0.006, cut_z0 + 0.092), (tx - 0.026, ty + 0.005, cut_z0 + 0.0038), (tx - 0.014, ty + 0.003, cut_z0 + 0.0038), (tx - 0.0108, ty + 0.002, z_bell_bot + 0.0045)),
        ((tx + 0.025, ty + 0.006, cut_z0 + 0.092), (tx + 0.022, ty + 0.005, cut_z0 + 0.0038), (tx + 0.014, ty + 0.003, cut_z0 + 0.0038), (tx + 0.0108, ty + 0.002, z_bell_bot + 0.0045)),
        ((tx + 0.039, ty - 0.002, cut_z0 + 0.068), (tx + 0.032, ty - 0.002, cut_z0 + 0.0005), (tx + 0.009, ty - 0.002, cut_z0 + 0.0005), (tx + 0.0042, ty - 0.002, z_bell_bot + 0.0045)),
    )
    for si, (p_st, p_kn, p_un, p_mo) in enumerate(stream_specs):
        pts = _laminar_pts(p_st, p_kn, p_un, p_mo)
        sm = bpy.data.meshes.new(f"Pack_IntakeSuctionStream_{si:02d}"); sm.materials.append(stream_mat)
        bm_s, uv_s, s_segs, s_grid = bmesh.new(), None, 14, []
        uv_s = bm_s.loops.layers.uv.new("UVMap")
        n_pts = len(pts)
        for k, pt in enumerate(pts):
            u = k / float(n_pts - 1)
            tang = (pts[min(n_pts - 1, k + 1)] - pts[max(0, k - 1)]).normalized()
            ref = Vector((0.0, 1.0, 0.0)) if abs(tang.y) < 0.9 else Vector((1.0, 0.0, 0.0))
            n1 = tang.cross(ref).normalized(); n2 = tang.cross(n1).normalized()
            rad = C.lerp(0.00075, 0.00185, u ** 0.78) * (1.0 - 0.25 * C.smoothstep(0.88, 1.0, u))
            s_grid.append([bm_s.verts.new(pt + (n1 * math.cos(math.tau * s / s_segs) + n2 * math.sin(math.tau * s / s_segs)) * rad) for s in range(s_segs)])
        for k in range(n_pts - 1):
            u0, u1 = k / float(n_pts - 1), (k + 1) / float(n_pts - 1)
            for s in range(s_segs):
                sn = (s + 1) % s_segs
                f = bm_s.faces.new((s_grid[k][s], s_grid[k + 1][s], s_grid[k + 1][sn], s_grid[k][sn]))
                for lp, uv in zip(f.loops, ((s / s_segs, u0), (s / s_segs, u1), (sn / s_segs, u1), (sn / s_segs, u0))):
                    lp[uv_s].uv = uv
        bmesh.ops.recalc_face_normals(bm_s, faces=list(bm_s.faces)); bm_s.to_mesh(sm); bm_s.free(); _smooth(sm)
        vx = _link(col, bpy.data.objects.new(f"Pack_IntakeSuctionStream_{si:02d}", sm), parent)
        vx.visible_shadow = False
        for _vis in ("visible_diffuse", "visible_glossy"):
            if hasattr(vx, _vis): setattr(vx, _vis, False)
        SA.keyframe_visibility(vx, [(700, 1140)], total_frames=C.TOTAL_FRAMES)
        objs.append(vx)

    for bi in range(10):
        bm_b = bmesh.new()
        bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=0.0014 + 0.0008 * (bi % 3))
        mb = bpy.data.meshes.new(f"Pack_DipBubble_{bi:02d}"); mb.materials.append(mats["gel_bubble"])
        bm_b.to_mesh(mb); bm_b.free(); _smooth(mb)
        bo = _link(col, bpy.data.objects.new(f"Pack_DipBubble_{bi:02d}", mb), parent); bo.visible_shadow = False
        SA.keyframe_visibility(bo, [(700, 1140)], total_frames=C.TOTAL_FRAMES)
        for fi in sorted(set(range(700, 1141, 8)) | {762, 840, 960}):
            cyc = ((fi - 700 + bi * 7) % 70) / 70.0
            bo.location = (tx + 0.003 * math.sin(cyc * 12.0 + bi), ty - 0.004, C.lerp(z_bot + 0.015, z_top - 0.04, cyc))
            bo.keyframe_insert("location", frame=fi)
        objs.append(bo)
    return objs


def build_n2_pressure_chevrons(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """3 glowing cyan downward pressure chevrons (NO flat cyan meniscus ring & NO diffuse/glossy dome tint!)."""
    tx, ty, z_top = C.TANK_L_POS[0], C.TANK_L_POS[1], C.TANK_TOP_Z - 0.078
    items: list[Any] = []
    for ci in range(3):
        ch = _make_chevron_mesh(f"Pack_N2Chevron_{ci:02d}", 0.044, 0.022, 0.0032, False, mats["diegetic_cyan"], col, parent)
        for _vis in ("visible_diffuse", "visible_glossy"):
            if hasattr(ch, _vis): setattr(ch, _vis, False)
        SA.keyframe_visibility(ch, [(C.EV["nitrogen_valve_open"], 714)], total_frames=C.TOTAL_FRAMES)
        for fi in sorted(set(range(348, 715, 6)) | {377, 420, 462, 588, 620, 714}):
            cyc = ((fi - 348 + ci * 15) % 45) / 45.0
            gz = C.tank_gel_level_z(float(fi)) + 0.016
            ch.location = (tx - 0.008, ty - 0.028, C.lerp(z_top, gz, cyc))
            sc = 0.72 + 0.36 * math.sin(math.pi * cyc)
            ch.scale = (sc, 1.0, sc)
            ch.keyframe_insert("location", frame=fi); ch.keyframe_insert("scale", frame=fi)
        items.append(ch)
    return items


def build_cutaway_sight_glass(pos: tuple[float, float, float], r_glass: float, height: float, mat: Any, col: Any, parent: Any) -> Any:
    """Single-sided crystal-clear curved borosilicate sight window (`Backfacing -> Transparent`, ZERO frosted fog!)."""
    cx, cy, cz = pos
    z0, z1 = cz - 0.5 * height + 0.048, cz + 0.5 * height - 0.068
    a0, a1, segs, rings = math.radians(-148.0), math.radians(-32.0), 64, 10
    bm, grid = bmesh.new(), []
    for ri in range(rings + 1):
        zv = z0 + (z1 - z0) * (ri / float(rings))
        grid.append([bm.verts.new((cx + r_glass * math.cos(a0 + (a1 - a0) * s / segs), cy + r_glass * math.sin(a0 + (a1 - a0) * s / segs), zv)) for s in range(segs + 1)])
    for ri in range(rings):
        for s in range(segs):
            bm.faces.new((grid[ri][s], grid[ri][s + 1], grid[ri + 1][s + 1], grid[ri + 1][s]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("Pack_CutawaySightGlass"); me.materials.append(mat)
    bm.to_mesh(me); bm.free(); _smooth(me)
    obj = _link(col, bpy.data.objects.new("Pack_CutawaySightGlass", me), parent)
    obj.visible_shadow = False
    return obj
