"""
backyard_env.py — Bright Sunny Suburban Backyard & Recessed Subterranean Cutaway Pit
for "How a Hole in Your Yard Becomes a Nuclear Power Plant" (Blender 5.3.0 Cycles).

Builds:
  1. Mode C Sunny Outdoor Lighting: Real Poly Haven 32-bit `.exr` HDRI (`autumn_field_puresky`)
     + crisp `0.8°` golden-afternoon sun + gentle cool-sky subterranean pit bounce fill.
  2. Mowed Striped Backyard Lawn with a clean architectural cross-section cutout over the
     excavated pit (`X in [-8.2, +3.2], Y in [-2.6, +2.6], Z = -3.8m`) and beveled soil cliff walls.
  3. 3 Suburban Background Houses (`roof_09` terracotta roofs, clapboard siding, chimneys, porches,
     animated windows lighting warm gold at `EV["town_power_on"]`).
  4. Wooden Backyard Fence, Wooden Utility Poles, Catenary Power Lines & Real CC0 3D Props
     (`tree_small_02` backyard trees + `Barrel_01` industrial drum).
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets  # type: ignore[import-not-found]
import nuclear_contract as C


def _link_mesh(name: str, bm: Any, mat: Any, col: Any, smooth: bool = False) -> Any:
    """Blender 5.3 safe helper: append material BEFORE bm.to_mesh(mesh)!"""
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
    return obj


def _make_box(
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat: Any,
    col: Any,
    bevel: float = 0.0,
    rot_z: float = 0.0,
) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    obj = _link_mesh(name, bm, mat, col, smooth=False)
    obj.location = center
    obj.rotation_euler = (0.0, 0.0, rot_z)
    return obj


def setup_daylight_world_and_lights(col: Any) -> None:
    """Apply real 32-bit Poly Haven daylight `.exr` HDRI + directional sun + cutaway bounce lights."""
    try:
        cc0_assets.apply_hdri_world(
            asset_id="autumn_field_puresky",
            res="2k",
            strength=1.18,
            rot_z_deg=28.0,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"[backyard_env] WARN: HDRI fetch fallback ({exc}), building Nishita sky.")
        world = bpy.context.scene.world or bpy.data.worlds.new("BackyardSky")
        bpy.context.scene.world = world
        world.use_nodes = True
        nt = world.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputWorld")
        bg = nt.nodes.new("ShaderNodeBackground")
        sky = nt.nodes.new("ShaderNodeTexSky")
        sky.sky_type = "NISHITA"
        sky.sun_elevation = math.radians(38.0)
        sky.sun_rotation = math.radians(42.0)
        bg.inputs["Strength"].default_value = 1.0
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Primary crisp sunlight (0.8 deg angular diameter -> sharp lawn & cutaway trench shadows!)
    sun_data = bpy.data.lights.new("Key_SuburbanSun", type="SUN")
    sun_data.energy = 4.2
    sun_data.color = (1.0, 0.95, 0.86)
    sun_data.angle = math.radians(0.85)
    sun_obj = bpy.data.objects.new("Key_SuburbanSun", sun_data)
    sun_obj.rotation_euler = (math.radians(46.0), math.radians(-18.0), math.radians(34.0))
    col.objects.link(sun_obj)

    # Gentle front-fill softbox illuminating the recessed cutaway pit interior cleanly (zero crushed blacks!)
    pit_fill = bpy.data.lights.new("Fill_CutawayPit", type="AREA")
    pit_fill.shape = "RECTANGLE"
    pit_fill.size = 11.0
    pit_fill.size_y = 4.2
    pit_fill.energy = 680.0
    pit_fill.color = (0.86, 0.93, 1.0)
    pit_obj = bpy.data.objects.new("Fill_CutawayPit", pit_fill)
    pit_obj.location = (-2.2, -9.5, -1.2)
    pit_obj.rotation_euler = (math.radians(82.0), 0.0, 0.0)
    col.objects.link(pit_obj)

    # Warm bounce rim for the Garden Gnome macro shot (Beat 3B)
    gnome_fill = bpy.data.lights.new("Rim_GnomeLawn", type="AREA")
    gnome_fill.shape = "DISK"
    gnome_fill.size = 1.8
    gnome_fill.energy = 85.0
    gnome_fill.color = (1.0, 0.94, 0.84)
    gf_obj = bpy.data.objects.new("Rim_GnomeLawn", gnome_fill)
    gf_obj.location = (-4.5, 3.2, 1.45)
    direction = Vector(C.GNOME_POS) + Vector((0.0, 0.0, 0.35)) - gf_obj.location
    gf_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(gf_obj)


def build_lawn_and_cutaway_pit(mats: dict[str, Any], col: Any) -> None:
    """
    Build the mowed suburban lawn (`Z = 0.0`) with an exact rectangular cutaway pit
    (`X in [PIT_X_MIN, PIT_X_MAX], Y in [PIT_Y_FRONT, PIT_Y_BACK], Z in [PIT_Z_FLOOR, 0.0]`),
    solid subterranean dirt cross-section blocks on left/right/back, and a crisp turf overhang lip.
    """
    x0, x1 = C.PIT_X_MIN, C.PIT_X_MAX
    yf, yb = C.PIT_Y_FRONT, C.PIT_Y_BACK
    zf = C.PIT_Z_FLOOR

    # 1. Lawn slabs surrounding the pit (Left, Right, Back — open front cross-section at Y = yf!)
    turf_h = 0.16
    turf_z = -0.08
    # Back lawn stretching far behind pit to suburban street/horizon (wide so zero edge ever visible!)
    _make_box("Lawn_Back", (0.0, 0.5 * (yb + 68.0), turf_z), (180.0, 68.0 - yb, turf_h), mats["lawn"], col, bevel=0.03)
    # Left lawn flank alongside pit
    _make_box("Lawn_Left", (0.5 * (-90.0 + x0), 0.5 * (yf + yb), turf_z), (x0 + 90.0, yb - yf, turf_h), mats["lawn"], col, bevel=0.03)
    # Right lawn flank alongside pit (holds Turbine Pad, Diesel Gen, Cooling Tower!)
    _make_box("Lawn_Right", (0.5 * (x1 + 90.0), 0.5 * (yf + yb), turf_z), (90.0 - x1, yb - yf, turf_h), mats["lawn"], col, bevel=0.03)

    # 2. Deep subterranean excavated earth cross-section strata blocks (all the way down to Z = -32m!)
    soil_top = -0.15
    soil_bot = -32.0
    soil_h = soil_top - soil_bot
    soil_cz = 0.5 * (soil_top + soil_bot)

    # Left cross-section earth mass
    _make_box("Dirt_LeftCliff", (0.5 * (-90.0 + x0), 0.5 * (yf + yb), soil_cz), (x0 + 90.0, yb - yf, soil_h), mats["dirt"], col, bevel=0.05)
    # Right cross-section earth mass
    _make_box("Dirt_RightCliff", (0.5 * (x1 + 90.0), 0.5 * (yf + yb), soil_cz), (90.0 - x1, yb - yf, soil_h), mats["dirt"], col, bevel=0.05)
    # Back pit dirt wall
    _make_box("Dirt_BackWall", (0.5 * (x0 + x1), yb + 1.2, soil_cz), (x1 - x0 + 0.6, 2.4, soil_h), mats["dirt"], col, bevel=0.04)
    # Deep pit sub-floor earth extending down to Z = -32m (eliminates any sky void below the pit!)
    sub_h = (zf - 0.15) - soil_bot
    sub_cz = 0.5 * ((zf - 0.15) + soil_bot)
    _make_box("Dirt_SubFloor", (0.5 * (x0 + x1), 0.5 * (yf + yb), sub_cz), (x1 - x0 + 0.6, yb - yf + 0.6, sub_h), mats["dirt"], col)
    _make_box("Pit_ConcreteSlab", (0.5 * (x0 + x1), 0.5 * (yf + yb), zf - 0.14), (x1 - x0, yb - yf, 0.28), mats["concrete_dome"], col, bevel=0.02)

    # Beveled concrete foundation apron on right lawn for Turbine + Generator + Diesel Backup
    _make_box("Turbine_ConcretePad", (6.85, 0.10, 0.06), (6.6, 4.4, 0.14), mats["concrete_tower"], col, bevel=0.03)
    # Concrete divider pier between Spent Fuel Pool (left) and Containment Dome (center)
    _make_box("Pit_DividerWall", (-3.85, -0.05, 0.5 * (zf + 0.0)), (0.55, 4.8, abs(zf)), mats["concrete_dome"], col, bevel=0.03)


def _build_suburban_house(
    name: str,
    pos: tuple[float, float, float],
    yaw: float,
    scale: float,
    siding_mat: Any,
    mats: dict[str, Any],
    col: Any,
) -> Any:
    """Build a detailed two-story suburban house with pitched terracotta roof, trim, porch & animated windows."""
    root = bpy.data.objects.new(name, None)
    root.location = pos
    root.rotation_euler = (0.0, 0.0, yaw)
    root.scale = (scale, scale, scale)
    col.objects.link(root)

    def _add(obj: Any) -> Any:
        obj.parent = root
        return obj

    w, d, h = 8.4, 6.2, 5.2
    # Main body
    _add(_make_box(f"{name}_Body", (0.0, 0.0, h * 0.5), (w, d, h), siding_mat, col, bevel=0.04))
    # Garage wing on right
    _add(_make_box(f"{name}_Garage", (w * 0.5 + 1.9, 0.4, 1.8), (3.9, 5.0, 3.6), siding_mat, col, bevel=0.04))
    _add(_make_box(f"{name}_GarageDoor", (w * 0.5 + 1.9, -2.12, 1.25), (2.7, 0.10, 2.35), mats["house_trim"], col, bevel=0.02))

    # Pitched roof prism
    bm = bmesh.new()
    ov = 0.45
    rh = 2.65
    v0 = bm.verts.new((-w * 0.5 - ov, -d * 0.5 - ov, h))
    v1 = bm.verts.new((w * 0.5 + ov, -d * 0.5 - ov, h))
    v2 = bm.verts.new((w * 0.5 + ov, d * 0.5 + ov, h))
    v3 = bm.verts.new((-w * 0.5 - ov, d * 0.5 + ov, h))
    r0 = bm.verts.new((-w * 0.5 - ov, 0.0, h + rh))
    r1 = bm.verts.new((w * 0.5 + ov, 0.0, h + rh))
    bm.faces.new((v0, v1, r1, r0))
    bm.faces.new((v2, v3, r0, r1))
    bm.faces.new((v3, v0, r0))
    bm.faces.new((v1, v2, r1))
    bm.faces.new((v0, v3, v2, v1))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.05, segments=2, affect="EDGES", clamp_overlap=True)
    _add(_link_mesh(f"{name}_Roof", bm, mats["house_roof"], col))

    # Garage roof
    bm_g = bmesh.new()
    gx0, gx1 = w * 0.5 - 0.1, w * 0.5 + 4.25
    gy0, gy1 = -2.4, 3.2
    gh, grh = 3.55, 1.35
    gv0 = bm_g.verts.new((gx0, gy0, gh))
    gv1 = bm_g.verts.new((gx1, gy0, gh))
    gv2 = bm_g.verts.new((gx1, gy1, gh))
    gv3 = bm_g.verts.new((gx0, gy1, gh))
    gr0 = bm_g.verts.new((gx0, 0.4, gh + grh))
    gr1 = bm_g.verts.new((gx1, 0.4, gh + grh))
    bm_g.faces.new((gv0, gv1, gr1, gr0))
    bm_g.faces.new((gv2, gv3, gr0, gr1))
    bm_g.faces.new((gv1, gv2, gr1))
    bm_g.faces.new((gv0, gv3, gv2, gv1))
    _add(_link_mesh(f"{name}_GarageRoof", bm_g, mats["house_roof"], col))

    # Chimney
    _add(_make_box(f"{name}_Chimney", (-2.6, 1.2, h + 1.8), (0.85, 0.85, 2.4), mats["concrete_dome"], col, bevel=0.03))

    # Front door + porch awning
    _add(_make_box(f"{name}_Door", (0.0, -d * 0.5 - 0.04, 1.15), (1.15, 0.12, 2.25), mats["wood_fence"], col, bevel=0.02))
    _add(_make_box(f"{name}_PorchTrim", (0.0, -d * 0.5 - 0.45, 2.45), (2.2, 0.95, 0.16), mats["house_trim"], col, bevel=0.02))

    # 2 rows of framed windows with animated golden town-power material!
    win_xs = (-2.8, -1.45, 1.45, 2.8)
    win_zs = (1.55, 3.75)
    for r_i, wz in enumerate(win_zs):
        for c_i, wx in enumerate(win_xs):
            if r_i == 0 and abs(wx) < 1.0:
                continue
            _add(_make_box(f"{name}_WFrame_{r_i}_{c_i}", (wx, -d * 0.5 - 0.03, wz), (0.98, 0.10, 1.24), mats["house_trim"], col, bevel=0.015))
            _add(_make_box(f"{name}_WPane_{r_i}_{c_i}", (wx, -d * 0.5 - 0.07, wz), (0.82, 0.05, 1.08), mats["town_window"], col))

    return root


def _make_catenary_wire(
    name: str,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    sag: float,
    radius: float,
    mat: Any,
    col: Any,
    steps: int = 20,
) -> Any:
    curve = bpy.data.curves.new(name=name, type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 3
    curve.materials.append(mat)
    sp = curve.splines.new("POLY")
    sp.points.add(steps)
    for i in range(steps + 1):
        t = i / float(steps)
        x = p0[0] + (p1[0] - p0[0]) * t
        y = p0[1] + (p1[1] - p0[1]) * t
        z = p0[2] + (p1[2] - p0[2]) * t - sag * 4.0 * t * (1.0 - t)
        sp.points[i].co = (x, y, z, 1.0)
    obj = bpy.data.objects.new(name, curve)
    col.objects.link(obj)
    return obj


def build_backyard_context(mats: dict[str, Any], col: Any) -> dict[str, Any]:
    """Build suburban houses, wooden yard fence, utility poles, catenary wires & CC0 trees/barrels."""
    # 1. Three suburban houses in background
    for idx, hs in enumerate(C.HOUSE_SPECS):
        siding = mats["house_siding_cream"] if idx % 2 == 0 else mats["house_siding_slate"]
        _build_suburban_house(
            hs["name"], hs["pos"], hs["yaw"], hs["scale"], siding, mats, col
        )

    # 2. Wooden backyard privacy fence along Y = +16.2
    fence_y = 16.2
    _make_box("Fence_BackRailTop", (0.0, fence_y, 1.48), (44.0, 0.10, 0.12), mats["wood_fence"], col, bevel=0.01)
    _make_box("Fence_BackRailBot", (0.0, fence_y, 0.42), (44.0, 0.10, 0.12), mats["wood_fence"], col, bevel=0.01)
    # Single merged mesh for crisp fence planks (fast Cycles BVH!)
    bm_f = bmesh.new()
    for i in range(-55, 56):
        px = i * 0.40
        m = Matrix.Translation((px, fence_y - 0.06, 0.92)) @ Matrix.Diagonal((0.35, 0.04, 1.84, 1.0))
        bmesh.ops.create_cube(bm_f, size=1.0, matrix=m)
    _link_mesh("Fence_Planks_Merged", bm_f, mats["wood_fence"], col)

    # 3. Classic neighborhood wooden utility poles & overhead catenary wires
    pole_coords = [(-11.0, 15.2), (1.8, 15.2), (14.5, 15.2)]
    wire_anchors: list[tuple[float, float, float]] = []
    for idx, (px, py) in enumerate(pole_coords):
        bm_p = bmesh.new()
        bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=14, radius1=0.17, radius2=0.12, depth=7.8)
        pole = _link_mesh(f"UtilityPole_{idx}", bm_p, mats["wood_fence"], col, smooth=True)
        pole.location = (px, py, 3.9)
        _make_box(f"UtilityCrossbar_{idx}", (px, py, 7.25), (2.2, 0.14, 0.16), mats["wood_fence"], col, bevel=0.015)
        wire_anchors.append((px, py, 7.35))

    # Catenary wires connecting neighborhood utility poles
    for i in range(len(wire_anchors) - 1):
        p0, p1 = wire_anchors[i], wire_anchors[i + 1]
        for dx in (-0.85, 0.85):
            _make_catenary_wire(
                f"NeighborWire_{i}_{dx:+.1f}",
                (p0[0] + dx, p0[1], p0[2]),
                (p1[0] + dx, p1[1], p1[2]),
                sag=0.55,
                radius=0.024,
                mat=mats["steel_dark"],
                col=col,
            )

    # 4. Real CC0 3D Backyard Trees (`tree_small_02`) & Industrial Drum (`Barrel_01`)
    tree_placements = [
        ("CC0_Tree_Left", (-16.2, 14.5, 0.0), 6.4, 0.4),
        ("CC0_Tree_MidLeft", (-7.6, 17.8, 0.0), 5.6, 1.8),
        ("CC0_Tree_MidRight", (6.5, 18.2, 0.0), 6.2, -0.9),
        ("CC0_Tree_FarRight", (17.5, 14.8, 0.0), 6.8, 2.3),
    ]
    for tname, tpos, tmax, tyaw in tree_placements:
        try:
            t_root = cc0_assets.load_polyhaven_model(
                "tree_small_02",
                res="1k",
                root_name=tname,
                collection=col,
                target_max_dim_m=tmax,
                ground_z0=True,
            )
            t_root.location = tpos
            t_root.rotation_euler = (0.0, 0.0, tyaw)
        except Exception as exc:  # noqa: BLE001
            print(f"[backyard_env] WARN: CC0 tree {tname} fallback ({exc})")
            # Sculpted organic fallback tree
            bm_tr = bmesh.new()
            bmesh.ops.create_cone(bm_tr, cap_ends=True, segments=10, radius1=0.28, radius2=0.14, depth=2.6)
            tr = _link_mesh(f"{tname}_Trunk", bm_tr, mats["wood_fence"], col, smooth=True)
            tr.location = (tpos[0], tpos[1], 1.3)
            bm_cn = bmesh.new()
            bmesh.ops.create_icosphere(bm_cn, subdivisions=3, radius=1.9)
            cn = _link_mesh(f"{tname}_Canopy", bm_cn, mats["lawn"], col, smooth=True)
            cn.location = (tpos[0], tpos[1], 3.6)

    # Industrial drum next to the backup diesel generator
    try:
        drum = cc0_assets.load_polyhaven_model(
            "Barrel_01",
            res="1k",
            root_name="CC0_Diesel_Barrel",
            collection=col,
            target_max_dim_m=0.92,
            ground_z0=True,
        )
        drum.location = (C.DIESEL_GEN_POS[0] + 1.55, C.DIESEL_GEN_POS[1] - 0.15, 0.12)
        drum.rotation_euler = (0.0, 0.0, 0.65)
    except Exception as exc:  # noqa: BLE001
        print(f"[backyard_env] WARN: CC0 Barrel_01 skipped ({exc})")

    return {"pole_anchors": wire_anchors}
