"""hero_arrestor_mk7_vfx.py — Wires #1-#4 (0.000mm Wire #3 Lock), Below-Deck 18:1 Mk 7 Cutaway & Deck VFX (Ep #17, <= 340 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import arrestor_contract as C
import cc0_assets as cc0
import hero_arrestor_vfx as HVFX
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
WIRE_RAD = 0.028
SHEAVE_YS = (-0.88, -0.68, -0.48, -0.28, 0.28, 0.48, 0.68, 0.88)  # Split 8+8 twin banks leaving +/-0.16m rod slot


def _make_obj(col: Any, name: str, bm: Any, mats_list: list[Any], parent: Any = None, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats_list:
        if m is not None: me.materials.append(m)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    if parent is not None: obj.parent = parent
    return obj


def _make_unit_tube_x(col: Any, name: str, radius: float, segs: int, mat: Any, parent: Any = None) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=1.0, matrix=Matrix.Translation((0.5, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    return _make_obj(col, name, bm, [mat], parent, smooth=True)


def _orient_unit_x(obj: Any, p0: tuple[float, float, float], p1: tuple[float, float, float]) -> float:
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    dist = max(1e-4, math.sqrt(dx * dx + dy * dy + dz * dz))
    obj.location, obj.scale = Vector(p0), (dist, 1.0, 1.0)
    obj.rotation_euler = Euler((0.0, -math.atan2(dz, math.hypot(dx, dy)), math.atan2(dy, dx)), "XYZ")
    return dist


def _dup_glb(col: Any, src_root: Any, name: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], scale: float | tuple[float, float, float], parent: Any = None) -> Any:
    dup = bpy.data.objects.new(name, None)
    dup.empty_display_type, dup.empty_display_size = "PLAIN_AXES", 0.12
    if parent is not None: dup.parent = parent
    dup.location, dup.scale = Vector(loc), (scale if isinstance(scale, tuple) else (scale, scale, scale))
    dup.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(dup)
    for ch in src_root.children:
        cp = ch.copy(); cp.name, cp.parent = f"{name}_{ch.name}", dup; col.objects.link(cp)
    return dup


def _rebind_glb_mat(root: Any, mat: Any) -> None:
    for ch in root.children:
        if ch.type == "MESH":
            for p in ch.data.polygons: p.use_smooth = True
            if ch.data.materials:
                for i in range(len(ch.data.materials)): ch.data.materials[i] = mat
            else:
                ch.data.materials.append(mat)


def _build_wires_and_fairleads(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build Wires #1-#4, 8 deck sheaves, bracketed continuous purchase cables into Mk 7 sheaves & 0.000mm Wire #3 V-snag."""
    fl_tpl = cc0.import_3d_asset(ASSETS_DIR / "mk7_fairlead_pulley_cad.glb", root_name="Hero_Fairlead_W1_Port", collection=col, ground_z0=False)
    _rebind_glb_mat(fl_tpl, mats["mk7_sheave_castiron"])
    fl_tpl.location, fl_tpl.scale = Vector((C.WIRE_X[0], C.WIRE_HALF_SPAN_Y, 0.015)), (1.15, 1.15, 1.15)
    wire3_fairleads: list[Any] = []
    for idx, wx in enumerate(C.WIRE_X, start=1):
        for s_nm, sy in (("Port", C.WIRE_HALF_SPAN_Y), ("Stbd", -C.WIRE_HALF_SPAN_Y)):
            fl = fl_tpl if (idx == 1 and s_nm == "Port") else _dup_glb(col, fl_tpl, f"Hero_Fairlead_W{idx}_{s_nm}", (wx, sy, 0.015), (0.0, 0.0, 0.0), 1.15)
            if idx == 3: wire3_fairleads.append(fl)
        if idx != 3:
            _orient_unit_x(_make_unit_tube_x(col, f"Hero_ArrestingWire_{idx}", WIRE_RAD, 20, mats["arresting_wire_steel"]), (wx, -C.WIRE_HALF_SPAN_Y, C.WIRE_Z), (wx, C.WIRE_HALF_SPAN_Y, C.WIRE_Z))
        for sy in (-8.5, -4.2, 4.2, 8.5):
            bm_s = bmesh.new(); bmesh.ops.create_cube(bm_s, size=1.0, matrix=Matrix.Translation((wx, sy, 0.020)) @ Matrix.Diagonal((0.18, 0.06, 0.04, 1.0)))
            _make_obj(col, f"Hero_WireLeaf_W{idx}_{sy:+.0f}", bm_s, [mats["tailhook_forged_steel"]], smooth=False)

    # Continuous steel purchase cables from Mk 7 crosshead sheaves -> floor-bolted turning sheaves -> deck fairlead plates!
    drop_sheaves: list[Any] = []
    bm_br = bmesh.new()
    for s_nm, sy_edge, sy_drop, sy_shv in (("Port", C.WIRE_HALF_SPAN_Y, 2.35, 0.88), ("Stbd", -C.WIRE_HALF_SPAN_Y, -2.35, -0.88)):
        p_deck = (C.WIRE3_X, sy_edge, 0.02)
        p_top = (C.WIRE3_X, sy_drop, -0.58)
        p_bot = (C.WIRE3_X, sy_drop, C.MK7_Z)
        p_mk7 = (C.MK7_ANCHOR_SHEAVE_X, sy_shv, C.MK7_Z + 0.37)
        for seg_nm, pa, pb in (("Inboard", p_deck, p_top), ("VertDrop", p_top, p_bot), ("FeedMk7", p_bot, p_mk7)):
            _orient_unit_x(_make_unit_tube_x(col, f"Hero_Mk7_DropCable_{s_nm}_{seg_nm}", 0.028, 18, mats["arresting_wire_steel"]), pa, pb)
        # Solid cast-iron floor pedestal under lower turning sheave + steel deck hanger bracket on upper turning sheave (ZERO floating!)
        bmesh.ops.create_cube(bm_br, size=1.0, matrix=Matrix.Translation((C.WIRE3_X, sy_drop, 0.5 * (C.MK7_FLOOR_Z + C.MK7_Z))) @ Matrix.Diagonal((0.44, 0.32, abs(C.MK7_Z - C.MK7_FLOOR_Z), 1.0)))
        bmesh.ops.create_cube(bm_br, size=1.0, matrix=Matrix.Translation((C.WIRE3_X, sy_drop, C.MK7_FLOOR_Z + 0.08)) @ Matrix.Diagonal((0.76, 0.62, 0.16, 1.0)))
        bmesh.ops.create_cube(bm_br, size=1.0, matrix=Matrix.Translation((C.WIRE3_X, sy_drop, -0.44)) @ Matrix.Diagonal((0.46, 0.34, 0.24, 1.0)))
        drop_sheaves.append(_dup_glb(col, fl_tpl, f"Hero_Mk7_DropSheave_{s_nm}_Top", p_top, (90.0, 0.0, 0.0), 1.05))
        drop_sheaves.append(_dup_glb(col, fl_tpl, f"Hero_Mk7_DropSheave_{s_nm}_Bot", p_bot, (90.0, 0.0, 0.0), 1.05))
    bmesh.ops.recalc_face_normals(bm_br, faces=bm_br.faces)
    _make_obj(col, "Hero_Mk7_TurningSheavePedestals", bm_br, [mats["mk7_sheave_castiron"]], smooth=False)

    w3_port = _make_unit_tube_x(col, "Hero_Wire3_Port", WIRE_RAD, 24, mats["arresting_wire_steel"])
    w3_stbd = _make_unit_tube_x(col, "Hero_Wire3_Stbd", WIRE_RAD, 24, mats["arresting_wire_steel"])
    w3_glow_p = _make_unit_tube_x(col, "VFX_Wire3_TensionPulse_Port", 0.072, 20, mats["wire_tension_glow"])
    w3_glow_s = _make_unit_tube_x(col, "VFX_Wire3_TensionPulse_Stbd", 0.072, 20, mats["wire_tension_glow"])
    w3_glow_p.visible_shadow = w3_glow_s.visible_shadow = False
    hl_w3_mat = mats["gold_highlight"].copy(); hl_w3_mat.name = "Mat_Highlight_Wire3"
    rot_x90 = Matrix.Rotation(math.pi * 0.5, 4, "X")

    def _sleeve(name: str, rad: float, dep: float, mat: Any, parent: Any = None, cap: bool = False) -> Any:
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=cap, segments=22, radius1=rad, radius2=rad, depth=dep, matrix=rot_x90)
        return _make_obj(col, name, bm, [mat], parent)

    w3_wrap = _sleeve("Hero_Wire3_JawWrap", WIRE_RAD * 1.18, 0.14, mats["arresting_wire_steel"], cap=True)
    w3_hl = _sleeve("Hero_Wire3_HighlightSleeve", WIRE_RAD * 1.42, 0.28, hl_w3_mat, w3_wrap)
    w3_heat = _sleeve("VFX_Wire3_HeatGlow", WIRE_RAD * 1.65, 0.22, mats["wire_tension_glow"], w3_wrap)
    w3_heat.visible_shadow = False
    if (n := hl_w3_mat.node_tree.nodes.get("Highlight_Glow")) is not None: SA.animate_highlight_pulse(n, 1184, 1230, 1340, peak_val=2.8, base_val=0.0)
    if (n := mats["wire_tension_glow"].node_tree.nodes.get("Wire_Heat_Glow")) is not None: SA.animate_highlight_pulse(n, 1186, 1320, 1715, peak_val=6.5, base_val=0.0)
    SA.keyframe_visibility(w3_wrap, [(1188, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    for g_obj in (w3_heat, w3_glow_p, w3_glow_s):
        SA.keyframe_visibility(g_obj, [(1188, 1720)], total_frames=C.TOTAL_FRAMES)
    return {"w3_port": w3_port, "w3_stbd": w3_stbd, "w3_glow_p": w3_glow_p, "w3_glow_s": w3_glow_s, "w3_wrap": w3_wrap, "w3_hl": w3_hl, "w3_fairleads": wire3_fairleads, "drop_sheaves": drop_sheaves}


def _add_annulus(bm: Any, xa: float, xb: float, ri: float, ro: float, segs: int, mat_idx: int = 0) -> None:
    """Add watertight hollow annular ring along X=[xa..xb] centered at (0, MK7_Z) for gland clearance."""
    r0o, r0i, r1o, r1i = [], [], [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        cy, cz = math.cos(ang), math.sin(ang)
        r0o.append(bm.verts.new((xa, ro * cy, C.MK7_Z + ro * cz)))
        r0i.append(bm.verts.new((xa, ri * cy, C.MK7_Z + ri * cz)))
        r1o.append(bm.verts.new((xb, ro * cy, C.MK7_Z + ro * cz)))
        r1i.append(bm.verts.new((xb, ri * cy, C.MK7_Z + ri * cz)))
    for i in range(segs):
        j = (i + 1) % segs
        for q in ((r0o[i], r1o[i], r1o[j], r0o[j]), (r0i[j], r1i[j], r1i[i], r0i[i]), (r0o[i], r0o[j], r0i[j], r0i[i]), (r1i[i], r1i[j], r1o[j], r1o[i])):
            bm.faces.new(q).material_index = mat_idx


def _build_cutaway_cylinder(col: Any, mats: dict[str, Any]) -> Any:
    """Build 80mm-wall CNC-beveled cutaway Mk 7 barrel opened 140deg toward -Y/+Z for steep elevated X-ray camera."""
    bm, x_a, x_b, r_out, r_in, n_arc = bmesh.new(), 18.06, 24.50, 0.5 * C.MK7_CYL_OD_M, 0.360, 40
    a0, a1 = math.radians(-155.0), math.radians(65.0)  # Solid bottom/-Z & back/+Y; wide 140deg -Y/+Z cutaway window!
    rings = []
    for x in (x_a, x_b):
        ro, ri = [], []
        for i in range(n_arc + 1):
            ang = C.lerp(a0, a1, i / n_arc)
            cy, cz = math.cos(ang), math.sin(ang)
            ro.append(bm.verts.new((x, r_out * cy, C.MK7_Z + r_out * cz)))
            ri.append(bm.verts.new((x, r_in * cy, C.MK7_Z + r_in * cz)))
        rings.append((ro, ri))
    for i in range(n_arc):
        bm.faces.new((rings[0][0][i], rings[1][0][i], rings[1][0][i + 1], rings[0][0][i + 1])).material_index = 0
        bm.faces.new((rings[0][1][i + 1], rings[1][1][i + 1], rings[1][1][i], rings[0][1][i])).material_index = 2
        for q in ((rings[0][0][i], rings[0][0][i + 1], rings[0][1][i + 1], rings[0][1][i]), (rings[1][1][i], rings[1][1][i + 1], rings[1][0][i + 1], rings[1][0][i])):
            bm.faces.new(q).material_index = 1
    for q in ((rings[0][0][0], rings[0][1][0], rings[1][1][0], rings[1][0][0]), (rings[0][1][n_arc], rings[0][0][n_arc], rings[1][0][n_arc], rings[1][1][n_arc])):
        bm.faces.new(q).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cut_edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(45.0)]
    bmesh.ops.bevel(bm, geom=cut_edges, offset=0.006, segments=2, affect="EDGES", clamp_overlap=True, material=1)
    for cx, dep, rad in ((17.78, 0.56, r_out + 0.02), (17.58, 0.16, r_out + 0.11)):
        m = Matrix.Translation((cx, 0.0, C.MK7_Z)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=44, radius1=rad, radius2=rad, depth=dep, matrix=m)["verts"]:
            for f in v.link_faces:
                f.material_index = 0
    _add_annulus(bm, 24.50, 24.84, 0.125, r_out + 0.02, 44, 0)
    _add_annulus(bm, 24.84, 25.00, 0.125, r_out + 0.11, 44, 0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    barrel = _make_obj(col, "Hero_Mk7_CutawayBarrel", bm, [mats["mk7_navy_machinery"], mats["mk7_cutaway_bevel"], mats["mk7_inner_bore"]], smooth=True)
    bm_c = bmesh.new()
    for sx in (18.90, 23.60):
        r_s = r_out + 0.008
        arc = [(r_s * math.cos(C.lerp(math.radians(-112.0), math.radians(-50.0), i / 10)), C.MK7_Z + r_s * math.sin(C.lerp(math.radians(-112.0), math.radians(-50.0), i / 10))) for i in range(11)]
        for i in range(10):
            (y0, z0), (y1, z1) = arc[i], arc[i + 1]
            q0 = [bm_c.verts.new((sx - 0.18, y, z)) for y, z in ((y0, z0), (y1, z1), (y1, -4.92), (y0, -4.92))]
            q1 = [bm_c.verts.new((sx + 0.18, y, z)) for y, z in ((y0, z0), (y1, z1), (y1, -4.92), (y0, -4.92))]
            bm_c.faces.new(tuple(reversed(q0))); bm_c.faces.new(tuple(q1))
            for k in range(4):
                kn = (k + 1) % 4
                if (k == 1 and i < 9) or (k == 3 and i > 0): continue
                bm_c.faces.new((q0[k], q0[kn], q1[kn], q1[k]))
        bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation((sx, 0.0, -4.985)) @ Matrix.Diagonal((0.52, 1.56, 0.126, 1.0)))
        for gx in (-0.21, 0.21):
            for gy in (-0.42, 0.42):
                bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation((sx + gx, gy, -4.77)) @ Matrix.Diagonal((0.065, 0.22, 0.30, 1.0)))
        for bx in (-0.18, 0.18):
            for by in (-0.64, -0.34, 0.34, 0.64):
                m_b = Matrix.Translation((sx + bx, by, -4.895))
                for v in bmesh.ops.create_cone(bm_c, cap_ends=True, segments=6, radius1=0.028, radius2=0.028, depth=0.056, matrix=m_b)["verts"]:
                    for f in v.link_faces:
                        f.material_index = 1
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    _make_obj(col, "Hero_Mk7_BarrelSaddles", bm_c, [mats["mk7_navy_machinery"], mats["mk7_cutaway_bevel"]], smooth=False)
    return barrel


def _add_pillow_block(bm: Any, bx: float, cy: float, bz: float, hy: float, rot_x90: Matrix) -> None:
    """Tapered beveled cast-iron pillow-block bearing housing (strictly Z <= bz + 0.14m) with bolted cap."""
    z_bot, z_top = bz - 0.85, bz - 0.015
    vs = [bm.verts.new((bx + sx, cy + sy, z)) for z, dx in ((z_bot, 0.28), (z_top, 0.148)) for sy in (-hy, hy) for sx in (-dx, dx)]
    ped_fs = [bm.faces.new(tuple(vs[k] for k in idx)) for idx in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))]
    bmesh.ops.bevel(bm, geom=list({e for f in ped_fs for e in f.edges}), offset=0.008, segments=2, affect="EDGES", clamp_overlap=True, material=0)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.136, radius2=0.136, depth=2.0 * hy + 0.010, matrix=Matrix.Translation((bx, cy, bz)) @ rot_x90)
    for ox in (-0.118, 0.118):
        for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.020, radius2=0.020, depth=0.044, matrix=Matrix.Translation((bx + ox, cy, bz + 0.112)))["verts"]:
            for f in v.link_faces:
                f.material_index = 1


def _build_mk7_engine(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build Below-Deck Mk 7 Mod 3 Arresting Engine: GLB hardware, CNC cutaway, piston, 4000 PSI oil & split sheaves."""
    cyl_glb = cc0.import_3d_asset(ASSETS_DIR / "mk7_hydraulic_cylinder.glb", root_name="Hero_Mk7_RealHydHardware", collection=col, ground_z0=False)
    cyl_glb.location, cyl_glb.scale = Vector((16.55, 0.92, C.MK7_Z - 0.10)), (0.85, 0.85, 0.85)
    cyl_glb.rotation_euler = Euler((0.0, 0.0, -math.pi * 0.5), "XYZ")
    for ch in cyl_glb.children:
        if ch.type == "MESH":
            mat_c = mats["oleo_chrome"] if ("piston" in ch.name.lower() or "bolt" in ch.name.lower()) else mats["mk7_navy_machinery"]
            for i in range(len(ch.data.materials)): ch.data.materials[i] = mat_c
            if not ch.data.materials: ch.data.materials.append(mat_c)

    barrel = _build_cutaway_cylinder(col, mats)
    rot_y90 = Matrix.Rotation(math.pi * 0.5, 4, "Y")

    bm_v = bmesh.new()
    bmesh.ops.create_cone(bm_v, cap_ends=True, segments=28, radius1=0.16, radius2=0.16, depth=0.46, matrix=Matrix.Translation((18.35, -0.42, C.MK7_Z + 0.50)))
    bmesh.ops.create_cone(bm_v, cap_ends=True, segments=24, radius1=0.075, radius2=0.075, depth=0.58, matrix=Matrix.Translation((18.65, -0.42, C.MK7_Z + 0.66)) @ rot_y90)
    _make_obj(col, "Hero_Mk7_OrificeValve_Brass", bm_v, [mats["mk7_brass_valve"]])
    bm_w = bmesh.new()
    bmesh.ops.create_cone(bm_w, cap_ends=True, segments=24, radius1=0.22, radius2=0.22, depth=0.04, matrix=Matrix.Translation((18.35, -0.66, C.MK7_Z + 0.50)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    _make_obj(col, "Hero_Mk7_OrificeWheel_Red", bm_w, [mats["valve_safety_red"]])

    fluid = _make_unit_tube_x(col, "Hero_Mk7_HydraulicFluid", 0.346, 36, mats["hydraulic_fluid"])
    fluid.location, fluid.visible_shadow = Vector((18.08, 0.0, C.MK7_Z)), False

    ram_root = bpy.data.objects.new("Hero_Mk7_PistonCrosshead_Root", None)
    ram_root.empty_display_type, ram_root.empty_display_size = "PLAIN_AXES", 0.20
    ram_root.location = Vector((C.MK7_PISTON_START_X, 0.0, C.MK7_Z))
    col.objects.link(ram_root)

    ch_dx = C.MK7_CROSSHEAD_START_X - C.MK7_PISTON_START_X
    rod_len = ch_dx - 0.31
    bm_p = bmesh.new()
    bmesh.ops.create_cone(bm_p, cap_ends=True, segments=40, radius1=0.352, radius2=0.352, depth=0.32, matrix=rot_y90)
    bmesh.ops.create_cone(bm_p, cap_ends=True, segments=32, radius1=0.115, radius2=0.115, depth=rod_len, matrix=Matrix.Translation((0.16 + 0.5 * rod_len, 0.0, 0.0)) @ rot_y90)
    _make_obj(col, "Hero_Mk7_ChromePistonRam", bm_p, [mats["oleo_chrome"]], ram_root)

    hl_p_mat = mats["gold_highlight"].copy(); hl_p_mat.name = "Mat_Highlight_Mk7Piston"
    bm_s = bmesh.new()
    for ox in (-0.10, 0.10):
        bmesh.ops.create_cone(bm_s, cap_ends=True, segments=36, radius1=0.359, radius2=0.359, depth=0.08, matrix=Matrix.Translation((ox, 0.0, 0.0)) @ rot_y90)
    bmesh.ops.bevel(bm_s, geom=[e for e in bm_s.edges if e.calc_face_angle(0.0) > math.radians(45.0)], offset=0.008, segments=2, affect="EDGES", clamp_overlap=True)
    _make_obj(col, "Hero_Mk7_PistonHighlightSeals", bm_s, [hl_p_mat], ram_root)
    if (n := hl_p_mat.node_tree.nodes.get("Highlight_Glow")) is not None:
        SA.animate_highlight_pulse(n, 1445, 1567, 1705, peak_val=4.2, base_val=0.40)

    rot_x90 = Matrix.Rotation(math.pi * 0.5, 4, "X")
    axle_segs = ((-1.08, -0.972), (-0.788, -0.772), (-0.588, -0.572), (-0.388, -0.372), (-0.188, -0.166), (0.166, 0.188), (0.372, 0.388), (0.572, 0.588), (0.772, 0.788), (0.972, 1.08))
    for label, par, bx in (("Anchor", None, C.MK7_ANCHOR_SHEAVE_X), ("Crosshead", ram_root, ch_dx)):
        bz = C.MK7_Z if par is None else 0.0
        bm_f = bmesh.new()
        for ya, yb in axle_segs:
            bmesh.ops.create_cone(bm_f, cap_ends=True, segments=24, radius1=0.095, radius2=0.095, depth=yb - ya, matrix=Matrix.Translation((bx, 0.5 * (ya + yb), bz)) @ rot_x90)
        for cy, hy in ((-1.035, 0.045), (1.035, 0.045), (-0.165, 0.0225), (0.165, 0.0225)):
            _add_pillow_block(bm_f, bx, cy, bz, hy, rot_x90)
        if par is not None:
            bmesh.ops.create_cube(bm_f, size=1.0, matrix=Matrix.Translation((bx, 0.0, bz)) @ Matrix.Diagonal((0.24, 0.24, 0.24, 1.0)))
        bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        _make_obj(col, f"Hero_Mk7_{label}Frame", bm_f, [mats["mk7_sheave_castiron"], mats["mk7_cutaway_bevel"]], par)

    sh_sc = (0.80, 0.68, 0.80)
    sh_tpl = cc0.import_3d_asset(ASSETS_DIR / "mk7_sheave_pulley_castiron.glb", root_name="Hero_Mk7_Sheave_Fixed_0", collection=col, ground_z0=False)
    _rebind_glb_mat(sh_tpl, mats["mk7_sheave_castiron"])
    sh_tpl.location, sh_tpl.scale = Vector((C.MK7_ANCHOR_SHEAVE_X, SHEAVE_YS[0], C.MK7_Z)), sh_sc

    sheaves: list[Any] = [sh_tpl]
    for i, sy in enumerate(SHEAVE_YS):
        if i > 0:
            sheaves.append(_dup_glb(col, sh_tpl, f"Hero_Mk7_Sheave_Fixed_{i}", (C.MK7_ANCHOR_SHEAVE_X, sy, C.MK7_Z), (0.0, 0.0, 0.0), sh_sc))
        sheaves.append(_dup_glb(col, sh_tpl, f"Hero_Mk7_Sheave_Move_{i}", (ch_dx, sy, 0.0), (0.0, 0.0, 0.0), sh_sc, ram_root))

    reeve_cables: list[Any] = []
    for i, sy in enumerate(SHEAVE_YS):
        for s_tag, dz in (("Top", 0.37), ("Bot", -0.37)):
            rc = _make_unit_tube_x(col, f"Hero_Mk7_ReeveCable_{i}_{s_tag}", 0.017, 12, mats["arresting_wire_steel"])
            rc.location = Vector((C.MK7_ANCHOR_SHEAVE_X, sy, C.MK7_Z + dz))
            reeve_cables.append(rc)
    arrows = HVFX.build_hydraulic_pressure_arrows(col, mats)
    return {"barrel": barrel, "fluid": fluid, "ram_root": ram_root, "sheaves": sheaves, "reeve_cables": reeve_cables, "arrows": arrows}


def _animate_all(wires: dict[str, Any], mk7: dict[str, Any], vfx: dict[str, Any], mats: dict[str, Any]) -> None:
    kfs = SA.collect_adaptive_keyframes(total_frames=C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=4, dense_windows=((194, 240), (1184, 1260), (1410, 1520), (1558, 1600), (1700, 1775), (1828, 1890)))
    hyd_val = mats["hydraulic_fluid"].node_tree.nodes.get("Hydraulic_Glow")
    pulse_ph = mats["wire_tension_glow"].node_tree.nodes.get("Wire_Pulse_Phase")

    for fi in kfs:
        ff = float(fi)
        apex = C.tailhook_world_tip(ff) if ff >= 1188.0 else (C.WIRE3_X, 0.0, C.WIRE_Z)
        for obj, pt0 in (
            (wires["w3_port"], (C.WIRE3_X, C.WIRE_HALF_SPAN_Y, C.WIRE_Z)),
            (wires["w3_stbd"], (C.WIRE3_X, -C.WIRE_HALF_SPAN_Y, C.WIRE_Z)),
            (wires["w3_glow_p"], (C.WIRE3_X, C.WIRE_HALF_SPAN_Y, C.WIRE_Z)),
            (wires["w3_glow_s"], (C.WIRE3_X, -C.WIRE_HALF_SPAN_Y, C.WIRE_Z)),
        ):
            _orient_unit_x(obj, pt0, apex)
            for prop in ("location", "rotation_euler", "scale"): obj.keyframe_insert(prop, frame=fi)
        wires["w3_wrap"].location = Vector(apex); wires["w3_wrap"].keyframe_insert("location", frame=fi)

        px, cx, rot_y = C.mk7_piston_x(ff), C.mk7_crosshead_x(ff), C.sheave_rotation_rad(ff)
        mk7["ram_root"].location = Vector((px, 0.0, C.MK7_Z)); mk7["ram_root"].keyframe_insert("location", frame=fi)
        mk7["fluid"].scale = (max(0.25, px - 0.17 - 18.08), 1.0, 1.0); mk7["fluid"].keyframe_insert("scale", frame=fi)
        span_x = max(0.30, cx - C.MK7_ANCHOR_SHEAVE_X)
        for rc in mk7["reeve_cables"]:
            rc.scale = (span_x, 1.0, 1.0); rc.keyframe_insert("scale", frame=fi)
        for sh in mk7["sheaves"]:
            sh.rotation_euler = Euler((0.0, rot_y, 0.0), "XYZ"); sh.keyframe_insert("rotation_euler", frame=fi)
        for fl in wires["w3_fairleads"]:
            fl.rotation_euler = Euler((0.0, 0.0, rot_y), "XYZ"); fl.keyframe_insert("rotation_euler", frame=fi)
        for ds in wires["drop_sheaves"]:
            ds.rotation_euler = Euler((math.pi * 0.5, rot_y, 0.0), "XYZ"); ds.keyframe_insert("rotation_euler", frame=fi)
        if hyd_val is not None:
            hyd_val.outputs[0].default_value = 0.55 + 1.75 * (C.hydraulic_pressure_psi(ff) / 4200.0)
            hyd_val.outputs[0].keyframe_insert("default_value", frame=fi)
        if pulse_ph is not None and ff >= 1188.0:
            pulse_ph.outputs[0].default_value = 0.24 * (ff - 1188.0)
            pulse_ph.outputs[0].keyframe_insert("default_value", frame=fi)

    HVFX.animate_deck_vfx(vfx, mats)
    HVFX.animate_xray_and_hyd_arrows(mk7["arrows"], mats)


def build_hero_mk7_and_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Wires #1-#4, Vertical Deck-Drop Fairlead Runs, Cutaway Mk 7 Engine, Hydraulic Arrows & Deck VFX."""
    _ = local_roots
    wires, mk7, vfx = _build_wires_and_fairleads(col, mats), _build_mk7_engine(col, mats), HVFX.build_deck_vfx(col, mats)
    _animate_all(wires, mk7, vfx, mats)
    print(f"[HeroMk7VFX] Wires #1-#4 + vertical drop fairleads + Mk 7 cutaway + {len(mk7['sheaves'])} sheaves + {len(mk7['arrows'])} hyd arrows ready.", flush=True)
    return {"wires": wires, "mk7": mk7, "vfx": vfx}

