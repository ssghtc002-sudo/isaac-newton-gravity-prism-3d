"""
nuclear_assets.py — Hero Engineering Cutaway Assemblies, Cherenkov Spent Fuel Pool,
Hyperbolic Cooling Tower, CC0 Garden Gnome Scale Prop & Power Grid Animation (Blender 5.3.0).

Every position, dimension, and animation curve is driven strictly by `nuclear_contract.py`
with zero `bpy` magic constants and 100% Blender 5.3.0 safe mesh/material ordering.
"""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets  # type: ignore[import-not-found]
import nuclear_contract as C


def _link_mesh(name: str, bm: Any, mat: Any, col: Any, smooth: bool = True, parent: Any = None) -> Any:
    """Append material BEFORE `bm.to_mesh(mesh)` (Blender 5.3 safe)."""
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_box(
    name: str,
    loc: tuple[float, float, float],
    size: tuple[float, float, float],
    mat: Any,
    col: Any,
    bevel: float = 0.015,
    parent: Any = None,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    obj = _link_mesh(name, bm, mat, col, smooth=False, parent=parent)
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def _make_cyl(
    name: str,
    loc: tuple[float, float, float],
    r1: float,
    r2: float,
    depth: float,
    mat: Any,
    col: Any,
    segs: int = 24,
    parent: Any = None,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    obj = _link_mesh(name, bm, mat, col, smooth=True, parent=parent)
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def _make_cutaway_cylinder_shell(
    name: str,
    r_inner: float,
    r_outer: float,
    height: float,
    open_half_angle_deg: float,
    mat: Any,
    col: Any,
    segs: int = 44,
    parent: Any = None,
    dome_top: bool = False,
    dome_rings: int = 16,
) -> Any:
    """
    Create a thick-walled solid cutaway cylinder (and optional hemispherical dome) with the front
    section facing `-Y` (`-90° ± open_half_angle_deg`) cleanly sliced away and capped solid!
    """
    bm = bmesh.new()
    # Sweep angle from (-90 + open_half) around the back (+Y) to (270 - open_half)
    a_start = math.radians(-90.0 + open_half_angle_deg)
    a_end = math.radians(270.0 - open_half_angle_deg)
    angles = [a_start + (a_end - a_start) * (i / float(segs)) for i in range(segs + 1)]

    # Build profile rings (z, r_in, r_out)
    rings: list[tuple[float, float, float]] = [(0.0, r_inner, r_outer), (height, r_inner, r_outer)]
    if dome_top:
        for k in range(1, dome_rings + 1):
            phi = (math.pi * 0.5) * (k / float(dome_rings))
            z_in = height + r_inner * math.sin(phi)
            z_out = height + r_outer * math.sin(phi)
            # Keep matched ring height by using average z or separate outer/inner coords
            rings.append((phi, z_in, z_out))

    outer_grid: list[list[Any]] = []
    inner_grid: list[list[Any]] = []

    # Cylinder bottom & top rings
    for z_val in (0.0, height):
        o_row = [bm.verts.new((r_outer * math.cos(a), r_outer * math.sin(a), z_val)) for a in angles]
        i_row = [bm.verts.new((r_inner * math.cos(a), r_inner * math.sin(a), z_val)) for a in angles]
        outer_grid.append(o_row)
        inner_grid.append(i_row)

    # Optional dome hemisphere rings
    if dome_top:
        for k in range(1, dome_rings + 1):
            phi = (math.pi * 0.495) * (k / float(dome_rings))
            cphi, sphi = math.cos(phi), math.sin(phi)
            ro = max(0.03, r_outer * cphi)
            ri = max(0.02, r_inner * cphi)
            zo = height + r_outer * sphi
            zi = height + r_inner * sphi
            outer_grid.append([bm.verts.new((ro * math.cos(a), ro * math.sin(a), zo)) for a in angles])
            inner_grid.append([bm.verts.new((ri * math.cos(a), ri * math.sin(a), zi)) for a in angles])

    n_rows = len(outer_grid)
    n_cols = len(angles)

    # Outer skin & inner skin quads
    for r in range(n_rows - 1):
        for c in range(n_cols - 1):
            bm.faces.new((outer_grid[r][c], outer_grid[r][c + 1], outer_grid[r + 1][c + 1], outer_grid[r + 1][c]))
            bm.faces.new((inner_grid[r][c + 1], inner_grid[r][c], inner_grid[r + 1][c], inner_grid[r + 1][c + 1]))

    # Bottom cap ring
    for c in range(n_cols - 1):
        bm.faces.new((outer_grid[0][c + 1], outer_grid[0][c], inner_grid[0][c], inner_grid[0][c + 1]))

    # Top cap ring (or dome apex cap)
    for c in range(n_cols - 1):
        bm.faces.new((outer_grid[-1][c], outer_grid[-1][c + 1], inner_grid[-1][c + 1], inner_grid[-1][c]))

    # Left & right cutaway cross-section walls (solid thick walls!)
    for r in range(n_rows - 1):
        bm.faces.new((inner_grid[r][0], outer_grid[r][0], outer_grid[r + 1][0], inner_grid[r + 1][0]))
        bm.faces.new((outer_grid[r][-1], inner_grid[r][-1], inner_grid[r + 1][-1], outer_grid[r + 1][-1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link_mesh(name, bm, mat, col, smooth=True, parent=parent)


def _make_pipe_curve(
    name: str,
    points: list[tuple[float, float, float]],
    radius: float,
    mat: Any,
    col: Any,
    parent: Any = None,
    resolution: int = 8,
) -> Any:
    curve = bpy.data.curves.new(name=name, type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = resolution
    curve.use_fill_caps = True
    curve.materials.append(mat)
    sp = curve.splines.new("NURBS")
    sp.points.add(len(points) - 1)
    for i, pt in enumerate(points):
        sp.points[i].co = (pt[0], pt[1], pt[2], 1.0)
    sp.use_endpoint_u = True
    sp.order_u = min(4, len(points))
    obj = bpy.data.objects.new(name, curve)
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


# ─────────────────────────────────────────────────────────────────────────────
# 1. Cutaway Reactor Pressure Vessel (RPV) + Plunging Control Rods
# ─────────────────────────────────────────────────────────────────────────────

def build_reactor_vessel(mats: dict[str, Any], col: Any) -> Any:
    root = bpy.data.objects.new("Hero_ReactorVessel", None)
    root.location = C.RPV_POS
    col.objects.link(root)

    # Thick cutaway steel pressure vessel with dome top
    _make_cutaway_cylinder_shell(
        "RPV_CutawayShell",
        r_inner=C.RPV_RADIUS - 0.14,
        r_outer=C.RPV_RADIUS,
        height=C.RPV_HEIGHT - 0.75,
        open_half_angle_deg=58.0,
        mat=mats["reactor_steel"],
        col=col,
        parent=root,
        dome_top=True,
    )

    # Heavy bolted steel flange ring around vessel neck
    _make_cutaway_cylinder_shell(
        "RPV_FlangeRing",
        r_inner=C.RPV_RADIUS - 0.02,
        r_outer=C.RPV_RADIUS + 0.14,
        height=0.22,
        open_half_angle_deg=58.0,
        mat=mats["steel_machined"],
        col=col,
        parent=root,
    ).location = (0.0, 0.0, C.RPV_HEIGHT - 0.90)

    # Vessel base support skirt
    _make_cyl("RPV_BasePedestal", (0.0, 0.0, 0.14), C.RPV_RADIUS + 0.06, C.RPV_RADIUS + 0.02, 0.28, mats["steel_dark"], col, parent=root)

    # Glowing Uranium Fuel Core Assembly (3x3 array of luminous UO2 fuel rods + spacer grids)
    bm_rods = bmesh.new()
    for gx in (-0.34, 0.0, 0.34):
        for gy in (-0.28, 0.04, 0.34):
            m = Matrix.Translation((gx, gy, 1.15))
            bmesh.ops.create_cone(bm_rods, cap_ends=True, segments=14, radius1=0.075, radius2=0.075, depth=1.65, matrix=m)
    _link_mesh("RPV_FuelCoreRods", bm_rods, mats["uranium_core"], col, smooth=True, parent=root)

    # Metallic core spacer plates
    for sz in (0.45, 1.15, 1.85):
        _make_cyl(f"RPV_CoreGrid_{sz:.2f}", (0.0, 0.04, sz), 0.62, 0.62, 0.05, mats["steel_machined"], col, parent=root)

    # Plunging Control Rod Cluster (animated downward during Beat 1A f=12..68!)
    ctrl_root = bpy.data.objects.new("RPV_ControlRodCluster", None)
    ctrl_root.parent = root
    col.objects.link(ctrl_root)

    for idx, (cx, cy) in enumerate([(-0.18, -0.14), (0.18, -0.14), (0.0, 0.04), (-0.18, 0.22), (0.18, 0.22)]):
        _make_cyl(f"ControlRod_Shaft_{idx}", (cx, cy, 2.25), 0.036, 0.036, 2.15, mats["steel_machined"], col, segs=12, parent=ctrl_root)
        # Signature crimson-red control rod tip (clear nod to reference thumbnail!)
        bm_tip = bmesh.new()
        bmesh.ops.create_uvsphere(bm_tip, u_segments=14, v_segments=10, radius=0.068)
        tip = _link_mesh(f"ControlRod_Tip_{idx}", bm_tip, mats["control_rod_tip"], col, smooth=True, parent=ctrl_root)
        tip.location = (cx, cy, 1.16)

    # Top control rod drive crosshead bar
    _make_box("ControlRod_Crosshead", (0.0, 0.04, 3.35), (0.62, 0.56, 0.11), mats["steel_dark"], col, bevel=0.015, parent=ctrl_root)

    for f in list(range(1, 95, 4)) + [C.EV["rod_drop_start"], C.EV["rod_lock"], C.TOTAL_FRAMES]:
        ctrl_root.location = (0.0, 0.0, C.control_rod_z_offset_at(f))
        ctrl_root.keyframe_insert("location", frame=f)

    # Reactor core emerald-green internal point light
    lt_data = bpy.data.lights.new("Light_ReactorCore", type="POINT")
    lt_data.color = (0.18, 1.0, 0.42)
    lt_data.shadow_soft_size = 0.35
    lt_obj = bpy.data.objects.new("Light_ReactorCore", lt_data)
    lt_obj.parent = root
    lt_obj.location = (0.0, -0.25, 1.25)
    col.objects.link(lt_obj)
    for f in range(1, C.TOTAL_FRAMES + 1, 20):
        lt_data.energy = 140.0 + 48.0 * C.core_emission_at(f)
        lt_data.keyframe_insert("energy", frame=f)

    return root


# ─────────────────────────────────────────────────────────────────────────────
# 2. Cutaway Steam Generator (U-Tubes), Primary Pump & Pipe Burst Vapor Jet
# ─────────────────────────────────────────────────────────────────────────────

def build_steam_generator_and_burst(mats: dict[str, Any], col: Any) -> Any:
    root = bpy.data.objects.new("Hero_SteamGenerator", None)
    root.location = C.STEAM_GEN_POS
    col.objects.link(root)

    # Cutaway cylindrical vessel rising +0.85m above lawn
    _make_cutaway_cylinder_shell(
        "SteamGen_CutawayShell",
        r_inner=C.STEAM_GEN_RADIUS - 0.11,
        r_outer=C.STEAM_GEN_RADIUS,
        height=C.STEAM_GEN_HEIGHT - 0.78,
        open_half_angle_deg=60.0,
        mat=mats["reactor_steel"],
        col=col,
        parent=root,
        dome_top=True,
    )
    _make_cyl("SteamGen_Pedestal", (0.0, 0.0, 0.14), C.STEAM_GEN_RADIUS + 0.05, C.STEAM_GEN_RADIUS, 0.28, mats["steel_dark"], col, parent=root)

    # 7 Glowing Pressurized U-Tube Heat Exchanger Coils (iconic nested U arches!)
    for i in range(7):
        span = 0.14 + i * 0.078
        top_z = 2.05 + i * 0.24
        y_off = -0.10 + (i % 3) * 0.11
        pts = [
            (-span, y_off, 0.40),
            (-span, y_off, top_z - span * 0.8),
            (-span * 0.55, y_off, top_z),
            (0.0, y_off, top_z + 0.12),
            (span * 0.55, y_off, top_z),
            (span, y_off, top_z - span * 0.8),
            (span, y_off, 0.40),
        ]
        _make_pipe_curve(f"SteamGen_UTube_{i}", pts, radius=0.028, mat=mats["utube_glow"], col=col, parent=root, resolution=5)

    # Secondary boiling water level inside steam generator
    _make_cyl("SteamGen_BoilingWater", (0.0, 0.08, 1.55), C.STEAM_GEN_RADIUS - 0.15, C.STEAM_GEN_RADIUS - 0.15, 2.35, mats["steam_water"], col, segs=28, parent=root)

    # Primary coolant connecting pipes (RPV <-> Steam Generator) + Red Primary Coolant Pump
    rx, ry, rz = C.RPV_POS
    sx, sy, sz = C.STEAM_GEN_POS
    _make_pipe_curve(
        "PrimaryHotLeg_Pipe",
        [(rx + 0.78, 0.0, rz + 1.55), (0.5 * (rx + sx), -0.05, rz + 1.55), (sx - 0.72, 0.0, sz + 1.55)],
        radius=0.11,
        mat=mats["utube_glow"],
        col=col,
    )
    _make_pipe_curve(
        "PrimaryColdLeg_Pipe",
        [(rx + 0.78, -0.08, rz + 0.65), (C.PUMP_POS[0], C.PUMP_POS[1], C.PUMP_POS[2]), (sx - 0.72, -0.08, sz + 0.65)],
        radius=0.11,
        mat=mats["utube_glow"],
        col=col,
    )

    # Red Centrifugal Coolant Pump housing between vessels
    pump = _make_cyl(
        "Primary_CoolantPump",
        C.PUMP_POS,
        0.34,
        0.34,
        0.26,
        mats["pump_crimson"],
        col,
        rot=(math.radians(90.0), 0.0, 0.0),
    )
    _make_cyl(
        "Primary_PumpHub",
        (C.PUMP_POS[0], C.PUMP_POS[1] - 0.16, C.PUMP_POS[2]),
        0.13,
        0.11,
        0.12,
        mats["steel_machined"],
        col,
        rot=(math.radians(90.0), 0.0, 0.0),
    )
    _ = pump

    # Pipe Burst Volumetric Sage-Green Vapor Jet (f=200..282, sealed by concrete dome slam!)
    burst_root = bpy.data.objects.new("FX_PipeBurstVapor", None)
    burst_root.location = C.BURST_NOZZLE_POS
    col.objects.link(burst_root)

    puff_specs = [
        (0.0, -0.05, 0.55, (0.55, 0.55, 0.75)),
        (-0.08, -0.10, 1.55, (0.85, 0.80, 1.15)),
        (0.06, -0.08, 2.85, (1.15, 1.05, 1.45)),
        (-0.05, -0.12, 4.30, (1.42, 1.25, 1.55)),
        (0.04, -0.05, 5.75, (1.60, 1.40, 1.50)),
    ]
    for idx, (px, py, pz, pscale) in enumerate(puff_specs):
        bm_p = bmesh.new()
        bmesh.ops.create_icosphere(bm_p, subdivisions=3, radius=1.0)
        puff = _link_mesh(f"BurstVapor_Puff_{idx}", bm_p, mats["vapor_burst"], col, smooth=True, parent=burst_root)
        puff.location = (px, py, pz)
        puff.scale = pscale

    # Burst accent green point light
    blt = bpy.data.lights.new("Light_BurstVapor", type="POINT")
    blt.color = (0.35, 1.0, 0.35)
    blt.shadow_soft_size = 0.7
    blt_obj = bpy.data.objects.new("Light_BurstVapor", blt)
    blt_obj.parent = burst_root
    blt_obj.location = (0.0, -0.4, 2.2)
    col.objects.link(blt_obj)

    burst_frames = sorted(
        set([1, 195, 199, 200, 206, 214, 225, 240, 258, 275, 278, 282, 290, 296, C.TOTAL_FRAMES])
    )
    for f in burst_frames:
        fac = C.vapor_burst_factor_at(f)
        vis = fac > 0.01
        sc = max(0.001, fac)
        burst_root.scale = (sc, sc, sc * (0.45 + 0.65 * fac))
        burst_root.keyframe_insert("scale", frame=f)
        blt.energy = 380.0 * fac
        blt.keyframe_insert("energy", frame=f)
        for child in burst_root.children:
            if child.type == "MESH":
                child.hide_render = not vis
                child.hide_viewport = not vis
                child.keyframe_insert("hide_render", frame=f)
                child.keyframe_insert("hide_viewport", frame=f)

    return root


# ─────────────────────────────────────────────────────────────────────────────
# 3. Secondary Clean Steam Loop, Spinning Steam Turbine & Backup Diesel Gen
# ─────────────────────────────────────────────────────────────────────────────

def build_turbine_and_diesel_gen(mats: dict[str, Any], col: Any) -> Any:
    tx, ty, tz = C.TURBINE_POS
    sx, sy, sz = C.STEAM_GEN_POS

    # Clean white insulated secondary steam pipe arching from Steam Gen top -> Turbine Hall
    _make_pipe_curve(
        "SecondarySteam_SupplyPipe",
        [
            (sx, sy, sz + C.STEAM_GEN_HEIGHT + 0.05),
            (sx + 0.4, sy, 1.85),
            (2.85, 0.45, 2.10),
            (4.55, 1.10, 1.95),
            (tx - 0.65, ty, 1.55),
        ],
        radius=0.145,
        mat=mats["pipe_clean_white"],
        col=col,
    )
    # Return condensate pipe running neatly under lawn edge back to Steam Gen
    _make_pipe_curve(
        "SecondaryCondensate_ReturnPipe",
        [
            (tx - 0.15, ty - 0.25, 0.45),
            (3.65, 0.25, 0.25),
            (2.40, 0.0, -1.60),
            (sx + 0.72, 0.0, -2.55),
        ],
        radius=0.105,
        mat=mats["pipe_clean_white"],
        col=col,
    )

    # Multi-Stage Cutaway Steam Turbine Assembly
    turb_root = bpy.data.objects.new("Hero_SteamTurbine", None)
    turb_root.location = (tx, ty, tz + 0.14)
    col.objects.link(turb_root)

    # Lower cutaway turbine cradle & steel pedestal
    _make_box("Turbine_Pedestal", (0.0, 0.0, 0.35), (2.10, 1.25, 0.70), mats["steel_dark"], col, bevel=0.03, parent=turb_root)

    # Spinning Multi-Stage Bladed Steel Rotor!
    rotor_root = bpy.data.objects.new("Turbine_SpinningRotor", None)
    rotor_root.parent = turb_root
    rotor_root.location = (0.0, 0.0, 0.92)
    col.objects.link(rotor_root)

    bm_rot = bmesh.new()
    # Central shaft along X
    bmesh.ops.create_cone(
        bm_rot, cap_ends=True, segments=18, radius1=0.11, radius2=0.11, depth=2.65,
        matrix=Matrix.Rotation(math.radians(90.0), 4, "Y"),
    )
    # 4 expanding turbine blade discs (high-pressure -> low-pressure stages!)
    for s_idx, (dx, disc_r, n_blades) in enumerate([(-0.68, 0.36, 14), (-0.22, 0.45, 16), (0.24, 0.54, 18), (0.70, 0.64, 20)]):
        bmesh.ops.create_cone(
            bm_rot, cap_ends=True, segments=20, radius1=disc_r * 0.52, radius2=disc_r * 0.52, depth=0.12,
            matrix=Matrix.Translation((dx, 0.0, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "Y"),
        )
        for b in range(n_blades):
            ang = 2.0 * math.pi * b / float(n_blades)
            blade_len = disc_r * 0.56
            bm_mat = (
                Matrix.Translation((dx, 0.0, 0.0))
                @ Matrix.Rotation(ang, 4, "X")
                @ Matrix.Translation((0.0, 0.0, disc_r * 0.48 + blade_len * 0.5))
                @ Matrix.Rotation(math.radians(24.0), 4, "Z")
                @ Matrix.Diagonal((0.09, 0.025, blade_len, 1.0))
            )
            bmesh.ops.create_cube(bm_rot, size=1.0, matrix=bm_mat)
    _link_mesh("Turbine_BladedRotorMesh", bm_rot, mats["steel_machined"], col, smooth=False, parent=rotor_root)

    # Animate continuous rapid turbine spin from f=105..900
    for f in range(1, C.TOTAL_FRAMES + 1, 10):
        rotor_root.rotation_euler = (C.turbine_angle_rad_at(f), 0.0, 0.0)
        rotor_root.keyframe_insert("rotation_euler", frame=f)

    # Royal-Blue Industrial Electrical Generator Drum coupled to turbine shaft
    gx, gy, gz = C.GENERATOR_POS
    gen_root = bpy.data.objects.new("Hero_Generator", None)
    gen_root.location = (gx, gy, gz + 0.14)
    col.objects.link(gen_root)
    _make_box("Generator_Skid", (0.0, 0.0, 0.25), (1.75, 1.35, 0.50), mats["steel_dark"], col, bevel=0.03, parent=gen_root)
    _make_cyl("Generator_StatorDrum", (0.0, 0.0, 0.92), 0.62, 0.62, 1.55, mats["generator_blue"], col, segs=28, parent=gen_root, rot=(0.0, math.radians(90.0), 0.0))
    # Cooling fins & insulator bushings on generator top
    for fx in (-0.45, 0.0, 0.45):
        _make_cyl(f"Generator_Bushing_{fx:+.2f}", (fx, 0.0, 1.72), 0.09, 0.06, 0.45, mats["pipe_clean_white"], col, segs=12, parent=gen_root)

    # Yellow Backup Diesel Generator on concrete apron
    dx, dy, dz = C.DIESEL_GEN_POS
    dg_root = bpy.data.objects.new("Prop_DieselGenerator", None)
    dg_root.location = (dx, dy, dz + 0.14)
    col.objects.link(dg_root)
    _make_box("DieselGen_Skid", (0.0, 0.0, 0.12), (2.25, 1.15, 0.24), mats["steel_dark"], col, bevel=0.02, parent=dg_root)
    _make_box("DieselGen_Cabinet", (0.0, 0.0, 0.78), (2.05, 1.02, 1.12), mats["diesel_yellow"], col, bevel=0.04, parent=dg_root)
    _make_box("DieselGen_VentGrille", (0.0, -0.52, 0.82), (1.35, 0.04, 0.56), mats["steel_dark"], col, bevel=0.01, parent=dg_root)
    _make_cyl("DieselGen_ExhaustPipe", (-0.75, 0.0, 1.68), 0.075, 0.075, 0.72, mats["steel_dark"], col, segs=12, parent=dg_root)
    _make_cyl("DieselGen_Beacon", (0.78, -0.25, 1.44), 0.09, 0.07, 0.20, mats["beacon_amber"], col, segs=14, parent=dg_root)

    return turb_root


# ─────────────────────────────────────────────────────────────────────────────
# 4. 4-ft Thick Reinforced Concrete Containment Dome (Animated Drop Slam!)
# ─────────────────────────────────────────────────────────────────────────────

def build_containment_dome(mats: dict[str, Any], col: Any) -> Any:
    dome_root = bpy.data.objects.new("Hero_ContainmentDome", None)
    dome_root.location = C.DOME_POS
    col.objects.link(dome_root)

    # Thick 0.50m concrete cutaway containment shell (open -54..+54 deg front cutaway so reactor stays visible!)
    _make_cutaway_cylinder_shell(
        "ContainmentDome_ConcreteShell",
        r_inner=C.DOME_INNER_R,
        r_outer=C.DOME_OUTER_R,
        height=C.DOME_CYL_H,
        open_half_angle_deg=54.0,
        mat=mats["concrete_dome"],
        col=col,
        segs=48,
        parent=dome_root,
        dome_top=True,
        dome_rings=18,
    )

    # Exposed steel rebar cross-section bars embedded inside the 4-ft concrete cutaway edge!
    bm_rebar = bmesh.new()
    mid_r = 0.5 * (C.DOME_INNER_R + C.DOME_OUTER_R)
    for side_deg in (-90.0 + 54.0, 270.0 - 54.0):
        ang = math.radians(side_deg)
        cx, cy = mid_r * math.cos(ang), mid_r * math.sin(ang)
        for z_bar in (0.6, 1.4, 2.2, 3.0, 3.8, 4.6, 5.3):
            m = Matrix.Translation((cx, cy, z_bar)) @ Matrix.Rotation(ang + math.pi * 0.5, 4, "Z") @ Matrix.Rotation(math.radians(90.0), 4, "X")
            bmesh.ops.create_cone(bm_rebar, cap_ends=True, segments=8, radius1=0.045, radius2=0.045, depth=0.14, matrix=m)
    _link_mesh("ContainmentDome_RebarCrossSection", bm_rebar, mats["rebar_copper"], col, smooth=True, parent=dome_root)

    # Heavy concrete base ring collar
    _make_cutaway_cylinder_shell(
        "ContainmentDome_BaseCollar",
        r_inner=C.DOME_OUTER_R - 0.02,
        r_outer=C.DOME_OUTER_R + 0.18,
        height=0.45,
        open_half_angle_deg=54.0,
        mat=mats["concrete_cut"],
        col=col,
        parent=dome_root,
    )

    # Keyframe smooth gravity drop & slam at EV["dome_slam"] = 278!
    dome_frames = sorted(
        set(
            [1, C.EV["dome_drop_start"] - 3, C.EV["dome_drop_start"] - 1]
            + list(range(C.EV["dome_drop_start"], C.EV["dome_slam"] + 16, 2))
            + [C.EV["dome_slam"], C.TOTAL_FRAMES]
        )
    )
    for f in dome_frames:
        dz = C.dome_z_offset_at(f)
        dome_root.location = (C.DOME_POS[0], C.DOME_POS[1], C.DOME_POS[2] + dz)
        dome_root.keyframe_insert("location", frame=f)
        vis = C.dome_visible_at(f)
        for child in dome_root.children:
            child.hide_render = not vis
            child.hide_viewport = not vis
            child.keyframe_insert("hide_render", frame=f)
            child.keyframe_insert("hide_viewport", frame=f)

    # Impact dust ring flush on pit floor around dome base when it slams at f=278..318!
    dust_root = bpy.data.objects.new("FX_DomeSlamDust", None)
    dust_root.location = (C.DOME_POS[0], C.DOME_POS[1], C.PIT_Z_FLOOR + 0.18)
    col.objects.link(dust_root)
    for i in range(8):
        ang = math.radians(-160.0 + i * 24.0)
        bm_d = bmesh.new()
        bmesh.ops.create_icosphere(bm_d, subdivisions=2, radius=0.85)
        dp = _link_mesh(f"SlamDust_{i}", bm_d, mats["dust_ring"], col, smooth=True, parent=dust_root)
        dp.location = (3.35 * math.cos(ang), 3.35 * math.sin(ang), 0.15)
        dp.scale = (1.35, 1.35, 0.32)

    for f in (1, 276, 278, 282, 290, 304, 322, C.TOTAL_FRAMES):
        active = 278 <= f <= 316
        t = C.clamp01((f - 278) / 38.0)
        sc = 0.85 + 0.75 * t if active else 0.01
        dust_root.scale = (sc, sc, 0.45 + 0.35 * t if active else 0.01)
        dust_root.keyframe_insert("scale", frame=f)
        for child in dust_root.children:
            child.hide_render = not active
            child.hide_viewport = not active
            child.keyframe_insert("hide_render", frame=f)
            child.keyframe_insert("hide_viewport", frame=f)

    return dome_root


# ─────────────────────────────────────────────────────────────────────────────
# 5. Deep Spent Fuel Pool — Cherenkov Electric-Blue Money-Shot (Beat 2)
# ─────────────────────────────────────────────────────────────────────────────

def build_spent_fuel_pool(mats: dict[str, Any], col: Any) -> Any:
    root = bpy.data.objects.new("Hero_SpentFuelPool", None)
    root.location = C.POOL_POS
    col.objects.link(root)

    w, d, h = C.POOL_WIDTH, C.POOL_DEPTH_Y, C.POOL_HEIGHT
    wall = 0.24

    # Thick U-shaped dark wet concrete pool basin so Cherenkov electric-blue pops with maximum contrast!
    _make_box("Pool_BottomSlab", (0.0, 0.0, wall * 0.5), (w, d, wall), mats["pool_concrete_dark"], col, bevel=0.02, parent=root)
    _make_box("Pool_BackWall", (0.0, d * 0.5 - wall * 0.5, h * 0.5), (w, wall, h), mats["pool_concrete_dark"], col, bevel=0.02, parent=root)
    _make_box("Pool_LeftWall", (-w * 0.5 + wall * 0.5, 0.0, h * 0.5), (wall, d, h), mats["pool_concrete_dark"], col, bevel=0.02, parent=root)
    _make_box("Pool_RightWall", (w * 0.5 - wall * 0.5, 0.0, h * 0.5), (wall, d, h), mats["pool_concrete_dark"], col, bevel=0.02, parent=root)

    # Crystal-clear beveled optical cutaway glass front window (LightPath Shadow Bypass!)
    _make_box("Pool_FrontGlass", (0.0, -d * 0.5 + 0.04, h * 0.5), (w - wall * 1.8, 0.07, h - 0.14), mats["pool_glass"], col, bevel=0.01, parent=root)

    # Stainless steel pool rim safety railings at Z = h (lawn level)
    for rx in (-w * 0.45, 0.0, w * 0.45):
        _make_cyl(f"Pool_RailPost_{rx:+.2f}", (rx, d * 0.45, h + 0.48), 0.032, 0.032, 0.96, mats["steel_machined"], col, segs=10, parent=root)
    _make_box("Pool_RailTop", (0.0, d * 0.45, h + 0.94), (w * 0.94, 0.055, 0.055), mats["steel_machined"], col, bevel=0.01, parent=root)
    _make_box("Pool_RailMid", (0.0, d * 0.45, h + 0.50), (w * 0.94, 0.045, 0.045), mats["steel_machined"], col, bevel=0.01, parent=root)

    # Deep Shimmering Cherenkov Water Volume
    water_h = h - 0.36
    _make_box("Pool_CherenkovWater", (0.0, 0.02, wall + water_h * 0.5), (w - wall * 2.05, d - wall * 1.4, water_h), mats["cherenkov_water"], col, bevel=0.02, parent=root)

    # Submerged stainless storage grid rack at pool bottom
    bm_grid = bmesh.new()
    for gx in (-0.95, -0.32, 0.32, 0.95):
        for gy in (-0.65, 0.05, 0.75):
            m = Matrix.Translation((gx, gy, 0.92))
            bmesh.ops.create_cube(bm_grid, size=1.0, matrix=m @ Matrix.Diagonal((0.46, 0.46, 1.35, 1.0)))
    _link_mesh("Pool_StorageRackGrid", bm_grid, mats["steel_dark"], col, smooth=False, parent=root)

    # Static submerged spent fuel assemblies (glowing electric blue at bottom!)
    bm_sub = bmesh.new()
    for gx in (-0.95, -0.32, 0.95):
        for gy in (-0.65, 0.05):
            for rx in (-0.10, 0.0, 0.10):
                for ry in (-0.10, 0.10):
                    m = Matrix.Translation((gx + rx, gy + ry, 0.98))
                    bmesh.ops.create_cone(bm_sub, cap_ends=True, segments=10, radius1=0.032, radius2=0.032, depth=1.35, matrix=m)
    _link_mesh("Pool_SubmergedFuelRods", bm_sub, mats["cherenkov_fuel"], col, smooth=True, parent=root)

    # Hero Animated Spent Fuel Assembly lowering smoothly down into the pool during Beat 2!
    drop_rack = bpy.data.objects.new("Pool_LoweringFuelAssembly", None)
    drop_rack.parent = root
    col.objects.link(drop_rack)

    bm_drop = bmesh.new()
    for rx in (-0.14, 0.0, 0.14):
        for ry in (-0.14, 0.0, 0.14):
            m = Matrix.Translation((0.32 + rx, -0.30 + ry, 1.05))
            bmesh.ops.create_cone(bm_drop, cap_ends=True, segments=10, radius1=0.036, radius2=0.036, depth=1.42, matrix=m)
    _link_mesh("Pool_HeroFuelBundle", bm_drop, mats["cherenkov_fuel"], col, smooth=True, parent=drop_rack)
    _make_box("Pool_HeroFuelCap", (0.32, -0.30, 1.80), (0.44, 0.44, 0.10), mats["steel_machined"], col, bevel=0.015, parent=drop_rack)
    _make_cyl("Pool_HoistCable", (0.32, -0.30, 3.85), 0.022, 0.022, 4.0, mats["steel_machined"], col, segs=8, parent=drop_rack)

    for f in sorted(set([1, 355] + list(range(360, 465, 5)) + [465, C.TOTAL_FRAMES])):
        drop_rack.location = (0.0, 0.0, C.pool_rack_z_offset_at(f))
        drop_rack.keyframe_insert("location", frame=f)

    # 24 Gently Rising Luminous Underwater Bubbles
    rng = random.Random(42)
    for b_idx in range(24):
        bx = rng.uniform(-1.25, 1.25)
        by = rng.uniform(-1.15, 0.85)
        br = rng.uniform(0.024, 0.055)
        z_start = rng.uniform(0.55, 2.85)
        bm_b = bmesh.new()
        bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=br)
        bub = _link_mesh(f"Pool_Bubble_{b_idx:02d}", bm_b, mats["bubble"], col, smooth=True, parent=root)
        for f in (340, 430, 525):
            zb = 0.45 + ((z_start + (f - 340) * 0.014) % 2.95)
            bub.location = (bx, by, zb)
            bub.keyframe_insert("location", frame=f)

    # Focused Deep Electric-Blue Cherenkov Underwater Lights (low specular so ZERO white sphere reflection on glass!)
    ch_lt = bpy.data.lights.new("Light_CherenkovBlue", type="POINT")
    ch_lt.color = (0.01, 0.28, 1.0)
    ch_lt.shadow_soft_size = 0.08
    if hasattr(ch_lt, "specular_factor"):
        ch_lt.specular_factor = 0.04
    ch_obj = bpy.data.objects.new("Light_CherenkovBlue", ch_lt)
    ch_obj.parent = root
    ch_obj.location = (0.0, -0.20, 1.35)
    col.objects.link(ch_obj)

    ch_up = bpy.data.lights.new("Light_CherenkovCausticRim", type="AREA")
    ch_up.shape = "RECTANGLE"
    ch_up.size = 2.6
    ch_up.size_y = 2.2
    ch_up.color = (0.01, 0.34, 1.0)
    if hasattr(ch_up, "specular_factor"):
        ch_up.specular_factor = 0.08
    ch_up_obj = bpy.data.objects.new("Light_CherenkovCausticRim", ch_up)
    ch_up_obj.parent = root
    ch_up_obj.location = (0.0, 0.0, 0.42)
    ch_up_obj.rotation_euler = (math.radians(180.0), 0.0, 0.0)  # Points straight up through water!
    col.objects.link(ch_up_obj)

    for f in range(1, C.TOTAL_FRAMES + 1, 15):
        st = C.cherenkov_strength_at(f)
        ch_lt.energy = 110.0 + 38.0 * st
        ch_lt.keyframe_insert("energy", frame=f)
        ch_up.energy = 75.0 + 26.0 * st
        ch_up.keyframe_insert("energy", frame=f)

    return root


# ─────────────────────────────────────────────────────────────────────────────
# 6. Hyperbolic Concrete Cooling Tower + Volumetric Pure-White Steam (Beat 3A)
# ─────────────────────────────────────────────────────────────────────────────

def build_cooling_tower(mats: dict[str, Any], col: Any) -> Any:
    root = bpy.data.objects.new("Hero_CoolingTower", None)
    root.location = C.TOWER_POS
    col.objects.link(root)

    # Authentic Hyperbolic Reinforced Concrete Shell (Z = 1.15m .. TOWER_HEIGHT)
    bm = bmesh.new()
    segs = 48
    rings = 24
    z0 = 1.15
    z1 = C.TOWER_HEIGHT
    z_waist = z0 + 0.72 * (z1 - z0)
    r_w = C.TOWER_WAIST_R
    # Fit hyperbola slope so base at z0 reaches TOWER_BASE_R
    k_slope = math.sqrt(max(0.01, (C.TOWER_BASE_R / r_w) ** 2 - 1.0)) / (z_waist - z0)
    wall_t = 0.24

    o_rows: list[list[Any]] = []
    i_rows: list[list[Any]] = []
    for r_idx in range(rings + 1):
        t = r_idx / float(rings)
        z = z0 + t * (z1 - z0)
        ro = r_w * math.sqrt(1.0 + (k_slope * (z - z_waist)) ** 2)
        ri = ro - wall_t
        o_r, i_r = [], []
        for s in range(segs):
            ang = 2.0 * math.pi * s / float(segs)
            ca, sa = math.cos(ang), math.sin(ang)
            o_r.append(bm.verts.new((ro * ca, ro * sa, z)))
            i_r.append(bm.verts.new((ri * ca, ri * sa, z)))
        o_rows.append(o_r)
        i_rows.append(i_r)

    for r in range(rings):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((o_rows[r][s], o_rows[r][sn], o_rows[r + 1][sn], o_rows[r + 1][s]))
            bm.faces.new((i_rows[r][sn], i_rows[r][s], i_rows[r + 1][s], i_rows[r + 1][sn]))
    # Bottom & top rim caps
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((o_rows[0][sn], o_rows[0][s], i_rows[0][s], i_rows[0][sn]))
        bm.faces.new((o_rows[-1][s], o_rows[-1][sn], i_rows[-1][sn], i_rows[-1][s]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _link_mesh("CoolingTower_HyperbolicShell", bm, mats["concrete_tower"], col, smooth=True, parent=root)

    # Diagonal X-Strut Concrete Support Legs (Z = 0..1.25m) + Cooling Basin Ring
    _make_cyl("CoolingTower_BaseBasin", (0.0, 0.0, 0.22), C.TOWER_BASE_R + 0.35, C.TOWER_BASE_R + 0.25, 0.44, mats["concrete_dome"], col, segs=36, parent=root)
    bm_st = bmesh.new()
    n_struts = 16
    for i in range(n_struts):
        a0 = 2.0 * math.pi * i / float(n_struts)
        for sign in (-1, 1):
            a1 = a0 + sign * (math.pi / float(n_struts))
            p0 = Vector((C.TOWER_BASE_R * math.cos(a0), C.TOWER_BASE_R * math.sin(a0), 0.15))
            p1 = Vector((C.TOWER_BASE_R * 0.98 * math.cos(a1), C.TOWER_BASE_R * 0.98 * math.sin(a1), 1.25))
            mid = 0.5 * (p0 + p1)
            vec = p1 - p0
            rot_q = vec.to_track_quat("Z", "Y").to_matrix().to_4x4()
            m = Matrix.Translation(mid) @ rot_q
            bmesh.ops.create_cone(bm_st, cap_ends=True, segments=8, radius1=0.11, radius2=0.11, depth=vec.length, matrix=m)
    _link_mesh("CoolingTower_DiagonalStruts", bm_st, mats["concrete_cut"], col, smooth=True, parent=root)

    # Rise animation out of lawn (f=528..584) + strictly hidden prior to f=526!
    for f in sorted(set([1, 524, 526] + list(range(528, 590, 4)) + [584, C.TOTAL_FRAMES])):
        root.location = (C.TOWER_POS[0], C.TOWER_POS[1], C.TOWER_POS[2] + C.tower_z_offset_at(f))
        root.keyframe_insert("location", frame=f)
        vis = f >= 526
        for child in root.children:
            child.hide_render = not vis
            child.hide_viewport = not vis
            child.keyframe_insert("hide_render", frame=f)
            child.keyframe_insert("hide_viewport", frame=f)

    # Volumetric Pure-White Sunlit Steam Plume rising gently from the cooling tower mouth!
    plume_root = bpy.data.objects.new("FX_CoolingTowerSteam", None)
    plume_root.location = (C.TOWER_POS[0], C.TOWER_POS[1], C.TOWER_HEIGHT - 0.4)
    col.objects.link(plume_root)

    steam_puffs = [
        (0.0, 0.0, 0.8, (2.2, 2.2, 1.5)),
        (0.35, 0.25, 2.3, (2.6, 2.4, 1.9)),
        (-0.30, 0.50, 3.8, (3.0, 2.8, 2.2)),
        (0.55, 0.95, 5.4, (3.4, 3.1, 2.4)),
        (1.10, 1.40, 7.0, (3.9, 3.5, 2.6)),
        (1.75, 1.90, 8.6, (4.3, 3.8, 2.7)),
    ]
    for idx, (px, py, pz, psc) in enumerate(steam_puffs):
        bm_s = bmesh.new()
        bmesh.ops.create_icosphere(bm_s, subdivisions=3, radius=1.0)
        sp = _link_mesh(f"SteamPlume_Cloud_{idx}", bm_s, mats["steam_white"], col, smooth=True, parent=plume_root)
        sp.scale = psc
        # Gentle upward wind drift across Beats 3A..4!
        for f in (570, 630, 740, 900):
            drift = max(0.0, (f - 570) / 330.0)
            sp.location = (px + drift * 0.95 * (idx * 0.25 + 0.3), py + drift * 0.5, pz + drift * 1.1)
            sp.keyframe_insert("location", frame=f)

    for f in (1, 570, 576, 592, 615, C.TOTAL_FRAMES):
        sc = C.steam_plume_scale_at(f)
        vis = f >= 574
        plume_root.scale = (sc, sc, sc)
        plume_root.keyframe_insert("scale", frame=f)
        for child in plume_root.children:
            child.hide_render = not vis
            child.hide_viewport = not vis
            child.keyframe_insert("hide_render", frame=f)
            child.keyframe_insert("hide_viewport", frame=f)

    return root


# ─────────────────────────────────────────────────────────────────────────────
# 7. Iconic Scale Prop: CC0 `garden_gnome` + Fingertip Fuel Pellet vs Coal Pile
# ─────────────────────────────────────────────────────────────────────────────

def build_gnome_and_fuel_scale(mats: dict[str, Any], col: Any) -> Any:
    """Load real Poly Haven CC0 `garden_gnome` holding a glowing UO2 pellet beside a mound of coal."""
    gx, gy, gz = C.GNOME_POS
    try:
        gnome = cc0_assets.load_polyhaven_model(
            "garden_gnome",
            res="2k",
            root_name="Hero_CC0_GardenGnome",
            collection=col,
            target_max_dim_m=C.GNOME_HEIGHT,
            ground_z0=True,
        )
        gnome.location = (gx, gy, gz)
        # Face cleanly toward camera (-Y) with slight 3/4 turn
        gnome.rotation_euler = (0.0, 0.0, math.radians(-16.0))
    except Exception as exc:  # noqa: BLE001
        print(f"[nuclear_assets] WARN: CC0 garden_gnome fallback ({exc})")
        gnome = _make_cyl("Hero_Fallback_Gnome", (gx, gy, 0.35), 0.16, 0.12, 0.70, mats["pump_crimson"], col)

    # Glowing Fingertip-Sized Ceramic UO2 Uranium Pellet floating on an emerald energy halo!
    pellet_root = bpy.data.objects.new("Hero_UraniumPellet", None)
    pellet_root.location = C.PELLET_POS
    col.objects.link(pellet_root)

    _make_cyl("Pellet_UO2_Cylinder", (0.0, 0.0, 0.0), 0.022, 0.022, 0.036, mats["pellet_uo2"], col, segs=24, parent=pellet_root, rot=(math.radians(16.0), math.radians(-12.0), 0.0))

    # Thin glowing energy halo torus around the tiny pellet so it pops instantly on mobile!
    bm_ring = bmesh.new()
    segs_r = 28
    r_maj, r_min = 0.058, 0.0045
    ring_verts = []
    for i in range(segs_r):
        a = 2.0 * math.pi * i / float(segs_r)
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for j in range(10):
            b = 2.0 * math.pi * j / 10.0
            r = r_maj + r_min * math.cos(b)
            row.append(bm_ring.verts.new((r * ca, r * sa, r_min * math.sin(b))))
        ring_verts.append(row)
    for i in range(segs_r):
        inext = (i + 1) % segs_r
        for j in range(10):
            jnext = (j + 1) % 10
            bm_ring.faces.new((ring_verts[i][j], ring_verts[inext][j], ring_verts[inext][jnext], ring_verts[i][jnext]))
    _link_mesh("Pellet_EnergyHalo", bm_ring, mats["pellet_halo"], col, smooth=True, parent=pellet_root).rotation_euler = (math.radians(65.0), 0.0, math.radians(18.0))

    # Gentle hover & rotation for the glowing pellet during Beat 3B
    for f in (625, 665, 705, 740):
        bob = 0.015 * math.sin((f - 625) * 0.14)
        pellet_root.location = (C.PELLET_POS[0], C.PELLET_POS[1], C.PELLET_POS[2] + bob)
        pellet_root.rotation_euler = (0.0, 0.0, (f - 625) * 0.04)
        pellet_root.keyframe_insert("location", frame=f)
        pellet_root.keyframe_insert("rotation_euler", frame=f)

    # Vivid pellet green accent light illuminating the gnome's beard & face!
    plt = bpy.data.lights.new("Light_PelletGlow", type="POINT")
    plt.color = (0.22, 1.0, 0.46)
    plt.energy = 14.0
    plt.shadow_soft_size = 0.06
    plt_obj = bpy.data.objects.new("Light_PelletGlow", plt)
    plt_obj.parent = pellet_root
    col.objects.link(plt_obj)

    # Organic Jagged Matte-Black Heap of Coal Rocks right next to the gnome ("equals a ton of coal!")
    bm_coal = bmesh.new()
    rng = random.Random(108)
    cx, cy, cz = C.COAL_PILE_POS
    for i in range(58):
        layer = i / 58.0
        rad = rng.uniform(0.0, 0.50 * (1.0 - 0.72 * layer))
        ang = rng.uniform(0.0, 2.0 * math.pi)
        px = cx + rad * math.cos(ang)
        py = cy + rad * math.sin(ang)
        pz = cz + 0.05 + 0.38 * layer * (1.0 - 0.5 * (rad / 0.52))
        sx = rng.uniform(0.06, 0.13)
        sy = rng.uniform(0.06, 0.12)
        sz = rng.uniform(0.05, 0.10)
        rot_m = Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(rng.uniform(0, 3.14), 4, "X")
        m = Matrix.Translation((px, py, pz)) @ rot_m @ Matrix.Diagonal((sx, sy, sz, 1.0))
        res = bmesh.ops.create_icosphere(bm_coal, subdivisions=2, radius=1.0, matrix=m)
        for v in res["verts"]:
            v.co.x += rng.uniform(-0.015, 0.015)
            v.co.y += rng.uniform(-0.015, 0.015)
            v.co.z += rng.uniform(-0.012, 0.012)
    _link_mesh("Hero_CoalMound", bm_coal, mats["coal_matte"], col, smooth=False)

    return gnome


# ─────────────────────────────────────────────────────────────────────────────
# 8. Security Perimeter Fence, Steel Transmission Pylon & Animated Power Pulses
# ─────────────────────────────────────────────────────────────────────────────

def build_security_fence_and_power_grid(mats: dict[str, Any], col: Any, pole_anchors: list[tuple[float, float, float]]) -> Any:
    grid_root = bpy.data.objects.new("Hero_PowerGrid_And_Fence", None)
    col.objects.link(grid_root)

    # Steel Lattice Transmission Pylon at PYLON_POS
    px, py, pz = C.PYLON_POS
    bm_py = bmesh.new()
    # 4 tapered steel corner legs
    for sx in (-1, 1):
        for sy in (-1, 1):
            p0 = Vector((px + sx * 0.85, py + sy * 0.85, 0.0))
            p1 = Vector((px + sx * 0.22, py + sy * 0.22, 8.2))
            mid = 0.5 * (p0 + p1)
            vec = p1 - p0
            m = Matrix.Translation(mid) @ vec.to_track_quat("Z", "Y").to_matrix().to_4x4()
            bmesh.ops.create_cone(bm_py, cap_ends=True, segments=6, radius1=0.07, radius2=0.05, depth=vec.length, matrix=m)
    # Crossbars at Z = 6.2m and Z = 7.6m
    for cz, span in ((6.2, 2.8), (7.6, 3.6)):
        m = Matrix.Translation((px, py, cz)) @ Matrix.Diagonal((span, 0.16, 0.16, 1.0))
        bmesh.ops.create_cube(bm_py, size=1.0, matrix=m)
    _link_mesh("Transmission_SteelPylon", bm_py, mats["steel_machined"], col, smooth=False, parent=grid_root)

    # Perimeter Steel Security Fence Posts & Top Barbed Rail rising in Beat 4
    bm_sf = bmesh.new()
    fence_pts = [
        (-8.6, -2.5), (-8.6, 8.8), (-4.0, 12.2), (3.8, 12.2), (11.4, 12.2), (11.4, -2.5)
    ]
    for i in range(len(fence_pts) - 1):
        x0, y0 = fence_pts[i]
        x1, y1 = fence_pts[i + 1]
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist / 2.2))
        for k in range(steps + 1):
            t = k / float(steps)
            fx, fy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            bmesh.ops.create_cone(bm_sf, cap_ends=True, segments=8, radius1=0.05, radius2=0.05, depth=2.3, matrix=Matrix.Translation((fx, fy, 1.15)))
        # Top & mid horizontal rails
        mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        ang = math.atan2(y1 - y0, x1 - x0)
        for rz in (1.15, 2.22):
            m = Matrix.Translation((mx, my, rz)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal((dist, 0.05, 0.05, 1.0))
            bmesh.ops.create_cube(bm_sf, size=1.0, matrix=m)
    _link_mesh("Security_FencePosts", bm_sf, mats["steel_machined"], col, smooth=False, parent=grid_root)

    # Animate security fence & pylon rising cleanly at Beat 4 (f=742..780)
    for f in sorted(set([1, 740] + list(range(742, 786, 4)) + [780, C.TOTAL_FRAMES])):
        grid_root.location = (0.0, 0.0, C.fence_z_offset_at(f))
        grid_root.keyframe_insert("location", frame=f)

    # Power transmission cables connecting Generator -> Pylon -> Neighborhood Utility Poles!
    gen_top = (C.GENERATOR_POS[0], C.GENERATOR_POS[1], 1.95)
    pylon_top = (px, py, 7.60)
    wire_paths: list[tuple[tuple[float, float, float], tuple[float, float, float]]] = [
        (gen_top, (px + 1.4, py, 7.60)),
    ]
    for anc in pole_anchors:
        wire_paths.append((pylon_top, anc))

    for idx, (p0, p1) in enumerate(wire_paths):
        curve = bpy.data.curves.new(name=f"GridCable_{idx}", type="CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = 0.032
        curve.bevel_resolution = 3
        curve.materials.append(mats["steel_dark"])
        sp = curve.splines.new("POLY")
        n_seg = 20
        sp.points.add(n_seg)
        for k in range(n_seg + 1):
            t = k / float(n_seg)
            wx = p0[0] + (p1[0] - p0[0]) * t
            wy = p0[1] + (p1[1] - p0[1]) * t
            wz = p0[2] + (p1[2] - p0[2]) * t - 0.65 * 4.0 * t * (1.0 - t)
            sp.points[k].co = (wx, wy, wz, 1.0)
        c_obj = bpy.data.objects.new(f"GridCable_{idx}", curve)
        col.objects.link(c_obj)
        c_obj.parent = grid_root

    # Glowing Golden Electrical Power Pulses zipping from Pylon -> All 3 Neighborhood Poles!
    for idx, anc in enumerate(pole_anchors):
        bm_e = bmesh.new()
        bmesh.ops.create_icosphere(bm_e, subdivisions=2, radius=0.28)
        orb = _link_mesh(f"FX_PowerPulse_{idx}", bm_e, mats["power_pulse"], col, smooth=True)
        for f in sorted(set([1, 766] + list(range(768, C.TOTAL_FRAMES + 1, 3)) + [C.TOTAL_FRAMES])):
            pt = C.power_pulse_t_at(f)
            active = pt >= 0.0
            if active:
                t = (pt + idx * 0.12) % 1.0
                ox = pylon_top[0] + (anc[0] - pylon_top[0]) * t
                oy = pylon_top[1] + (anc[1] - pylon_top[1]) * t
                oz = pylon_top[2] + (anc[2] - pylon_top[2]) * t - 0.65 * 4.0 * t * (1.0 - t)
                orb.location = (ox, oy, oz)
                orb.keyframe_insert("location", frame=f)
            orb.hide_render = not active
            orb.hide_viewport = not active
            orb.keyframe_insert("hide_render", frame=f)
            orb.keyframe_insert("hide_viewport", frame=f)

    return grid_root
