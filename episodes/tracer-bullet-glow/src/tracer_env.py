"""tracer_env.py — Mode D Nocturnal Tactical Firing Range 4K HDRI, 3D PBR Depth & Cinema Lighting (<= 300 lines)."""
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


def _build_nocturnal_world() -> Any:
    """4K 32-bit `courtyard_night` .exr HDRI with dual-branch LightPath IBL vs midnight-indigo camera sky."""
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

    # Branch 1 (Non-Camera IBL): 4K courtyard_night tinted cool moonlight blue (0.70, 0.84, 1.0) @ Strength 0.75
    bg_ibl = nt.nodes.new("ShaderNodeBackground")
    bg_ibl.inputs["Strength"].default_value = 0.75
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if exr_img is not None:
        mp_i, env_i = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexEnvironment")
        mp_i.inputs["Rotation"].default_value, env_i.image = (0.0, 0.0, math.radians(-125.0)), exr_img
        nt.links.new(tc.outputs["Generated"], mp_i.inputs["Vector"])
        nt.links.new(mp_i.outputs["Vector"], env_i.inputs["Vector"])
        nt.links.new(_mix_rgba(nt, "MULTIPLY", 1.0, env_i.outputs["Color"], (0.70, 0.84, 1.0, 1.0)), bg_ibl.inputs["Color"])
    else:
        bg_ibl.inputs["Color"].default_value = (0.040, 0.058, 0.095, 1.0)

    # Branch 2 (Camera Ray): Deep midnight indigo-black sRGB (6, 10, 22) sky mood @ Strength 0.28
    cam_str = 0.28
    sky_lin = tuple(_srgb_to_linear(ch) / cam_str for ch in C.SKY_SRGB)
    zenith = (sky_lin[0] * 1.45, sky_lin[1] * 1.55, sky_lin[2] * 1.75, 1.0)
    horizon = (sky_lin[0] * 3.80, sky_lin[1] * 4.20, sky_lin[2] * 4.80, 1.0)
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = cam_str
    sep, rng = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMapRange")
    rng.clamp = True
    rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = -0.02, 0.34
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], rng.inputs["Value"])
    cam_col = _mix_rgba(nt, "MIX", rng.outputs["Result"], horizon, zenith)

    if exr_img is not None:
        mp_c, env_c = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexEnvironment")
        mp_c.inputs["Rotation"].default_value, env_c.image = (math.radians(-26.0), 0.0, math.radians(-148.0)), exr_img
        nt.links.new(tc.outputs["Generated"], mp_c.inputs["Vector"])
        nt.links.new(mp_c.outputs["Vector"], env_c.inputs["Vector"])
        cam_col = _mix_rgba(nt, "MIX", 0.14, cam_col, _mix_rgba(nt, "MULTIPLY", 1.0, env_c.outputs["Color"], (0.012, 0.020, 0.048, 1.0)))
    nt.links.new(cam_col, bg_cam.inputs["Color"])

    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def _simple_mat(name: str, rgba: tuple[float, float, float, float], rough: float, met: float = 0.0, emit: float = 0.0) -> Any:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, met
    if emit > 0.0:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = rgba, emit
    return m


def _pbr_mat(
    name: str, asset_id: str, scale: float, norm_str: float, rough_mult: float,
    tint: tuple[float, float, float, float], fallback_rgba: tuple[float, float, float, float], fallback_rough: float, coord_obj: Any,
) -> Any:
    try:
        maps = cc0.fetch_polyhaven_pbr(asset_id, res="2k")
        return cc0.build_pbr_material(
            name, maps, scale=scale, box_projection=True, box_blend=0.25,
            normal_strength=norm_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj,
        )
    except Exception:  # noqa: BLE001
        return _simple_mat(name, fallback_rgba, fallback_rough)


def _build_range_materials(coord_obj: Any) -> dict[str, Any]:
    """2K Poly Haven PBR midnight charcoal timber & ridge rock + burlap, steel, amber beacons & stars."""
    mats: dict[str, Any] = {
        "timber": _pbr_mat("Mat_BG_BenchTimber", "wood_plank_wall", 1.25, 0.90, 0.95, (0.048, 0.055, 0.072, 1.0), (0.014, 0.016, 0.022, 1.0), 0.80, coord_obj),
        "ridge": _pbr_mat("Mat_BG_MountainRidge", C.ASSET_IDS.get("pbr_ground", "aerial_rocks_04"), 0.14, 0.85, 1.00, (0.032, 0.042, 0.066, 1.0), (0.010, 0.013, 0.022, 1.0), 0.94, coord_obj),
        "steel": _simple_mat("Mat_BG_RangeSteel", (0.022, 0.026, 0.034, 1.0), 0.50, met=0.86),
        "beacon": _simple_mat("Mat_BG_AmberBeacon", (1.0, 0.42, 0.08, 1.0), 0.14, emit=5.5),
        "star_dim": _simple_mat("Mat_BG_StarDim", (0.74, 0.86, 1.0, 1.0), 0.10, emit=2.7),
        "star_mid": _simple_mat("Mat_BG_StarMid", (0.96, 0.92, 0.84, 1.0), 0.10, emit=3.8),
        "star_bright": _simple_mat("Mat_BG_StarBright", (0.84, 0.93, 1.0, 1.0), 0.10, emit=4.9),
    }

    m_bag = _simple_mat("Mat_BG_NocturnalBurlap", (0.015, 0.019, 0.020, 1.0), 0.92)
    nt, bsdf = m_bag.node_tree, m_bag.node_tree.nodes["Principled BSDF"]
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value, bsdf.inputs["Sheen Roughness"].default_value = 0.28, 0.82
    tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    if coord_obj is not None:
        tc.object = coord_obj
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 95.0, 6.0, 0.65
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.28, 0.004
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    mats["burlap"] = m_bag
    return mats


def _link_mesh(
    col: Any, name: str, bm: Any, mat: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True,
) -> Any:
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler, obj.visible_shadow = Vector(loc), tuple(math.radians(a) for a in rot_deg), False
    col.objects.link(obj)
    return obj


def _build_firing_bench_and_sandbags(col: Any, bg_mats: dict[str, Any]) -> None:
    """Midnight charcoal weathered timber bench & sculpted sandbags (Z=-0.24..-0.40m, Y=+0.55..+2.20m)."""
    rng = random.Random(5017)

    def _bevel_box(name: str, dims: tuple[float, float, float], bev: float, mat: Any, loc: tuple[float, float, float], rot: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=2, affect="EDGES")
        _link_mesh(col, name, bm, mat, loc, rot, smooth=False)

    # 5 heavy beveled timber deck planks spanning Y = +0.55..+2.20m, Z = -0.400..-0.350m, X = -1.25..+1.10m
    for idx, py in enumerate((0.705, 1.040, 1.375, 1.710, 2.045), start=1):
        _bevel_box(
            f"BG_Bench_Plank_{idx:02d}", (2.35, 0.28, 0.044), 0.005, bg_mats["timber"],
            (-0.075 + rng.uniform(-0.015, 0.015), py, -0.372 + rng.uniform(-0.002, 0.002)),
            (rng.uniform(-0.3, 0.3), rng.uniform(-0.2, 0.2), rng.uniform(-0.3, 0.3)),
        )
    for idx, bx in enumerate((-0.82, 0.68), start=1):
        _bevel_box(f"BG_Bench_Bracket_{idx:02d}", (0.065, 0.024, 0.042), 0.003, bg_mats["steel"], (bx, 0.575, -0.372))

    # 9 sculpted nocturnal sandbags resting on timber bench (crests <= Z = -0.242m, zero hero/camera clipping)
    bag_specs = (
        (-0.92, 0.86, -0.304, 7.0), (-0.42, 0.84, -0.302, -5.0), (0.08, 0.88, -0.304, 4.0),
        (0.58, 0.86, -0.302, -6.0), (-0.68, 1.24, -0.298, -4.0), (-0.16, 1.22, -0.296, 5.0),
        (0.36, 1.26, -0.298, -7.0), (0.82, 1.30, -0.300, 8.0), (-0.30, 1.72, -0.298, 3.0),
    )
    for idx, (bx, by, bz, yaw) in enumerate(bag_specs, start=1):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        sx, sy, sz = 0.23 + rng.uniform(-0.012, 0.012), 0.135 + rng.uniform(-0.008, 0.008), 0.052
        for v in bm.verts:
            ux, uy, uz = v.co.x, v.co.y, v.co.z
            pinch = 1.0 - 0.22 * (ux * ux)
            sag = -0.12 * (1.0 - ux * ux) * max(0.0, uz) + 0.05 * math.sin(ux * 5.0 + idx)
            v.co = Vector((ux * sx, uy * sy * (0.92 + 0.12 * abs(ux)), (uz * pinch + sag) * sz))
        _link_mesh(col, f"BG_Bench_Sandbag_{idx:02d}", bm, bg_mats["burlap"], (bx, by, bz), (rng.uniform(-2.0, 2.0), rng.uniform(-2.5, 2.5), yaw))


def _build_mountains_stars_beacons(col: Any, bg_mats: dict[str, Any]) -> tuple[list[Any], list[Any]]:
    """Distant mountain ridges (Y=+12..+24m), 45 pinpoint stars (Emit 2.7..4.9) & 2 amber beacons (Y=+15m)."""
    bm_near = bmesh.new()
    bmesh.ops.create_grid(bm_near, x_segments=52, y_segments=14, size=1.0)
    for v in bm_near.verts:
        x, y = 3.0 + v.co.x * 18.0, 14.25 + v.co.y * 2.25
        crest = math.exp(-((y - 14.8) / 1.8) ** 2)
        h = 0.85 * math.sin(x * 0.26 + 0.7) + 0.42 * math.cos(x * 0.58 - 0.4) + 0.18 * math.sin(x * 1.3 + y * 0.6)
        skirt = -9.0 * max(0.0, (12.45 - y) / 0.45)
        v.co = Vector((x, y, -3.40 + crest * (2.15 + h) + skirt))
    _link_mesh(col, "BG_RangeBerm_NearRidge", bm_near, bg_mats["ridge"])

    bm_far = bmesh.new()
    bmesh.ops.create_grid(bm_far, x_segments=64, y_segments=16, size=1.0)
    for v in bm_far.verts:
        x, y = 4.0 + v.co.x * 24.0, 21.0 + v.co.y * 3.0
        ridge = math.exp(-((y - 21.4) / 2.2) ** 2)
        peaks = (
            1.45 * math.exp(-((x + 6.5) / 4.2) ** 2) + 0.95 * math.exp(-((x - 3.6) / 3.4) ** 2)
            + 1.85 * math.exp(-((x - 12.2) / 5.0) ** 2) + 0.48 * math.sin(x * 0.34 - 0.5) + 0.24 * math.cos(x * 0.82 + y * 0.35)
        )
        v.co = Vector((x, y, -4.60 + ridge * (4.45 + peaks)))
    _link_mesh(col, "BG_Mountain_FarRidge", bm_far, bg_mats["ridge"])

    rng, star_objs = random.Random(9017), []
    tiers = (("Dim", bg_mats["star_dim"], 0.022, 0.030), ("Mid", bg_mats["star_mid"], 0.028, 0.038), ("Bright", bg_mats["star_bright"], 0.034, 0.046))
    for label, smat, r_lo, r_hi in tiers:
        bm_s = bmesh.new()
        for _ in range(15):
            bmesh.ops.create_icosphere(
                bm_s, subdivisions=1, radius=rng.uniform(r_lo, r_hi),
                matrix=Matrix.Translation((rng.uniform(-12.0, 20.0), rng.uniform(22.5, 30.0), rng.uniform(2.5, 13.5))),
            )
        star_objs.append(_link_mesh(col, f"BG_NightSky_Stars_{label}", bm_s, smat))

    beacon_objs: list[Any] = []
    for idx, (bx, bz) in enumerate(((-1.45, -0.58), (5.60, -0.48)), start=1):
        bm_p, bm_c, bm_b = bmesh.new(), bmesh.new(), bmesh.new()
        bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=12, radius1=0.028, radius2=0.022, depth=1.65)
        bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=16, radius1=0.085, radius2=0.025, depth=0.045)
        bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=0.052)
        _link_mesh(col, f"BG_RangeBeacon_{idx:02d}_Post", bm_p, bg_mats["steel"], (bx, 15.0, bz - 0.86))
        _link_mesh(col, f"BG_RangeBeacon_{idx:02d}_Hood", bm_c, bg_mats["steel"], (bx, 15.0, bz + 0.055))
        beacon_objs.append(_link_mesh(col, f"BG_RangeBeacon_{idx:02d}_AmberOrb", bm_b, bg_mats["beacon"], (bx, 15.0, bz)))
    return star_objs, beacon_objs


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 108.0, specular_factor: float = 0.48,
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
    energy: float = 2.2, angle_deg: float = 0.8, color: tuple[float, float, float] = (0.62, 0.80, 1.0),
) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), color, math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(obj)
    return obj


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mode D 4K `courtyard_night` HDRI, Nocturnal Firing Range 3D BG & 6 moonlight cinema lights."""
    del mats
    world = _build_nocturnal_world()
    coord_obj = local_roots.get("env") or local_roots.get("stage1") or next(iter(local_roots.values()), None)
    bg_mats = _build_range_materials(coord_obj)
    _build_firing_bench_and_sandbags(col, bg_mats)
    stars, beacons = _build_mountains_stars_beacons(col, bg_mats)

    lights: dict[str, Any] = {
        "moon": _create_sun(col, "Light_Nocturnal_Moon", (42.0, -24.0, -32.0), 2.2, 0.8, (0.62, 0.80, 1.0)),
        "top_rim": _create_area_light(col, "Light_Moon_TopRim", (0.18, 0.92, 1.05), (0.15, 0.0, 0.0), 18.0, (0.56, 0.78, 1.0), 1.65, 105.0, 0.52),
        "cutaway_key": _create_area_light(col, "Light_Cutaway_Key", (-0.34, -0.78, 0.56), (-0.10, 0.0, 0.0), 11.5, (0.74, 0.86, 1.0), 1.15, 95.0, 0.44),
        "under_bounce": _create_area_light(col, "Light_UnderBench_Bounce", (0.12, -0.64, -0.68), (0.10, 0.0, -0.01), 5.8, (0.50, 0.66, 0.86), 1.60, 118.0, 0.40),
        "downrange_fill": _create_area_light(col, "Light_Downrange_MoonFill", (1.28, -0.95, 0.88), (1.18, 0.0, 0.0), 14.0, (0.64, 0.82, 1.0), 1.55, 108.0, 0.48),
        "arc_rim": _create_area_light(col, "Light_NightArc_Rim", (3.35, 1.35, 1.45), (3.20, 0.0, 0.05), 24.0, (0.58, 0.78, 1.0), 2.10, 112.0, 0.54),
    }
    print(f"[Env] Built Mode D 4K courtyard_night HDRI + Nocturnal Firing Range BG + {len(lights)} moonlight lights", flush=True)
    return {"world": world, "lights": lights, "bg_mats": bg_mats, "stars": stars, "beacons": beacons}
