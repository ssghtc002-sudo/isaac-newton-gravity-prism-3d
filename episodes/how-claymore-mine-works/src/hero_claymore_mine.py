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

def _build_m57_clacker(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Import articulated M57 firing clacker clear of sleeve in Beat 1 (amber lever highlight) & resting on berm in Beat 4."""
    clacker_root = bpy.data.objects.new("M57_Clacker_Root", None)
    base_pos = (C.CLACKER_POS[0] + 0.032, C.CLACKER_POS[1] - 0.020, C.CLACKER_POS[2] - 0.038)
    clacker_root.location, clacker_root.parent = base_pos, root; col.objects.link(clacker_root)
    imp = _import_glb(col, "m57_firing_clacker.glb")
    body, lever = imp.get("M57_ClackerBody"), imp.get("M57_SqueezeLever")
    mat_cl, mat_lv = mats.get("clacker_olive", mats.get("claymore_olive")), mats.get("clacker_lever", mats.get("clacker_olive"))
    if body is not None: body.parent = clacker_root; _assign_mat(body, mat_cl); _set_smooth(body)
    pivot = bpy.data.objects.new("M57_Lever_Pivot", None); pivot.location, pivot.parent = _M57_HINGE_LOCAL, clacker_root; col.objects.link(pivot)
    if lever is not None: lever.parent, lever.location = pivot, -_M57_HINGE_LOCAL; _assign_mat(lever, mat_lv); _set_smooth(lever)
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
        for sy in (-0.0196, 0.0196): bmesh.ops.create_cube(bm_rib, size=1.0, matrix=Matrix.Translation((rx, sy, 0.033)) @ Matrix.Diagonal((0.0026, 0.0022, 0.038, 1.0)))
    bmesh.ops.create_cube(bm_rib, size=1.0, matrix=Matrix.Translation((0.055, 0.0, 0.024)) @ Matrix.Rotation(math.radians(32.0), 4, "Y") @ Matrix.Diagonal((0.004, 0.015, 0.018, 1.0)))
    _mesh_obj("M57_GripRibs_DustCover", bm_rib, col, [mat_cl], parent=clacker_root, smooth=False)
    kfs, b4_pos = sorted(set(range(1, 210, 3)) | set(range(68, 94)) | {1, 18, 74, 84, 126, 185, 1370, 1410, 1446, 1460, C.TOTAL_FRAMES}), (-3.250, -0.185, 1.032)
    for f in kfs:
        prog, peek = C.clacker_squeeze_progress(float(f)), C.smoothstep(1380.0, 1446.0, float(f))
        imp1 = SA.recoil_impulse(float(f - C.EV["clacker_click_1"]), peak_frame=2.0, settle_frames=9.0, back_overshoot=0.12)
        imp2 = SA.recoil_impulse(float(f - C.EV["clacker_click_2"]), peak_frame=2.0, settle_frames=12.0, back_overshoot=0.18)
        pivot.rotation_euler = Euler((0.0, math.radians(23.5 * prog + 1.2 * imp2), 0.0), "XYZ"); pivot.keyframe_insert("rotation_euler", frame=f)
        p_now = C.lerp3(base_pos, b4_pos, peek)
        clacker_root.location = (p_now[0], p_now[1], p_now[2] - 0.0018 * imp1 - 0.0032 * imp2)
        clacker_root.rotation_euler = Euler((math.radians(-6.0 + 8.0 * peek), math.radians(-1.4 * imp2 - 12.0 * peek), math.radians(32.0 - 4.0 * peek)), "XYZ")
        clacker_root.keyframe_insert("location", frame=f); clacker_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp((pivot, clacker_root), interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"root": clacker_root, "body": body, "lever": lever, "pivot": pivot}


def _build_firing_wire(col: Any, mats: dict[str, Any], root: Any) -> list[Any]:
    """Twin matte-black conductors looping UP into M4 cap well (f=1..984) & scorched frayed stub on crater rim (f=985+)."""
    wire_mat, brass_m, wires = mats.get("firing_wire", mats.get("claymore_olive")), mats.get("blasting_cap_brass", mats.get("steel_ball")), []
    for idx, dy in enumerate((-0.0029, 0.0029)):
        sev_pts = list(C.WIRE_WAYPOINTS[:14]) + [(-0.400, -0.130 + dy * 4.0, 0.012), (-0.285, -0.112 + dy * 12.0, 0.044), (-0.195 + idx * 0.026, -0.078 + idx * 0.048, 0.052 - idx * 0.006)]
        for tag, pts, vis_win in ((f"Claymore_FiringWire_{idx}", list(C.WIRE_WAYPOINTS), [(1, 984)]), (f"Claymore_FiringWire_Severed_{idx}", sev_pts, [(985, C.TOTAL_FRAMES)])):
            cdata = bpy.data.curves.new(tag, "CURVE")
            cdata.dimensions, cdata.bevel_depth, cdata.bevel_resolution, cdata.resolution_u = "3D", 0.0024, 6, 24
            cdata.materials.append(wire_mat)
            sp = cdata.splines.new("NURBS"); sp.points.add(len(pts) - 1)
            for i, p in enumerate(pts):
                ky = 0.011 * math.sin(i * 1.65 + 0.4) if 8 <= i <= 13 else 0.0
                kz = 0.0025 * (0.5 + 0.5 * math.cos(i * 2.1)) if 8 <= i <= 13 else 0.0
                sp.points[i].co = (p[0], p[1] + dy + ky, p[2] + kz, 1.0)
            sp.use_endpoint_u, sp.order_u = True, 3
            wobj = bpy.data.objects.new(tag, cdata); wobj.parent = root; col.objects.link(wobj)
            SA.keyframe_visibility(wobj, vis_win, total_frames=C.TOTAL_FRAMES); wires.append(wobj)
    bm_f = bmesh.new()
    for si, (ox, oy, oz) in enumerate(((-0.195, -0.078, 0.052), (-0.169, -0.030, 0.046))):
        for fi in range(7):
            ang_y, ang_z = (fi - 3.0) * 0.24 + si * 0.2, 0.30 * math.sin(fi * 1.6 + si) + 0.12
            dv = Vector((math.cos(ang_y), math.sin(ang_y), ang_z)).normalized()
            bmesh.ops.create_cone(bm_f, cap_ends=True, cap_tris=False, segments=6, radius1=0.0011, radius2=0.00025, depth=0.038, matrix=Matrix.Translation(Vector((ox, oy, oz)) + dv * 0.019) @ dv.to_track_quat("Z", "Y").to_matrix().to_4x4())
    fray = _mesh_obj("Claymore_FiringWire_FrayedStub", bm_f, col, [brass_m], parent=root)
    SA.keyframe_visibility(fray, [(985, 1244)], total_frames=C.TOTAL_FRAMES); wires.append(fray)
    return wires


def _build_embossed_brand(col: Any, mats: dict[str, Any], parent: Any, casing: Any) -> Any:
    """Crisp flat-profile neutral matte-stenciled 'FRONT TOWARD ENEMY' + 'GOYAL S MO' (LOCKED placement!)."""
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
    bvh = None
    if casing is not None and casing.type == "MESH":
        bm_c = bmesh.new(); bm_c.from_mesh(casing.data)
        for v in bm_c.verts: v.co = v.co + _GLB_SHIFT
        bm_c.faces.ensure_lookup_table(); bvh = BVHTree.FromBMesh(bm_c); bm_c.free()
    font_p = _ASSETS_DIR.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    bold_f = bpy.data.fonts.load(str(font_p), check_existing=True) if font_p.is_file() else None
    bm_all = bmesh.new()
    for idx, (txt, z_line, sz, sp_c, sp_w) in enumerate(((C.BRAND_LINE_1, 0.1536, 0.0095, 1.08, 1.24), (C.BRAND_LINE_2, 0.1355, 0.0097, 1.18, 1.54))):
        fdata = bpy.data.curves.new(f"Claymore_Brand_Font_{idx}", "FONT")
        if bold_f is not None: fdata.font = bold_f
        fdata.body, fdata.size, fdata.extrude, fdata.bevel_depth, fdata.bevel_resolution = txt, sz, 0.00018, 0.0, 0
        fdata.align_x, fdata.align_y, fdata.space_character, fdata.space_word = "CENTER", "CENTER", sp_c, sp_w
        fobj = bpy.data.objects.new(f"Claymore_Brand_Tmp_{idx}", fdata); col.objects.link(fobj); bpy.context.view_layer.update()
        tmp_mesh = bpy.data.meshes.new_from_object(fobj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bm = bmesh.new(); bm.from_mesh(tmp_mesh)
        bpy.data.meshes.remove(tmp_mesh); bpy.data.objects.remove(fobj, do_unlink=True); bpy.data.curves.remove(fdata)
        for v in bm.verts:
            ty, tz, tx = float(v.co.x), float(v.co.y), float(v.co.z); qz = z_line + tz * 0.90
            hit = bvh.ray_cast(Vector((0.06, ty, qz)), Vector((-1.0, 0.0, 0.0))) if bvh is not None else (None, None, None, None)
            v.co = (hit[0] + hit[1].normalized() * (0.00048 + tx)) if (hit[0] is not None and hit[1] is not None) else Vector((0.005 + _arc_x(ty) + 0.00048 + tx, ty, qz))
        me_t = bpy.data.meshes.new(f"_tmp_b_{idx}"); bm.to_mesh(me_t); bm.free(); bm_all.from_mesh(me_t); bpy.data.meshes.remove(me_t)
    bmesh.ops.recalc_face_normals(bm_all, faces=bm_all.faces)
    obj = _mesh_obj("Claymore_Brand_Embossed", bm_all, col, [mats.get("stencil_brand")], parent=parent, smooth=False)
    obj.visible_shadow = False; return obj


def _build_blasting_cap(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Gleaming machined gold-brass M4 blasting cap seated cleanly in top-left cutaway socket (`0330` & `0590`)."""
    bm = bmesh.new()
    def _add_part(r1: float, r2: float, h: float, zc: float, mi: int, segs: int = 28) -> None:
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h, matrix=Matrix.Translation((0.0, 0.0, zc)))
        for fc in {fc for v in ret["verts"] for fc in v.link_faces}: fc.material_index = mi
    _add_part(0.0044, 0.0044, 0.044, -0.018, 1)
    for cz, cr in ((-0.038, 0.0047), (-0.025, 0.0048), (-0.012, 0.0048), (0.0045, 0.0050), (0.0095, 0.0044)): _add_part(cr, cr * 0.96, 0.0034, cz, 0 if cz > 0.0 else 1)
    _add_part(0.0051, 0.0048, 0.0038, 0.0002, 1); _add_part(0.0033, 0.0026, 0.0075, 0.0135, 2, segs=22)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_al, m_br, m_rb = mats.get("blasting_cap"), mats.get("blasting_cap_brass", mats.get("blasting_cap")), mats.get("firing_wire", mats.get("blasting_cap"))
    cap = _mesh_obj("Claymore_M4_BlastingCap", bm, col, [m_al, m_br, m_rb], parent=parent, loc=(C.CAP_POS[0] + 0.0022, C.CAP_POS[1], C.CAP_POS[2]))
    cap.rotation_euler = Euler((math.radians(-6.0), math.radians(3.0), 0.0), "XYZ"); return cap


def _keyframe_ordnance_shaders(mats: dict[str, Any]) -> None:
    """Keyframe M57 molten amber-gold lever glow, restrained Cap_Heat_Glow, and AgX-rich C-4 ShockRing."""
    specs = (
        ("clacker_lever", "Lever_Highlight", ((1, 1.5), (18, 4.4), (78, 5.8), (96, 0.0), (C.TOTAL_FRAMES, 0.0))),
        ("blasting_cap", "Cap_Heat_Glow", ((1, 0.0), (320, 0.0), (325, 2.4), (332, 1.5), (360, 0.3), (395, 0.0), (526, 0.0), (532, 1.2), (555, 0.0), (590, 0.0), (925, 0.0))),
        ("c4_putty", "C4_Glow", ((1, 0.0), (590, 0.0), (740, 0.0), (786, 0.0), (925, 0.0))),
        ("c4_shock_ring", "Shock_Radius", ((1, 0.004), (528, 0.006), (558, 0.024), (590, 0.044), (638, 0.092), (690, 0.168), (745, 0.225))),
        ("c4_shock_ring", "Shock_Ring_Strength", ((1, 0.0), (527, 0.0), (532, 10.5), (590, 10.5), (675, 8.8), (710, 3.6), (745, 0.0))),
    )
    for m_key, n_name, keys in specs:
        m = mats.get(m_key)
        if m and m.node_tree and n_name in m.node_tree.nodes:
            nd = m.node_tree.nodes[n_name].outputs[0]
            for f, val in keys: nd.default_value = float(val); nd.keyframe_insert("default_value", frame=f)


def epoxy_cut_z(y: float) -> float:
    """Smooth continuous S-curve cutaway profile exposing C-4/blasting cap on left & full steel-ball matrix on right."""
    return C.lerp(0.129, 0.1848 + _arch_dz(y), C.smoothstep(-0.024, 0.028, y))


def _build_cnc_cutaway_and_internals(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Continuous curved 4-layer cutaway: thin 3.5mm fiberglass shell -> seamless curved charcoal epoxy -> matte grey C4."""
    m_olive, m_cut = mats.get("claymore_olive"), mats.get("claymore_cut", mats.get("claymore_olive"))
    m_epoxy, m_c4, m_ring, bev = mats.get("epoxy_matrix", m_cut), mats.get("c4_putty"), mats.get("c4_shock_ring", mats.get("c4_detonation")), 0.0012
    bm_rw = bmesh.new()
    _add_curved_prism(bm_rw, -0.1080, 0.1080, 0.1055, 0.1915, -0.0245, -0.0180, ny=44, nz=10, cut_top=True, cut_sides=True, arch_top=True)
    _add_curved_prism(bm_rw, -0.014, 0.014, 0.1905, 0.1985, -0.0210, -0.0080, ny=8, nz=3, arch_top=True)
    # Left well half-sectioned behind x=-0.0105 so brass blasting cap sits 100% unobstructed; right well intact
    _add_curved_prism(bm_rw, -0.0585, -0.0435, 0.1845, 0.1975, -0.0145, -0.0102, ny=8, nz=4, cut_front=True, cut_top=True, cut_sides=True)
    m_wr = Matrix.Translation((-0.0085, 0.051, 0.1915)) @ Euler((math.radians(10.0), math.radians(8.0), 0.0), "XYZ").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm_rw, cap_ends=True, cap_tris=False, segments=20, radius1=0.0072, radius2=0.0066, depth=0.013, matrix=m_wr)
    cnc_rear = _bevel_and_obj("Claymore_CNC_RearWall", bm_rw, col, [m_olive, m_cut], parent, bevel_m=bev)
    bm_lo = bmesh.new()
    # Thin 3.5mm beveled fiberglass perimeter cross-section rim framing the continuous curved cutaway
    for args in ((-0.1080, 0.1080, 0.1022, 0.1060, -0.0245, 0.0175, 48, 4, True, False, True, False, False, False),
                 (0.1038, 0.1080, 0.1060, 0.1915, -0.0180, 0.0175, 6, 10, True, False, True, False, True, False),
                 (-0.1080, -0.1038, 0.1060, 0.1915, -0.0180, 0.0038, 6, 10, True, False, True, False, True, False)):
        _add_curved_prism(bm_lo, *args)
    cnc_lower = _bevel_and_obj("Claymore_CNC_LowerCradle", bm_lo, col, [m_olive, m_cut], parent, bevel_m=bev)
    bm_lid = bmesh.new()
    _add_curved_prism(bm_lid, -0.1032, 0.1032, 0.1390, 0.1874, 0.0140, 0.0175, 44, 8, cut_bottom=True, cut_sides=True, arch_top=True)
    _add_curved_prism(bm_lid, -0.1032, 0.1032, 0.1880, 0.1915, -0.0180, 0.0175, 44, 4, cut_bottom=True, cut_sides=True, arch_top=True, arch_bot=True)
    cnc_lid = _bevel_and_obj("Claymore_CNC_UpperLid", bm_lid, col, [m_olive, m_cut], parent, bevel_m=bev)
    bm_c4 = bmesh.new()
    _add_curved_prism(bm_c4, -0.1030, 0.1030, 0.1065, 0.1855, -0.0176, 0.0010, ny=64, nz=22, arch_top=True)
    for v in bm_c4.verts:
        ax = _arc_x(v.co.y)
        if v.co.x > ax - 0.006:
            kn = 0.00032 * math.sin(v.co.y * 85.0 + v.co.z * 70.0) * math.cos(v.co.z * 105.0 - v.co.y * 65.0) + 0.00016 * math.sin(v.co.y * 190.0 - v.co.z * 165.0)
            pock = math.exp(-(((v.co.y - C.CAP_POS[1]) / 0.0082) ** 2)) * C.smoothstep(0.144, 0.153, v.co.z)
            v.co.x += kn * (1.0 - pock) - 0.0086 * pock
    c4_slab = _bevel_and_obj("Claymore_C4_Slab_680g", bm_c4, col, [m_c4, m_c4], parent)
    # ONE continuous seamless curved cutaway epoxy matrix conforming to convex M18A1 front shell (ZERO boxy two-block L-step!)
    bm_bed, ny_b, nz_b = bmesh.new(), 56, 12
    gf, gb = [], []
    for iy in range(ny_b + 1):
        y = -0.1028 + 0.2056 * (iy / float(ny_b)); ax = _arc_x(y); zt = epoxy_cut_z(y)
        gf.append([bm_bed.verts.new((0.0132 + ax, y, 0.1068 + (zt - 0.1068) * (iz / float(nz_b)))) for iz in range(nz_b + 1)])
        gb.append([bm_bed.verts.new((0.0022 + ax, y, 0.1068 + (zt - 0.1068) * (iz / float(nz_b)))) for iz in range(nz_b + 1)])
    for iy in range(ny_b):
        for iz in range(nz_b):
            bm_bed.faces.new((gf[iy][iz], gf[iy + 1][iz], gf[iy + 1][iz + 1], gf[iy][iz + 1])).material_index = 0
            bm_bed.faces.new((gb[iy + 1][iz], gb[iy][iz], gb[iy][iz + 1], gb[iy + 1][iz + 1])).material_index = 0
        bm_bed.faces.new((gb[iy][nz_b], gb[iy + 1][nz_b], gf[iy + 1][nz_b], gf[iy][nz_b])).material_index = 1
        bm_bed.faces.new((gf[iy][0], gf[iy + 1][0], gb[iy + 1][0], gb[iy][0])).material_index = 0
    for iz in range(nz_b):
        bm_bed.faces.new((gb[0][iz], gf[0][iz], gf[0][iz + 1], gb[0][iz + 1])).material_index = 1
        bm_bed.faces.new((gf[ny_b][iz], gb[ny_b][iz], gb[ny_b][iz + 1], gf[ny_b][iz + 1])).material_index = 1
    ball_bed = _bevel_and_obj("Claymore_BallMatrix_Bed", bm_bed, col, [m_epoxy, m_epoxy], parent, bevel_m=0.0010)
    bm_sr, ny_s, nz_s = bmesh.new(), 64, 22
    _p_sr = lambda ys, zs: 0.0018 + _arc_x(ys) - 0.0086 * math.exp(-(((ys - C.CAP_POS[1]) / 0.0082) ** 2)) * C.smoothstep(0.144, 0.153, zs)
    grid = [[bm_sr.verts.new((_p_sr(-0.1005 + 0.2010 * iy / ny_s, 0.1075 + (0.1848 + _arch_dz(-0.1005 + 0.2010 * iy / ny_s) - 0.1075) * iz / nz_s), -0.1005 + 0.2010 * iy / ny_s, 0.1075 + (0.1848 + _arch_dz(-0.1005 + 0.2010 * iy / ny_s) - 0.1075) * iz / nz_s)) for iz in range(nz_s + 1)] for iy in range(ny_s + 1)]
    for iy in range(ny_s):
        for iz in range(nz_s): bm_sr.faces.new((grid[iy][iz], grid[iy + 1][iz], grid[iy + 1][iz + 1], grid[iy][iz + 1]))
    bmesh.ops.recalc_face_normals(bm_sr, faces=bm_sr.faces)
    c4_wave = _mesh_obj("Claymore_C4_ShockRing", bm_sr, col, [m_ring], parent=parent, smooth=True); c4_wave.visible_shadow = False
    for f in sorted(set(range(474, 524, 2)) | set(range(890, 932, 2)) | {1, 474, 514, 522, 820, 892, 900, 928, C.TOTAL_FRAMES}):
        u = C.cutaway_open_progress(float(f))
        cnc_lid.location, cnc_lid.rotation_euler = (0.050 * u, 0.060 * u, 0.380 * u), Euler((math.radians(14.0 * u), math.radians(-10.0 * u), 0.0), "XYZ")
        cnc_lid.keyframe_insert("location", frame=f); cnc_lid.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(cnc_lid, interp="BEZIER", handle_type="AUTO_CLAMPED"); _keyframe_ordnance_shaders(mats)
    for obj, win in ((cnc_rear, [(475, 928)]), (cnc_lower, [(475, 928)]), (cnc_lid, [(475, 514), (898, 928)]), (c4_slab, [(475, 928)]), (ball_bed, [(475, 928)]), (c4_wave, [(528, 745)])):
        SA.keyframe_visibility(obj, win, total_frames=C.TOTAL_FRAMES)
    return {"cnc_rear": cnc_rear, "cnc_lower": cnc_lower, "cnc_lid": cnc_lid, "c4_slab": c4_slab, "ball_bed": ball_bed, "c4_wave": c4_wave}

def _make_scorchable_leg_mat(base_steel: Any) -> Any:
    """Matte dark parkerized spring-steel (`Rough 0.44..0.58`) + `CONSTANT` f=985 blast scorch."""
    mat = base_steel.copy(); mat.name = "Mat_Claymore_ScissorLegs"; nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None: return mat
    for k, v in (("Coat Weight", 0.0), ("Specular IOR Level", 0.34), ("Anisotropic", 0.28)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    if bsdf.inputs["Metallic"].is_linked and bsdf.inputs["Metallic"].links[0].from_node.type == "MAP_RANGE":
        m_mr = bsdf.inputs["Metallic"].links[0].from_node; m_mr.inputs["To Min"].default_value, m_mr.inputs["To Max"].default_value = 0.78, 0.88
    else: bsdf.inputs["Metallic"].default_value = 0.84
    sv = nt.nodes.new("ShaderNodeValue"); sv.name, sv.outputs[0].default_value = "Leg_Scorch", 0.0
    for f, v in ((1, 0.0), (984, 0.0), (985, 1.0), (C.TOTAL_FRAMES, 1.0)): sv.outputs[0].default_value = v; sv.outputs[0].keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(nt, interp="CONSTANT", frames=(984,))
    if bsdf.inputs["Base Color"].is_linked:
        lk = bsdf.inputs["Base Color"].links[0]; src = lk.from_socket
        if lk.from_node.type == "MIX" and lk.from_node.blend_type == "MULTIPLY": lk.from_node.inputs[7].default_value = (0.068, 0.075, 0.072, 1.0)
        nt.links.remove(lk); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.inputs[7].default_value = "RGBA", (0.024, 0.021, 0.018, 1.0)
        nt.links.new(sv.outputs[0], mx.inputs[0]); nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    if bsdf.inputs["Roughness"].is_linked:
        rlk = bsdf.inputs["Roughness"].links[0]; rsrc = rlk.from_socket
        if rlk.from_node.type == "MAP_RANGE": rlk.from_node.inputs["To Min"].default_value, rlk.from_node.inputs["To Max"].default_value = 0.44, 0.56
        nt.links.remove(rlk); mr = nt.nodes.new("ShaderNodeMix"); mr.data_type, mr.inputs[3].default_value = "FLOAT", 0.76
        nt.links.new(sv.outputs[0], mr.inputs[0]); nt.links.new(rsrc, mr.inputs[2]); nt.links.new(mr.outputs[0], bsdf.inputs["Roughness"])
    return mat

def _add_flat_bent_strip(bm: Any, pts: list[Vector], width: float, thick: float, twists_deg: list[float]) -> None:
    """Extrude a twisted, kinked flat stamped steel strip along `pts`."""
    rings = []
    for i, p in enumerate(pts):
        tan = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        u_ax = tan.cross(ref).normalized(); v_ax = tan.cross(u_ax).normalized()
        tw = math.radians(twists_deg[i]); ct, st = math.cos(tw), math.sin(tw)
        w_v, t_v = (u_ax * ct + v_ax * st) * (width * 0.5), (-u_ax * st + v_ax * ct) * (thick * 0.5)
        rings.append([bm.verts.new(p + w_v * a + t_v * b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for i in range(len(rings) - 1):
        for k in range(4): bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % 4], rings[i][(k + 1) % 4]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])

def _build_stamped_scissor_legs(col: Any, leg_mat: Any, rivet_mat: Any, parent: Any) -> Any:
    """Flat stamped parkerized spring-steel scissor legs (`14mm x 2mm`) + hinge rivets (LOCKED!)."""
    bm, bm_r = bmesh.new(), bmesh.new()
    for ys in (-0.056, 0.056):
        xb = _arc_x(ys) - 0.004
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((xb, ys, 0.1025)) @ Matrix.Diagonal((0.022, 0.018, 0.0048, 1.0)))
        for by in (-0.0082, 0.0082): bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((xb, ys + by, 0.0975)) @ Matrix.Diagonal((0.016, 0.0022, 0.011, 1.0)))
        bmesh.ops.create_cone(bm_r, cap_ends=True, cap_tris=False, segments=16, radius1=0.0034, radius2=0.0034, depth=0.021, matrix=Matrix.Translation((xb, ys, 0.0965)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
        for s_x, y_off in ((-1.0, -0.0046), (1.0, 0.0046)):
            p_top, p_bot = Vector((xb + s_x * 0.003, ys + y_off, 0.0965)), Vector((xb + s_x * 0.060, ys + y_off + (0.012 if ys > 0 else -0.012), -0.025))
            dv = p_bot - p_top; z_ax = dv.normalized(); y_ax = Vector((0.0, 1.0, 0.0)); x_ax = y_ax.cross(z_ax).normalized(); y_ax = z_ax.cross(x_ax).normalized()
            m_leg = Matrix.Translation((p_top + p_bot) * 0.5) @ Matrix((x_ax, y_ax, z_ax)).transposed().to_4x4()
            bmesh.ops.create_cube(bm, size=1.0, matrix=m_leg @ Matrix.Diagonal((0.0020, 0.0135, dv.length, 1.0)))
            bmesh.ops.create_cube(bm, size=1.0, matrix=m_leg @ Matrix.Translation((0.0011 if s_x > 0 else -0.0011, 0.0, 0.0)) @ Matrix.Diagonal((0.0014, 0.0040, dv.length * 0.84, 1.0)))
    legs = _bevel_and_obj("M18A1_StampedScissorLegs", bm, col, [leg_mat, leg_mat], parent, bevel_m=0.00035)
    rivets = _mesh_obj("M18A1_LegHingeRivets", bm_r, col, [rivet_mat], parent=parent, smooth=True)
    for o in (legs, rivets): SA.keyframe_visibility(o, [(1, 984)], total_frames=C.TOTAL_FRAMES)
    bm_w = bmesh.new()
    _add_flat_bent_strip(bm_w, [Vector((-0.24, -0.18, 0.020)), Vector((-0.18, -0.13, 0.056)), Vector((-0.11, -0.11, 0.082)), Vector((-0.05, -0.17, 0.058)), Vector((0.01, -0.22, 0.028))], 0.014, 0.0022, [0.0, 28.0, 72.0, 115.0, 140.0])
    _add_flat_bent_strip(bm_w, [Vector((0.18, 0.14, 0.016)), Vector((0.24, 0.19, 0.054)), Vector((0.30, 0.14, 0.068)), Vector((0.36, 0.08, 0.036))], 0.014, 0.0022, [15.0, -35.0, -82.0, -110.0])
    _add_flat_bent_strip(bm_w, [Vector((0.04, 0.24, 0.030)), Vector((0.11, 0.28, 0.062)), Vector((0.17, 0.34, 0.038))], 0.013, 0.0022, [-20.0, 40.0, 95.0])
    wreck = _bevel_and_obj("M18A1_BentLegWreckage", bm_w, col, [leg_mat, leg_mat], parent, bevel_m=0.00035)
    SA.keyframe_visibility(wreck, [(1245, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES); return legs

def build_hero_claymore_mine(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble M57 clacker, top-well twin wire, M18A1 casing, crisp stencil, curved cutaway & flat stamped legs."""
    stage_root, mine_root = local_roots.get("stage"), local_roots.get("mine") or local_roots.get("stage")
    clacker_info, wires = _build_m57_clacker(col, mats, stage_root), _build_firing_wire(col, mats, stage_root)
    imported = _import_glb(col, "m18a1_claymore_mine.glb")
    casing, embossed_orig, legs_glb, wells = imported.get("M18A1_CasingBody"), imported.get("M18A1_EmbossedText"), imported.get("M18A1_ScissorLegs"), imported.get("M18A1_TopWellsSight")
    for part in (casing, wells):
        if part is not None: part.parent, part.location = mine_root, _GLB_SHIFT; _assign_mat(part, mats.get("claymore_olive")); _set_smooth(part)
    for hidden_p in (embossed_orig, legs_glb):
        if hidden_p is not None: hidden_p.parent, hidden_p.hide_render, hidden_p.hide_viewport = mine_root, True, True
    legs = _build_stamped_scissor_legs(col, _make_scorchable_leg_mat(mats.get("steel_ball")), mats.get("steel_ball"), mine_root)
    brand, cap, cutaway = _build_embossed_brand(col, mats, mine_root, casing), _build_blasting_cap(col, mats, mine_root), _build_cnc_cutaway_and_internals(col, mats, mine_root)
    for obj, win in ((casing, [(1, 474), (929, 984)]), (brand, [(1, 474), (929, 984)]), (wells, [(1, 474), (929, 984)]), (cap, [(1, 984)])):
        if obj is not None: SA.keyframe_visibility(obj, win, total_frames=C.TOTAL_FRAMES)
    return {"clacker": clacker_info, "wires": wires, "casing": casing, "wells": wells, "legs": legs, "brand": brand, "blasting_cap": cap, "cutaway": cutaway}
