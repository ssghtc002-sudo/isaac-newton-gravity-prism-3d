"""nuke_materials.py — V5 Real-PBR Ordnance, Mirror Hohlraum, Crystalline Fuel & Desert Shaders (<= 290 lines)."""
from __future__ import annotations

from typing import Any
import cc0_assets as cc0
import nuke_contract as C
from nuke_mat_vfx import (
    build_vfx_materials, bump, link_all, map_range, math_op, mix, new_mat, noise, ramp, shadow_bypass, val, voronoi,
)


def _metal_mat(
    name: str, color: tuple[float, float, float], metallic: float = 0.94, rough: float = 0.22,
    coat: float = 0.12, bump_scale: float = 180.0, bump_str: float = 0.04, aniso: float = 0.0, spec: float | None = None,
) -> Any:
    mat, nodes, links, _, bsdf = new_mat(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = metallic, rough
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if aniso > 0.0 and "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = aniso
    if spec is not None and "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if bump_str > 0.0:
        tc = nodes.new("ShaderNodeTexCoord")
        links.new(bump(nodes, links, noise(nodes, links, tc.outputs["Object"], bump_scale, 7.0), bump_str), bsdf.inputs["Normal"])
    return mat


def _build_simple_glow(
    name: str, rgb: tuple[float, float, float], strength: float,
    metallic: float = 0.25, rough: float = 0.24, coat: float = 0.45,
) -> Any:
    mat = _metal_mat(name, rgb, metallic=metallic, rough=rough, coat=coat, bump_str=0.0)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    links.new(val(nodes, "GlowStrength", strength), bsdf.inputs["Emission Strength"])
    return mat


def _build_casing_pbr() -> Any:
    """Poly Haven `metal_plate` 2K PBR + olive-gunmetal aerospace paint + oil streaks + Pointiness edge-chipping."""
    try:
        maps = cc0.fetch_polyhaven_pbr(C.ASSET_IDS["pbr_metal"], res="2k")
        mat = cc0.build_pbr_material("Mat_Bomb_Casing", maps, scale=2.2, box_projection=True, normal_strength=0.0)
    except Exception:  # noqa: BLE001
        mat = new_mat("Mat_Bomb_Casing")[0]
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    orig_col = bsdf.inputs["Base Color"].links[0].from_socket if bsdf.inputs["Base Color"].is_linked else None
    orig_r = bsdf.inputs["Roughness"].links[0].from_socket if bsdf.inputs["Roughness"].is_linked else None
    geom, tc, mp_oil = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping")
    mp_oil.inputs["Scale"].default_value = (5.5, 5.5, 1.15)
    links.new(tc.outputs["Object"], mp_oil.inputs["Vector"])
    n_grime = noise(nodes, links, tc.outputs["Object"], 9.5, 9.0, 0.65)
    n_oil = noise(nodes, links, mp_oil.outputs["Vector"], 4.2, 9.0, 0.68)
    n_chip = noise(nodes, links, tc.outputs["Object"], 26.0, 10.0, 0.62)
    n_micro = noise(nodes, links, tc.outputs["Object"], 290.0, 8.0, 0.60)
    edge_fac = map_range(nodes, links, math_op(nodes, links, "MULTIPLY", map_range(nodes, links, geom.outputs["Pointiness"], 0.506, 0.576, 0.0, 1.0), n_chip), 0.14, 0.50, 0.0, 1.0)
    paint = mix(nodes, links, "RGBA", n_grime, (0.048, 0.064, 0.054, 1.0), (0.108, 0.136, 0.114, 1.0))
    if orig_col is not None:
        paint = mix(nodes, links, "RGBA", 0.56, paint, orig_col, blend="OVERLAY")
    oil_dark = mix(nodes, links, "RGBA", map_range(nodes, links, n_oil, 0.36, 0.72, 0.25, 0.0), paint, (0.025, 0.032, 0.028, 1.0))
    oil_r = map_range(nodes, links, n_oil, 0.34, 0.74, 0.24, 0.56)
    base_r = mix(nodes, links, "FLOAT", 0.45, oil_r, orig_r) if orig_r is not None else oil_r
    h_b = mix(nodes, links, "FLOAT", 0.42, n_micro, orig_r) if orig_r is not None else n_micro
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.42
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.14, 0.26
    link_all(links, (mix(nodes, links, "RGBA", edge_fac, oil_dark, (0.72, 0.76, 0.80, 1.0)), bsdf.inputs["Base Color"]),
             (mix(nodes, links, "FLOAT", edge_fac, 0.44, 0.95), bsdf.inputs["Metallic"]),
             (mix(nodes, links, "FLOAT", edge_fac, base_r, 0.19), bsdf.inputs["Roughness"]),
             (bump(nodes, links, h_b, 0.078, 0.0012), bsdf.inputs["Normal"]))
    return mat


def _build_hohlraum_gold() -> Any:
    """Mirror-brushed gold radiation channel with named `XRayFlash` electric-violet/cyan Fresnel glow."""
    mat, nodes, links, _, bsdf = new_mat("Mat_Hohlraum_Gold")
    tc, lw, mp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeLayerWeight"), nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value, lw.inputs["Blend"].default_value = (18.0, 18.0, 220.0), 0.38
    links.new(tc.outputs["Object"], mp.inputs["Vector"])
    n_br = noise(nodes, links, mp.outputs["Vector"], 1.0, 8.0, 0.55)
    n_sh = noise(nodes, links, tc.outputs["Object"], 24.0, 8.0, 0.62)
    bsdf.inputs["Metallic"].default_value = 1.0
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.45
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.24, 0.05
    fres = math_op(nodes, links, "POWER", lw.outputs["Facing"], 2.2, clamp=True)
    em_mod = math_op(nodes, links, "MULTIPLY", math_op(nodes, links, "MULTIPLY_ADD", fres, 1.65, 0.35), mix(nodes, links, "FLOAT", 0.38, 1.0, n_sh))
    link_all(links, (mix(nodes, links, "RGBA", n_br, (0.86, 0.62, 0.19, 1.0), (0.98, 0.75, 0.28, 1.0)), bsdf.inputs["Base Color"]),
             (mix(nodes, links, "FLOAT", n_br, 0.065, 0.098), bsdf.inputs["Roughness"]),
             (mix(nodes, links, "RGBA", fres, (0.62, 0.34, 1.0, 1.0), (0.76, 0.94, 1.0, 1.0)), bsdf.inputs["Emission Color"]),
             (math_op(nodes, links, "MULTIPLY", val(nodes, "XRayFlash", 0.0), em_mod), bsdf.inputs["Emission Strength"]),
             (bump(nodes, links, n_br, 0.028, 0.0006), bsdf.inputs["Normal"]))
    return mat


def _build_explosive_mat(
    name: str, col_a: tuple[float, float, float], col_b: tuple[float, float, float],
    fleck_rgb: tuple[float, float, float], rough: float, seam_scale: float, cryst_scale: float,
) -> Any:
    """Machined RDX/Comp-B vs Baratol composite with subtle micro-crystalline grain & fiery shock `DetonateGlow`."""
    mat, nodes, links, _, bsdf = new_mat(name)
    vec = nodes.new("ShaderNodeTexCoord").outputs["Object"]
    vor_c = voronoi(nodes, links, vec, cryst_scale, feature="F1")
    n_wax = noise(nodes, links, vec, 28.0, 9.0, 0.62)
    n_shk = map_range(nodes, links, noise(nodes, links, vec, 8.5, 10.0, 0.68, 1.4), 0.26, 0.76, 0.0, 1.0)
    seam_subtle = math_op(nodes, links, "MULTIPLY", map_range(nodes, links, voronoi(nodes, links, vec, seam_scale * 0.65, feature="DISTANCE_TO_EDGE"), 0.0, 0.025, 1.0, 0.0), 0.28)
    speck = mix(nodes, links, "RGBA", math_op(nodes, links, "MULTIPLY", map_range(nodes, links, vor_c, 0.0, 0.20, 1.0, 0.0), 0.35),
                mix(nodes, links, "RGBA", n_wax, (*col_a, 1.0), (*col_b, 1.0)), (*fleck_rgb, 1.0))
    bsdf.inputs["Metallic"].default_value = 0.04
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.12, 0.32
    em_col = ramp(nodes, links, n_shk, [(0.00, (0.32, 0.02, 0.002, 1.0)), (0.38, (0.98, 0.20, 0.01, 1.0)), (0.72, (1.0, 0.58, 0.04, 1.0)), (0.94, (1.0, 0.94, 0.74, 1.0))])
    em_s = math_op(nodes, links, "MULTIPLY", val(nodes, "DetonateGlow", 0.0), math_op(nodes, links, "MULTIPLY_ADD", n_shk, 0.52, 0.14))
    h_b = mix(nodes, links, "FLOAT", 0.42, vor_c, n_wax)
    link_all(links, (mix(nodes, links, "RGBA", seam_subtle, speck, (0.05, 0.038, 0.028, 1.0)), bsdf.inputs["Base Color"]),
             (mix(nodes, links, "FLOAT", n_wax, rough - 0.06, rough + 0.08), bsdf.inputs["Roughness"]),
             (em_col, bsdf.inputs["Emission Color"]), (em_s, bsdf.inputs["Emission Strength"]), (bump(nodes, links, h_b, 0.16, 0.0014), bsdf.inputs["Normal"]))
    return mat


def _build_fusion_fuel_mat() -> Any:
    """Sleek deep cryogenic sapphire-cyan lithium-deuteride core with soft internal plasma depth (no Voronoi mosaic)."""
    mat, nodes, links, _, bsdf = new_mat("Mat_Fusion_Fuel")
    tc, lw = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    vec = tc.outputs["Object"]
    n_cl = map_range(nodes, links, noise(nodes, links, vec, 6.8, 10.0, 0.62, 0.9), 0.26, 0.78, 0.0, 1.0)
    n_mi = noise(nodes, links, vec, 65.0, 8.0, 0.58)
    bsdf.inputs["Metallic"].default_value = 0.12
    for k, v in (("Coat Weight", 0.90), ("Coat Roughness", 0.05), ("Coat IOR", 1.54), ("Transmission Weight", 0.28)):
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v
    fres = math_op(nodes, links, "POWER", lw.outputs["Fresnel"], 2.4, clamp=True)
    glow_m = math_op(nodes, links, "MAXIMUM", math_op(nodes, links, "MULTIPLY", n_cl, 0.65), fres, clamp=True)
    em_s = math_op(nodes, links, "MULTIPLY", val(nodes, "GlowStrength", 2.2), math_op(nodes, links, "MULTIPLY_ADD", glow_m, 0.42, 0.16))
    link_all(links, (mix(nodes, links, "RGBA", n_cl, (0.012, 0.095, 0.32, 1.0), (0.045, 0.52, 0.86, 1.0)), bsdf.inputs["Base Color"]),
             (mix(nodes, links, "FLOAT", n_cl, 0.08, 0.22), bsdf.inputs["Roughness"]),
             (mix(nodes, links, "RGBA", glow_m, (0.04, 0.42, 0.92, 1.0), (0.42, 0.92, 1.0, 1.0)), bsdf.inputs["Emission Color"]),
             (em_s, bsdf.inputs["Emission Strength"]), (bump(nodes, links, mix(nodes, links, "FLOAT", 0.4, n_cl, n_mi), 0.14, 0.0014), bsdf.inputs["Normal"]))
    return mat


def _build_desert_pbr() -> Any:
    """Poly Haven `aerial_rocks_04` 2K PBR at aerial scale + sharp Mojave canyon strata + rock relief Bump(0.45)."""
    try:
        maps = cc0.fetch_polyhaven_pbr(C.ASSET_IDS["pbr_desert"], res="2k")
        mat = cc0.build_pbr_material("Mat_Desert_Floor", maps, scale=0.014, box_projection=True, normal_strength=0.0)
    except Exception:  # noqa: BLE001
        mat = _metal_mat("Mat_Desert_Floor", (0.44, 0.24, 0.12), metallic=0.0, rough=0.90, coat=0.0, bump_scale=0.04, bump_str=0.35)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    orig_col = bsdf.inputs["Base Color"].links[0].from_socket if bsdf.inputs["Base Color"].is_linked else None
    orig_r = bsdf.inputs["Roughness"].links[0].from_socket if bsdf.inputs["Roughness"].is_linked else None
    tc, sep = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ")
    vec = tc.outputs["Object"]
    links.new(vec, sep.inputs["Vector"])
    n_mac, n_med = noise(nodes, links, vec, 0.0065, 10.0, 0.68, 0.45), noise(nodes, links, vec, 0.028, 10.0, 0.70, 0.25)
    z_band = math_op(nodes, links, "PINGPONG", math_op(nodes, links, "MULTIPLY_ADD", sep.outputs["Z"], 0.045, math_op(nodes, links, "MULTIPLY", n_mac, 1.8)), 1.0)
    strata_f = mix(nodes, links, "FLOAT", 0.34, mix(nodes, links, "FLOAT", 0.42, n_mac, n_med), z_band)
    strata_c = ramp(nodes, links, strata_f, [(0.18, (0.14, 0.052, 0.024, 1.0)), (0.44, (0.42, 0.170, 0.064, 1.0)), (0.70, (0.64, 0.41, 0.20, 1.0)), (0.90, (0.76, 0.60, 0.42, 1.0))])
    base_c = mix(nodes, links, "RGBA", 0.44, mix(nodes, links, "RGBA", 0.65, orig_col, strata_c, blend="OVERLAY"), strata_c, blend="MULTIPLY") if orig_col is not None else strata_c
    rock_h = mix(nodes, links, "FLOAT", 0.42, n_med, voronoi(nodes, links, vec, 0.055, feature="F1"))
    rock_h = mix(nodes, links, "FLOAT", 0.48, rock_h, orig_r) if orig_r is not None else rock_h
    link_all(links, (base_c, bsdf.inputs["Base Color"]), (mix(nodes, links, "FLOAT", strata_f, 0.96, 0.80), bsdf.inputs["Roughness"]),
             (bump(nodes, links, rock_h, 0.45, 2.6), bsdf.inputs["Normal"]))
    return mat


def _build_plutonium_xray_mat(local_root: Any = None) -> Any:
    """Machined champagne-silver plutonium pit with razor-thin Fresnel X-Ray rim (zero center fog) & `HeatGlow`."""
    mat, nodes, links, out, bsdf = new_mat("Mat_Plutonium_Pit")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Emission Color"].default_value = (0.76, 0.79, 0.84, 1.0), (1.0, 0.76, 0.28, 1.0)
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.96, 0.16
    tc, lw = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeLayerWeight")
    if local_root is not None:
        tc.object = local_root
    lw.inputs["Blend"].default_value = 0.30
    lp, geom = nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeNewGeometry")
    m_s = math_op(nodes, links, "MULTIPLY", math_op(nodes, links, "MULTIPLY", math_op(nodes, links, "POWER", lw.outputs["Facing"], 4.4, clamp=True), math_op(nodes, links, "SUBTRACT", 1.0, geom.outputs["Backfacing"])), 2.4)
    xr_em, trans, xr_add, mix_xr = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeAddShader"), nodes.new("ShaderNodeMixShader")
    xr_em.inputs["Color"].default_value = (0.24, 0.84, 1.0, 1.0)
    xr_fac = val(nodes, "XRayFactor", 0.0)
    link_all(links, (val(nodes, "HeatGlow", 0.0), bsdf.inputs["Emission Strength"]),
             (bump(nodes, links, noise(nodes, links, tc.outputs["Object"], 240.0, 7.0), 0.025, 0.0007), bsdf.inputs["Normal"]),
             (m_s, xr_em.inputs["Strength"]), (trans.outputs["BSDF"], xr_add.inputs[0]), (xr_em.outputs["Emission"], xr_add.inputs[1]),
             (xr_fac, mix_xr.inputs["Fac"]), (bsdf.outputs["BSDF"], mix_xr.inputs[1]), (xr_add.outputs["Shader"], mix_xr.inputs[2]))
    shadow_bypass(nodes, links, mix_xr.outputs["Shader"], trans, lp, out, fac=math_op(nodes, links, "MULTIPLY", lp.outputs["Is Shadow Ray"], xr_fac))
    return mat


def _build_pcb_mat() -> Any:
    """Dark emerald avionics PCB with metallic gold trace grid."""
    mat, nodes, links, _, bsdf = new_mat("Mat_Avionics_PCB")
    tc, br = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value, br.inputs["Mortar Size"].default_value, br.inputs["Mortar Smooth"].default_value = 26.0, 0.065, 0.04
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35
    link_all(links, (tc.outputs["Object"], br.inputs["Vector"]),
             (mix(nodes, links, "RGBA", br.outputs["Fac"], (0.02, 0.18, 0.08, 1.0), (0.92, 0.74, 0.24, 1.0)), bsdf.inputs["Base Color"]),
             (mix(nodes, links, "FLOAT", br.outputs["Fac"], 0.06, 0.96), bsdf.inputs["Metallic"]),
             (mix(nodes, links, "FLOAT", br.outputs["Fac"], 0.36, 0.18), bsdf.inputs["Roughness"]),
             (bump(nodes, links, br.outputs["Fac"], 0.06, 0.0008), bsdf.inputs["Normal"]))
    return mat


def _build_cable_mat() -> Any:
    """Ribbed matte charcoal rubber cable jacket."""
    mat, nodes, links, _, bsdf = new_mat("Mat_Cable_Jacket")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = (0.05, 0.055, 0.06, 1.0), 0.0, 0.68
    tc, wv = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value = "BANDS", "Z", 36.0
    link_all(links, (tc.outputs["Object"], wv.inputs["Vector"]), (bump(nodes, links, wv.outputs["Fac"], 0.18, 0.0014), bsdf.inputs["Normal"]))
    return mat


def _build_radiation_foam_mat() -> Any:
    """Translucent micro-cellular amber-cyan dielectric foam with Shadow-Ray bypass."""
    mat, nodes, links, out, bsdf = new_mat("Mat_Radiation_Foam")
    vec = nodes.new("ShaderNodeTexCoord").outputs["Object"]
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.36, 0.02
    bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (0.38, 0.72, 0.84, 1.0), 0.32
    trans, lp, mix_a = nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeMixShader")
    mix_a.inputs["Fac"].default_value = 0.52
    link_all(links, (mix(nodes, links, "RGBA", noise(nodes, links, vec, 14.0, 6.0), (0.82, 0.56, 0.18, 1.0), (0.16, 0.74, 0.88, 1.0)), bsdf.inputs["Base Color"]),
             (bump(nodes, links, voronoi(nodes, links, vec, 95.0, feature="F1"), 0.24, 0.0015), bsdf.inputs["Normal"]),
             (trans.outputs["BSDF"], mix_a.inputs[1]), (bsdf.outputs["BSDF"], mix_a.inputs[2]))
    shadow_bypass(nodes, links, mix_a.outputs["Shader"], trans, lp, out)
    return mat


def build_all_materials(local_root: Any = None) -> dict[str, Any]:
    """Build and return the complete V5.1 material registry (solid PBR + VFX shaders) for `how-nuke-works`."""
    mats: dict[str, Any] = {
        "casing": _build_casing_pbr(),
        "cutaway_edge": _metal_mat("Mat_Cutaway_Edge", (0.78, 0.81, 0.85), metallic=0.96, rough=0.18, coat=0.15),
        "hardware": _metal_mat("Mat_Steel_Hardware", (0.24, 0.26, 0.29), metallic=0.95, rough=0.24),
        "brass": _metal_mat("Mat_Champagne_Brass", (0.95, 0.76, 0.42), metallic=1.0, rough=0.14),
        "copper": _metal_mat("Mat_Copper_Wire", (0.88, 0.42, 0.20), metallic=1.0, rough=0.16),
        "tungsten": _metal_mat("Mat_Tungsten_Tamper", (0.16, 0.18, 0.21), metallic=0.96, rough=0.20),
        "hohlraum": _build_hohlraum_gold(),
        "stage2_casing": _metal_mat("Mat_Stage2_Pusher", (0.20, 0.24, 0.30), metallic=0.92, rough=0.22, coat=0.18),
        "hazard_yellow": _metal_mat("Mat_Hazard_Yellow", (0.86, 0.62, 0.06), metallic=0.18, rough=0.32, coat=0.28, bump_str=0.02),
        "stencil_white": _metal_mat("Mat_Stencil_White", (0.92, 0.90, 0.84), metallic=0.0, rough=0.52, coat=0.0, bump_str=0.01),
        "explosive": _build_explosive_mat("Mat_Explosive_Lens", (0.28, 0.15, 0.05), (0.48, 0.29, 0.10), (0.72, 0.56, 0.32), 0.56, 10.5, 260.0),
        "explosive_inner": _build_explosive_mat("Mat_Explosive_Inner", (0.44, 0.35, 0.17), (0.64, 0.50, 0.27), (0.82, 0.74, 0.52), 0.48, 12.5, 210.0),
        "avionics_pcb": _build_pcb_mat(),
        "cable_jacket": _build_cable_mat(),
        "titanium_rib": _metal_mat("Mat_Titanium_Rib", (0.46, 0.49, 0.54), metallic=0.96, rough=0.22, coat=0.12, aniso=0.38),
        "cobalt_chamber": _metal_mat("Mat_Cobalt_Chamber", (0.002, 0.004, 0.010), metallic=0.0, rough=0.96, coat=0.0, bump_scale=160.0, bump_str=0.01, spec=0.02),
        "radiation_foam": _build_radiation_foam_mat(),
        "plutonium": _build_plutonium_xray_mat(local_root),
        "initiator": _build_simple_glow("Mat_Initiator", (0.20, 0.90, 1.0), 1.5, metallic=0.6, rough=0.16),
        "altimeter_red": _build_simple_glow("Mat_Altimeter_Red", (1.0, 0.08, 0.04), 1.2, metallic=0.1, rough=0.15),
        "seam_glow": _build_simple_glow("Mat_Seam_Glow", (1.0, 0.84, 0.42), 0.0, metallic=0.2, rough=0.18),
        "fusion_fuel": _build_fusion_fuel_mat(),
        "spark_plug": _build_simple_glow("Mat_Spark_Plug", (1.0, 0.72, 0.26), 1.6, metallic=0.85, rough=0.15),
        "proton": _build_simple_glow("Mat_Nucleon_Proton", (0.95, 0.08, 0.04), 3.5, metallic=0.62, rough=0.14, coat=0.75),
        "neutron_nuc": _build_simple_glow("Mat_Nucleon_Neutron", (0.24, 0.62, 1.0), 2.5, metallic=0.78, rough=0.14, coat=0.75),
        "neutron_fast": _build_simple_glow("Mat_Neutron_Fast", (0.12, 0.94, 1.0), 34.0, metallic=0.0, rough=0.08),
        "daughter": _build_simple_glow("Mat_Daughter_Frac", (1.0, 0.56, 0.08), 22.0, metallic=0.15, rough=0.14),
        "hydrogen": _build_simple_glow("Mat_Hydrogen_Atom", (0.14, 0.68, 1.0), 18.0, metallic=0.10, rough=0.12),
        "desert": _build_desert_pbr(),
    }
    mats.update(build_vfx_materials())
    return mats
