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

# Orbital Staging Anchors (exported for Stage-2B & QA verification)
SATELLITE_START_POS: tuple[float, float, float] = (5.40, 38.00, 12.20)
SATELLITE_END_POS: tuple[float, float, float] = (1.20, 38.00, 23.00)
SATELLITE_SCALE: float = 0.92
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
    """Keep packed 2K NASA Blue Marble textures intact; layer crisp procedural cloud & ocean micro-detail."""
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
                    nt.links.new(MV.math_n(nt, "MULTIPLY", a_src, MV.map_range(nt, wisp, 0.22, 0.84, 0.62, 1.32, "SMOOTHSTEP"), clamp=True), bsdf.inputs["Alpha"])
                MV.set_bsdf(bsdf, ((("Roughness",), 0.88), (("Specular IOR Level", "Specular"), 0.06), (("Metallic",), 0.0)))
                MV.add_bump(nt, wisp, bsdf, strength=0.14, distance=0.002)
                MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
            else:
                micro = MV.noise(nt, e_vec, 92.0, detail=8.0, rough=0.62).outputs["Fac"]
                nt.links.new(MV.map_range(nt, micro, 0.20, 0.84, 0.36, 0.62, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
                MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Coat Weight", "Clearcoat"), 0.14), (("Coat Roughness", "Clearcoat Roughness"), 0.22)))
                MV.add_bump(nt, micro, bsdf, strength=0.08, distance=0.001)
                tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
                if tex is not None and "Emission Color" in bsdf.inputs:
                    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
                    bsdf.inputs["Emission Strength"].default_value = 0.038


def _build_orbital_earth(col: Any, mats: dict[str, Any], root: Any, local_roots: dict[str, Any] | None) -> dict[str, Any]:
    """Stage `orbital_earth_globe.glb` (`scale=520.0` at `C.EARTH_CENTER`) + glowing `1.018x` blue Fresnel limb."""
    earth_root, earth_meshes = _import_glb(col, "orbital_earth_globe.glb", "Env_OrbitalEarth_Root", root)
    earth_root.location = C.EARTH_CENTER
    earth_root.scale = (C.EARTH_RADIUS, C.EARTH_RADIUS, C.EARTH_RADIUS)
    # Orient sunlit ocean/continent/cloud bands attractively across the upper horizon behind the rocket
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
    # Bind earth_atmosphere_fresnel TexCoord directly to earth_root so limb glow locks onto Earth's local hemisphere
    atmo_mat = mats["earth_atmosphere_fresnel"]
    if atmo_mat.use_nodes:
        for nd in atmo_mat.node_tree.nodes:
            if nd.type == "TEX_COORD":
                nd.object = earth_root

    # High-res smooth 1.018x atmospheric Fresnel shell (world radius = 520.0 * 1.018 = 529.36 m)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=C.ATMOSPHERE_SCALE)
    me_atmo = bpy.data.meshes.new("Env_EarthAtmosphere_Mesh")
    me_atmo.materials.append(atmo_mat)
    bm.to_mesh(me_atmo)
    bm.free()
    for poly in me_atmo.polygons:
        poly.use_smooth = True
    atmo_obj = bpy.data.objects.new("Env_EarthAtmosphere_Fresnel", me_atmo)
    atmo_obj.visible_shadow = False
    _link(col, atmo_obj, earth_root)
    return {"earth_root": earth_root, "earth_meshes": earth_meshes, "earth_atmosphere": atmo_obj}


def _build_orbital_satellite(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Distant `nasa_orbital_satellite.glb` background bokeh depth prop strictly on `+Y` (+38 m, 0 corridor risk)."""
    sat_root, sat_meshes = _import_glb(col, "nasa_orbital_satellite.glb", "Env_OrbitalSatellite_EO1", root)
    sat_root.scale = (SATELLITE_SCALE, SATELLITE_SCALE, SATELLITE_SCALE)
    sat_root.location = SATELLITE_START_POS
    sat_root.rotation_euler = Euler((math.radians(18.0), math.radians(-24.0), math.radians(-35.0)), "XYZ")
    sat_root.keyframe_insert("location", frame=1)
    sat_root.keyframe_insert("rotation_euler", frame=1)
    sat_root.location = SATELLITE_END_POS
    sat_root.rotation_euler = Euler((math.radians(22.0), math.radians(-19.0), math.radians(-27.0)), "XYZ")
    sat_root.keyframe_insert("location", frame=C.TOTAL_FRAMES)
    sat_root.keyframe_insert("rotation_euler", frame=C.TOTAL_FRAMES)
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
    return {"satellite_root": sat_root, "satellite_meshes": sat_meshes}


def _add_area(
    col: Any,
    name: str,
    loc: tuple[float, float, float],
    tgt: tuple[float, float, float],
    energy: float,
    color: tuple[float, float, float],
    sx: float,
    sy: float,
    spread_deg: float,
    parent: Any,
) -> Any:
    """Orbital Earthshine/fill/rim `AREA` light (`visible_glossy=True`, `visible_camera=False`) for crisp metallic sheen."""
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape = float(energy), color, "RECTANGLE"
    ld.size, ld.size_y, ld.spread = float(sx), float(sy), math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0, 0, 0), "XYZ")
    obj.visible_glossy = True
    obj.visible_camera = False
    return _link(col, obj, parent)


def _build_orbital_lights(col: Any, root: Any) -> dict[str, Any]:
    """Crisp FRONT-3/4 orbital sunlight (`SUN`, `-Y` camera side) + Earthshine bounce, diffuse-only cutaway fill & rim."""
    lroot = bpy.data.objects.new("Env_OrbitalLights_Root", None)
    _link(col, lroot, root)

    # 1. Razor-sharp orbital sunlight originating from FRONT-3/4 camera side (+X, -Y, +Z -> illuminating -Y face!)
    sun_d = bpy.data.lights.new("Env_OrbitalSun_Key", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 6.5, (1.00, 0.97, 0.92), math.radians(0.58)
    sun = bpy.data.objects.new("Env_OrbitalSun_Key", sun_d)
    sun.rotation_euler = Vector(SUN_RAY_DIR).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    _link(col, sun, lroot)

    # 2. Cool blue Earthshine under-bounce rising from Earth's sunlit oceans onto dark Inconel bell & copper manifolds
    earthshine = _add_area(
        col, "Env_Earthshine_Bounce", (0.0, -5.8, -9.2), (0.0, 0.0, 0.8),
        energy=1680.0, color=(0.24, 0.62, 1.00), sx=11.0, sy=6.5, spread_deg=115.0, parent=lroot,
    )
    # 3. Front-left cool orbital fill (`visible_glossy=False` -> ZERO rectangular white softbox reflections on cryo tanks!)
    cutaway_fill = _add_area(
        col, "Env_Cutaway_FrontFill", (-4.8, -7.2, 2.2), (0.0, 0.0, 1.1),
        energy=720.0, color=(0.82, 0.91, 1.00), sx=7.2, sy=5.8, spread_deg=106.0, parent=lroot,
    )
    cutaway_fill.visible_glossy = False
    # 4. Crisp cool upper-right orbital rim accent separating Inconel bell, fairing & stainless turbopumps from #020202 void
    rim_fill = _add_area(
        col, "Env_Orbital_RimAccent", (5.4, 2.8, 4.4), (0.0, 0.0, 1.2),
        energy=1020.0, color=(0.68, 0.85, 1.00), sx=5.8, sy=5.2, spread_deg=92.0, parent=lroot,
    )
    return {
        "lights_root": lroot,
        "sun": sun,
        "earthshine_fill": earthshine,
        "cutaway_fill": cutaway_fill,
        "rim_fill": rim_fill,
    }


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
