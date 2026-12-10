"""sniper_env.py — Episode #3 High-Altitude Alpine 4K HDRI, Granite Outcrop, Tactical Sandbag & Lighting (<= 300 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import sniper_contract as C


def _wire_hdri_branch(
    nt: Any, exr_img: Any, strength: float, rot_deg: tuple[float, float, float],
    fallback: tuple[float, float, float, float], sat: float | None = None, val: float | None = None,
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
    if sat is not None or val is not None:
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.50, (1.0 if sat is None else sat), (1.0 if val is None else val)
        nt.links.new(col_out, hsv.inputs["Color"])
        col_out = hsv.outputs["Color"]
    nt.links.new(col_out, bg.inputs["Color"])
    return bg


def _build_alpine_sky_world() -> Any:
    """Real 4K `.exr` `alps_field` sky: IBL reflections (1.46) + dramatic Alpine peaks backdrop (1.06)."""
    world = bpy.data.worlds.new("Sniper_AlpineSkyWorld")
    bpy.context.scene.world = world
    if getattr(world, "node_tree", None) is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    exr_img = None
    for asset_id, res in ((C.ASSET_IDS.get("hdri_sky", "alps_field"), "4k"), ("kloppenheim_06_puresky", "2k")):
        try:
            exr_img = bpy.data.images.load(str(cc0.fetch_polyhaven_hdri(asset_id, res=res, fmt="exr")), check_existing=True)
            break
        except Exception:  # noqa: BLE001
            continue
    out, lp, mix_sh = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    bg_ibl = _wire_hdri_branch(nt, exr_img, 1.46, (0.0, 0.0, -105.0), (0.28, 0.56, 0.94, 1.0))
    # Camera rays: pitch +12.5 deg upward & frame towering Alpine peaks + dark evergreen forest behind +Y
    bg_cam = _wire_hdri_branch(nt, exr_img, 1.06, (12.5, 0.0, 128.0), (0.22, 0.46, 0.84, 1.0), sat=1.14, val=0.96)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world

def _simple_mat(name: str, rgba: tuple[float, float, float, float], rough: float, met: float = 0.0, emit: float = 0.0, coat: float = 0.0) -> Any:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = rgba, rough, met
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emit > 0.0:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = rgba, emit
    return m

def _rebind_generated_box(mat: Any, scale_xyz: tuple[float, float, float]) -> None:
    """Bind PBR mapping to `Generated` coords for zero-stretch triplanar `box_projection=True`."""
    nt = mat.node_tree
    tc = next((n for n in nt.nodes if n.type == "TEX_COORD"), None)
    mp = next((n for n in nt.nodes if n.type == "MAPPING"), None)
    if tc is not None and mp is not None:
        for lnk in list(mp.inputs["Vector"].links):
            nt.links.remove(lnk)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = scale_xyz

def _build_canvas_bag_mat() -> Any:
    """Dark matte tactical olive-charcoal Cordura nylon weave for sniper shooting sandbag rest."""
    m = bpy.data.materials.new("Mat_Alpine_TacticalBag")
    m.use_nodes = True
    nt, bsdf = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    tc, mp, wv = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise")
    mp.inputs["Scale"].default_value = (180.0, 180.0, 180.0)
    wv.inputs["Scale"].default_value, wv.inputs["Detail"].default_value, wv.inputs["Roughness"].default_value = 4.2, 8.0, 0.72
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    mc = nt.nodes.new("ShaderNodeMix")
    mc.data_type = "RGBA"
    mc.inputs[6].default_value, mc.inputs[7].default_value = (0.015, 0.018, 0.013, 1.0), (0.032, 0.038, 0.026, 1.0)
    nt.links.new(wv.outputs["Fac"], mc.inputs[0])
    nt.links.new(mc.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.08
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.24, 0.0010
    nt.links.new(wv.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def _build_alpine_bg_materials(root_obj: Any) -> dict[str, Any]:
    """Real 2K PBR `aerial_rocks_04` granite (`Generated` box projection), dark Cordura bag & far gong shaders."""
    bg: dict[str, Any] = {}
    for key, asset, mname, sc, nstr, rmult, tint, fb, gen_sc in (
        ("granite", C.ASSET_IDS.get("pbr_rock", "aerial_rocks_04"), "Mat_Alpine_GraniteOutcrop", 1.0, 0.92, 0.94,
         (0.16, 0.18, 0.21, 1.0), (0.045, 0.050, 0.058, 1.0), (3.4, 2.4, 1.0)),
        ("timber", "wood_plank_wall", "Mat_Alpine_GongTimber", 2.0, 0.70, 1.05,
         (0.42, 0.32, 0.22, 1.0), (0.12, 0.08, 0.05, 1.0), None),
    ):
        try:
            mat = cc0.build_pbr_material(
                mname, cc0.fetch_polyhaven_pbr(asset, res="2k"), scale=sc, box_projection=True, box_blend=0.35,
                normal_strength=nstr, roughness_mult=rmult, tint_rgba=tint, coord_object=(None if gen_sc else root_obj),
            )
            if gen_sc is not None:
                _rebind_generated_box(mat, gen_sc)
            bg[key] = mat
        except Exception:  # noqa: BLE001
            bg[key] = _simple_mat(mname, fb, 0.84)
    bg["tactical_bag"] = _build_canvas_bag_mat()
    for k, mn, rgba, r, met, emit, coat in (
        ("gong_chain", "Mat_Alpine_GongChain", (0.035, 0.040, 0.048, 1.0), 0.42, 0.88, 0.0, 0.0),
        ("gong_orange", "Mat_Alpine_GongOrange", (0.85, 0.22, 0.03, 1.0), 0.48, 0.30, 0.0, 0.0),
        ("gong_white", "Mat_Alpine_GongWhite", (0.88, 0.90, 0.92, 1.0), 0.44, 0.25, 0.0, 0.0),
        ("snow_mote", "Mat_Alpine_SnowMote", (0.88, 0.95, 1.0, 1.0), 0.10, 0.0, 1.55, 0.90),
    ):
        bg[k] = _simple_mat(mn, rgba, r, met=met, emit=emit, coat=coat)
    return bg

def _link_bg_mesh(col: Any, name: str, bm: Any, mat: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), rot_z: float = 0.0, shadow: bool = False) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler, obj.visible_shadow = Vector(loc), (0.0, 0.0, math.radians(rot_z)), shadow
    col.objects.link(obj)
    return obj


def _build_granite_outcrop(col: Any, mat: Any) -> Any:
    """Organic weathered dark granite perch (`Z=-0.172..-0.35m`, fills lower frame cleanly with ZERO cliff drop)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        x, y = nx * 1.55 + 0.12, ny * 0.95 + 0.10
        plateau = 1.0 - 0.26 * min(1.0, (nx * nx + ny * ny) ** 1.3)
        crag = 0.013 * math.sin(6.5 * nx + 4.2 * ny) * math.cos(5.1 * ny - 3.7 * nx) + 0.007 * math.cos(12.0 * nx - 9.0 * ny)
        z = (-0.265 + 0.094 * (nz ** 0.52) * plateau + crag * (0.4 + 0.6 * nz)) if nz >= 0.0 else (-0.265 + 0.105 * nz)
        v.co = Vector((x, y, min(-0.170, z)))
    outcrop = _link_bg_mesh(col, "BG_Alpine_GraniteOutcrop", bm, mat, shadow=True)
    rng = random.Random(3052)
    for idx, (bx, by, bz, rx, ry, rz) in enumerate((
        (-0.82, 0.36, -0.235, 0.24, 0.19, 0.090), (0.72, 0.44, -0.240, 0.28, 0.21, 0.100),
        (-0.22, 0.78, -0.250, 0.32, 0.24, 0.110), (0.38, 0.82, -0.255, 0.30, 0.22, 0.105),
    ), start=1):
        bm_r = bmesh.new()
        bmesh.ops.create_icosphere(bm_r, subdivisions=3, radius=1.0)
        for v in bm_r.verts:
            c = 1.0 + 0.18 * math.sin(3.6 * v.co.x + idx) * math.cos(3.1 * v.co.y - idx)
            v.co = Vector((v.co.x * rx * c, v.co.y * ry * c, v.co.z * rz * c))
        _link_bg_mesh(col, f"BG_Alpine_OutcropStone_{idx}", bm_r, mat, (bx, by, bz), rng.uniform(0.0, 360.0), shadow=True)
    return outcrop


def _build_shooting_sandbags(col: Any, mat: Any) -> list[Any]:
    """Squared dark Cordura tactical shooting sandbag cradling M40 forend flush (`Z=-0.174..-0.040m`)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=8, use_grid_fill=True)
    sx, sy, sz = 0.165, 0.115, 0.134
    for v in bm.verts:
        nx, ny, nz = v.co.x * 2.0, v.co.y * 2.0, v.co.z * 2.0  # [-1, +1]
        # Gravity-bulged rectangular Cordura block with soft beveled corners & top U-saddle for M40 forend
        bulge = 1.0 + 0.12 * (1.0 - nz * nz) - 0.08 * (nx * nx * ny * ny)
        px = nx * (sx * 0.5) * bulge
        py = ny * (sy * 0.5) * bulge
        pz = nz * (sz * 0.5)
        if nz > 0.2:
            # Top U-channel dips cleanly at Y=0 to Z=-0.044m hugging the M40 forend underside flush
            saddle = 0.014 * math.exp(-((ny * 2.4) ** 2)) * ((nz - 0.2) / 0.8)
            pz -= saddle
        crease = 0.0018 * math.sin(10.0 * nx + 7.0 * ny) * math.cos(8.0 * nz)
        v.co = Vector((px + crease, py + crease, pz))
    bag = _link_bg_mesh(col, "BG_Tactical_FrontBag", bm, mat, (0.115, 0.0, -0.107), shadow=True)
    return [bag]


def _build_ballistic_gong(col: Any, bg: dict[str, Any]) -> None:
    """Far-downrange subtle steel ballistic gong silhouette (`X=+14.0m, Y=+9.0m`, along `+X` line of fire)."""
    gx, gy, gz, yaw = 14.0, 9.0, -0.75, -32.0
    base, rot_m = Vector((gx, gy, gz)), Matrix.Rotation(math.radians(yaw), 4, "Z")
    for name, sz, off, mk in (
        ("BG_Gong_PostL", (0.075, 0.075, 1.32), (-0.42, 0.0, 0.66), "timber"),
        ("BG_Gong_PostR", (0.075, 0.075, 1.32), (0.42, 0.0, 0.66), "timber"),
        ("BG_Gong_Beam", (0.98, 0.080, 0.080), (0.0, 0.0, 1.24), "timber"),
        ("BG_Gong_ChainL", (0.018, 0.018, 0.34), (-0.14, 0.0, 1.05), "gong_chain"),
        ("BG_Gong_ChainR", (0.018, 0.018, 0.34), (0.14, 0.0, 1.05), "gong_chain"),
    ):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(sz), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(sz) * 0.08, segments=2, affect="EDGES")
        _link_bg_mesh(col, name, bm, bg[mk], tuple(base + (rot_m @ Vector(off))), yaw)
    plate_pos = base + (rot_m @ Vector((0.0, 0.0, 0.78)))
    for sfx, rad, dep, y_off, mk in (("OuterOrange", 0.25, 0.022, 0.0, "gong_orange"), ("InnerWhite", 0.17, 0.026, -0.004, "gong_white"), ("BullOrange", 0.055, 0.029, -0.007, "gong_orange")):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=rad, radius2=rad, depth=dep, matrix=Matrix.Rotation(math.radians(90.0), 4, "X"))
        _link_bg_mesh(col, f"BG_Gong_{sfx}", bm, bg[mk], tuple(plate_pos + (rot_m @ Vector((0.0, y_off, 0.0)))), yaw)


def _build_alpine_snow_motes(col: Any, mat: Any) -> Any:
    """34 crisp floating sunlit alpine snow/ice crystal motes drifting softly (`Y = +0.5..+2.2m`)."""
    rng, bm = random.Random(3050), bmesh.new()
    for _ in range(34):
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.0009, 0.0019), matrix=Matrix.Translation((rng.uniform(-0.45, 1.65), rng.uniform(0.50, 2.20), rng.uniform(-0.18, 0.36))))
    obj = _link_bg_mesh(col, "BG_Alpine_SnowMotes", bm, mat)
    for f, pos in ((1, (0.0, 0.0, 0.0)), (C.TOTAL_FRAMES, (0.048, 0.018, -0.032))):
        obj.location = pos
        obj.keyframe_insert(data_path="location", frame=f)
    return obj


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 108.0, specular_factor: float = 0.45,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = float(specular_factor)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    return obj


def _animate_tracking_light(obj: Any, x_off: float, y_pos: float, z_pos: float) -> None:
    """Glide barrel-to-flight key/rim smoothly with `.50` bullet from rifling throat to alpine flight."""
    for f in sorted({*range(1, C.TOTAL_FRAMES + 1, 24), C.TOTAL_FRAMES}):
        tx = max(0.08, C.bullet_pose(f)[0])
        obj.location = Vector((tx + x_off, y_pos, z_pos))
        obj.rotation_euler = (Vector((tx, 0.0, 0.0)) - obj.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        obj.keyframe_insert(data_path="location", frame=f)
        obj.keyframe_insert(data_path="rotation_euler", frame=f)


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble 4K `alps_field` HDRI, granite outcrop perch, tactical sandbag rest, far gong & alpine lighting."""
    del mats
    world = _build_alpine_sky_world()
    root_bg = next(iter(local_roots.values()), None) if isinstance(local_roots, dict) else None
    bg_mats = _build_alpine_bg_materials(root_bg)
    ridge = _build_granite_outcrop(col, bg_mats["granite"])
    bags = _build_shooting_sandbags(col, bg_mats["tactical_bag"])
    _build_ballistic_gong(col, bg_mats)
    motes = _build_alpine_snow_motes(col, bg_mats["snow_mote"])

    sun_d = bpy.data.lights.new("Light_Alpine_Sun", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 6.8, (1.0, 0.96, 0.88), math.radians(0.9)
    sun_obj = bpy.data.objects.new("Light_Alpine_Sun", sun_d)
    sun_obj.rotation_euler = tuple(math.radians(a) for a in (38.0, -28.0, -20.0))
    col.objects.link(sun_obj)

    lights: dict[str, Any] = {
        "sun": sun_obj,
        "snow_bounce": _create_area_light(col, "Light_Alpine_SnowBounce", (-0.05, -0.62, -0.78), (0.05, 0.0, -0.02), 13.5, (0.88, 0.94, 1.0), 1.75, 118.0, 0.32),
        "sky_rim": _create_area_light(col, "Light_Alpine_SkyRim", (-0.12, 0.82, 0.94), (-0.08, 0.0, 0.0), 25.0, (0.60, 0.84, 1.0), 1.60, 104.0, 0.58),
        "hero_key": _create_area_light(col, "Light_Alpine_HeroKey", (-0.42, -0.84, 0.92), (-0.12, 0.0, 0.0), 16.5, (1.0, 0.97, 0.92), 1.55, 112.0, 0.42),
        "track_key": _create_area_light(col, "Light_Alpine_TrackKey", (0.20, -0.86, 0.92), (0.08, 0.0, 0.0), 22.0, (1.0, 0.96, 0.90), 1.50, 110.0, 0.48),
        "track_rim": _create_area_light(col, "Light_Alpine_TrackRim", (0.22, 0.84, 0.90), (0.08, 0.0, 0.0), 26.0, (0.60, 0.84, 1.0), 1.45, 102.0, 0.60),
    }
    _animate_tracking_light(lights["track_key"], x_off=0.14, y_pos=-0.86, z_pos=0.92)
    _animate_tracking_light(lights["track_rim"], x_off=0.16, y_pos=0.84, z_pos=0.90)
    print(f"[Env] Built 4K Alps HDRI + granite outcrop + Cordura bag + far gong + {len(lights)} lights", flush=True)
    return {"world": world, "lights": lights, "ridge": ridge, "bags": bags, "motes": motes, "bg_mats": bg_mats}
