"""hero_catapult_c13_vfx.py — Below-Deck Twin C-13 Cylinders, Gleaming Wet Steel Lance & Violent Cavitation Water-Brake (Ep #16, <= 325 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import catapult_contract as C
import hero_c13_steam_vfx as SVFX
import hero_jet_vfx_meshes as JVM
import studio_animation as SA

_R_IN = 0.5 * C.CYL_ID_M   # 0.2285 m
_R_OUT = 0.5 * C.CYL_OD_M  # 0.2800 m
_FLOOR_Z = -1.42
_WB_X0, _WB_X1 = 88.60, 91.42


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_box(col: Any, name: str, b: tuple[float, float, float, float, float, float], mat: Any, parent: Any = None, *, bevel_w: float = 0.008) -> Any:
    x0, x1, y0, y1, z0, z1 = b
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Scale(x1 - x0, 4, (1, 0, 0)) @ Matrix.Scale(y1 - y0, 4, (0, 1, 0)) @ Matrix.Scale(z1 - z0, 4, (0, 0, 1)))
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect="EDGES")
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = (cx, cy, cz)
    return _link(col, obj, parent)


def _make_cyl(col: Any, name: str, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, mat: Any, parent: Any = None, segs: int = 32) -> Any:
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=max(1e-4, d.length))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = 0.5 * (v0 + v1)
    if d.length > 1e-6:
        obj.rotation_euler = d.normalized().to_track_quat("Z", "Y").to_euler("XYZ")
    return _link(col, obj, parent)


def _make_arc_tube(
    col: Any, name: str, x0: float, x1: float, cy: float, cz: float, r_in: float, r_out: float,
    arc_ranges_deg: tuple[tuple[float, float], ...], mats_3: tuple[Any, Any, Any], parent: Any, segs: int = 24,
) -> Any:
    bm = bmesh.new()
    for a0, a1 in arc_ranges_deg:
        n = max(4, int(round(segs * abs(a1 - a0) / 180.0)))
        in0, out0, in1, out1 = [], [], [], []
        for i in range(n + 1):
            th = math.radians(a0 + (a1 - a0) * (i / float(n)))
            ct, st = math.cos(th), math.sin(th)
            in0.append(bm.verts.new((x0, cy + r_in * ct, cz + r_in * st)))
            out0.append(bm.verts.new((x0, cy + r_out * ct, cz + r_out * st)))
            in1.append(bm.verts.new((x1, cy + r_in * ct, cz + r_in * st)))
            out1.append(bm.verts.new((x1, cy + r_out * ct, cz + r_out * st)))
        for i in range(n):
            bm.faces.new((out0[i], out1[i], out1[i + 1], out0[i + 1])).material_index = 0
            bm.faces.new((in0[i + 1], in1[i + 1], in1[i], in0[i])).material_index = 1
            bm.faces.new((in0[i], out0[i], out0[i + 1], in0[i + 1])).material_index = 2
            bm.faces.new((out1[i], in1[i], in1[i + 1], out1[i + 1])).material_index = 2
        bm.faces.new((in0[0], in1[0], out1[0], out0[0])).material_index = 2
        bm.faces.new((out0[-1], out1[-1], in1[-1], in0[-1])).material_index = 2
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_3:
        me.materials.append(m)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = p.material_index in (0, 1)
    obj = bpy.data.objects.new(name, me)
    bev = obj.modifiers.new("CNC_Bevel", "BEVEL")
    bev.width, bev.segments, bev.limit_method, bev.angle_limit = 0.004, 2, "ANGLE", math.radians(35.0)
    return _link(col, obj, parent)


def _make_seal_arch_strip(col: Any, name: str, cy: float, mat: Any, parent: Any) -> Any:
    bm, n_seg, hw, th = bmesh.new(), 22, 0.044, 0.016
    x0, x1, z_base = -0.25, 0.95, C.CYL_Z + _R_OUT - 0.008
    rings = []
    for i in range(n_seg + 1):
        u = i / float(n_seg)
        x = C.lerp(x0, x1, u)
        zb = z_base + 0.095 * (max(0.0, math.sin(math.pi * u)) ** 1.6)
        rings.append([bm.verts.new((x, cy - hw, zb)), bm.verts.new((x, cy + hw, zb)), bm.verts.new((x, cy + hw, zb + th)), bm.verts.new((x, cy - hw, zb + th))])
    for i in range(n_seg):
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.003, segments=2, affect="EDGES")
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return _link(col, bpy.data.objects.new(name, me), parent)


def _build_c13_cylinders(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    cyl_root = _link(col, bpy.data.objects.new("Hero_C13_Cylinders_Root", None), root)
    m3 = (mats["cyl_outer_steel"], mats["cyl_bore_stainless"], mats["cutaway_section_steel"])
    fl_m3 = (mats["shuttle_forged_steel"], mats["shuttle_forged_steel"], mats["cutaway_section_steel"])
    full_slotted, cut_slotted, cover_arc = ((100.0, 440.0),), ((100.0, 128.0), (236.0, 440.0)), ((128.0, 236.0),)

    _make_arc_tube(col, "Hero_C13_CylFar_Aft", -1.80, -1.652, C.CYL_Y_OFFSET, C.CYL_Z, _R_IN, _R_OUT, full_slotted, m3, cyl_root)
    _make_arc_tube(col, "Hero_C13_CylFar_Cut", -1.65, 21.60, C.CYL_Y_OFFSET, C.CYL_Z, _R_IN, _R_OUT, ((100.0, 134.0), (206.0, 440.0)), m3, cyl_root)
    _make_arc_tube(col, "Hero_C13_CylFar_Fwd", 21.602, _WB_X0 - 0.002, C.CYL_Y_OFFSET, C.CYL_Z, _R_IN, _R_OUT, full_slotted, m3, cyl_root)
    cov_far = _make_arc_tube(col, "Hero_C13_CutawayCoverFar", -1.65, 21.60, C.CYL_Y_OFFSET, C.CYL_Z, _R_IN, _R_OUT, ((134.0, 206.0),), m3, cyl_root)

    _make_arc_tube(col, "Hero_C13_CylNear_Aft", -1.80, -1.652, -C.CYL_Y_OFFSET, C.CYL_Z, _R_IN, _R_OUT, full_slotted, m3, cyl_root)
    _make_arc_tube(col, "Hero_C13_CylNear_Cut", -1.65, 21.60, -C.CYL_Y_OFFSET, C.CYL_Z, _R_IN, _R_OUT, cut_slotted, m3, cyl_root)
    _make_arc_tube(col, "Hero_C13_CylNear_Fwd", 21.602, _WB_X0 - 0.002, -C.CYL_Y_OFFSET, C.CYL_Z, _R_IN, _R_OUT, full_slotted, m3, cyl_root)
    cov = _make_arc_tube(col, "Hero_C13_CutawayCover", -1.65, 21.60, -C.CYL_Y_OFFSET, C.CYL_Z, _R_IN, _R_OUT, cover_arc, m3, cyl_root)
    for cv in (cov, cov_far):
        SA.keyframe_visibility(cv, ((1, C.EV["cutaway_dive"] - 1), (1391, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)

    z_sl = C.CYL_Z + _R_OUT - 0.008
    for side, sy in (("L", C.CYL_Y_OFFSET), ("R", -C.CYL_Y_OFFSET)):
        _make_box(col, f"Hero_C13_SlotSealStrip_{side}", (-1.75, _WB_X0 - 0.05, sy - 0.042, sy + 0.042, z_sl, z_sl + 0.015), mats["brass_valve"], cyl_root, bevel_w=0.003)

    for side, sy, fx_pipe in (("L", C.CYL_Y_OFFSET, -2.08), ("R", -C.CYL_Y_OFFSET, -2.32)):
        _make_cyl(col, f"Hero_C13_BreechCap_{side}", (-1.94, sy, C.CYL_Z), (-1.802, sy, C.CYL_Z), _R_OUT + 0.04, _R_OUT + 0.04, mats["cyl_outer_steel"], cyl_root)
        _make_cyl(col, f"Hero_C13_BreechStub_{side}", (-1.942, sy, C.CYL_Z), (fx_pipe + 0.095, sy, C.CYL_Z), 0.082, 0.082, mats["steam_pipe_insulated"], cyl_root, segs=20)
        _make_cyl(col, f"Hero_C13_SteamFeeder_{side}", (fx_pipe, sy, C.CYL_Z), (fx_pipe, 1.94, -1.16), 0.092, 0.092, mats["steam_pipe_insulated"], cyl_root, segs=20)
        my0, my1 = (0.95, 1.30) if side == "L" else (0.45, 0.80)
        t0, t1 = (my0 - sy) / (1.94 - sy), (my1 - sy) / (1.94 - sy)
        _make_cyl(col, f"Hero_C13_BrassManifold_{side}", (fx_pipe, my0, C.lerp(C.CYL_Z, -1.16, t0)), (fx_pipe, my1, C.lerp(C.CYL_Z, -1.16, t1)), 0.128, 0.128, mats["brass_valve"], cyl_root, segs=20)

    cradle_top_z = C.CYL_Z - _R_OUT - 0.002
    for fx in (-1.40, 2.40, 6.20, 10.00, 13.80, 17.60, 21.40, 44.00, 68.00, 88.40):
        _make_box(col, f"Hero_C13_Cradle_{int(fx*10)}", (fx - 0.14, fx + 0.14, -0.78, 0.78, _FLOOR_Z, cradle_top_z), mats["cyl_outer_steel"], cyl_root, bevel_w=0.012)
        fx_fl = fx - 0.24 if fx > 80.0 else (fx + 0.30 if fx == 21.40 else fx + 0.24)
        for sy in (-C.CYL_Y_OFFSET, C.CYL_Y_OFFSET):
            if not (-1.65 <= fx_fl <= 21.60):
                _make_arc_tube(col, f"Hero_C13_Flange_{int(fx*10)}_{int(sy>0)}", fx_fl - 0.05, fx_fl + 0.05, sy, C.CYL_Z, _R_OUT + 0.002, _R_OUT + 0.045, full_slotted, fl_m3, cyl_root, segs=20)
    return {"cyl_root": cyl_root, "cyl_cover": cov}


def _make_machined_lance(col: Any, name: str, sy: float, ch_m: Any, st_m: Any, parent: Any) -> Any:
    """Precision CNC gleaming wet stainless steel water-brake spearhead ram (flange collar + grooved barrel + sharp lance)."""
    bm, segs = bmesh.new(), 36
    prof = (
        (0.502, 0.194, 0), (0.575, 0.194, 0), (0.585, 0.154, 0), (0.640, 0.154, 0),
        (0.650, 0.136, 1), (0.680, 0.136, 1), (0.690, 0.152, 0), (0.745, 0.152, 0),
        (0.755, 0.134, 1), (0.785, 0.134, 1), (0.795, 0.148, 0), (0.880, 0.138, 0),
        (1.080, 0.105, 0), (1.300, 0.068, 0), (1.460, 0.044, 0), (1.530, 0.030, 0), (1.560, 0.012, 0),
    )
    rings = [[bm.verts.new((x, sy + r * math.cos(2.0 * math.pi * j / segs), C.CYL_Z + r * math.sin(2.0 * math.pi * j / segs))) for j in range(segs)] for x, r, _ in prof]
    for i in range(len(prof) - 1):
        mi = prof[i][2]
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn])).material_index = mi
    bm.faces.new(list(reversed(rings[0]))).material_index = 0
    bm.faces.new(rings[-1]).material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(ch_m); me.materials.append(st_m)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    es = obj.modifiers.new("Lance_EdgeSplit", "EDGE_SPLIT")
    es.use_edge_angle, es.split_angle = True, math.radians(38.0)
    return _link(col, obj, parent)


def _build_pistons_and_water_brake(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Twin gleaming chrome pistons, CNC cross-yoke, ribbed water-brake cutaway, cyan-amber energy rings & violent cavitation spray."""
    p_root = _link(col, bpy.data.objects.new("Hero_C13_Pistons_Root", None), root)
    ch_m, st_m, br_m = mats["piston_chrome"], mats["shuttle_forged_steel"], mats["brass_valve"]

    spears: list[Any] = []
    for side, sy in (("L", C.CYL_Y_OFFSET), ("R", -C.CYL_Y_OFFSET)):
        _make_cyl(col, f"Hero_Piston_Body_{side}", (-0.70, sy, C.CYL_Z), (0.50, sy, C.CYL_Z), _R_IN - 0.010, _R_IN - 0.010, ch_m, p_root, segs=36)
        for rx in (-0.56, -0.34, -0.12, 0.08):
            _make_cyl(col, f"Hero_Piston_Ring_{side}_{int((rx+1)*100)}", (rx - 0.022, sy, C.CYL_Z), (rx + 0.022, sy, C.CYL_Z), _R_IN - 0.003, _R_IN - 0.003, st_m, p_root, segs=36)
        _make_box(col, f"Hero_Piston_SlotKey_{side}", (0.14, 0.56, sy - 0.028, sy + 0.028, -0.601, -0.478), st_m, p_root, bevel_w=0.005)
        _make_seal_arch_strip(col, f"Hero_Piston_SealArch_{side}", sy, br_m, p_root)
        _make_box(col, f"Hero_Yoke_ClampCap_{side}", (0.12, 0.64, sy - 0.085, sy + 0.085, -0.485, -0.328), mats["cyl_outer_steel"], p_root, bevel_w=0.010)
        for bx in (0.20, 0.56):
            _make_cyl(col, f"Hero_Yoke_Bolt_{side}_{int(bx*100)}", (bx, sy, -0.328), (bx, sy, -0.304), 0.016, 0.016, ch_m, p_root, segs=6)
        spears.append(_make_machined_lance(col, f"Hero_WaterBrake_Spear_{side}", sy, mats["wb_spear_gunmetal"], st_m, p_root))
    _make_box(col, "Hero_Piston_YokeBridge", (0.15, 0.61, -C.CYL_Y_OFFSET - 0.05, C.CYL_Y_OFFSET + 0.05, -0.475, -0.345), st_m, p_root, bevel_w=0.016)
    _make_box(col, "Hero_Piston_YokeWebFwd", (0.56, 0.62, -C.CYL_Y_OFFSET + 0.08, C.CYL_Y_OFFSET - 0.08, -0.495, -0.335), mats["cutaway_section_steel"], p_root, bevel_w=0.008)
    _make_box(col, "Hero_Piston_YokeWebAft", (0.14, 0.20, -C.CYL_Y_OFFSET + 0.08, C.CYL_Y_OFFSET - 0.08, -0.495, -0.335), mats["cutaway_section_steel"], p_root, bevel_w=0.008)

    for fi in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=3, dense_windows=((1174, 1210), (1848, 1892))):
        p_root.location = (C.shuttle_x(float(fi)), 0.0, 0.0)
        p_root.keyframe_insert("location", frame=fi)

    wb_root = _link(col, bpy.data.objects.new("Hero_WaterBrake_Root", None), root)
    wb_out, wb_in, wb_cut_m = mats["wb_outer_steel"], mats["wb_inner_bore"], mats["wb_cut_bevel_steel"]
    m3, fl_m3 = (wb_out, wb_in, wb_cut_m), (wb_out, wb_out, wb_cut_m)
    wat_m3 = (mats["water_brake_water"], mats["water_brake_water"], mats["water_brake_water"])
    en_m3 = (mats["water_brake_energy"], mats["water_brake_energy"], mats["water_brake_energy"])
    wb_ro, wb_cut = _R_OUT + 0.056, ((100.0, 122.0), (242.0, 440.0))

    _make_arc_tube(col, "Hero_WaterBrake_CylFar", _WB_X0, _WB_X1, C.CYL_Y_OFFSET, C.CYL_Z, _R_IN + 0.008, wb_ro, ((100.0, 440.0),), m3, wb_root)
    wb_near = _make_arc_tube(col, "Hero_WaterBrake_CylNear", _WB_X0 + 0.08, _WB_X1, -C.CYL_Y_OFFSET, C.CYL_Z, _R_IN + 0.008, wb_ro, wb_cut, m3, wb_root, segs=32)
    if wb_near.modifiers.get("CNC_Bevel"):
        wb_near.modifiers["CNC_Bevel"].width, wb_near.modifiers["CNC_Bevel"].segments = 0.006, 3
    wb_cov = _make_arc_tube(col, "Hero_WaterBrake_CutawayCover", _WB_X0 + 0.08, _WB_X1, -C.CYL_Y_OFFSET, C.CYL_Z, _R_IN + 0.008, wb_ro, ((122.0, 242.0),), m3, wb_root)
    SA.keyframe_visibility(wb_cov, ((1, 1810), (1911, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)

    for ri, rx in enumerate((89.08, 89.64, 90.20, 90.76, 91.24)):
        _make_arc_tube(col, f"Hero_WB_RibNear_{ri}", rx - 0.036, rx + 0.036, -C.CYL_Y_OFFSET, C.CYL_Z, wb_ro - 0.004, wb_ro + 0.036, wb_cut, fl_m3, wb_root, segs=28)
        _make_arc_tube(col, f"Hero_WB_RibFar_{ri}", rx - 0.036, rx + 0.036, C.CYL_Y_OFFSET, C.CYL_Z, wb_ro - 0.004, wb_ro + 0.036, ((100.0, 440.0),), fl_m3, wb_root, segs=24)

    # Tapered choke baffle rings + cool cyan hydraulic compression rings at throats
    energy_rings: list[Any] = []
    for bi, (bx, r_choke) in enumerate(((89.55, 0.192), (90.05, 0.172), (90.55, 0.148), (91.02, 0.122))):
        _make_arc_tube(col, f"Hero_WB_ChokeBaffle_{bi}", bx - 0.028, bx + 0.028, -C.CYL_Y_OFFSET, C.CYL_Z, r_choke, _R_IN + 0.006, wb_cut, fl_m3, wb_root, segs=28)
        er = _make_arc_tube(col, f"Hero_WB_EnergyRing_{bi}", bx - 0.036, bx + 0.036, -C.CYL_Y_OFFSET, C.CYL_Z, r_choke - 0.014, r_choke + 0.005, ((248.0, 442.0),), en_m3, wb_root, segs=28)
        er.visible_shadow = False
        SA.keyframe_visibility(er, ((1850, 1910),), total_frames=C.TOTAL_FRAMES)
        energy_rings.append(er)

    _make_box(col, "Hero_WaterBrake_FlangePedestal", (_WB_X0 - 0.14, _WB_X0 + 0.14, -0.82, 0.82, _FLOOR_Z, C.CYL_Z - wb_ro - 0.01), wb_out, wb_root, bevel_w=0.012)
    for side, sy in (("L", C.CYL_Y_OFFSET), ("R", -C.CYL_Y_OFFSET)):
        _make_arc_tube(col, f"Hero_WaterBrake_TransitionFlange_{side}", _WB_X0 - 0.09, _WB_X0 + 0.09, sy, C.CYL_Z, _R_IN + 0.006, wb_ro + 0.055, ((100.0, 440.0),), fl_m3, wb_root, segs=24)
        ef = _make_arc_tube(col, f"Hero_WaterBrake_EndFlange_{side}", _WB_X1 - 0.10, _WB_X1 + 0.02, sy, C.CYL_Z, _R_IN + 0.006, wb_ro + 0.055, wb_cut if side == "R" else ((100.0, 440.0),), fl_m3, wb_root, segs=28)
        if ef.modifiers.get("CNC_Bevel"): ef.modifiers["CNC_Bevel"].width, ef.modifiers["CNC_Bevel"].segments = 0.006, 3
        for bi in range(10):
            th = math.radians(115.0 + bi * 31.0)
            by, bz = sy + (wb_ro + 0.028) * math.cos(th), C.CYL_Z + (wb_ro + 0.028) * math.sin(th)
            _make_cyl(col, f"Hero_WB_FlangeBolt_{side}_{bi:02d}", (_WB_X0 - 0.125, by, bz), (_WB_X0 + 0.125, by, bz), 0.016, 0.016, ch_m, wb_root, segs=6)
            if side == "L" or not (122.0 <= (115.0 + bi * 31.0) % 360.0 <= 242.0):
                _make_cyl(col, f"Hero_WB_EndFlangeBolt_{side}_{bi:02d}", (_WB_X1 - 0.125, by, bz), (_WB_X1 + 0.045, by, bz), 0.016, 0.016, ch_m, wb_root, segs=6)
        _make_cyl(col, f"Hero_WaterBrake_EndCap_{side}", (_WB_X1 + 0.018, sy, C.CYL_Z), (_WB_X1 + 0.115, sy, C.CYL_Z), wb_ro + 0.036, wb_ro + 0.020, wb_out, wb_root, segs=32)
        _make_cyl(col, f"Hero_WB_EndBoss_{side}", (_WB_X1 + 0.112, sy, C.CYL_Z), (_WB_X1 + 0.17, sy, C.CYL_Z), 0.14, 0.11, wb_cut_m, wb_root, segs=24)
        _make_cyl(col, f"Hero_WB_BleedValve_{side}", (_WB_X1 + 0.165, sy, C.CYL_Z), (_WB_X1 + 0.23, sy, C.CYL_Z), 0.048, 0.048, br_m, wb_root, segs=16)
        for ei in range(8):
            eth = math.radians(ei * 45.0)
            ey, ez = sy + (wb_ro - 0.03) * math.cos(eth), C.CYL_Z + (wb_ro - 0.03) * math.sin(eth)
            _make_cyl(col, f"Hero_WB_CapBolt_{side}_{ei}", (_WB_X1 + 0.09, ey, ez), (_WB_X1 + 0.135, ey, ez), 0.015, 0.015, ch_m, wb_root, segs=6)
        # Vivid translucent hydraulic cyan-blue pressurized water chamber wrapping spear & filling forward compression zone
        w_arc = ((246.0, 466.0),) if side == "R" else ((0.0, 360.0),)
        wat_a = _make_arc_tube(col, f"Hero_WaterBrake_Water_{side}", 90.06, 90.76, sy, C.CYL_Z, 0.150, _R_IN - 0.002, w_arc, wat_m3, wb_root, segs=32)
        wat_b = _make_arc_tube(col, f"Hero_WaterBrake_WaterFwd_{side}", 90.76, 91.09, sy, C.CYL_Z, 0.046, _R_IN - 0.002, w_arc, wat_m3, wb_root, segs=32)
        wat_c = _make_arc_tube(col, f"Hero_WaterBrake_WaterTip_{side}", 91.09, _WB_X1 - 0.006, sy, C.CYL_Z, 0.006, _R_IN - 0.002, w_arc, wat_m3, wb_root, segs=32)
        for wo in (wat_a, wat_b, wat_c):
            wo.visible_shadow = False; SA.keyframe_visibility(wo, ((1811, 1910),), total_frames=C.TOTAL_FRAMES)

    # 3 crisp white foaming cavitation/splash collars spraying directly off the dark gunmetal spear nose cone
    sprays: list[Any] = []
    for ci, (cx, rmaj, rmin, sd) in enumerate(((90.34, 0.156, 0.032, 1.4), (90.66, 0.124, 0.038, 3.8), (90.96, 0.080, 0.040, 6.2)), start=1):
        col_o = JVM.make_cavitation_collar(col, f"Hero_WB_CavitationRing_{ci}", rmaj, rmin, mats["cavitation_foam"], wb_root, (cx, -C.CYL_Y_OFFSET, C.CYL_Z), seed=sd)
        SA.keyframe_visibility(col_o, ((1850, 1910),), total_frames=C.TOTAL_FRAMES)
        sprays.append(col_o)

    # 4 deck-slot steam plumes strictly ABOVE upper deck slot (Z >= -0.14 > cylinder_top + 0.05) + 6 bore-contained cavitation jets (ZERO bleed below cylinder!)
    spray_specs = (
        ((89.32, -0.18, -0.06), (0.0, -56.0, -10.0), 1.55, 0.065, 0.34, "wb_slot_steam"),
        ((89.48,  0.18, -0.06), (0.0, -58.0,  10.0), 1.50, 0.065, 0.32, "wb_slot_steam"),
        ((89.68,  0.00,  0.00), (0.0, -46.0,   0.0), 1.75, 0.080, 0.44, "wb_slot_steam"),
        ((89.95,  0.12, -0.04), (0.0, -62.0,  14.0), 1.45, 0.065, 0.32, "wb_slot_steam"),
        ((90.82, -0.34, -0.71), (0.0,  -3.0, 176.0), 0.72, 0.032, 0.074, "cavitation_foam"),
        ((90.82, -0.34, -0.93), (0.0,   3.0, 184.0), 0.72, 0.032, 0.074, "cavitation_foam"),
        ((90.96, -0.28, -0.76), (0.0,  -2.0, 177.0), 0.78, 0.036, 0.078, "cavitation_foam"),
        ((90.96, -0.28, -0.88), (0.0,   2.0, 183.0), 0.78, 0.036, 0.078, "cavitation_foam"),
        ((90.62, -0.36, -0.70), (0.0,  -4.0, 174.0), 0.60, 0.028, 0.066, "water_brake_spray"),
        ((90.62, -0.36, -0.94), (0.0,   4.0, 186.0), 0.60, 0.028, 0.066, "water_brake_spray"),
    )
    for idx, (loc, rot_d, ln, r0, r1, mk) in enumerate(spray_specs, start=1):
        sp_o = SVFX.make_wispy_shell(col, f"Hero_WaterBrake_Spray_{idx:02d}", ln, r0, r1, mats[mk], wb_root, loc, amp=0.15, seed=idx * 2.3)
        sp_o.rotation_euler = Euler(tuple(math.radians(a) for a in rot_d), "XYZ")
        SA.keyframe_visibility(sp_o, ((1850, 1910),), total_frames=C.TOTAL_FRAMES)
        sprays.append(sp_o)
    for fi in range(1850, 1911, 3):
        wb_i = C.water_brake_intensity(float(fi))
        for k, sp_o in enumerate(sprays):
            pulse = 0.92 + 0.12 * math.sin(fi * 0.75 + k)
            sp_o.scale = ((0.22 + 0.78 * wb_i) * pulse, (0.28 + 0.72 * wb_i) * pulse, (0.28 + 0.72 * wb_i) * pulse)
            sp_o.keyframe_insert("scale", frame=fi)

    # 48 pressurized cavitation droplets blasting rearward strictly INSIDE cylinder bore around spear cone (1868)
    z_lo, z_hi = C.CYL_Z - _R_IN + 0.028, C.CYL_Z + _R_IN - 0.028
    for di in range(48):
        th = (2.0 * math.pi * di) / 48.0 + 0.19 * (di % 5)
        vy, vz = 0.16 * math.cos(th) - 0.06, 0.24 * math.sin(th)
        vx = -3.6 - 2.4 * ((di * 5) % 9) / 8.0
        dr = _make_cyl(col, f"Hero_WB_JetDrop_{di+1:02d}", (0.0, 0.0, 0.0), (0.0, 0.0, 0.085 + 0.040 * (di % 3) / 2.0), 0.0040, 0.0011, mats["cavitation_foam"], wb_root, segs=6)
        dr.visible_shadow = False
        SA.keyframe_visibility(dr, ((1852, 1908),), total_frames=C.TOTAL_FRAMES)
        for fi in range(1852, 1909, 4):
            ph = ((fi - 1852) * 0.080 + di * 0.13) % 1.0
            r_off = 0.08 + 0.09 * ph
            dz_clamped = C.clamp(C.CYL_Z + r_off * math.sin(th) + vz * ph * 0.22, z_lo, z_hi)
            dr.location = (90.92 + vx * ph * 0.30, -C.CYL_Y_OFFSET + r_off * math.cos(th) * 0.65 + vy * ph * 0.20, dz_clamped)
            dr.rotation_euler = Vector((vx, vy, vz)).normalized().to_track_quat("Z", "Y").to_euler("XYZ")
            dr.keyframe_insert("location", frame=fi); dr.keyframe_insert("rotation_euler", frame=fi)
    return {"pistons_root": p_root, "spears": spears, "water_brake_root": wb_root, "sprays": sprays, "cavitation": energy_rings}


def build_hero_c13_and_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble below-deck Twin C-13 Slotted Steam Cylinders, Pistons, Bow Water-Brake & Volumetric Steam/Spark VFX."""
    c13_root = (local_roots or {}).get("c13") or bpy.data.objects.new("Hero_C13_System_Root", None)
    _link(col, c13_root)
    out: dict[str, Any] = {"c13_root": c13_root}
    out.update(_build_c13_cylinders(col, mats, c13_root))
    out.update(_build_pistons_and_water_brake(col, mats, c13_root))
    out.update(SVFX.build_steam_sparks_and_highlights(col, mats, c13_root, _make_cyl))
    return out
