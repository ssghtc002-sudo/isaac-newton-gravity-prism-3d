"""eod_mat_vfx.py — Feathered AgX Fireball Shells, Multi-Layer Mach Shock, Rooster-Tail Dust & Medical X-Ray (<= 345 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

from eod_shader_nodes import (
    AMBER_CORE, AMBER_DEEP, AMBER_GOLD, CLINICAL_BLUE, CLINICAL_CYAN, CRIMSON_STRESS,
    EAR_STRESS_HI, EAR_STRESS_LO, RGBA, SOOT_BLACK, TEAL_XRAY, VEC3, WHITE_GOLD,
    add_bump, add_em_bypass, build_clearing_smoke, build_simple_vfx_mats,
    domain_warped_noise, facing_core, map_range,
    math_n, mix_n, new_mat, noise, obj_vec, pick_root, set_bsdf, shadow_bypass, vmath,
)

__all__ = [
    "RGBA", "VEC3", "AMBER_DEEP", "AMBER_GOLD", "AMBER_CORE", "WHITE_GOLD", "SOOT_BLACK",
    "CLINICAL_BLUE", "CLINICAL_CYAN", "CRIMSON_STRESS", "EAR_STRESS_LO", "EAR_STRESS_HI", "TEAL_XRAY",
    "pick_root", "new_mat", "set_bsdf", "obj_vec", "noise", "math_n", "vmath",
    "map_range", "mix_n", "add_bump", "shadow_bypass", "domain_warped_noise", "build_vfx_materials",
]


def _build_blast_firecore() -> bpy.types.Material:
    """Feathered AgX molten amber-gold combustion core (`em 10-13`, `abs(dot(N,I))^2.15 * noise`, zero crust)."""
    mat, nt, out = new_mat("Mat_EOD_Blast_FireCore")
    o_vec = obj_vec(nt, None, (0.95, 0.95, 1.10))
    turb = domain_warped_noise(nt, o_vec, 1.35, 0.34, 3.1, detail=6.5, rough=0.60, dist=0.72)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    feath = math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=2.15, clamp=True), map_range(nt, turb, 0.22, 0.76, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = "FireCore_Strength", 12.2
    em = nt.nodes.new("ShaderNodeEmission")
    c_mid = mix_n(nt, "RGBA", map_range(nt, turb, 0.36, 0.72, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, turb, 0.68, 0.92, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, AMBER_CORE, a_sock=c_mid), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", feath, val.outputs[0]), em.inputs["Strength"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(map_range(nt, feath, 0.04, 0.62, 0.0, 0.94, "SMOOTHSTEP"), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_blast_fireball() -> bpy.types.Material:
    """Feathered AgX molten amber-gold mantle (`em 9-12, soot_cut=0.42`, `abs(dot(N,I))^2.1 * noise`) in dark soot."""
    mat, nt, out = new_mat("Mat_EOD_Blast_Fireball")
    soot_cut = 0.42
    o_vec = obj_vec(nt, None, (0.92, 0.92, 1.05))
    turb = domain_warped_noise(nt, o_vec, 1.55, 0.36, 3.6, detail=7.0, rough=0.62, dist=0.78)
    fine = noise(nt, o_vec, 7.5, detail=5.5, rough=0.62, dist=0.45).outputs["Fac"]
    t_mix = mix_n(nt, "FLOAT", 0.22, 0.5, 0.5, a_sock=turb, b_sock=fine)
    fire_m = map_range(nt, t_mix, soot_cut, soot_cut + 0.24, 0.0, 1.0, "SMOOTHSTEP")
    hot_m = map_range(nt, t_mix, soot_cut + 0.14, soot_cut + 0.34, 0.0, 1.0, "SMOOTHSTEP")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    core_w = math_n(nt, "POWER", dot_ni, v1=2.10, clamp=True)

    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(soot, ((("Base Color",), SOOT_BLACK), (("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.012)))
    add_bump(nt, t_mix, soot, 0.30, 0.018)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = "Fireball_Strength", 10.6
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", hot_m, AMBER_DEEP, AMBER_GOLD), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", fire_m, map_range(nt, dot_ni, 0.12, 0.88, 0.42, 1.0, "SMOOTHSTEP")), val.outputs[0]), em.inputs["Strength"])

    m_sf, tr, m_tr = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fire_m, m_sf.inputs["Fac"])
    nt.links.new(soot.outputs["BSDF"], m_sf.inputs[1])
    nt.links.new(em.outputs["Emission"], m_sf.inputs[2])
    op = map_range(nt, math_n(nt, "MULTIPLY", core_w, map_range(nt, t_mix, 0.18, 0.68, 0.25, 1.0, "SMOOTHSTEP"), clamp=True), 0.05, 0.56, 0.0, 0.94, "SMOOTHSTEP")
    nt.links.new(op, m_tr.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_tr.inputs[1])
    nt.links.new(m_sf.outputs["Shader"], m_tr.inputs[2])
    shadow_bypass(nt, m_tr.outputs["Shader"], out)
    return mat


def _build_blast_rollout() -> bpy.types.Material:
    """LOCKED feathered ground-hugging charcoal soot & molten ember roll-out skirt seamlessly meeting Z=0."""
    mat, nt, out = new_mat("Mat_EOD_Blast_Rollout")
    raw = obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw, sep.inputs["Vector"])
    r_xy = vmath(nt, "LENGTH", vmath(nt, "MULTIPLY", raw, vec1=(1.0, 1.0, 0.0)))
    r_fade = map_range(nt, r_xy, 0.95, 2.02, 1.0, 0.0, "SMOOTHSTEP")
    z_fade = map_range(nt, sep.outputs["Z"], 0.34, 0.94, 1.0, 0.0, "SMOOTHSTEP")
    fire_r = map_range(nt, r_xy, 0.30, 1.25, 1.0, 0.0, "SMOOTHSTEP")
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (0.95, 0.95, 1.4)), 1.6, 0.34, 4.2, detail=6.5, rough=0.64, dist=0.82)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", r_fade, z_fade, clamp=True), math_n(nt, "POWER", dot_ni, v1=1.85, clamp=True), clamp=True), map_range(nt, wisp, 0.24, 0.74, 0.0, 0.88, "SMOOTHSTEP"), clamp=True)

    fire_m = math_n(nt, "MULTIPLY", fire_r, map_range(nt, wisp, 0.46, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, (0.010, 0.009, 0.009, 1.0), (0.18, 0.14, 0.10, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_n(nt, "RGBA", fire_m, AMBER_DEEP, AMBER_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", fire_m, v1=8.5), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.012)))
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_smoke_plume() -> bpy.types.Material:
    """Volcanic charcoal soot crown softened against pure-black clip via subtle charcoal-amber atmospheric rim scatter."""
    mat, nt, out = new_mat("Mat_EOD_Blast_Smoke_Plume")
    o_vec = obj_vec(nt, None, (0.85, 0.85, 1.02))
    wisp = domain_warped_noise(nt, o_vec, 1.65, 0.38, 4.4, detail=7.5, rough=0.66, dist=0.92)
    geom, op_v = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeValue")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    op_v.name, op_v.outputs[0].default_value = "Smoke_Opacity", 0.88
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=2.05, clamp=True), map_range(nt, wisp, 0.22, 0.72, 0.14, 0.96, "SMOOTHSTEP"), clamp=True), op_v.outputs[0], clamp=True)
    sep_o, sep_n = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, None), sep_o.inputs["Vector"])
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    low_m = map_range(nt, sep_o.outputs["Z"], 0.12, 1.15, 1.0, 0.16, "SMOOTHSTEP")
    down_m = map_range(nt, sep_n.outputs["Z"], -0.85, 0.22, 1.0, 0.18, "SMOOTHSTEP")
    rim_s = map_range(nt, math_n(nt, "SUBTRACT", v0=1.0, s1=dot_ni, clamp=True), 0.25, 0.85, 0.0, 0.45, "SMOOTHSTEP")
    underlit = math_n(nt, "ADD", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", low_m, down_m, clamp=True), map_range(nt, wisp, 0.34, 0.82, 0.08, 1.0, "SMOOTHSTEP"), clamp=True), math_n(nt, "MULTIPLY", rim_s, map_range(nt, wisp, 0.40, 0.85, 0.0, 0.22, "SMOOTHSTEP"), clamp=True), clamp=True)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, (0.018, 0.017, 0.017, 1.0), (0.052, 0.044, 0.036, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_n(nt, "RGBA", underlit, (0.45, 0.16, 0.03, 1.0), AMBER_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", underlit, v1=2.1), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.012), (("Sheen Weight",), 0.0)))
    add_bump(nt, wisp, bsdf, 0.32, 0.022)
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_spark_amber() -> bpy.types.Material:
    """Molten orange-amber ballistic micro-sparks & high-speed burning ember streaks."""
    mat, nt, out = new_mat("Mat_EOD_Spark_Amber")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    tail = map_range(nt, sep.outputs["X"], -0.026, 0.022, 0.28, 1.0, "SMOOTHSTEP")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (0.8, 18.0, 18.0)), 6.0, 0.06, 20.0, detail=4.5, rough=0.58, dist=0.80)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", facing_core(nt, 0.38, 1.20), tail, clamp=True), map_range(nt, turb, 0.20, 0.80, 0.55, 1.0, "SMOOTHSTEP"), clamp=True)
    rand_b = map_range(nt, nt.nodes.new("ShaderNodeObjectInfo").outputs["Random"], 0.0, 1.0, 0.60, 1.75, "LINEAR")
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = "Spark_Strength", 28.0
    c1 = mix_n(nt, "RGBA", map_range(nt, sig, 0.14, 0.62, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    c2 = mix_n(nt, "RGBA", map_range(nt, sig, 0.68, 0.98, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, AMBER_CORE, a_sock=c1)
    add_em_bypass(nt, c2, math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", sig, rand_b), val.outputs[0]), out)
    return mat


def _build_spark_microflash() -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_EOD_Spark_MicroFlash")
    core = facing_core(nt, 0.50, 3.4)
    add_em_bypass(nt, mix_n(nt, "RGBA", map_range(nt, core, 0.28, 0.94, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_CORE), math_n(nt, "MULTIPLY", core, v1=12.0), out)
    return mat


def _build_overpressure_ring(name: str = "Mat_EOD_Overpressure_Ring", val_op: str = "Shock_Opacity", val_gl: str = "Shock_Glow", rim_pow: float = 5.6, ior: float = 1.016, max_alpha: float = 0.14) -> bpy.types.Material:
    """Single ultra-thin feathered optical Mach shockfront (`alpha <= 0.14` limb only, `0.0` center, ZERO glass bowl!)."""
    mat, nt, out = new_mat(name)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    # High smooth floor feather (Z 0.05..0.28 -> 0..1) so shockfront melts into turbulent Mach collar with ZERO floor line!
    z_bot = map_range(nt, sep.outputs["Z"], 0.05, 0.28, 0.0, 1.0, "SMOOTHSTEP")
    z_top = map_range(nt, sep.outputs["Z"], 0.62, 0.96, 1.0, 0.0, "SMOOTHSTEP")
    edge_mask = math_n(nt, "MULTIPLY", z_bot, z_top, clamp=True)
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (2.2, 2.2, 2.8)), 2.2, 0.36, 5.8, detail=7.0, rough=0.66, dist=1.15)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.44
    # Grazing Fresnel limb ONLY (`0.0` in center, soft noise-broken wispy vapor halo at outer silhouette!)
    rim_graze = math_n(nt, "POWER", lw.outputs["Facing"], v1=rim_pow, clamp=True)
    mist_sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", edge_mask, rim_graze, clamp=True), map_range(nt, wisp, 0.26, 0.80, 0.15, 1.0, "SMOOTHSTEP"), clamp=True)

    op_v, glow_v = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
    op_v.name, op_v.outputs[0].default_value = val_op, max_alpha
    glow_v.name, glow_v.outputs[0].default_value = val_gl, 0.28

    mist = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(mist, ((("Base Color",), (0.84, 0.88, 0.92, 1.0)), (("Roughness",), 0.94), (("Specular IOR Level", "Specular"), 0.01)))
    tr, m_mist = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_n(nt, "MULTIPLY", mist_sig, op_v.outputs[0], clamp=True), m_mist.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_mist.inputs[1])
    nt.links.new(mist.outputs["BSDF"], m_mist.inputs[2])

    em, add_em = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    em.inputs["Color"].default_value = (0.78, 0.87, 0.96, 1.0)
    nt.links.new(math_n(nt, "MULTIPLY", mist_sig, glow_v.outputs[0]), em.inputs["Strength"])
    nt.links.new(m_mist.outputs["Shader"], add_em.inputs[0])
    nt.links.new(em.outputs["Emission"], add_em.inputs[1])
    shadow_bypass(nt, add_em.outputs["Shader"], out)
    return mat


def _build_feathered_ground_dust(name: str, col_a: RGBA, col_b: RGBA, r_in_fade: float, r_out_fade: float, z_fade_hi: float, default_op: float, dot_pow: float = 1.65, wisp_lo: float = 0.22, local_puff: bool = False) -> bpy.types.Material:
    """Feathered turbulent ground-hugging dust plume (`alpha=0` strictly inside bounds -> ZERO tarmac clip lines!)."""
    mat, nt, out = new_mat(name)
    raw = obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw, sep.inputs["Vector"])
    if local_puff:
        r_3d = vmath(nt, "LENGTH", vmath(nt, "MULTIPLY", raw, vec1=(0.82, 0.82, 1.05)))
        rad_m = map_range(nt, r_3d, 0.30, 0.86, 1.0, 0.0, "SMOOTHSTEP")
        zf = map_range(nt, sep.outputs["Z"], -0.35, 0.02, 0.0, 1.0, "SMOOTHSTEP")
        bounds_m = math_n(nt, "MULTIPLY", rad_m, zf, clamp=True)
    else:
        r_xy = vmath(nt, "LENGTH", vmath(nt, "MULTIPLY", raw, vec1=(1.0, 1.0, 0.0)))
        r_in_m = map_range(nt, r_xy, max(0.0, r_in_fade * 0.82), max(0.04, r_in_fade * 1.12), 0.0, 1.0, "SMOOTHSTEP") if r_in_fade > 0.0 else None
        r_out_m = map_range(nt, r_xy, r_out_fade * 0.65, r_out_fade * 0.96, 1.0, 0.0, "SMOOTHSTEP")
        rad_m = math_n(nt, "MULTIPLY", r_in_m, r_out_m, clamp=True) if r_in_m is not None else r_out_m
        zf = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], 0.015, 0.14, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], z_fade_hi * 0.28, z_fade_hi, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
        bounds_m = math_n(nt, "MULTIPLY", rad_m, zf, clamp=True)
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (1.35, 1.35, 1.85)), 2.2, 0.44, 5.8, detail=7.5, rough=0.72, dist=1.32)
    geom, op_v = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeValue")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    op_v.name, op_v.outputs[0].default_value = "Dust_Opacity", default_op
    w_m = map_range(nt, wisp, wisp_lo, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", bounds_m, math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=dot_pow, clamp=True), w_m, clamp=True), clamp=True), op_v.outputs[0], clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, col_a, col_b), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.97), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.015), (("Sheen Weight",), 0.0)))
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_barotrauma_wave(name: str, val_name: str, default_str: float, c_lo: RGBA, c_hi: RGBA, rim_pow: float = 1.9, max_alpha: float = 0.34) -> bpy.types.Material:
    """Delegate to visceral feathered Fresnel barotrauma wave shader in eod_mat_organic."""
    import eod_mat_organic as MO

    return MO.build_barotrauma_wave(name, val_name, default_str, c_lo, c_hi, rim_pow=rim_pow, max_alpha=max_alpha)


def _build_chest_barotrauma_shell(name: str, val_name: str, default_str: float, c_amber: RGBA, c_crimson: RGBA, max_alpha: float = 0.34) -> bpy.types.Material:
    """Delegate to sweeping feathered translucent chest pressure-wave shell shader in eod_mat_organic."""
    import eod_mat_organic as MO

    return MO.build_chest_barotrauma_shell(name, val_name, default_str, c_amber, c_crimson, max_alpha=max_alpha)


def _build_suit_xray_shell(name: str, val_name: str, pow_exp: float, body_op_lo: float, body_op_hi: float, max_trans_depth: float = 0.5, rim_col: RGBA = TEAL_XRAY) -> bpy.types.Material:
    """Single-sided dark-teal Fresnel X-ray (`Backfacing -> Transparent`, crisp clean EOD outer silhouette)."""
    mat, nt, out = new_mat(name)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.40
    rim = math_n(nt, "POWER", lw.outputs["Facing"], v1=pow_exp, clamp=True)
    body_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(body_bsdf, ((("Base Color",), (0.003, 0.015, 0.022, 1.0)), (("Roughness",), 0.28), (("Metallic",), 0.04), (("Specular IOR Level", "Specular"), 0.14)))
    tr, m_body = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(map_range(nt, rim, 0.0, 1.0, body_op_lo, body_op_hi, "SMOOTHSTEP"), m_body.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_body.inputs[1])
    nt.links.new(body_bsdf.outputs["BSDF"], m_body.inputs[2])
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = val_name, 1.05
    em, add_s = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(mix_n(nt, "RGBA", rim, (0.03, 0.28, 0.38, 1.0), rim_col), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", rim, val.outputs[0]), em.inputs["Strength"])
    nt.links.new(m_body.outputs["Shader"], add_s.inputs[0])
    nt.links.new(em.outputs["Emission"], add_s.inputs[1])
    lp = nt.nodes.new("ShaderNodeLightPath")
    front_ok = math_n(nt, "MULTIPLY", math_n(nt, "SUBTRACT", v0=1.0, s1=geom.outputs["Backfacing"], clamp=True), math_n(nt, "LESS_THAN", lp.outputs["Transparent Depth"], v1=max_trans_depth), clamp=True)
    m_sw = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(front_ok, m_sw.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_sw.inputs[1])
    nt.links.new(add_s.outputs["Shader"], m_sw.inputs[2])
    shadow_bypass(nt, m_sw.outputs["Shader"], out)
    return mat


def _build_ribcage_xray(name: str = "Mat_EOD_Ribcage_Xray", tint_a: RGBA = (0.46, 0.42, 0.35, 1.0), tint_b: RGBA = (0.86, 0.82, 0.74, 1.0), op_lo: float = 0.24, op_hi: float = 0.44, rim_em: float = 0.18) -> bpy.types.Material:
    """Single-sided clinical ivory skeletal CT bone PBR (`alpha ~0.24-0.44` so heart/lungs/cochlea shine unobstructed!)."""
    mat, nt, out = new_mat(name)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 8, 0.045
    grit = noise(nt, obj_vec(nt, None, (28.0, 28.0, 28.0)), 20.0, detail=6.0, rough=0.66).outputs["Fac"]
    bone_col = mix_n(nt, "RGBA", map_range(nt, ao.outputs["AO"], 0.18, 0.90, 0.0, 1.0, "SMOOTHSTEP"), tint_a, tint_b)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.44
    fres = math_n(nt, "POWER", lw.outputs["Facing"], v1=1.65, clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bone_col, bsdf.inputs["Base Color"])
    add_bump(nt, grit, bsdf, 0.14, 0.0005)
    set_bsdf(bsdf, ((("Roughness",), 0.50), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.24), (("Subsurface Weight",), 0.12), (("Subsurface Scale",), 0.006), (("Emission Color",), tint_b)))
    nt.links.new(math_n(nt, "MULTIPLY", fres, v1=rim_em), bsdf.inputs["Emission Strength"])
    raw_a = map_range(nt, fres, 0.0, 1.0, op_lo, op_hi, "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", raw_a, math_n(nt, "SUBTRACT", v0=1.0, s1=geom.outputs["Backfacing"], clamp=True), clamp=True)
    tr, m_tr = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m_tr.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_tr.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m_tr.inputs[2])
    shadow_bypass(nt, m_tr.outputs["Shader"], out)
    return mat


def _build_stencil_brand() -> bpy.types.Material:
    """LOCKED matte tactical off-white stenciled paint with subtle weathered speckling (ZERO emissive bloom)."""
    mat, nt, bsdf, _ = new_mat("Mat_EOD_Stencil_Brand", principled=True)
    wear = map_range(nt, noise(nt, obj_vec(nt, None, (22.0, 22.0, 22.0)), 18.0, detail=7.0, rough=0.70).outputs["Fac"], 0.56, 0.78, 0.0, 0.22, "SMOOTHSTEP")
    nt.links.new(mix_n(nt, "RGBA", wear, (0.62, 0.64, 0.58, 1.0), (0.075, 0.088, 0.062, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.78), (("Emission Strength",), 0.0), (("Specular IOR Level", "Specular"), 0.12), (("Sheen Weight",), 0.0)))
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all AgX-calibrated, 100% local-space & shadow-bypassed VFX/diegetic shaders for Ep #18 V2.9."""
    import eod_mat_organic as MO

    _ = local_roots
    return {
        "blast_firecore": _build_blast_firecore(),
        "blast_fireball": _build_blast_fireball(),
        "blast_rollout": _build_blast_rollout(),
        "blast_smoke_plume": _build_smoke_plume(),
        "clearing_smoke": build_clearing_smoke(),
        "chest_smoke_wisp": MO.build_chest_smoke_wisp(),
        "trachea_cartilage": MO.build_trachea_cartilage(),
        "spark_amber": _build_spark_amber(),
        "spark_microflash": _build_spark_microflash(),
        "kevlar_kinetic_ring": _build_barotrauma_wave("Mat_EOD_Kevlar_Kinetic_Ring", "Kevlar_Ring_Glow", 3.6, AMBER_DEEP, AMBER_GOLD, rim_pow=1.8, max_alpha=0.22),
        "overpressure_ring": _build_overpressure_ring("Mat_EOD_Overpressure_Ring", "Shock_Opacity", "Shock_Glow", rim_pow=5.6, ior=1.016, max_alpha=0.14),
        "overpressure_ring_inner": _build_overpressure_ring("Mat_EOD_Overpressure_Inner", "Shock_Inner_Op", "Shock_Inner_Glow", rim_pow=6.2, ior=1.010, max_alpha=0.09),
        "blast_dust_plume": _build_feathered_ground_dust("Mat_EOD_Blast_Dust_Plume", (0.16, 0.12, 0.085, 1.0), (0.54, 0.42, 0.28, 1.0), 0.20, 2.25, 1.02, 0.92),
        "mach_ground_dust": _build_feathered_ground_dust("Mat_EOD_Mach_Ground_Dust", (0.34, 0.28, 0.21, 1.0), (0.68, 0.58, 0.44, 1.0), 0.0, 1.0, 1.0, 0.88, dot_pow=1.75, wisp_lo=0.24, local_puff=True),
        "mach_dust_veil": _build_feathered_ground_dust("Mat_EOD_Mach_Dust_Veil", (0.76, 0.82, 0.88, 1.0), (0.90, 0.94, 0.98, 1.0), 0.0, 1.0, 1.0, 0.34, dot_pow=2.10, wisp_lo=0.34, local_puff=True),
        "lung_pressure_glow": _build_barotrauma_wave("Mat_EOD_Lung_Pressure_Glow", "Lung_Stress_Glow", 4.6, CRIMSON_STRESS, AMBER_GOLD, rim_pow=2.4, max_alpha=0.14),
        "barotrauma_wave": _build_chest_barotrauma_shell("Mat_EOD_Barotrauma_Wave", "Barotrauma_Wave_Glow", 3.6, (1.0, 0.46, 0.04, 1.0), (0.96, 0.08, 0.02, 1.0), max_alpha=0.13),
        "ear_stress_glow": _build_barotrauma_wave("Mat_EOD_Ear_Stress_Glow", "Ear_Stress_Glow", 6.2, CRIMSON_STRESS, EAR_STRESS_HI, rim_pow=2.1, max_alpha=0.22),
        "suit_xray_shell": _build_suit_xray_shell("Mat_EOD_Suit_Xray_Shell", "Xray_Shell_Strength", 3.10, 0.01, 0.16, max_trans_depth=0.5, rim_col=(0.12, 0.62, 0.94, 1.0)),
        "cranium_xray": _build_ribcage_xray("Mat_EOD_Cranium_Xray", (0.44, 0.40, 0.34, 1.0), (0.84, 0.80, 0.72, 1.0), 0.18, 0.34, rim_em=0.20),
        "ear_canal_xray": _build_suit_xray_shell("Mat_EOD_EarCanal_Xray", "EarCanal_Xray_Strength", 2.40, 0.02, 0.14, max_trans_depth=4.5, rim_col=(0.24, 0.76, 0.88, 1.0)),
        "ribcage_xray": _build_ribcage_xray("Mat_EOD_Ribcage_Xray", (0.46, 0.42, 0.35, 1.0), (0.86, 0.82, 0.74, 1.0), 0.14, 0.30, rim_em=0.16),
        "cartilage_xray": _build_ribcage_xray("Mat_EOD_Cartilage_Xray", (0.38, 0.36, 0.32, 1.0), (0.72, 0.68, 0.62, 1.0), 0.10, 0.22, rim_em=0.10),
        "stencil_brand": _build_stencil_brand(),
        **build_simple_vfx_mats(),
    }
