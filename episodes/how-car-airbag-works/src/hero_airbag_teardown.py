"""hero_airbag_teardown.py — High-Detail Automotive Engine Bay, Cockpit Dashboard, Pedals & Yellow SRS Harness (<= 350 lines).

Eliminates the empty 3-box engine bay with photoreal machined automotive mechanical density:
V6/I4 cast-aluminum engine block, crimson valve cover + 4 coil packs, 4-runner intake manifold,
finned aluminum radiator + 7-blade cooling fan + EPDM coolant hoses, 12V battery with red/black cables,
far-side strut tower & red coilover spring, brake booster, twin steel crumple rails, sculpted dashboard
with glowing cyan speedometer/tachometer dials & red SRS lamp, accelerator/brake pedals, articulated
steering column with CNC U-joint + spiral clockspring, SRS ECU module, and Yellow SRS Wiring Harness.
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import airbag_contract as C
import studio_animation as SA


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _finish(col: Any, name: str, bm: Any, mat: Any, parent: Any, smooth: bool = False, loc: Any = None, rot: Any = None) -> Any:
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


def _box(col: Any, name: str, b: tuple[float, float, float, float, float, float], mat: Any, parent: Any, bevel_w: float = 0.003) -> Any:
    x0, x1, y0, y1, z0, z1 = b
    bm = bmesh.new()
    m = Matrix.Scale(max(1e-4, x1 - x0), 4, (1, 0, 0)) @ Matrix.Scale(max(1e-4, y1 - y0), 4, (0, 1, 0)) @ Matrix.Scale(max(1e-4, z1 - z0), 4, (0, 0, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect="EDGES")
    return _finish(col, name, bm, mat, parent, loc=(0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)))


def _cyl(col: Any, name: str, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, mat: Any, parent: Any, segs: int = 24) -> Any:
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=max(1e-4, dv.length))
    return _finish(col, name, bm, mat, parent, smooth=True, loc=0.5 * (v0 + v1), rot=dv.normalized().to_track_quat("Z", "Y").to_euler("XYZ"))


def _tube(col: Any, name: str, pts: list[tuple[float, float, float]], radius: float, mat: Any, parent: Any, segs: int = 14) -> Any:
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


def _torus_ring(col: Any, name: str, center: tuple[float, float, float], rot_deg: tuple[float, float, float], R: float, r: float, mat: Any, parent: Any, seg_u: int = 32, seg_v: int = 10) -> Any:
    bm, rings = bmesh.new(), []
    for i in range(seg_u):
        a = 2.0 * math.pi * i / seg_u
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((r * math.sin(b), (R + r * math.cos(b)) * ca, (R + r * math.cos(b)) * sa)) for b in (2.0 * math.pi * j / seg_v for j in range(seg_v))])
    for i in range(seg_u):
        in_ = (i + 1) % seg_u
        for j in range(seg_v):
            jn = (j + 1) % seg_v
            bm.faces.new((rings[i][j], rings[in_][j], rings[in_][jn], rings[i][jn]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _finish(col, name, bm, mat, parent, smooth=True, loc=center, rot=Euler(tuple(math.radians(d) for d in rot_deg), "XYZ"))


def _build_engine_assembly(col: Any, mats: dict[str, Any], root: Any) -> None:
    """Photoreal weathered dark cast-aluminum DOHC engine: ribbed block, gunmetal valve cover, grooved pulleys & braided lines."""
    alu = mats["engine_cast_aluminum"]
    vcov = mats.get("engine_valve_cover_dark", mats["sled_forged_steel"])
    steel = mats["cnc_machined_steel"]
    dsteel = mats.get("column_dark_steel", mats["sled_forged_steel"])
    blk, hose = mats["steering_hub_polymer"], mats["engine_hose_rubber"]
    braid = mats.get("braided_steel_line", steel)

    # Ribbed dark cast-aluminum cylinder block, finned oil pan & bolted timing-chain front cover (ZERO clay-white Lego look!)
    _box(col, "Hero_Engine_Block_Lower", (0.94, 1.24, 0.14, 0.44, 0.34, 0.55), alu, root, bevel_w=0.008)
    for k in range(4):
        rz = 0.375 + k * 0.042
        _box(col, f"Hero_Engine_BlockRib_{k}", (0.935, 1.245, 0.130, 0.148, rz - 0.0055, rz + 0.0055), alu, root, bevel_w=0.002)
    _box(col, "Hero_Engine_OilPan", (0.96, 1.22, 0.155, 0.42, 0.272, 0.345), dsteel, root, bevel_w=0.006)
    for k in range(4):
        fx = 0.99 + k * 0.068
        _box(col, f"Hero_Engine_PanFin_{k}", (fx - 0.004, fx + 0.004, 0.146, 0.162, 0.278, 0.338), dsteel, root, bevel_w=0.001)
    _box(col, "Hero_Engine_CylHead", (0.93, 1.25, 0.135, 0.45, 0.55, 0.645), alu, root, bevel_w=0.006)
    _box(col, "Hero_Engine_TimingCover", (0.97, 1.21, 0.118, 0.142, 0.36, 0.635), alu, root, bevel_w=0.006)
    for bx, bz in ((0.99, 0.39), (1.19, 0.39), (0.99, 0.50), (1.19, 0.50), (0.99, 0.61), (1.19, 0.61), (1.09, 0.62)):
        _cyl(col, f"Hero_Engine_TimingBolt_{int(bx*100)}_{int(bz*100)}", (bx, 0.108, bz), (bx, 0.122, bz), 0.0058, 0.0058, steel, root, 6)

    # Dark anodized gunmetal DOHC valve cover with brushed machined ribs, 4 coil packs & oil cap (kills bright-red bricks!)
    _box(col, "Hero_Engine_ValveBase", (0.95, 1.23, 0.145, 0.435, 0.642, 0.678), vcov, root, bevel_w=0.006)
    _box(col, "Hero_Engine_CamHump_F", (1.14, 1.23, 0.15, 0.43, 0.672, 0.708), vcov, root, bevel_w=0.009)
    _box(col, "Hero_Engine_CamHump_R", (0.95, 1.04, 0.15, 0.43, 0.672, 0.708), vcov, root, bevel_w=0.009)
    for rx in (0.975, 1.015, 1.165, 1.205):
        _box(col, f"Hero_Engine_ValveRib_{int(rx*1000)}", (rx - 0.003, rx + 0.003, 0.155, 0.425, 0.706, 0.713), steel, root, bevel_w=0.0008)
    _box(col, "Hero_Engine_CoilValley", (1.04, 1.14, 0.155, 0.425, 0.670, 0.684), blk, root, bevel_w=0.002)
    for k in range(4):
        cy = 0.185 + k * 0.068
        _cyl(col, f"Hero_Engine_CoilPack_{k}", (1.09, cy, 0.682), (1.09, cy, 0.716), 0.014, 0.012, blk, root, 16)
        _cyl(col, f"Hero_Engine_ValveBolt_{k}", (0.965, cy, 0.708), (0.965, cy, 0.719), 0.0052, 0.0052, steel, root, 6)
        _tube(col, f"Hero_Engine_IntakeRunner_{k}", [(1.22, cy, 0.61), (1.275, cy, 0.64), (1.305, cy, 0.56), (1.28, cy, 0.48)], 0.017, alu, root, 14)
        _cyl(col, f"Hero_Engine_Injector_{k}", (1.235, cy, 0.625), (1.252, cy, 0.665), 0.007, 0.006, blk, root, 12)
    _cyl(col, "Hero_Engine_FuelRail", (1.252, 0.16, 0.665), (1.252, 0.42, 0.665), 0.010, 0.010, steel, root, 16)
    _cyl(col, "Hero_Engine_OilCap", (0.995, 0.195, 0.708), (0.995, 0.195, 0.728), 0.020, 0.019, blk, root, 20)
    _cyl(col, "Hero_Engine_IntakePlenum", (1.28, 0.15, 0.48), (1.28, 0.42, 0.48), 0.035, 0.035, alu, root, 24)
    _cyl(col, "Hero_Engine_ThrottleBody", (1.28, 0.42, 0.48), (1.28, 0.49, 0.48), 0.027, 0.027, steel, root, 20)
    _tube(col, "Hero_Engine_AirDuct", [(1.28, 0.48, 0.48), (1.31, 0.54, 0.55), (1.23, 0.57, 0.62)], 0.024, hose, root, 16)
    _box(col, "Hero_Engine_AirBox", (1.13, 1.30, 0.50, 0.64, 0.49, 0.645), blk, root, bevel_w=0.006)

    # Weathered dark machined cast-iron/steel grooved pulleys (harmonic balancer + alternator + water pump + tensioner) + ribbed belt
    for nm, (px, pz, pr) in (("Crank", (1.09, 0.415, 0.054)), ("Alt", (1.185, 0.575, 0.033)), ("Water", (0.995, 0.555, 0.036)), ("Tens", (1.085, 0.505, 0.021))):
        _torus_ring(col, f"Hero_Engine_PulleyRimF_{nm}", (px, 0.103, pz), (0.0, 0.0, 90.0), pr, 0.0055, dsteel, root, 32, 10)
        _torus_ring(col, f"Hero_Engine_PulleyRimR_{nm}", (px, 0.114, pz), (0.0, 0.0, 90.0), pr, 0.0055, dsteel, root, 32, 10)
        _cyl(col, f"Hero_Engine_PulleyHub_{nm}", (px, 0.101, pz), (px, 0.122, pz), pr * 0.74, pr * 0.74, dsteel, root, 24)
        _cyl(col, f"Hero_Engine_PulleyBolt_{nm}", (px, 0.094, pz), (px, 0.105, pz), pr * 0.28, pr * 0.28, steel, root, 6)
    _cyl(col, "Hero_Engine_AlternatorBody", (1.185, 0.122, 0.575), (1.185, 0.210, 0.575), 0.042, 0.040, alu, root, 20)
    _tube(col, "Hero_Engine_Belt", [(1.09, 0.108, 0.361), (1.216, 0.108, 0.572), (1.185, 0.108, 0.608), (0.995, 0.108, 0.591), (0.959, 0.108, 0.555), (1.036, 0.108, 0.415), (1.09, 0.108, 0.361)], 0.0072, hose, root, 12)
    # Dark ribbed matte EPDM fuel/vacuum lines arching from firewall to fuel rail with dark-steel clamps
    _tube(col, "Hero_Braided_FuelLine_A", [(0.78, 0.16, 0.66), (0.92, 0.145, 0.685), (1.09, 0.145, 0.680), (1.252, 0.16, 0.665)], 0.0068, hose, root, 12)
    _tube(col, "Hero_Braided_FuelLine_B", [(0.78, 0.19, 0.62), (0.94, 0.16, 0.635), (1.12, 0.155, 0.625), (1.25, 0.18, 0.64)], 0.0058, hose, root, 12)
    for k, fp in enumerate(((0.92, 0.145, 0.685), (1.12, 0.155, 0.625))):
        _cyl(col, f"Hero_FuelLine_Clamp_{k}", (fp[0] - 0.008, fp[1], fp[2]), (fp[0] + 0.008, fp[1], fp[2]), 0.0095, 0.0095, dsteel, root, 6)
    _box(col, "Hero_Engine_HeatShield", (0.87, 0.94, 0.16, 0.42, 0.48, 0.63), alu, root, bevel_w=0.005)


def _build_radiator_battery_chassis(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Finned aluminum radiator, 12V battery, strut tower, firewall brackets & twin forged steel crumple rails."""
    alu, fins, blk, hose, red = mats["engine_cast_aluminum"], mats["radiator_alu_fins"], mats["steering_hub_polymer"], mats["engine_hose_rubber"], mats["engine_valve_red"]
    steel, rail_m, bat_red = mats["cnc_machined_steel"], mats["sled_forged_steel"], mats["battery_red_cable"]
    dsteel = mats.get("column_dark_steel", rail_m)

    _box(col, "Hero_Radiator_Core", (1.36, 1.405, 0.15, 0.62, 0.30, 0.625), fins, root, bevel_w=0.002)
    _box(col, "Hero_Radiator_TopTank", (1.35, 1.415, 0.14, 0.63, 0.622, 0.652), blk, root, bevel_w=0.004)
    _box(col, "Hero_Radiator_BotTank", (1.35, 1.415, 0.14, 0.63, 0.275, 0.305), blk, root, bevel_w=0.004)
    _cyl(col, "Hero_Radiator_Cap", (1.382, 0.20, 0.652), (1.382, 0.20, 0.672), 0.020, 0.018, steel, root, 20)
    _torus_ring(col, "Hero_Radiator_FanShroud", (1.345, 0.38, 0.46), (0.0, 0.0, 0.0), 0.135, 0.010, blk, root, 32, 10)
    _cyl(col, "Hero_Radiator_FanHub", (1.335, 0.38, 0.46), (1.365, 0.38, 0.46), 0.032, 0.032, steel, root, 20)
    _tube(col, "Hero_Coolant_Hose_Upper", [(1.35, 0.18, 0.635), (1.27, 0.16, 0.655), (1.20, 0.18, 0.62)], 0.016, hose, root, 14)
    _tube(col, "Hero_Coolant_Hose_Lower", [(1.35, 0.44, 0.33), (1.26, 0.44, 0.35), (1.18, 0.38, 0.40)], 0.016, hose, root, 14)

    _box(col, "Hero_Battery_Case", (0.86, 1.08, 0.46, 0.64, 0.42, 0.62), blk, root, bevel_w=0.005)
    _box(col, "Hero_Battery_Lid", (0.855, 1.085, 0.455, 0.645, 0.616, 0.640), mats["gloss_bezel_black"], root, bevel_w=0.003)
    _cyl(col, "Hero_Battery_TermPos", (0.90, 0.49, 0.64), (0.90, 0.49, 0.665), 0.009, 0.008, mats["mems_gold_traces"], root, 16)
    _cyl(col, "Hero_Battery_TermNeg", (0.90, 0.60, 0.64), (0.90, 0.60, 0.665), 0.009, 0.008, steel, root, 16)
    _tube(col, "Hero_Battery_Cable_Red", [(0.90, 0.49, 0.655), (0.96, 0.46, 0.65), (1.04, 0.43, 0.60), (1.06, 0.40, 0.52)], 0.008, bat_red, root, 12)
    _tube(col, "Hero_Battery_Cable_Black", [(0.90, 0.60, 0.655), (0.85, 0.62, 0.62), (0.80, 0.58, 0.56)], 0.008, hose, root, 12)

    _cyl(col, "Hero_Strut_Tower_R", (1.00, 0.55, 0.42), (1.00, 0.55, 0.72), 0.080, 0.072, rail_m, root, 24)
    _cyl(col, "Hero_Strut_Damper_R", (1.00, 0.55, 0.30), (1.00, 0.55, 0.73), 0.020, 0.020, steel, root, 20)
    spring_pts = [(1.00 + 0.044 * math.cos(t), 0.55 + 0.044 * math.sin(t), 0.38 + 0.28 * (i / 48.0)) for i in range(49) for t in (i * 0.68,)]
    _tube(col, "Hero_Strut_CoilSpring_R", spring_pts, 0.0075, red, root, 10)
    _cyl(col, "Hero_Brake_Booster", (0.77, 0.24, 0.64), (0.85, 0.24, 0.64), 0.090, 0.088, blk, root, 28)
    _cyl(col, "Hero_Brake_MasterCyl", (0.85, 0.24, 0.64), (0.92, 0.24, 0.64), 0.022, 0.020, alu, root, 20)
    for k, bz in enumerate((0.46, 0.66, 0.76)):
        _box(col, f"Hero_Firewall_AluBracket_{k}", (0.765, 0.845, 0.045, 0.135, bz - 0.022, bz + 0.022), alu, root, bevel_w=0.003)
        _cyl(col, f"Hero_Firewall_BracketBolt_{k}", (0.815, 0.036, bz), (0.815, 0.052, bz), 0.0065, 0.0065, steel, root, 6)

    crumple_rail = _box(col, "Hero_Crumple_Rail", (0.74, 1.48, 0.030, 0.115, 0.515, 0.635), rail_m, root, bevel_w=0.004)
    for k in range(5):
        bx = 0.94 + k * 0.090
        _box(col, f"Hero_Rail_CrushBead_{k}", (bx - 0.011, bx + 0.011, 0.025, 0.120, 0.510, 0.640), alu, root, bevel_w=0.002)
    _box(col, "Hero_Crumple_Rail_R", (0.74, 1.48, 0.420, 0.505, 0.515, 0.635), rail_m, root, bevel_w=0.004)
    _box(col, "Hero_Front_Crash_Beam", (1.44, 1.49, 0.08, 0.58, 0.44, 0.54), rail_m, root, bevel_w=0.005)
    # Structural boxed forged-steel lower subframe cradle + gussets + front/rear crossmembers (ZERO floating thin flat shelf!)
    _box(col, "Hero_Subframe_Rail_L", (0.76, 1.45, 0.065, 0.145, 0.215, 0.275), rail_m, root, bevel_w=0.005)
    _box(col, "Hero_Subframe_Rail_R", (0.76, 1.45, 0.435, 0.515, 0.215, 0.275), rail_m, root, bevel_w=0.005)
    _box(col, "Hero_Subframe_Cross_F", (1.34, 1.45, 0.075, 0.505, 0.218, 0.278), rail_m, root, bevel_w=0.004)
    _box(col, "Hero_Subframe_Cross_R", (0.76, 0.87, 0.075, 0.505, 0.218, 0.278), rail_m, root, bevel_w=0.004)
    _box(col, "Hero_Subframe_SkidPan", (0.86, 1.35, 0.140, 0.440, 0.222, 0.258), mats["engine_valve_cover_dark"], root, bevel_w=0.003)
    for gx in (0.84, 1.38):
        _box(col, f"Hero_Subframe_Gusset_{int(gx*100)}", (gx - 0.025, gx + 0.025, 0.055, 0.115, 0.272, 0.518), rail_m, root, bevel_w=0.003)
    firewall = _box(col, "Hero_Firewall_Bulkhead", (0.74, 0.78, 0.030, 0.680, 0.270, 0.760), rail_m, root, bevel_w=0.004)

    for k in range(6):
        bx = 0.84 + k * 0.110
        _cyl(col, f"Hero_Rail_HexBolt_{k:02d}", (bx, 0.023, 0.575), (bx, 0.035, 0.575), 0.0065, 0.0065, steel, root, 6)
        _cyl(col, f"Hero_Rail_HexBoltTop_{k:02d}", (bx, 0.072, 0.633), (bx, 0.072, 0.643), 0.006, 0.006, steel, root, 6)
        _cyl(col, f"Hero_Subframe_Bolt_{k:02d}", (bx, 0.058, 0.245), (bx, 0.070, 0.245), 0.006, 0.006, steel, root, 6)
    for nm, loc_c in (("UpperA", (1.34, 0.18, 0.635)), ("UpperB", (1.21, 0.18, 0.625)), ("LowerA", (1.34, 0.44, 0.33))):
        _torus_ring(col, f"Hero_HoseClamp_{nm}", loc_c, (0.0, 0.0, 90.0), 0.0185, 0.0024, dsteel, root, 20, 8)
    _tube(col, "Hero_Engine_Harness_Main", [(0.78, 0.115, 0.69), (0.94, 0.095, 0.675), (1.10, 0.090, 0.668), (1.24, 0.100, 0.655), (1.33, 0.125, 0.61)], 0.007, hose, root, 12)
    _tube(col, "Hero_Engine_Harness_Alt", [(0.80, 0.095, 0.50), (0.98, 0.088, 0.49), (1.16, 0.088, 0.495), (1.29, 0.095, 0.52)], 0.006, hose, root, 10)
    for k, hp in enumerate(((0.94, 0.095, 0.675), (1.10, 0.090, 0.668), (1.24, 0.100, 0.655))):
        _cyl(col, f"Hero_Engine_HarnessClip_{k:02d}", (hp[0] - 0.009, hp[1], hp[2]), (hp[0] + 0.009, hp[1], hp[2]), 0.010, 0.010, dsteel, root, 12)
    return {"crumple_rail": crumple_rail, "firewall": firewall}


def build_car_teardown(col: Any, mats: dict[str, Any], sled_root: Any) -> dict[str, Any]:
    """Assemble weathered dark cast-aluminum engine bay + sculpted VDI-30 cockpit interior & SRS harness."""
    import hero_cockpit_interior
    _build_engine_assembly(col, mats, sled_root)
    chassis = _build_radiator_battery_chassis(col, mats, sled_root)
    cockpit = hero_cockpit_interior.build_cockpit_interior(col, mats, sled_root)
    return {**chassis, **cockpit}
