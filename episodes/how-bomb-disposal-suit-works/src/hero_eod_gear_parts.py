"""hero_eod_gear_parts.py — Rear Cooling Backpack, Helmet Tactical Rails, EOD Render-Safe Tool & M112 C4 IED (<= 270 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import eod_contract as C
import hero_eod_blast_vfx as BV
import studio_animation as SA

VEC3 = tuple[float, float, float]


def _make_hose_curve(col: Any, name: str, pts: list[VEC3], rad: float, mat: Any, parent: Any) -> Any:
    cu = bpy.data.curves.new(f"{name}_Curve", "CURVE")
    cu.dimensions, cu.resolution_u, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", 14, rad, 5, True
    cu.materials.append(mat)
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    sp.use_endpoint_u, sp.order_u = True, min(4, len(pts))
    for i, (x, y, z) in enumerate(pts):
        sp.points[i].co = (x, y, z, 1.0)
    obj = bpy.data.objects.new(name, cu)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def build_rear_cooling_backpack(col: Any, up: Any, dz: float, mats: dict[str, Any]) -> list[Any]:
    """Detailed Med-Eng EOD-9 rear blower/cooling backpack: matte shell, intake fan grill, dual hoses & steel clasps."""
    objs: list[Any] = []
    # 1. Contoured matte ballistic housing + recessed upper battery bay
    bm_sh = bmesh.new()
    bmesh.ops.create_cube(bm_sh, size=1.0, matrix=Matrix.Translation((-0.205, 0.0, 1.21)) @ Matrix.Diagonal((0.125, 0.285, 0.365, 1.0)))
    bmesh.ops.create_cube(bm_sh, size=1.0, matrix=Matrix.Translation((-0.238, 0.0, 1.32)) @ Matrix.Diagonal((0.068, 0.235, 0.135, 1.0)))
    bmesh.ops.create_cube(bm_sh, size=1.0, matrix=Matrix.Translation((-0.234, 0.0, 1.11)) @ Matrix.Diagonal((0.064, 0.245, 0.145, 1.0)))
    bmesh.ops.bevel(bm_sh, geom=list(bm_sh.edges), offset=0.012, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm_sh, faces=list(bm_sh.faces))
    objs.append(BV.mesh_from_bm(col, "EOD_CoolingPack_Shell", bm_sh, [mats["ceramic_chest_plate"]], up, (0.0, 0.0, dz), smooth=False))

    # 2. Recessed circular blower intake ring, horizontal louver vents, retention clasps & control switch box
    bm_hw = bmesh.new()
    m_fan = Matrix.Translation((-0.270, 0.0, 1.115)) @ Matrix.Rotation(math.radians(90.0), 4, "Y")
    bmesh.ops.create_cone(bm_hw, cap_ends=True, segments=24, radius1=0.056, radius2=0.052, depth=0.014, matrix=m_fan)
    bmesh.ops.create_cone(bm_hw, cap_ends=True, segments=20, radius1=0.020, radius2=0.018, depth=0.020, matrix=m_fan)
    for vz in (-0.036, -0.018, 0.0, 0.018, 0.036):
        bmesh.ops.create_cube(bm_hw, size=1.0, matrix=Matrix.Translation((-0.276, 0.0, 1.115 + vz)) @ Matrix.Diagonal((0.008, 0.098, 0.006, 1.0)))
    for vz in (1.285, 1.308, 1.331, 1.354):
        bmesh.ops.create_cube(bm_hw, size=1.0, matrix=Matrix.Translation((-0.274, 0.0, vz)) @ Matrix.Diagonal((0.008, 0.165, 0.009, 1.0)))
    # Top & bottom steel retention clasps + side power switch box + manifold couplings
    for sy in (-0.098, 0.098):
        for cz in (1.038, 1.385):
            bmesh.ops.create_cube(bm_hw, size=1.0, matrix=Matrix.Translation((-0.225, sy, cz)) @ Matrix.Diagonal((0.028, 0.034, 0.024, 1.0)))
        bmesh.ops.create_cone(bm_hw, cap_ends=True, segments=16, radius1=0.018, radius2=0.016, depth=0.036, matrix=Matrix.Translation((-0.205, sy * 0.72, 1.402)))
    bmesh.ops.create_cube(bm_hw, size=1.0, matrix=Matrix.Translation((-0.218, -0.152, 1.18)) @ Matrix.Diagonal((0.048, 0.024, 0.072, 1.0)))
    bmesh.ops.bevel(bm_hw, geom=list(bm_hw.edges), offset=0.0018, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm_hw, faces=list(bm_hw.faces))
    objs.append(BV.mesh_from_bm(col, "EOD_Backpack_Hardware", bm_hw, [mats["parkerized_steel"]], up, (0.0, 0.0, dz), smooth=False))

    # 3. Dual corrugated flexible cooling hoses arching cleanly from top blower manifolds into rear collar/helmet
    for idx, sy in enumerate((-1.0, 1.0)):
        pts = [
            (-0.205, sy * 0.071, 1.405 + dz),
            (-0.222, sy * 0.088, 1.475 + dz),
            (-0.175, sy * 0.094, 1.535 + dz),
            (-0.112, sy * 0.072, 1.548 + dz),
        ]
        objs.append(_make_hose_curve(col, f"EOD_Cooling_Hose_{idx}", pts, 0.014, mats["rubber_track"], up))
    return objs


def build_helmet_tactical_hardware(col: Any, helm_root: Any, mats: dict[str, Any]) -> list[Any]:
    """Tactical EOD helmet upgrades: curved brow-guard rail, twin LED work-lights, side comm pod & bottom rubber gasket."""
    bm_hw, bm_rb, bm_lens = bmesh.new(), bmesh.new(), bmesh.new()
    # Helmet local coords: -Y is front (+X world because helm_root rotZ=+90 deg!), -X is camera-facing (-Y world)
    for k in range(5):
        z_v = 0.048 + k * 0.0095
        bmesh.ops.create_cube(bm_hw, size=1.0, matrix=Matrix.Translation((0.0, -0.156, z_v)) @ Matrix.Rotation(math.radians(-14.0), 4, "X") @ Matrix.Diagonal((0.068, 0.009, 0.0038, 1.0)))
    # Curved brow-guard rail seated cleanly above upper visor rim (z_local ~ 0.198)
    nu_b = 24
    b_g = [
        [bm_rb.verts.new(((0.132 + dr) * math.sin(math.radians(-68.0 + 136.0 * iu / nu_b)), -(0.150 + dr) * math.cos(math.radians(-68.0 + 136.0 * iu / nu_b)), 0.198 + dz)) for iu in range(nu_b + 1)]
        for dr, dz in ((-0.006, -0.006), (0.011, -0.005), (0.008, 0.007), (-0.006, 0.007))
    ]
    for k in range(4):
        nk = (k + 1) % 4
        for iu in range(nu_b):
            bm_rb.faces.new((b_g[k][iu], b_g[k][iu + 1], b_g[nk][iu + 1], b_g[nk][iu]))
    for sx in (-1.0, 1.0):
        bmesh.ops.create_cube(bm_rb, size=1.0, matrix=Matrix.Translation((sx * 0.128, 0.018, 0.132)) @ Matrix.Rotation(math.radians(sx * -8.0), 4, "Z") @ Matrix.Diagonal((0.012, 0.115, 0.028, 1.0)))
        for by in (-0.025, 0.022, 0.060):
            bmesh.ops.create_cone(bm_hw, cap_ends=True, segments=6, radius1=0.0052, radius2=0.0048, depth=0.008, matrix=Matrix.Translation((sx * 0.135, by, 0.132)) @ Matrix.Rotation(math.radians(90.0), 4, "Y"))
        # Twin tactical LED work-lights mounted cleanly on both ARC side rails
        fl_m = Matrix.Translation((sx * 0.144, -0.010, 0.162)) @ Matrix.Rotation(math.radians(90.0), 4, "X")
        bmesh.ops.create_cone(bm_hw, cap_ends=True, segments=20, radius1=0.0145, radius2=0.0138, depth=0.082, matrix=fl_m)
        bmesh.ops.create_cone(bm_hw, cap_ends=True, segments=20, radius1=0.0168, radius2=0.0158, depth=0.014, matrix=Matrix.Translation((sx * 0.144, -0.052, 0.162)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
        bmesh.ops.create_uvsphere(bm_lens, u_segments=14, v_segments=10, radius=0.0125, matrix=Matrix.Translation((sx * 0.144, -0.056, 0.162)) @ Matrix.Diagonal((1.0, 0.35, 1.0, 1.0)))
    # Camera-facing (-X) tactical radio comm pod + PTT dial + stub antenna + opposite battery module
    bmesh.ops.create_cube(bm_rb, size=1.0, matrix=Matrix.Translation((-0.136, 0.042, 0.108)) @ Matrix.Diagonal((0.022, 0.064, 0.048, 1.0)))
    bmesh.ops.create_cone(bm_hw, cap_ends=True, segments=16, radius1=0.011, radius2=0.010, depth=0.010, matrix=Matrix.Translation((-0.148, 0.032, 0.108)) @ Matrix.Rotation(math.radians(90.0), 4, "Y"))
    bmesh.ops.create_cone(bm_hw, cap_ends=True, segments=12, radius1=0.0038, radius2=0.0024, depth=0.095, matrix=Matrix.Translation((-0.138, 0.066, 0.172)) @ Matrix.Rotation(math.radians(-12.0), 4, "X"))
    bmesh.ops.create_cube(bm_rb, size=1.0, matrix=Matrix.Translation((0.136, 0.025, 0.112)) @ Matrix.Diagonal((0.018, 0.056, 0.044, 1.0)))
    # Rubberized bottom perimeter trim gasket hugging helmet shell rim cleanly
    segs_g = 36
    g_ring = []
    for i in range(segs_g):
        a = 2.0 * math.pi * i / segs_g
        ca, sa = math.cos(a), math.sin(a)
        rx_g, ry_g = 0.126, 0.156
        g_ring.append([bm_rb.verts.new(((rx_g + dr) * ca, (ry_g + dr) * sa, 0.014 + dz_g)) for dr, dz_g in ((-0.005, -0.006), (0.006, -0.006), (0.006, 0.006), (-0.005, 0.006))])
    for i in range(segs_g):
        ni = (i + 1) % segs_g
        for k in range(4):
            nk = (k + 1) % 4
            bm_rb.faces.new((g_ring[i][k], g_ring[ni][k], g_ring[ni][nk], g_ring[i][nk]))
    bmesh.ops.bevel(bm_hw, geom=list(bm_hw.edges), offset=0.0012, segments=2, affect="EDGES", clamp_overlap=True)
    for b in (bm_hw, bm_rb, bm_lens):
        bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
    return [
        BV.mesh_from_bm(col, "EOD_Helmet_Tactical_HW", bm_hw, [mats["parkerized_steel"]], helm_root, smooth=False),
        BV.mesh_from_bm(col, "EOD_Helmet_SideRails_Gasket", bm_rb, [mats["rubber_track"]], helm_root),
        BV.mesh_from_bm(col, "EOD_Helmet_Light_Optic", bm_lens, [mats["robot_lens"]], helm_root),
    ]


def build_eod_rendersafe_tool(col: Any, el_piv: Any, f_wr: VEC3, sy: float, mats: dict[str, Any]) -> list[Any]:
    """Tactical EOD non-magnetic render-safe tool (knurled grip, angled brass/steel probe & jaws) held in right glove."""
    wr = Vector(f_wr)
    f_dir = wr.normalized()
    palm_in = Vector((0.0, -sy, 0.0))
    palm_in = (palm_in - f_dir * palm_in.dot(f_dir)).normalized()
    dorsal = f_dir.cross(palm_in).normalized()
    if dorsal.x < 0.0:
        dorsal = -dorsal
    grip_ctr = wr + f_dir * 0.072 + palm_in * 0.032 + dorsal * 0.004
    # Tool axis runs perpendicular to fingers (aligned roughly along dorsal/forward-upward in palm grip)
    t_dir = (dorsal * 0.85 + f_dir * 0.52).normalized()
    rot_m = t_dir.to_track_quat("Z", "X").to_matrix().to_4x4()
    base_m = Matrix.Translation(grip_ctr) @ rot_m

    bm_g, bm_s = bmesh.new(), bmesh.new()
    # Knurled rubberized handle inside palm
    bmesh.ops.create_cone(bm_g, cap_ends=True, segments=18, radius1=0.0155, radius2=0.0145, depth=0.125, matrix=base_m)
    for gz in (-0.045, -0.015, 0.015, 0.045):
        bmesh.ops.create_cone(bm_g, cap_ends=True, segments=18, radius1=0.0172, radius2=0.0172, depth=0.007, matrix=base_m @ Matrix.Translation((0.0, 0.0, gz)))
    # Brushed steel guard collar, shaft & twin precision wire-cutter / render-safe jaws
    bmesh.ops.create_cone(bm_s, cap_ends=True, segments=18, radius1=0.020, radius2=0.018, depth=0.016, matrix=base_m @ Matrix.Translation((0.0, 0.0, 0.068)))
    bmesh.ops.create_cone(bm_s, cap_ends=True, segments=16, radius1=0.0075, radius2=0.0062, depth=0.135, matrix=base_m @ Matrix.Translation((0.0, 0.0, 0.140)))
    for jx in (-0.009, 0.009):
        bmesh.ops.create_cube(bm_s, size=1.0, matrix=base_m @ Matrix.Translation((jx, 0.0, 0.222)) @ Matrix.Rotation(math.radians(-jx * 720.0), 4, "Y") @ Matrix.Diagonal((0.0055, 0.012, 0.044, 1.0)))
    bmesh.ops.bevel(bm_s, geom=list(bm_s.edges), offset=0.0010, segments=2, affect="EDGES", clamp_overlap=True)
    for b in (bm_g, bm_s):
        bmesh.ops.recalc_face_normals(b, faces=list(b.faces))
    o_g = BV.mesh_from_bm(col, "EOD_RenderSafe_Tool_Grip", bm_g, [mats["rubber_track"]], el_piv, smooth=False)
    o_s = BV.mesh_from_bm(col, "EOD_RenderSafe_Tool_Steel", bm_s, [mats["bolt_steel"]], el_piv, smooth=False)
    # Visible during Beat 1A/1B/1C & Beat 4 aftermath; hidden during Beat 2/3 macro & X-ray
    for o in (o_g, o_s):
        SA.keyframe_visibility(o, [(1, 510), (1681, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return [o_g, o_s]


def build_beat4_left_tactical_fist(col: Any, el_piv: Any, f_wr: VEC3, sy: float, mats: dict[str, Any]) -> Any:
    """Watertight chunky closed Beat 4 left tactical fist (+40% bulk, 15 deg inward brace, wrapped thumb, ZERO slit!)."""
    import hero_eod_suit_parts as SP

    wr = Vector(f_wr)
    f_dir = wr.normalized()
    palm_in = (Vector((0.0, -sy, 0.0)) - f_dir * (-sy * f_dir.y)).normalized()
    dorsal = f_dir.cross(palm_in).normalized()
    if dorsal.x < 0.0:
        dorsal = -dorsal

    # Angle fist ~15 deg inward toward left hip/thigh while keeping gauntlet cuff flush with forearm
    ang_in = math.radians(15.0)
    fist_dir = (f_dir * math.cos(ang_in) + palm_in * math.sin(ang_in)).normalized()
    fist_in = (palm_in * math.cos(ang_in) - f_dir * math.sin(ang_in)).normalized()
    fist_fr = dorsal

    def _cuff(a: float) -> VEC3:
        p = wr + f_dir * a
        return (p.x, p.y, p.z)

    def _fv(a: float, p_off: float, d_off: float) -> Vector:
        return wr + fist_dir * a + fist_in * p_off + fist_fr * d_off

    bm = bmesh.new()
    # 1. Chunky tapered gauntlet cuff + padded Velcro wrist cinch matching right glove & forearm sleeve flush
    SP.add_tapered_seg(bm, _cuff(-0.050), _cuff(0.012), (0.062, 0.058), (0.052, 0.048), segs=22, rings=5, bulge=0.02)
    SP.add_tapered_seg(bm, _cuff(-0.015), _cuff(0.016), (0.056, 0.051), (0.054, 0.049), segs=22, rings=3, bulge=0.03)

    # 2. Solid watertight chunky armored fist core (+40% thickness: ~88mm palm-to-knuckle x ~104mm wide, ZERO hollow!)
    core_prof = (
        (0.002, -0.040, 0.038, 0.046), (0.022, -0.044, 0.042, 0.050), (0.048, -0.046, 0.045, 0.053),
        (0.074, -0.046, 0.046, 0.052), (0.096, -0.038, 0.042, 0.048), (0.112, -0.020, 0.030, 0.041),
        (0.118, -0.004, 0.016, 0.030),
    )
    segs, rings_c = 24, []
    for a_z, p_lo, p_hi, d_rad in core_prof:
        p_mid, p_rad = 0.5 * (p_lo + p_hi), 0.5 * (p_hi - p_lo)
        rv = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            ca, sa = math.cos(ang), math.sin(ang)
            sq = 1.0 - 0.10 * (abs(math.sin(2.0 * ang)) ** 1.4)
            rv.append(bm.verts.new(_fv(a_z, p_mid + p_rad * ca * sq, d_rad * sa * sq)))
        rings_c.append(rv)
    for k in range(len(rings_c) - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((rings_c[k][s], rings_c[k][ns], rings_c[k + 1][ns], rings_c[k + 1][s]))
    bm.faces.new(list(reversed(rings_c[0])))
    bm.faces.new(rings_c[-1])

    # 3. Sculpted armored dorsal knuckle ridge + 4 tightly clenched closed finger knuckles fused into solid palm core
    for fi, d_off in enumerate((0.032, 0.011, -0.011, -0.031)):
        r_f = 0.0155 - 0.0007 * fi
        kn_pts = [
            _fv(0.054, -0.034, d_off), _fv(0.076, -0.044, d_off), _fv(0.102, -0.030, d_off),
            _fv(0.114, -0.002, d_off), _fv(0.104, 0.028, d_off), _fv(0.080, 0.036, d_off),
            _fv(0.058, 0.022, d_off),
        ]
        SP._add_continuous_finger(bm, kn_pts, [r_f * 1.12, r_f * 1.16, r_f * 1.08, r_f * 1.04, r_f * 1.00, r_f * 0.94, r_f * 0.86], segs=12)

    # 4. Chunky wrapped armored thumb locked firmly across camera-facing front/inner index & middle knuckles (ZERO gap!)
    th_pts = [
        _fv(0.016, 0.018, 0.030), _fv(0.044, 0.036, 0.046), _fv(0.072, 0.038, 0.048),
        _fv(0.090, 0.020, 0.034), _fv(0.094, -0.002, 0.014),
    ]
    SP._add_continuous_finger(bm, th_pts, [0.0215, 0.0190, 0.0170, 0.0152, 0.0132], segs=14)

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return SP.add_subsurf(BV.mesh_from_bm(col, "EOD_Arm_Glove_L_Beat4Fist", bm, [mats["mannequin_body"]], el_piv), 1)


def build_m112_c4_ied_assembly(col: Any, mats: dict[str, Any]) -> tuple[list[Any], Any]:
    """Authentic olive-drab wrapped M112 C4 blocks + black electrical tape + brass blasting caps + digital timer PCB + wires."""
    bomb_root = bpy.data.objects.new("Hero_Explosive_Charge_Root", None)
    bomb_root.location = Vector((C.BOMB_POS[0], C.BOMB_POS[1], C.PEDESTAL_TOP_Z))
    col.objects.link(bomb_root)

    # 1. Three tightly bundled rectangular M112 C4 demolition blocks (olive-drab wrapped texture, ZERO white toilet rolls!)
    bm_c4, bm_tape, bm_metal, bm_band = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    block_specs = (
        ((-0.095, -0.025, 0.142), (0.0, 0.0, 12.0), (0.068, 0.048, 0.278)),
        ((-0.095,  0.036, 0.138), (0.0, 0.0,  6.0), (0.068, 0.048, 0.270)),
        ((-0.028,  0.042, 0.134), (0.0, 0.0, -8.0), (0.066, 0.046, 0.262)),
    )
    for loc_b, rot_b, dim_b in block_specs:
        m_b = Matrix.Translation(loc_b) @ Euler(tuple(math.radians(a) for a in rot_b), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*dim_b, 1.0))
        bmesh.ops.create_cube(bm_c4, size=1.0, matrix=m_b)
    bmesh.ops.bevel(bm_c4, geom=list(bm_c4.edges), offset=0.0055, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm_c4, faces=list(bm_c4.faces))
    c4_obj = BV.mesh_from_bm(col, "Hero_M112_C4_Blocks", bm_c4, [mats["explosive_charge"]], bomb_root, smooth=False)

    # 2. Heavy dark-steel artillery shell / pipe casing + digital timer housing + metallic crimped blasting caps
    bmesh.ops.create_cone(bm_metal, cap_ends=True, segments=28, radius1=0.068, radius2=0.064, depth=0.28, matrix=Matrix.Translation((0.065, -0.015, 0.142)))
    bmesh.ops.create_cone(bm_metal, cap_ends=True, segments=28, radius1=0.064, radius2=0.026, depth=0.105, matrix=Matrix.Translation((0.065, -0.015, 0.334)))
    bmesh.ops.create_cone(bm_metal, cap_ends=True, segments=24, radius1=0.026, radius2=0.018, depth=0.042, matrix=Matrix.Translation((0.065, -0.015, 0.408)))
    # Digital detonator box on camera-facing (-Y) side + metallic blasting caps crimped into C4 blocks
    bmesh.ops.create_cube(bm_metal, size=1.0, matrix=Matrix.Translation((-0.018, -0.088, 0.168)) @ Matrix.Diagonal((0.102, 0.036, 0.076, 1.0)))
    for cx, cy in ((-0.095, -0.022), (-0.092, 0.036), (-0.028, 0.040)):
        bmesh.ops.create_cone(bm_metal, cap_ends=True, segments=16, radius1=0.0068, radius2=0.0062, depth=0.044, matrix=Matrix.Translation((cx, cy, 0.295)))
    bmesh.ops.bevel(bm_metal, geom=list(bm_metal.edges), offset=0.0018, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm_metal, faces=list(bm_metal.faces))
    shell_obj = BV.mesh_from_bm(col, "Hero_Ordnance_Artillery_Shell", bm_metal, [mats["shrapnel_steel"]], bomb_root, smooth=False)

    # 3. Multiple tight crisscrossing black electrical tape wraps binding C4 blocks, timer & artillery casing
    for tz, h_t, ang_x in ((0.082, 0.034, 2.0), (0.175, 0.038, -3.5), (0.242, 0.030, 1.5)):
        m_t = Matrix.Translation((-0.015, 0.002, tz)) @ Matrix.Rotation(math.radians(ang_x), 4, "X") @ Matrix.Diagonal((0.285, 0.195, h_t, 1.0))
        bmesh.ops.create_cube(bm_tape, size=1.0, matrix=m_t)
    bmesh.ops.bevel(bm_tape, geom=list(bm_tape.edges), offset=0.004, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm_tape, faces=list(bm_tape.faces))
    tape_obj = BV.mesh_from_bm(col, "Hero_IED_Tape_Straps", bm_tape, [mats["ied_tape_black"]], bomb_root, smooth=False)

    bmesh.ops.create_cone(bm_band, cap_ends=False, segments=28, radius1=0.069, radius2=0.068, depth=0.032, matrix=Matrix.Translation((0.065, -0.015, 0.258)))
    bmesh.ops.solidify(bm_band, geom=list(bm_band.faces), thickness=0.003)
    band_obj = BV.mesh_from_bm(col, "Hero_Ordnance_Hazard_Band", bm_band, [mats["hazard_yellow"]], bomb_root)

    # 4. Crisp 3D red & yellow insulated copper trigger leads from timer PCB into blasting caps & fuze
    w_red = _make_hose_curve(col, "Hero_IED_Wire_Red", [(-0.04, -0.105, 0.205), (-0.07, -0.132, 0.28), (0.01, -0.095, 0.37), (0.065, -0.025, 0.405)], 0.0042, mats["ied_wire_red"], bomb_root)
    w_yel = _make_hose_curve(col, "Hero_IED_Wire_Yellow", [(0.01, -0.105, 0.195), (-0.06, -0.128, 0.27), (-0.105, -0.055, 0.325), (-0.095, -0.022, 0.312)], 0.0040, mats["ied_wire_yellow"], bomb_root)
    w_c4 = _make_hose_curve(col, "Hero_IED_Wire_C4", [(-0.04, -0.098, 0.185), (-0.12, -0.075, 0.24), (-0.115, 0.015, 0.322), (-0.092, 0.036, 0.312)], 0.0038, mats["ied_wire_red"], bomb_root)

    bm_led = bmesh.new()
    bmesh.ops.create_uvsphere(bm_led, u_segments=14, v_segments=10, radius=0.013, matrix=Matrix.Translation((0.065, -0.034, 0.408)))
    bmesh.ops.create_cube(bm_led, size=1.0, matrix=Matrix.Translation((-0.018, -0.108, 0.174)) @ Matrix.Diagonal((0.056, 0.005, 0.024, 1.0)))
    led_obj = BV.mesh_from_bm(col, "VFX_Ordnance_Armed_LED", bm_led, [mats["armed_led"]], bomb_root, shadow=False)
    led_val = mats["armed_led"].node_tree.nodes.get("Armed_LED_Strength")
    if led_val is not None:
        for f in range(1, C.EV["blast_detonation"] + 2, 3):
            pulse = 0.5 + 0.5 * math.cos((f - 210) * 0.34)
            led_val.outputs[0].default_value = float(3.0 + 28.0 * (pulse ** 2))
            led_val.outputs[0].keyframe_insert("default_value", frame=f)

    bomb_objs = [c4_obj, shell_obj, tape_obj, band_obj, w_red, w_yel, w_c4, led_obj]
    for o in bomb_objs:
        SA.keyframe_visibility(o, [(1, C.EV["blast_detonation"])], total_frames=C.TOTAL_FRAMES)
    return bomb_objs, led_obj
