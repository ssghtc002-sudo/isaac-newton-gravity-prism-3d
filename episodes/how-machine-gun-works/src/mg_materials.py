"""mg_materials.py — Day-1 Cinema Firearm Steel, VDI-30 Polymer & 2K Desert/Burlap PBR Shaders (<= 330 lines).

PURGED `metal_plate` (diamond-plate floor tread) & `rusty_metal_02` completely!
All firearm metals & polymer use 100% deterministic local-space micro-beadblast, anisotropic
machining streaks, VDI-30 stipple & `Pointiness` edge wear (identical across every GPU worker).
"""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parent.parent.parent / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import mg_contract as C  # noqa: E402
import mg_mat_vfx  # noqa: E402
from mg_mat_vfx import (  # noqa: E402
    RGBA, make_map_range, make_mapping, make_math, make_noise, make_ramp,
    make_texcoord, make_value, mix_float, mix_rgba, new_shader_mat, pick_root,
    set_bsdf, set_dark_tints,
)


def _load_env_pbr_cache() -> dict[str, dict[str, Path]]:
    packs: dict[str, dict[str, Path]] = {}
    for aid in ("hessian_230", "aerial_rocks_04", "sandy_gravel_02"):
        try:
            packs[aid] = cc0.fetch_polyhaven_pbr(aid, res="2k")
        except Exception as exc:  # noqa: BLE001
            print(f"[mg_materials] PBR '{aid}' fallback: {exc}", flush=True)
            packs[aid] = {}
    return packs


def _tex_box(nt: Any, vec_sock: Any, fp: Path, non_color: bool, blend: float = 0.25) -> Any:
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(fp), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    tex.image, tex.projection, tex.projection_blend = img, "BOX", float(blend)
    nt.links.new(vec_sock, tex.inputs["Vector"])
    return tex.outputs["Color"]


def _height_sock(nt: Any, vec_sock: Any, maps: dict[str, Path]) -> Any | None:
    key = "displacement" if "displacement" in maps else ("roughness" if "roughness" in maps else ("albedo" if "albedo" in maps else ""))
    if not key:
        return None
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(_tex_box(nt, vec_sock, maps[key], non_color=(key != "albedo")), bw.inputs["Color"])
    return bw.outputs["Val"]


def _build_machined_metal(
    name: str, coord_root: Any, col_dark: RGBA, col_light: RGBA,
    rough_rng: tuple[float, float], metallic: float, spec_tint: RGBA, sheen_tint: RGBA,
    bead_scale: float = 120.0, streak_scale: tuple[float, float, float] = (8.0, 95.0, 95.0),
    streak_fac: float = 0.44, aniso: float = 0.46, coat: float = 0.10, coat_rough: float = 0.20,
    bump_str: float = 0.24, bump_dist: float = 0.00055,
    edge_wear: RGBA | None = None, edge_max: float = 0.45, grime_str: float = 0.0,
) -> Any:
    """100% deterministic macro oil-streak, scratch, micro-beadblast & carbon-grime firearm steel shader."""
    mat, nt, _, bsdf = new_shader_mat(name, with_principled=True)
    obj_vec = make_texcoord(nt, coord_root).outputs["Object"]
    n_oil = make_noise(nt, make_mapping(nt, obj_vec, (4.5, 16.0, 14.0)), 3.2, detail=8.0, roughness=0.64, distortion=0.75)
    n_grime = make_noise(nt, obj_vec, 18.0, detail=8.0, roughness=0.70)
    n_bead = make_noise(nt, obj_vec, bead_scale, detail=9.0, roughness=0.72)
    n_streak = make_noise(nt, make_mapping(nt, obj_vec, streak_scale), 10.0, detail=8.0, roughness=0.66, distortion=0.35)
    micro = mix_float(nt, streak_fac, n_bead, n_streak)
    macro_wear = mix_float(nt, 0.48, n_oil, n_grime)
    patina = mix_float(nt, 0.44, macro_wear, micro)
    base_col = mix_rgba(nt, make_map_range(nt, patina, 0.24, 0.76, 0.0, 1.0, "SMOOTHSTEP"), col_dark, col_light)
    rough_fac = mix_float(nt, 0.42, make_map_range(nt, n_oil, 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP"), micro)
    if grime_str > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples, ao.inputs["Distance"].default_value = 8, 0.065
        cavity = make_map_range(nt, ao.outputs["AO"], 0.16, 0.88, 1.0, 0.0, "SMOOTHSTEP")
        soot = make_math(nt, "MULTIPLY", s0=mix_float(nt, 0.45, cavity, make_map_range(nt, n_grime, 0.40, 0.76, 0.0, 1.0, "SMOOTHSTEP")), v1=grime_str, use_clamp=True)
        base_col = mix_rgba(nt, soot, base_col, (0.008, 0.009, 0.011, 1.0), blend="MIX")
        rough_fac = mix_float(nt, soot, rough_fac, 1.0)
    if edge_wear is not None:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        em = make_map_range(nt, geom.outputs["Pointiness"], 0.510, 0.575, 0.0, edge_max, "SMOOTHSTEP")
        base_col = mix_rgba(nt, em, base_col, edge_wear, blend="MIX")
    nt.links.new(base_col, bsdf.inputs["Base Color"])
    nt.links.new(make_map_range(nt, rough_fac, 0.18, 0.82, rough_rng[0], rough_rng[1], "SMOOTHSTEP"), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ("Metallic",), metallic)
    set_dark_tints(bsdf, spec_tint=spec_tint, sheen_tint=sheen_tint, sheen_weight=0.0, spec_ior=0.50)
    set_bsdf(bsdf, ("Anisotropic",), aniso)
    set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), coat)
    set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), coat_rough)
    if bump_str > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = float(bump_str), float(bump_dist)
        nt.links.new(mix_float(nt, 0.32, micro, n_oil), bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_vdi30_polymer(hero_root: Any) -> Any:
    """Matte VDI-30 pebbled dark tactical polymer for contoured M240B pistol grip & stock."""
    mat, nt, _, bsdf = new_shader_mat("Mat_MG_Polymer_Grip", with_principled=True)
    obj_vec = make_texcoord(nt, hero_root).outputs["Object"]
    n_wear = make_noise(nt, obj_vec, 18.0, detail=5.0, roughness=0.55)
    n_peb = make_noise(nt, obj_vec, 560.0, detail=8.0, roughness=0.68)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 1050.0
    nt.links.new(obj_vec, vor.inputs["Vector"])
    stipple = mix_float(nt, 0.48, n_peb, vor.outputs["Distance"])
    col = mix_rgba(nt, make_map_range(nt, n_wear, 0.28, 0.74, 0.0, 1.0, "SMOOTHSTEP"),
                   (0.022, 0.024, 0.028, 1.0), (0.044, 0.048, 0.054, 1.0))
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(make_map_range(nt, mix_float(nt, 0.35, n_wear, stipple), 0.25, 0.78, 0.56, 0.72), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ("Metallic",), 0.0)
    set_bsdf(bsdf, ("IOR",), 1.49)
    set_dark_tints(bsdf, spec_tint=(0.14, 0.14, 0.16, 1.0), sheen_tint=(0.03, 0.03, 0.035, 1.0), sheen_weight=0.0, spec_ior=0.42)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.28, 0.00045
    nt.links.new(stipple, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_pulse_steel(name: str, hero_root: Any, val_name: str, keyframes: tuple[tuple[int, float], ...]) -> Any:
    """Brushed CNC steel (Emission=0.0 at rest) pulsing warm amber-gold ONLY during active mechanism beat."""
    mat = _build_machined_metal(
        name, hero_root, (0.095, 0.105, 0.120, 1.0), (0.185, 0.200, 0.222, 1.0),
        (0.22, 0.38), 0.95, (0.34, 0.34, 0.36, 1.0), (0.05, 0.05, 0.05, 1.0),
        bead_scale=110.0, streak_scale=(12.0, 120.0, 120.0), streak_fac=0.55,
        aniso=0.56, coat=0.14, coat_rough=0.16, bump_str=0.18, edge_wear=(0.34, 0.36, 0.40, 1.0), edge_max=0.40, grime_str=0.34,
    )
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    set_bsdf(bsdf, ("Emission Color", "Emission"), (1.0, 0.50, 0.05, 1.0))
    nt.links.new(make_value(nt, val_name, 0.0), bsdf.inputs["Emission Strength"])
    hl_node = next(n for n in nt.nodes if n.name == val_name)
    for fi, val in keyframes:
        hl_node.outputs[0].default_value = float(val)
        hl_node.outputs[0].keyframe_insert("default_value", frame=fi)
    return mat


def _build_barrel_hot(hero_root: Any) -> Any:
    """Machined chamber/barrel/fin steel with cherry-red to molten-orange thermal gradient (feathered rear x_zone)."""
    mat = _build_machined_metal(
        "Mat_MG_Barrel_Hot", hero_root, (0.026, 0.030, 0.035, 1.0), (0.068, 0.074, 0.084, 1.0),
        (0.26, 0.52), 0.90, (0.18, 0.19, 0.22, 1.0), (0.04, 0.04, 0.05, 1.0),
        bead_scale=120.0, streak_scale=(10.0, 120.0, 120.0), streak_fac=0.52, aniso=0.52, coat=0.08, bump_str=0.22, grime_str=0.48,
    )
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    obj_vec = make_texcoord(nt, hero_root).outputs["Object"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec, sep.inputs["Vector"])
    x_zone = make_math(nt, "MULTIPLY",
                       s0=make_map_range(nt, sep.outputs["X"], 0.068, 0.115, 0.0, 1.0, "SMOOTHSTEP"),
                       s1=make_map_range(nt, sep.outputs["X"], 0.145, 0.300, 1.0, 0.04, "SMOOTHSTEP"), use_clamp=True)
    r_sq = make_math(nt, "ADD",
                     s0=make_math(nt, "MULTIPLY", s0=sep.outputs["Y"], s1=sep.outputs["Y"]),
                     s1=make_math(nt, "MULTIPLY", s0=sep.outputs["Z"], s1=sep.outputs["Z"]))
    r_grad = make_map_range(nt, make_math(nt, "SQRT", s0=r_sq), 0.006, 0.0225, 1.0, 0.24, "SMOOTHSTEP")
    mottle = make_map_range(nt, make_noise(nt, obj_vec, 56.0, detail=7.0, roughness=0.64), 0.22, 0.80, 0.66, 1.15)
    heat_sock = make_value(nt, "HeatFactor", 0.0)
    heat_node = next(n for n in nt.nodes if n.name == "HeatFactor")
    local_heat = make_math(nt, "MULTIPLY", s0=make_math(nt, "MULTIPLY", s0=make_math(nt, "MULTIPLY", s0=x_zone, s1=r_grad), s1=mottle, use_clamp=True), s1=heat_sock, use_clamp=True)
    glow_col = make_ramp(nt, local_heat, (
        (0.00, (0.015, 0.001, 0.0005, 1.0)), (0.26, (0.300, 0.008, 0.0005, 1.0)),
        (0.62, (0.920, 0.140, 0.0030, 1.0)), (0.92, (1.000, 0.420, 0.0140, 1.0)),
    ))
    nt.links.new(glow_col, bsdf.inputs["Emission Color"])
    nt.links.new(make_math(nt, "MULTIPLY", s0=make_math(nt, "POWER", s0=local_heat, v1=1.45, use_clamp=True), v1=3.6), bsdf.inputs["Emission Strength"])
    for f in sorted(set(list(range(1, C.TOTAL_FRAMES + 1, 15)) + [1, 895, 1376, 1377, 1445, 1551, 1618, 1695, C.TOTAL_FRAMES])):
        heat_node.outputs[0].default_value = float(C.chamber_heat_01(f))
        heat_node.outputs[0].keyframe_insert("default_value", frame=f)
    return mat


def _build_burlap(maps: dict[str, Path], env_root: Any) -> Any:
    """Coarse readable woven burlap sandbags (`hessian_230` @ scale 2.2 + weave 16 + crease AO & desert dust)."""
    mat, nt, _, bsdf = new_shader_mat("Mat_MG_Burlap", with_principled=True)
    obj_vec = make_texcoord(nt, env_root).outputs["Object"]
    vec = make_mapping(nt, obj_vec, (2.2, 2.2, 2.2))
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    bag_tint = make_ramp(nt, oi.outputs["Random"], (
        (0.00, (0.40, 0.31, 0.20, 1.0)), (0.50, (0.56, 0.45, 0.30, 1.0)), (1.00, (0.70, 0.58, 0.40, 1.0)),
    ))
    w_x, w_y = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    w_x.wave_type, w_x.bands_direction, w_x.inputs["Scale"].default_value, w_x.inputs["Distortion"].default_value = "BANDS", "X", 16.0, 2.4
    w_y.wave_type, w_y.bands_direction, w_y.inputs["Scale"].default_value, w_y.inputs["Distortion"].default_value = "BANDS", "Y", 16.0, 2.4
    nt.links.new(vec, w_x.inputs["Vector"])
    nt.links.new(vec, w_y.inputs["Vector"])
    weave = mix_float(nt, 0.5, w_x.outputs["Fac"], w_y.outputs["Fac"])
    dirt = make_map_range(nt, make_noise(nt, obj_vec, 2.6, detail=8.0, roughness=0.72), 0.24, 0.76, 0.0, 1.0, "SMOOTHSTEP")
    col_t = _tex_box(nt, vec, maps["albedo"], False) if "albedo" in maps else (0.50, 0.40, 0.28, 1.0)
    base_col = mix_rgba(nt, 1.0, col_t, bag_tint, blend="MULTIPLY")
    if "ao" in maps:
        base_col = mix_rgba(nt, 0.75, base_col, _tex_box(nt, vec, maps["ao"], True), blend="MULTIPLY")
    base_col = mix_rgba(nt, 0.42, base_col, mix_rgba(nt, weave, (0.20, 0.15, 0.09, 1.0), (0.68, 0.56, 0.38, 1.0)))
    base_col = mix_rgba(nt, 0.34, base_col, mix_rgba(nt, dirt, (0.24, 0.18, 0.12, 1.0), (0.66, 0.54, 0.39, 1.0)))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 8, 0.14
    base_col = mix_rgba(nt, make_map_range(nt, ao.outputs["AO"], 0.15, 0.90, 0.58, 0.0, "SMOOTHSTEP"), base_col, (0.09, 0.07, 0.04, 1.0))
    nt.links.new(base_col, bsdf.inputs["Base Color"])
    r_sock = _tex_box(nt, vec, maps["roughness"], True) if "roughness" in maps else weave
    nt.links.new(make_map_range(nt, r_sock, 0.0, 1.0, 0.86, 0.98), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ("Metallic",), 0.0)
    set_dark_tints(bsdf, spec_tint=(0.18, 0.14, 0.10, 1.0), sheen_tint=(0.20, 0.16, 0.10, 1.0), sheen_weight=0.40, spec_ior=0.16)
    h_sock = _height_sock(nt, vec, maps)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 1.0, 0.0068
    nt.links.new(mix_float(nt, 0.55, h_sock if h_sock is not None else weave, weave), bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_desert_ground(rock_maps: dict[str, Path], gravel_maps: dict[str, Path], env_root: Any) -> Any:
    """Seamless multi-scale 2K `aerial_rocks_04` + `sandy_gravel_02` Mojave firing-lane ground."""
    mat, nt, _, bsdf = new_shader_mat("Mat_MG_Desert_Ground", with_principled=True)
    obj_vec = make_texcoord(nt, env_root).outputs["Object"]
    vec_r, vec_g = make_mapping(nt, obj_vec, (0.32, 0.32, 0.32)), make_mapping(nt, obj_vec, (0.62, 0.62, 0.62), rot=(0.0, 0.0, 0.72))
    macro = make_map_range(nt, make_noise(nt, obj_vec, 0.24, detail=8.0, roughness=0.64, distortion=0.45), 0.30, 0.70, 0.0, 1.0, "SMOOTHSTEP")
    col_r = _tex_box(nt, vec_r, rock_maps["albedo"], False) if "albedo" in rock_maps else (0.48, 0.36, 0.24, 1.0)
    col_g = _tex_box(nt, vec_g, gravel_maps["albedo"], False) if "albedo" in gravel_maps else (0.58, 0.46, 0.32, 1.0)
    tinted = mix_rgba(nt, 1.0, mix_rgba(nt, macro, col_r, col_g), (0.94, 0.84, 0.72, 1.0), blend="MULTIPLY")
    if "ao" in rock_maps:
        tinted = mix_rgba(nt, 0.42, tinted, _tex_box(nt, vec_r, rock_maps["ao"], True), blend="MULTIPLY")
    nt.links.new(tinted, bsdf.inputs["Base Color"])
    r_r = _tex_box(nt, vec_r, rock_maps["roughness"], True) if "roughness" in rock_maps else 0.88
    r_g = _tex_box(nt, vec_g, gravel_maps["roughness"], True) if "roughness" in gravel_maps else 0.92
    nt.links.new(make_map_range(nt, mix_float(nt, macro, r_r, r_g), 0.0, 1.0, 0.82, 0.96), bsdf.inputs["Roughness"])
    h_r, h_g = _height_sock(nt, vec_r, rock_maps), _height_sock(nt, vec_g, gravel_maps)
    if h_r is not None or h_g is not None:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.74, 0.016
        nt.links.new(mix_float(nt, macro, h_r if h_r is not None else 0.5, h_g if h_g is not None else 0.5), bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf(bsdf, ("Metallic",), 0.0)
    set_dark_tints(bsdf, spec_tint=(0.28, 0.24, 0.19, 1.0), sheen_tint=(0.12, 0.10, 0.07, 1.0), sheen_weight=0.0, spec_ior=0.25)
    return mat


def build_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all weathered cinema firearm, sequential beat-pulse steel & desert PBR shaders + AgX VFX."""
    hero, env = pick_root(local_roots, "hero"), pick_root(local_roots, "env") or pick_root(local_roots, "hero")
    pbr = _load_env_pbr_cache()

    sear_hl = _build_pulse_steel("Mat_MG_Sear_Steel", hero, "SearGlow",
                                 ((1, 0.52), (150, 0.64), (195, 0.44), (215, 0.0), (1545, 0.0), (1570, 0.55), (1695, 0.60), (1755, 0.42), (1778, 0.0)))
    bolt_hl = _build_pulse_steel("Mat_MG_Pulse_Bolt", hero, "BoltGlow",
                                 ((1, 0.0), (248, 0.0), (272, 0.56), (315, 0.64), (538, 0.64), (572, 0.42), (596, 0.0), (1800, 0.0)))
    piston_hl = _build_pulse_steel("Mat_MG_Pulse_Piston", hero, "PistonGlow",
                                   ((1, 0.0), (718, 0.0), (742, 0.58), (895, 0.64), (1026, 0.42), (1054, 0.0), (1800, 0.0)))
    feed_hl = _build_pulse_steel("Mat_MG_Pulse_Feed", hero, "FeedGlow",
                                 ((1, 0.0), (1068, 0.0), (1092, 0.58), (1165, 0.65), (1306, 0.42), (1334, 0.0), (1800, 0.0)))

    stencil = _build_machined_metal("Mat_MG_Stencil_Brand", hero, (0.82, 0.80, 0.74, 1.0), (0.94, 0.92, 0.86, 1.0),
                                    (0.30, 0.40), 0.28, (0.50, 0.48, 0.44, 1.0), (0.10, 0.10, 0.09, 1.0), bead_scale=120.0, aniso=0.15, coat=0.04, bump_str=0.08)
    sb = next(n for n in stencil.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    set_bsdf(sb, ("Emission Color", "Emission"), (0.92, 0.90, 0.84, 1.0))
    set_bsdf(sb, ("Emission Strength",), 0.09)

    mats: dict[str, Any] = {
        "gunmetal": _build_machined_metal("Mat_MG_Gunmetal", hero, (0.018, 0.020, 0.024, 1.0), (0.042, 0.045, 0.052, 1.0),
                                          (0.24, 0.58), 0.90, (0.12, 0.13, 0.15, 1.0), (0.03, 0.03, 0.04, 1.0),
                                          bead_scale=130.0, streak_scale=(8.0, 88.0, 88.0), streak_fac=0.40, aniso=0.40,
                                          coat=0.10, coat_rough=0.22, bump_str=0.28, edge_wear=(0.19, 0.21, 0.24, 1.0), edge_max=0.42, grime_str=0.64),
        "receiver_cut": _build_machined_metal("Mat_MG_Receiver_Cut", hero, (0.090, 0.100, 0.114, 1.0), (0.168, 0.180, 0.198, 1.0),
                                              (0.24, 0.40), 0.94, (0.24, 0.27, 0.31, 1.0), (0.04, 0.04, 0.05, 1.0),
                                              bead_scale=95.0, streak_scale=(95.0, 12.0, 95.0), streak_fac=0.60, aniso=0.54,
                                              coat=0.10, coat_rough=0.18, bump_str=0.20, bump_dist=0.00035, grime_str=0.30),
        "steel_machined": _build_machined_metal("Mat_MG_Steel_Machined", hero, (0.125, 0.138, 0.155, 1.0), (0.220, 0.240, 0.268, 1.0),
                                                (0.22, 0.52), 0.94, (0.28, 0.31, 0.35, 1.0), (0.04, 0.04, 0.05, 1.0),
                                                bead_scale=110.0, streak_scale=(10.0, 110.0, 110.0), streak_fac=0.58, aniso=0.56,
                                                coat=0.12, coat_rough=0.16, bump_str=0.22, bump_dist=0.00038, grime_str=0.48),
        "steel_bolt": _build_machined_metal("Mat_MG_Steel_Bolt", hero, (0.045, 0.050, 0.058, 1.0), (0.095, 0.104, 0.116, 1.0),
                                            (0.22, 0.54), 0.94, (0.20, 0.22, 0.26, 1.0), (0.04, 0.04, 0.05, 1.0),
                                            bead_scale=115.0, streak_scale=(10.0, 120.0, 120.0), streak_fac=0.62, aniso=0.58,
                                            coat=0.18, coat_rough=0.14, bump_str=0.22, bump_dist=0.00040,
                                            edge_wear=(0.24, 0.27, 0.31, 1.0), edge_max=0.44, grime_str=0.54),
        "polymer_grip": _build_vdi30_polymer(hero),
        "sear_steel": sear_hl, "hl_bolt": bolt_hl, "hl_piston": piston_hl, "hl_feed": feed_hl, "gold_highlight": bolt_hl,
        "brass_case": _build_machined_metal("Mat_MG_Brass_Case", None, (0.76, 0.54, 0.16, 1.0), (0.98, 0.76, 0.26, 1.0),
                                            (0.11, 0.22), 0.98, (0.94, 0.74, 0.26, 1.0), (0.12, 0.09, 0.03, 1.0),
                                            bead_scale=140.0, streak_scale=(14.0, 140.0, 140.0), streak_fac=0.46, aniso=0.38,
                                            coat=0.24, coat_rough=0.06, bump_str=0.10, bump_dist=0.00020),
        "copper_bullet": _build_machined_metal("Mat_MG_Copper_Bullet", None, (0.72, 0.30, 0.12, 1.0), (0.95, 0.45, 0.20, 1.0),
                                               (0.11, 0.21), 0.98, (0.90, 0.44, 0.22, 1.0), (0.14, 0.06, 0.03, 1.0),
                                               bead_scale=140.0, streak_scale=(14.0, 140.0, 140.0), streak_fac=0.48, aniso=0.42,
                                               coat=0.26, coat_rough=0.06, bump_str=0.09, bump_dist=0.00018),
        "link_dark": _build_machined_metal("Mat_MG_Link_Dark", None, (0.015, 0.017, 0.020, 1.0), (0.036, 0.039, 0.045, 1.0),
                                           (0.42, 0.58), 0.84, (0.07, 0.08, 0.09, 1.0), (0.02, 0.02, 0.025, 1.0),
                                           bead_scale=140.0, streak_fac=0.24, aniso=0.22, coat=0.04, bump_str=0.26, grime_str=0.55),
        "barrel_hot": _build_barrel_hot(hero),
        "burlap": _build_burlap(pbr["hessian_230"], env),
        "desert_ground": _build_desert_ground(pbr["aerial_rocks_04"], pbr["sandy_gravel_02"], env),
        "ammo_can": _build_machined_metal("Mat_MG_Ammo_Can", env, (0.024, 0.034, 0.017, 1.0), (0.052, 0.068, 0.034, 1.0),
                                          (0.48, 0.72), 0.42, (0.12, 0.14, 0.09, 1.0), (0.03, 0.04, 0.02, 1.0),
                                          bead_scale=110.0, streak_fac=0.26, aniso=0.16, coat=0.05, bump_str=0.28,
                                          edge_wear=(0.18, 0.19, 0.17, 1.0), edge_max=0.40, grime_str=0.62),
        "stencil_brand": stencil,
    }
    mats.update(mg_mat_vfx.build_vfx_materials(local_roots))
    return mats


build_all_materials = build_materials
