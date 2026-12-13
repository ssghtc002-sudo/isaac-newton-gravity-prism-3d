"""minigun_env.py — Golden Sunset Ballistic Range Deck, 4K HDRI, Real 2K PBR & Cinema Lighting (<= 275 lines)."""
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
    """Real 4K 32-bit `industrial_sunset_02` .exr HDRI for golden-hour IBL & warm sunset horizon sky."""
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
    bg_hdri = _wire_env_bg(nt, exr_img, 1.40, (0.0, 0.0, -118.0), (0.62, 0.44, 0.34, 1.0))
    bg_cam = _wire_env_bg(nt, exr_img, 1.00, (-6.0, 0.0, -138.0), (0.48, 0.32, 0.24, 1.0), sat=1.15, val=0.88)
    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_hdri.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return world


def _simple_mat(
    name: str, col4: tuple[float, float, float, float], rough: float, met: float = 0.0, emit: float = 0.0,
) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = col4, rough
    bsdf.inputs["Metallic"].default_value = met
    if emit > 0.0:
        bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = col4, emit
    return mat


def _build_matte_safety_stripe(bg_root: Any) -> Any:
    """Matte dusty yellow-ochre painted concrete floor stripe (`Emission = 0.0`, `albedo (0.38,0.28,0.06)`, `Rough 0.78+`)."""
    mat = bpy.data.materials.new("Mat_Range_HazardAmber")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if bg_root is not None:
        tc.object = bg_root
    ns_grit = nt.nodes.new("ShaderNodeTexNoise")
    ns_grit.inputs["Scale"].default_value, ns_grit.inputs["Detail"].default_value = 34.0, 8.0
    ns_grit.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], ns_grit.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MIX"
    mx.inputs[6].default_value = (0.26, 0.19, 0.038, 1.0)
    mx.inputs[7].default_value = (0.38, 0.28, 0.060, 1.0)
    nt.links.new(ns_grit.outputs["Fac"], mx.inputs[0])
    nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.25, 0.75
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.78, 0.90
    nt.links.new(ns_grit.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.08, 0.0005
    nt.links.new(ns_grit.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.20
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def _build_bg_materials(bg_root: Any) -> dict[str, Any]:
    bmats: dict[str, Any] = {}
    bmats["bulkhead"] = _simple_mat("Mat_Range_OliveSteel", (0.036, 0.044, 0.036, 1.0), 0.50, met=0.68)
    try:
        m_maps = cc0.fetch_polyhaven_pbr(C.ASSET_IDS["pbr_metal"], res="2k")
        m = cc0.build_pbr_material(
            "Mat_Range_SteelDeck", m_maps, scale=2.8, box_projection=True, box_blend=0.25,
            normal_strength=0.90, roughness_mult=0.96, tint_rgba=(0.030, 0.034, 0.040, 1.0), coord_object=bg_root,
        )
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            for lk in list(bsdf.inputs["Metallic"].links):
                m.node_tree.links.remove(lk)
            bsdf.inputs["Metallic"].default_value = 0.86
        bmats["steel_deck"] = m
    except Exception:  # noqa: BLE001
        bmats["steel_deck"] = _simple_mat("Mat_Range_SteelDeck", (0.030, 0.034, 0.040, 1.0), 0.38, met=0.86)

    try:
        c_maps = cc0.fetch_polyhaven_pbr(C.ASSET_IDS["pbr_concrete"], res="2k")
        bmats["concrete"] = cc0.build_pbr_material(
            "Mat_Range_Concrete", c_maps, scale=1.6, box_projection=True, box_blend=0.25,
            normal_strength=0.85, roughness_mult=1.05, tint_rgba=(0.14, 0.145, 0.15, 1.0), coord_object=bg_root,
        )
    except Exception:  # noqa: BLE001
        bmats["concrete"] = _simple_mat("Mat_Range_Concrete", (0.14, 0.145, 0.15, 1.0), 0.82)

    bmats["rivet"] = _simple_mat("Mat_Range_RivetAlum", (0.18, 0.20, 0.22, 1.0), 0.32, met=0.88)
    bmats["hazard_amber"] = _build_matte_safety_stripe(bg_root)
    bmats["ind_amber"] = _simple_mat("Mat_Range_AmberInd", (1.0, 0.36, 0.05, 1.0), 0.14, emit=11.0)
    bmats["ind_emerald"] = _simple_mat("Mat_Range_EmeraldInd", (0.10, 0.95, 0.42, 1.0), 0.14, emit=9.5)
    bmats["mote"] = _simple_mat("Mat_Range_SunsetMote", (1.0, 0.78, 0.38, 1.0), 0.20, emit=2.4)
    return bmats


def _link_bg_mesh(col: Any, name: str, me: Any, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], shadow: bool = True) -> Any:
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler = Vector(loc), tuple(math.radians(a) for a in rot_deg)
    obj.visible_shadow = shadow
    col.objects.link(obj)
    return obj


def _make_box(
    col: Any, name: str, size: tuple[float, float, float], loc: tuple[float, float, float],
    mat: Any, rot_xyz_deg: tuple[float, float, float] = (0.0, 0.0, 0.0), bevel: float = 0.008, shadow: bool = True,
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
    return _link_bg_mesh(col, name, me, loc, rot_xyz_deg, shadow=shadow)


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
    return _link_bg_mesh(col, name, me, loc, rot_xyz_deg, shadow=False)


def _build_sunset_motes(col: Any, mat: Any) -> Any:
    """24 tiny warm golden sunset bokeh motes drifting gently in the range breeze."""
    rng = random.Random(6000)
    me = bpy.data.meshes.new("BG_Range_SunsetMotes")
    me.materials.append(mat)
    bm = bmesh.new()
    for _ in range(24):
        pt = (rng.uniform(-0.85, 1.55), rng.uniform(0.65, 2.35), rng.uniform(-0.22, 0.56))
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.0010, 0.0020), matrix=Matrix.Translation(pt))
    bm.to_mesh(me)
    bm.free()
    obj = _link_bg_mesh(col, "BG_Range_SunsetMotes", me, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), shadow=False)
    obj.keyframe_insert(data_path="location", frame=1)
    obj.location = (-0.16, 0.03, 0.04)
    obj.keyframe_insert(data_path="location", frame=C.TOTAL_FRAMES)
    SA.set_fcurve_interp(obj, "LINEAR")
    return obj


def _build_range_deck_and_bay(col: Any, bmats: dict[str, Any]) -> dict[str, Any]:
    """Heavy grounded steel & concrete ballistic firing deck (top flush at Z=DECK_Z=-0.56m) + range bay frame."""
    dz = C.DECK_Z
    z0 = (0.0, 0.0, 0.0)
    boxes = (
        ("BG_Range_MainSteelDeck", (7.4, 4.6, 0.14), (0.55, 0.65, dz - 0.070), "steel_deck", z0, 0.008, True),
        ("BG_Range_ConcreteApron", (14.0, 11.0, 0.24), (1.20, 3.20, dz - 0.20), "concrete", z0, 0.012, False),
        ("BG_Range_TieRail_Front", (4.4, 0.065, 0.012), (0.50, -0.46, dz + 0.005), "bulkhead", z0, 0.003, False),
        ("BG_Range_TieRail_Back", (4.4, 0.065, 0.012), (0.50, 0.56, dz + 0.005), "bulkhead", z0, 0.003, False),
        ("BG_Range_SafetyStrip", (0.065, 1.30, 0.004), (0.72, 0.02, dz + 0.002), "hazard_amber", z0, 0.001, False),
        ("BG_Range_ParapetWall", (9.2, 0.34, 0.54), (0.65, 2.25, dz + 0.27), "concrete", z0, 0.014, False),
        ("BG_Range_ParapetCap", (9.3, 0.40, 0.065), (0.65, 2.25, dz + 0.56), "steel_deck", z0, 0.008, False),
        ("BG_Range_PillarAft", (0.32, 0.48, 2.55), (-1.95, 2.15, 0.62), "bulkhead", z0, 0.012, False),
        ("BG_Range_PillarFwd", (0.32, 0.48, 2.55), (2.85, 2.15, 0.62), "bulkhead", z0, 0.012, False),
        ("BG_Range_UpperLintel", (6.2, 0.44, 0.34), (0.45, 2.15, 1.56), "bulkhead", z0, 0.014, False),
        ("BG_Range_GussetAft", (0.44, 0.36, 0.38), (-1.68, 2.15, 1.32), "bulkhead", (0.0, 42.0, 0.0), 0.010, False),
        ("BG_Range_GussetFwd", (0.44, 0.36, 0.38), (2.58, 2.15, 1.32), "bulkhead", (0.0, -42.0, 0.0), 0.010, False),
    )
    for name, sz, loc, mk, rot, bev, sh in boxes:
        _make_box(col, name, sz, loc, bmats[mk], rot, bev, shadow=sh)

    for name, pos, rad, imat in (
        ("BG_Range_AmberInd_L", (-0.65, 1.92, 1.52), 0.036, bmats["ind_amber"]),
        ("BG_Range_EmeraldInd", (0.45, 1.92, 1.52), 0.032, bmats["ind_emerald"]),
        ("BG_Range_AmberInd_R", (1.55, 1.92, 1.52), 0.036, bmats["ind_amber"]),
    ):
        _make_cyl(col, f"{name}_Bezel", rad * 1.48, 0.044, (pos[0], 1.94, pos[2]), bmats["bulkhead"], (90.0, 0.0, 0.0), 20)
        _make_cyl(col, name, rad, 0.020, pos, imat, (90.0, 0.0, 0.0), 20)

    return {"mats": bmats, "motes": _build_sunset_motes(col, bmats["mote"])}


def _build_sunset_lights(col: Any) -> dict[str, Any]:
    """Low-angle golden sunset SUN + 6 wide cinema DISK lights contrasting warm sunset vs cool cobalt sky."""
    lights: dict[str, Any] = {}
    ld_sun = bpy.data.lights.new("Light_GoldenSunset_Sun", type="SUN")
    ld_sun.energy, ld_sun.color, ld_sun.angle = 5.4, (1.0, 0.80, 0.56), math.radians(1.2)
    sun_obj = bpy.data.objects.new("Light_GoldenSunset_Sun", ld_sun)
    sun_obj.rotation_euler = tuple(math.radians(a) for a in (66.0, -24.0, -28.0))
    col.objects.link(sun_obj)
    lights["sun"] = sun_obj

    area_specs = (
        ("key", "Light_Sunset_Key", (-0.42, -0.96, 0.72), (0.04, 0.0, -0.04), 20.0, (1.0, 0.88, 0.72), 1.45, 112.0, 0.42),
        ("rim", "Light_CobaltSky_Rim", (0.06, 0.90, 0.94), (0.04, 0.0, 0.02), 26.0, (0.48, 0.74, 1.0), 1.50, 105.0, 0.58),
        ("fill", "Light_UnderDeck_Fill", (-0.06, -0.82, -0.26), (0.00, 0.0, -0.16), 8.0, (0.94, 0.86, 0.76), 1.40, 115.0, 0.20),
        ("downrange", "Light_Muzzle_SunsetKey", (0.46, -0.88, 0.74), (0.44, 0.0, 0.02), 15.0, (1.0, 0.88, 0.70), 1.50, 110.0, 0.40),
        ("downrange_rim", "Light_Muzzle_CobaltRim", (0.48, 0.86, 0.90), (0.44, 0.0, 0.02), 22.0, (0.48, 0.74, 1.0), 1.45, 105.0, 0.55),
        ("target_rim", "Light_Target_Rim", (C.TARGET_X + 0.34, 0.62, 0.72), (C.TARGET_X, 0.0, 0.02), 6.5, (0.68, 0.82, 1.0), 1.15, 95.0, 0.42),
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

    # Focused watchmaker macro lights aimed strictly into the open CNC cross-section during Beats 2-3 (f=241..740)
    macro_specs = (
        ("macro_key", "Light_CrossSection_MacroKey", (-0.04, -0.38, 0.06), (-0.02, 0.02, 0.01), 4.6, (1.00, 0.93, 0.82), 0.14, 28.0, 0.95),
        ("macro_spec", "Light_CrossSection_SpecRim", (0.08, -0.34, 0.04), (-0.02, 0.02, 0.00), 1.8, (0.86, 0.94, 1.00), 0.12, 32.0, 1.05),
    )
    for key, name, loc, tgt, peak_w, color, sz, spread, spec in macro_specs:
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy, ld.color, ld.shape, ld.size = 0.0, color, "DISK", float(sz)
        if hasattr(ld, "spread"):
            ld.spread = math.radians(spread)
        if hasattr(ld, "specular_factor"):
            ld.specular_factor = float(spec)
        obj = bpy.data.objects.new(name, ld)
        obj.location = Vector(loc)
        d = Vector(tgt) - Vector(loc)
        obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        if hasattr(obj, "visible_camera"):
            obj.visible_camera = False
        col.objects.link(obj)
        for kf, val in ((1, 0.0), (225, 0.0), (245, peak_w), (728, peak_w), (748, 0.0), (C.TOTAL_FRAMES, 0.0)):
            ld.energy = float(val)
            ld.keyframe_insert("energy", frame=kf)
        SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
        lights[key] = obj
    return lights


def build_environment_and_lighting(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any],
) -> dict[str, Any]:
    """Assemble 4K golden-sunset HDRI + Grounded Ballistic Steel Range Deck + Cinema Lighting."""
    del mats
    world = _build_sunset_world()
    bg_root = local_roots.get("bg") or local_roots.get("stage1") or local_roots.get("hero")
    bmats = _build_bg_materials(bg_root)
    bg_info = _build_range_deck_and_bay(col, bmats)
    lights = _build_sunset_lights(col)
    print(f"[Env] Built 4K industrial_sunset_02 HDRI + Grounded Steel Range Deck (Z={C.DECK_Z}) + {len(lights)} lights", flush=True)
    return {"world": world, "lights": lights, "range_bg": bg_info}
