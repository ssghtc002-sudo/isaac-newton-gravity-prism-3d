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
    bg_cam = _bg_branch(0.94, (-3.5, 0.0, 202.0), (0.20, 0.17, 0.12, 1.0), sat=1.14, val=0.84)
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


def _build_ground_pbr(asset_id: str) -> Any:
    """Seamless planar-UV tangent-space 2K autumn dirt/leaves PBR with warm ochre grade & macro variation."""
    try:
        maps = cc0.fetch_polyhaven_pbr(asset_id, res="2k")
        mat = cc0.build_pbr_material("Mat_BG_AutumnEarth", maps, scale=1.0, box_projection=False, normal_strength=0.85, roughness_mult=0.96, tint_rgba=(0.48, 0.36, 0.24, 1.0))
        nt, bsdf = mat.node_tree, next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bc = bsdf.inputs["Base Color"]
        if bc.is_linked:
            src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
            tc, ns, mr, mx = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMix"))
            ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 0.28, 4.0
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.25, 0.78
            mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.74, 1.18
            mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
            for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mr.inputs["Value"]), (src, mx.inputs[6]), (mr.outputs["Result"], mx.inputs[7]), (mx.outputs[2], bc)):
                nt.links.new(a, b)
        return mat
    except Exception:  # noqa: BLE001
        return _simple_mat("Mat_BG_AutumnEarth", (0.068, 0.046, 0.028, 1.0), 0.90)


def _build_vertical_leg_wood(asset_id: str, coord_obj: Any) -> Any:
    """Weathered vertical-grain walnut post PBR (90deg rotated box-projected wood + luminance Bump, ZERO stripes)."""
    try:
        maps = cc0.fetch_polyhaven_pbr(asset_id, res="2k")
        mat = cc0.build_pbr_material("Mat_BG_BenchLegWood", {k: v for k, v in maps.items() if k != "normal"}, scale=0.38, box_projection=True, box_blend=0.30, roughness_mult=1.10, tint_rgba=(0.14, 0.092, 0.056, 1.0), coord_object=coord_obj)
        nt = mat.node_tree
        mp = next((n for n in nt.nodes if n.type == "MAPPING"), None)
        if mp is not None:
            mp.inputs["Rotation"].default_value = (0.0, math.pi * 0.5, 0.0)
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        alb_tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and "diff" in n.image.name.lower()), None)
        if alb_tex is not None:
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.30, 0.0020
            nt.links.new(alb_tex.outputs["Color"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
        return mat
    except Exception:  # noqa: BLE001
        return _simple_mat("Mat_BG_BenchLegWood", (0.036, 0.022, 0.013, 1.0), 0.84)


def _build_range_materials(coord_obj: Any) -> dict[str, Any]:
    """2K Poly Haven PBR dark walnut bench, weathered vertical timber legs, seamless autumn earth, orange clays & pollen."""
    wood_id, ground_id = C.ASSET_IDS.get("pbr_wood", "wood_plank_wall"), C.ASSET_IDS.get("pbr_ground", "brown_mud_leaves_01")
    mats: dict[str, Any] = {
        "bench_walnut": _pbr_mat("Mat_BG_BenchWalnut", wood_id, 1.35, 0.78, 1.08, (0.11, 0.070, 0.040, 1.0), (0.036, 0.022, 0.013, 1.0), 0.80, coord_obj),
        "bench_leg_wood": _build_vertical_leg_wood(wood_id, coord_obj),
        "range_timber": _pbr_mat("Mat_BG_RangeTimber", wood_id, 0.42, 0.62, 1.18, (0.062, 0.046, 0.032, 1.0), (0.026, 0.019, 0.013, 1.0), 0.90, coord_obj),
        "autumn_ground": _build_ground_pbr(ground_id),
        "iron": _simple_mat("Mat_BG_RangeIron", (0.028, 0.030, 0.032, 1.0), 0.50, met=0.84),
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
    """One continuous seamless 2K autumn range floor (`X=[-8..+24], Y=[-12..+18], Z=-1.33m`) + grounded walnut bench."""
    bm_g = bmesh.new()
    bmesh.ops.create_grid(bm_g, x_segments=64, y_segments=60, size=1.0)
    uv_lay = bm_g.loops.layers.uv.new("UVMap")
    for v in bm_g.verts:
        x, y = 8.0 + v.co.x * 16.0, 3.0 + v.co.y * 15.0  # X=[-8..+24], Y=[-12..+18]
        berm = 1.12 * C.smoothstep(4.6, 15.0, y)
        flat_zone = 1.0 - 0.85 * math.exp(-(((x - 2.3) / 1.8) ** 2 + ((y - 0.05) / 1.4) ** 2))
        undul = (0.024 * math.sin(x * 0.7 + y * 0.55) + 0.012 * math.cos(x * 1.7 - y * 1.3)) * flat_zone
        v.co = Vector((x, y, C.FLOOR_Z + berm + undul))
    for f in bm_g.faces:
        if f.normal.z < 0.0:
            f.normal_flip()
        for lp in f.loops:
            lp[uv_lay].uv = (lp.vert.co.x * 0.42, lp.vert.co.y * 0.42)
    _link_mesh(col, "BG_AutumnRange_Earth", bm_g, mats["autumn_ground"], smooth=True)

    # Dark walnut firing-line bench spans X=[-2.35..+1.18m] (Beats 1-3 max visible X=+1.12m -> 100% untouched; clears Beat-4 ragdoll line!)
    by, bx = 0.75, -0.585
    _add_beveled_beam(col, "BG_Bench_FrontRestRail", (3.48, 0.11, 0.048), (bx, 1.28 + by, -0.244), mats["bench_walnut"], bevel=0.006)
    for idx, (py, pz) in enumerate(((1.56, -0.315), (1.84, -0.320), (2.14, -0.325), (2.46, -0.332)), start=1):
        _add_beveled_beam(col, f"BG_Bench_TopPlank_{idx}", (3.53, 0.255, 0.054), (bx, py + by, pz), mats["bench_walnut"], bevel=0.006)
    _add_beveled_beam(col, "BG_Bench_FrontApron", (3.48, 0.075, 0.105), (bx, 1.38 + by, -0.398), mats["bench_walnut"], bevel=0.005)
    _add_beveled_beam(col, "BG_Bench_BackRail", (3.53, 0.085, 0.095), (bx, 2.70 + by, -0.402), mats["bench_walnut"], bevel=0.005)

    leg_mat = mats["bench_leg_wood"]
    for idx, lx in enumerate((-1.55, -0.45, 0.65, 1.08), start=1):
        _add_beveled_beam(col, f"BG_Bench_LegF_{idx}", (0.095, 0.095, 1.06), (lx, 1.44 + by, -0.87), leg_mat, bevel=0.006)
        _add_beveled_beam(col, f"BG_Bench_LegB_{idx}", (0.095, 0.095, 1.06), (lx, 2.58 + by, -0.87), leg_mat, bevel=0.006)
        _add_beveled_beam(col, f"BG_Bench_Bracket_{idx}", (0.115, 0.125, 0.022), (lx, 1.38 + by, -0.345), mats["iron"], bevel=0.002)


def _build_range_posts_and_clays(col: Any, mats: dict[str, Any]) -> None:
    """Sparse distant darkened timber range markers (Y=8.4..10.4m, zero picket-fence clutter) + 2 orange clays."""
    rng = random.Random(1200)
    posts = (
        (-2.35, 8.40, 1.38, 0.056),
        (3.45, 9.20, 1.44, 0.058),
        (0.42, 10.45, 1.28, 0.054),
    )
    for idx, (px, py, h, rad) in enumerate(posts, start=1):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=rad * 1.06, radius2=rad * 0.90, depth=h)
        tilt = (rng.uniform(-2.4, 2.4), rng.uniform(-2.4, 2.4), rng.uniform(0.0, 360.0))
        _link_mesh(col, f"BG_Range_TargetPost_{idx:02d}", bm, mats["range_timber"], (px, py, -0.96 + h * 0.5), tilt)

    # Subtle low distant rail tucked well below hero horizon
    _add_beveled_beam(col, "BG_Range_CrossRail_Far", (4.6, 0.055, 0.075), (1.35, 9.80, -0.52), mats["range_timber"], (0.0, 0.0, -1.2))

    # Clay-trap timber stanchion pushed into deep bokeh at Y = +8.80m (well outside pellet flight corridor)
    trap_x, trap_y, shelf_z = 2.15, 8.80, 0.84
    _add_beveled_beam(col, "BG_ClayTrap_Post", (0.095, 0.095, 1.78), (trap_x, trap_y, shelf_z - 0.89), mats["range_timber"], (0.0, 0.0, 4.0))
    _add_beveled_beam(col, "BG_ClayTrap_Shelf", (0.44, 0.22, 0.038), (trap_x, trap_y, shelf_z), mats["range_timber"], (0.0, 0.0, 4.0))
    _add_beveled_beam(col, "BG_ClayTrap_Backstop", (0.38, 0.022, 0.09), (trap_x, trap_y + 0.088, shelf_z + 0.060), mats["iron"], (0.0, 0.0, 4.0), bevel=0.003)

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
        "muzzle_key": _create_area_light(col, "Light_Autumn_MuzzleKey", (0.72, -0.88, 0.72), (0.76, 0.0, 0.0), 16.0, (0.94, 0.96, 1.0), 1.45, 108.0, 0.30),
        "muzzle_rim": _create_area_light(col, "Light_Autumn_MuzzleRim", (0.86, 0.88, 0.62), (0.74, 0.0, 0.0), 18.0, (0.70, 0.84, 1.0), 1.40, 102.0, 0.34),
    }
    print(f"[Env] Built 4K autumn_field HDRI + Golden Autumn Range BG + {len(lights)} cinema lights", flush=True)
    return {"world": world, "lights": lights, "bg_mats": bg_mats, "pollen": pollen}
