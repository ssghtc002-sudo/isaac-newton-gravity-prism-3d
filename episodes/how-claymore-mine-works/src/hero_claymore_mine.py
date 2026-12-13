"""hero_claymore_mine.py — Arched M18A1 CNC Cutaway, Sturdy Legs, M57 Clacker & Twin Wire (<= 345 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import claymore_contract as C
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
_GLB_SHIFT, _M57_HINGE_LOCAL = Vector((-0.028, 0.0, 0.010)), Vector((-0.048, 0.0, 0.066))

def _import_glb(col: Any, filename: str) -> dict[str, Any]:
    before, out = set(bpy.data.objects.keys()), {}
    bpy.ops.import_scene.gltf(filepath=str(_ASSETS_DIR / filename))
    for name in sorted(set(bpy.data.objects.keys()) - before):
        obj = bpy.data.objects[name]
        for c in list(obj.users_collection): c.objects.unlink(obj)
        col.objects.link(obj); out[obj.name] = obj
    return out

def _set_smooth(obj: Any) -> None:
    if obj.type == "MESH" and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons)); obj.data.update()

def _assign_mat(obj: Any, mat: Any) -> None:
    if obj is None or obj.type != "MESH" or mat is None: return
    if not obj.data.materials: obj.data.materials.append(mat)
    else: [obj.data.materials.__setitem__(i, mat) for i in range(len(obj.data.materials))]

def _mesh_obj(name: str, bm: Any, col: Any, mats: list[Any], parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    for m in [m for m in mats if m is not None]: me.materials.append(m)
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.location, obj.parent = loc, parent; col.objects.link(obj)
    if smooth: _set_smooth(obj)
    return obj

def _arc_x(y: float) -> float: return -(y * y) / (2.0 * C.MINE_CURVE_R_M)
def _arch_dz(y: float) -> float: return 0.0095 * (max(0.0, 1.0 - (y / 0.1075) ** 2) ** 1.15)

def _add_curved_prism(bm: Any, y0: float, y1: float, z0: float, z1: float, x_back: float, x_front: float, ny: int = 36, nz: int = 10, cut_top: bool = False, cut_bottom: bool = False, cut_front: bool = False, cut_sides: bool = False, arch_top: bool = False, arch_bot: bool = False) -> None:
    gf, gb = [], []
    for iy in range(ny + 1):
        y = y0 + (y1 - y0) * (iy / float(ny)); ax = _arc_x(y)
        zb, zt = z0 + (_arch_dz(y) if arch_bot else 0.0), z1 + (_arch_dz(y) if arch_top else 0.0)
        cf, cb = [], []
        for iz in range(nz + 1):
            z = zb + (zt - zb) * (iz / float(nz))
            cf.append(bm.verts.new((x_front + ax, y, z))); cb.append(bm.verts.new((x_back + ax, y, z)))
        gf.append(cf); gb.append(cb)
    for iy in range(ny):
        for iz in range(nz):
            bm.faces.new((gf[iy][iz], gf[iy + 1][iz], gf[iy + 1][iz + 1], gf[iy][iz + 1])).material_index = 1 if cut_front else 0
            bm.faces.new((gb[iy + 1][iz], gb[iy][iz], gb[iy][iz + 1], gb[iy + 1][iz + 1])).material_index = 0
        bm.faces.new((gb[iy][nz], gb[iy + 1][nz], gf[iy + 1][nz], gf[iy][nz])).material_index = 1 if cut_top else 0
        bm.faces.new((gf[iy][0], gf[iy + 1][0], gb[iy + 1][0], gb[iy][0])).material_index = 1 if cut_bottom else 0
    for iz in range(nz):
        bm.faces.new((gb[0][iz], gf[0][iz], gf[0][iz + 1], gb[0][iz + 1])).material_index = 1 if cut_sides else 0
        bm.faces.new((gf[ny][iz], gb[ny][iz], gb[ny][iz + 1], gf[ny][iz + 1])).material_index = 1 if cut_sides else 0

def _bevel_and_obj(name: str, bm: Any, col: Any, mats: list[Any], parent: Any, bevel_m: float = 0.0, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if bevel_m > 0.0:
        sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.65]
        if sharp: bmesh.ops.bevel(bm, geom=sharp, offset=bevel_m, segments=2, affect="EDGES", clamp_overlap=True, material=1)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _mesh_obj(name, bm, col, mats, parent=parent, loc=loc, smooth=True)

def _build_curved_block(name: str, y0: float, y1: float, z0: float, z1: float, x_back: float, x_front: float, col: Any, outer_mat: Any, cut_mat: Any, parent: Any, ny: int = 36, nz: int = 10, cut_top: bool = False, cut_bottom: bool = False, cut_front: bool = False, cut_sides: bool = False, arch_top: bool = False, arch_bot: bool = False, bevel_m: float = 0.0) -> Any:
    bm = bmesh.new(); _add_curved_prism(bm, y0, y1, z0, z1, x_back, x_front, ny, nz, cut_top, cut_bottom, cut_front, cut_sides, arch_top, arch_bot)
    return _bevel_and_obj(name, bm, col, [outer_mat, cut_mat], parent, bevel_m=bevel_m)


def _build_m57_clacker(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Import articulated M57 firing clacker rotated +16deg toward camera on Frame 1 & animate double-click squeeze."""
    clacker_root = bpy.data.objects.new("M57_Clacker_Root", None)
    clacker_root.location, clacker_root.parent = (C.CLACKER_POS[0] + 0.007, C.CLACKER_POS[1], C.CLACKER_POS[2] - 0.048), root
    col.objects.link(clacker_root)
    imported = _import_glb(col, "m57_firing_clacker.glb")
    body, lever = imported.get("M57_ClackerBody"), imported.get("M57_SqueezeLever")
    mat_clacker = mats.get("clacker_olive", mats.get("claymore_olive"))
    if body is not None: body.parent = clacker_root; _assign_mat(body, mat_clacker); _set_smooth(body)
    pivot = bpy.data.objects.new("M57_Lever_Pivot", None); pivot.location, pivot.parent = _M57_HINGE_LOCAL, clacker_root; col.objects.link(pivot)
    if lever is not None: lever.parent, lever.location = pivot, -_M57_HINGE_LOCAL; _assign_mat(lever, mat_clacker); _set_smooth(lever)
    bm, bm_rib = bmesh.new(), bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.0032, radius2=0.0032, depth=0.038, matrix=Matrix.Translation(_M57_HINGE_LOCAL) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.0045, radius2=0.0042, depth=0.014, matrix=Matrix.Translation((0.053, 0.0, 0.044)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    for fx, fz in ((-0.040, 0.014), (0.038, 0.014), (-0.040, 0.054), (0.038, 0.054)):
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.0026, radius2=0.0026, depth=0.041, matrix=Matrix.Translation((fx, 0.0, fz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    for sy in (-0.0215, 0.0215):
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.0012, radius2=0.0012, depth=0.036, matrix=Matrix.Translation((-0.052, sy, 0.036)) @ Matrix.Rotation(math.radians(-16.0), 4, "Y"))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.0013, radius2=0.0013, depth=0.044, matrix=Matrix.Translation((-0.057, 0.0, 0.019)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    _mesh_obj("M57_Hardware_Pins", bm, col, [mats.get("steel_ball")], parent=clacker_root)
    for rx in (-0.032, -0.022, -0.012, -0.002, 0.008, 0.018, 0.028):
        for sy in (-0.0196, 0.0196):
            bmesh.ops.create_cube(bm_rib, size=1.0, matrix=Matrix.Translation((rx, sy, 0.033)) @ Matrix.Diagonal((0.0026, 0.0022, 0.038, 1.0)))
    bmesh.ops.create_cube(bm_rib, size=1.0, matrix=Matrix.Translation((0.055, 0.0, 0.024)) @ Matrix.Rotation(math.radians(32.0), 4, "Y") @ Matrix.Diagonal((0.004, 0.015, 0.018, 1.0)))
    _mesh_obj("M57_GripRibs_DustCover", bm_rib, col, [mat_clacker], parent=clacker_root, smooth=False)
    kfs, base_z = sorted(set(range(1, 210, 3)) | set(range(68, 94)) | {1, 18, 74, 84, 126, 185, C.TOTAL_FRAMES}), clacker_root.location.z
    for f in kfs:
        prog = C.clacker_squeeze_progress(float(f))
        imp1 = SA.recoil_impulse(float(f - C.EV["clacker_click_1"]), peak_frame=2.0, settle_frames=9.0, back_overshoot=0.12)
        imp2 = SA.recoil_impulse(float(f - C.EV["clacker_click_2"]), peak_frame=2.0, settle_frames=12.0, back_overshoot=0.18)
        pivot.rotation_euler = Euler((0.0, math.radians(23.5 * prog + 1.2 * imp2), 0.0), "XYZ"); pivot.keyframe_insert("rotation_euler", frame=f)
        clacker_root.location.z = base_z - 0.0018 * imp1 - 0.0032 * imp2
        clacker_root.rotation_euler = Euler((math.radians(-4.0), math.radians(-1.4 * imp2), math.radians(16.0)), "XYZ")
        clacker_root.keyframe_insert("location", frame=f); clacker_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp((pivot, clacker_root), interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"root": clacker_root, "body": body, "lever": lever, "pivot": pivot}


def _build_firing_wire(col: Any, mats: dict[str, Any], root: Any) -> list[Any]:
    """Twin olive-drab conductors intact f=1..984, cleanly severed & draped onto scorched crater rim at f=985."""
    wire_mat, wires = mats.get("firing_wire", mats.get("claymore_olive")), []
    for idx, dy in enumerate((-0.0029, 0.0029)):
        for tag, pts, vis_win in (
            (f"Claymore_FiringWire_{idx}", list(C.WIRE_WAYPOINTS), [(1, 984)]),
            (f"Claymore_FiringWire_Severed_{idx}", list(C.WIRE_WAYPOINTS[:11]) + [
                (-0.420, -0.102 + dy * 4.0, 0.007), (-0.365, -0.118 + dy * 12.0, 0.011),
                (-0.315 + idx * 0.025, -0.138 + idx * 0.072, 0.009),
            ], [(985, C.TOTAL_FRAMES)]),
        ):
            cdata = bpy.data.curves.new(tag, "CURVE")
            cdata.dimensions, cdata.bevel_depth, cdata.bevel_resolution, cdata.resolution_u = "3D", 0.0019, 5, 24
            cdata.materials.append(wire_mat)
            sp = cdata.splines.new("NURBS"); sp.points.add(len(pts) - 1)
            for i, p in enumerate(pts):
                ky = 0.011 * math.sin(i * 1.65 + 0.4) if 5 <= i <= 10 else 0.0
                kz = 0.0025 * (0.5 + 0.5 * math.cos(i * 2.1)) if 5 <= i <= 10 else 0.0
                sp.points[i].co = (p[0], p[1] + dy + ky, p[2] + kz, 1.0)
            sp.use_endpoint_u, sp.order_u = True, 3
            wobj = bpy.data.objects.new(tag, cdata); wobj.parent = root; col.objects.link(wobj)
            SA.keyframe_visibility(wobj, vis_win, total_frames=C.TOTAL_FRAMES)
            wires.append(wobj)
    return wires


def _build_embossed_brand(col: Any, mats: dict[str, Any], parent: Any, casing: Any) -> Any:
    """2-line 3D embossed 'FRONT TOWARD ENEMY' + 'GOYAL S MO' shifted 5-6mm below ridge, proud +1.4mm along local surface normal."""
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
    bvh = None
    if casing is not None and casing.type == "MESH":
        bm_c = bmesh.new(); bm_c.from_mesh(casing.data)
        for v in bm_c.verts: v.co = v.co + _GLB_SHIFT
        bm_c.faces.ensure_lookup_table(); bvh = BVHTree.FromBMesh(bm_c); bm_c.free()
    bm_all = bmesh.new()
    specs = ((C.BRAND_LINE_1, 0.1510, 0.0080, 1.15, 1.38), (C.BRAND_LINE_2, 0.1370, 0.0070, 1.38, 1.88))
    for idx, (txt, z_line, sz, sp_c, sp_w) in enumerate(specs):
        fdata = bpy.data.curves.new(f"Claymore_Brand_Font_{idx}", "FONT")
        fdata.body, fdata.size, fdata.extrude = txt, sz, 0.00080
        fdata.bevel_depth, fdata.bevel_resolution = 0.00014, 2
        fdata.align_x, fdata.align_y, fdata.space_character, fdata.space_word = "CENTER", "CENTER", sp_c, sp_w
        fobj = bpy.data.objects.new(f"Claymore_Brand_Tmp_{idx}", fdata)
        col.objects.link(fobj); bpy.context.view_layer.update()
        tmp_mesh = bpy.data.meshes.new_from_object(fobj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bm = bmesh.new(); bm.from_mesh(tmp_mesh)
        bpy.data.meshes.remove(tmp_mesh); bpy.data.objects.remove(fobj, do_unlink=True); bpy.data.curves.remove(fdata)
        for v in bm.verts:
            ty, tz, tx = float(v.co.x), float(v.co.y), float(v.co.z)
            qz = z_line + tz * 0.86
            hit = bvh.ray_cast(Vector((0.06, ty, qz)), Vector((-1.0, 0.0, 0.0))) if bvh is not None else (None, None, None, None)
            if hit[0] is not None and hit[1] is not None:
                v.co = hit[0] + hit[1].normalized() * (0.00072 + tx)
            else:
                v.co = Vector((0.005 + _arc_x(ty) + 0.00072 + tx, ty, qz))
        me_t = bpy.data.meshes.new(f"_tmp_b_{idx}"); bm.to_mesh(me_t); bm.free()
        bm_all.from_mesh(me_t); bpy.data.meshes.remove(me_t)
    bmesh.ops.recalc_face_normals(bm_all, faces=bm_all.faces)
    return _mesh_obj("Claymore_Brand_Embossed", bm_all, col, [mats.get("stencil_brand")], parent=parent, smooth=False)


def _build_blasting_cap(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Recessed M4 copper blasting cap seated inside drilled top detonator well plunging into C-4 slab (`x_max <= +0.001m`)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.0030, radius2=0.0030, depth=0.038, matrix=Matrix.Translation((0.0, 0.0, -0.017)))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.0044, radius2=0.0040, depth=0.007, matrix=Matrix.Translation((0.0, 0.0, 0.0035)))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.0049, radius2=0.0045, depth=0.0035, matrix=Matrix.Translation((0.0, 0.0, -0.0005)))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.0032, radius2=0.0024, depth=0.0065, matrix=Matrix.Translation((0.0, 0.0, 0.0090)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cap = _mesh_obj("Claymore_M4_BlastingCap", bm, col, [mats.get("blasting_cap")], parent=parent, loc=C.CAP_POS)
    cap.rotation_euler = Euler((math.radians(-10.0), math.radians(8.0), 0.0), "XYZ")
    return cap


def _keyframe_ordnance_shaders(mats: dict[str, Any]) -> None:
    """Keyframe Cap_Heat_Glow, matte C4_Glow=0.0, and high-energy amber-gold C-4 ShockRing (`Em=34`)."""
    specs = (
        ("blasting_cap", "Cap_Heat_Glow", ((1, 0.0), (319, 0.0), (324, 15.0), (332, 8.0), (360, 1.2), (395, 0.0), (522, 0.0), (528, 12.0), (548, 5.5), (590, 2.0), (760, 0.0))),
        ("c4_putty", "C4_Glow", ((1, 0.0), (528, 0.0), (780, 0.0))),
        ("c4_shock_ring", "Shock_Radius", ((1, 0.004), (528, 0.006), (558, 0.028), (590, 0.054), (638, 0.108), (690, 0.188), (750, 0.238))),
        ("c4_shock_ring", "Shock_Ring_Strength", ((1, 0.0), (527, 0.0), (532, 34.0), (590, 34.0), (675, 22.0), (710, 7.5), (745, 0.0))),
    )
    for m_key, n_name, keys in specs:
        m = mats.get(m_key)
        if m and m.node_tree and n_name in m.node_tree.nodes:
            nd = m.node_tree.nodes[n_name].outputs[0]
            for f, val in keys:
                nd.default_value = float(val); nd.keyframe_insert("default_value", frame=f)


def _build_cnc_cutaway_and_internals(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """1:1 dark OD-drab cutaway silhouette matching intact M18A1 GLB + integrated drilled detonator well & C-4/ball layers."""
    m_olive, m_cut = mats.get("claymore_olive"), mats.get("claymore_cut", mats.get("claymore_olive"))
    m_c4, m_ring, bev = mats.get("c4_putty"), mats.get("c4_shock_ring", mats.get("c4_detonation")), 0.0014

    bm_rw = bmesh.new()
    _add_curved_prism(bm_rw, -0.1080, 0.1080, 0.1055, 0.1915, -0.0240, -0.0180, ny=44, nz=10, cut_top=True, cut_sides=True, arch_top=True)
    # Integrated top peep-sight ridge + twin canted detonator well bosses attached solidly to rear wall (NO floating nubs!)
    _add_curved_prism(bm_rw, -0.014, 0.014, 0.1905, 0.1985, -0.0210, -0.0080, ny=8, nz=3, arch_top=True)
    for sy, open_bore in ((-0.051, True), (0.051, False)):
        m_w = Matrix.Translation((-0.0085, sy, 0.1915)) @ Euler((math.radians(-10.0 if sy < 0 else 10.0), math.radians(8.0), 0.0), "XYZ").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_rw, cap_ends=True, cap_tris=False, segments=20, radius1=0.0072, radius2=0.0066, depth=0.013, matrix=m_w)
        if open_bore:
            bmesh.ops.create_cone(bm_rw, cap_ends=True, cap_tris=False, segments=18, radius1=0.0046, radius2=0.0046, depth=0.016, matrix=m_w @ Matrix.Translation((0.0, 0.0, -0.010)))
    cnc_rear = _bevel_and_obj("Claymore_CNC_RearWall", bm_rw, col, [m_olive, m_cut], parent, bevel_m=bev)

    bm_lo = bmesh.new()
    for args in (
        (-0.1080, 0.1080, 0.0990, 0.1060, -0.0240, 0.0190, 44, 4, True, False, True, False, False, False),
        (0.1025, 0.1080, 0.1060, 0.1915, -0.0180, 0.0190, 6, 10, True, False, True, False, True, False),
        (-0.1080, -0.1025, 0.1060, 0.1915, -0.0180, 0.0018, 6, 10, True, False, True, False, True, False),
    ):
        _add_curved_prism(bm_lo, *args)
    cnc_lower = _bevel_and_obj("Claymore_CNC_LowerCradle", bm_lo, col, [m_olive, m_cut], parent, bevel_m=bev)

    bm_lid = bmesh.new()
    _add_curved_prism(bm_lid, -0.1019, 0.1019, 0.1390, 0.1874, 0.0155, 0.0190, 44, 8, cut_bottom=True, cut_sides=True, arch_top=True)
    _add_curved_prism(bm_lid, -0.1019, 0.1019, 0.1880, 0.1915, -0.0180, 0.0190, 44, 4, cut_bottom=True, cut_sides=True, arch_top=True, arch_bot=True)
    cnc_lid = _bevel_and_obj("Claymore_CNC_UpperLid", bm_lid, col, [m_olive, m_cut], parent, bevel_m=bev)

    c4_slab = _build_curved_block("Claymore_C4_Slab_680g", -0.1015, 0.1015, 0.1065, 0.1855, -0.0176, 0.0012, col, m_c4, m_c4, parent, ny=48, nz=14, arch_top=True)
    # Recessed dark epoxy matrix bed tucked behind the 700 gleaming steel balls
    bm_bed = bmesh.new()
    _add_curved_prism(bm_bed, 0.0005, 0.1010, 0.1070, 0.1845, 0.0018, 0.0124, 24, 10, cut_sides=True, cut_top=True, arch_top=True)
    _add_curved_prism(bm_bed, -0.1010, 0.0000, 0.1070, 0.1375, 0.0018, 0.0124, 24, 5, cut_top=True, cut_sides=True)
    ball_bed = _bevel_and_obj("Claymore_BallMatrix_Bed", bm_bed, col, [m_cut, m_cut], parent)

    bm_sr, ny_s, nz_s = bmesh.new(), 48, 16
    grid = [
        [bm_sr.verts.new((0.0021 + _arc_x(-0.1005 + 0.2010 * iy / ny_s), -0.1005 + 0.2010 * iy / ny_s, 0.1075 + (0.1848 + _arch_dz(-0.1005 + 0.2010 * iy / ny_s) - 0.1075) * iz / nz_s)) for iz in range(nz_s + 1)]
        for iy in range(ny_s + 1)
    ]
    for iy in range(ny_s):
        for iz in range(nz_s):
            bm_sr.faces.new((grid[iy][iz], grid[iy + 1][iz], grid[iy + 1][iz + 1], grid[iy][iz + 1]))
    bmesh.ops.recalc_face_normals(bm_sr, faces=bm_sr.faces)
    c4_wave = _mesh_obj("Claymore_C4_ShockRing", bm_sr, col, [m_ring], parent=parent, smooth=True)
    c4_wave.visible_shadow = False

    for f in sorted(set(range(474, 524, 2)) | set(range(898, 932, 2)) | {1, 474, 514, 522, 900, 904, 930, C.TOTAL_FRAMES}):
        u = C.cutaway_open_progress(float(f))
        cnc_lid.location = (0.050 * u, 0.060 * u, 0.380 * u)
        cnc_lid.rotation_euler = Euler((math.radians(14.0 * u), math.radians(-10.0 * u), 0.0), "XYZ")
        cnc_lid.keyframe_insert("location", frame=f); cnc_lid.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(cnc_lid, interp="BEZIER", handle_type="AUTO_CLAMPED")

    _keyframe_ordnance_shaders(mats)
    for obj, win in ((cnc_rear, [(475, 929)]), (cnc_lower, [(475, 929)]), (cnc_lid, [(475, 514), (904, 929)]),
                     (c4_slab, [(475, 929)]), (ball_bed, [(475, 929)]), (c4_wave, [(528, 745)])):
        SA.keyframe_visibility(obj, win, total_frames=C.TOTAL_FRAMES)
    return {"cnc_rear": cnc_rear, "cnc_lower": cnc_lower, "cnc_lid": cnc_lid, "c4_slab": c4_slab, "ball_bed": ball_bed, "c4_wave": c4_wave}


def _make_scorchable_leg_mat(base_steel: Any) -> Any:
    """Matte dark parkerized stamped steel (`(0.07,0.08,0.07)`, `Rough 0.38..0.50`) + `CONSTANT` f=985 blast scorch."""
    mat = base_steel.copy(); mat.name = "Mat_Claymore_ScissorLegs"
    nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None: return mat
    for k, v in (("Coat Weight", 0.0), ("Specular IOR Level", 0.36), ("Anisotropic", 0.22)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    if bsdf.inputs["Metallic"].is_linked and bsdf.inputs["Metallic"].links[0].from_node.type == "MAP_RANGE":
        m_mr = bsdf.inputs["Metallic"].links[0].from_node
        m_mr.inputs["To Min"].default_value, m_mr.inputs["To Max"].default_value = 0.78, 0.88
    else:
        bsdf.inputs["Metallic"].default_value = 0.86
    sv = nt.nodes.new("ShaderNodeValue"); sv.name, sv.outputs[0].default_value = "Leg_Scorch", 0.0
    for f, v in ((1, 0.0), (984, 0.0), (985, 1.0), (C.TOTAL_FRAMES, 1.0)):
        sv.outputs[0].default_value = v; sv.outputs[0].keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(nt, interp="CONSTANT", frames=(984,))
    if bsdf.inputs["Base Color"].is_linked:
        lk = bsdf.inputs["Base Color"].links[0]; src = lk.from_socket
        if lk.from_node.type == "MIX" and lk.from_node.blend_type == "MULTIPLY":
            lk.from_node.inputs[7].default_value = (0.07, 0.08, 0.07, 1.0)
        nt.links.remove(lk)
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.inputs[7].default_value = "RGBA", (0.022, 0.019, 0.016, 1.0)
        nt.links.new(sv.outputs[0], mx.inputs[0]); nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    if bsdf.inputs["Roughness"].is_linked:
        rlk = bsdf.inputs["Roughness"].links[0]; rsrc = rlk.from_socket
        if rlk.from_node.type == "MAP_RANGE":
            rlk.from_node.inputs["To Min"].default_value, rlk.from_node.inputs["To Max"].default_value = 0.38, 0.50
        nt.links.remove(rlk)
        mr = nt.nodes.new("ShaderNodeMix"); mr.data_type, mr.inputs[3].default_value = "FLOAT", 0.88
        nt.links.new(sv.outputs[0], mr.inputs[0]); nt.links.new(rsrc, mr.inputs[2]); nt.links.new(mr.outputs[0], bsdf.inputs["Roughness"])
    return mat


def _build_stamped_scissor_legs(col: Any, leg_mat: Any, parent: Any) -> Any:
    """Flat folded stamped steel M18A1 scissor-strap legs with riveted U-brackets & blast-bent f=985 stakes."""
    bm = bmesh.new()
    for ys in (-0.056, 0.056):
        xb = _arc_x(ys) - 0.004
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((xb, ys, 0.1025)) @ Matrix.Diagonal((0.022, 0.016, 0.0055, 1.0)))
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.0026, radius2=0.0026, depth=0.017,
                              matrix=Matrix.Translation((xb, ys, 0.098)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
        for side_i, (s_x, y_off) in enumerate(((-1.0, -0.0042), (1.0, 0.0042))):
            p_top, p_bot = Vector((xb + s_x * 0.003, ys + y_off, 0.098)), Vector((xb + s_x * 0.052, ys + y_off + (0.010 if ys > 0 else -0.010), -0.005))
            dv = p_bot - p_top
            m_leg = Matrix.Translation((p_top + p_bot) * 0.5) @ dv.normalized().to_track_quat("-Z", "X").to_matrix().to_4x4()
            bmesh.ops.create_cube(bm, size=1.0, matrix=m_leg @ Matrix.Diagonal((0.0085, 0.0020, dv.length, 1.0)))
            bmesh.ops.create_cube(bm, size=1.0, matrix=m_leg @ Matrix.Translation((0.0, (0.0014 if side_i == 0 else -0.0014), 0.0)) @ Matrix.Diagonal((0.0028, 0.0016, dv.length * 0.90, 1.0)))
    legs = _bevel_and_obj("M18A1_StampedScissorLegs", bm, col, [leg_mat, leg_mat], parent, bevel_m=0.0004)
    legs.rotation_euler, legs.scale = Euler((0.0, 0.0, 0.0), "XYZ"), (1.0, 1.0, 1.0)
    legs.keyframe_insert("rotation_euler", frame=984); legs.keyframe_insert("scale", frame=984)
    legs.rotation_euler, legs.scale = Euler((math.radians(14.0), math.radians(-24.0), math.radians(10.0)), "XYZ"), (1.14, 1.10, 0.94)
    legs.keyframe_insert("rotation_euler", frame=985); legs.keyframe_insert("scale", frame=985)
    SA.set_fcurve_interp(legs, interp="CONSTANT", frames=(984,))
    return legs


def build_hero_claymore_mine(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble rotated M57 clacker, intact+severed twin wire, M18A1 casing, normal-projected brand & 1:1 cutaway."""
    stage_root, mine_root = local_roots.get("stage"), local_roots.get("mine") or local_roots.get("stage")
    clacker_info, wires = _build_m57_clacker(col, mats, stage_root), _build_firing_wire(col, mats, stage_root)
    imported = _import_glb(col, "m18a1_claymore_mine.glb")
    casing, embossed_orig = imported.get("M18A1_CasingBody"), imported.get("M18A1_EmbossedText")
    legs_glb, wells = imported.get("M18A1_ScissorLegs"), imported.get("M18A1_TopWellsSight")

    for part in (casing, wells):
        if part is not None:
            part.parent, part.location = mine_root, _GLB_SHIFT
            _assign_mat(part, mats.get("claymore_olive")); _set_smooth(part)
    for hidden_p in (embossed_orig, legs_glb):
        if hidden_p is not None:
            hidden_p.parent, hidden_p.hide_render, hidden_p.hide_viewport = mine_root, True, True
    legs = _build_stamped_scissor_legs(col, _make_scorchable_leg_mat(mats.get("steel_ball")), mine_root)
    brand, cap = _build_embossed_brand(col, mats, mine_root, casing), _build_blasting_cap(col, mats, mine_root)
    cutaway = _build_cnc_cutaway_and_internals(col, mats, mine_root)
    for obj, win in ((casing, [(1, 474), (930, 984)]), (brand, [(1, 474), (930, 984)]), (wells, [(1, 474), (930, 984)]), (cap, [(1, 984)])):
        if obj is not None:
            SA.keyframe_visibility(obj, win, total_frames=C.TOTAL_FRAMES)
    return {"clacker": clacker_info, "wires": wires, "casing": casing, "wells": wells, "legs": legs, "brand": brand, "blasting_cap": cap, "cutaway": cutaway}
