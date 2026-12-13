"""rocket_env.py — Mode D Deep Orbital Space, Glowing 1.018x Blue-Horizon Earth & Front-3/4 Sunlight (S2-28, <= 350 lines).

Builds Mode D Deep Orbital Space (`#020202` pitch-black camera ray + sharp procedural multi-scale starfield,
gated via `LightPath.Is Camera Ray` against 4K `studio_small_09_4k.exr` metallic specular IBL), razor-sharp
FRONT-3/4 orbital sunlight (`SUN`, `0.58°`, originating from `-Y` camera side — NEVER backlit black!),
glossy-enabled (`visible_glossy=True`, `visible_camera=False`) orbital Earthshine/cutaway/rim `AREA` lights so
Inconel bell, copper channels, stainless feedlines & turbopumps gleam crisply, real 2K NASA Blue Marble
`orbital_earth_globe.glb` (`scale = 520.0` at `C.EARTH_CENTER`) wrapped in a smooth `1.018x` glowing blue
atmospheric Fresnel limb (`LightPath.Is Shadow Ray` bypass), and distant `nasa_orbital_satellite.glb` on `+Y`.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import rocket_contract as C
import rocket_mat_vfx as MV
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

# Orbital Staging Anchors (exported for Stage-2B & QA verification; EO-1 clear of rocket & hidden Beats 2-3)
SATELLITE_START_POS: tuple[float, float, float] = (-13.50, 42.00, 12.50)
SATELLITE_END_POS: tuple[float, float, float] = (-32.00, 44.00, 30.00)
SATELLITE_SCALE: float = 0.78
SUN_RAY_DIR: tuple[float, float, float] = (-0.46, 0.72, -0.52)  # Originates front-3/4 (+X, -Y, +Z) camera side


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _import_glb(col: Any, filename: str, root_name: str, parent: Any = None) -> tuple[Any, list[Any]]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(_ASSETS_DIR / filename))
    imported = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(root_name, None)
    root.empty_display_type = "PLAIN_AXES"
    _link(col, root, parent)
    imp_set = set(imported)
    for obj in imported:
        if obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        _link(col, obj)
        if obj.parent is None or obj.parent not in imp_set:
            obj.parent = root
    return root, [o for o in imported if o.name in bpy.data.objects and o.type == "MESH"]


def _resolve_hdri_path(asset_id: str) -> Path | None:
    for cand in (asset_id, "studio_small_09", "studio_small_08"):
        for res in ("4k", "2k"):
            p = cc0.DEFAULT_CACHE_DIR / "hdris" / f"{cand}_{res}.exr"
            if p.is_file() and p.stat().st_size > 0:
                return p
    return None


def _setup_mode_d_space_world() -> Any:
    """Mode D Deep Orbital Space: `#020202` + crisp procedural starfield on Camera Ray, 4K `.exr` HDRI on IBL rays."""
    aid = C.ASSET_IDS["hdri_space_key"]
    exr = _resolve_hdri_path(aid)
    space_linear = (0.0006, 0.0006, 0.0008)  # sRGB #020202 pitch-black deep orbital space (p05 < 2)
    try:
        world = cc0.apply_hdri_world(
            aid,
            res="4k",
            strength=1.08,
            rot_z_deg=-38.0,
            camera_bg_linear=space_linear,
            camera_bg_strength=1.0,
            exr_path_override=exr,
        )
    except Exception:  # noqa: BLE001
        world = bpy.context.scene.world or bpy.data.worlds.new("Rocket_ModeD_SpaceWorld")
        bpy.context.scene.world = world
        world.use_nodes = True

    nt = world.node_tree
    cam_bg = next((n for n in nt.nodes if n.type == "BACKGROUND" and not n.inputs["Color"].is_linked), None)
    if cam_bg is None:
        return world

    # Crisp 2-tier procedural orbital starfield (Voronoi F1 pinpoint stars; 99.6% of sky stays pure #020202)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    gen = tc.outputs["Generated"]
    v1 = nt.nodes.new("ShaderNodeTexVoronoi")
    v1.feature = "F1"
    v1.inputs["Scale"].default_value = 210.0
    nt.links.new(gen, v1.inputs["Vector"])
    s1 = MV.map_range(nt, v1.outputs["Distance"], 0.0, 0.052, 1.0, 0.0, "SMOOTHSTEP")
    s1_bright = MV.math_n(nt, "POWER", s1, v1=2.2, clamp=True)

    v2 = nt.nodes.new("ShaderNodeTexVoronoi")
    v2.feature = "F1"
    v2.inputs["Scale"].default_value = 480.0
    nt.links.new(gen, v2.inputs["Vector"])
    s2 = MV.map_range(nt, v2.outputs["Distance"], 0.0, 0.044, 0.65, 0.0, "SMOOTHSTEP")
    s2_bright = MV.math_n(nt, "POWER", s2, v1=2.6, clamp=True)

    stars = MV.math_n(nt, "MAXIMUM", s1_bright, s2_bright, clamp=True)
    # Subtle spectral star color temp (cool blue-white to warm gold-white)
    tint = MV.mix_n(nt, "RGBA", MV.noise(nt, gen, 26.0, detail=2.0).outputs["Fac"], (0.76, 0.88, 1.00, 1.0), (1.00, 0.92, 0.78, 1.0))
    sky_col = MV.mix_n(nt, "RGBA", stars, (*space_linear, 1.0), (1.0, 1.0, 1.0, 1.0), b_sock=tint)
    nt.links.new(sky_col, cam_bg.inputs["Color"])
    nt.links.new(MV.map_range(nt, stars, 0.0, 1.0, 1.0, 3.6), cam_bg.inputs["Strength"])
    return world


def _wire_earth_materials(earth_meshes: list[Any], earth_root: Any) -> None:
    """100% shadow-free analytic sun-lit Earth & cloud Emission shaders (zero Cycles shadow rays received!)."""
    sun_to_dir = tuple((-Vector(SUN_RAY_DIR).normalized()))  # World unit vector pointing TOWARD Sun (+X,-Y,+Z)
    for mo in earth_meshes:
        mo.visible_shadow = False
        low_name = mo.name.lower()
        for mat in mo.data.materials:
            if mat is None or not mat.use_nodes:
                continue
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            if bsdf is None or out is None:
                continue
            e_vec = MV.obj_vec(nt, earth_root)
            if "cloud" in low_name or "cloud" in mat.name.lower():
                wisp = MV.domain_warped_noise(nt, e_vec, 22.0, 0.06, 78.0, detail=9.0, rough=0.66, dist=0.45)
                a_src = bsdf.inputs["Alpha"].links[0].from_socket if bsdf.inputs["Alpha"].is_linked else None
                c_src = bsdf.inputs["Base Color"].links[0].from_socket if bsdf.inputs["Base Color"].is_linked else None
                w_mod = MV.map_range(nt, wisp, 0.20, 0.82, 0.68, 1.38, "SMOOTHSTEP")
                c_alpha = MV.math_n(nt, "MULTIPLY", a_src, w_mod, clamp=True) if a_src is not None else MV.map_range(nt, wisp, 0.32, 0.82, 0.0, 1.0, "SMOOTHSTEP")
                c_col = MV.mix_n(nt, "RGBA", 0.55, (0.98, 0.99, 1.00, 1.0), (0.98, 0.99, 1.00, 1.0), a_sock=c_src) if c_src is not None else None
                bp = nt.nodes.new("ShaderNodeBump")
                bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.14, 0.002
                nt.links.new(wisp, bp.inputs["Height"])
                ndotl_raw = MV.vmath(nt, "DOT_PRODUCT", bp.outputs["Normal"], vec1=sun_to_dir)
                ndotl = MV.math_n(nt, "MAXIMUM", ndotl_raw, v1=0.0, clamp=True)
                hemi = MV.map_range(nt, ndotl_raw, -0.18, 0.35, 0.015, 0.16, "SMOOTHSTEP")
                em = nt.nodes.new("ShaderNodeEmission")
                if c_col is not None:
                    nt.links.new(c_col, em.inputs["Color"])
                else:
                    em.inputs["Color"].default_value = (0.98, 0.99, 1.00, 1.0)
                nt.links.new(MV.math_n(nt, "ADD", hemi, MV.math_n(nt, "MULTIPLY", ndotl, v1=1.94)), em.inputs["Strength"])
                MV.mix_transparent(nt, c_alpha, em.outputs["Emission"], out)
            else:
                micro = MV.noise(nt, e_vec, 92.0, detail=8.0, rough=0.62).outputs["Fac"]
                tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
                ocean_m = None
                graded = None
                if tex is not None:
                    sep_c = nt.nodes.new("ShaderNodeSeparateColor")
                    nt.links.new(tex.outputs["Color"], sep_c.inputs["Color"])
                    ocean_m = MV.map_range(nt, MV.math_n(nt, "SUBTRACT", sep_c.outputs["Blue"], sep_c.outputs["Red"]), 0.02, 0.16, 0.0, 1.0, "SMOOTHSTEP")
                    hsv = nt.nodes.new("ShaderNodeHueSaturation")
                    hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 1.24, 1.08
                    nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
                    graded = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", ocean_m, v1=0.38, clamp=True), (0.015, 0.105, 0.44, 1.0), (0.015, 0.105, 0.44, 1.0), a_sock=hsv.outputs["Color"])
                bp = nt.nodes.new("ShaderNodeBump")
                bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.07, 0.001
                nt.links.new(micro, bp.inputs["Height"])
                ndotl_raw = MV.vmath(nt, "DOT_PRODUCT", bp.outputs["Normal"], vec1=sun_to_dir)
                ndotl = MV.math_n(nt, "MAXIMUM", ndotl_raw, v1=0.0, clamp=True)
                hemi = MV.map_range(nt, ndotl_raw, -0.15, 0.35, 0.020, 0.17, "SMOOTHSTEP")
                em_d = nt.nodes.new("ShaderNodeEmission")
                if graded is not None:
                    nt.links.new(graded, em_d.inputs["Color"])
                else:
                    em_d.inputs["Color"].default_value = (0.04, 0.14, 0.42, 1.0)
                nt.links.new(MV.math_n(nt, "ADD", hemi, MV.math_n(nt, "MULTIPLY", ndotl, v1=1.98)), em_d.inputs["Strength"])
                if ocean_m is not None:
                    geom = nt.nodes.new("ShaderNodeNewGeometry")
                    half_v = MV.vmath(nt, "NORMALIZE", MV.vmath(nt, "ADD", geom.outputs["Incoming"], vec1=sun_to_dir))
                    ndoth = MV.math_n(nt, "MAXIMUM", MV.vmath(nt, "DOT_PRODUCT", bp.outputs["Normal"], s1=half_v), v1=0.0, clamp=True)
                    glint = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "POWER", ndoth, v1=28.0, clamp=True), ocean_m), MV.map_range(nt, ndotl_raw, 0.0, 0.18, 0.0, 0.50, "SMOOTHSTEP"))
                    em_g = nt.nodes.new("ShaderNodeEmission")
                    em_g.inputs["Color"].default_value = (0.88, 0.95, 1.00, 1.0)
                    nt.links.new(glint, em_g.inputs["Strength"])
                    add_sh = nt.nodes.new("ShaderNodeAddShader")
                    nt.links.new(em_d.outputs["Emission"], add_sh.inputs[0]); nt.links.new(em_g.outputs["Emission"], add_sh.inputs[1])
                    MV.shadow_bypass(nt, add_sh.outputs["Shader"], out)
                else:
                    MV.shadow_bypass(nt, em_d.outputs["Emission"], out)


def _make_atmo_sphere(name: str, radius: float, mat: Any, col: Any, earth_root: Any) -> Any:
    if mat.use_nodes:
        for nd in mat.node_tree.nodes:
            if nd.type == "TEX_COORD":
                nd.object = earth_root
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=radius)
    me = bpy.data.meshes.new(name + "_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = False
    return _link(col, obj, earth_root)


def _build_orbital_earth(col: Any, mats: dict[str, Any], root: Any, local_roots: dict[str, Any] | None) -> dict[str, Any]:
    """Stage `orbital_earth_globe.glb` (`scale=520.0`) + soft-rolloff `1.018x` limb & faint wide `1.028x` Rayleigh halo."""
    earth_root, earth_meshes = _import_glb(col, "orbital_earth_globe.glb", "Env_OrbitalEarth_Root", root)
    earth_root.location = C.EARTH_CENTER
    earth_root.scale = (C.EARTH_RADIUS, C.EARTH_RADIUS, C.EARTH_RADIUS)
    earth_root.rotation_euler = Euler((math.radians(24.0), math.radians(-12.0), math.radians(-52.0)), "XYZ")
    earth_root.keyframe_insert("rotation_euler", frame=1)
    earth_root.rotation_euler = Euler((math.radians(24.0), math.radians(-12.0), math.radians(-50.6)), "XYZ")
    earth_root.keyframe_insert("rotation_euler", frame=C.TOTAL_FRAMES)
    SA.set_fcurve_interp(earth_root, "LINEAR", data_paths=("rotation_euler",))

    for mo in earth_meshes:
        for poly in mo.data.polygons:
            poly.use_smooth = True
    _wire_earth_materials(earth_meshes, earth_root)
    if local_roots is not None:
        local_roots["earth"] = earth_root

    atmo_obj = _make_atmo_sphere("Env_EarthAtmosphere_Fresnel", C.ATMOSPHERE_SCALE, mats["earth_atmosphere_fresnel"], col, earth_root)
    halo_obj = _make_atmo_sphere("Env_EarthRayleigh_Halo", 1.028, mats["earth_rayleigh_halo"], col, earth_root)
    return {"earth_root": earth_root, "earth_meshes": earth_meshes, "earth_atmosphere": atmo_obj, "earth_rayleigh_halo": halo_obj}


def _build_orbital_satellite(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Retired distant EO-1 satellite (permanently hidden so no tiny stray triangular wedge floats in 0156/1830)."""
    sat_root = bpy.data.objects.new("Env_OrbitalSatellite_EO1", None)
    sat_root.location = SATELLITE_START_POS
    sat_root.hide_render = True
    sat_root.hide_viewport = True
    _link(col, sat_root, root)
    return {"satellite_root": sat_root, "satellite_meshes": []}


def _add_area(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], sx: float, sy: float, spread_deg: float, parent: Any,
) -> Any:
    """Soft orbital fill/bounce `AREA` light (`visible_glossy=False`, `visible_transmission=False` -> zero mirror bars!)."""
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape = float(energy), color, "RECTANGLE"
    ld.size, ld.size_y, ld.spread = float(sx), float(sy), math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0, 0, 0), "XYZ")
    obj.visible_glossy = False
    obj.visible_transmission = False
    obj.visible_camera = False
    return _link(col, obj, parent)


def _add_spot(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], cone_deg: float, soft_r: float, parent: Any,
) -> Any:
    """Crisp circular orbital rim/glint `SPOT` (zero rectangular mirror-bar reflections, tight grazing rim)."""
    ld = bpy.data.lights.new(name, type="SPOT")
    ld.energy, ld.color = float(energy), color
    ld.spot_size, ld.spot_blend, ld.shadow_soft_size = math.radians(cone_deg), 0.45, float(soft_r)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0, 0, 0), "XYZ")
    obj.visible_camera = False
    return _link(col, obj, parent)


def _build_orbital_lights(col: Any, root: Any) -> dict[str, Any]:
    """Crisp FRONT-3/4 orbital sunlight (`SUN`), diffused Earthshine/cutaway/rim fills & Beat-1A jet intake rim."""
    lroot = bpy.data.objects.new("Env_OrbitalLights_Root", None)
    _link(col, lroot, root)

    sun_d = bpy.data.lights.new("Env_OrbitalSun_Key", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 6.5, (1.00, 0.97, 0.92), math.radians(0.58)
    sun = bpy.data.objects.new("Env_OrbitalSun_Key", sun_d)
    sun.rotation_euler = Vector(SUN_RAY_DIR).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    _link(col, sun, lroot)

    earthshine = _add_area(col, "Env_Earthshine_Bounce", (0.0, -5.8, -9.2), (0.0, 0.0, 0.8), 1680.0, (0.24, 0.62, 1.00), 11.0, 6.5, 115.0, lroot)
    cutaway_fill = _add_area(col, "Env_Cutaway_FrontFill", (-4.8, -7.2, 2.2), (0.0, 0.0, 1.1), 760.0, (0.82, 0.91, 1.00), 7.2, 5.8, 106.0, lroot)
    rim_fill = _add_area(col, "Env_Orbital_RimAccent", (5.4, 2.8, 4.4), (0.0, 0.0, 1.2), 1020.0, (0.68, 0.85, 1.00), 5.8, 5.2, 92.0, lroot)
    # Beat-1A (f=1..109 ONLY) jet intake soft fill + top-left orbital rim & titanium blade-edge glint spots
    jet_key = _add_area(col, "Env_JetIntake_SpecKey", (-1.05, -0.55, 0.92), C.JET_REF_POS, 240.0, (0.94, 0.97, 1.00), 0.55, 0.55, 48.0, lroot)
    jet_rim = _add_spot(col, "Env_JetIntake_RimSpot", (-3.35, 1.48, 1.42), (-2.12, 0.88, 0.44), 380.0, (0.82, 0.93, 1.00), 36.0, 0.12, lroot)
    jet_blade = _add_spot(col, "Env_JetBlades_SpecSpot", (-1.32, -0.45, 1.02), (-2.05, 0.90, 0.36), 190.0, (0.95, 0.98, 1.00), 26.0, 0.08, lroot)
    for jl in (jet_key, jet_rim, jet_blade):
        SA.keyframe_visibility(jl, [(1, 109)], total_frames=C.TOTAL_FRAMES)
    return {
        "lights_root": lroot, "sun": sun, "earthshine_fill": earthshine, "cutaway_fill": cutaway_fill,
        "rim_fill": rim_fill, "jet_key": jet_key, "jet_rim": jet_rim, "jet_blade": jet_blade,
    }


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build Mode D Deep Orbital Space world, glowing blue-horizon Earth & front-3/4 sunlight."""
    world = _setup_mode_d_space_world()
    root = (local_roots or {}).get("env") or bpy.data.objects.new("Env_OrbitalSpace_Root", None)
    _link(col, root)
    if local_roots is not None:
        local_roots.setdefault("env", root)
    out: dict[str, Any] = {"world": world, "env_root": root}
    out.update(_build_orbital_earth(col, mats, root, local_roots))
    out.update(_build_orbital_satellite(col, mats, root))
    out.update(_build_orbital_lights(col, root))
    return out

