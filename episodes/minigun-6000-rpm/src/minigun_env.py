"""minigun_env.py — Golden Sunset Helicopter Gunship Doorway 4K HDRI, PBR Set & Cinema Lighting (<= 300 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import minigun_contract as C
import studio_animation as SA


def _wire_env_bg(
    nt: Any, exr_img: Any, strength: float, rot_deg: tuple[float, float, float],
    fallback: tuple[float, float, float, float], sat: float | None = None, val: float | None = None,
) -> Any:
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = float(strength)
    if exr_img is None:
        bg.inputs["Color"].default_value = fallback
        return bg
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = tuple(math.radians(a) for a in rot_deg)
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = exr_img
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    col_out = env.outputs["Color"]
    if sat is not None or val is not None:
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Hue"].default_value = 0.50
        hsv.inputs["Saturation"].default_value = 1.0 if sat is None else float(sat)
        hsv.inputs["Value"].default_value = 1.0 if val is None else float(val)
        nt.links.new(col_out, hsv.inputs["Color"])
        col_out = hsv.outputs["Color"]
    nt.links.new(col_out, bg.inputs["Color"])
    return bg


def _build_sunset_world() -> Any:
    """Real 4K 32-bit `industrial_sunset_02` .exr HDRI for golden-hour IBL & sunset-over-clouds camera sky."""
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Minigun_SunsetSkyWorld")
    scene.world = world
    if getattr(world, "node_tree", None) is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    exr_img = None
    for hid, res in ((C.ASSET_IDS["hdri_sky"], "4k"), ("kloppenheim_06_puresky", "2k")):
        try:
            exr_img = bpy.data.images.load(str(cc0.fetch_polyhaven_hdri(hid, res=res, fmt="exr")), check_existing=True)
            break
        except Exception:  # noqa: BLE001
            exr_img = None

    out = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    # Branch 1 (IBL): golden sunset gold + deep twilight-blue reflections; Branch 2 (Camera): sunset clouds behind +Y
    bg_hdri = _wire_env_bg(nt, exr_img, 1.45, (0.0, 0.0, -118.0), (0.62, 0.44, 0.34, 1.0))
    bg_cam = _wire_env_bg(nt, exr_img, 1.05, (-8.0, 0.0, -140.0), (0.48, 0.32, 0.24, 1.0), sat=1.18, val=0.92)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_hdri.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def _simple_mat(
    name: str, col4: tuple[float, float, float, float], rough: float, met: float = 0.0, emit: float = 0.0
) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = col4, rough
    bsdf.inputs["Metallic"].default_value = met
    if emit > 0.0:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = col4, emit
    return mat


def _build_bg_materials(bg_root: Any) -> dict[str, Any]:
    bmats: dict[str, Any] = {}
    try:
        m_maps = cc0.fetch_polyhaven_pbr(C.ASSET_IDS["pbr_metal"], res="2k")
        specs = (
            ("bulkhead", "Mat_Heli_OliveBulkhead", 1.8, 0.95, 1.08, (0.05, 0.065, 0.048, 1.0), 0.65),
            ("steel", "Mat_Heli_PintleSteel", 3.2, 0.85, 0.92, (0.024, 0.028, 0.034, 1.0), 0.88),
        )
        for key, mname, sc, nstr, rmult, tint, met in specs:
            m = cc0.build_pbr_material(
                mname, m_maps, scale=sc, box_projection=True, box_blend=0.25,
                normal_strength=nstr, roughness_mult=rmult, tint_rgba=tint, coord_object=bg_root,
            )
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                for lk in list(bsdf.inputs["Metallic"].links):
                    m.node_tree.links.remove(lk)
                bsdf.inputs["Metallic"].default_value = met
            bmats[key] = m
    except Exception:  # noqa: BLE001
        bmats["bulkhead"] = _simple_mat("Mat_Heli_OliveBulkhead", (0.05, 0.065, 0.048, 1.0), 0.48, met=0.65)
        bmats["steel"] = _simple_mat("Mat_Heli_PintleSteel", (0.024, 0.028, 0.034, 1.0), 0.42, met=0.88)

    bmats["rivet"] = _simple_mat("Mat_Heli_RivetAlum", (0.14, 0.16, 0.14, 1.0), 0.34, met=0.86)
    bmats["rubber_deck"] = _simple_mat("Mat_Heli_AntiSkidDeck", (0.014, 0.017, 0.020, 1.0), 0.92)
    bmats["perf_dark"] = _simple_mat("Mat_Heli_PerfSlotDark", (0.008, 0.009, 0.012, 1.0), 0.88)
    bmats["ind_amber"] = _simple_mat("Mat_Heli_AmberIndicator", (1.0, 0.34, 0.05, 1.0), 0.14, emit=12.0)
    bmats["ind_emerald"] = _simple_mat("Mat_Heli_EmeraldNavOrb", (0.10, 0.95, 0.42, 1.0), 0.14, emit=10.5)
    bmats["mote"] = _simple_mat("Mat_Heli_SunsetMote", (1.0, 0.78, 0.38, 1.0), 0.20, emit=2.4)
    return bmats


def _link_bg_mesh(col: Any, name: str, me: Any, loc: tuple[float, float, float], rot_deg: tuple[float, float, float]) -> Any:
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler = Vector(loc), tuple(math.radians(a) for a in rot_deg)
    obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def _make_box(
    col: Any, name: str, size: tuple[float, float, float], loc: tuple[float, float, float],
    mat: Any, rot_xyz_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), bevel: float = 0.008,
) -> Any:
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES")
    bm.to_mesh(me)
    bm.free()
    return _link_bg_mesh(col, name, me, loc, rot_xyz_deg)


def _make_cyl(
    col: Any, name: str, radius: float, depth: float, loc: tuple[float, float, float],
    mat: Any, rot_xyz_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), segs: int = 24,
) -> Any:
    me = bpy.data.meshes.new(name)
    me.materials.append(mat)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return _link_bg_mesh(col, name, me, loc, rot_xyz_deg)


def _build_rivet_strips(col: Any, mat: Any) -> Any:
    """Batched 3D aircraft aluminum rivets along upper doorway lintel & side jamb flanges."""
    me = bpy.data.meshes.new("BG_Heli_DoorwayRivets")
    me.materials.append(mat)
    bm = bmesh.new()
    pts = [(-2.62 + i * 0.21, 1.72, z) for i in range(18) for z in (1.00, 1.18)]
    pts += [(x, 1.72, -0.78 + i * 0.175) for i in range(11) for x in (-2.62, 0.88)]
    for pt in pts:
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.011, matrix=Matrix.Translation(pt))
    bm.to_mesh(me)
    bm.free()
    return _link_bg_mesh(col, "BG_Heli_DoorwayRivets", me, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))


def _build_pintle_and_feed_tray(col: Any, bmats: dict[str, Any]) -> None:
    """Heavy steel pintle stanchion & curved perforated ammo feed tray (Z=-0.35..-0.85, Y=+0.45..+1.8m)."""
    _make_cyl(col, "BG_Pintle_Post", 0.048, 0.48, (-0.06, 0.62, -0.61), bmats["steel"], segs=28)
    _make_cyl(col, "BG_Pintle_SwivelCollar", 0.068, 0.055, (-0.06, 0.62, -0.38), bmats["steel"], segs=28)
    _make_cyl(col, "BG_Pintle_DeckFlange", 0.135, 0.036, (-0.06, 0.62, -0.84), bmats["steel"], segs=8)
    _make_box(col, "BG_Pintle_AftBrace", (0.052, 0.82, 0.048), (-0.06, 1.02, -0.64), bmats["steel"], (-26.0, 0.0, 0.0), 0.006)
    _make_box(col, "BG_Pintle_SideGusset", (0.34, 0.055, 0.11), (-0.20, 0.72, -0.79), bmats["steel"], (0.0, 12.0, -10.0), 0.006)

    for i in range(12):
        u = i / 11.0
        x = C.lerp(-1.55, 0.42, u)
        y = 0.56 + 1.08 * ((1.0 - u) ** 1.35) + 0.10 * math.sin(math.pi * u)
        z = C.lerp(-0.78, -0.42, math.sin(math.pi * min(1.0, u * 0.88)))
        rot = (8.0, -14.0 * (1.0 - u), -24.0 * (1.0 - u))
        _make_box(col, f"BG_AmmoTray_Seg_{i:02d}", (0.20, 0.24, 0.032), (x, y, z), bmats["steel"], rot, 0.004)
        _make_box(col, f"BG_AmmoTray_RailF_{i:02d}", (0.20, 0.020, 0.065), (x, y - 0.11, z + 0.028), bmats["steel"], rot, 0.003)
        _make_box(col, f"BG_AmmoTray_Perf_{i:02d}", (0.11, 0.16, 0.012), (x, y, z + 0.014), bmats["perf_dark"], rot, 0.002)


def _build_sunset_motes(col: Any, mat: Any) -> Any:
    """30 tiny warm golden high-altitude sunset mist/spark bokeh motes drifting aft in the slipstream."""
    rng = random.Random(6000)
    me = bpy.data.meshes.new("BG_Heli_SunsetMotes")
    me.materials.append(mat)
    bm = bmesh.new()
    for _ in range(30):
        pt = (rng.uniform(-0.92, 1.12), rng.uniform(0.58, 2.25), rng.uniform(-0.28, 0.56))
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.0010, 0.0022), matrix=Matrix.Translation(pt))
    bm.to_mesh(me)
    bm.free()
    obj = _link_bg_mesh(col, "BG_Heli_SunsetMotes", me, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
    obj.keyframe_insert(data_path="location", frame=1)
    obj.location = (-0.18, 0.03, 0.045)
    obj.keyframe_insert(data_path="location", frame=C.TOTAL_FRAMES)
    SA.set_fcurve_interp(obj, "LINEAR")
    return obj


def _build_gunship_doorway(col: Any, bmats: dict[str, Any]) -> dict[str, Any]:
    """Assemble real-PBR olive-drab helicopter gunship doorway frame, stanchion, bokeh indicators & motes."""
    z0 = (0.0, 0.0, 0.0)
    frame_boxes = (
        ("BG_Heli_UpperLintel", (5.8, 0.42, 0.36), (-0.85, 1.92, 1.14), "bulkhead", z0, 0.014),
        ("BG_Heli_RoofHeader", (6.4, 1.45, 0.24), (-0.85, 2.65, 1.48), "bulkhead", (10.0, 0.0, 0.0), 0.016),
        ("BG_Heli_DoorTrackRail", (4.6, 0.09, 0.065), (-0.85, 1.72, 0.92), "steel", z0, 0.006),
        ("BG_Heli_PillarAft", (0.34, 0.58, 2.35), (-2.82, 2.02, 0.18), "bulkhead", z0, 0.014),
        ("BG_Heli_PillarFwd", (0.32, 0.56, 2.35), (1.06, 2.02, 0.18), "bulkhead", z0, 0.014),
        ("BG_Heli_GussetAft", (0.48, 0.36, 0.42), (-2.55, 1.95, 0.92), "bulkhead", (0.0, 42.0, 0.0), 0.010),
        ("BG_Heli_GussetFwd", (0.46, 0.36, 0.40), (0.82, 1.95, 0.92), "bulkhead", (0.0, -42.0, 0.0), 0.010),
        ("BG_Heli_WallAftDeep", (1.60, 2.20, 2.60), (-3.65, 3.40, 0.15), "bulkhead", (0.0, 0.0, 8.0), 0.018),
        ("BG_Heli_WallFwdDeep", (1.60, 2.20, 2.60), (1.92, 3.40, 0.15), "bulkhead", (0.0, 0.0, -8.0), 0.018),
        ("BG_Heli_DoorSill", (6.2, 0.42, 0.16), (-0.85, 1.56, -0.90), "bulkhead", z0, 0.012),
        ("BG_Heli_CabinDeck", (8.4, 3.85, 0.22), (-0.85, 3.50, -0.98), "bulkhead", z0, 0.016),
        ("BG_Heli_AntiSkidMat", (6.8, 2.65, 0.04), (-0.85, 2.85, -0.84), "rubber_deck", z0, 0.006),
        ("BG_Heli_TieDownRail", (5.8, 0.08, 0.03), (-0.85, 2.18, -0.82), "steel", z0, 0.004),
    )
    for name, sz, loc, mk, rot, bev in frame_boxes:
        _make_box(col, name, sz, loc, bmats[mk], rot, bev)
    for idx, rx in enumerate((-2.35, -1.25, -0.15, 0.78), start=1):
        _make_box(col, f"BG_Heli_RoofRib_{idx}", (0.085, 1.35, 0.14), (rx, 2.48, 1.24), bmats["bulkhead"], bevel=0.008)
    _build_rivet_strips(col, bmats["rivet"])
    _build_pintle_and_feed_tray(col, bmats)

    # Seated flush into BG_Heli_UpperLintel front steel face (Y=1.71, Z in [0.96..1.32], between rivet rows)
    indicators = (
        ("BG_Heli_AmberInd_L", (-1.18, 1.692, 1.08), 0.036, bmats["ind_amber"]),
        ("BG_Heli_EmeraldNav", (-0.62, 1.692, 1.08), 0.030, bmats["ind_emerald"]),
        ("BG_Heli_AmberInd_R", (-0.08, 1.692, 1.08), 0.036, bmats["ind_amber"]),
    )
    for name, pos, rad, imat in indicators:
        _make_cyl(col, f"{name}_Bezel", rad * 1.48, 0.048, (pos[0], 1.714, pos[2]), bmats["steel"], (90.0, 0.0, 0.0), 20)
        _make_cyl(col, name, rad, 0.022, pos, imat, (90.0, 0.0, 0.0), 20)
    return {"mats": bmats, "motes": _build_sunset_motes(col, bmats["mote"])}


def _build_sunset_lights(col: Any) -> dict[str, Any]:
    """Low-angle golden sunset SUN + 5 wide glare-free DISK lights contrasting warm sunset vs cool cobalt sky."""
    lights: dict[str, Any] = {}
    ld_sun = bpy.data.lights.new("Light_GoldenSunset_Sun", type="SUN")
    ld_sun.energy, ld_sun.color, ld_sun.angle = 6.5, (1.0, 0.80, 0.56), math.radians(1.2)
    sun_obj = bpy.data.objects.new("Light_GoldenSunset_Sun", ld_sun)
    sun_obj.rotation_euler = tuple(math.radians(a) for a in (68.0, -24.0, -28.0))
    col.objects.link(sun_obj)
    lights["sun"] = sun_obj

    area_specs = (
        ("key", "Light_Sunset_Key", (-0.48, -0.88, 0.68), (0.08, 0.0, 0.0), 22.0, (1.0, 0.86, 0.68), 1.45, 112.0, 0.45),
        ("rim", "Light_CobaltSky_Rim", (0.06, 0.86, 0.92), (0.05, 0.0, 0.02), 28.0, (0.45, 0.72, 1.0), 1.50, 105.0, 0.60),
        ("fill", "Light_UnderDeck_AmberBounce", (-0.10, -0.62, -0.78), (0.02, 0.0, -0.02), 11.5, (1.0, 0.72, 0.42), 1.55, 120.0, 0.32),
        ("downrange", "Light_Muzzle_SunsetKey", (0.42, -0.84, 0.74), (0.44, 0.0, 0.02), 24.0, (1.0, 0.88, 0.70), 1.50, 110.0, 0.48),
        ("downrange_rim", "Light_Muzzle_CobaltRim", (0.46, 0.82, 0.88), (0.44, 0.0, 0.02), 26.0, (0.45, 0.72, 1.0), 1.45, 105.0, 0.60),
    )
    for key, name, loc, tgt, energy, color, sz, spread, spec in area_specs:
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(sz)
        if hasattr(ld, "spread"):
            ld.spread = math.radians(spread)
        if hasattr(ld, "specular_factor"):
            ld.specular_factor = float(spec)
        obj = bpy.data.objects.new(name, ld)
        obj.location = Vector(loc)
        d = Vector(tgt) - Vector(loc)
        obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler()
        if hasattr(obj, "visible_camera"):
            obj.visible_camera = False
        col.objects.link(obj)
        lights[key] = obj
    return lights


def build_environment_and_lighting(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any]
) -> dict[str, Any]:
    """Assemble 4K golden-sunset HDRI + 3D Helicopter Gunship Doorway BG + warm sunset vs cool sky lighting."""
    del mats
    world = _build_sunset_world()
    bg_root = local_roots.get("bg") or local_roots.get("stage1") or local_roots.get("hero")
    bmats = _build_bg_materials(bg_root)
    bg_info = _build_gunship_doorway(col, bmats)
    lights = _build_sunset_lights(col)
    print(f"[Env] Built 4K industrial_sunset_02 HDRI + 3D Gunship Doorway BG + {len(lights)} sunset/cobalt lights", flush=True)
    return {"world": world, "lights": lights, "gunship_bg": bg_info}
