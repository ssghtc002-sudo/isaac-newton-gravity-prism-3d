"""vector_env.py — Moody Dark Tactical Ballistics Test Range, Acoustic Baffles, 4K Studio HDRI & Armory Lighting (<= 330 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import vector_contract as C


def _build_armory_world() -> Any:
    """Real 4K 32-bit `studio_small_09` .exr HDRI for crisp metallic IBL + obsidian camera-ray range backdrop."""
    world = bpy.data.worlds.new("Vector_TacticalRangeWorld")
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
    hdri_id = C.ASSET_IDS.get("hdri_sky", "studio_small_09")
    for candidate in (hdri_id, "studio_small_09", "machine_shop_02"):
        for res in ("4k", "2k"):
            try:
                exr_img = bpy.data.images.load(str(cc0.fetch_polyhaven_hdri(candidate, res=res, fmt="exr")), check_existing=True)
                break
            except Exception:  # noqa: BLE001
                exr_img = None
        if exr_img is not None:
            break

    # Non-camera IBL (0.86): crisp studio softbox specular streaks without washing out dark gunmetal cavities
    bg_ibl = nt.nodes.new("ShaderNodeBackground")
    bg_ibl.inputs["Strength"].default_value = 0.86
    if exr_img is not None:
        tc, mp, env = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexEnvironment")
        mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-38.0))
        env.image = exr_img
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg_ibl.inputs["Color"])
    else:
        bg_ibl.inputs["Color"].default_value = (0.12, 0.16, 0.22, 1.0)

    # Camera-ray BG: deep obsidian tactical range slate (ZERO bright airplane clutter!)
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.005, 0.007, 0.011, 1.0)
    bg_cam.inputs["Strength"].default_value = 0.65

    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def _simple_mat(
    name: str, rgba: tuple[float, float, float, float], rough: float,
    met: float = 0.0, coat: float = 0.0, coat_rough: float = 0.14, emit: float = 0.0,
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
    tint: tuple[float, float, float, float], met: float, coat: float, coat_rough: float,
    fallback_rgba: tuple[float, float, float, float], fallback_rough: float, coord_obj: Any,
) -> Any:
    try:
        maps = cc0.fetch_polyhaven_pbr(asset_id, res="2k")
        mat = cc0.build_pbr_material(
            name, maps, scale=scale, box_projection=True, box_blend=0.25,
            normal_strength=norm_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj,
        )
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            if not bsdf.inputs["Metallic"].is_linked:
                bsdf.inputs["Metallic"].default_value = met
            if coat > 0.0 and "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, coat_rough
        return mat
    except Exception:  # noqa: BLE001
        return _simple_mat(name, fallback_rgba, fallback_rough, met=met, coat=coat, coat_rough=coat_rough)


def _brushed_anodized_mat(
    name: str, base_lo: tuple[float, float, float, float], base_hi: tuple[float, float, float, float],
    met: float, r_lo: float, r_hi: float, aniso: float, coat: float, coat_rough: float,
    brush_scale: tuple[float, float, float], bump_str: float, coord_obj: Any,
) -> Any:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt, bsdf = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    tc, mp, ns = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise")
    if coord_obj is not None:
        tc.object = coord_obj
    mp.inputs["Scale"].default_value = brush_scale
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 3.4, 7.0, 0.56
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs[6].default_value, mx.inputs[7].default_value = base_lo, base_hi
    nt.links.new(ns.outputs["Fac"], mx.inputs[0])
    nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.20, 0.80
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = r_lo, r_hi
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = met
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = aniso
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, coat_rough
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump_str, 0.00018
    nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def _build_range_materials(coord_obj: Any) -> dict[str, Any]:
    """Moody obsidian acoustic baffles, brushed CNC armory bench, 2K worn concrete & crisp cyan laser."""
    concrete_id = C.ASSET_IDS.get("pbr_concrete", "concrete_floor_worn_001")
    mats: dict[str, Any] = {
        "bench_metal": _brushed_anodized_mat("Mat_BG_AnodizedBench", (0.016, 0.019, 0.024, 1.0), (0.026, 0.030, 0.036, 1.0), 0.86, 0.28, 0.36, 0.45, 0.14, 0.22, (16.0, 180.0, 180.0), 0.042, coord_obj),
        "rail_steel": _brushed_anodized_mat("Mat_BG_RecoilRailSteel", (0.095, 0.112, 0.134, 1.0), (0.140, 0.160, 0.188, 1.0), 0.94, 0.18, 0.26, 0.54, 0.14, 0.14, (14.0, 220.0, 220.0), 0.030, coord_obj),
        "baffle_foam": _brushed_anodized_mat("Mat_BG_AcousticBaffle", (0.011, 0.013, 0.017, 1.0), (0.018, 0.021, 0.026, 1.0), 0.05, 0.78, 0.88, 0.0, 0.0, 0.30, (48.0, 48.0, 48.0), 0.08, coord_obj),
        "wall_obsidian": _simple_mat("Mat_BG_RangeBackWall", (0.007, 0.009, 0.013, 1.0), 0.84, met=0.08),
        "concrete": _pbr_mat("Mat_BG_RangeConcrete", concrete_id, 0.55, 0.85, 0.88, (0.07, 0.08, 0.10, 1.0), 0.0, 0.16, 0.32, (0.018, 0.020, 0.025, 1.0), 0.70, coord_obj),
        "column_steel": _simple_mat("Mat_BG_RangeSteelBeam", (0.020, 0.025, 0.033, 1.0), 0.38, met=0.88),
        "tick_mark": _simple_mat("Mat_BG_RecoilTick", (0.28, 0.72, 0.88, 1.0), 0.24, met=0.70, emit=0.55),
        "sodium_strip": _simple_mat("Mat_BG_SodiumStrip2700K", (1.0, 0.38, 0.06, 1.0), 0.10, emit=3.8),
        "cyan_strip": _simple_mat("Mat_BG_CyanStrip7000K", (0.08, 0.76, 1.0, 1.0), 0.10, emit=3.6),
    }

    # Razor-flat horizontal cyan laser reference line (mandatory LightPath shadow-ray bypass)
    m_las = bpy.data.materials.new("Mat_BG_LaserAlignLine")
    m_las.use_nodes = True
    lnt = m_las.node_tree
    lnt.nodes.clear()
    lout, lem, llp, ltr, lmix = (
        lnt.nodes.new("ShaderNodeOutputMaterial"), lnt.nodes.new("ShaderNodeEmission"),
        lnt.nodes.new("ShaderNodeLightPath"), lnt.nodes.new("ShaderNodeBsdfTransparent"), lnt.nodes.new("ShaderNodeMixShader"),
    )
    lem.inputs["Color"].default_value, lem.inputs["Strength"].default_value = (0.04, 0.96, 1.0, 1.0), 12.5
    lnt.links.new(llp.outputs["Is Shadow Ray"], lmix.inputs["Fac"])
    lnt.links.new(lem.outputs["Emission"], lmix.inputs[1])
    lnt.links.new(ltr.outputs["BSDF"], lmix.inputs[2])
    lnt.links.new(lmix.outputs["Shader"], lout.inputs["Surface"])
    mats["laser_line"] = m_las
    return mats


def _link_mesh(
    col: Any, name: str, bm: Any, mat: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True,
) -> Any:
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)  # Blender 5.3: append material BEFORE bm.to_mesh()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler, obj.visible_shadow = Vector(loc), tuple(math.radians(a) for a in rot_deg), False
    col.objects.link(obj)
    return obj


def _add_beveled_box(
    col: Any, name: str, dims: tuple[float, float, float], mat: Any,
    loc: tuple[float, float, float], bevel_m: float = 0.004, rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_m, segments=2, affect="EDGES")
    return _link_mesh(col, name, bm, mat, loc=loc, rot_deg=rot_deg, smooth=False)


def _build_armory_bench(col: Any, bg_mats: dict[str, Any]) -> None:
    """Dark brushed-anodized CNC ballistics test bench & recoil-measurement rail (Z=-0.26..-0.38m)."""
    _add_beveled_box(col, "BG_Ballistics_BenchDeck", (3.60, 1.35, 0.080), bg_mats["bench_metal"], (0.08, 1.08, -0.340), 0.006)
    _add_beveled_box(col, "BG_Ballistics_BenchApron", (3.54, 0.055, 0.068), bg_mats["rail_steel"], (0.08, 0.425, -0.342), 0.004)
    for idx, (lx, ly) in enumerate(((-1.35, 0.62), (1.48, 0.62), (-1.35, 1.58), (1.48, 1.58)), start=1):
        _add_beveled_box(col, f"BG_Bench_Leg_{idx}", (0.095, 0.095, 0.72), bg_mats["column_steel"], (lx, ly, -0.74), 0.005)

    # Precision linear recoil-measurement rail & stainless calibration guide rods
    _add_beveled_box(col, "BG_RecoilRail_Base", (2.76, 0.16, 0.022), bg_mats["bench_metal"], (0.08, 0.505, -0.289), 0.003)
    for idx, ry in enumerate((0.455, 0.555), start=1):
        bm_rod = bmesh.new()
        bmesh.ops.create_cone(bm_rod, cap_ends=True, cap_tris=False, segments=24, radius1=0.009, radius2=0.009, depth=2.70)
        _link_mesh(col, f"BG_RecoilRail_GuideRod_{idx}", bm_rod, bg_mats["rail_steel"], (0.08, ry, -0.269), (0.0, 90.0, 0.0))
    for idx, cx in enumerate((-0.44, 0.54), start=1):
        _add_beveled_box(col, f"BG_RecoilRail_Carriage_{idx}", (0.11, 0.175, 0.036), bg_mats["rail_steel"], (cx, 0.505, -0.278), 0.003)
    for i in range(25):
        h = 0.014 if i % 4 == 0 else 0.008
        _add_beveled_box(col, f"BG_RecoilScale_Tick_{i + 1:02d}", (0.004, 0.004, h), bg_mats["tick_mark"], (-0.96 + i * 0.088, 0.416, -0.286), 0.0006)


def _build_laser_and_floor(col: Any, bg_mats: dict[str, Any]) -> Any:
    """Razor-flat horizontal bore-axis cyan laser strictly forward of muzzle (X >= MUZZLE_X, +X ONLY) + floor."""
    x_start, x_end = C.MUZZLE_X + 0.004, 1.44
    beam_len = x_end - x_start
    bm_las = bmesh.new()
    bmesh.ops.create_cone(bm_las, cap_ends=True, cap_tris=False, segments=16, radius1=0.00095, radius2=0.00095, depth=beam_len)
    laser_obj = _link_mesh(
        col, "BG_Laser_AlignmentLine", bm_las, bg_mats["laser_line"],
        (0.5 * (x_start + x_end), 0.0, C.BORE_Z), (0.0, 90.0, 0.0),
    )

    # Downrange optical zero-climb sensor mast strictly forward at X=+1.44m (ZERO rear emitter behind stock!)
    mx = x_end
    _add_beveled_box(col, "BG_Laser_Sensor_Mast", (0.028, 0.028, 0.34), bg_mats["column_steel"], (mx, 0.425, -0.14), 0.003)
    _add_beveled_box(col, "BG_Laser_Sensor_Arm", (0.024, 0.425, 0.024), bg_mats["rail_steel"], (mx, 0.2125, 0.0), 0.002)
    bm_opt = bmesh.new()
    bmesh.ops.create_cone(bm_opt, cap_ends=True, cap_tris=False, segments=24, radius1=0.014, radius2=0.014, depth=0.055)
    _link_mesh(col, "BG_Laser_Sensor_Optic", bm_opt, bg_mats["rail_steel"], (mx, 0.0, 0.0), (0.0, 90.0, 0.0))

    bm_fl = bmesh.new()
    bmesh.ops.create_grid(bm_fl, x_segments=12, y_segments=12, size=1.0)
    for v in bm_fl.verts:
        v.co = Vector((v.co.x * 5.5, 2.20 + v.co.y * 2.20, -1.10))
    _link_mesh(col, "BG_Range_ConcreteFloor", bm_fl, bg_mats["concrete"], smooth=True)
    return laser_obj


def _build_acoustic_baffle_wall(col: Any, bg_mats: dict[str, Any]) -> None:
    """Dark tactical ballistics range enclosure: acoustic angled baffles, steel framing & subtle LED wash strips."""
    # Full-enclosure dark obsidian back wall (blocks 100% of external clutter across all camera angles!)
    _add_beveled_box(col, "BG_Range_BackWall", (8.20, 0.08, 5.20), bg_mats["wall_obsidian"], (0.0, 2.65, 0.40), 0.008)
    _add_beveled_box(col, "BG_Range_CeilingDeck", (8.20, 3.80, 0.08), bg_mats["wall_obsidian"], (0.0, 1.25, 2.35), 0.008)

    # 24 angled dark-charcoal sound-deadening vertical acoustic baffle ribs across the range bay
    for i in range(24):
        bx = -2.30 + i * 0.205
        _add_beveled_box(col, f"BG_AcousticBaffle_{i + 1:02d}", (0.075, 0.24, 3.40), bg_mats["baffle_foam"], (bx, 2.18, 0.35), 0.005, (0.0, 0.0, 22.0))

    # Brushed steel horizontal range datum rails & vertical pilasters framing the dark test bay
    for idx, tz in enumerate((-0.24, 0.64, 1.38), start=1):
        _add_beveled_box(col, f"BG_Range_DatumBeam_{idx}", (6.80, 0.08, 0.055), bg_mats["column_steel"], (0.0, 1.98, tz), 0.004)
    for idx, px in enumerate((-1.25, 1.38), start=1):
        _add_beveled_box(col, f"BG_Range_Pilaster_{idx}", (0.14, 0.16, 3.60), bg_mats["column_steel"], (px, 1.96, 0.40), 0.006)

    # Subtle recessed architectural warm-sodium & cool-cyan LED wash bars (clean atmospheric bokeh accents!)
    _add_beveled_box(col, "BG_Range_SodiumStrip_L", (1.65, 0.022, 0.024), bg_mats["sodium_strip"], (-0.82, 2.38, -0.02), 0.003)
    _add_beveled_box(col, "BG_Range_CyanStrip_R", (1.85, 0.022, 0.024), bg_mats["cyan_strip"], (0.78, 2.38, 0.56), 0.003)
    _add_beveled_box(col, "BG_Range_CyanStrip_Low", (1.40, 0.022, 0.018), bg_mats["cyan_strip"], (0.68, 2.38, -0.18), 0.003)


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 104.0, specular_factor: float = 0.55,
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


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble 4K `studio_small_09` HDRI, Dark Tactical Ballistics Range Baffles & 6-Light Armory Rig."""
    del mats
    world = _build_armory_world()
    coord_obj = local_roots.get("env") or local_roots.get("stage1") or next(iter(local_roots.values()), None)
    bg_mats = _build_range_materials(coord_obj)

    _build_armory_bench(col, bg_mats)
    laser_line = _build_laser_and_floor(col, bg_mats)
    _build_acoustic_baffle_wall(col, bg_mats)

    lights: dict[str, Any] = {
        "armory_top_key": _create_area_light(col, "Light_Armory_TopSoftboxKey", (-0.16, -0.66, 0.98), (-0.01, 0.0, -0.02), 16.0, (0.90, 0.95, 1.0), 1.20, 92.0, 0.65),
        "superv_cavity_key": _create_area_light(col, "Light_SuperV_WarmCavityKey", (-0.42, -0.62, 0.28), (-0.034, 0.0, -0.068), 9.5, (1.0, 0.85, 0.64), 0.65, 72.0, 0.65),
        "cyan_top_rim": _create_area_light(col, "Light_Armory_CyanTopRim", (0.04, 0.76, 0.92), (-0.02, 0.0, 0.02), 38.0, (0.62, 0.86, 1.0), 1.35, 92.0, 0.82),
        "sodium_low_rim": _create_area_light(col, "Light_Armory_SodiumLowRim", (-0.28, 0.72, -0.42), (-0.06, 0.0, -0.08), 20.0, (1.0, 0.66, 0.34), 1.15, 98.0, 0.62),
        "muzzle_key": _create_area_light(col, "Light_Downrange_MuzzleKey", (0.56, -0.72, 0.62), (0.22, 0.0, 0.0), 15.0, (1.0, 0.93, 0.82), 0.95, 92.0, 0.60),
        "muzzle_cyan_rim": _create_area_light(col, "Light_Downrange_MuzzleRim", (0.64, 0.74, 0.38), (0.20, 0.0, -0.02), 28.0, (0.72, 0.90, 1.0), 1.05, 96.0, 0.75),
    }
    print(f"[Env] Built 4K studio_small_09 HDRI + Dark Tactical Ballistics Range + {len(lights)} armory lights", flush=True)
    return {"world": world, "lights": lights, "bg_mats": bg_mats, "laser_line": laser_line}
