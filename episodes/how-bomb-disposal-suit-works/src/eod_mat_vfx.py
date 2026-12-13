"""eod_mat_vfx.py — AgX Shadow-Bypassed VFX, Grounded Fireball Rollout, Clean Mach Front & NIH X-Ray (<= 348 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

from eod_shader_nodes import (
    AMBER_CORE, AMBER_DEEP, AMBER_GOLD, CLINICAL_BLUE, CLINICAL_CYAN,
    EAR_STRESS_HI, EAR_STRESS_LO, RGBA, SOOT_BLACK, VEC3, WHITE_GOLD,
    add_bump, add_em_bypass, domain_warped_noise, facing_core, map_range,
    math_n, mix_n, new_mat, noise, obj_vec, pick_root, set_bsdf, shadow_bypass, vmath,
)

__all__ = [
    "RGBA", "VEC3", "AMBER_DEEP", "AMBER_GOLD", "AMBER_CORE", "WHITE_GOLD", "SOOT_BLACK",
    "CLINICAL_BLUE", "CLINICAL_CYAN", "EAR_STRESS_LO", "EAR_STRESS_HI",
    "pick_root", "new_mat", "set_bsdf", "obj_vec", "noise", "math_n", "vmath",
    "map_range", "mix_n", "add_bump", "shadow_bypass", "domain_warped_noise", "build_vfx_materials",
]


def _build_blast_fireball() -> bpy.types.Material:
    """Opaque deep volcanic-black soot (`albedo<=0.010, soot_cut=0.44`) broken by AgX molten amber-gold fissures."""
    mat, nt, out = new_mat("Mat_EOD_Blast_Fireball")
    soot_cut = 0.44
    o_vec = obj_vec(nt, None, (1.08, 1.08, 1.22))
    turb = domain_warped_noise(nt, o_vec, 2.7, 0.38, 7.8, detail=8.5, rough=0.65, dist=1.45)
    fine = noise(nt, o_vec, 15.0, detail=6.5, rough=0.64, dist=0.72).outputs["Fac"]
    t_mix = mix_n(nt, "FLOAT", 0.24, 0.5, 0.5, a_sock=turb, b_sock=fine)
    fire_m = map_range(nt, t_mix, soot_cut, soot_cut + 0.22, 0.0, 1.0, "SMOOTHSTEP")
    hot_m = map_range(nt, t_mix, soot_cut + 0.14, soot_cut + 0.34, 0.0, 1.0, "SMOOTHSTEP")
    core_f = facing_core(nt, 0.38, 1.25)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)

    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(soot, ((("Base Color",), SOOT_BLACK), (("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.015)))
    add_bump(nt, t_mix, soot, 0.38, 0.022)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = "Fireball_Strength", 24.0
    em = nt.nodes.new("ShaderNodeEmission")
    em_c = mix_n(nt, "RGBA", hot_m, AMBER_DEEP, AMBER_GOLD)
    nt.links.new(em_c, em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", fire_m, map_range(nt, core_f, 0.0, 1.0, 0.36, 1.0, "SMOOTHSTEP")), val.outputs[0]), em.inputs["Strength"])

    m_sf, tr, m_tr = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fire_m, m_sf.inputs["Fac"])
    nt.links.new(soot.outputs["BSDF"], m_sf.inputs[1])
    nt.links.new(em.outputs["Emission"], m_sf.inputs[2])
    op = map_range(nt, math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=1.40, clamp=True), map_range(nt, t_mix, 0.14, 0.62, 0.68, 1.0, "SMOOTHSTEP"), clamp=True), 0.06, 0.58, 0.0, 0.98, "SMOOTHSTEP")
    nt.links.new(op, m_tr.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_tr.inputs[1])
    nt.links.new(m_sf.outputs["Shader"], m_tr.inputs[2])
    shadow_bypass(nt, m_tr.outputs["Shader"], out)
    return mat


def _build_blast_rollout() -> bpy.types.Material:
    """Thick turbulent ground-hugging Mach dust & glowing fire roll-out skirt feathered cleanly to alpha=0."""
    mat, nt, out = new_mat("Mat_EOD_Blast_Rollout")
    raw = obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw, sep.inputs["Vector"])
    r_xy = vmath(nt, "LENGTH", vmath(nt, "MULTIPLY", raw, vec1=(1.0, 1.0, 0.0)))
    r_fade = map_range(nt, r_xy, 1.05, 2.05, 1.0, 0.0, "SMOOTHSTEP")
    z_fade = map_range(nt, sep.outputs["Z"], 0.36, 0.96, 1.0, 0.0, "SMOOTHSTEP")
    fire_r = map_range(nt, r_xy, 0.35, 1.38, 1.0, 0.0, "SMOOTHSTEP")
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (1.1, 1.1, 1.6)), 2.2, 0.38, 6.8, detail=7.5, rough=0.66, dist=1.32)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", r_fade, z_fade, clamp=True), math_n(nt, "POWER", dot_ni, v1=1.25, clamp=True), clamp=True), map_range(nt, wisp, 0.22, 0.72, 0.0, 0.94, "SMOOTHSTEP"), clamp=True)

    fire_m = math_n(nt, "MULTIPLY", fire_r, map_range(nt, wisp, 0.42, 0.74, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, (0.012, 0.010, 0.009, 1.0), (0.34, 0.27, 0.19, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_n(nt, "RGBA", fire_m, AMBER_DEEP, AMBER_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", fire_m, v1=14.0), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.015)))
    add_bump(nt, wisp, bsdf, 0.34, 0.020)
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_smoke_plume() -> bpy.types.Material:
    """Towering deep volcanic soot crown (`albedo<=0.012`) with glowing amber-gold underlit belly crevices."""
    mat, nt, out = new_mat("Mat_EOD_Blast_Smoke_Plume")
    o_vec = obj_vec(nt, None, (0.95, 0.95, 1.15))
    wisp = domain_warped_noise(nt, o_vec, 2.3, 0.42, 6.4, detail=8.0, rough=0.67, dist=1.34)
    geom, op_v = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeValue")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    op_v.name, op_v.outputs[0].default_value = "Smoke_Opacity", 0.97
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=1.25, clamp=True), map_range(nt, wisp, 0.16, 0.66, 0.42, 1.0, "SMOOTHSTEP"), clamp=True), op_v.outputs[0], clamp=True)
    sep_o, sep_n = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, None), sep_o.inputs["Vector"])
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    low_m = map_range(nt, sep_o.outputs["Z"], 0.12, 1.32, 1.0, 0.0, "SMOOTHSTEP")
    down_m = map_range(nt, sep_n.outputs["Z"], -0.82, 0.28, 1.0, 0.0, "SMOOTHSTEP")
    underlit = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", low_m, down_m, clamp=True), map_range(nt, wisp, 0.28, 0.80, 0.22, 1.0, "SMOOTHSTEP"), clamp=True)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, (0.005, 0.005, 0.006, 1.0), (0.018, 0.016, 0.014, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_n(nt, "RGBA", underlit, AMBER_DEEP, AMBER_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", underlit, v1=7.2), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.012), (("Sheen Weight",), 0.0)))
    add_bump(nt, wisp, bsdf, 0.38, 0.026)
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_spark_amber() -> bpy.types.Material:
    """Fine molten orange-amber ballistic micro-sparks & high-speed burning ember streaks."""
    mat, nt, out = new_mat("Mat_EOD_Spark_Amber")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    tail = map_range(nt, sep.outputs["X"], -0.026, 0.022, 0.28, 1.0, "SMOOTHSTEP")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (0.8, 18.0, 18.0)), 6.0, 0.06, 20.0, detail=4.5, rough=0.58, dist=0.80)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", facing_core(nt, 0.38, 1.20), tail, clamp=True), map_range(nt, turb, 0.20, 0.80, 0.55, 1.0, "SMOOTHSTEP"), clamp=True)
    rand_b = map_range(nt, nt.nodes.new("ShaderNodeObjectInfo").outputs["Random"], 0.0, 1.0, 0.55, 1.85, "LINEAR")
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = "Spark_Strength", 34.0
    c1 = mix_n(nt, "RGBA", map_range(nt, sig, 0.14, 0.62, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    c2 = mix_n(nt, "RGBA", map_range(nt, sig, 0.68, 0.98, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, AMBER_CORE, a_sock=c1)
    add_em_bypass(nt, c2, math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", sig, rand_b), val.outputs[0]), out)
    return mat


def _build_spark_microflash() -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_EOD_Spark_MicroFlash")
    core = facing_core(nt, 0.50, 3.4)
    c_col = mix_n(nt, "RGBA", map_range(nt, core, 0.28, 0.94, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_CORE)
    add_em_bypass(nt, c_col, math_n(nt, "MULTIPLY", core, v1=14.0), out)
    return mat


def _build_overpressure_ring() -> bpy.types.Material:
    """Single hyper-clean supersonic Mach shock front: crisp refractive air-warp (IOR 1.04) + razor-thin condensation <= 0.12."""
    mat, nt, out = new_mat("Mat_EOD_Overpressure_Ring")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    z_bot = map_range(nt, sep.outputs["Z"], 0.01, 0.12, 0.0, 1.0, "SMOOTHSTEP")
    z_top = map_range(nt, sep.outputs["Z"], 0.74, 0.99, 1.0, 0.12, "SMOOTHSTEP")
    edge_mask = math_n(nt, "MULTIPLY", z_bot, z_top, clamp=True)
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (3.2, 3.2, 3.8)), 3.6, 0.22, 8.8, detail=6.5, rough=0.58, dist=1.05)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.44
    rim_refr = math_n(nt, "POWER", lw.outputs["Facing"], v1=3.8, clamp=True)
    rim_mist = math_n(nt, "POWER", lw.outputs["Facing"], v1=5.4, clamp=True)
    refr_sig = math_n(nt, "MULTIPLY", edge_mask, rim_refr, clamp=True)
    mist_sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", edge_mask, rim_mist, clamp=True), map_range(nt, wisp, 0.30, 0.84, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)

    op_v, glow_v = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
    op_v.name, op_v.outputs[0].default_value = "Shock_Opacity", 0.11
    glow_v.name, glow_v.outputs[0].default_value = "Shock_Glow", 0.35

    refr = nt.nodes.new("ShaderNodeBsdfRefraction")
    refr.inputs["Color"].default_value, refr.inputs["Roughness"].default_value, refr.inputs["IOR"].default_value = (0.98, 0.99, 1.0, 1.0), 0.006, 1.042
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.08, 0.006
    nt.links.new(wisp, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], refr.inputs["Normal"])

    mist = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(mist, ((("Base Color",), (0.92, 0.94, 0.96, 1.0)), (("Roughness",), 0.72), (("Specular IOR Level", "Specular"), 0.08)))
    tr, m_refr, m_mist = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_n(nt, "MULTIPLY", refr_sig, map_range(nt, op_v.outputs[0], 0.0, 0.12, 0.0, 0.82), clamp=True), m_refr.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_refr.inputs[1])
    nt.links.new(refr.outputs["BSDF"], m_refr.inputs[2])

    nt.links.new(math_n(nt, "MULTIPLY", mist_sig, op_v.outputs[0], clamp=True), m_mist.inputs["Fac"])
    nt.links.new(m_refr.outputs["Shader"], m_mist.inputs[1])
    nt.links.new(mist.outputs["BSDF"], m_mist.inputs[2])

    em, add_em = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    em.inputs["Color"].default_value = (0.92, 0.95, 0.98, 1.0)
    nt.links.new(math_n(nt, "MULTIPLY", mist_sig, glow_v.outputs[0]), em.inputs["Strength"])
    nt.links.new(m_mist.outputs["Shader"], add_em.inputs[0])
    nt.links.new(em.outputs["Emission"], add_em.inputs[1])
    shadow_bypass(nt, add_em.outputs["Shader"], out)
    return mat


def _build_feathered_ground_dust(name: str, col_a: RGBA, col_b: RGBA, x_fade_hi: float, y_fade_hi: float, z_fade_hi: float, default_op: float) -> bpy.types.Material:
    """Softly feathered horizontal concrete dust-scour trail blended to Z=0 (ZERO sharp circular rim!)."""
    mat, nt, out = new_mat(name)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    xf = map_range(nt, math_n(nt, "ABSOLUTE", sep.outputs["X"]), x_fade_hi * 0.35, x_fade_hi, 1.0, 0.0, "SMOOTHSTEP")
    yf = map_range(nt, math_n(nt, "ABSOLUTE", sep.outputs["Y"]), y_fade_hi * 0.40, y_fade_hi, 1.0, 0.0, "SMOOTHSTEP")
    zf = map_range(nt, sep.outputs["Z"], z_fade_hi * 0.22, z_fade_hi, 1.0, 0.0, "SMOOTHSTEP")
    bounds_m = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", xf, yf, clamp=True), zf, clamp=True)
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (1.1, 0.85, 1.8)), 2.1, 0.36, 6.2, detail=7.0, rough=0.68, dist=1.24)
    geom, op_v = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeValue")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    op_v.name, op_v.outputs[0].default_value = "Dust_Opacity", default_op
    w_m = map_range(nt, wisp, 0.24, 0.76, 0.0, 1.0, "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", bounds_m, math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=1.32, clamp=True), w_m, clamp=True), clamp=True), op_v.outputs[0], clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, col_a, col_b), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.97), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02), (("Sheen Weight",), 0.0)))
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_directional_wave_ripple(name: str, val_name: str, default_str: float, c_lo: RGBA, c_hi: RGBA, wave_scale: float) -> bpy.types.Material:
    """Translucent directional pressure wavefront sheet/crescent sweeping through chest or ear canal (ZERO hula-hoops!)."""
    mat, nt, out = new_mat(name)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    r_env = map_range(nt, vmath(nt, "LENGTH", obj_vec(nt, None, (0.5, 4.2, 4.2))), 0.35, 1.0, 1.0, 0.0, "SMOOTHSTEP")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = wave_scale, 1.4
    nt.links.new(obj_vec(nt, None, (3.2, 2.2, 2.2)), wv.inputs["Vector"])
    band = map_range(nt, wv.outputs["Fac"], 0.32, 0.88, 0.0, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    rim = map_range(nt, lw.outputs["Facing"], 0.05, 0.92, 0.25, 1.0, "SMOOTHSTEP")
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", r_env, band, clamp=True), rim, clamp=True)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = val_name, default_str
    add_em_bypass(nt, mix_n(nt, "RGBA", band, c_lo, c_hi), math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_suit_xray_shell(name: str, val_name: str, pow_exp: float, body_op_lo: float, body_op_hi: float) -> bpy.types.Material:
    """Single-wall hollow Fresnel X-ray outline gated strictly to `Transparent Depth == 0` (ZERO solid dark head ball!)."""
    mat, nt, out = new_mat(name)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.44
    rim = math_n(nt, "POWER", lw.outputs["Facing"], v1=pow_exp, clamp=True)
    body_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(body_bsdf, ((("Base Color",), (0.015, 0.028, 0.044, 1.0)), (("Roughness",), 0.30), (("Metallic",), 0.04), (("Specular IOR Level", "Specular"), 0.26)))
    tr, m_body = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(map_range(nt, rim, 0.0, 1.0, body_op_lo, body_op_hi, "SMOOTHSTEP"), m_body.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_body.inputs[1])
    nt.links.new(body_bsdf.outputs["BSDF"], m_body.inputs[2])
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = val_name, 1.05
    em, add_s = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(mix_n(nt, "RGBA", rim, (0.14, 0.52, 0.82, 1.0), CLINICAL_CYAN), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", rim, val.outputs[0]), em.inputs["Strength"])
    nt.links.new(m_body.outputs["Shader"], add_s.inputs[0])
    nt.links.new(em.outputs["Emission"], add_s.inputs[1])
    lp, m_sw = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_n(nt, "LESS_THAN", lp.outputs["Transparent Depth"], v1=0.5), m_sw.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_sw.inputs[1])
    nt.links.new(add_s.outputs["Shader"], m_sw.inputs[2])
    shadow_bypass(nt, m_sw.outputs["Shader"], out)
    return mat


def _build_ribcage_xray() -> bpy.types.Material:
    """Translucent radiographic anatomical bone: matte ivory Fresnel rim with 40-65% shaft transparency (ZERO pasta tubes!)."""
    mat, nt, out = new_mat("Mat_EOD_Ribcage_Xray")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 8, 0.055
    grain = noise(nt, obj_vec(nt, None, (26.0, 26.0, 26.0)), 14.0, detail=5.0, rough=0.60).outputs["Fac"]
    bone_col = mix_n(nt, "RGBA", map_range(nt, ao.outputs["AO"], 0.25, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (0.48, 0.44, 0.36, 1.0), (0.86, 0.82, 0.72, 1.0))
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bone_col, bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.50), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.22), (("Subsurface Weight",), 0.14), (("Emission Strength",), 0.0)))
    add_bump(nt, grain, bsdf, 0.05, 0.00035)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    alpha = map_range(nt, math_n(nt, "POWER", lw.outputs["Facing"], v1=1.45, clamp=True), 0.0, 1.0, 0.34, 0.78, "SMOOTHSTEP")
    tr, m_tr = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m_tr.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_tr.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m_tr.inputs[2])
    shadow_bypass(nt, m_tr.outputs["Shader"], out)
    return mat


def _build_stencil_brand() -> bpy.types.Material:
    """Matte tactical off-white stenciled paint with subtle weathered speckling (ZERO emissive bloom)."""
    mat, nt, bsdf, _ = new_mat("Mat_EOD_Stencil_Brand", principled=True)
    wear = map_range(nt, noise(nt, obj_vec(nt, None, (22.0, 22.0, 22.0)), 18.0, detail=7.0, rough=0.70).outputs["Fac"], 0.56, 0.78, 0.0, 0.24, "SMOOTHSTEP")
    col = mix_n(nt, "RGBA", wear, (0.58, 0.60, 0.54, 1.0), (0.075, 0.088, 0.062, 1.0))
    nt.links.new(col, bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.78), (("Emission Strength",), 0.0), (("Specular IOR Level", "Specular"), 0.12), (("Sheen Weight",), 0.0)))
    add_bump(nt, noise(nt, obj_vec(nt, None), 520.0, detail=5.5, rough=0.64).outputs["Fac"], bsdf, 0.05, 0.00008)
    return mat


def _build_simple_vfx_mats() -> dict[str, Any]:
    """Build ultra-matte obsidian cutaway liner, pulsing crimson armed LED & green laminated visor edge."""
    m_cav, _, b_cav, _ = new_mat("Mat_EOD_Cutaway_Cavity", principled=True)
    set_bsdf(b_cav, ((("Base Color",), (0.007, 0.008, 0.009, 1.0)), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.02)))

    m_led, nt_l, b_led, _ = new_mat("Mat_EOD_Armed_LED", principled=True)
    lv = nt_l.nodes.new("ShaderNodeValue")
    lv.name, lv.outputs[0].default_value = "Armed_LED_Strength", 16.0
    set_bsdf(b_led, ((("Base Color",), (0.65, 0.02, 0.01, 1.0)), (("Roughness",), 0.18), (("Emission Color",), (1.0, 0.03, 0.01, 1.0))))
    nt_l.links.new(lv.outputs[0], b_led.inputs["Emission Strength"])

    m_ve, nt_v, out_v = new_mat("Mat_EOD_Visor_Edge_Green")
    b_ve = nt_v.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(b_ve, ((("Base Color",), (0.05, 0.26, 0.15, 1.0)), (("Roughness",), 0.10), (("IOR",), 1.49), (("Transmission Weight", "Transmission"), 0.56), (("Specular IOR Level", "Specular"), 0.28), (("Coat Weight", "Clearcoat"), 0.20)))
    shadow_bypass(nt_v, b_ve.outputs["BSDF"], out_v, tint=(0.65, 0.92, 0.78, 1.0))

    m_cb, nt_cb, out_cb = new_mat("Mat_EOD_Clinical_Backing")
    geom = nt_cb.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt_cb, "ABSOLUTE", vmath(nt_cb, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    b_cb = nt_cb.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(b_cb, ((("Base Color",), (0.006, 0.012, 0.020, 1.0)), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.01)))
    tr_cb, mx_cb = nt_cb.nodes.new("ShaderNodeBsdfTransparent"), nt_cb.nodes.new("ShaderNodeMixShader")
    nt_cb.links.new(math_n(nt_cb, "MULTIPLY", math_n(nt_cb, "POWER", dot_ni, v1=1.40, clamp=True), v1=0.46, clamp=True), mx_cb.inputs["Fac"])
    nt_cb.links.new(tr_cb.outputs["BSDF"], mx_cb.inputs[1])
    nt_cb.links.new(b_cb.outputs["BSDF"], mx_cb.inputs[2])
    shadow_bypass(nt_cb, mx_cb.outputs["Shader"], out_cb)
    return {"cutaway_cavity": m_cav, "armed_led": m_led, "visor_edge_green": m_ve, "clinical_backing": m_cb}


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all AgX-calibrated, 100% local-space & shadow-bypassed VFX/diegetic shaders for Ep #18 V2.1."""
    _ = local_roots
    return {
        "blast_fireball": _build_blast_fireball(),
        "blast_rollout": _build_blast_rollout(),
        "blast_smoke_plume": _build_smoke_plume(),
        "spark_amber": _build_spark_amber(),
        "spark_microflash": _build_spark_microflash(),
        "ceramic_puff": _build_feathered_ground_dust("Mat_EOD_Ceramic_Puff", (0.36, 0.35, 0.33, 1.0), (0.68, 0.66, 0.62, 1.0), 0.052, 0.052, 0.052, 0.52),
        "overpressure_ring": _build_overpressure_ring(),
        "blast_dust_plume": _build_feathered_ground_dust("Mat_EOD_Blast_Dust_Plume", (0.14, 0.11, 0.085, 1.0), (0.48, 0.38, 0.26, 1.0), 2.10, 2.10, 0.92, 0.78),
        "mach_ground_dust": _build_feathered_ground_dust("Mat_EOD_Mach_Ground_Dust", (0.24, 0.22, 0.19, 1.0), (0.58, 0.53, 0.45, 1.0), 1.35, 1.35, 0.54, 0.84),
        "lung_pressure_glow": _build_directional_wave_ripple("Mat_EOD_Lung_Pressure_Glow", "Lung_Stress_Glow", 1.35, (0.28, 0.72, 1.0, 1.0), (0.76, 0.94, 1.0, 1.0), 9.5),
        "ear_stress_glow": _build_directional_wave_ripple("Mat_EOD_Ear_Stress_Glow", "Ear_Stress_Glow", 2.4, EAR_STRESS_LO, EAR_STRESS_HI, 22.0),
        "suit_xray_shell": _build_suit_xray_shell("Mat_EOD_Suit_Xray_Shell", "Xray_Shell_Strength", 3.4, 0.06, 0.38),
        "cranium_xray": _build_suit_xray_shell("Mat_EOD_Cranium_Xray", "Cranium_Xray_Strength", 3.8, 0.02, 0.34),
        "ribcage_xray": _build_ribcage_xray(),
        "stencil_brand": _build_stencil_brand(),
        **_build_simple_vfx_mats(),
    }
