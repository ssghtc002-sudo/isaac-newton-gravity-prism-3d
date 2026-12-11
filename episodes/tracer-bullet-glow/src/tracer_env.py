"""tracer_env.py — Mode D Nocturnal Range 4K HDRI, Pinpoint Shader Stars, Sculpted Burlap Sandbags & Range Towers (<= 330 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import tracer_contract as C


def _srgb_to_linear(c: int) -> float:
    s = max(0.0, min(1.0, float(c) / 255.0))
    return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4


def _mix_rgba(nt: Any, blend: str, fac: Any, col_a: Any, col_b: Any) -> Any:
    """Blender 5.3 ShaderNodeMix RGBA helper (strictly uses inputs[0],[6],[7] -> outputs[2])."""
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type, node.blend_type = "RGBA", blend
    for idx, val in ((0, fac), (6, col_a), (7, col_b)):
        if isinstance(val, (int, float, tuple)):
            node.inputs[idx].default_value = float(val) if idx == 0 else val
        else:
            nt.links.new(val, node.inputs[idx])
    return node.outputs[2]


def _math(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = True) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None:
            nt.links.new(s, m.inputs[idx])
        elif v is not None:
            m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]

def _map_range(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "SMOOTHSTEP") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, mr.inputs["Value"])
    return mr.outputs["Result"]

def _build_nocturnal_world() -> Any:
    """4K `courtyard_night` .exr IBL + midnight sky with subtle moonlit horizon mist & ultra-fine 1-2px pinpoint shader stars."""
    world = bpy.data.worlds.new("Tracer_NocturnalRangeWorld")
    bpy.context.scene.world = world
    if getattr(world, "node_tree", None) is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out, lp, mix_sh = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    exr_img = None
    for res in ("4k", "2k"):
        try:
            exr_img = bpy.data.images.load(str(cc0.fetch_polyhaven_hdri(C.ASSET_IDS.get("hdri_sky", "courtyard_night"), res=res, fmt="exr")), check_existing=True)
            break
        except Exception:  # noqa: BLE001
            exr_img = None

    bg_ibl = nt.nodes.new("ShaderNodeBackground")
    bg_ibl.inputs["Strength"].default_value = 0.68
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if exr_img is not None:
        mp_i, env_i = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexEnvironment")
        mp_i.inputs["Rotation"].default_value, env_i.image = (0.0, 0.0, math.radians(-125.0)), exr_img
        nt.links.new(tc.outputs["Generated"], mp_i.inputs["Vector"]); nt.links.new(mp_i.outputs["Vector"], env_i.inputs["Vector"])
        nt.links.new(_mix_rgba(nt, "MULTIPLY", 1.0, env_i.outputs["Color"], (0.68, 0.82, 1.0, 1.0)), bg_ibl.inputs["Color"])
    else:
        bg_ibl.inputs["Color"].default_value = (0.036, 0.052, 0.088, 1.0)

    cam_str = 0.30
    sky_lin = tuple(_srgb_to_linear(ch) / cam_str for ch in C.SKY_SRGB)
    zenith = (sky_lin[0] * 1.15, sky_lin[1] * 1.25, sky_lin[2] * 1.48, 1.0)
    horizon = (sky_lin[0] * 5.20, sky_lin[1] * 6.40, sky_lin[2] * 8.20, 1.0)
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = cam_str
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    cam_col = _mix_rgba(nt, "MIX", _map_range(nt, sep.outputs["Z"], -0.02, 0.24, 0.0, 1.0), horizon, zenith)
    mist_band = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["Z"], -0.02, 0.03, 0.0, 1.0), _map_range(nt, sep.outputs["Z"], 0.03, 0.14, 1.0, 0.0))
    cam_col = _mix_rgba(nt, "ADD", mist_band, cam_col, (0.012, 0.022, 0.044, 1.0))
    if exr_img is not None:
        mp_c, env_c = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexEnvironment")
        mp_c.inputs["Rotation"].default_value, env_c.image = (math.radians(-26.0), 0.0, math.radians(-148.0)), exr_img
        nt.links.new(tc.outputs["Generated"], mp_c.inputs["Vector"]); nt.links.new(mp_c.outputs["Vector"], env_c.inputs["Vector"])
        cam_col = _mix_rgba(nt, "MIX", 0.10, cam_col, _mix_rgba(nt, "MULTIPLY", 1.0, env_c.outputs["Color"], (0.010, 0.018, 0.042, 1.0)))

    # Ultra-fine 1-2px distant pinpoint shader micro-stars (strictly above horizon Z > 0.07, ZERO huge floating spheres!)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "F1", 195.0
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    pinpoint = _math(nt, "POWER", _map_range(nt, vor.outputs["Distance"], 0.0, 0.052, 1.0, 0.0, "LINEAR"), v1=2.4)
    sparse = nt.nodes.new("ShaderNodeTexNoise")
    sparse.inputs["Scale"].default_value, sparse.inputs["Detail"].default_value = 38.0, 3.0
    nt.links.new(tc.outputs["Generated"], sparse.inputs["Vector"])
    star_vis = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", pinpoint, _map_range(nt, sparse.outputs["Fac"], 0.58, 0.80, 0.0, 1.0)), _map_range(nt, sep.outputs["Z"], 0.07, 0.22, 0.0, 1.0))
    star_col = _mix_rgba(nt, "MULTIPLY", 1.0, _mix_rgba(nt, "MIX", vor.outputs["Color"], (0.68, 0.82, 1.0, 1.0), (1.0, 0.92, 0.78, 1.0)), (7.20, 7.20, 7.20, 1.0))
    nt.links.new(_mix_rgba(nt, "ADD", star_vis, cam_col, star_col), bg_cam.inputs["Color"])
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1]); nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world

def _simple_mat(name: str, rgba: tuple[float, float, float, float], rough: float, met: float = 0.0, emit: float = 0.0) -> Any:
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, met
    if emit > 0.0:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = rgba, emit
    return m

def _pbr_mat(name: str, asset_id: str, scale: float, norm_str: float, rough_mult: float, tint: tuple[float, float, float, float], fb_rgba: tuple[float, float, float, float], fb_r: float, coord_obj: Any) -> Any:
    try:
        maps = cc0.fetch_polyhaven_pbr(asset_id, res="2k")
        return cc0.build_pbr_material(name, maps, scale=scale, box_projection=True, box_blend=0.25, normal_strength=norm_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj)
    except Exception:  # noqa: BLE001
        return _simple_mat(name, fb_rgba, fb_r)

def _build_range_materials(coord_obj: Any, mats: dict[str, Any]) -> dict[str, Any]:
    burlap = mats.get("burlap_sandbag")
    if burlap is None:
        import tracer_materials as TM
        burlap = TM.build_burlap_sandbag_mat(coord_obj)
    return {
        "timber": _pbr_mat("Mat_BG_BenchTimber", "wood_plank_wall", 1.35, 1.05, 0.96, (0.040, 0.044, 0.056, 1.0), (0.012, 0.014, 0.018, 1.0), 0.84, coord_obj),
        "ridge": _pbr_mat("Mat_BG_MountainRidge", C.ASSET_IDS.get("pbr_ground", "aerial_rocks_04"), 0.14, 0.90, 1.00, (0.022, 0.030, 0.052, 1.0), (0.008, 0.011, 0.018, 1.0), 0.95, coord_obj),
        "steel": _simple_mat("Mat_BG_RangeSteel", (0.016, 0.020, 0.028, 1.0), 0.44, met=0.88),
        "beacon_warm": _simple_mat("Mat_BG_TungstenBeacon", (1.0, 0.48, 0.10, 1.0), 0.12, emit=9.0),
        "beacon_red": _simple_mat("Mat_BG_TowerRedBeacon", (1.0, 0.08, 0.03, 1.0), 0.12, emit=6.5),
        "burlap": burlap,
    }

def _link_mesh(col: Any, name: str, bm: Any, mat: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True, cast_shadow: bool = False) -> Any:
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler, obj.visible_shadow = Vector(loc), tuple(math.radians(a) for a in rot_deg), bool(cast_shadow)
    col.objects.link(obj)
    return obj

def _build_sandbag_bm(sx: float, sy: float, sz: float, seed: int) -> Any:
    """Sculpt organically slumped rectangular/gusseted military burlap sandbag with pinched stitched end ears & gravity creases."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=14, use_grid_fill=True)
    ph1, ph2, ph3 = seed * 1.37, seed * 2.71, seed * 0.91
    for v in bm.verts:
        ux, uy, uz = v.co.x, v.co.y, v.co.z
        ax, ay = abs(ux), abs(uy)
        body_round = 1.0 - 0.16 * max(0.0, math.hypot(ux * 0.92, uy * 0.92) - 0.72) ** 2
        end_pinch = max(0.0, (ax - 0.66) / 0.34)
        ear_flare = 1.0 + 0.16 * (end_pinch ** 1.6) * (ay ** 1.4) - 0.12 * (end_pinch ** 1.2) * (1.0 - ay * ay)
        z_pinch = 1.0 - 0.80 * (end_pinch ** 1.65)
        seam_lip = 0.085 * math.exp(-((ax - 0.92) / 0.045) ** 2) * (1.0 if uz >= 0 else -0.4)
        lower_bulge = 1.0 + 0.16 * (1.0 - ux * ux) * max(0.0, 0.35 - uz)
        top_saddle = -0.15 * (1.0 - ux * ux) * (1.0 - uy * uy) * max(0.0, uz)
        z_flat = max(-0.88, uz) if uz < -0.55 else uz
        corner_creases = 0.055 * math.sin(13.0 * uy + 5.0 * ux + ph1) * (end_pinch ** 0.7) + 0.032 * math.cos(10.0 * ux - 8.0 * uy + ph2) * (1.0 - 0.4 * end_pinch)
        lump = 0.036 * math.sin(3.4 * ux + ph1) * math.cos(3.1 * uy + ph2) + 0.024 * math.sin(8.5 * ux + 6.2 * uy + ph3) + 0.015 * math.cos(15.0 * ux - 12.0 * uy + ph1)
        gusset = 0.042 * math.exp(-((abs(uz) - 0.04) / 0.10) ** 2) * (ay ** 3.0)
        z_raw = (z_flat * z_pinch + top_saddle + seam_lip + corner_creases + lump) * sz
        v.co = Vector((ux * sx * (1.0 + 0.035 * lump), uy * sy * body_round * ear_flare * lower_bulge + gusset * (1.0 if uy >= 0 else -1.0) * sy, max(-sz * 0.90, z_raw - 0.05 * sz * (end_pinch ** 1.5))))
    return bm


def _build_firing_bench_and_sandbags(col: Any, bg_mats: dict[str, Any]) -> None:
    """Weathered dark timber + bolted steel shooting-bench parapet with 2-tier stacked sculpted burlap sandbags."""
    rng = random.Random(5017)

    def _bevel_box(name: str, dims: tuple[float, float, float], bev: float, mat: Any, loc: tuple[float, float, float], rot: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=2, affect="EDGES")
        _link_mesh(col, name, bm, mat, loc, rot, smooth=False, cast_shadow=True)

    # Heavy weathered timber parapet planks spanning X = -1.35..+1.85m, Y = +0.58..+2.10m, top at Z = -0.352m
    for idx, py in enumerate((0.72, 1.04, 1.36, 1.68, 2.00), start=1):
        _bevel_box(
            f"BG_Bench_Plank_{idx:02d}", (3.25, 0.295, 0.046), 0.004, bg_mats["timber"],
            (0.25 + rng.uniform(-0.015, 0.015), py, -0.375 + rng.uniform(-0.002, 0.002)),
            (rng.uniform(-0.25, 0.25), rng.uniform(-0.2, 0.2), rng.uniform(-0.25, 0.25)),
        )
    # Continuous dark steel parapet lip angle-beam & lag-bolted heavy brackets along front bench edge
    _bevel_box("BG_Bench_SteelRail", (3.26, 0.022, 0.052), 0.002, bg_mats["steel"], (0.25, 0.562, -0.376))
    for idx, bx in enumerate((-0.95, -0.20, 0.55, 1.30), start=1):
        _bevel_box(f"BG_Bench_Bracket_{idx:02d}", (0.068, 0.032, 0.056), 0.0025, bg_mats["steel"], (bx, 0.565, -0.376))

    # 2-tier naturally stacked military burlap sandbags (all crests Z <= -0.195m, zero hero/camera clipping!)
    # Format: (x, y, z_center, yaw_deg, pitch_deg, roll_deg, half_L, half_W, half_H)
    bag_specs = (
        # Tier 1: resting squarely on timber deck (z_base ~ -0.352m)
        (-0.98, 0.88, -0.304,   5.5,  0.8, -1.2, 0.215, 0.125, 0.054),
        (-0.54, 0.85, -0.303,  -4.2, -0.6,  1.5, 0.220, 0.128, 0.055),
        (-0.09, 0.87, -0.304,   3.4,  0.5, -0.8, 0.225, 0.126, 0.054),
        ( 0.36, 0.86, -0.303,  -5.8, -0.7,  1.1, 0.218, 0.128, 0.055),
        ( 0.81, 0.89, -0.304,   4.6,  0.6, -1.4, 0.222, 0.124, 0.054),
        ( 1.26, 0.87, -0.303,  -3.9, -0.5,  0.9, 0.216, 0.126, 0.055),
        ( 1.66, 0.90, -0.304,   7.2,  0.4, -1.1, 0.210, 0.122, 0.054),
        # Back-row Tier 1
        (-0.74, 1.26, -0.302,  -6.5,  0.6,  1.2, 0.224, 0.130, 0.056),
        (-0.26, 1.24, -0.301,   4.8, -0.8, -1.0, 0.228, 0.128, 0.056),
        ( 0.22, 1.27, -0.302,  -4.4,  0.7,  1.4, 0.220, 0.130, 0.056),
        ( 0.70, 1.25, -0.301,   6.1, -0.6, -1.2, 0.226, 0.128, 0.056),
        ( 1.18, 1.28, -0.302,  -5.2,  0.5,  0.9, 0.220, 0.126, 0.055),
        # Tier 2: nestled organically in staggered brickwork saddles (crests <= -0.195m)
        (-0.76, 1.04, -0.236,  -2.8,  2.2, -3.5, 0.212, 0.122, 0.052),
        (-0.31, 1.03, -0.235,   3.5, -1.8,  2.8, 0.218, 0.124, 0.052),
        ( 0.14, 1.05, -0.236,  -3.2,  1.5, -2.4, 0.215, 0.122, 0.051),
        ( 0.59, 1.04, -0.235,   2.9, -2.0,  3.1, 0.216, 0.124, 0.052),
        ( 1.04, 1.06, -0.236,  -4.1,  1.6, -2.6, 0.212, 0.120, 0.051),
    )
    for idx, (bx, by, bz, yaw, pitch, roll, sx, sy, sz) in enumerate(bag_specs, start=1):
        bm_bag = _build_sandbag_bm(sx, sy, sz, seed=idx * 19 + 7)
        _link_mesh(col, f"BG_Bench_Sandbag_{idx:02d}", bm_bag, bg_mats["burlap"], (bx, by, bz), (roll, pitch, yaw), smooth=True, cast_shadow=True)


def _build_ridges_and_range_towers(col: Any, bg_mats: dict[str, Any]) -> list[Any]:
    """Distant nocturnal mountain ridge silhouettes (Y=+14..+23m) & slender range-tower warm tungsten beacons."""
    bm_near = bmesh.new()
    bmesh.ops.create_grid(bm_near, x_segments=56, y_segments=14, size=1.0)
    for v in bm_near.verts:
        x, y = 3.2 + v.co.x * 19.0, 14.5 + v.co.y * 2.25
        crest = math.exp(-((y - 15.0) / 1.8) ** 2)
        h = 0.88 * math.sin(x * 0.26 + 0.7) + 0.46 * math.cos(x * 0.58 - 0.4) + 0.22 * math.sin(x * 1.3 + y * 0.6)
        skirt = -9.0 * max(0.0, (12.6 - y) / 0.45)
        v.co = Vector((x, y, -3.45 + crest * (2.10 + h) + skirt))
    _link_mesh(col, "BG_RangeBerm_NearRidge", bm_near, bg_mats["ridge"])

    bm_far = bmesh.new()
    bmesh.ops.create_grid(bm_far, x_segments=68, y_segments=16, size=1.0)
    for v in bm_far.verts:
        x, y = 4.2 + v.co.x * 26.0, 21.8 + v.co.y * 3.0
        ridge = math.exp(-((y - 22.0) / 2.2) ** 2)
        peaks = (
            1.65 * math.exp(-((x + 6.2) / 4.0) ** 2) + 1.15 * math.exp(-((x - 3.2) / 3.2) ** 2)
            + 2.05 * math.exp(-((x - 12.0) / 4.8) ** 2) + 0.52 * math.sin(x * 0.34 - 0.5) + 0.28 * math.cos(x * 0.86 + y * 0.35)
        )
        v.co = Vector((x, y, -4.65 + ridge * (4.55 + peaks)))
    _link_mesh(col, "BG_Mountain_FarRidge", bm_far, bg_mats["ridge"])

    # 3 slender nocturnal range-tower silhouettes with tiny crisp warm tungsten + red aviation beacons (NO oversized orbs!)
    beacon_objs: list[Any] = []
    for idx, (bx, by, bz, mat_key) in enumerate(((-1.35, 16.5, -0.42, "beacon_warm"), (2.15, 18.0, -0.25, "beacon_warm"), (5.80, 17.0, -0.32, "beacon_red")), start=1):
        bm_t = bmesh.new()
        for dx in (-0.09, 0.09):
            bmesh.ops.create_cube(bm_t, size=1.0, matrix=Matrix.Translation((dx, 0.0, -0.95)) @ Matrix.Diagonal((0.022, 0.022, 1.95, 1.0)))
        for hz in (-0.06, -0.45, -0.95, -1.45):
            bmesh.ops.create_cube(bm_t, size=1.0, matrix=Matrix.Translation((0.0, 0.0, hz)) @ Matrix.Diagonal((0.24, 0.024, 0.020, 1.0)))
        bmesh.ops.create_cone(bm_t, cap_ends=True, cap_tris=False, segments=12, radius1=0.052, radius2=0.018, depth=0.028, matrix=Matrix.Translation((0.0, 0.0, 0.032)))
        _link_mesh(col, f"BG_RangeTower_{idx:02d}_Frame", bm_t, bg_mats["steel"], (bx, by, bz), smooth=False)
        bm_b = bmesh.new()
        bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=0.024)
        beacon_objs.append(_link_mesh(col, f"BG_RangeTower_{idx:02d}_Lamp", bm_b, bg_mats[mat_key], (bx, by, bz)))
    return beacon_objs


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 104.0, specular_factor: float = 0.46,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = float(specular_factor)
    obj, d = bpy.data.objects.new(name, ld), Vector(tgt) - Vector(loc)
    obj.location = Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    return obj


def _create_sun(
    col: Any, name: str, rot_deg: tuple[float, float, float],
    energy: float = 2.4, angle_deg: float = 0.8, color: tuple[float, float, float] = (0.60, 0.78, 1.0),
) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), color, math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(obj)
    return obj


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mode D 4K HDRI + pinpoint shader starfield + sculpted burlap sandbag parapet + range towers."""
    world = _build_nocturnal_world()
    coord_obj = local_roots.get("env") or local_roots.get("stage1") or next(iter(local_roots.values()), None)
    bg_mats = _build_range_materials(coord_obj, mats)
    _build_firing_bench_and_sandbags(col, bg_mats)
    beacons = _build_ridges_and_range_towers(col, bg_mats)

    lights: dict[str, Any] = {
        "moon": _create_sun(col, "Light_Nocturnal_Moon", (46.0, -26.0, -34.0), 2.6, 0.8, (0.60, 0.78, 1.0)),
        "top_rim": _create_area_light(col, "Light_Moon_TopRim", (0.18, 0.98, 1.15), (0.15, 0.0, 0.0), 22.0, (0.56, 0.78, 1.0), 1.55, 96.0, 0.56),
        "cutaway_key": _create_area_light(col, "Light_Cutaway_Key", (-0.42, -0.68, 0.62), (-0.10, 0.0, 0.0), 9.2, (0.78, 0.86, 1.0), 0.95, 86.0, 0.42),
        "under_bounce": _create_area_light(col, "Light_UnderBench_Bounce", (0.12, -0.64, -0.68), (0.10, 0.0, -0.01), 4.2, (0.48, 0.64, 0.84), 1.50, 114.0, 0.36),
        "downrange_fill": _create_area_light(col, "Light_Downrange_MoonFill", (1.28, -0.92, 0.92), (1.18, 0.0, 0.0), 14.5, (0.64, 0.82, 1.0), 1.45, 100.0, 0.50),
        "arc_rim": _create_area_light(col, "Light_NightArc_Rim", (3.35, 1.35, 1.45), (3.20, 0.0, 0.05), 24.0, (0.58, 0.78, 1.0), 2.10, 110.0, 0.54),
    }
    print(f"[Env] Built Mode D 4K HDRI + Pinpoint Shader Stars + 17 Sculpted Burlap Sandbags + {len(beacons)} Range Towers + {len(lights)} lights", flush=True)
    return {"world": world, "lights": lights, "bg_mats": bg_mats, "stars": [], "beacons": beacons}
