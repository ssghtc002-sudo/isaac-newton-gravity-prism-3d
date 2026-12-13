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
    """Grade NASA Blue Marble ocean to rich cobalt-blue + crisp ocean sun glint + vibrant white sunlit clouds."""
    for mo in earth_meshes:
        low_name = mo.name.lower()
        if "cloud" in low_name:
            mo.visible_shadow = False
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
                if bsdf.inputs["Alpha"].is_linked:
                    a_src = bsdf.inputs["Alpha"].links[0].from_socket
                    for lk in list(bsdf.inputs["Alpha"].links):
                        nt.links.remove(lk)
                    nt.links.new(MV.math_n(nt, "MULTIPLY", a_src, MV.map_range(nt, wisp, 0.20, 0.82, 0.68, 1.38, "SMOOTHSTEP"), clamp=True), bsdf.inputs["Alpha"])
                if bsdf.inputs["Base Color"].is_linked:
                    c_src = bsdf.inputs["Base Color"].links[0].from_socket
                    for lk in list(bsdf.inputs["Base Color"].links):
                        nt.links.remove(lk)
                    nt.links.new(MV.mix_n(nt, "RGBA", 0.55, (0.98, 0.99, 1.00, 1.0), (0.98, 0.99, 1.00, 1.0), a_sock=c_src), bsdf.inputs["Base Color"])
                else:
                    bsdf.inputs["Base Color"].default_value = (0.98, 0.99, 1.00, 1.0)
                MV.set_bsdf(bsdf, ((("Roughness",), 0.86), (("Specular IOR Level", "Specular"), 0.08), (("Metallic",), 0.0), (("Emission Color",), (0.94, 0.97, 1.00, 1.0)), (("Emission Strength",), 0.045)))
                MV.add_bump(nt, wisp, bsdf, strength=0.14, distance=0.002)
                MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
            else:
                micro = MV.noise(nt, e_vec, 92.0, detail=8.0, rough=0.62).outputs["Fac"]
                tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
                if tex is not None:
                    sep_c = nt.nodes.new("ShaderNodeSeparateColor")
                    nt.links.new(tex.outputs["Color"], sep_c.inputs["Color"])
                    ocean_m = MV.map_range(nt, MV.math_n(nt, "SUBTRACT", sep_c.outputs["Blue"], sep_c.outputs["Red"]), 0.02, 0.16, 0.0, 1.0, "SMOOTHSTEP")
                    hsv = nt.nodes.new("ShaderNodeHueSaturation")
                    hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 1.24, 1.08
                    nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
                    graded = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", ocean_m, v1=0.38, clamp=True), (0.015, 0.105, 0.44, 1.0), (0.015, 0.105, 0.44, 1.0), a_sock=hsv.outputs["Color"])
                    for lk in list(bsdf.inputs["Base Color"].links):
                        nt.links.remove(lk)
                    nt.links.new(graded, bsdf.inputs["Base Color"])
                    ocean_r = MV.map_range(nt, micro, 0.20, 0.84, 0.15, 0.24, "SMOOTHSTEP")
                    land_r = MV.map_range(nt, micro, 0.20, 0.84, 0.72, 0.84, "SMOOTHSTEP")
                    nt.links.new(MV.mix_n(nt, "FLOAT", ocean_m, 0.78, 0.18, a_sock=land_r, b_sock=ocean_r), bsdf.inputs["Roughness"])
                    coat_inp = bsdf.inputs.get("Coat Weight") or bsdf.inputs.get("Clearcoat")
                    if coat_inp is not None:
                        nt.links.new(MV.math_n(nt, "MULTIPLY", ocean_m, v1=0.36, clamp=True), coat_inp)
                    if "Emission Color" in bsdf.inputs:
                        nt.links.new(graded, bsdf.inputs["Emission Color"])
                        bsdf.inputs["Emission Strength"].default_value = 0.052
                else:
                    nt.links.new(MV.map_range(nt, micro, 0.20, 0.84, 0.22, 0.56, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
                MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Coat Roughness", "Clearcoat Roughness"), 0.10)))
                MV.add_bump(nt, micro, bsdf, strength=0.07, distance=0.001)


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
    """Distant `nasa_orbital_satellite.glb` strictly clear of rocket & hidden in Beats 2-3."""
    sat_root, sat_meshes = _import_glb(col, "nasa_orbital_satellite.glb", "Env_OrbitalSatellite_EO1", root)
    sat_root.scale = (SATELLITE_SCALE, SATELLITE_SCALE, SATELLITE_SCALE)
    sat_root.location = SATELLITE_START_POS
    sat_root.rotation_euler = Euler((math.radians(18.0), math.radians(-24.0), math.radians(-35.0)), "XYZ")
    sat_root.keyframe_insert("location", frame=1); sat_root.keyframe_insert("rotation_euler", frame=1)
    sat_root.location = SATELLITE_END_POS
    sat_root.rotation_euler = Euler((math.radians(22.0), math.radians(-19.0), math.radians(-27.0)), "XYZ")
    sat_root.keyframe_insert("location", frame=C.TOTAL_FRAMES); sat_root.keyframe_insert("rotation_euler", frame=C.TOTAL_FRAMES)
    SA.set_fcurve_interp(sat_root, "LINEAR", data_paths=("location", "rotation_euler"))

    for mo in sat_meshes:
        for i, sl in enumerate(mo.material_slots):
            low = sl.name.lower()
            if "solar" in low and "gold" not in low:
                mo.data.materials[i] = mats["solar_panel_blue"]
            elif "gold" in low:
                mo.data.materials[i] = mats["mli_gold_foil"]
            elif "box" in low or "side" in low:
                mo.data.materials[i] = mats["cryo_tank_aluminum"]
            else:
                mo.data.materials[i] = mats["gold_anodized_fittings"]
    for obj in [sat_root] + sat_meshes:
        SA.keyframe_visibility(obj, [(1, 212), (1451, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {"satellite_root": sat_root, "satellite_meshes": sat_meshes}


def _add_area(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], sx: float, sy: float, spread_deg: float, parent: Any,
) -> Any:
    """Orbital Earthshine/fill/rim `AREA` light (`visible_glossy=True`, `visible_camera=False`) for crisp metallic sheen."""
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape = float(energy), color, "RECTANGLE"
    ld.size, ld.size_y, ld.spread = float(sx), float(sy), math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0, 0, 0), "XYZ")
    obj.visible_glossy, obj.visible_camera = True, False
    return _link(col, obj, parent)


def _build_orbital_lights(col: Any, root: Any) -> dict[str, Any]:
    """Crisp FRONT-3/4 orbital sunlight (`SUN`), Earthshine bounce, cutaway fill, rim & Beat-1A jet intake blade key."""
    lroot = bpy.data.objects.new("Env_OrbitalLights_Root", None)
    _link(col, lroot, root)

    sun_d = bpy.data.lights.new("Env_OrbitalSun_Key", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 6.5, (1.00, 0.97, 0.92), math.radians(0.58)
    sun = bpy.data.objects.new("Env_OrbitalSun_Key", sun_d)
    sun.rotation_euler = Vector(SUN_RAY_DIR).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    _link(col, sun, lroot)

    earthshine = _add_area(col, "Env_Earthshine_Bounce", (0.0, -5.8, -9.2), (0.0, 0.0, 0.8), 1680.0, (0.24, 0.62, 1.00), 11.0, 6.5, 115.0, lroot)
    cutaway_fill = _add_area(col, "Env_Cutaway_FrontFill", (-4.8, -7.2, 2.2), (0.0, 0.0, 1.1), 720.0, (0.82, 0.91, 1.00), 7.2, 5.8, 106.0, lroot)
    cutaway_fill.visible_glossy = False
    rim_fill = _add_area(col, "Env_Orbital_RimAccent", (5.4, 2.8, 4.4), (0.0, 0.0, 1.2), 1020.0, (0.68, 0.85, 1.00), 5.8, 5.2, 92.0, lroot)
    # Beat-1A crisp specular key aimed squarely at jet titanium intake fan blades (hidden f=110+)
    jet_key = _add_area(col, "Env_JetIntake_SpecKey", (-1.05, -0.55, 0.92), C.JET_REF_POS, 280.0, (0.94, 0.97, 1.00), 0.50, 0.50, 44.0, lroot)
    SA.keyframe_visibility(jet_key, [(1, 109)], total_frames=C.TOTAL_FRAMES)
    return {"lights_root": lroot, "sun": sun, "earthshine_fill": earthshine, "cutaway_fill": cutaway_fill, "rim_fill": rim_fill, "jet_key": jet_key}


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build Mode D Deep Orbital Space world, glowing blue-horizon Earth, distant EO-1 satellite & front-3/4 sunlight."""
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
