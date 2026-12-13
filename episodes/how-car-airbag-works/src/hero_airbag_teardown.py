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
    """Transverse cast-aluminum I4/V6 engine block, crimson valve cover, 4-runner intake, pulleys & belt."""
    alu, red, steel, blk, hose = mats["engine_cast_aluminum"], mats["engine_valve_red"], mats["cnc_machined_steel"], mats["steering_hub_polymer"], mats["engine_hose_rubber"]
    # Lower crankcase & ribbed aluminum cylinder block (Y >= +0.13 keeps -Y MEMS rail 100% clear)
    _box(col, "Hero_Engine_Block_Lower", (0.94, 1.24, 0.14, 0.44, 0.34, 0.56), alu, root, bevel_w=0.008)
    _box(col, "Hero_Engine_OilPan", (0.96, 1.22, 0.16, 0.42, 0.27, 0.35), steel, root, bevel_w=0.006)
    _box(col, "Hero_Engine_CylHead", (0.93, 1.25, 0.13, 0.45, 0.56, 0.67), alu, root, bevel_w=0.006)
    # Sculpted crimson DOHC valve cover with machined top ribs, oil cap & 4 ignition coil packs
    _box(col, "Hero_Engine_ValveCover", (0.95, 1.23, 0.14, 0.44, 0.67, 0.745), red, root, bevel_w=0.009)
    _box(col, "Hero_Engine_CoilPlate", (1.03, 1.15, 0.15, 0.43, 0.742, 0.754), blk, root, bevel_w=0.002)
    for k in range(4):
        cy = 0.185 + k * 0.068
        _box(col, f"Hero_Engine_CoilPack_{k}", (1.055, 1.125, cy - 0.018, cy + 0.018, 0.752, 0.778), blk, root, bevel_w=0.002)
        _cyl(col, f"Hero_Engine_ValveBolt_{k}", (0.97, cy, 0.744), (0.97, cy, 0.755), 0.006, 0.006, steel, root, 12)
        # Curved tubular aluminum intake manifold runners arching forward (+X) into plenum
        _tube(col, f"Hero_Engine_IntakeRunner_{k}", [(1.22, cy, 0.63), (1.285, cy, 0.66), (1.315, cy, 0.58), (1.29, cy, 0.50)], 0.018, alu, root, 14)
    _cyl(col, "Hero_Engine_OilCap", (0.99, 0.20, 0.744), (0.99, 0.20, 0.770), 0.022, 0.022, blk, root, 20)
    _cyl(col, "Hero_Engine_IntakePlenum", (1.29, 0.16, 0.50), (1.29, 0.42, 0.50), 0.036, 0.036, alu, root, 24)
    # Throttle body + cold-air intake duct + airbox
    _cyl(col, "Hero_Engine_ThrottleBody", (1.29, 0.42, 0.50), (1.29, 0.49, 0.50), 0.028, 0.028, steel, root, 20)
    _tube(col, "Hero_Engine_AirDuct", [(1.29, 0.48, 0.50), (1.32, 0.55, 0.58), (1.24, 0.58, 0.65)], 0.026, hose, root, 16)
    _box(col, "Hero_Engine_AirBox", (1.14, 1.32, 0.50, 0.65, 0.52, 0.69), blk, root, bevel_w=0.006)
    # Serpentine pulley drive facing -Y camera (crank, alternator & water pump pulleys + ribbed belt!)
    for nm, (px, pz, pr) in (("Crank", (1.09, 0.42, 0.052)), ("Alt", (1.18, 0.58, 0.034)), ("Water", (0.99, 0.56, 0.036))):
        _cyl(col, f"Hero_Engine_Pulley_{nm}", (px, 0.115, pz), (px, 0.145, pz), pr, pr, steel, root, 24)
        _cyl(col, f"Hero_Engine_PulleyBolt_{nm}", (px, 0.108, pz), (px, 0.118, pz), pr * 0.35, pr * 0.35, alu, root, 12)
    _tube(col, "Hero_Engine_Belt", [(1.09, 0.125, 0.37), (1.21, 0.125, 0.58), (1.18, 0.125, 0.615), (0.99, 0.125, 0.595), (0.96, 0.125, 0.56), (1.04, 0.125, 0.41), (1.09, 0.125, 0.37)], 0.007, hose, root, 10)
    # Exhaust header heat-shield on rear side of cylinder head
    _box(col, "Hero_Engine_HeatShield", (0.87, 0.94, 0.16, 0.42, 0.50, 0.65), alu, root, bevel_w=0.005)


def _build_radiator_battery_chassis(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Finned aluminum radiator + cooling fan, 12V battery + red/black cables, strut tower, brake booster & twin rails."""
    alu, fins, blk, hose, red = mats["engine_cast_aluminum"], mats["radiator_alu_fins"], mats["steering_hub_polymer"], mats["engine_hose_rubber"], mats["engine_valve_red"]
    steel, rail_m, bat_red = mats["cnc_machined_steel"], mats["sled_forged_steel"], mats["battery_red_cable"]

    # Finned aluminum radiator core + plastic end tanks + fan shroud + 7-blade electric fan + coolant hoses
    _box(col, "Hero_Radiator_Core", (1.36, 1.41, 0.02, 0.56, 0.30, 0.70), fins, root, bevel_w=0.002)
    _box(col, "Hero_Radiator_TopTank", (1.35, 1.42, 0.01, 0.57, 0.695, 0.735), blk, root, bevel_w=0.004)
    _box(col, "Hero_Radiator_BotTank", (1.35, 1.42, 0.01, 0.57, 0.275, 0.305), blk, root, bevel_w=0.004)
    _cyl(col, "Hero_Radiator_Cap", (1.385, 0.10, 0.735), (1.385, 0.10, 0.762), 0.022, 0.020, alu, root, 20)
    _torus_ring(col, "Hero_Radiator_FanShroud", (1.345, 0.30, 0.50), (0.0, 0.0, 0.0), 0.155, 0.012, blk, root, 32, 10)
    _cyl(col, "Hero_Radiator_FanHub", (1.335, 0.30, 0.50), (1.365, 0.30, 0.50), 0.036, 0.036, steel, root, 20)
    for k in range(7):
        ang = 2.0 * math.pi * k / 7.0
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Scale(0.006, 4, (1, 0, 0)) @ Matrix.Scale(0.034, 4, (0, 1, 0)) @ Matrix.Scale(0.115, 4, (0, 0, 1)))
        _finish(col, f"Hero_Radiator_FanBlade_{k}", bm, blk, root, loc=(1.348, 0.30 + 0.088 * math.cos(ang), 0.50 + 0.088 * math.sin(ang)), rot=Euler((ang + 0.3, 0.32, 0.0), "XYZ"))
    _tube(col, "Hero_Coolant_Hose_Upper", [(1.36, 0.14, 0.69), (1.28, 0.14, 0.71), (1.21, 0.18, 0.66)], 0.017, hose, root, 14)
    _tube(col, "Hero_Coolant_Hose_Lower", [(1.36, 0.44, 0.33), (1.26, 0.44, 0.35), (1.18, 0.38, 0.40)], 0.017, hose, root, 14)

    # 12V Automotive Battery + terminals + red (+) & black (-) braided cables
    _box(col, "Hero_Battery_Case", (0.86, 1.08, 0.46, 0.64, 0.44, 0.66), blk, root, bevel_w=0.005)
    _box(col, "Hero_Battery_Lid", (0.855, 1.085, 0.455, 0.645, 0.655, 0.680), mats["gloss_bezel_black"], root, bevel_w=0.003)
    _cyl(col, "Hero_Battery_TermPos", (0.90, 0.49, 0.68), (0.90, 0.49, 0.708), 0.010, 0.009, mats["mems_gold_traces"], root, 16)
    _cyl(col, "Hero_Battery_TermNeg", (0.90, 0.60, 0.68), (0.90, 0.60, 0.708), 0.010, 0.009, steel, root, 16)
    _box(col, "Hero_Battery_PosCover", (0.88, 0.92, 0.47, 0.515, 0.682, 0.712), bat_red, root, bevel_w=0.002)
    _tube(col, "Hero_Battery_Cable_Red", [(0.90, 0.49, 0.695), (0.96, 0.46, 0.69), (1.04, 0.43, 0.63), (1.06, 0.40, 0.54)], 0.008, bat_red, root, 12)
    _tube(col, "Hero_Battery_Cable_Black", [(0.90, 0.60, 0.695), (0.85, 0.62, 0.65), (0.80, 0.58, 0.58)], 0.008, hose, root, 12)

    # Far-side Strut Tower + Helical Red Coilover Spring + Vacuum Brake Booster & Master Cylinder
    _cyl(col, "Hero_Strut_Tower_R", (1.00, 0.55, 0.44), (1.00, 0.55, 0.78), 0.085, 0.075, rail_m, root, 24)
    _cyl(col, "Hero_Strut_Damper_R", (1.00, 0.55, 0.30), (1.00, 0.55, 0.80), 0.022, 0.022, steel, root, 20)
    spring_pts = [(1.00 + 0.048 * math.cos(t), 0.55 + 0.048 * math.sin(t), 0.38 + 0.34 * (i / 48.0)) for i in range(49) for t in (i * 0.68,)]
    _tube(col, "Hero_Strut_CoilSpring_R", spring_pts, 0.008, red, root, 10)
    _cyl(col, "Hero_Brake_Booster", (0.77, 0.24, 0.67), (0.85, 0.24, 0.67), 0.095, 0.092, blk, root, 28)
    _cyl(col, "Hero_Brake_MasterCyl", (0.85, 0.24, 0.67), (0.93, 0.24, 0.67), 0.024, 0.022, alu, root, 20)

    # Twin Forged Steel Front Crumple Rails + Dark Recessed Steel Crash Crossmember + Firewall Bulkhead
    crumple_rail = _box(col, "Hero_Crumple_Rail", (0.74, 1.54, 0.030, 0.115, 0.515, 0.640), rail_m, root, bevel_w=0.004)
    for k in range(5):
        bx = 1.06 + k * 0.085
        _box(col, f"Hero_Rail_CrushBead_{k}", (bx - 0.012, bx + 0.012, 0.024, 0.121, 0.510, 0.645), steel, root, bevel_w=0.002)
    _box(col, "Hero_Crumple_Rail_R", (0.74, 1.54, 0.420, 0.505, 0.515, 0.640), rail_m, root, bevel_w=0.004)
    _box(col, "Hero_Front_Crash_Beam", (1.42, 1.48, -0.32, 0.56, 0.44, 0.55), rail_m, root, bevel_w=0.005)
    _box(col, "Hero_Engine_Bay_FloorTray", (0.78, 1.48, 0.02, 0.66, 0.24, 0.275), mats["interior_dark_trim"], root, bevel_w=0.004)
    firewall = _box(col, "Hero_Firewall_Bulkhead", (0.74, 0.78, 0.030, 0.680, 0.270, 0.960), rail_m, root, bevel_w=0.004)

    # Engine-bay fastener bolts, stainless coolant hose clamps & corrugated secondary wiring harness looms (Ticket #8)
    for k in range(6):
        bx = 0.84 + k * 0.115
        _cyl(col, f"Hero_Rail_HexBolt_{k:02d}", (bx, 0.025, 0.580), (bx, 0.036, 0.580), 0.007, 0.007, steel, root, 6)
        _cyl(col, f"Hero_Rail_HexBoltTop_{k:02d}", (bx, 0.072, 0.638), (bx, 0.072, 0.648), 0.0065, 0.0065, alu, root, 6)
    for nm, loc_c in (("UpperA", (1.35, 0.14, 0.69)), ("UpperB", (1.22, 0.175, 0.665)), ("LowerA", (1.35, 0.44, 0.33))):
        _torus_ring(col, f"Hero_HoseClamp_{nm}", loc_c, (0.0, 0.0, 90.0), 0.0195, 0.0024, steel, root, 20, 8)
    _tube(col, "Hero_Engine_Harness_Main", [(0.78, 0.14, 0.72), (0.92, 0.12, 0.70), (1.08, 0.11, 0.69), (1.24, 0.12, 0.66), (1.33, 0.14, 0.60)], 0.007, hose, root, 12)
    _tube(col, "Hero_Engine_Harness_Alt", [(0.82, 0.13, 0.62), (0.98, 0.11, 0.58), (1.16, 0.10, 0.56)], 0.0055, hose, root, 10)
    for k, hp in enumerate(((0.92, 0.12, 0.70), (1.08, 0.11, 0.69), (1.24, 0.12, 0.66))):
        _cyl(col, f"Hero_Engine_HarnessClip_{k:02d}", (hp[0] - 0.009, hp[1], hp[2]), (hp[0] + 0.009, hp[1], hp[2]), 0.010, 0.010, steel, root, 12)
    return {"crumple_rail": crumple_rail, "firewall": firewall}


def _build_cockpit_dash_and_harness(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Sculpted dashboard with glowing cluster gauges, pedals, steering column + U-joint, ECU & Yellow SRS Harness."""
    dash_m, gloss, steel, alu = mats["steering_hub_polymer"], mats["gloss_bezel_black"], mats["cnc_machined_steel"], mats["engine_cast_aluminum"]
    glow_c, glow_srs, yel, blk = mats["dash_cluster_glow"], mats["dash_srs_lamp"], mats["srs_yellow_harness"], mats["engine_hose_rubber"]

    # Sculpted cockpit dashboard cleanly sectioned at Y=-0.16 so Beat 2 macro camera has zero occlusion!
    _box(col, "Hero_Dash_UpperCowl", (0.34, 0.74, -0.16, 0.66, 0.89, 1.00), dash_m, root, bevel_w=0.014)
    _box(col, "Hero_Dash_LowerKnee", (0.44, 0.74, 0.14, 0.66, 0.66, 0.90), mats["interior_dark_trim"], root, bevel_w=0.008)
    _box(col, "Hero_Dash_ClusterHood", (0.28, 0.56, -0.14, 0.16, 0.96, 1.06), dash_m, root, bevel_w=0.012)
    _box(col, "Hero_Dash_ClusterFace", (0.44, 0.46, -0.11, 0.13, 0.93, 1.03), gloss, root, bevel_w=0.003)
    # Glowing speedometer & tachometer dial rings + red SRS airbag warning indicator
    for nm, gy in (("Tach", -0.048), ("Speedo", 0.056)):
        _torus_ring(col, f"Hero_Dash_GaugeRing_{nm}", (0.436, gy, 0.982), (0.0, 0.0, 0.0), 0.036, 0.0035, glow_c, root, 28, 8)
        _box(col, f"Hero_Dash_Needle_{nm}", (0.432, 0.436, gy - 0.002, gy + 0.026, 0.980, 0.985), glow_srs, root, bevel_w=0.0005)
    _cyl(col, "Hero_Dash_SRS_Indicator", (0.432, 0.004, 1.012), (0.437, 0.004, 1.012), 0.0065, 0.0065, glow_srs, root, 16)
    # Center console infotainment screen & HVAC vents (+Y side)
    _box(col, "Hero_Dash_Infotainment", (0.38, 0.42, 0.24, 0.48, 0.86, 0.99), gloss, root, bevel_w=0.004)
    _box(col, "Hero_Dash_ScreenGlow", (0.376, 0.381, 0.26, 0.46, 0.88, 0.97), glow_c, root, bevel_w=0.0)
    _box(col, "Hero_Center_ConsoleTunnel", (-0.36, 0.44, 0.24, 0.46, 0.28, 0.64), mats["interior_dark_trim"], root, bevel_w=0.012)

    # Brushed steel Accelerator & Brake pedals on articulated steel levers (feet rest cleanly nearby!)
    _cyl(col, "Hero_Pedal_BrakeArm", (0.66, 0.02, 0.62), (0.52, 0.02, 0.39), 0.007, 0.007, steel, root, 12)
    _box(col, "Hero_Pedal_BrakePad", (0.495, 0.520, -0.022, 0.062, 0.355, 0.415), steel, root, bevel_w=0.003)
    _cyl(col, "Hero_Pedal_GasArm", (0.68, -0.08, 0.58), (0.54, -0.08, 0.36), 0.006, 0.006, steel, root, 12)
    _box(col, "Hero_Pedal_GasPad", (0.520, 0.542, -0.105, -0.055, 0.325, 0.410), blk, root, bevel_w=0.003)

    # Articulated Steering Column Shaft + CNC Universal Joint (U-Joint) + Dark Charcoal Polymer Clockspring + Copper Coil & Yellow SRS Plug
    column = _cyl(col, "Hero_Steering_Column", (0.74, 0.0, 0.728), (0.1945, 0.0, 0.9598), 0.022, 0.022, steel, root, 28)
    _cyl(col, "Hero_Steering_ColumnSleeve", (0.58, 0.0, 0.796), (0.28, 0.0, 0.924), 0.032, 0.030, dash_m, root, 24)
    _cyl(col, "Hero_Steering_UJoint_Yoke", (0.71, 0.0, 0.740), (0.76, 0.0, 0.718), 0.030, 0.030, alu, root, 20)
    _cyl(col, "Hero_Steering_Clockspring", (0.215, 0.0, 0.950), (0.258, 0.0, 0.932), 0.044, 0.044, dash_m, root, 28)
    _cyl(col, "Hero_Steering_Clockspring_Coil", (0.212, 0.0, 0.951), (0.218, 0.0, 0.948), 0.034, 0.034, mats["copper_squib_leads"], root, 24)
    _box(col, "Hero_Steering_Clockspring_Plug", (0.218, 0.244, -0.050, -0.036, 0.934, 0.956), yel, root, bevel_w=0.002)

    # Die-cast Aluminum SRS Airbag Control Unit (ECU) + Yellow Multi-Pin Connector
    ecu = _box(col, "Hero_SRS_ECU_Box", (0.66, 0.75, 0.015, 0.135, 0.545, 0.645), alu, root, bevel_w=0.004)
    _box(col, "Hero_SRS_ECU_Connector", (0.69, 0.74, -0.010, 0.020, 0.578, 0.622), yel, root, bevel_w=0.002)

    # Official Corrugated Yellow SRS Armored Wiring Harness from MEMS -> ECU -> Column -> Hub!
    harness = _tube(col, "Hero_SRS_Yellow_Harness", list(C.SRS_HARNESS_WAYPOINTS), 0.0085, yel, root, 14)
    for k in range(1, len(C.SRS_HARNESS_WAYPOINTS) - 1):
        p = C.SRS_HARNESS_WAYPOINTS[k]
        _cyl(col, f"Hero_SRS_HarnessClip_{k:02d}", (p[0] - 0.014, p[1], p[2]), (p[0] + 0.014, p[1], p[2]), 0.0115, 0.0115, blk, root, 14)
    return {"column": column, "ecu": ecu, "harness": harness}


def build_car_teardown(col: Any, mats: dict[str, Any], sled_root: Any) -> dict[str, Any]:
    """Assemble full automotive front-end engine bay, cockpit dashboard, pedals, ECU & Yellow SRS Harness."""
    _build_engine_assembly(col, mats, sled_root)
    chassis = _build_radiator_battery_chassis(col, mats, sled_root)
    cockpit = _build_cockpit_dash_and_harness(col, mats, sled_root)
    return {**chassis, **cockpit}
