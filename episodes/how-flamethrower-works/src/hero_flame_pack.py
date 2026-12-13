"""hero_flame_pack.py — Matching M2A1-7 Twin-Tank Cutaway Backpack, Rear Frame, N2 Cradle, Dip-Tube & Braided Hose (<= 340 lines)."""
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


def _smooth(mesh: Any) -> None:
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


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
) -> None:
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
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs if full else si + 1
            bm.faces.new((go[ri][si], go[ri][sn], go[ri + 1][sn], go[ri + 1][si])).material_index = 0
            bm.faces.new((gi[ri][sn], gi[ri][si], gi[ri + 1][si], gi[ri + 1][sn])).material_index = 0
        if not full:
            bm.faces.new((gi[ri][0], go[ri][0], go[ri + 1][0], gi[ri + 1][0])).material_index = 1
            bm.faces.new((go[ri][segs], gi[ri][segs], gi[ri + 1][segs], go[ri + 1][segs])).material_index = 1
    rim_idx = 0 if full else 1
    for si in range(segs):
        sn = (si + 1) % segs if full else si + 1
        bm.faces.new((go[0][si], gi[0][si], gi[0][sn], go[0][sn])).material_index = rim_idx
        bm.faces.new((gi[rings][si], go[rings][si], go[rings][sn], gi[rings][sn])).material_index = rim_idx


def _make_m2_tank(
    name: str, pos: tuple[float, float, float], r_out: float, r_in: float, height: float,
    cutaway: bool, mats: dict[str, Any], col: Any, parent: Any | None = None,
) -> Any:
    mesh = bpy.data.meshes.new(name)
    for k in ("tank_olive", "tank_cut", "wand_gunmetal", "brass_valve"):
        mesh.materials.append(mats[k])
    bm = bmesh.new()
    cx, cy, cz = pos
    z0, z1 = cz - 0.5 * height, cz + 0.5 * height
    cut_z0, cut_z1 = z0 + 0.048, z1 - 0.068
    if cutaway:
        _add_cyl_shell(bm, cx, cy, z0, cut_z0, r_out, r_in, 0.0, 360.0, 48, 3)
        _add_cyl_shell(bm, cx, cy, cut_z0, cut_z1, r_out, r_in, -32.0, 212.0, 44, 14)
        _add_cyl_shell(bm, cx, cy, cut_z1, z1, r_out, r_in, 0.0, 360.0, 48, 5)
    else:
        _add_cyl_shell(bm, cx, cy, z0, z1, r_out, r_in, 0.0, 360.0, 48, 16)
    for z_end, sign in ((z0, -1.0), (z1, 1.0)):
        old_f = set(bm.faces)
        res = bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=16, radius=r_out)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in old_f and f.calc_center_median().z * sign < 0.0], context="FACES")
        for v in [v for v in res["verts"] if v.is_valid]:
            v.co = Vector((cx + v.co.x, cy + v.co.y, z_end + v.co.z * 0.42))
            for f in v.link_faces:
                f.material_index = 0
        _add_cyl_shell(bm, cx, cy, z_end - 0.004, z_end + 0.004, r_out + 0.0022, r_out - 0.001, 0.0, 360.0, 48, 1)
    a_band = (-28.0, 208.0) if cutaway else (0.0, 360.0)
    for zb in (z0 + 0.145, z1 - 0.145):
        old_f = set(bm.faces)
        _add_cyl_shell(bm, cx, cy, zb - 0.011, zb + 0.011, r_out + 0.0038, r_out - 0.0004, a_band[0], a_band[1], 44, 1)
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
    return _link(col, bpy.data.objects.new(name, mesh), parent)


def _make_nitrogen_sphere_cutaway(name: str, pos: tuple[float, float, float], r_out: float, r_in: float, mat_outer: Any, mat_cut: Any, col: Any, parent: Any | None = None) -> Any:
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat_outer); mesh.materials.append(mat_cut)
    bm = bmesh.new(); cx, cy, cz = pos
    u_segs, v_segs = 48, 24
    a0, a1 = math.radians(-30.0), math.radians(210.0)
    go, gi = [], []
    for vi in range(v_segs + 1):
        phi = -0.47 * math.pi + 0.94 * math.pi * (vi / float(v_segs))
        cp, sp = math.cos(phi), math.sin(phi)
        ro, r_i = [], []
        for ui in range(u_segs + 1):
            ang = a0 + (a1 - a0) * (ui / float(u_segs))
            ca, sa = math.cos(ang), math.sin(ang)
            ro.append(bm.verts.new((cx + r_out * cp * ca, cy + r_out * cp * sa, cz + r_out * sp)))
            r_i.append(bm.verts.new((cx + r_in * cp * ca, cy + r_in * cp * sa, cz + r_in * sp)))
        go.append(ro); gi.append(r_i)
    for vi in range(v_segs):
        for ui in range(u_segs):
            bm.faces.new((go[vi][ui], go[vi][ui + 1], go[vi + 1][ui + 1], go[vi + 1][ui])).material_index = 0
            bm.faces.new((gi[vi][ui + 1], gi[vi][ui], gi[vi + 1][ui], gi[vi + 1][ui + 1])).material_index = 0
        bm.faces.new((gi[vi][0], go[vi][0], go[vi + 1][0], gi[vi + 1][0])).material_index = 1
        bm.faces.new((go[vi][u_segs], gi[vi][u_segs], gi[vi + 1][u_segs], go[vi + 1][u_segs])).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh); bm.free(); _smooth(mesh)
    return _link(col, bpy.data.objects.new(name, mesh), parent)


def _catmull_pts(ctrl: list[tuple[float, float, float]], n_out: int = 56) -> list[tuple[float, float, float]]:
    out, m = [], len(ctrl) - 1
    for i in range(n_out + 1):
        s = (i / float(n_out)) * m
        seg = min(m - 1, int(s))
        t = s - seg; t2, t3 = t * t, t * t * t
        p0, p1, p2, p3 = ctrl[max(0, seg - 1)], ctrl[seg], ctrl[seg + 1], ctrl[min(m, seg + 2)]
        out.append(tuple(0.5 * (2.0 * p1[k] + (-p0[k] + p2[k]) * t + (2.0 * p0[k] - 5.0 * p1[k] + 4.0 * p2[k] - p3[k]) * t2 + (-p0[k] + 3.0 * p1[k] - 3.0 * p2[k] + p3[k]) * t3) for k in range(3)))
    return out


def _make_smooth_tube(name: str, ctrl: list[tuple[float, float, float]], radius: float, mat: Any, col: Any, parent: Any, n_pts: int = 52) -> Any:
    pts = _catmull_pts(ctrl, n_out=n_pts)
    curve = bpy.data.curves.new(name, type="CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.use_fill_caps = "3D", radius, 12, True
    curve.materials.append(mat)
    sp = curve.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for idx, p in enumerate(pts):
        sp.points[idx].co = (p[0], p[1], p[2], 1.0)
    return _link(col, bpy.data.objects.new(name, curve), parent)


def _build_military_pack_frame_and_fittings(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Rear steel M2 frame (`Y >= TANK_R + 0.020`, ZERO cutaway clipping!), cylindrical N2 cradle, brass fittings & dip-tube."""
    px = C.PACK_X
    bm = bmesh.new()
    for x_rail in (px - 0.145, px + 0.145):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((x_rail, 0.125, 1.335)) @ Matrix.Diagonal((0.022, 0.020, 0.56, 1.0)))
    for z_bar in (1.055, 1.215, 1.485, 1.600):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((px, 0.118, z_bar)) @ Matrix.Diagonal((0.52, 0.020, 0.022, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((px, 0.032, 1.045)) @ Matrix.Diagonal((0.56, 0.16, 0.020, 1.0)))
    # Authentic M2A1-7 cylindrical steel N2 pressure bottle lower housing & twin bolted steel cradle collars
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.044, radius2=0.044, depth=0.22, matrix=Matrix.Translation((px, 0.022, 1.195)))
    for zc in (1.135, 1.255):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.049, radius2=0.049, depth=0.016, matrix=Matrix.Translation((px, 0.022, zc)))
    for sx in (-0.056, 0.056):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((px + sx, 0.068, 1.195)) @ Matrix.Diagonal((0.016, 0.095, 0.25, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0018, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mf = bpy.data.meshes.new("Pack_MilitaryFrame"); mf.materials.append(mats["tripod_steel"])
    bm.to_mesh(mf); bm.free(); _smooth(mf)
    frame_obj = _link(col, bpy.data.objects.new("Pack_MilitaryFrame", mf), parent)

    bm_h = bmesh.new()
    bmesh.ops.create_cube(bm_h, size=1.0, matrix=Matrix.Translation((px, 0.020, 1.565)) @ Matrix.Diagonal((0.044, 0.034, 0.034, 1.0)))
    bmesh.ops.create_cube(bm_h, size=1.0, matrix=Matrix.Translation((px, 0.014, 1.072)) @ Matrix.Diagonal((0.062, 0.036, 0.032, 1.0)))
    for nx, ny, nz, rot_y in (
        (C.TANK_L_POS[0], 0.0, 1.662, 0.0), (C.TANK_R_POS[0], 0.0, 1.662, 0.0), (px - 0.032, 0.018, 1.565, 90.0),
        (px + 0.032, 0.018, 1.565, 90.0), (C.HOSE_START[0], C.HOSE_START[1], C.HOSE_START[2] + 0.010, 0.0),
        (C.TANK_L_POS[0], -0.012, 1.045, 0.0), (px, 0.014, 1.095, 0.0),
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

    # Consistent machined stainless-steel siphon dip-tube inside TANK_L across ALL frames (f=1..1680)
    bm_d = bmesh.new()
    tx, ty = C.TANK_L_POS[0] + 0.022, C.TANK_L_POS[1] + 0.026
    tube_h = (C.TANK_TOP_Z - 0.068) - (C.TANK_BOT_Z + 0.024)
    bmesh.ops.create_cone(bm_d, cap_ends=True, segments=20, radius1=0.0052, radius2=0.0052, depth=tube_h, matrix=Matrix.Translation((tx, ty, C.TANK_BOT_Z + 0.024 + 0.5 * tube_h)))
    bmesh.ops.create_cone(bm_d, cap_ends=True, segments=20, radius1=0.0085, radius2=0.0075, depth=0.014, matrix=Matrix.Translation((tx, ty, C.TANK_BOT_Z + 0.026)))
    md = bpy.data.meshes.new("Pack_StainlessSiphonTube"); md.materials.append(mats["tank_cut"])
    bm_d.to_mesh(md); bm_d.free(); _smooth(md)
    dip_tube = _link(col, bpy.data.objects.new("Pack_StainlessSiphonTube", md), parent)
    return [frame_obj, fittings, dip_tube]


def _make_open_top_gel_column(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Open-top cylindrical gel body (NO flat top cap!) so concave sculpted meniscus is 100% visible."""
    gm = bpy.data.meshes.new("Pack_TankGelColumn"); gm.materials.append(mats["gel_fuel"])
    bm = bmesh.new(); r_gel, segs, rings = C.TANK_R - 0.0105, 48, 12
    grid = [[bm.verts.new((r_gel * math.cos(math.tau * s / segs), r_gel * math.sin(math.tau * s / segs), ri / float(rings))) for s in range(segs)] for ri in range(rings + 1)]
    for ri in range(rings):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((grid[ri][s], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][s]))
    bm.faces.new(grid[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(gm); bm.free(); _smooth(gm)
    gel_col = _link(col, bpy.data.objects.new("Pack_TankGelColumn", gm), parent)
    gel_col.location, gel_col.visible_shadow = (C.TANK_L_POS[0], C.TANK_L_POS[1], C.TANK_BOT_Z + 0.010), False
    for fi in sorted(set(range(1, C.TOTAL_FRAMES + 1, 8)) | {210, 348, 377, 420, 462, 620, 762, 840, 960, 1110, 1474, C.TOTAL_FRAMES}):
        gel_col.scale = (1.0, 1.0, max(0.06, C.tank_gel_level_z(float(fi)) - (C.TANK_BOT_Z + 0.010)))
        gel_col.keyframe_insert("scale", frame=fi)
    return gel_col


def build_flame_pack(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    root = local_roots.get("hero"); px = C.PACK_X
    near_tank = _make_m2_tank("Pack_NearFuelTank_Cutaway", C.TANK_L_POS, C.TANK_R, C.TANK_R - 0.0085, C.TANK_H, True, mats, col, root)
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
    n2_streams = PD.build_n2_streamlines(col, mats, root)
    zero_o2_seal = PD.build_zero_o2_seal(col, mats, root)

    _make_smooth_tube("Pack_N2Manifold_Near", [(-0.620, 0.020, 1.565), (-0.700, 0.010, 1.668), (-0.805, 0.0, 1.690), (-0.825, 0.0, 1.662)], 0.0085, mats["brass_valve"], col, root, n_pts=36)
    _make_smooth_tube("Pack_N2Manifold_Far", [(-0.620, 0.020, 1.565), (-0.540, 0.010, 1.668), (-0.435, 0.0, 1.690), (-0.415, 0.0, 1.662)], 0.0085, mats["brass_valve"], col, root, n_pts=36)
    _make_smooth_tube("Pack_FuelCrossPipe", [(C.TANK_L_POS[0], -0.012, 1.045), (-0.620, -0.012, 1.038), (C.TANK_R_POS[0], -0.012, 1.045)], 0.010, mats["brass_valve"], col, root, n_pts=24)
    hose = _make_smooth_tube(
        "Pack_FuelHose", [C.HOSE_START, (-0.395, -0.024, 0.965), (-0.285, -0.026, 0.945), (-0.155, -0.018, 1.035), (-0.065, -0.008, 1.195), (-0.015, -0.002, 1.252), C.HOSE_END],
        0.0145, mats["braided_hose"], col, root, n_pts=64,
    )
    brand = PD.build_curved_brand_plate(col, mats, root)
    print(f"[hero_flame_pack] Built M2A1-7 twin tanks, rear frame, cylindrical N2 cradle, stainless dip-tube & {len(n2_streams)} N2 ribbons.", flush=True)
    return {
        "root": root, "parts": [near_tank, far_tank, n2_sphere, *frame_parts], "near_tank": near_tank,
        "n2_sphere": n2_sphere, "gel_column": gel_col, "n2_arrows": n2_streams, "zero_o2_seal": zero_o2_seal,
        "gauge_needle": needle, "regulator": reg, "gauge": gauge, "hose": hose, "brand": brand, **meniscus_info,
    }
