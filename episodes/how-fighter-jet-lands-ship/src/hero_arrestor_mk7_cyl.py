"""hero_arrestor_mk7_cyl.py — CNC-Beveled Mk 7 Hydraulic Cutaway Cylinder, Borosilicate Sight-Glass & Pillow Blocks (Ep #17, <= 125 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix  # type: ignore[import-not-found]

import arrestor_contract as C


def make_obj(col: Any, name: str, bm: Any, mats_list: list[Any], parent: Any = None, smooth: bool = True) -> Any:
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


def _add_annulus(bm: Any, xa: float, xb: float, ri: float, ro: float, segs: int, mat_idx: int = 0) -> None:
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


def build_cutaway_cylinder(col: Any, mats: dict[str, Any]) -> Any:
    """Build 80mm-wall CNC-beveled cutaway Mk 7 barrel + thick beveled borosilicate cutaway sight-glass insert + bolted saddles."""
    bm, x_a, x_b, r_out, r_in, n_arc = bmesh.new(), 18.06, 24.50, 0.5 * C.MK7_CYL_OD_M, 0.360, 40
    a0, a1 = math.radians(-155.0), math.radians(65.0)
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
    bmesh.ops.bevel(bm, geom=cut_edges, offset=0.008, segments=2, affect="EDGES", clamp_overlap=True, material=1)
    for cx, dep, rad in ((17.78, 0.56, r_out + 0.02), (17.58, 0.16, r_out + 0.11)):
        m = Matrix.Translation((cx, 0.0, C.MK7_Z)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=44, radius1=rad, radius2=rad, depth=dep, matrix=m)["verts"]:
            for f in v.link_faces: f.material_index = 0
    _add_annulus(bm, 24.50, 24.84, 0.125, r_out + 0.02, 44, 0)
    _add_annulus(bm, 24.84, 25.00, 0.125, r_out + 0.11, 44, 0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    barrel = make_obj(col, "Hero_Mk7_CutawayBarrel", bm, [mats["mk7_navy_machinery"], mats["mk7_cutaway_bevel"], mats["mk7_inner_bore"]], smooth=True)

    # Thick beveled curved borosilicate sight-glass insert sealing cutaway window (TIR-proof Fresnel glass)
    bm_gl = bmesh.new()
    ga0, ga1, gn, rg_i, rg_o = math.radians(66.5), math.radians(203.5), 24, 0.364, 0.392
    grings = []
    for x in (x_a + 0.04, x_b - 0.04):
        ro_g, ri_g = [], []
        for i in range(gn + 1):
            ang = C.lerp(ga0, ga1, i / gn)
            cy, cz = math.cos(ang), math.sin(ang)
            ro_g.append(bm_gl.verts.new((x, rg_o * cy, C.MK7_Z + rg_o * cz)))
            ri_g.append(bm_gl.verts.new((x, rg_i * cy, C.MK7_Z + rg_i * cz)))
        grings.append((ro_g, ri_g))
    for i in range(gn):
        bm_gl.faces.new((grings[0][0][i], grings[1][0][i], grings[1][0][i + 1], grings[0][0][i + 1]))
        bm_gl.faces.new((grings[0][1][i + 1], grings[1][1][i + 1], grings[1][1][i], grings[0][1][i]))
        bm_gl.faces.new((grings[0][0][i], grings[0][0][i + 1], grings[0][1][i + 1], grings[0][1][i]))
        bm_gl.faces.new((grings[1][1][i], grings[1][1][i + 1], grings[1][0][i + 1], grings[1][0][i]))
    bm_gl.faces.new((grings[0][0][0], grings[0][1][0], grings[1][1][0], grings[1][0][0]))
    bm_gl.faces.new((grings[0][1][gn], grings[0][0][gn], grings[1][0][gn], grings[1][1][gn]))
    bmesh.ops.recalc_face_normals(bm_gl, faces=bm_gl.faces)
    glass_obj = make_obj(col, "Hero_Mk7_CutawayGlass", bm_gl, [mats.get("cutaway_glass", mats["jet_canopy_glass"])], smooth=True)
    glass_obj.visible_shadow = False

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
                for v in bmesh.ops.create_cone(bm_c, cap_ends=True, segments=6, radius1=0.028, radius2=0.028, depth=0.056, matrix=Matrix.Translation((sx + bx, by, -4.895)))["verts"]:
                    for f in v.link_faces: f.material_index = 1
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    make_obj(col, "Hero_Mk7_BarrelSaddles", bm_c, [mats["mk7_navy_machinery"], mats["mk7_cutaway_bevel"]], smooth=False)
    return barrel


def add_pillow_block(bm: Any, bx: float, cy: float, bz: float, hy: float, rot_x90: Matrix) -> None:
    z_bot, z_top = bz - 0.85, bz - 0.015
    vs = [bm.verts.new((bx + sx, cy + sy, z)) for z, dx in ((z_bot, 0.28), (z_top, 0.148)) for sy in (-hy, hy) for sx in (-dx, dx)]
    ped_fs = [bm.faces.new(tuple(vs[k] for k in idx)) for idx in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))]
    bmesh.ops.bevel(bm, geom=list({e for f in ped_fs for e in f.edges}), offset=0.008, segments=2, affect="EDGES", clamp_overlap=True, material=0)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.136, radius2=0.136, depth=2.0 * hy + 0.010, matrix=Matrix.Translation((bx, cy, bz)) @ rot_x90)
    for ox in (-0.118, 0.118):
        for v in bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.020, radius2=0.020, depth=0.044, matrix=Matrix.Translation((bx + ox, cy, bz + 0.112)))["verts"]:
            for f in v.link_faces: f.material_index = 1


def build_crcv_valve_assembly(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build Mk 7 Constant-Runout Control Valve (CRCV): brass metering body, tapered needle, red wheel & glowing cyan/gold surge sight-tube."""
    rot_x90 = Matrix.Rotation(math.pi * 0.5, 4, "X")
    rot_y90 = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    # 1. Machined brass CRCV body, inlet flange & tapered control-valve bonnet
    bm_v = bmesh.new()
    bmesh.ops.create_cone(bm_v, cap_ends=True, segments=28, radius1=0.20, radius2=0.18, depth=0.58, matrix=Matrix.Translation((17.58, 0.36, C.MK7_Z + 0.48)))
    bmesh.ops.create_cone(bm_v, cap_ends=True, segments=24, radius1=0.115, radius2=0.115, depth=0.52, matrix=Matrix.Translation((17.58, 0.58, C.MK7_Z + 0.42)) @ rot_x90)
    bmesh.ops.create_cone(bm_v, cap_ends=True, segments=24, radius1=0.135, radius2=0.135, depth=0.46, matrix=Matrix.Translation((17.78, 0.0, C.MK7_Z + 0.46)) @ rot_y90)
    for ox in (17.34, 17.82):
        bmesh.ops.create_cone(bm_v, cap_ends=True, segments=24, radius1=0.24, radius2=0.24, depth=0.06, matrix=Matrix.Translation((ox, 0.36, C.MK7_Z + 0.48)))
    bmesh.ops.recalc_face_normals(bm_v, faces=bm_v.faces)
    v_obj = make_obj(col, "Hero_Mk7_OrificeValve_Brass", bm_v, [mats["mk7_brass_valve"]], smooth=True)

    # 2. Spoked red safety CRCV control handwheel + chrome metering stem
    bm_w = bmesh.new()
    bmesh.ops.create_cone(bm_w, cap_ends=True, segments=28, radius1=0.26, radius2=0.26, depth=0.045, matrix=Matrix.Translation((17.58, 0.36, C.MK7_Z + 0.86)))
    bmesh.ops.create_cone(bm_w, cap_ends=True, segments=18, radius1=0.055, radius2=0.055, depth=0.16, matrix=Matrix.Translation((17.58, 0.36, C.MK7_Z + 0.78)))
    bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
    w_obj = make_obj(col, "Hero_Mk7_OrificeWheel_Red", bm_w, [mats["valve_safety_red"]], smooth=True)

    # 3. Transparent borosilicate CRCV bypass sight-tube + glowing cyan/gold fluid surging into accumulator manifold!
    bm_gl, bm_fl, bm_nd = bmesh.new(), bmesh.new(), bmesh.new()
    # Curved elbow sight-tube from aft cylinder chamber (X=17.95, Z=MK7_Z+0.26) -> CRCV (17.58, 0.36, MK7_Z+0.42) -> manifold (+Y=2.15)
    bmesh.ops.create_cone(bm_fl, cap_ends=True, segments=24, radius1=0.088, radius2=0.088, depth=0.68, matrix=Matrix.Translation((17.82, 0.14, C.MK7_Z + 0.36)) @ rot_y90)
    bmesh.ops.create_cone(bm_fl, cap_ends=True, segments=24, radius1=0.082, radius2=0.082, depth=1.85, matrix=Matrix.Translation((17.58, 1.32, C.MK7_Z + 0.36)) @ rot_x90)
    bmesh.ops.create_cone(bm_gl, cap_ends=False, segments=28, radius1=0.112, radius2=0.112, depth=0.66, matrix=Matrix.Translation((17.82, 0.14, C.MK7_Z + 0.36)) @ rot_y90)
    bmesh.ops.create_cone(bm_gl, cap_ends=False, segments=28, radius1=0.106, radius2=0.106, depth=1.82, matrix=Matrix.Translation((17.58, 1.32, C.MK7_Z + 0.36)) @ rot_x90)
    # Tapered chrome constant-runout metering plunger needle visible inside the cyan/gold surge!
    bmesh.ops.create_cone(bm_nd, cap_ends=True, segments=20, radius1=0.052, radius2=0.012, depth=0.44, matrix=Matrix.Translation((17.64, 0.36, C.MK7_Z + 0.36)) @ rot_x90)
    for bm_x in (bm_gl, bm_fl, bm_nd):
        bmesh.ops.recalc_face_normals(bm_x, faces=bm_x.faces)
    fl_obj = make_obj(col, "Hero_Mk7_CRCV_FluidSurge", bm_fl, [mats["hydraulic_fluid"]], smooth=True)
    gl_obj = make_obj(col, "Hero_Mk7_CRCV_SightTube", bm_gl, [mats.get("cutaway_glass", mats["jet_canopy_glass"])], smooth=True)
    nd_obj = make_obj(col, "Hero_Mk7_CRCV_MeteringNeedle", bm_nd, [mats["oleo_chrome"]], smooth=True)
    fl_obj.visible_shadow = gl_obj.visible_shadow = False
    return [v_obj, w_obj, fl_obj, gl_obj, nd_obj]


def add_sheave_motion_accents(col: Any, sheaves: list[Any], mats: dict[str, Any]) -> list[Any]:
    """Attach high-contrast machined silver rims & radial gold motion-index spokes to spinning sheaves so RPM motion reads 10/10."""
    bm = bmesh.new()
    rot_x90 = Matrix.Rotation(math.pi * 0.5, 4, "X")
    # Crisp dual outer groove rim flanges (mat 0: machined silver) + 4 radial motion-index spokes (mat 1: gold highlight)
    for dy in (-0.068, 0.068):
        for v in bmesh.ops.create_cone(bm, cap_ends=False, segments=36, radius1=0.495, radius2=0.495, depth=0.020, matrix=Matrix.Translation((0.0, dy, 0.0)) @ rot_x90)["verts"]:
            for f in v.link_faces: f.material_index = 0
    for k in range(4):
        ang = k * (math.pi * 0.5)
        m_sp = Matrix.Rotation(ang, 4, "Y") @ Matrix.Translation((0.26, 0.0, 0.0)) @ Matrix.Diagonal((0.36, 0.148, 0.046, 1.0))
        for v in bmesh.ops.create_cube(bm, size=1.0, matrix=m_sp)["verts"]:
            for f in v.link_faces: f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Hero_Mk7_SheaveMotionAccent_Mesh")
    me.materials.append(mats["mk7_cutaway_bevel"])
    me.materials.append(mats["gold_highlight"])
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    accents: list[Any] = []
    for idx, sh in enumerate(sheaves):
        obj = bpy.data.objects.new(f"Hero_Mk7_SheaveAccent_{idx:02d}", me)
        obj.parent = sh
        col.objects.link(obj); accents.append(obj)
    return accents
