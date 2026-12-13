"""ak47_env.py — Moody Overcast Proving-Ground 4K HDRI, Muddy Trench Earth Mounds & Gnarled Timbers (<= 260 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector, noise as mnoise  # type: ignore[import-not-found]

import ak47_contract as C
import cc0_assets as cc0


def _build_forest_world() -> Any:
    """Real 4K 32-bit `forest_slope` .exr HDRI calibrated for moody overcast proving-ground bokeh & dark blued steel."""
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

    # Calibrated overcast IBL (0.72) preserves deep dark parkerized steel + crisp stainless contrast
    bg_ibl = _bg_branch(0.72, (0.0, 0.0, -118.0), (0.08, 0.12, 0.09, 1.0))
    bg_cam = _bg_branch(0.88, (-5.5, 0.0, -156.0), (0.04, 0.08, 0.05, 1.0), sat=1.08, val=0.72)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def _simple_mat(
    name: str, rgba: tuple[float, float, float, float], rough: float,
    met: float = 0.0, coat: float = 0.0, coat_rough: float = 0.06,
) -> Any:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, met
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, coat_rough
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
    """Gritty dark wet trench mud PBR, mud-soaked gnarled timber, dark rain puddles & soaked olive burlap."""
    mats: dict[str, Any] = {
        "mud": _pbr_mat("Mat_BG_WetMud", C.ASSET_IDS.get("pbr_mud", "brown_mud_leaves_01"), 0.85, 1.15, 0.78, (0.085, 0.060, 0.040, 1.0), 0.45, 0.16, (0.024, 0.016, 0.010, 1.0), 0.42, coord_obj),
        "timber": _pbr_mat("Mat_BG_TrenchTimber", C.ASSET_IDS.get("pbr_wood", "wood_plank_wall"), 1.05, 1.10, 0.82, (0.11, 0.075, 0.048, 1.0), 0.30, 0.22, (0.036, 0.025, 0.016, 1.0), 0.62, coord_obj),
        "puddle": _simple_mat("Mat_BG_RainPuddle", (0.010, 0.012, 0.010, 1.0), 0.04, coat=1.0, coat_rough=0.03),
    }

    # Dark mud-soaked olive-brown woven burlap sandbags (NEVER pale beige pillows)
    m_bag = _simple_mat("Mat_BG_BurlapSandbag", (0.046, 0.042, 0.028, 1.0), 0.86)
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


def _build_trench_terrain(col: Any, mats: dict[str, Any]) -> None:
    """Sculpted gritty dark muddy forest/trench earth mounds & organic earthen berms (Y=1.5..9.8m)."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=56, y_segments=38, size=1.0)
    for v in bm.verts:
        x, y = v.co.x * 6.0, 5.6 + v.co.y * 4.2  # spans Y = +1.4m .. +9.8m
        parapet = 0.72 * math.exp(-((y - 3.65) / 1.25) ** 2) * (0.82 + 0.30 * math.sin(x * 0.92 + 0.6))
        mound_l = 0.58 * math.exp(-(((x + 1.55) / 1.15) ** 2 + ((y - 4.45) / 1.35) ** 2))
        mound_r = 0.64 * math.exp(-(((x - 1.40) / 1.25) ** 2 + ((y - 4.85) / 1.45) ** 2))
        ridge = 0.92 / (1.0 + math.exp(-(y - 6.4) * 1.10))
        crag = 0.14 * mnoise.fractal(Vector((x * 0.65, y * 0.65, 1.3)), 0.85, 2.1, 4)
        v.co = Vector((x, y, -0.98 + parapet + mound_l + mound_r + ridge + crag))
    _link_mesh(col, "BG_Trench_MudMounds", bm, mats["mud"], smooth=True)

    for idx, (px, py, sx, sy) in enumerate(((-0.45, 2.02, 1.55, 0.42), (0.85, 2.24, 1.70, 0.36)), start=1):
        pbm = bmesh.new()
        bmesh.ops.create_grid(pbm, x_segments=8, y_segments=6, size=0.5)
        bmesh.ops.scale(pbm, vec=Vector((sx, sy, 1.0)), verts=pbm.verts)
        _link_mesh(col, f"BG_Trench_Puddle_{idx}", pbm, mats["puddle"], loc=(px, py, -0.92), smooth=True)


def _make_gnarled_log(col: Any, name: str, mat: Any, length: float, rad: float, seed: int, loc: tuple[float, float, float], rot_deg: tuple[float, float, float]) -> Any:
    """Organically displaced gnarled dark trench timber beam (ZERO smooth grey vertical cylinders)."""
    bm = bmesh.new()
    nu, nt = 20, 16
    off = Vector((seed * 2.13, seed * 3.71, seed * 1.49))
    rings: list[list[Any]] = []
    for iu in range(nu + 1):
        u = iu / float(nu)
        z = (u - 0.5) * length
        bend_x = 0.055 * math.sin(u * math.pi * 1.6 + seed) * length * 0.28
        bend_y = 0.042 * math.cos(u * math.pi * 1.3 - seed * 0.7) * length * 0.25
        taper = 1.08 - 0.22 * u
        ring: list[Any] = []
        for it in range(nt):
            th = 2.0 * math.pi * it / float(nt)
            p = Vector((math.cos(th), math.sin(th), u * 3.2)) + off
            bark = 1.0 + 0.16 * mnoise.fractal(p * 1.6, 0.85, 2.0, 3)
            r = rad * taper * bark
            ring.append(bm.verts.new((bend_x + r * math.cos(th), bend_y + r * math.sin(th), z)))
        rings.append(ring)
    for iu in range(nu):
        r0, r1 = rings[iu], rings[iu + 1]
        for it in range(nt):
            itn = (it + 1) % nt
            bm.faces.new((r0[it], r0[itn], r1[itn], r1[it])).smooth = True
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return _link_mesh(col, name, bm, mat, loc=loc, rot_deg=rot_deg, smooth=True)


def _build_gnarled_timbers_and_sandbags(col: Any, mats: dict[str, Any]) -> None:
    """Weathered gnarled dark timber retaining beams, crooked trench braces & low mud-soaked sandbags."""
    # Horizontal & angled gnarled dark timber revetment beams embedded in the mud berm (ZERO lamp posts!)
    beams = (
        ("BG_Timber_Beam_01", 3.6, 0.072, 11, (-0.55, 2.78, -0.44), ( 4.0,  87.0,  6.0)),
        ("BG_Timber_Beam_02", 3.4, 0.068, 22, ( 0.85, 2.92, -0.26), (-3.0,  93.0, -5.0)),
        ("BG_Timber_Beam_03", 2.8, 0.076, 33, (-1.10, 3.25, -0.14), ( 6.0,  84.0, 12.0)),
        ("BG_Timber_Brace_01", 1.55, 0.064, 44, (-1.62, 3.10, -0.28), (18.0, -16.0,  25.0)),
        ("BG_Timber_Brace_02", 1.48, 0.066, 55, ( 1.48, 3.22, -0.22), (16.0,  19.0, -20.0)),
        ("BG_Timber_Snag_01", 2.15, 0.088, 66, (-2.15, 4.75,  0.12), (11.0,  14.0,  40.0)),
        ("BG_Timber_Snag_02", 2.05, 0.084, 77, ( 2.05, 5.10,  0.16), (-9.0, -17.0, -35.0)),
    )
    for name, ln, rad, sd, loc, rot in beams:
        _make_gnarled_log(col, name, mats["timber"], ln, rad, sd, loc, rot)

    # 10 low dark mud-soaked burlap sandbags nestled deep in the earthen berm
    rng = random.Random(76239)
    bags = (
        (-1.55, 2.88, -0.42, 8.0), (-0.98, 2.94, -0.40, -5.0), (-0.42, 2.86, -0.41, 4.0),
        ( 0.16, 2.92, -0.42, -6.0), ( 0.74, 2.88, -0.40, 7.0), ( 1.32, 2.96, -0.41, -4.0),
        (-1.18, 3.24, -0.26, -7.0), (-0.54, 3.28, -0.25, 5.0), ( 0.34, 3.26, -0.26, 6.0), ( 1.02, 3.28, -0.27, -8.0),
    )
    for idx, (bx, by, bz, yaw) in enumerate(bags, start=1):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        sx, sy, sz = 0.27 + rng.uniform(-0.015, 0.015), 0.145 + rng.uniform(-0.01, 0.01), 0.076
        for v in bm.verts:
            ux, uy, uz = v.co.x, v.co.y, v.co.z
            pinch = 1.0 - 0.24 * (ux * ux)
            sag = -0.14 * (1.0 - ux * ux) * max(0.0, uz) + 0.06 * math.sin(ux * 5.0 + idx)
            v.co = Vector((ux * sx, uy * sy * (0.92 + 0.14 * abs(ux)), (uz * pinch + sag) * sz))
        _link_mesh(col, f"BG_Trench_Sandbag_{idx:02d}", bm, mats["burlap"], (bx, by, bz), (rng.uniform(-3.0, 3.0), rng.uniform(-3.5, 3.5), yaw), smooth=True)


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 112.0, specular_factor: float = 0.30,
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


def _create_sun(col: Any, name: str, rot_deg: tuple[float, float, float], energy: float = 2.6, angle_deg: float = 2.2, color: tuple[float, float, float] = (1.0, 0.94, 0.84)) -> Any:
    ld = bpy.data.lights.new(name, type="SUN")
    ld.energy, ld.color, ld.angle = float(energy), color, math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(obj)
    return obj


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble moody overcast 4K HDRI, muddy trench earth mounds, gnarled timbers & balanced raking cinema lights."""
    del mats
    world = _build_forest_world()
    coord_obj = local_roots.get("env") or local_roots.get("stage1") or next(iter(local_roots.values()), None)
    bg_mats = _build_trench_materials(coord_obj)

    _build_trench_terrain(col, bg_mats)
    _build_gnarled_timbers_and_sandbags(col, bg_mats)

    lights: dict[str, Any] = {
        "sun": _create_sun(col, "Light_Forest_Sun", (52.0, -34.0, -22.0), 2.6, 2.2, (1.0, 0.94, 0.84)),
        "key": _create_area_light(col, "Light_Hero_Key", (-0.42, -0.88, 0.58), (-0.02, 0.0, -0.01), 10.5, (1.0, 0.96, 0.90), 1.35, 110.0, 0.28),
        "rim": _create_area_light(col, "Light_Hero_Rim", (0.06, 0.84, 0.88), (0.02, 0.0, 0.01), 14.5, (0.72, 0.88, 0.96), 1.45, 102.0, 0.34),
        "fill": _create_area_light(col, "Light_Hero_BottomFill", (-0.06, -0.62, -0.76), (-0.03, 0.0, -0.02), 3.2, (0.76, 0.86, 0.86), 1.50, 120.0, 0.20),
        "gas_key": _create_area_light(col, "Light_GasBlock_Key", (0.26, -0.84, 0.62), (0.20, 0.0, 0.015), 2.0, (1.0, 0.95, 0.86), 1.30, 105.0, 0.14),
        "warm_rim": _create_area_light(col, "Light_Trench_WarmRim", (-0.22, 0.76, 0.46), (-0.05, 0.0, 0.0), 7.5, (1.0, 0.78, 0.48), 1.30, 105.0, 0.28),
    }
    print(f"[Env] Built 4K forest_slope HDRI + Gritty Muddy Trench Earth Mounds/Gnarled Timbers + {len(lights)} lights", flush=True)
    return {"world": world, "lights": lights, "bg_mats": bg_mats}
