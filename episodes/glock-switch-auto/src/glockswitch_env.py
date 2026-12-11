"""glockswitch_env.py — Precision Gunsmith Machine Shop 4K HDRI, PBR Bench Depth & 6-Light Rig (<= 300 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import glockswitch_contract as C


def _build_shop_world() -> Any:
    """Dual-branch 4K `machine_shop_02` .exr HDRI: metallic/anodized IBL (1.42) & dark shop bokeh BG (0.78)."""
    world = bpy.data.worlds.new("GlockSwitch_MachineShopWorld")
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
    hdri_id = C.ASSET_IDS.get("hdri_sky", "machine_shop_02")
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

    # Non-camera IBL puts skylight at oblique 3/4 grazing angle (215 deg) so flat -Y metallic faces
    # (crimson switch & chrome striker lug) show deep anodized contrast without flat white window glare.
    bg_ibl = _bg_branch(0.68, (0.0, 0.0, 215.0), (0.09, 0.08, 0.07, 1.0))
    bg_cam = _bg_branch(0.62, (-3.0, 0.0, 126.0), (0.022, 0.024, 0.028, 1.0), sat=1.12, val=0.64)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def _simple_mat(
    name: str, rgba: tuple[float, float, float, float], rough: float,
    met: float = 0.0, coat: float = 0.0, coat_rough: float = 0.12, emit: float = 0.0,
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
            if met > 0.0 and not bsdf.inputs["Metallic"].is_linked:
                bsdf.inputs["Metallic"].default_value = met
            if coat > 0.0 and "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, coat_rough
        return mat
    except Exception:  # noqa: BLE001
        return _simple_mat(name, fallback_rgba, fallback_rough, met=met, coat=coat, coat_rough=coat_rough)


def _build_shop_materials(coord_obj: Any) -> dict[str, Any]:
    """2K box-projected gunsmith walnut/steel/concrete PBR + matte charcoal rubber bench mat & 2900K bokeh."""
    mats: dict[str, Any] = {
        "walnut": _pbr_mat("Mat_BG_WalnutBench", "wood_plank_wall", 1.20, 0.85, 0.86, (0.042, 0.022, 0.011, 1.0), 0.0, 0.20, 0.30, (0.022, 0.012, 0.006, 1.0), 0.62, coord_obj),
        "steel": _pbr_mat("Mat_BG_MachinedSteel", C.ASSET_IDS.get("pbr_metal", "metal_plate"), 1.85, 0.62, 0.72, (0.34, 0.37, 0.42, 1.0), 0.92, 0.0, 0.12, (0.22, 0.24, 0.28, 1.0), 0.34, coord_obj),
        "wall": _pbr_mat("Mat_BG_ShopPlinth", C.ASSET_IDS.get("pbr_bench", "concrete_floor_worn_001"), 0.80, 0.65, 0.95, (0.055, 0.060, 0.068, 1.0), 0.0, 0.0, 0.24, (0.024, 0.026, 0.030, 1.0), 0.90, coord_obj),
        "mat_trim": _simple_mat("Mat_BG_RubberTrim", (0.018, 0.020, 0.024, 1.0), 0.88),
        "vise_anodized": _simple_mat("Mat_BG_ViseAnodized", (0.040, 0.064, 0.098, 1.0), 0.32, met=0.88, coat=0.22, coat_rough=0.14),
        "lamp_hood": _simple_mat("Mat_BG_LampHousing", (0.024, 0.026, 0.030, 1.0), 0.44, met=0.76),
        "brass": _simple_mat("Mat_BG_ShopBrass", (0.76, 0.55, 0.21, 1.0), 0.26, met=0.95),
        "tungsten_orb": _simple_mat("Mat_BG_Tungsten2900K", (1.0, 0.62, 0.22, 1.0), 0.12, emit=14.0),
    }

    # Dark matte charcoal rubberized gunsmith workbench mat (local-space micro-pebble for crisp white subtitle pop)
    m_mat = _simple_mat("Mat_BG_CharcoalRubberMat", (0.008, 0.009, 0.011, 1.0), 0.94)
    nt, bsdf = m_mat.node_tree, m_mat.node_tree.nodes["Principled BSDF"]
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08
    tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    if coord_obj is not None:
        tc.object = coord_obj
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 260.0, 7.0, 0.62
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.16, 0.0015
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    mats["rubber_mat"] = m_mat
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


def _bevel_box(
    col: Any, name: str, dims: tuple[float, float, float], mat: Any, loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), bevel: float = 0.004,
) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES")
    return _link_mesh(col, name, bm, mat, loc, rot_deg, smooth=False)


def _build_gunsmith_bench(col: Any, mats: dict[str, Any]) -> None:
    """Darkened walnut gunsmith bench (Z=-0.18..-0.32m, Y=+0.25..+1.80m) & matte charcoal rubber mat."""
    # Wide walnut butcher-block slab covering straight-on & 27-deg rear-backplate orbital swing
    _bevel_box(col, "BG_Walnut_BenchSlab", (5.60, 1.54, 0.098), mats["walnut"], (0.45, 1.03, -0.269), bevel=0.008)
    _bevel_box(col, "BG_Walnut_FrontApron", (5.60, 0.06, 0.085), mats["walnut"], (0.45, 0.30, -0.345), bevel=0.005)
    _bevel_box(col, "BG_Walnut_BackRiser", (5.60, 0.14, 0.055), mats["walnut"], (0.45, 1.73, -0.207), bevel=0.005)

    # Dark matte charcoal rubberized gunsmith mat grounding the lower third behind white ASS subtitles
    _bevel_box(col, "BG_Charcoal_BenchMat", (4.40, 1.18, 0.008), mats["rubber_mat"], (0.40, 0.90, -0.216), bevel=0.002)
    _bevel_box(col, "BG_BenchMat_FrontLip", (4.40, 0.016, 0.009), mats["mat_trim"], (0.40, 0.318, -0.215), bevel=0.0015)
    _bevel_box(col, "BG_BenchMat_RearTray", (4.40, 0.022, 0.012), mats["mat_trim"], (0.40, 1.478, -0.213), bevel=0.002)


def _build_precision_tools_and_vise(col: Any, mats: dict[str, Any]) -> None:
    """Blurred precision vernier caliper, anodized gunsmith vise jaw & rear steel bench rail (Y=+1.42..+1.78m)."""
    # Precision stainless caliper resting on rear bench mat (Y=+1.42m, angled gently in bokeh)
    cal_y, cal_z = 1.42, -0.206
    _bevel_box(col, "BG_Caliper_Beam", (0.46, 0.024, 0.006), mats["steel"], (-0.28, cal_y, cal_z), (0.0, 0.0, 11.0), 0.001)
    _bevel_box(col, "BG_Caliper_FixedJaw", (0.026, 0.095, 0.007), mats["steel"], (-0.49, cal_y - 0.014, cal_z), (0.0, 0.0, 11.0), 0.0012)
    _bevel_box(col, "BG_Caliper_SlideJaw", (0.032, 0.092, 0.009), mats["steel"], (-0.34, cal_y + 0.015, cal_z + 0.001), (0.0, 0.0, 11.0), 0.0015)
    _bevel_box(col, "BG_Caliper_VernierHead", (0.095, 0.044, 0.011), mats["lamp_hood"], (-0.30, cal_y + 0.012, cal_z + 0.002), (0.0, 0.0, 11.0), 0.002)
    bm_w = bmesh.new()
    bmesh.ops.create_cone(bm_w, cap_ends=True, cap_tris=False, segments=24, radius1=0.011, radius2=0.011, depth=0.010)
    _link_mesh(col, "BG_Caliper_Thumbwheel", bm_w, mats["brass"], (-0.25, cal_y - 0.006, cal_z + 0.002))

    # Anodized gunsmith vise jaw assembly (right-rear bench depth, Y=+1.60m, well behind hero)
    vx, vy, vz = 0.58, 1.60, -0.215
    _bevel_box(col, "BG_Vise_Base", (0.28, 0.22, 0.038), mats["vise_anodized"], (vx, vy, vz + 0.019), (0.0, 0.0, -22.0), 0.004)
    _bevel_box(col, "BG_Vise_FixedTower", (0.22, 0.068, 0.145), mats["vise_anodized"], (vx + 0.02, vy + 0.052, vz + 0.105), (0.0, 0.0, -22.0), 0.005)
    _bevel_box(col, "BG_Vise_MoveTower", (0.22, 0.062, 0.140), mats["vise_anodized"], (vx - 0.02, vy - 0.045, vz + 0.102), (0.0, 0.0, -22.0), 0.005)
    _bevel_box(col, "BG_Vise_SteelJawA", (0.224, 0.016, 0.044), mats["steel"], (vx + 0.01, vy + 0.014, vz + 0.150), (0.0, 0.0, -22.0), 0.002)
    _bevel_box(col, "BG_Vise_SteelJawB", (0.224, 0.016, 0.044), mats["steel"], (vx - 0.01, vy - 0.012, vz + 0.148), (0.0, 0.0, -22.0), 0.002)
    bm_sc = bmesh.new()
    bmesh.ops.create_cone(bm_sc, cap_ends=True, cap_tris=False, segments=24, radius1=0.016, radius2=0.016, depth=0.16)
    _link_mesh(col, "BG_Vise_LeadScrew", bm_sc, mats["brass"], (vx - 0.06, vy - 0.11, vz + 0.065), (90.0, 0.0, -22.0))

    # Heavy dark concrete shop plinth beneath bench & low rear steel bench-back rail (keeps HDRI & Y=5.3m bokeh open)
    _bevel_box(col, "BG_Shop_BenchPlinth", (5.60, 1.28, 0.34), mats["wall"], (0.45, 1.12, -0.49), bevel=0.006)
    _bevel_box(col, "BG_Shop_ToolRail", (5.20, 0.032, 0.042), mats["steel"], (0.45, 1.76, -0.158), bevel=0.003)


def _build_workshop_lamps_bokeh(col: Any, mats: dict[str, Any]) -> None:
    """Articulated warm 2900K tungsten bench-lamp bokeh orbs at Y=+2.25..+5.80m (clear of hero & subs)."""
    specs = (
        (-0.46, 2.25, 0.36, 0.042, 0.078),
        ( 0.56, 3.25, 0.44, 0.052, 0.092),
        ( 1.48, 3.55, 0.42, 0.054, 0.095),
        ( 0.08, 5.30, 0.64, 0.072, 0.125),
        (-1.12, 4.10, 0.50, 0.056, 0.096),
        ( 0.92, 5.80, 0.58, 0.068, 0.118),
    )
    for idx, (lx, ly, lz, orb_r, hood_r) in enumerate(specs, start=1):
        bm_arm = bmesh.new()
        bmesh.ops.create_cone(bm_arm, cap_ends=True, cap_tris=False, segments=20, radius1=0.012, radius2=0.010, depth=0.58)
        _link_mesh(col, f"BG_Lamp_{idx}_Arm", bm_arm, mats["lamp_hood"], (lx, ly + 0.06, lz + 0.32), (14.0, 0.0, 0.0))
        bm_hood = bmesh.new()
        bmesh.ops.create_cone(bm_hood, cap_ends=True, cap_tris=False, segments=28, radius1=hood_r, radius2=hood_r * 0.34, depth=hood_r * 0.92)
        _link_mesh(col, f"BG_Lamp_{idx}_Hood", bm_hood, mats["lamp_hood"], (lx, ly, lz + orb_r * 0.95))
        bm_orb = bmesh.new()
        bmesh.ops.create_icosphere(bm_orb, subdivisions=3, radius=orb_r)
        _link_mesh(col, f"BG_Lamp_{idx}_BokehOrb", bm_orb, mats["tungsten_orb"], (lx, ly, lz))


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 96.0, specular_factor: float = 0.45,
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
    """Assemble Mode C/D Precision Gunsmith Armory HDRI, rich walnut/steel bench & 6 sculpted rim lights."""
    del mats
    world = _build_shop_world()
    coord_obj = local_roots.get("env") or local_roots.get("stage1") or next(iter(local_roots.values()), None)
    bg_mats = _build_shop_materials(coord_obj)

    _build_gunsmith_bench(col, bg_mats)
    _build_precision_tools_and_vise(col, bg_mats)
    _build_workshop_lamps_bokeh(col, bg_mats)

    lights: dict[str, Any] = {
        "overhead_key": _create_area_light(col, "Light_Shop_TungstenKey", (-0.22, -0.45, 0.72), (0.02, 0.0, -0.01), 4.2, (1.0, 0.86, 0.66), 0.58, 74.0, 0.50),
        "steel_rim": _create_area_light(col, "Light_Shop_SteelTopRim", (0.06, 0.56, 0.68), (0.02, 0.0, 0.005), 6.5, (0.62, 0.84, 1.0), 0.82, 72.0, 0.62),
        "backplate_rim": _create_area_light(col, "Light_Shop_BackplateSwitchRim", (-0.32, 0.22, 0.20), (-0.040, -0.002, -0.004), 1.4, (1.0, 0.88, 0.74), 0.30, 58.0, 0.60),
        "cutaway_fill": _create_area_light(col, "Light_Shop_CutawayFill", (-0.08, -0.58, 0.16), (-0.014, 0.0, -0.004), 0.75, (0.86, 0.92, 1.0), 0.40, 60.0, 0.40),
        "muzzle_accent": _create_area_light(col, "Light_Shop_MuzzleAccent", (0.42, -0.38, 0.36), (0.095, -0.008, -0.002), 2.6, (1.0, 0.90, 0.76), 0.42, 66.0, 0.55),
        "bench_bounce": _create_area_light(col, "Light_Shop_BenchBounce", (0.02, -0.42, -0.58), (0.01, 0.0, -0.025), 0.45, (0.85, 0.60, 0.38), 0.95, 108.0, 0.22),
    }
    print(f"[Env] Built 4K machine_shop_02 HDRI + Precision Gunsmith Armory Bench BG + {len(lights)} cinema lights", flush=True)
    return {"world": world, "lights": lights, "bg_mats": bg_mats}
