"""hero_cockpit_interior.py — Sculpted Automotive Dashboard Cowl, Cabin Floor, Pedals, Console & Steering Column (<= 350 lines).

Replaces stacked-cube dashboard boxes and bare cabin floor void with a lofted curved VDI-30 pebbled-polymer
dashboard cowl & instrument hood, tufted dark automotive carpet floor + floor mat, brake/accelerator pedals,
sculpted center console with gear selector, A-pillar/roof interior trim, brushed dark-steel steering column,
multi-turn spiral copper clockspring ribbon, and corrugated yellow SRS harness (zero flat yellow waffle square).
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import airbag_contract as C


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _finish(col: Any, name: str, bm: Any, mat: Any, parent: Any, smooth: bool = True, loc: Any = None, rot: Any = None) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    if loc is not None:
        obj.location = Vector(loc)
    if rot is not None:
        obj.rotation_euler = rot
    return _link(col, obj, parent)


def _box(col: Any, name: str, b: tuple[float, float, float, float, float, float], mat: Any, parent: Any, bevel_w: float = 0.004, smooth: bool = False) -> Any:
    x0, x1, y0, y1, z0, z1 = b
    bm = bmesh.new()
    m = Matrix.Scale(max(1e-4, x1 - x0), 4, (1, 0, 0)) @ Matrix.Scale(max(1e-4, y1 - y0), 4, (0, 1, 0)) @ Matrix.Scale(max(1e-4, z1 - z0), 4, (0, 0, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=3, affect="EDGES")
    return _finish(col, name, bm, mat, parent, smooth=smooth, loc=(0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)))


def _cyl(col: Any, name: str, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, mat: Any, parent: Any, segs: int = 24) -> Any:
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=max(1e-4, dv.length))
    return _finish(col, name, bm, mat, parent, smooth=True, loc=0.5 * (v0 + v1), rot=dv.normalized().to_track_quat("Z", "Y").to_euler("XYZ"))


def _tube(col: Any, name: str, pts: list[tuple[float, float, float]], radius: float, mat: Any, parent: Any, segs: int = 16) -> Any:
    vs = [Vector(p) for p in pts]
    bm, rings = bmesh.new(), []
    for i, p in enumerate(vs):
        t = (vs[min(len(vs) - 1, i + 1)] - vs[max(0, i - 1)]).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        u = t.cross(up).normalized()
        v = t.cross(u).normalized()
        rings.append([bm.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * radius) for a in (2.0 * math.pi * k / segs for k in range(segs))])
    for i in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _finish(col, name, bm, mat, parent, smooth=True)


def _loft_profile_y(col: Any, name: str, y_stations: list[tuple[float, list[tuple[float, float]]]], mat: Any, parent: Any) -> Any:
    """Loft a smooth closed automotive cross-section across Y stations with crisp FLAT endcaps (zero normal smear!)."""
    bm, rings = bmesh.new(), []
    for yv, prof in y_stations:
        rings.append([bm.verts.new((px, yv, pz)) for px, pz in prof])
    n_p = len(rings[0])
    for i in range(len(rings) - 1):
        for k in range(n_p):
            kn = (k + 1) % n_p
            bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    obj = _finish(col, name, bm, mat, parent, smooth=False)
    for p in obj.data.polygons:
        p.use_smooth = abs(p.normal.y) < 0.85
    return obj


def _build_sculpted_dashboard(col: Any, mats: dict[str, Any], root: Any) -> None:
    """Sculpted dark VDI-30 dashboard cowl, visible hooded speedo/tach gauges, slatted HVAC vent & center stack."""
    dash_m = mats["steering_hub_polymer"]
    gloss = mats["gloss_bezel_black"]
    steel = mats.get("column_dark_steel", mats["cnc_machined_steel"])
    trim_m = mats["cnc_machined_steel"]
    glow_c, glow_srs = mats["dash_cluster_glow"], mats["dash_srs_lamp"]

    # Swept dark charcoal VDI-30 cowl with open arched gauge binnacle (ZERO protruding flank bracket!)
    y_vals = [-0.145, -0.125, -0.095, -0.055, 0.00, 0.06, 0.13, 0.20, 0.28, 0.38, 0.48, 0.58, 0.64]
    stations = []
    for idx_y, yv in enumerate(y_vals):
        u = (yv - y_vals[0]) / max(1e-5, y_vals[-1] - y_vals[0])
        end_taper = 0.020 if idx_y == 0 else (0.008 if idx_y == 1 else 0.0)
        wrap_x = 0.018 * math.sin(u * math.pi) + end_taper
        dome = math.exp(-((yv - 0.025) / 0.145) ** 2)
        z_top = 0.785 + 0.092 * dome - 0.30 * end_taper
        # Open the -Y side of the binnacle bay cleanly so both glowing cyan speedo/tach rings read in 0912-1548!
        open_bay = 1.0 - C.smoothstep(-0.09, 0.04, yv)
        x_lip = 0.268 + wrap_x - 0.024 * dome + 0.055 * open_bay
        x_rec = x_lip + 0.095 + 0.025 * open_bay
        prof = [
            (0.705, 0.782), (0.580, 0.812 + 0.034 * dome), (x_lip + 0.130, z_top),
            (x_lip + 0.028, z_top - 0.004), (x_lip, z_top - 0.013), (x_lip + 0.016, z_top - 0.022),
            (x_rec, z_top - 0.032), (x_rec + 0.006, 0.728), (0.285 + wrap_x, 0.716),
            (0.320 + wrap_x, 0.676), (0.400 + wrap_x, 0.632 + 0.30 * end_taper), (0.705, 0.625 + 0.30 * end_taper),
        ]
        stations.append((yv, prof))
    _loft_profile_y(col, "Hero_Dash_Sculpted_Cowl", stations, dash_m, root)

    # Dark gunmetal accent trim strip + flush recessed dark charcoal side HVAC louver (NO pale chrome box!)
    trim_pts = [(0.282 + 0.018 * math.sin((i / 14.0) * math.pi), -0.142 + 0.76 * (i / 14.0), 0.718) for i in range(15)]
    _tube(col, "Hero_Dash_TrimStrip", trim_pts, 0.0038, steel, root, 12)
    _box(col, "Hero_Dash_SideVentBezel", (0.295, 0.372, -0.152, -0.138, 0.722, 0.774), gloss, root, bevel_w=0.0025, smooth=True)
    for k in range(5):
        vz = 0.730 + k * 0.0092
        _box(col, f"Hero_Dash_SideVentSlat_{k}", (0.300, 0.366, -0.155, -0.144, vz - 0.0014, vz + 0.0014), steel, root, bevel_w=0.0004)

    # Open hooded instrument cluster canted +34 deg so -X face aims directly toward driver & -Y camera (ZERO flank protrusion!)
    clust_root = _link(col, bpy.data.objects.new("Hero_Dash_Cluster_Root", None), root)
    clust_root.location, clust_root.rotation_euler = Vector((0.318, 0.016, 0.806)), Euler((0.0, 0.0, math.radians(34.0)), "XYZ")
    _box(col, "Hero_Dash_ClusterFace", (-0.006, 0.008, -0.102, 0.102, -0.042, 0.044), gloss, clust_root, bevel_w=0.003, smooth=True)
    for nm, gy in (("Tach", -0.050), ("Speedo", 0.050)):
        bm_r, rings = bmesh.new(), []
        for i in range(32):
            a = 2.0 * math.pi * i / 32.0
            ca, sa = math.cos(a), math.sin(a)
            rings.append([bm_r.verts.new((0.0038 * math.sin(b), (0.036 + 0.0046 * math.cos(b)) * ca, (0.036 + 0.0046 * math.cos(b)) * sa)) for b in (2.0 * math.pi * j / 8 for j in range(8))])
        for i in range(32):
            in_ = (i + 1) % 32
            for j in range(8):
                bm_r.faces.new((rings[i][j], rings[in_][j], rings[in_][(j + 1) % 8], rings[i][(j + 1) % 8]))
        bmesh.ops.recalc_face_normals(bm_r, faces=list(bm_r.faces))
        _finish(col, f"Hero_Dash_GaugeRing_{nm}", bm_r, glow_c, clust_root, smooth=True, loc=(-0.010, gy, 0.0))
        _cyl(col, f"Hero_Dash_Needle_{nm}", (-0.012, gy, 0.0), (-0.012, gy + 0.019, 0.021), 0.0022, 0.0010, glow_srs, clust_root, 10)
    _cyl(col, "Hero_Dash_SRS_Indicator", (-0.013, 0.0, 0.026), (-0.008, 0.0, 0.026), 0.0060, 0.0060, glow_srs, clust_root, 16)
    _box(col, "Hero_Dash_MidScreen", (-0.011, -0.007, -0.015, 0.015, -0.022, 0.012), glow_c, clust_root, bevel_w=0.0)

    # Center-stack slatted HVAC vent + infotainment display
    _box(col, "Hero_Dash_VentBezel", (0.318, 0.354, 0.122, 0.192, 0.730, 0.778), gloss, root, bevel_w=0.004, smooth=True)
    for k in range(4):
        vz = 0.738 + k * 0.010
        _box(col, f"Hero_Dash_VentSlat_{k}", (0.314, 0.338, 0.126, 0.188, vz - 0.0012, vz + 0.0012), steel, root, bevel_w=0.0005)
    _box(col, "Hero_Dash_Infotainment", (0.328, 0.362, 0.215, 0.445, 0.734, 0.818), gloss, root, bevel_w=0.005, smooth=True)
    _box(col, "Hero_Dash_ScreenGlow", (0.324, 0.329, 0.232, 0.428, 0.746, 0.806), glow_c, root, bevel_w=0.0)


def _build_cabin_floor_console_trim(col: Any, mats: dict[str, Any], root: Any) -> None:
    """Tufted dark carpet floor, visible machined pedals, clear-of-leg center console & pleated leather shifter."""
    carpet = mats["interior_dark_trim"]
    dash_m = mats["steering_hub_polymer"]
    gloss = mats["gloss_bezel_black"]
    steel = mats.get("column_dark_steel", mats["cnc_machined_steel"])
    bright = mats["cnc_machined_steel"]
    rubber = mats["engine_hose_rubber"]

    # Full cabin floor pan carpet strictly below CABIN_FLOOR_Z (0.288m -> top Z=0.282) + sloped toe-board
    _box(col, "Hero_Cabin_Carpet_Floor", (-1.12, 0.62, -0.36, 0.68, 0.258, 0.282), carpet, root, bevel_w=0.005)
    _box(col, "Hero_Cabin_Carpet_FloorMat", (-0.18, 0.42, -0.22, 0.20, 0.280, 0.285), rubber, root, bevel_w=0.002)
    toe_bm = bmesh.new()
    p_toe = [(0.44, 0.278), (0.68, 0.46), (0.72, 0.64), (0.75, 0.64), (0.70, 0.44), (0.46, 0.258)]
    r_l = [toe_bm.verts.new((px, -0.34, pz)) for px, pz in p_toe]
    r_r = [toe_bm.verts.new((px, 0.66, pz)) for px, pz in p_toe]
    for k in range(len(p_toe)):
        kn = (k + 1) % len(p_toe)
        toe_bm.faces.new((r_l[k], r_l[kn], r_r[kn], r_r[k]))
    toe_bm.faces.new(list(reversed(r_l))); toe_bm.faces.new(r_r)
    bmesh.ops.recalc_face_normals(toe_bm, faces=list(toe_bm.faces))
    _finish(col, "Hero_Cabin_Footwell_Toeboard", toe_bm, carpet, root, smooth=False)

    # Driver-side sculpted door sill rocker trim (below cutaway, grounded on floor)
    _box(col, "Hero_Cabin_Sill_Trim", (-1.05, 0.52, -0.36, -0.28, 0.265, 0.345), dash_m, root, bevel_w=0.008, smooth=True)

    # Sculpted dark VDI-30 center console tunnel shifted to Y=[0.260..0.520] (100% clear of driver's left leg!)
    c_st = []
    for i in range(9):
        u = i / 8.0
        yv = 0.260 + 0.260 * u
        arch = math.sin(u * math.pi)
        c_st.append((yv, [
            (-0.56, 0.280), (0.48, 0.280), (0.48, 0.585 + 0.022 * arch),
            (0.28, 0.545 + 0.025 * arch), (-0.12, 0.505 + 0.024 * arch),
            (-0.48, 0.525 + 0.022 * arch), (-0.56, 0.455),
        ]))
    _loft_profile_y(col, "Hero_Center_ConsoleTunnel", c_st, dash_m, root)
    _box(col, "Hero_Console_TopPlate", (-0.16, 0.28, 0.295, 0.465, 0.522, 0.544), gloss, root, bevel_w=0.005, smooth=True)
    # Dark matte stitched leather pleated shifter boot + dark-alloy bezel ring & stalk
    _cyl(col, "Hero_Shifter_BaseBezel", (0.060, 0.370, 0.542), (0.063, 0.370, 0.556), 0.044, 0.040, steel, root, 28)
    bm_bt, bt_rings = bmesh.new(), []
    for k in range(11):
        u = k / 10.0
        rad = C.lerp(0.038, 0.013, u) + (0.0045 if k % 2 == 1 else -0.0022) * (1.0 - 0.55 * u)
        zx, zz = C.lerp(0.062, 0.082, u), C.lerp(0.550, 0.626, u)
        bt_rings.append([bm_bt.verts.new((zx + rad * math.cos(a), 0.370 + rad * math.sin(a), zz)) for a in (2.0 * math.pi * j / 24 for j in range(24))])
    for k in range(10):
        for j in range(24):
            jn = (j + 1) % 24
            bm_bt.faces.new((bt_rings[k][j], bt_rings[k][jn], bt_rings[k + 1][jn], bt_rings[k + 1][j]))
    bmesh.ops.recalc_face_normals(bm_bt, faces=list(bm_bt.faces))
    _finish(col, "Hero_Shifter_Boot", bm_bt, mats["steering_rim_leather"], root, smooth=True)
    _cyl(col, "Hero_Shifter_Collar", (0.081, 0.370, 0.622), (0.084, 0.370, 0.638), 0.0145, 0.0125, steel, root, 24)
    _cyl(col, "Hero_Shifter_Stalk", (0.084, 0.370, 0.634), (0.090, 0.370, 0.664), 0.0075, 0.0075, steel, root, 20)
    _cyl(col, "Hero_Shifter_Knob", (0.090, 0.370, 0.660), (0.096, 0.370, 0.708), 0.017, 0.022, mats["steering_rim_leather"], root, 24)
    _cyl(col, "Hero_Shifter_Cap", (0.095, 0.370, 0.706), (0.097, 0.370, 0.713), 0.017, 0.015, steel, root, 24)

    # Machined Brake & Accelerator Pedals positioned visibly inside cabin footwell ahead of driver's boots
    _cyl(col, "Hero_Pedal_BrakeArm", (0.45, -0.04, 0.60), (0.32, -0.04, 0.40), 0.008, 0.007, steel, root, 14)
    _box(col, "Hero_Pedal_BrakePad", (0.298, 0.325, -0.082, 0.008, 0.365, 0.432), rubber, root, bevel_w=0.004)
    _box(col, "Hero_Pedal_BrakePlate", (0.295, 0.301, -0.074, 0.000, 0.374, 0.424), bright, root, bevel_w=0.001)
    _cyl(col, "Hero_Pedal_GasArm", (0.48, -0.15, 0.56), (0.36, -0.15, 0.37), 0.007, 0.006, steel, root, 14)
    _box(col, "Hero_Pedal_GasPad", (0.338, 0.364, -0.180, -0.122, 0.330, 0.422), rubber, root, bevel_w=0.004)
    _box(col, "Hero_Pedal_DeadFoot", (0.375, 0.425, 0.095, 0.168, 0.305, 0.405), dash_m, root, bevel_w=0.005)

    # Far-side interior A-pillar trim, roof headliner rail & rear B-pillar belt-anchor pillar
    _tube(col, "Hero_Cabin_APillar_Trim", [(0.62, 0.54, 0.78), (0.36, 0.52, 1.00), (0.04, 0.49, 1.20), (-0.28, 0.48, 1.28)], 0.032, dash_m, root, 14)
    _tube(col, "Hero_Cabin_RoofRail_Trim", [(-0.28, 0.48, 1.28), (-0.72, 0.49, 1.29), (-1.12, 0.50, 1.24)], 0.034, dash_m, root, 14)
    _tube(col, "Hero_Cabin_BPillar_Trim", [(-0.72, 0.52, 0.30), (-0.70, 0.50, 0.82), (-0.68, 0.48, 1.28)], 0.036, dash_m, root, 14)
    _box(col, "Hero_Cabin_Headliner_Panel", (-1.05, -0.05, 0.05, 0.52, 1.285, 1.312), dash_m, root, bevel_w=0.006)


def _build_steering_column_and_srs_harness(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Brushed dark-steel steering column, VDI-30 shroud, spiral copper clockspring ribbon & braided yellow SRS harness."""
    steel = mats.get("column_dark_steel", mats["cnc_machined_steel"])
    bright = mats["cnc_machined_steel"]
    dash_m = mats["steering_hub_polymer"]
    alu = mats["engine_cast_aluminum"]
    yel = mats["srs_yellow_harness"]
    blk = mats["engine_hose_rubber"]
    cu = mats["copper_squib_leads"]

    # Brushed dark steel inner shaft + tapered VDI-30 steering column shroud + turn-signal stalk silhouette
    column = _cyl(col, "Hero_Steering_Column", (0.74, 0.0, 0.728), (0.1945, 0.0, 0.9598), 0.021, 0.021, steel, root, 28)
    _cyl(col, "Hero_Steering_ColumnSleeve", (0.58, 0.0, 0.796), (0.285, 0.0, 0.922), 0.034, 0.031, dash_m, root, 28)
    _cyl(col, "Hero_Steering_ColumnCollar", (0.285, 0.0, 0.922), (0.262, 0.0, 0.931), 0.036, 0.036, steel, root, 28)
    _cyl(col, "Hero_Steering_UJoint_Yoke", (0.71, 0.0, 0.740), (0.76, 0.0, 0.718), 0.030, 0.030, alu, root, 20)
    _cyl(col, "Hero_Steering_TurnStalk", (0.268, 0.030, 0.936), (0.255, 0.145, 0.955), 0.0065, 0.0085, dash_m, root, 14)

    # Sectioned dark charcoal clockspring housing + genuine multi-turn spiral copper ribbon (ZERO flat yellow waffle square!)
    tilt_m = Matrix.Translation((0.236, 0.0, 0.941)) @ Matrix.Rotation(math.radians(22.0), 4, "Y")
    bm_cs = bmesh.new()
    segs = 32
    va, vb, vc, vd = [], [], [], []
    for i in range(segs + 1):
        ang = math.radians(-20.0 + 215.0 * (i / segs))
        cy, cz = math.sin(ang), math.cos(ang)
        va.append(bm_cs.verts.new(tilt_m @ Vector((-0.018, 0.036 * cy, 0.036 * cz))))
        vb.append(bm_cs.verts.new(tilt_m @ Vector((-0.018, 0.043 * cy, 0.043 * cz))))
        vc.append(bm_cs.verts.new(tilt_m @ Vector((0.020, 0.043 * cy, 0.043 * cz))))
        vd.append(bm_cs.verts.new(tilt_m @ Vector((0.020, 0.036 * cy, 0.036 * cz))))
    for i in range(segs):
        for q in ((va[i], vb[i], vb[i + 1], va[i + 1]), (vb[i], vc[i], vc[i + 1], vb[i + 1]), (vc[i], vd[i], vd[i + 1], vc[i + 1]), (vd[i], va[i], va[i + 1], vd[i + 1])):
            bm_cs.faces.new(q)
    bmesh.ops.recalc_face_normals(bm_cs, faces=list(bm_cs.faces))
    _finish(col, "Hero_Steering_Clockspring", bm_cs, dash_m, root, smooth=True)

    # Multi-turn flat spiral copper clockspring ribbon visible through the -Y cutaway
    bm_sp = bmesh.new()
    n_sp = 96
    sp_a, sp_b = [], []
    for i in range(n_sp):
        u = i / float(n_sp - 1)
        th = u * 3.5 * 2.0 * math.pi
        rr = 0.023 + 0.0115 * u
        sp_a.append(bm_sp.verts.new(tilt_m @ Vector((-0.011, rr * math.sin(th), rr * math.cos(th)))))
        sp_b.append(bm_sp.verts.new(tilt_m @ Vector((0.011, rr * math.sin(th), rr * math.cos(th)))))
    for i in range(n_sp - 1):
        bm_sp.faces.new((sp_a[i], sp_a[i + 1], sp_b[i + 1], sp_b[i]))
    bmesh.ops.recalc_face_normals(bm_sp, faces=list(bm_sp.faces))
    _finish(col, "Hero_Steering_Clockspring_Coil", bm_sp, cu, root, smooth=True)

    # Molded slim SRS connector sleeve along column + SRS ECU module + corrugated yellow SRS harness
    _cyl(col, "Hero_SRS_Column_Connector", (0.228, -0.028, 0.946), (0.258, -0.028, 0.933), 0.0115, 0.0115, blk, root, 16)
    ecu = _box(col, "Hero_SRS_ECU_Box", (0.66, 0.75, 0.015, 0.135, 0.545, 0.645), alu, root, bevel_w=0.004)
    _box(col, "Hero_SRS_ECU_Connector", (0.69, 0.74, -0.010, 0.020, 0.578, 0.622), yel, root, bevel_w=0.002)

    harness = _tube(col, "Hero_SRS_Yellow_Harness", list(C.SRS_HARNESS_WAYPOINTS), 0.0082, yel, root, 16)
    for k in range(1, len(C.SRS_HARNESS_WAYPOINTS) - 1):
        p = C.SRS_HARNESS_WAYPOINTS[k]
        _cyl(col, f"Hero_SRS_HarnessClip_{k:02d}", (p[0] - 0.012, p[1], p[2]), (p[0] + 0.012, p[1], p[2]), 0.0110, 0.0110, blk, root, 14)
    # Subtle stainless tie-bands clamping harness to column
    for px, pz in ((0.44, 0.845), (0.31, 0.910)):
        _cyl(col, f"Hero_SRS_TieBand_{int(px*100)}", (px - 0.005, -0.026, pz), (px + 0.005, -0.026, pz), 0.0105, 0.0105, bright, root, 12)
    return {"column": column, "ecu": ecu, "harness": harness}


def build_cockpit_interior(col: Any, mats: dict[str, Any], sled_root: Any) -> dict[str, Any]:
    """Assemble sculpted VDI-30 dashboard cowl, cabin carpet floor, pedals, console, trim, column & SRS harness."""
    _build_sculpted_dashboard(col, mats, sled_root)
    _build_cabin_floor_console_trim(col, mats, sled_root)
    return _build_steering_column_and_srs_harness(col, mats, sled_root)
