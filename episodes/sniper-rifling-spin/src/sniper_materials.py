"""sniper_materials.py — Episode #3 (`sniper-rifling-spin`) Feature-Film Hard-Surface & Ballistic PBR Shaders.

Blender 5.3.0 Cycles safe: `ShaderNodeMix` indices (`[2]/[3]` FLOAT, `[6]/[7]` RGBA -> `[2]`),
fine bead-blasted parkerized gunmetal steel, VDI-30 stippled tactical polymer, warm brushed copper
`.50 BMG` jacket with spiral engraving bite marks, and heat-annealed military brass casing.
"""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parent.parent.parent / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import sniper_contract as C  # noqa: E402
import sniper_mat_vfx as MV  # noqa: E402


def _pick_hero_root(local_roots: dict[str, Any] | None) -> Any:
    if not local_roots:
        return None
    if local_roots.get("hero") is not None:
        return local_roots["hero"]
    return next((v for v in local_roots.values() if v is not None), None)


def _bump(nt: Any, height: Any, bsdf: Any, strength: float, dist: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(height, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _voronoi_smooth_f1(nt: Any, vec: Any, scale: float, smoothness: float = 0.25) -> Any:
    vn = nt.nodes.new("ShaderNodeTexVoronoi")
    vn.feature = "SMOOTH_F1"
    vn.inputs["Scale"].default_value = float(scale)
    if "Smoothness" in vn.inputs:
        vn.inputs["Smoothness"].default_value = float(smoothness)
    nt.links.new(vec, vn.inputs["Vector"])
    return vn.outputs["Distance"]


def _build_rifle_chassis(hero: Any) -> bpy.types.Material:
    """Dark tactical OD green VDI-30 pebbled polymer (`albedo ~(0.065, 0.082, 0.052)`, `Rough 0.56`, zero beige wash)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sniper_Rifle_Chassis", principled=True)
    vec = MV.obj_vec(nt, hero)
    pebble_ns = MV.noise(nt, vec, 520.0, detail=8.0, rough=0.70).outputs["Fac"]
    pebble_v = _voronoi_smooth_f1(nt, vec, 1080.0, smoothness=0.16)
    macro = MV.noise(nt, vec, 26.0, detail=5.0, rough=0.60).outputs["Fac"]

    # Deep military OD green (G clearly dominates R so golden-hour sun reads dark OD, NEVER beige-cream!)
    f_var, _, _, olive_var = MV.mix_c(nt, a=(0.044, 0.062, 0.032, 1.0), b=(0.065, 0.082, 0.050, 1.0))
    nt.links.new(MV.map_r(nt, macro, 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP"), f_var)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    edge_wear = MV.map_r(nt, geom.outputs["Pointiness"], 0.560, 0.625, 0.0, 0.18, "SMOOTHSTEP")
    f_ed, ed_a, _, olive_ed = MV.mix_c(nt, b=(0.072, 0.088, 0.056, 1.0))
    nt.links.new(edge_wear, f_ed)
    nt.links.new(olive_var, ed_a)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.038
    f_ao, _, ao_b, col = MV.mix_c(nt, a=(0.014, 0.020, 0.010, 1.0))
    nt.links.new(MV.map_r(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP"), f_ao)
    nt.links.new(olive_ed, ao_b)
    nt.links.new(col, bsdf.inputs["Base Color"])

    # VDI-30 pebbled polymer roughness centered at 0.56 (0.50..0.62) with tinted low specular (kills sun washout)
    _, r_a, r_b, r_mix = MV.mix_f(nt, fac=0.40)
    nt.links.new(pebble_ns, r_a)
    nt.links.new(macro, r_b)
    r_base = MV.map_r(nt, r_mix, 0.22, 0.78, 0.51, 0.62)
    f_re, re_a, _, r_final = MV.mix_f(nt, b=0.46)
    nt.links.new(edge_wear, f_re)
    nt.links.new(r_base, re_a)
    nt.links.new(r_final, bsdf.inputs["Roughness"])

    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0),
        (("Specular IOR Level", "Specular"), 0.20),
        (("Specular Tint",), (0.42, 0.48, 0.36, 1.0)),
        (("IOR",), 1.49),
    ))
    _, p_a, p_b, pebble_h = MV.mix_f(nt, fac=0.50)
    nt.links.new(pebble_ns, p_a)
    nt.links.new(pebble_v, p_b)
    _bump(nt, pebble_h, bsdf, 0.78, 0.00110)
    return mat


def _build_steel_machined(hero: Any) -> bpy.types.Material:
    """Matte charcoal-black parkerized steel (`albedo 0.032`, `Metallic 0.88`, `Rough 0.34`, dark F82 Specular Tint)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sniper_Steel_Machined", principled=True)
    vec = MV.obj_vec(nt, hero)
    bead = MV.noise(nt, vec, 960.0, detail=8.0, rough=0.70).outputs["Fac"]
    brushed = MV.noise(nt, MV.obj_vec(nt, hero, (14.0, 280.0, 280.0)), 3.6, detail=6.0, rough=0.58).outputs["Fac"]
    oil_film = MV.noise(nt, vec, 26.0, detail=5.0, rough=0.60, dist=0.35).outputs["Fac"]

    # Matte charcoal-black parkerized phosphate finish (`0.012` crevices .. `0.032` flats, subtle worn edge `<= 0.046`)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.022
    f_ao, _, _, gunmetal = MV.mix_c(nt, a=(0.012, 0.013, 0.015, 1.0), b=(0.030, 0.032, 0.036, 1.0))
    nt.links.new(MV.map_r(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"), f_ao)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    edge_mask = MV.map_r(nt, geom.outputs["Pointiness"], 0.578, 0.640, 0.0, 0.22, "SMOOTHSTEP")
    f_ed, ed_a, _, steel_col = MV.mix_c(nt, b=(0.044, 0.047, 0.052, 1.0))
    nt.links.new(edge_mask, f_ed)
    nt.links.new(gunmetal, ed_a)
    nt.links.new(steel_col, bsdf.inputs["Base Color"])

    # Matte parkerized roughness centered at 0.34 (0.30..0.38)
    _, g_a, g_b, g_mix = MV.mix_f(nt, fac=0.36)
    nt.links.new(bead, g_a)
    nt.links.new(brushed, g_b)
    _, r_a, r_b, r_oil = MV.mix_f(nt, fac=0.28)
    nt.links.new(g_mix, r_a)
    nt.links.new(oil_film, r_b)
    nt.links.new(MV.map_r(nt, r_oil, 0.20, 0.80, 0.30, 0.38), bsdf.inputs["Roughness"])

    # Dark F82 Specular Tint eliminates Blender 5.3 white grazing-edge washout on dark parkerized tubes & muzzle brake
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.88),
        (("Specular IOR Level", "Specular"), 0.24),
        (("Specular Tint",), (0.14, 0.15, 0.17, 1.0)),
        (("Anisotropic",), 0.28),
        (("Coat Weight", "Clearcoat"), 0.0),
    ))
    _bump(nt, g_mix, bsdf, 0.14, 0.00025)
    return mat


def _build_cutaway_silver(hero: Any) -> bpy.types.Material:
    """Razor-sharp CNC-milled polished silver cross-section edge on cutaway barrel, receiver & bolt."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sniper_Cutaway_Silver", principled=True)
    mill = MV.noise(nt, MV.obj_vec(nt, hero, (22.0, 420.0, 420.0)), 4.0, detail=6.0, rough=0.46).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), (0.82, 0.85, 0.90, 1.0)), (("Metallic",), 0.99), (("Anisotropic",), 0.56),
                       (("Coat Weight", "Clearcoat"), 0.24), (("Coat Roughness", "Clearcoat Roughness"), 0.035)))
    nt.links.new(MV.map_r(nt, mill, 0.20, 0.80, 0.075, 0.135), bsdf.inputs["Roughness"])
    _bump(nt, mill, bsdf, 0.04, 0.00009)
    return mat


def _build_bore_steel(hero: Any) -> bpy.types.Material:
    """Bright CNC brushed machined steel interior bore channel creating sharp contrast vs matte black outer barrel."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sniper_Bore_Steel", principled=True)
    hone = MV.noise(nt, MV.obj_vec(nt, hero, (12.0, 360.0, 360.0)), 3.8, detail=6.0, rough=0.48).outputs["Fac"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.008
    f_ao, _, _, bore_col = MV.mix_c(nt, a=(0.24, 0.27, 0.31, 1.0), b=(0.54, 0.58, 0.64, 1.0))
    nt.links.new(MV.map_r(nt, ao.outputs["AO"], 0.15, 0.90, 0.0, 1.0, "SMOOTHSTEP"), f_ao)
    nt.links.new(bore_col, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.98), (("Anisotropic",), 0.65), (("Coat Weight", "Clearcoat"), 0.22),
                       (("Coat Roughness", "Clearcoat Roughness"), 0.07)))
    nt.links.new(MV.map_r(nt, hone, 0.2, 0.8, 0.14, 0.21), bsdf.inputs["Roughness"])
    _bump(nt, hone, bsdf, 0.055, 0.00010)
    return mat


def _build_rifling_land_glow(hero: Any) -> bpy.types.Material:
    """Crystal-clear broached bright brushed chrome-steel spiral rifling lands (gleaming specular crests)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sniper_Rifling_Land_Glow", principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, hero, (14.0, 380.0, 380.0)), 4.4, detail=7.0, rough=0.46).outputs["Fac"]
    crest = MV.map_r(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Pointiness"], 0.504, 0.556, 0.0, 1.0, "SMOOTHSTEP")
    f_c, _, _, land_col = MV.mix_c(nt, a=(0.58, 0.62, 0.68, 1.0), b=(0.94, 0.96, 0.99, 1.0))
    nt.links.new(crest, f_c)
    nt.links.new(land_col, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.99), (("Anisotropic",), 0.64), (("Coat Weight", "Clearcoat"), 0.30),
                       (("Coat Roughness", "Clearcoat Roughness"), 0.03)))
    f_r, r_a, _, r_fin = MV.mix_f(nt, b=0.050)
    nt.links.new(crest, f_r)
    nt.links.new(MV.map_r(nt, grain, 0.2, 0.8, 0.085, 0.14), r_a)
    nt.links.new(r_fin, bsdf.inputs["Roughness"])
    _bump(nt, grain, bsdf, 0.045, 0.00010)
    return mat


def _build_animated_chrome_pulse(
    name: str, base_rgb: tuple[float, float, float], rough: float, keys: tuple[tuple[int, float], ...],
) -> bpy.types.Material:
    """Machined chrome striker/trigger steel with keyframed vivid diegetic amber-gold highlight pulse."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (*base_rgb, 1.0)), (("Metallic",), 0.98), (("Roughness",), rough),
                       (("Anisotropic",), 0.45), (("Coat Weight", "Clearcoat"), 0.28),
                       (("Coat Roughness", "Clearcoat Roughness"), 0.04), (("Emission Color", "Emission"), (1.0, 0.54, 0.035, 1.0))))
    val = nt.nodes.new("ShaderNodeValue")
    val.outputs[0].default_value = 0.0
    for f, strength in keys:
        val.outputs[0].default_value = float(strength)
        val.outputs[0].keyframe_insert("default_value", frame=f)
    nt.links.new(val.outputs[0], bsdf.inputs["Emission Strength"])
    return mat


def _build_copper_bullet() -> bpy.types.Material:
    """Ultra-rich warm brushed copper `.50 BMG` FMJ jacket with deep gleaming helical rifling bite tracks."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sniper_Copper_Bullet", principled=True)
    vec = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    theta = MV.math_n(nt, "ARCTAN2", s0=sep.outputs["Z"], s1=sep.outputs["Y"])
    pitch = (2.0 * math.pi * C.RIFLING_TURNS) / C.BARREL_LEN
    phase = MV.math_n(nt, "SUBTRACT",
                      s0=MV.math_n(nt, "MULTIPLY", s0=theta, v1=float(C.RIFLING_LANDS)),
                      s1=MV.math_n(nt, "MULTIPLY", s0=sep.outputs["X"], v1=float(C.RIFLING_LANDS) * pitch))
    cos_p = MV.math_n(nt, "COSINE", s0=phase)
    shank_mask = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.map_r(nt, sep.outputs["X"], 0.0022, 0.0068, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    groove = MV.math_n(nt, "MULTIPLY", s0=MV.map_r(nt, cos_p, 0.50, 0.94, 0.0, 1.0, "SMOOTHSTEP"), s1=shank_mask, clamp=True)
    shear_edge = MV.math_n(nt, "MULTIPLY", s0=MV.map_r(nt, cos_p, 0.28, 0.56, 0.0, 1.0, "SMOOTHSTEP"),
                           s1=MV.math_n(nt, "SUBTRACT", v0=1.0, s1=groove, clamp=True), clamp=True)
    shear_edge = MV.math_n(nt, "MULTIPLY", s0=shear_edge, s1=shank_mask, clamp=True)

    grain = MV.noise(nt, MV.obj_vec(nt, None, (620.0, 18.0, 18.0)), 2.8, detail=7.0, rough=0.52).outputs["Fac"]
    f_c1, _, _, col_g = MV.mix_c(nt, a=(0.96, 0.41, 0.13, 1.0), b=(0.34, 0.10, 0.026, 1.0))
    nt.links.new(groove, f_c1)
    f_c2, c2_a, _, col_final = MV.mix_c(nt, b=(1.0, 0.70, 0.30, 1.0))
    nt.links.new(shear_edge, f_c2)
    nt.links.new(col_g, c2_a)
    nt.links.new(col_final, bsdf.inputs["Base Color"])

    f_r1, r1_a, _, r_g = MV.mix_f(nt, b=0.25)
    nt.links.new(groove, f_r1)
    nt.links.new(MV.map_r(nt, grain, 0.2, 0.8, 0.11, 0.17), r1_a)
    f_r2, r2_a, _, r_fin = MV.mix_f(nt, b=0.060)
    nt.links.new(shear_edge, f_r2)
    nt.links.new(r_g, r2_a)
    nt.links.new(r_fin, bsdf.inputs["Roughness"])

    MV.set_bsdf(bsdf, (
        (("Metallic",), 1.0),
        (("Anisotropic",), 0.38),
        (("Coat Weight", "Clearcoat"), 0.07),
        (("Coat Roughness", "Clearcoat Roughness"), 0.045),
    ))
    _, h_a, h_b, h_mix = MV.mix_f(nt, fac=0.86)
    nt.links.new(grain, h_a)
    nt.links.new(MV.math_n(nt, "SUBTRACT", v0=1.0, s1=groove, clamp=True), h_b)
    _bump(nt, h_mix, bsdf, 0.46, 0.00028)
    return mat


def _build_copper_engraved() -> bpy.types.Material:
    """Gleaming freshly-sheared raw burnished copper for the physical helical rifling engraving edges."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sniper_Copper_Engraved", principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, None, (24.0, 380.0, 380.0)), 3.2, detail=6.0, rough=0.46).outputs["Fac"]
    MV.set_bsdf(bsdf, (
        (("Base Color",), (1.0, 0.62, 0.24, 1.0)),
        (("Metallic",), 1.0),
        (("Anisotropic",), 0.46),
        (("Coat Weight", "Clearcoat"), 0.10),
        (("Coat Roughness", "Clearcoat Roughness"), 0.035),
    ))
    nt.links.new(MV.map_r(nt, grain, 0.2, 0.8, 0.070, 0.120), bsdf.inputs["Roughness"])
    _bump(nt, grain, bsdf, 0.06, 0.00008)
    return mat


def _build_brass_casing() -> bpy.types.Material:
    """Ultra-rich `.50 BMG` drawn brass cartridge casing with authentic heat-annealed neck discoloration."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sniper_Brass_Casing", principled=True)
    vec = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    grain = MV.noise(nt, MV.obj_vec(nt, None, (720.0, 16.0, 16.0)), 2.8, detail=6.0, rough=0.50).outputs["Fac"]
    ann_band = MV.map_r(nt, sep.outputs["X"], -0.202, -0.186, 0.0, 1.0, "SMOOTHSTEP")
    ann_neck = MV.map_r(nt, sep.outputs["X"], -0.189, -0.174, 0.0, 1.0, "SMOOTHSTEP")
    f_b1, _, _, brass_sh = MV.mix_c(nt, a=(0.96, 0.72, 0.21, 1.0), b=(0.56, 0.34, 0.24, 1.0))
    nt.links.new(ann_band, f_b1)
    f_b2, b2_a, _, brass_col = MV.mix_c(nt, b=(0.74, 0.46, 0.16, 1.0))
    nt.links.new(ann_neck, f_b2)
    nt.links.new(brass_sh, b2_a)
    nt.links.new(brass_col, bsdf.inputs["Base Color"])

    r_grain = MV.map_r(nt, grain, 0.2, 0.8, 0.095, 0.145)
    f_r, r_a, _, r_fin = MV.mix_f(nt, b=0.22)
    nt.links.new(MV.math_n(nt, "MULTIPLY", s0=ann_band, v1=0.65, clamp=True), f_r)
    nt.links.new(r_grain, r_a)
    nt.links.new(r_fin, bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.99), (("Anisotropic",), 0.22), (("Coat Weight", "Clearcoat"), 0.18), (("Coat Roughness", "Clearcoat Roughness"), 0.04)))
    _bump(nt, grain, bsdf, 0.025, 0.00006)
    return mat


def _build_brand_white(hero: Any) -> bpy.types.Material:
    """Razor-sharp laser-etched matte titanium-silver (`Emission 0.52`, zero bloom halo) for `GOYAL S MO • .50`."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sniper_Brand_White", principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, hero), 900.0, detail=5.0).outputs["Fac"]
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.94, 0.96, 0.99, 1.0)),
        (("Metallic",), 0.22),
        (("Coat Weight", "Clearcoat"), 0.08),
        (("Coat Roughness", "Clearcoat Roughness"), 0.22),
        (("Emission Color", "Emission"), (0.94, 0.96, 1.0, 1.0)),
        (("Emission Strength",), 0.52),
    ))
    nt.links.new(MV.map_r(nt, grain, 0.2, 0.8, 0.28, 0.36), bsdf.inputs["Roughness"])
    _bump(nt, grain, bsdf, 0.035, 0.00007)
    return mat


def _build_muzzle_brake_steel(hero: Any) -> bpy.types.Material:
    """Dedicated dark matte charcoal-black parkerized steel (`albedo 0.025`, `Rough 0.44`) for the dual-baffle brake."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sniper_Muzzle_Brake_Steel", principled=True)
    bead = MV.noise(nt, MV.obj_vec(nt, hero), 1100.0, detail=8.0, rough=0.72).outputs["Fac"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.018
    f_ao, _, _, col = MV.mix_c(nt, a=(0.008, 0.009, 0.010, 1.0), b=(0.024, 0.025, 0.028, 1.0))
    nt.links.new(MV.map_r(nt, ao.outputs["AO"], 0.18, 0.90, 0.0, 1.0, "SMOOTHSTEP"), f_ao)
    nt.links.new(col, bsdf.inputs["Base Color"]); nt.links.new(MV.map_r(nt, bead, 0.20, 0.80, 0.40, 0.48), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.76), (("Specular IOR Level", "Specular"), 0.18),
                       (("Specular Tint",), (0.10, 0.11, 0.13, 1.0)), (("Coat Weight", "Clearcoat"), 0.0)))
    _bump(nt, bead, bsdf, 0.16, 0.00028); return mat


def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all Cycles + AgX materials for Episode #3 (`sniper-rifling-spin`, V4 Master Polish)."""
    hero = _pick_hero_root(local_roots)
    mats = {
        "rifle_chassis": _build_rifle_chassis(hero),
        "steel_machined": _build_steel_machined(hero),
        "muzzle_brake_steel": _build_muzzle_brake_steel(hero),
        "cutaway_silver": _build_cutaway_silver(hero),
        "bore_steel": _build_bore_steel(hero),
        "rifling_land_glow": _build_rifling_land_glow(hero),
        "firing_pin_chrome": _build_animated_chrome_pulse(
            "Mat_Sniper_FiringPin_Chrome", (0.86, 0.89, 0.94), 0.065,
            ((1, 0.0), (12, 0.0), (20, 3.2), (30, 7.2), (34, 8.0), (44, 4.5), (54, 3.0), (84, 0.0)),
        ),
        "trigger_chrome": _build_animated_chrome_pulse(
            "Mat_Sniper_Trigger_Chrome", (0.76, 0.79, 0.84), 0.14,
            ((1, 0.45), (10, 1.8), (18, 3.2), (28, 3.6), (36, 1.6), (52, 0.6), (72, 0.0)),
        ),
        "brass_cut_rim": _build_animated_chrome_pulse(
            "Mat_Sniper_Brass_CutRim", (1.0, 0.84, 0.38), 0.075, ((1, 0.0),),
        ),
        "copper_bullet": _build_copper_bullet(),
        "copper_engraved": _build_copper_engraved(),
        "brass_casing": _build_brass_casing(),
        "brand_white": _build_brand_white(hero),
    }
    mats.update(MV.build_vfx_materials(hero))
    return mats
