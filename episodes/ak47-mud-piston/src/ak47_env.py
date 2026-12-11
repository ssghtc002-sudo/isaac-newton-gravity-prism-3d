"""ak47_env.py — Rain-Wet Muddy Forest Trench 4K HDRI, 3D PBR Background & Hero Lighting (<= 320 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import ak47_contract as C
import cc0_assets as cc0


def _build_forest_world() -> Any:
    """Real 4K 32-bit `forest_slope` .exr HDRI for metallic/wet IBL & moody forest canopy camera BG."""
    world = bpy.data.worlds.new("AK47_ForestTrenchWorld")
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
    hdri_id = C.ASSET_IDS.get("hdri_sky", "forest_slope")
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

    # Non-camera IBL (1.45) for wet mud/chrome/brass/sapphire reflections + camera-ray pine canopy (0.95)
    bg_ibl = _bg_branch(1.65, (0.0, 0.0, -112.0), (0.14, 0.24, 0.16, 1.0))
    bg_cam = _bg_branch(1.42, (-4.5, 0.0, -148.0), (0.06, 0.13, 0.07, 1.0), sat=1.18, val=0.96)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def _simple_mat(
    name: str, rgba: tuple[float, float, float, float], rough: float,
    met: float = 0.0, coat: float = 0.0, coat_rough: float = 0.05, emit: float = 0.0,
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
    tint: tuple[float, float, float, float], coat: float, coat_rough: float,
    fallback_rgba: tuple[float, float, float, float], fallback_rough: float, coord_obj: Any,
) -> Any:
    try:
        maps = cc0.fetch_polyhaven_pbr(asset_id, res="2k")
        mat = cc0.build_pbr_material(
            name, maps, scale=scale, box_projection=True, box_blend=0.25,
            normal_strength=norm_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj,
        )
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None and coat > 0.0 and "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, coat_rough
        return mat
    except Exception:  # noqa: BLE001
        return _simple_mat(name, fallback_rgba, fallback_rough, coat=coat, coat_rough=coat_rough)


def _build_trench_materials(coord_obj: Any) -> dict[str, Any]:
    """Real 2K Poly Haven PBR wet mud + trench timber, woven burlap, puddles, 2600K orb & rain droplets."""
    mats: dict[str, Any] = {
        "mud": _pbr_mat("Mat_BG_WetMud", C.ASSET_IDS.get("pbr_mud", "brown_mud_leaves_01"), 0.75, 1.05, 0.84, (0.20, 0.16, 0.12, 1.0), 0.24, 0.22, (0.042, 0.030, 0.020, 1.0), 0.68, coord_obj),
        "timber": _pbr_mat("Mat_BG_TrenchTimber", C.ASSET_IDS.get("pbr_wood", "wood_plank_wall"), 0.90, 0.85, 0.72, (0.34, 0.27, 0.21, 1.0), 0.35, 0.22, (0.09, 0.065, 0.042, 1.0), 0.68, coord_obj),
        "puddle": _simple_mat("Mat_BG_RainPuddle", (0.015, 0.018, 0.014, 1.0), 0.04, coat=1.0, coat_rough=0.03),
        "iron": _simple_mat("Mat_BG_LanternIron", (0.024, 0.026, 0.028, 1.0), 0.46, met=0.85),
        "lantern_orb": _simple_mat("Mat_BG_Lantern2600K", (1.0, 0.56, 0.16, 1.0), 0.12, emit=12.0),
    }

    # Dark olive-tan woven burlap sandbag fabric (Roughness 0.88, local-space weave bump)
    m_bag = _simple_mat("Mat_BG_BurlapSandbag", (0.145, 0.142, 0.095, 1.0), 0.88)
    nt, bsdf = m_bag.node_tree, m_bag.node_tree.nodes["Principled BSDF"]
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value, bsdf.inputs["Sheen Roughness"].default_value = 0.36, 0.78
    tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    if coord_obj is not None:
        tc.object = coord_obj
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 90.0, 6.0, 0.65
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.26, 0.004
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    mats["burlap"] = m_bag

    # Translucent rain-mist droplets with mandatory LightPath shadow bypass
    m_drop = bpy.data.materials.new("Mat_BG_RainDroplet")
    m_drop.use_nodes = True
    dnt = m_drop.node_tree
    dnt.nodes.clear()
    dout, dbsdf, dlp, dtr, dmix = (
        dnt.nodes.new("ShaderNodeOutputMaterial"), dnt.nodes.new("ShaderNodeBsdfPrincipled"),
        dnt.nodes.new("ShaderNodeLightPath"), dnt.nodes.new("ShaderNodeBsdfTransparent"), dnt.nodes.new("ShaderNodeMixShader"),
    )
    dbsdf.inputs["Base Color"].default_value, dbsdf.inputs["Roughness"].default_value, dbsdf.inputs["IOR"].default_value = (0.86, 0.94, 1.0, 1.0), 0.03, 1.333
    dbsdf.inputs["Transmission Weight"].default_value = 0.92
    dbsdf.inputs["Emission Color"].default_value, dbsdf.inputs["Emission Strength"].default_value = (0.76, 0.90, 0.98, 1.0), 0.22
    dnt.links.new(dlp.outputs["Is Shadow Ray"], dmix.inputs["Fac"])
    dnt.links.new(dbsdf.outputs["BSDF"], dmix.inputs[1])
    dnt.links.new(dtr.outputs["BSDF"], dmix.inputs[2])
    dnt.links.new(dmix.outputs["Shader"], dout.inputs["Surface"])
    mats["raindrop"] = m_drop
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


def _build_trench_terrain(col: Any, mats: dict[str, Any]) -> None:
    """Sculpted dark wet muddy trench floor + forward earthen parapet berm + puddles (Y=1.4..9.4m)."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=44, y_segments=30, size=1.0)
    for v in bm.verts:
        x, y = v.co.x * 5.6, 5.4 + v.co.y * 4.0  # spans Y = +1.4m .. +9.4m
        berm = 0.64 * math.exp(-((y - 3.75) / 1.35) ** 2)
        bank = 0.72 / (1.0 + math.exp(-(y - 6.1) * 1.15))
        undul = 0.065 * math.sin(x * 1.15 + y * 0.85) + 0.038 * math.cos(x * 2.7 - y * 1.9) + 0.022 * math.sin(x * 5.1 + y * 3.7)
        v.co = Vector((x, y, -0.96 + berm + bank + undul))
    _link_mesh(col, "BG_Trench_MudTerrain", bm, mats["mud"], smooth=True)

    for idx, (px, py, sx, sy) in enumerate(((-0.45, 2.02, 1.55, 0.42), (0.85, 2.24, 1.70, 0.36)), start=1):
        pbm = bmesh.new()
        bmesh.ops.create_grid(pbm, x_segments=8, y_segments=6, size=0.5)
        bmesh.ops.scale(pbm, vec=Vector((sx, sy, 1.0)), verts=pbm.verts)
        _link_mesh(col, f"BG_Trench_Puddle_{idx}", pbm, mats["puddle"], loc=(px, py, -0.90), smooth=True)


def _build_revetment_and_duckboards(col: Any, mats: dict[str, Any]) -> None:
    """Weathered vertical log revetment posts (Y=2.4..5.2m) & slatted timber duckboards."""
    rng = random.Random(4719)
    posts = (
        (-1.95, 2.68, 1.38, 0.072), (-1.42, 2.74, 1.48, 0.068), (-0.98, 2.82, 1.32, 0.065),
        (-0.55, 2.98, 1.72, 0.076), (-0.08, 2.76, 1.24, 0.064), (0.38, 2.84, 1.36, 0.068),
        (0.85, 2.98, 1.74, 0.076), (1.34, 2.78, 1.44, 0.070), (1.88, 2.68, 1.50, 0.072),
        (-2.35, 3.85, 1.75, 0.082), (-1.25, 4.35, 1.65, 0.078), (-0.18, 4.85, 1.80, 0.084),
        (1.22, 4.45, 1.68, 0.080), (2.35, 4.95, 1.85, 0.086),
    )
    for idx, (px, py, h, rad) in enumerate(posts, start=1):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=rad * 1.08, radius2=rad * 0.92, depth=h)
        _link_mesh(col, f"BG_Trench_LogPost_{idx:02d}", bm, mats["timber"], (px, py, -0.92 + h * 0.5), (rng.uniform(-2.2, 2.2), rng.uniform(-2.2, 2.2), rng.uniform(0.0, 360.0)))

    for idx, (sy, sz) in enumerate(((2.62, -0.58), (2.76, -0.34)), start=1):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=18, radius1=0.055, radius2=0.052, depth=5.2)
        _link_mesh(col, f"BG_Trench_Stringer_{idx}", bm, mats["timber"], (0.0, sy, sz), (0.0, 90.0, 1.5))

    def _plank(name: str, dims: tuple[float, float, float], loc: tuple[float, float, float], rot: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.005, segments=2, affect="EDGES")
        _link_mesh(col, name, bm, mats["timber"], loc, rot, smooth=False)

    for r_idx, ry in enumerate((1.78, 2.26), start=1):
        _plank(f"BG_Duckboard_Runner_{r_idx}", (4.8, 0.07, 0.055), (0.05, ry, -0.89))
    for s_idx in range(16):
        _plank(f"BG_Duckboard_Slat_{s_idx + 1:02d}", (0.22, 0.66, 0.032), (-2.15 + s_idx * 0.295, 2.02 + rng.uniform(-0.02, 0.02), -0.845 + rng.uniform(-0.008, 0.008)), (rng.uniform(-1.2, 1.2), rng.uniform(-1.0, 1.0), rng.uniform(-2.0, 2.0)))


def _build_sandbags(col: Any, mats: dict[str, Any]) -> None:
    """15 smoothly sculpted organic burlap sandbags lining the trench parapet lip (Y=2.6..4.8m)."""
    rng = random.Random(76239)
    specs = (
        (-1.62, 2.74, -0.36, 8.0), (-1.08, 2.78, -0.34, -5.0), (-0.54, 2.72, -0.35, 4.0),
        (0.02, 2.76, -0.36, -6.0), (0.58, 2.74, -0.35, 7.0), (1.14, 2.80, -0.34, -4.0), (1.68, 2.76, -0.36, 9.0),
        (-1.32, 3.04, -0.22, -7.0), (-0.76, 3.08, -0.21, 5.0), (-0.20, 3.02, -0.22, -3.0),
        (0.36, 3.06, -0.21, 6.0), (0.94, 3.08, -0.22, -8.0), (1.46, 3.04, -0.23, 4.0),
        (-0.88, 4.35, -0.18, 12.0), (0.72, 4.58, -0.16, -10.0),
    )
    for idx, (bx, by, bz, yaw) in enumerate(specs, start=1):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        sx, sy, sz = 0.27 + rng.uniform(-0.015, 0.015), 0.145 + rng.uniform(-0.01, 0.01), 0.078
        for v in bm.verts:
            ux, uy, uz = v.co.x, v.co.y, v.co.z
            pinch = 1.0 - 0.24 * (ux * ux)
            sag = -0.14 * (1.0 - ux * ux) * max(0.0, uz) + 0.06 * math.sin(ux * 5.0 + idx)
            v.co = Vector((ux * sx, uy * sy * (0.92 + 0.14 * abs(ux)), (uz * pinch + sag) * sz))
        _link_mesh(col, f"BG_Trench_Sandbag_{idx:02d}", bm, mats["burlap"], (bx, by, bz), (rng.uniform(-3.0, 3.0), rng.uniform(-3.5, 3.5), yaw), smooth=True)


def _build_trench_lanterns_and_rain(col: Any, mats: dict[str, Any]) -> Any:
    """Two warm 2600K tactical trench lanterns (Y=2.9m, Z=0.58m) + 36 animated bullet-time rain droplets."""
    for idx, lx in enumerate((-0.55, 0.85), start=1):
        bm_arm = bmesh.new()
        bmesh.ops.create_cube(bm_arm, size=1.0)
        bmesh.ops.scale(bm_arm, vec=Vector((0.022, 0.12, 0.022)), verts=bm_arm.verts)
        _link_mesh(col, f"BG_Lantern_{idx}_Arm", bm_arm, mats["iron"], (lx, 2.94, 0.64), smooth=False)
        bm_cap = bmesh.new()
        bmesh.ops.create_cone(bm_cap, cap_ends=True, cap_tris=False, segments=20, radius1=0.056, radius2=0.020, depth=0.036)
        _link_mesh(col, f"BG_Lantern_{idx}_Hood", bm_cap, mats["iron"], (lx, 2.90, 0.635), smooth=True)
        bm_orb = bmesh.new()
        bmesh.ops.create_icosphere(bm_orb, subdivisions=3, radius=0.044)
        _link_mesh(col, f"BG_Lantern_{idx}_BokehOrb", bm_orb, mats["lantern_orb"], (lx, 2.90, 0.58), smooth=True)

    rng = random.Random(4747)
    bm_r = bmesh.new()
    for _ in range(36):
        px, py, pz, r = rng.uniform(-0.52, 0.62), rng.uniform(0.55, 2.10), rng.uniform(-0.28, 0.44), rng.uniform(0.0014, 0.0025)
        bmesh.ops.create_icosphere(bm_r, subdivisions=2, radius=1.0, matrix=Matrix.Translation((px, py, pz)) @ Matrix.Diagonal((r, r, r * 2.45, 1.0)))
    rain = _link_mesh(col, "BG_Rain_MistDroplets", bm_r, mats["raindrop"], smooth=True)
    rain.location = (0.0, 0.0, 0.0)
    rain.keyframe_insert(data_path="location", frame=1)
    rain.location = (0.014, 0.004, -0.062)
    rain.keyframe_insert(data_path="location", frame=C.TOTAL_FRAMES)
    return rain


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 112.0, specular_factor: float = 0.45,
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


def _create_sun(col: Any, name: str, rot_deg: tuple[float, float, float], energy: float = 5.2, angle_deg: float = 1.4, color: tuple[float, float, float] = (1.0, 0.92, 0.78)) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), color, math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(obj)
    return obj


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble 4K `forest_slope` HDRI, Rain-Wet Muddy Forest Trench 3D BG & warm/cool cinema lighting."""
    del mats
    world = _build_forest_world()
    coord_obj = local_roots.get("env") or local_roots.get("stage1") or next(iter(local_roots.values()), None)
    bg_mats = _build_trench_materials(coord_obj)

    _build_trench_terrain(col, bg_mats)
    _build_revetment_and_duckboards(col, bg_mats)
    _build_sandbags(col, bg_mats)
    rain = _build_trench_lanterns_and_rain(col, bg_mats)

    lights: dict[str, Any] = {
        "sun": _create_sun(col, "Light_Forest_Sun", (46.0, -28.0, -18.0), 5.2, 1.4, (1.0, 0.92, 0.78)),
        "key": _create_area_light(col, "Light_Hero_Key", (-0.38, -0.82, 0.88), (-0.02, 0.0, 0.0), 16.0, (1.0, 0.96, 0.89), 1.45, 115.0, 0.45),
        "rim": _create_area_light(col, "Light_Hero_Rim", (0.06, 0.84, 0.90), (0.02, 0.0, 0.01), 22.0, (0.68, 0.88, 0.96), 1.50, 105.0, 0.45),
        "fill": _create_area_light(col, "Light_Hero_BottomFill", (-0.06, -0.58, -0.74), (-0.03, 0.0, -0.02), 9.5, (0.76, 0.86, 0.84), 1.55, 120.0, 0.35),
        "gas_key": _create_area_light(col, "Light_GasBlock_Key", (0.28, -0.80, 0.86), (0.20, 0.0, 0.02), 20.0, (1.0, 0.94, 0.82), 1.45, 110.0, 0.45),
        "warm_rim": _create_area_light(col, "Light_Trench_WarmRim", (-0.22, 0.74, 0.48), (-0.05, 0.0, 0.0), 14.0, (1.0, 0.74, 0.42), 1.35, 108.0, 0.45),
    }
    print(f"[Env] Built 4K forest_slope HDRI + Rain-Wet Muddy Forest Trench BG + {len(lights)} cinema lights", flush=True)
    return {"world": world, "lights": lights, "bg_mats": bg_mats, "rain": rain}
