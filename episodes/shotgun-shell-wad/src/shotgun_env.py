"""shotgun_env.py — Golden Autumn Shooting Range 4K HDRI, 3D PBR Depth & Cinema Lighting (<= 300 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import shotgun_contract as C


def _build_autumn_world() -> Any:
    """Real 4K 32-bit `autumn_field` .exr HDRI: dual-branch LightPath IBL + golden camera backdrop."""
    world = bpy.data.worlds.new("Shotgun_AutumnRangeWorld")
    bpy.context.scene.world = world
    if getattr(world, "node_tree", None) is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out, lp, mix_sh = (
        nt.nodes.new("ShaderNodeOutputWorld"),
        nt.nodes.new("ShaderNodeLightPath"),
        nt.nodes.new("ShaderNodeMixShader"),
    )

    exr_img = None
    hdri_id = C.ASSET_IDS.get("hdri_sky", "autumn_field")
    for res in ("4k", "2k"):
        try:
            exr_img = bpy.data.images.load(str(cc0.fetch_polyhaven_hdri(hdri_id, res=res, fmt="exr")), check_existing=True)
            break
        except Exception:  # noqa: BLE001
            exr_img = None

    def _bg_branch(
        strength: float, rot_deg: tuple[float, float, float], fallback: tuple[float, float, float, float],
        sat: float | None = None, val: float | None = None,
    ) -> Any:
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = strength
        if exr_img is None:
            bg.inputs["Color"].default_value = fallback
            return bg
        tc, mp, env = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexEnvironment")
        mp.inputs["Rotation"].default_value = tuple(math.radians(a) for a in rot_deg)
        env.image = exr_img
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        col_out = env.outputs["Color"]
        if sat is not None and val is not None:
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.50, sat, val
            nt.links.new(col_out, hsv.inputs["Color"])
            col_out = hsv.outputs["Color"]
        nt.links.new(col_out, bg.inputs["Color"])
        return bg

    # Verified autumn_field_4k.exr azimuths:
    # Non-camera IBL (1.45): golden afternoon sun + warm sky reflections across steel, sapphire, brass & pellets.
    # Camera-ray BG (0.98, Sat 1.16, Val 0.90): golden autumn foliage treeline & crisp sky cleanly behind +Y.
    bg_ibl = _bg_branch(1.45, (0.0, 0.0, 12.0), (0.34, 0.28, 0.18, 1.0))
    bg_cam = _bg_branch(0.98, (-3.5, 0.0, 202.0), (0.22, 0.19, 0.13, 1.0), sat=1.16, val=0.90)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def _simple_mat(
    name: str, rgba: tuple[float, float, float, float], rough: float,
    met: float = 0.0, coat: float = 0.0, coat_rough: float = 0.08, emit: float = 0.0,
) -> Any:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, met
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, coat_rough
    if emit > 0.0:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = rgba, emit
    return m


def _pbr_mat(
    name: str, asset_id: str, scale: float, norm_str: float, rough_mult: float,
    tint: tuple[float, float, float, float], fallback_rgba: tuple[float, float, float, float],
    fallback_rough: float, coord_obj: Any,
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
    """2K Poly Haven PBR dark walnut bench, weathered range posts, autumn earth, orange clays & pollen."""
    wood_id, ground_id = C.ASSET_IDS.get("pbr_wood", "wood_plank_wall"), C.ASSET_IDS.get("pbr_ground", "brown_mud_leaves_01")
    mats: dict[str, Any] = {
        "bench_walnut": _pbr_mat("Mat_BG_BenchWalnut", wood_id, 1.35, 0.78, 1.08, (0.13, 0.082, 0.048, 1.0), (0.042, 0.026, 0.015, 1.0), 0.78, coord_obj),
        "range_timber": _pbr_mat("Mat_BG_RangeTimber", wood_id, 0.42, 0.75, 0.96, (0.26, 0.19, 0.125, 1.0), (0.095, 0.068, 0.042, 1.0), 0.80, coord_obj),
        "autumn_ground": _pbr_mat("Mat_BG_AutumnEarth", ground_id, 0.48, 0.90, 0.95, (0.20, 0.135, 0.082, 1.0), (0.050, 0.034, 0.020, 1.0), 0.88, coord_obj),
        "iron": _simple_mat("Mat_BG_RangeIron", (0.032, 0.034, 0.036, 1.0), 0.48, met=0.86),
        "clay_orange": _simple_mat("Mat_BG_ClayPigeonOrange", (0.94, 0.18, 0.015, 1.0), 0.34, coat=0.22, coat_rough=0.18, emit=0.18),
    }

    # Sunlit golden autumn pollen/dust bokeh motes with mandatory LightPath shadow bypass
    m_mote = bpy.data.materials.new("Mat_BG_AutumnPollenMote")
    m_mote.use_nodes = True
    nt = m_mote.node_tree
    nt.nodes.clear()
    out, bsdf, lp, tr, mix_sh = (
        nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"),
        nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"),
    )
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Alpha"].default_value = (1.0, 0.78, 0.34, 1.0), 0.22, 0.78
    bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (1.0, 0.72, 0.26, 1.0), 2.8
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    mats["pollen"] = m_mote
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


def _add_beveled_beam(
    col: Any, name: str, dims: tuple[float, float, float], loc: tuple[float, float, float],
    mat: Any, rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), bevel: float = 0.008,
) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES")
    return _link_mesh(col, name, bm, mat, loc, rot_deg, smooth=False)


def _build_autumn_ground_and_bench(col: Any, mats: dict[str, Any]) -> None:
    """Dark walnut shooting bench (Y=1.2..2.8m, Z=-0.22..-0.45m) + autumn leaf range floor (Y=0.9..12.0m)."""
    bm_g = bmesh.new()
    bmesh.ops.create_grid(bm_g, x_segments=40, y_segments=28, size=1.0)
    for v in bm_g.verts:
        x, y = 0.5 + v.co.x * 8.5, 6.45 + v.co.y * 5.55  # spans Y = +0.9m .. +12.0m (no bottom HDRI seam)
        berm = 0.78 / (1.0 + math.exp(-(y - 9.4) * 1.05))
        undul = 0.042 * math.sin(x * 0.8 + y * 0.6) + 0.022 * math.cos(x * 1.9 - y * 1.4)
        v.co = Vector((x, y, -1.02 + berm + undul))
    _link_mesh(col, "BG_AutumnRange_Earth", bm_g, mats["autumn_ground"], smooth=True)

    # Dark walnut firing-line bench & rest rail grounding the lower third so white ASS subtitles pop
    _add_beveled_beam(col, "BG_Bench_FrontRestRail", (5.8, 0.11, 0.048), (0.65, 1.28, -0.244), mats["bench_walnut"], bevel=0.006)
    for idx, (py, pz) in enumerate(((1.56, -0.315), (1.84, -0.320), (2.14, -0.325), (2.46, -0.332)), start=1):
        _add_beveled_beam(col, f"BG_Bench_TopPlank_{idx}", (6.0, 0.255, 0.054), (0.65, py, pz), mats["bench_walnut"], bevel=0.006)
    _add_beveled_beam(col, "BG_Bench_FrontApron", (5.9, 0.075, 0.105), (0.65, 1.38, -0.398), mats["bench_walnut"], bevel=0.005)
    _add_beveled_beam(col, "BG_Bench_BackRail", (6.0, 0.085, 0.095), (0.65, 2.70, -0.402), mats["bench_walnut"], bevel=0.005)

    for idx, lx in enumerate((-1.55, -0.45, 0.65, 1.75, 2.85), start=1):
        _add_beveled_beam(col, f"BG_Bench_LegF_{idx}", (0.095, 0.095, 0.72), (lx, 1.44, -0.70), mats["bench_walnut"], bevel=0.006)
        _add_beveled_beam(col, f"BG_Bench_LegB_{idx}", (0.095, 0.095, 0.72), (lx, 2.58, -0.70), mats["bench_walnut"], bevel=0.006)
        _add_beveled_beam(col, f"BG_Bench_Bracket_{idx}", (0.115, 0.125, 0.022), (lx, 1.38, -0.345), mats["iron"], bevel=0.002)


def _build_range_posts_and_clays(col: Any, mats: dict[str, Any]) -> None:
    """Distant weathered wooden target range posts (Y=4.2..8.5m) + 2 orange clay pigeons on trap post (Y=6.5m)."""
    rng = random.Random(1200)
    posts = (
        (-1.85, 4.35, 1.92, 0.068), (-0.72, 4.65, 1.78, 0.064), (1.88, 4.45, 1.86, 0.066),
        (-1.32, 6.25, 2.08, 0.074), (2.48, 6.35, 2.04, 0.072),
        (-0.22, 8.15, 2.15, 0.078), (1.35, 8.35, 2.12, 0.078), (2.95, 8.20, 2.18, 0.080),
    )
    for idx, (px, py, h, rad) in enumerate(posts, start=1):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=rad * 1.06, radius2=rad * 0.94, depth=h)
        tilt = (rng.uniform(-1.6, 1.6), rng.uniform(-1.6, 1.6), rng.uniform(0.0, 360.0))
        _link_mesh(col, f"BG_Range_TargetPost_{idx:02d}", bm, mats["range_timber"], (px, py, -0.96 + h * 0.5), tilt)

    _add_beveled_beam(col, "BG_Range_CrossRail_Near", (4.2, 0.065, 0.095), (0.05, 4.48, -0.38), mats["range_timber"], (0.0, 0.0, 1.2))
    _add_beveled_beam(col, "BG_Range_CrossRail_Far", (4.8, 0.072, 0.105), (1.15, 8.25, -0.18), mats["range_timber"], (0.0, 0.0, -0.8))

    # Clay-trap timber stanchion post at Y = +6.50m (well above/away from hero bore silhouette)
    trap_x, trap_y, shelf_z = 0.88, 6.50, 0.96
    _add_beveled_beam(col, "BG_ClayTrap_Post", (0.115, 0.115, 1.98), (trap_x, trap_y, shelf_z - 0.99), mats["range_timber"], (0.0, 0.0, 4.0))
    _add_beveled_beam(col, "BG_ClayTrap_Shelf", (0.48, 0.24, 0.042), (trap_x, trap_y, shelf_z), mats["range_timber"], (0.0, 0.0, 4.0))
    _add_beveled_beam(col, "BG_ClayTrap_Backstop", (0.42, 0.025, 0.10), (trap_x, trap_y + 0.095, shelf_z + 0.065), mats["iron"], (0.0, 0.0, 4.0), bevel=0.003)

    # 2 sculpted saucer-domed bright-orange clay pigeons resting on the distant trap shelf (Y = +6.5m)
    clay_specs = (
        ("BG_ClayPigeon_01", (trap_x - 0.10, trap_y - 0.02, shelf_z + 0.036), (6.0, -4.0, 12.0)),
        ("BG_ClayPigeon_02", (trap_x + 0.11, trap_y + 0.01, shelf_z + 0.054), (34.0, -14.0, -18.0)),
    )
    for cname, cloc, crot in clay_specs:
        bm_c = bmesh.new()
        bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=28, radius1=0.066, radius2=0.046, depth=0.024)
        for v in bm_c.verts:
            if v.co.z > 0.0:
                r_norm = math.hypot(v.co.x, v.co.y) / 0.066
                v.co.z += 0.008 * max(0.0, 1.0 - r_norm * r_norm)
        _link_mesh(col, cname, bm_c, mats["clay_orange"], cloc, crot, smooth=True)


def _build_autumn_pollen_motes(col: Any, mats: dict[str, Any]) -> Any:
    """28 sunlit golden autumn dust/pollen bokeh motes drifting gently across Y = +0.55..+2.4m."""
    rng = random.Random(9122026)
    bm = bmesh.new()
    for _ in range(28):
        px, py, pz = rng.uniform(-0.48, 1.68), rng.uniform(0.55, 2.40), rng.uniform(-0.22, 0.56)
        rad = rng.uniform(0.0022, 0.0044)
        bmesh.ops.create_icosphere(
            bm, subdivisions=2, radius=1.0,
            matrix=Matrix.Translation((px, py, pz)) @ Matrix.Diagonal((rad, rad, rad * 0.85, 1.0)),
        )
    motes = _link_mesh(col, "BG_Autumn_PollenMotes", bm, mats["pollen"], smooth=True)
    motes.location = (0.0, 0.0, 0.0)
    motes.keyframe_insert(data_path="location", frame=1)
    motes.location = (0.042, 0.012, 0.024)
    motes.keyframe_insert(data_path="location", frame=C.TOTAL_FRAMES)
    return motes


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 110.0, specular_factor: float = 0.44,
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
    energy: float = 6.2, angle_deg: float = 1.1, color: tuple[float, float, float] = (1.0, 0.90, 0.72),
) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), color, math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(obj)
    return obj


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble 4K `autumn_field` HDRI, Golden Autumn Shooting Range 3D BG & 6 cinema lights."""
    del mats
    world = _build_autumn_world()
    coord_obj = local_roots.get("env") or local_roots.get("stage1") or next(iter(local_roots.values()), None)
    bg_mats = _build_range_materials(coord_obj)

    _build_autumn_ground_and_bench(col, bg_mats)
    _build_range_posts_and_clays(col, bg_mats)
    pollen = _build_autumn_pollen_motes(col, bg_mats)

    lights: dict[str, Any] = {
        "sun": _create_sun(col, "Light_Autumn_Sun", (62.0, -18.0, -34.0), 6.2, 1.1, (1.0, 0.90, 0.72)),
        "hero_key": _create_area_light(col, "Light_Autumn_HeroKey", (-0.36, -0.88, 0.76), (-0.04, 0.0, 0.0), 18.0, (1.0, 0.92, 0.78), 1.45, 112.0, 0.45),
        "sky_rim": _create_area_light(col, "Light_Autumn_SkyRim", (0.12, 0.86, 0.96), (0.08, 0.0, 0.01), 24.0, (0.58, 0.80, 1.0), 1.55, 104.0, 0.48),
        "warm_bounce": _create_area_light(col, "Light_Autumn_WarmBounce", (0.24, -0.62, -0.72), (0.18, 0.0, -0.02), 10.5, (1.0, 0.82, 0.62), 1.60, 120.0, 0.35),
        "muzzle_key": _create_area_light(col, "Light_Autumn_MuzzleKey", (0.72, -0.88, 0.72), (0.76, 0.0, 0.0), 21.0, (1.0, 0.90, 0.74), 1.45, 108.0, 0.46),
        "muzzle_rim": _create_area_light(col, "Light_Autumn_MuzzleRim", (0.86, 0.88, 0.62), (0.74, 0.0, 0.0), 22.0, (1.0, 0.84, 0.60), 1.40, 102.0, 0.50),
    }
    print(f"[Env] Built 4K autumn_field HDRI + Golden Autumn Range BG + {len(lights)} cinema lights", flush=True)
    return {"world": world, "lights": lights, "bg_mats": bg_mats, "pollen": pollen}
