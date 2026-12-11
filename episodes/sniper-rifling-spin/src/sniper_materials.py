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
    """Tactical matte olive-charcoal VDI-30 stippled composite polymer stock (ZERO diamond plate)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sniper_Rifle_Chassis", principled=True)
    vec = MV.obj_vec(nt, hero)
    pebble_ns = MV.noise(nt, vec, 560.0, detail=7.0, rough=0.65).outputs["Fac"]
    pebble_v = _voronoi_smooth_f1(nt, vec, 1150.0, smoothness=0.22)
    macro = MV.noise(nt, vec, 32.0, detail=4.0, rough=0.56).outputs["Fac"]

    # Deep tactical olive-charcoal fiberglass composite with subtle resin mottling + local AO + edge sheen
    f_var, _, _, olive_var = MV.mix_c(nt, a=(0.022, 0.028, 0.020, 1.0), b=(0.040, 0.050, 0.035, 1.0))
    nt.links.new(MV.map_r(nt, macro, 0.24, 0.76, 0.0, 1.0, "SMOOTHSTEP"), f_var)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    edge_wear = MV.map_r(nt, geom.outputs["Pointiness"], 0.545, 0.595, 0.0, 0.22, "SMOOTHSTEP")
    f_ed, ed_a, _, olive_ed = MV.mix_c(nt, b=(0.068, 0.080, 0.062, 1.0))
    nt.links.new(edge_wear, f_ed)
    nt.links.new(olive_var, ed_a)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.026
    f_ao, _, ao_b, col = MV.mix_c(nt, a=(0.009, 0.012, 0.008, 1.0))
    nt.links.new(MV.map_r(nt, ao.outputs["AO"], 0.20, 0.92, 0.0, 1.0, "SMOOTHSTEP"), f_ao)
    nt.links.new(olive_ed, ao_b)
    nt.links.new(col, bsdf.inputs["Base Color"])

    # Matte VDI-30 polymer roughness (0.50..0.68), slightly burnished on grip/cheek high points
    _, r_a, r_b, r_mix = MV.mix_f(nt, fac=0.42)
    nt.links.new(pebble_ns, r_a)
    nt.links.new(macro, r_b)
    r_base = MV.map_r(nt, r_mix, 0.22, 0.78, 0.56, 0.70)
    f_re, re_a, _, r_final = MV.mix_f(nt, b=0.46)
    nt.links.new(edge_wear, f_re)
    nt.links.new(r_base, re_a)
    nt.links.new(r_final, bsdf.inputs["Roughness"])

    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0),
        (("Specular IOR Level", "Specular"), 0.34),
        (("IOR",), 1.49),
    ))
    # Authentic VDI-30 pebbled composite bump: Noise(560) + Voronoi Smooth F1(1150) -> 0.0006m
    _, p_a, p_b, pebble_h = MV.mix_f(nt, fac=0.45)
    nt.links.new(pebble_ns, p_a)
    nt.links.new(pebble_v, p_b)
    _bump(nt, pebble_h, bsdf, 0.42, 0.00060)
    return mat


def _build_steel_machined(hero: Any) -> bpy.types.Material:
    """Fine bead-blasted parkerized gunmetal steel (`Rough 0.24-0.38`, `Aniso 0.45`, `Pointiness` edge wear, oil sheen)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sniper_Steel_Machined", principled=True)
    vec = MV.obj_vec(nt, hero)
    bead = MV.noise(nt, vec, 960.0, detail=8.0, rough=0.68).outputs["Fac"]
    brushed = MV.noise(nt, MV.obj_vec(nt, hero, (14.0, 280.0, 280.0)), 3.6, detail=6.0, rough=0.56).outputs["Fac"]
    oil_film = MV.noise(nt, vec, 28.0, detail=5.0, rough=0.58, dist=0.35).outputs["Fac"]

    # Deep parkerized dark gunmetal flats + local AO depth + sharp CNC Pointiness bevel edge wear (>0.555)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.015
    f_ao, _, _, gunmetal = MV.mix_c(nt, a=(0.015, 0.017, 0.021, 1.0), b=(0.044, 0.050, 0.058, 1.0))
    nt.links.new(MV.map_r(nt, ao.outputs["AO"], 0.22, 0.94, 0.0, 1.0, "SMOOTHSTEP"), f_ao)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    edge_mask = MV.map_r(nt, geom.outputs["Pointiness"], 0.555, 0.605, 0.0, 0.42, "SMOOTHSTEP")
    f_ed, ed_a, _, steel_col = MV.mix_c(nt, b=(0.24, 0.26, 0.30, 1.0))
    nt.links.new(edge_mask, f_ed)
    nt.links.new(gunmetal, ed_a)
    nt.links.new(steel_col, bsdf.inputs["Base Color"])

    # Bead-blasted + subtle oil-sheen roughness strictly inside 0.24..0.38
    _, g_a, g_b, g_mix = MV.mix_f(nt, fac=0.38)
    nt.links.new(bead, g_a)
    nt.links.new(brushed, g_b)
    _, r_a, r_b, r_oil = MV.mix_f(nt, fac=0.30)
    nt.links.new(g_mix, r_a)
    nt.links.new(oil_film, r_b)
    nt.links.new(MV.map_r(nt, r_oil, 0.20, 0.80, 0.24, 0.38), bsdf.inputs["Roughness"])

    # Subtle protective gun-oil clearcoat sheen (modulated by oil film macro noise)
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.94),
        (("Anisotropic",), 0.45),
        (("Coat Weight", "Clearcoat"), 0.16),
    ))
    if "Coat Roughness" in bsdf.inputs:
        nt.links.new(MV.map_r(nt, oil_film, 0.20, 0.80, 0.18, 0.32), bsdf.inputs["Coat Roughness"])
    _bump(nt, g_mix, bsdf, 0.085, 0.00018)
    return mat


def _build_rifling_land_glow(hero: Any) -> bpy.types.Material:
    """Razor-sharp broached steel helical rifling lands with polished metallic crests & crisp cyan highlight."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sniper_Rifling_Land_Glow", principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, hero, (16.0, 320.0, 320.0)), 4.2, detail=7.0, rough=0.52).outputs["Fac"]
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    crest = MV.map_r(nt, geom.outputs["Pointiness"], 0.505, 0.560, 0.0, 1.0, "SMOOTHSTEP")

    # Machined dark-cobalt steel flanks -> razor-bright silver-cyan broached land crests
    f_c, _, _, land_col = MV.mix_c(nt, a=(0.18, 0.30, 0.44, 1.0), b=(0.66, 0.86, 1.0, 1.0))
    nt.links.new(crest, f_c)
    nt.links.new(land_col, bsdf.inputs["Base Color"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.32
    em_fac = MV.math_n(nt, "ADD", s0=MV.map_r(nt, lw.outputs["Facing"], 0.0, 1.0, 0.22, 0.58, "SMOOTHSTEP"),
                       s1=MV.math_n(nt, "MULTIPLY", s0=crest, v1=0.38), clamp=True)
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.96),
        (("Anisotropic",), 0.54),
        (("Coat Weight", "Clearcoat"), 0.24),
        (("Coat Roughness", "Clearcoat Roughness"), 0.06),
        (("Emission Color", "Emission"), (0.24, 0.66, 1.0, 1.0)),
    ))
    nt.links.new(MV.map_r(nt, grain, 0.2, 0.8, 0.09, 0.16), bsdf.inputs["Roughness"])
    nt.links.new(em_fac, bsdf.inputs["Emission Strength"])
    _bump(nt, grain, bsdf, 0.05, 0.00012)
    return mat


def _build_copper_bullet() -> bpy.types.Material:
    """Ultra-rich warm brushed copper `.50 BMG` FMJ jacket with gleaming helical copper-engraving bite marks."""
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
    # Bearing surface mask: rifling bites into cylindrical shank (X < +0.0045m), clean polished ogive tip ahead
    shank_mask = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.map_r(nt, sep.outputs["X"], 0.0020, 0.0065, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    groove = MV.math_n(nt, "MULTIPLY", s0=MV.map_r(nt, cos_p, 0.56, 0.96, 0.0, 1.0, "SMOOTHSTEP"), s1=shank_mask, clamp=True)
    # Freshly sheared bright raw-copper lip right along the edge of each rifling land bite!
    shear_edge = MV.math_n(nt, "MULTIPLY", s0=MV.map_r(nt, cos_p, 0.34, 0.62, 0.0, 1.0, "SMOOTHSTEP"),
                           s1=MV.math_n(nt, "SUBTRACT", v0=1.0, s1=groove, clamp=True), clamp=True)
    shear_edge = MV.math_n(nt, "MULTIPLY", s0=shear_edge, s1=shank_mask, clamp=True)

    # Fine circumferential brushed copper grain (high X frequency, smooth around Y/Z)
    grain = MV.noise(nt, MV.obj_vec(nt, None, (580.0, 18.0, 18.0)), 2.8, detail=7.0, rough=0.54).outputs["Fac"]
    # Deep burnished copper -> darker recessed groove -> gleaming raw copper-gold sheared bite rim
    f_c1, _, _, col_g = MV.mix_c(nt, a=(0.95, 0.40, 0.13, 1.0), b=(0.46, 0.16, 0.045, 1.0))
    nt.links.new(groove, f_c1)
    f_c2, c2_a, _, col_final = MV.mix_c(nt, b=(1.0, 0.64, 0.26, 1.0))
    nt.links.new(shear_edge, f_c2)
    nt.links.new(col_g, c2_a)
    nt.links.new(col_final, bsdf.inputs["Base Color"])

    # Roughness: 0.12..0.18 brushed jacket, 0.22 inside groove, razor-bright 0.075 on sheared bite edge
    f_r1, r1_a, _, r_g = MV.mix_f(nt, b=0.22)
    nt.links.new(groove, f_r1)
    nt.links.new(MV.map_r(nt, grain, 0.2, 0.8, 0.12, 0.18), r1_a)
    f_r2, r2_a, _, r_fin = MV.mix_f(nt, b=0.075)
    nt.links.new(shear_edge, f_r2)
    nt.links.new(r_g, r2_a)
    nt.links.new(r_fin, bsdf.inputs["Roughness"])

    # Keep Coat Weight low (0.06) so pure fiery metallic copper reflects without white plastic washout!
    MV.set_bsdf(bsdf, (
        (("Metallic",), 1.0),
        (("Anisotropic",), 0.34),
        (("Coat Weight", "Clearcoat"), 0.06),
        (("Coat Roughness", "Clearcoat Roughness"), 0.05),
    ))
    _, h_a, h_b, h_mix = MV.mix_f(nt, fac=0.82)
    nt.links.new(grain, h_a)
    nt.links.new(MV.math_n(nt, "SUBTRACT", v0=1.0, s1=groove, clamp=True), h_b)
    _bump(nt, h_mix, bsdf, 0.34, 0.00022)
    return mat


def _build_copper_engraved() -> bpy.types.Material:
    """Gleaming freshly-sheared raw burnished copper for the physical helical rifling engraving edges."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sniper_Copper_Engraved", principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, None, (24.0, 380.0, 380.0)), 3.2, detail=6.0, rough=0.48).outputs["Fac"]
    MV.set_bsdf(bsdf, (
        (("Base Color",), (1.0, 0.56, 0.21, 1.0)),
        (("Metallic",), 1.0),
        (("Anisotropic",), 0.42),
        (("Coat Weight", "Clearcoat"), 0.08),
        (("Coat Roughness", "Clearcoat Roughness"), 0.04),
    ))
    nt.links.new(MV.map_r(nt, grain, 0.2, 0.8, 0.085, 0.135), bsdf.inputs["Roughness"])
    _bump(nt, grain, bsdf, 0.06, 0.00008)
    return mat


def _build_brass_casing() -> bpy.types.Material:
    """Ultra-rich `.50 BMG` drawn brass cartridge casing with authentic heat-annealed neck discoloration."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sniper_Brass_Casing", principled=True)
    vec = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    grain = MV.noise(nt, MV.obj_vec(nt, None, (720.0, 16.0, 16.0)), 2.8, detail=6.0, rough=0.50).outputs["Fac"]

    # Military `.50 BMG` casings run X=-0.248..-0.174; real factory heat-annealing tints shoulder/neck (-0.200..-0.174)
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

    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.99),
        (("Anisotropic",), 0.22),
        (("Coat Weight", "Clearcoat"), 0.18),
        (("Coat Roughness", "Clearcoat Roughness"), 0.04),
    ))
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


def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all 13 Cycles + AgX materials for Episode #3 (`sniper-rifling-spin`)."""
    hero = _pick_hero_root(local_roots)
    mats = {
        "rifle_chassis": _build_rifle_chassis(hero),
        "steel_machined": _build_steel_machined(hero),
        "rifling_land_glow": _build_rifling_land_glow(hero),
        "copper_bullet": _build_copper_bullet(),
        "copper_engraved": _build_copper_engraved(),
        "brass_casing": _build_brass_casing(),
        "brand_white": _build_brand_white(hero),
    }
    mats.update(MV.build_vfx_materials(hero))
    return mats
