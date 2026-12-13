"""hero_flame_pack.py — M2A1-7 Twin-Tank Cutaway Backpack (72-seg Smooth Gel, Seamless N2 Bezel, Oiled Inner Wall, <= 320 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import flamethrower_contract as C  # noqa: E402
import hero_flame_pack_details as PD  # noqa: E402
import hero_flame_pack_flow as PF  # noqa: E402


def _smooth(mesh: Any) -> None:
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


def _add_weighted_normal(obj: Any) -> None:
    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = False


def _link(col: Any, obj: Any, parent: Any | None = None) -> Any:
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _import_glb_baked(
    filename: str, name: str, target_pos: tuple[float, float, float],
    scale_xyz: tuple[float, float, float], rot_deg: tuple[float, float, float],
    mat: Any, col: Any, parent: Any | None = None,
) -> Any | None:
    glb = _EP_ASSETS / filename
    if not glb.exists():
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    imported = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    meshes = [o for o in imported if o.type == "MESH" and len(o.data.polygons) > 0]
    if not meshes:
        for o in imported:
            bpy.data.objects.remove(o, do_unlink=True)
        return None
    corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    bmin = Vector((min(v.x for v in corners), min(v.y for v in corners), min(v.z for v in corners)))
    bmax = Vector((max(v.x for v in corners), max(v.y for v in corners), max(v.z for v in corners)))
    center = Vector((0.5 * (bmin.x + bmax.x), 0.5 * (bmin.y + bmax.y), bmin.z))
    xf = (Matrix.Translation(target_pos) @ Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
          @ Matrix.Diagonal((scale_xyz[0], scale_xyz[1], scale_xyz[2], 1.0)) @ Matrix.Translation(-center))
    bm = bmesh.new()
    for o in meshes:
        tmp = o.data.copy(); tmp.transform(xf @ o.matrix_world); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat)
    for f in bm.faces:
        f.material_index = 0
    bm.to_mesh(mesh); bm.free(); _smooth(mesh)
    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)
    return _link(col, bpy.data.objects.new(name, mesh), parent)


def _add_cyl_shell(
    bm: Any, cx: float, cy: float, zb: float, zt: float, r_out: float, r_in: float,
    a0_deg: float, a1_deg: float, segs: int, rings: int,
    m_out: int = 0, m_in: int = 0, m_cut: int = 0, skip_caps: bool = False,
    cap_cut_arc: tuple[float, float] | None = None,
) -> list[Any]:
    a0, a1 = math.radians(a0_deg), math.radians(a1_deg)
    full = abs((a1_deg - a0_deg) - 360.0) < 0.1
    n_pts = segs if full else segs + 1
    go, gi = [], []
    for ri in range(rings + 1):
        zv = zb + (zt - zb) * (ri / float(rings))
        ro, r_i = [], []
        for si in range(n_pts):
            ang = a0 + (a1 - a0) * (si / float(segs))
            ca, sa = math.cos(ang), math.sin(ang)
            ro.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, zv)))
            r_i.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, zv)))
        go.append(ro); gi.append(r_i)
    cut_faces: list[Any] = []
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs if full else si + 1
            bm.faces.new((go[ri][si], go[ri][sn], go[ri + 1][sn], go[ri + 1][si])).material_index = m_out
            bm.faces.new((gi[ri][sn], gi[ri][si], gi[ri + 1][si], gi[ri + 1][sn])).material_index = m_in
        if not full:
            f0 = bm.faces.new((gi[ri][0], go[ri][0], go[ri + 1][0], gi[ri + 1][0]))
            f1 = bm.faces.new((go[ri][segs], gi[ri][segs], gi[ri + 1][segs], go[ri + 1][segs]))
            f0.material_index = m_cut; f1.material_index = m_cut
            cut_faces.extend((f0, f1))
    if not skip_caps:
        rim_idx = m_out if full else m_cut
        for si in range(segs):
            sn = (si + 1) % segs if full else si + 1
            ang_m = math.degrees(a0 + (a1 - a0) * ((si + 0.5) / float(segs)))
            ang_w = ((ang_m + 180.0) % 360.0) - 180.0
            in_cut = cap_cut_arc is not None and (cap_cut_arc[0] <= ang_w <= cap_cut_arc[1])
            fb = bm.faces.new((go[0][si], gi[0][si], gi[0][sn], go[0][sn]))
            ft = bm.faces.new((gi[rings][si], go[rings][si], go[rings][sn], gi[rings][sn]))
            fb.material_index = m_cut if in_cut else rim_idx
            ft.material_index = m_cut if in_cut else rim_idx
            if not full or in_cut:
                cut_faces.extend((fb, ft))
    return cut_faces


def _make_m2_tank(
    name: str, pos: tuple[float, float, float], r_out: float, r_in: float, height: float,
    cutaway: bool, mats: dict[str, Any], col: Any, parent: Any | None = None,
) -> Any:
    """72-seg M2 tank with dark oiled inner steel wall & crisp 2.6mm CNC beveled milled metallic steel cut edges."""
    mesh = bpy.data.meshes.new(name)
    for k in ("tank_olive", "tank_cut", "wand_gunmetal", "brass_valve", "oiled_bore"):
        mesh.materials.append(mats[k])
    bm = bmesh.new()
    cx, cy, cz = pos
    z0, z1 = cz - 0.5 * height, cz + 0.5 * height
    cut_z0, cut_z1 = z0 + 0.048, z1 - 0.068
    if cutaway:
        _add_cyl_shell(bm, cx, cy, z0, cut_z0, r_out, r_in, 0.0, 360.0, 72, 3, m_out=0, m_in=4, m_cut=1, cap_cut_arc=(-149.0, -31.0))
        _add_cyl_shell(bm, cx, cy, cut_z0, cut_z1, r_out, r_in, -32.0, 212.0, 64, 16, m_out=0, m_in=4, m_cut=1, skip_caps=True)
        _add_cyl_shell(bm, cx, cy, cut_z1, z1, r_out, r_in, 0.0, 360.0, 72, 5, m_out=0, m_in=4, m_cut=1, cap_cut_arc=(-149.0, -31.0))
        bevel_edges = [e for e in bm.edges if len(e.link_faces) == 2 and 1 in {f.material_index for f in e.link_faces} and len({f.material_index for f in e.link_faces}) == 2 and abs(e.verts[0].co.z - z0) > 0.01 and abs(e.verts[0].co.z - z1) > 0.01]
        if bevel_edges:
            res_b = bmesh.ops.bevel(bm, geom=bevel_edges, offset=0.0026, segments=2, affect="EDGES", clamp_overlap=True)
            for f in res_b["faces"]:
                f.material_index = 1
    else:
        _add_cyl_shell(bm, cx, cy, z0, z1, r_out, r_in, 0.0, 360.0, 64, 16, m_out=0, m_in=0, m_cut=0)
    for z_end, sign in ((z0, -1.0), (z1, 1.0)):
        old_f = set(bm.faces)
        res = bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=16, radius=r_out)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in old_f and f.calc_center_median().z * sign < 0.0], context="FACES")
        for v in [v for v in res["verts"] if v.is_valid]:
            v.co = Vector((cx + v.co.x, cy + v.co.y, z_end + v.co.z * 0.42))
            for f in v.link_faces:
                f.material_index = 0
        _add_cyl_shell(bm, cx, cy, z_end - 0.004, z_end + 0.004, r_out + 0.0022, r_out - 0.001, 0.0, 360.0, 64, 1)
    a_band = (-28.0, 208.0) if cutaway else (0.0, 360.0)
    for zb in (z0 + 0.145, z1 - 0.145):
        old_f = set(bm.faces)
        _add_cyl_shell(bm, cx, cy, zb - 0.011, zb + 0.011, r_out + 0.0038, r_out - 0.0004, a_band[0], a_band[1], 56, 1)
        for f in bm.faces:
            if f not in old_f:
                f.material_index = 2
    old_f = set(bm.faces)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.022, radius2=0.022, depth=0.024, matrix=Matrix.Translation((cx, cy, z1 + r_out * 0.40 + 0.008)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.015, radius2=0.015, depth=0.016, matrix=Matrix.Translation((cx, cy, z1 + r_out * 0.40 + 0.024)))
    for f in bm.faces:
        if f not in old_f:
            f.material_index = 3
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh); bm.free(); _smooth(mesh)
    obj = _link(col, bpy.data.objects.new(name, mesh), parent)
    _add_weighted_normal(obj)
    return obj


def _make_nitrogen_sphere_cutaway(name: str, pos: tuple[float, float, float], r_out: float, r_in: float, mat_outer: Any, mat_cut: Any, col: Any, parent: Any | None = None) -> Any:
    """Seamless 360-deg circular N2 sphere cutaway with CNC beveled brushed steel bezel (bevels ONLY circular loops -> ZERO zebra stripes!)."""
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat_outer); mesh.materials.append(mat_cut)
    bm = bmesh.new(); cx, cy, cz = pos
    u_segs, v_segs = 72, 24
    th0, th1 = math.radians(52.0), math.radians(176.0)
    go, gi = [], []
    for vi in range(v_segs + 1):
        th = th0 + (th1 - th0) * (vi / float(v_segs))
        st, ct = math.sin(th), math.cos(th)
        ro, r_i = [], []
        for ui in range(u_segs):
            ang = math.tau * (ui / float(u_segs))
            ca, sa = math.cos(ang), math.sin(ang)
            ro.append(bm.verts.new((cx + r_out * st * ca, cy - r_out * ct, cz + r_out * st * sa)))
            r_i.append(bm.verts.new((cx + r_in * st * ca, cy - r_in * ct, cz + r_in * st * sa)))
        go.append(ro); gi.append(r_i)
    for vi in range(v_segs):
        for ui in range(u_segs):
            un = (ui + 1) % u_segs
            bm.faces.new((go[vi][ui], go[vi + 1][ui], go[vi + 1][un], go[vi][un])).material_index = 0
            bm.faces.new((gi[vi][un], gi[vi + 1][un], gi[vi + 1][ui], gi[vi][ui])).material_index = 0
    for ui in range(u_segs):
        un = (ui + 1) % u_segs
        bm.faces.new((gi[0][ui], go[0][ui], go[0][un], gi[0][un])).material_index = 1
    bm.faces.new(go[v_segs]).material_index = 0
    bm.faces.new(gi[v_segs][::-1]).material_index = 0
    # Bevel ONLY the 2 circular rim loops between brushed steel bezel (1) and sphere shells (0) — NEVER radial spokes!
    rim_loops = [e for e in bm.edges if len(e.link_faces) == 2 and {f.material_index for f in e.link_faces} == {0, 1}]
    if rim_loops:
        res_b = bmesh.ops.bevel(bm, geom=rim_loops, offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)
        for f in res_b["faces"]:
            f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh); bm.free(); _smooth(mesh)
    obj = _link(col, bpy.data.objects.new(name, mesh), parent)
    _add_weighted_normal(obj)
    return obj


def _catmull_pts(ctrl: list[tuple[float, float, float]], n_out: int = 56) -> list[tuple[float, float, float]]:
    out, m = [], len(ctrl) - 1
    for i in range(n_out + 1):
        s = (i / float(n_out)) * m; seg = min(m - 1, int(s)); t = s - seg; t2, t3 = t * t, t * t * t
        p0, p1, p2, p3 = ctrl[max(0, seg - 1)], ctrl[seg], ctrl[seg + 1], ctrl[min(m, seg + 2)]
        out.append(tuple(0.5 * (2.0 * p1[k] + (-p0[k] + p2[k]) * t + (2.0 * p0[k] - 5.0 * p1[k] + 4.0 * p2[k] - p3[k]) * t2 + (-p0[k] + 3.0 * p1[k] - 3.0 * p2[k] + p3[k]) * t3) for k in range(3)))
    return out


def _make_smooth_tube(name: str, ctrl: list[tuple[float, float, float]], radius: float, mat: Any, col: Any, parent: Any, n_pts: int = 52) -> Any:
    pts = _catmull_pts(ctrl, n_out=n_pts)
    curve = bpy.data.curves.new(name, type="CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.use_fill_caps = "3D", radius, 12, True
    curve.materials.append(mat); sp = curve.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for idx, p in enumerate(pts):
        sp.points[idx].co = (p[0], p[1], p[2], 1.0)
    return _link(col, bpy.data.objects.new(name, curve), parent)


def _build_military_pack_frame_and_fittings(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Rear steel M2 frame + top brass manifold fittings (lower regulator & cutaway dip-tube via hero_flame_pack_flow)."""
    px = C.PACK_X
    bm = bmesh.new()
    for x_rail in (px - 0.145, px + 0.145):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((x_rail, 0.125, 1.335)) @ Matrix.Diagonal((0.022, 0.020, 0.56, 1.0)))
    for z_bar in (1.055, 1.215, 1.485, 1.600):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((px, 0.118, z_bar)) @ Matrix.Diagonal((0.52, 0.020, 0.022, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((px, 0.032, 1.045)) @ Matrix.Diagonal((0.56, 0.16, 0.020, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0018, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mf = bpy.data.meshes.new("Pack_MilitaryFrame"); mf.materials.append(mats["tripod_steel"])
    bm.to_mesh(mf); bm.free(); _smooth(mf)
    frame_obj = _link(col, bpy.data.objects.new("Pack_MilitaryFrame", mf), parent)

    bm_h = bmesh.new()
    bmesh.ops.create_cube(bm_h, size=1.0, matrix=Matrix.Translation((px, 0.020, 1.565)) @ Matrix.Diagonal((0.044, 0.034, 0.034, 1.0)))
    for nx, ny, nz, rot_y in (
        (C.TANK_L_POS[0], 0.0, 1.662, 0.0), (C.TANK_R_POS[0], 0.0, 1.662, 0.0), (px - 0.032, 0.018, 1.565, 90.0),
        (px + 0.032, 0.018, 1.565, 90.0), (C.HOSE_START[0], C.HOSE_START[1], C.HOSE_START[2] + 0.010, 0.0),
        (C.TANK_L_POS[0], -0.012, 1.045, 0.0),
    ):
        bmesh.ops.create_cone(bm_h, cap_ends=True, segments=6, radius1=0.016, radius2=0.016, depth=0.020,
                              matrix=Matrix.Translation((nx, ny, nz)) @ Matrix.Rotation(math.radians(rot_y), 4, "Y"))
    bmesh.ops.create_cone(bm_h, cap_ends=True, segments=24, radius1=0.0185, radius2=0.0175, depth=0.026,
                          matrix=Matrix.Translation((C.HOSE_START[0], C.HOSE_START[1] - 0.002, C.HOSE_START[2] - 0.008)))
    bmesh.ops.create_cone(bm_h, cap_ends=True, segments=24, radius1=0.0185, radius2=0.0175, depth=0.026,
                          matrix=Matrix.Translation((C.HOSE_END[0] - 0.016, C.HOSE_END[1], C.HOSE_END[2])) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    mh = bpy.data.meshes.new("Pack_BrassManifoldFittings"); mh.materials.append(mats["brass_valve"])
    bm_h.to_mesh(mh); bm_h.free()
    fittings = _link(col, bpy.data.objects.new("Pack_BrassManifoldFittings", mh), parent)

    lower_reg = PF.build_lower_regulator_manifold(col, mats, parent)
    dip_flow = PF.build_cutaway_dip_tube_and_flow(col, mats, parent)
    return [frame_obj, fittings, *lower_reg, *dip_flow]


def _make_open_top_gel_column(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """96-segment optically smooth watertight honey-amber gel column + gentle curved concave meniscus (ZERO vertical seam!)."""
    gm = bpy.data.meshes.new("Pack_TankGelColumn"); gm.materials.append(mats["gel_fuel"])
    bm = bmesh.new(); r_gel, segs, rings, m_rings = C.TANK_R - 0.0102, 96, 20, 12
    grid = [[bm.verts.new((r_gel * math.cos(math.tau * s / segs), r_gel * math.sin(math.tau * s / segs), 0.968 * (ri / float(rings))))
             for s in range(segs)] for ri in range(rings + 1)]
    for rf, zf in ((0.996, 0.982), (0.986, 0.994), (0.968, 1.003), (0.942, 1.006)):
        grid.append([bm.verts.new((r_gel * rf * math.cos(math.tau * s / segs), r_gel * rf * math.sin(math.tau * s / segs), zf)) for s in range(segs)])
    for ri in range(len(grid) - 1):
        for s in range(segs):
            sn = (s + 1) % segs; bm.faces.new((grid[ri][s], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][s]))
    bot_c = bm.verts.new((0.0, 0.0, 0.0))
    for s in range(segs):
        sn = (s + 1) % segs; bm.faces.new((grid[0][sn], grid[0][s], bot_c))
    cap_rings = [grid[-1]]
    for mi in range(1, m_rings):
        u = 0.942 * (1.0 - mi / float(m_rings)); rr = r_gel * u; t_in = max(0.0, 1.0 - (u / 0.942) ** 2)
        dimple = -0.056 * (t_in ** 1.35) + 0.008 * math.sin(u * 14.0) * t_in
        row = []
        for s in range(segs):
            ang = math.tau * s / segs; vx, vy = rr * math.cos(ang), rr * math.sin(ang)
            wavy = 0.007 * (0.60 * math.sin(ang * 2.0 + u * 5.0) + 0.40 * math.cos(ang * 3.0 - u * 7.0)) * u * t_in
            row.append(bm.verts.new((vx, vy, 1.006 + dimple + wavy)))
        cap_rings.append(row)
    center = bm.verts.new((0.0, 0.0, 1.006 - 0.058))
    for mi in range(len(cap_rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs; bm.faces.new((cap_rings[mi][s], cap_rings[mi][sn], cap_rings[mi + 1][sn], cap_rings[mi + 1][s]))
    for s in range(segs):
        sn = (s + 1) % segs; bm.faces.new((cap_rings[-1][s], cap_rings[-1][sn], center))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(gm); bm.free(); _smooth(gm)
    gel_col = _link(col, bpy.data.objects.new("Pack_TankGelColumn", gm), parent)
    gel_col.location, gel_col.visible_shadow = (C.TANK_L_POS[0], C.TANK_L_POS[1], C.TANK_BOT_Z + 0.010), False
    for fi in sorted(set(range(1, C.TOTAL_FRAMES + 1, 8)) | {210, 348, 377, 420, 462, 620, 762, 840, 960, 1110, 1474, C.TOTAL_FRAMES}):
        gel_col.scale = (1.0, 1.0, max(0.06, C.tank_gel_level_z(float(fi)) - (C.TANK_BOT_Z + 0.010)))
        gel_col.keyframe_insert("scale", frame=fi)
    return gel_col


def build_flame_pack(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    root = local_roots.get("hero"); px = C.PACK_X
    near_tank = _make_m2_tank("Pack_NearFuelTank_Cutaway", C.TANK_L_POS, C.TANK_R, C.TANK_R - 0.0085, C.TANK_H, True, mats, col, root)
    sight_glass = PF.build_cutaway_sight_glass(C.TANK_L_POS, C.TANK_R - 0.0042, C.TANK_H, mats["cutaway_glass"], col, root)
    far_tank = _make_m2_tank("Pack_FarFuelTank_Military", C.TANK_R_POS, C.TANK_R, C.TANK_R - 0.0085, C.TANK_H, False, mats, col, root)
    n2_sphere = _make_nitrogen_sphere_cutaway("Pack_NitrogenSphere_Cutaway", C.N2_SPHERE_POS, C.N2_SPHERE_R, C.N2_SPHERE_R - 0.0085, mats["nitrogen_steel"], mats["tank_cut"], col, root)
    frame_parts = _build_military_pack_frame_and_fittings(col, mats, root)

    cm = bpy.data.meshes.new("Pack_N2SphereCore"); cm.materials.append(mats["n2_sphere_mist"])
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=C.N2_SPHERE_R - 0.016)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(cm); bm.free(); _smooth(cm)
    n2_core = _link(col, bpy.data.objects.new("Pack_N2SphereCore", cm), root)
    n2_core.location, n2_core.visible_shadow = C.N2_SPHERE_POS, False
    for fi in (1, 348, 462, 620, 960, C.TOTAL_FRAMES):
        n2_core.rotation_euler = (0.0, fi * 0.008, fi * 0.012); n2_core.keyframe_insert("rotation_euler", frame=fi)

    reg = _import_glb_baked("pressure_regulator_valve_real.glb", "Pack_RegulatorValve_GLB", (px, 0.020, C.N2_SPHERE_POS[2] + C.N2_SPHERE_R - 0.006), (0.85, 0.85, 0.85), (0.0, 0.0, 0.0), mats["brass_valve"], col, root)
    gauge = _import_glb_baked("pressure_gauge_real.glb", "Pack_PressureGauge_GLB", (px + 0.052, -0.052, 1.515), (1.35, 1.35, 1.35), (0.0, 0.0, 0.0), mats["brass_valve"], col, root)
    needle = PD.build_precision_gauge(col, mats, gauge, root)
    gel_col = _make_open_top_gel_column(col, mats, root)
    meniscus_info = PD.build_gel_meniscus_and_bubbles(col, mats, root)
    n2_streams = PD.build_n2_streamlines(col, mats, root) + PF.build_n2_pressure_chevrons(col, mats, root)
    zero_o2_seal = PD.build_zero_o2_seal(col, mats, root)

    _make_smooth_tube("Pack_N2Manifold_Near", [(-0.620, 0.020, 1.565), (-0.700, 0.010, 1.668), (-0.805, 0.0, 1.690), (-0.825, 0.0, 1.662)], 0.0085, mats["brass_valve"], col, root, n_pts=36)
    _make_smooth_tube("Pack_N2Manifold_Far", [(-0.620, 0.020, 1.565), (-0.540, 0.010, 1.668), (-0.435, 0.0, 1.690), (-0.415, 0.0, 1.662)], 0.0085, mats["brass_valve"], col, root, n_pts=36)
    _make_smooth_tube("Pack_FuelCrossPipe", [(C.TANK_L_POS[0], -0.012, 1.045), (-0.620, -0.012, 1.038), (C.TANK_R_POS[0], -0.012, 1.045)], 0.010, mats["brass_valve"], col, root, n_pts=24)
    hose = _make_smooth_tube(
        "Pack_FuelHose", [C.HOSE_START, (-0.395, -0.024, 0.965), (-0.285, -0.026, 0.945), (-0.155, -0.018, 1.035), (-0.065, -0.008, 1.195), (-0.015, -0.002, 1.252), C.HOSE_END],
        0.0145, mats["braided_hose"], col, root, n_pts=64,
    )
    brand = PD.build_curved_brand_plate(col, mats, root)
    print(f"[hero_flame_pack] Built 72-seg M2 tanks, seamless N2 bezel, lower manifold, cutaway dip-tube & {len(n2_streams)} N2 VFX.", flush=True)
    return {
        "root": root, "parts": [near_tank, sight_glass, far_tank, n2_sphere, *frame_parts], "near_tank": near_tank,
        "n2_sphere": n2_sphere, "gel_column": gel_col, "n2_arrows": n2_streams, "zero_o2_seal": zero_o2_seal,
        "gauge_needle": needle, "regulator": reg, "gauge": gauge, "hose": hose, "brand": brand, **meniscus_info,
    }
