"""rocket_mat_vfx.py — Blender 5.3 V2.3 AgX Silky Vacuum Plume, Dying Amber/Soot Flameout & Sleek Vector Shaders (<= 350 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

from rocket_mat_nodes import (  # noqa: F401
    RGBA, VEC3, abs_dot_ni_pow, add_brushed_metal_breakup, add_bump, domain_warped_noise,
    facing_core, facing_rim, gauss_z, map_range, math_n, mix_n, mix_transparent, new_mat,
    noise, obj_vec, pick_root, scroll_vec_z as _scroll_vec_z, set_bsdf,
    shadow_bypass, val_node, vmath, wave_z as _wave_z, wire_additive_emission,
    wire_feathered_fire,
)

LOX_BLUE: RGBA = (0.04, 0.64, 1.00, 1.0); LOX_ICE: RGBA = (0.50, 0.94, 1.00, 1.0)
RP1_AMBER: RGBA = (0.95, 0.34, 0.012, 1.0); RP1_HONEY: RGBA = (1.00, 0.70, 0.060, 1.0)
AMBER_DEEP: RGBA = (0.76, 0.16, 0.003, 1.0); MOLTEN_AMBER: RGBA = (1.00, 0.38, 0.010, 1.0)
AMBER_GOLD: RGBA = (1.00, 0.72, 0.045, 1.0); PLUME_WARM_CORE: RGBA = (1.00, 0.95, 0.72, 1.0)
VAC_SAPPHIRE: RGBA = (0.12, 0.46, 1.00, 1.0); VAC_VIOLET: RGBA = (0.34, 0.16, 1.00, 1.0)
REACT_CYAN: RGBA = (0.08, 0.78, 1.00, 1.0); ATMO_AZURE: RGBA = (0.04, 0.32, 1.00, 1.0); ATMO_BRIGHT: RGBA = (0.26, 0.74, 1.00, 1.0)


def _build_propellant_fluid(
    name: str, root: Any, col_a: RGBA, col_b: RGBA, *, ior: float, phase_nm: str, glow_nm: str, glow_def: float,
    vol_col: RGBA, vol_density: float,
) -> bpy.types.Material:
    """Vibrant jewel-like translucent cryo LOX / warm amber-gold RP-1 fuel with luminous Fresnel meniscus."""
    mat, nt, bsdf, out = new_mat(name, principled=True)
    turb = domain_warped_noise(nt, _scroll_vec_z(nt, root, (1.6, 1.6, 1.3), phase_nm), 2.0, 0.10, 5.4, detail=4.5, rough=0.52, dist=0.55)
    rim = facing_rim(nt, 0.36, 2.2)
    col = mix_n(nt, "RGBA", map_range(nt, turb, 0.20, 0.80, 0.0, 1.0, "SMOOTHSTEP"), col_a, col_b)
    em_col = mix_n(nt, "RGBA", rim, col_a, col_b, a_sock=col)
    em_boost = math_n(nt, "ADD", map_range(nt, turb, 0.18, 0.86, 0.80, 1.35), math_n(nt, "MULTIPLY", rim, v1=0.95))
    nt.links.new(col, bsdf.inputs["Base Color"]); nt.links.new(em_col, bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", em_boost, val_node(nt, glow_nm, glow_def)), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Roughness",), 0.022), (("Metallic",), 0.0), (("IOR",), ior), (("Transmission Weight", "Transmission"), 0.90), (("Coat Weight", "Clearcoat"), 0.58), (("Coat Roughness", "Clearcoat Roughness"), 0.015)))
    add_bump(nt, turb, bsdf, strength=0.055, distance=0.0025)
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value, va.inputs["Density"].default_value = vol_col, float(vol_density)
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_lox_bubbles() -> bpy.types.Material:
    """Delicate refractive cryogenic LOX micro-bubbles with crisp icy-cyan Fresnel sparkle."""
    mat, nt, bsdf, out = new_mat("Mat_Rkt_LOXBoilBubbles", principled=True)
    rim = facing_rim(nt, 0.34, 2.8)
    set_bsdf(bsdf, ((("Base Color",), (0.90, 0.98, 1.00, 1.0)), (("Roughness",), 0.015), (("Metallic",), 0.0), (("IOR",), 1.05), (("Transmission Weight", "Transmission"), 0.94), (("Coat Weight", "Clearcoat"), 0.92), (("Coat Roughness", "Clearcoat Roughness"), 0.01), (("Emission Color",), LOX_ICE)))
    nt.links.new(math_n(nt, "MULTIPLY", rim, v1=0.48), bsdf.inputs["Emission Strength"])
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_color_coded_feedpipe(
    name: str, root: Any, col_metal: RGBA, col_glow: RGBA, phase_nm: str, str_nm: str,
) -> bpy.types.Material:
    """Color-coded metallic cryogenic feedpipe with animated directional liquid flow pulses (amber fuel vs icy-blue LOX)."""
    mat, nt, bsdf, _ = new_mat(name, principled=True)
    wv = _wave_z(nt, obj_vec(nt, root, (1.0, 1.0, 2.2)), 1.6, 0.15, phase_nm, profile="SIN")
    pulse = map_range(nt, wv, 0.18, 0.92, 0.32, 1.0, "SMOOTHSTEP")
    rim = facing_rim(nt, 0.34, 2.2)
    base_c = mix_n(nt, "RGBA", map_range(nt, pulse, 0.32, 1.0, 0.25, 0.72), col_metal, col_glow)
    nt.links.new(base_c, bsdf.inputs["Base Color"])
    nt.links.new(mix_n(nt, "RGBA", rim, col_glow, (1.0, 0.98, 0.92, 1.0)), bsdf.inputs["Emission Color"])
    em_s = math_n(nt, "MULTIPLY", math_n(nt, "ADD", pulse, math_n(nt, "MULTIPLY", rim, v1=0.55)), val_node(nt, str_nm, 0.85))
    nt.links.new(em_s, bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Metallic",), 0.82), (("Roughness",), 0.18), (("Coat Weight", "Clearcoat"), 0.70), (("Coat Roughness", "Clearcoat Roughness"), 0.06)))
    return mat


def _build_cryo_frost_vapor(root: Any) -> bpy.types.Material:
    """Feathered wispy `-183C` cryo-LOX vapor mist (`abs(dot(N,I))^2.4 * domain_warped_noise`, zero pixel dots)."""
    mat, nt, bsdf, out = new_mat("Mat_Rkt_CryoFrostVapor", principled=True)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ax_fade = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], 0.06, 0.30, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], 0.94, 0.68, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    s_vec = _scroll_vec_z(nt, root, (1.8, 1.8, 1.1), "Vapor_Phase")
    wisp = domain_warped_noise(nt, s_vec, 2.2, 0.24, 6.2, detail=5.5, rough=0.62, dist=1.10)
    set_bsdf(bsdf, ((("Base Color",), (0.80, 0.94, 1.00, 1.0)), (("Roughness",), 0.88), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.06), (("Emission Color",), (0.76, 0.92, 1.00, 1.0)), (("Emission Strength",), 0.22)))
    edge = abs_dot_ni_pow(nt, 2.4, front_only_att=0.12)
    soft = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", edge, ax_fade, clamp=True), map_range(nt, wisp, 0.34, 0.84, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, math_n(nt, "MULTIPLY", soft, val_node(nt, "Cryo_Vapor_Alpha", 0.20), clamp=True), bsdf.outputs["BSDF"], out)
    return mat


def _build_jet_flameout_pair() -> tuple[bpy.types.Material, bpy.types.Material, bpy.types.Material]:
    """Beat-1A feathered AgX dying amber-orange/soot flameout (`abs(dot(N,I))^2.1`, zero salmon-pink) + streaked embers."""
    mat_f, nt, out = new_mat("Mat_Rkt_JetFlameoutSparks")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    ax = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], -1.96, -1.08, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], -0.80, -0.92, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    n = domain_warped_noise(nt, _scroll_vec_z(nt, None, (3.2, 3.2, 1.25), "Jet_Sputter_Phase"), 2.4, 0.28, 8.2, detail=6.0, rough=0.62, dist=1.35)
    root_hot = map_range(nt, sep.outputs["Z"], -1.42, -0.86, 0.0, 1.0, "SMOOTHSTEP")
    edge_f = abs_dot_ni_pow(nt, 2.1, front_only_att=0.14)
    alpha_f = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", edge_f, ax, clamp=True), map_range(nt, n, 0.30, 0.80, 0.0, 0.86, "SMOOTHSTEP"), clamp=True)
    alpha_f = math_n(nt, "MULTIPLY", alpha_f, val_node(nt, "Jet_Flame_Alpha", 1.0), clamp=True)
    # Soot-to-amber balance (`soot_cut ~0.46`) kills salmon-pink washout against bright sunlit Earth clouds
    fire_fac = math_n(nt, "MULTIPLY", map_range(nt, n, 0.44, 0.78, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, root_hot, 0.0, 1.0, 0.35, 1.0), clamp=True)
    c_mid = mix_n(nt, "RGBA", map_range(nt, n, 0.44, 0.72, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, MOLTEN_AMBER)
    fire_col = mix_n(nt, "RGBA", math_n(nt, "MULTIPLY", root_hot, map_range(nt, n, 0.56, 0.86, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), MOLTEN_AMBER, AMBER_GOLD, a_sock=c_mid)
    fire_str = math_n(nt, "MULTIPLY", map_range(nt, n, 0.42, 0.86, 0.45, 1.0, "SMOOTHSTEP"), val_node(nt, "Jet_Flame_Strength", 9.5))
    wire_feathered_fire(nt, alpha_f, fire_fac, fire_col, fire_str, out, soot_rgba=(0.015, 0.014, 0.016, 1.0))

    mat_s, ns, bsdf_s, out_s = new_mat("Mat_Rkt_JetChokeSmoke", principled=True)
    sep_s = ns.nodes.new("ShaderNodeSeparateXYZ"); ns.links.new(obj_vec(ns, None), sep_s.inputs["Vector"])
    ax_s = math_n(ns, "MULTIPLY", map_range(ns, sep_s.outputs["Z"], -2.18, -1.24, 0.0, 1.0, "SMOOTHSTEP"), map_range(ns, sep_s.outputs["Z"], -0.84, -1.04, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    sn = domain_warped_noise(ns, _scroll_vec_z(ns, None, (2.2, 2.2, 1.0), "Jet_Sputter_Phase"), 2.2, 0.26, 7.6, detail=5.5, rough=0.66, dist=1.25)
    glow_r = map_range(ns, sep_s.outputs["Z"], -1.36, -0.92, 0.0, 1.0, "SMOOTHSTEP")
    set_bsdf(bsdf_s, ((("Base Color",), (0.016, 0.016, 0.020, 1.0)), (("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02), (("Emission Color",), MOLTEN_AMBER)))
    ns.links.new(math_n(ns, "MULTIPLY", math_n(ns, "MULTIPLY", glow_r, map_range(ns, sn, 0.54, 0.88, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), val_node(ns, "Jet_Smoke_Glow", 0.65)), bsdf_s.inputs["Emission Strength"])
    alpha_s = math_n(ns, "MULTIPLY", math_n(ns, "MULTIPLY", abs_dot_ni_pow(ns, 2.2, front_only_att=0.16), ax_s, clamp=True), math_n(ns, "MULTIPLY", map_range(ns, sn, 0.36, 0.82, 0.0, 1.0, "SMOOTHSTEP"), val_node(ns, "Jet_Smoke_Alpha", 0.48), clamp=True), clamp=True)
    mix_transparent(ns, alpha_s, bsdf_s.outputs["BSDF"], out_s)

    mat_e, ne, out_e = new_mat("Mat_Rkt_JetFlameoutEmbers")
    en = map_range(ne, noise(ne, obj_vec(ne, None, (9.0, 9.0, 9.0)), 14.0, detail=2.0).outputs["Fac"], 0.20, 0.85, 0.35, 1.0, "SMOOTHSTEP")
    em_e = ne.nodes.new("ShaderNodeEmission")
    ne.links.new(mix_n(ne, "RGBA", en, MOLTEN_AMBER, AMBER_GOLD), em_e.inputs["Color"])
    ne.links.new(math_n(ne, "MULTIPLY", en, val_node(ne, "Jet_Ember_Strength", 7.8)), em_e.inputs["Strength"])
    mix_transparent(ne, math_n(ne, "MULTIPLY", en, val_node(ne, "Jet_Ember_Alpha", 0.92), clamp=True), em_e.outputs["Emission"], out_e)
    return mat_f, mat_s, mat_e


def _build_chamber_plasma_pair(root: Any) -> tuple[bpy.types.Material, bpy.types.Material]:
    """AgX-safe 6-12 molten amber-gold 3,300C combustion chamber (`soot_cut ~0.44`, ZERO whiteout or pink top fringe)."""
    mat_o, nt, out = new_mat("Mat_Rkt_ChamberPlasma3300C")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, root), sep.inputs["Vector"])
    top_fade = map_range(nt, sep.outputs["Z"], -0.74, -0.92, 0.10, 1.0, "SMOOTHSTEP")
    throat_w = map_range(nt, sep.outputs["Z"], -1.36, -1.66, 0.0, 1.0, "SMOOTHSTEP")
    turb = domain_warped_noise(nt, _scroll_vec_z(nt, root, (2.6, 2.6, 1.2), "Chamber_Phase"), 2.4, 0.24, 8.6, detail=6.5, rough=0.60, dist=1.35)
    edge_o = abs_dot_ni_pow(nt, 2.0, front_only_att=0.22)
    alpha_o = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", edge_o, top_fade, clamp=True), map_range(nt, turb, 0.24, 0.80, 0.16, 0.86, "SMOOTHSTEP"), clamp=True)
    fire_fac = math_n(nt, "MAXIMUM", map_range(nt, turb, 0.42, 0.72, 0.0, 1.0, "SMOOTHSTEP"), math_n(nt, "MULTIPLY", throat_w, v1=0.65), clamp=True)
    c1 = mix_n(nt, "RGBA", map_range(nt, turb, 0.34, 0.66, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, MOLTEN_AMBER)
    col_o = mix_n(nt, "RGBA", map_range(nt, turb, 0.62, 0.90, 0.0, 1.0, "SMOOTHSTEP"), MOLTEN_AMBER, AMBER_GOLD, a_sock=c1)
    str_o = math_n(nt, "MULTIPLY", map_range(nt, throat_w, 0.0, 1.0, 0.80, 1.18), val_node(nt, "Chamber_Intensity", 6.0))
    wire_feathered_fire(nt, alpha_o, fire_fac, col_o, str_o, out, soot_rgba=(0.04, 0.015, 0.005, 1.0))

    mat_c, nc, out_c = new_mat("Mat_Rkt_ChamberPlasmaCore")
    sepc = nc.nodes.new("ShaderNodeSeparateXYZ"); nc.links.new(obj_vec(nc, root), sepc.inputs["Vector"])
    top_c = map_range(nc, sepc.outputs["Z"], -0.78, -0.96, 0.08, 1.0, "SMOOTHSTEP")
    fil = domain_warped_noise(nc, _scroll_vec_z(nc, root, (7.5, 7.5, 0.45), "Chamber_Phase"), 2.0, 0.14, 7.2, detail=5.5, rough=0.56, dist=0.95)
    cf = abs_dot_ni_pow(nc, 2.2, front_only_att=0.0)
    alpha_c = math_n(nc, "MULTIPLY", math_n(nc, "MULTIPLY", cf, top_c, clamp=True), map_range(nc, fil, 0.26, 0.82, 0.10, 0.76, "SMOOTHSTEP"), clamp=True)
    em_c = nc.nodes.new("ShaderNodeEmission")
    nc.links.new(mix_n(nc, "RGBA", map_range(nc, math_n(nc, "MULTIPLY", fil, cf, clamp=True), 0.18, 0.78, 0.0, 1.0, "SMOOTHSTEP"), MOLTEN_AMBER, AMBER_GOLD), em_c.inputs["Color"])
    nc.links.new(math_n(nc, "MULTIPLY", map_range(nc, fil, 0.25, 0.85, 0.45, 1.0, "SMOOTHSTEP"), val_node(nc, "Chamber_Core_Intensity", 9.0)), em_c.inputs["Strength"])
    mix_transparent(nc, alpha_c, em_c.outputs["Emission"], out_c)
    return mat_o, mat_c


def _build_injector_spray_pair(root: Any) -> tuple[bpy.types.Material, bpy.types.Material]:
    """Fine atomized amber/cyan impinging spray mist + delicate glinting micro-mist streaks (ZERO pill droplets)."""
    mat, nt, out = new_mat("Mat_Rkt_InjectorSprayMist")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, root), sep.inputs["Vector"])
    ax = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], -1.34, -0.96, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], -0.73, -0.81, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    mist = domain_warped_noise(nt, _scroll_vec_z(nt, root, (5.4, 5.4, 1.4), "Injector_Phase"), 2.4, 0.18, 8.8, detail=6.0, rough=0.62, dist=1.10)
    mix_x = map_range(nt, math_n(nt, "ADD", sep.outputs["X"], math_n(nt, "MULTIPLY", math_n(nt, "SUBTRACT", mist, v1=0.5), v1=0.16)), -0.18, 0.18, 0.0, 1.0, "SMOOTHSTEP")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", mix_x, MOLTEN_AMBER, REACT_CYAN), em.inputs["Color"])
    nt.links.new(val_node(nt, "Injector_Strength", 3.2), em.inputs["Strength"])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", abs_dot_ni_pow(nt, 2.4, front_only_att=0.14), ax, clamp=True), map_range(nt, mist, 0.28, 0.84, 0.04, 0.68, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, math_n(nt, "MULTIPLY", alpha, val_node(nt, "Injector_Alpha", 1.0), clamp=True), em.outputs["Emission"], out)

    mat_d, nd, out_d = new_mat("Mat_Rkt_InjectorDroplets")
    sepd = nd.nodes.new("ShaderNodeSeparateXYZ"); nd.links.new(obj_vec(nd, root), sepd.inputs["Vector"])
    d_col = mix_n(nd, "RGBA", map_range(nd, sepd.outputs["X"], -0.14, 0.14, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, LOX_ICE)
    sp = map_range(nd, noise(nd, _scroll_vec_z(nd, root, (10.0, 10.0, 4.0), "Injector_Phase"), 14.0, detail=2.0).outputs["Fac"], 0.28, 0.85, 0.30, 1.0, "SMOOTHSTEP")
    em_d = nd.nodes.new("ShaderNodeEmission")
    nd.links.new(d_col, em_d.inputs["Color"])
    nd.links.new(math_n(nd, "MULTIPLY", sp, val_node(nd, "Injector_Droplet_Strength", 2.6)), em_d.inputs["Strength"])
    mix_transparent(nd, math_n(nd, "MULTIPLY", sp, val_node(nd, "Injector_Alpha", 0.72), clamp=True), em_d.outputs["Emission"], out_d)
    return mat, mat_d


def _build_vacuum_plume_sheath(
    name: str, root: Any, *, edge_pow: float, z_tail: float, alpha_hi: float, str_lo: float, str_hi: float, violet_bias: float,
) -> bpy.types.Material:
    """Noiseless silky feathered vacuum plasma shell (`abs(dot(N,I))^p` + smooth axial falloff, ZERO 20spp Cycles grain!)."""
    mat, nt, out = new_mat(name)
    o_vec, sep = obj_vec(nt, root), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(o_vec, sep.inputs["Vector"])
    entry = map_range(nt, sep.outputs["Z"], -1.78, -2.28, 0.0, 1.0, "SMOOTHSTEP")
    tail = math_n(nt, "POWER", map_range(nt, sep.outputs["Z"], z_tail, -2.35, 0.0, 1.0, "SMOOTHSTEP"), v1=1.55, clamp=True)
    ax_fade = math_n(nt, "MULTIPLY", entry, tail, clamp=True)
    exit_hot = map_range(nt, sep.outputs["Z"], -4.55, -2.05, 0.0, 1.0, "SMOOTHSTEP")
    mid_blue = map_range(nt, sep.outputs["Z"], -5.80, -3.20, 0.0, 1.0, "SMOOTHSTEP")
    # Ultra-low-frequency silky sheen (detail=1.0 -> 100% smooth, ZERO sandpaper grain!)
    silky = map_range(nt, noise(nt, _scroll_vec_z(nt, root, (1.2, 1.2, 0.14), "Plume_Phase"), 1.6, detail=1.0, rough=0.35).outputs["Fac"], 0.15, 0.85, 0.90, 1.08, "SMOOTHSTEP")
    ion_col = mix_n(nt, "RGBA", map_range(nt, abs_dot_ni_pow(nt, 1.0), 0.12, 0.82, violet_bias, 0.0, "SMOOTHSTEP"), VAC_SAPPHIRE, VAC_VIOLET)
    p_col = mix_n(nt, "RGBA", mid_blue, MOLTEN_AMBER, MOLTEN_AMBER, a_sock=ion_col)
    p_col = mix_n(nt, "RGBA", exit_hot, MOLTEN_AMBER, AMBER_GOLD, a_sock=p_col)
    edge = abs_dot_ni_pow(nt, edge_pow, front_only_att=0.0)
    pl_int = val_node(nt, "Plume_Intensity", 1.0)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", edge, ax_fade, clamp=True), math_n(nt, "MULTIPLY", map_range(nt, exit_hot, 0.0, 1.0, alpha_hi * 0.62, alpha_hi), pl_int, clamp=True), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(p_col, em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", map_range(nt, exit_hot, 0.0, 1.0, str_lo, str_hi), silky), pl_int), em.inputs["Strength"])
    mix_transparent(nt, math_n(nt, "MULTIPLY", alpha, v1=0.92, clamp=True), em.outputs["Emission"], out)
    return mat


def _build_vacuum_plume_core(root: Any) -> bpy.types.Material:
    """Silky incandescent throat-to-violet core with analytical radial-gradient Gaussian Mach shock-diamond nodes (ZERO polygons!)."""
    mat, nt, out = new_mat("Mat_Rkt_VacuumPlumeCore")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, root), sep.inputs["Vector"])
    z_s = sep.outputs["Z"]
    ax_core = math_n(nt, "POWER", map_range(nt, z_s, -8.30, -1.95, 0.0, 1.0, "SMOOTHSTEP"), v1=1.35, clamp=True)
    throat_g = math_n(nt, "POWER", map_range(nt, z_s, -3.65, -1.78, 0.0, 1.0, "SMOOTHSTEP"), v1=1.45, clamp=True)
    # 4 softly feathered analytical Gaussian Mach shock-diamond focal nodes (zero kite edges, zero noise!)
    nodes_sum = None
    for zn, wn, amp in ((-2.60, 0.44, 0.95), (-3.95, 0.50, 0.72), (-5.30, 0.56, 0.48), (-6.65, 0.62, 0.26)):
        g = math_n(nt, "MULTIPLY", gauss_z(nt, z_s, zn, wn), v1=amp)
        nodes_sum = g if nodes_sum is None else math_n(nt, "ADD", nodes_sum, g, clamp=True)
    jet_edge = abs_dot_ni_pow(nt, 2.4, front_only_att=0.0)
    node_edge = abs_dot_ni_pow(nt, 3.8, front_only_att=0.0)
    node_glow = math_n(nt, "MULTIPLY", nodes_sum, node_edge, clamp=True)
    jet_glow = math_n(nt, "MULTIPLY", jet_edge, math_n(nt, "ADD", math_n(nt, "MULTIPLY", ax_core, v1=0.40), math_n(nt, "MULTIPLY", throat_g, v1=0.65), clamp=True), clamp=True)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "ADD", jet_glow, math_n(nt, "MULTIPLY", node_glow, v1=0.82), clamp=True), val_node(nt, "Plume_Core_Alpha", 0.92), clamp=True)
    # Smooth color: incandescent amber-white throat -> warm amber-gold Mach nodes -> ionized sapphire-violet tail
    warm_zone = map_range(nt, z_s, -5.20, -2.40, 0.0, 1.0, "SMOOTHSTEP")
    jet_col = mix_n(nt, "RGBA", warm_zone, VAC_SAPPHIRE, AMBER_GOLD)
    node_col = mix_n(nt, "RGBA", map_range(nt, z_s, -5.80, -2.80, 0.0, 1.0, "SMOOTHSTEP"), (0.58, 0.74, 1.00, 1.0), PLUME_WARM_CORE)
    col = mix_n(nt, "RGBA", math_n(nt, "MAXIMUM", throat_g, math_n(nt, "MULTIPLY", node_glow, v1=1.35, clamp=True), clamp=True), AMBER_GOLD, PLUME_WARM_CORE, a_sock=jet_col, b_sock=node_col)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"])
    peak = math_n(nt, "MAXIMUM", throat_g, nodes_sum, clamp=True)
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, peak, 0.0, 1.0, 0.30, 1.0), val_node(nt, "Plume_Core_Strength", 8.8)), em.inputs["Strength"])
    mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_vector_arrow(
    name: str, root: Any, col_edge: RGBA, col_mid: RGBA, col_core: RGBA, phase_nm: str, str_nm: str, default_str: float,
) -> bpy.types.Material:
    """3D volumetric-glow beveled vector arrow (Fresnel edge-to-core emissive gradient + translucent glossy rim)."""
    mat, nt, bsdf, out = new_mat(name, principled=True)
    core = abs_dot_ni_pow(nt, 1.75)
    shimmer = map_range(nt, noise(nt, _scroll_vec_z(nt, root, (0.45, 0.45, 0.32), phase_nm), 1.4, detail=1.0).outputs["Fac"], 0.20, 0.80, 0.88, 1.0, "SMOOTHSTEP")
    c1 = mix_n(nt, "RGBA", map_range(nt, core, 0.10, 0.62, 0.0, 1.0, "SMOOTHSTEP"), col_edge, col_mid)
    em_col = mix_n(nt, "RGBA", map_range(nt, core, 0.56, 0.96, 0.0, 1.0, "SMOOTHSTEP"), col_mid, col_core, a_sock=c1)
    em_prof = map_range(nt, core, 0.06, 0.94, 0.16, 1.0, "SMOOTHSTEP")
    set_bsdf(bsdf, (
        (("Base Color",), col_edge), (("Roughness",), 0.08), (("Metallic",), 0.12), (("IOR",), 1.48),
        (("Transmission Weight", "Transmission"), 0.48), (("Coat Weight", "Clearcoat"), 1.0),
        (("Coat Roughness", "Clearcoat Roughness"), 0.03), (("Coat Tint",), col_core),
    ))
    nt.links.new(em_col, bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", em_prof, shimmer), val_node(nt, str_nm, default_str)), bsdf.inputs["Emission Strength"])
    alpha = map_range(nt, core, 0.0, 0.44, 0.44, 0.98, "SMOOTHSTEP")
    mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out)
    return mat


def _build_impeller_swirl(name: str, col_a: RGBA, col_b: RGBA, phase_nm: str, str_nm: str, spin_dir: float) -> bpy.types.Material:
    """High-RPM (`36,000 RPM`) logarithmic-spiral rotational swirl motion-streak disc inside turbopump cutaway eye."""
    mat, nt, out = new_mat(name)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    r = math_n(nt, "SQRT", math_n(nt, "ADD", math_n(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]), math_n(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])))
    rad_m = math_n(nt, "MULTIPLY", map_range(nt, r, 0.032, 0.056, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, r, 0.122, 0.092, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    theta = math_n(nt, "ARCTAN2", sep.outputs["Z"], sep.outputs["X"])
    sp_ang = math_n(nt, "ADD", math_n(nt, "ADD", theta, math_n(nt, "MULTIPLY", r, v1=spin_dir * 11.5)), val_node(nt, phase_nm, 0.0))
    arc1 = map_range(nt, math_n(nt, "SINE", math_n(nt, "MULTIPLY", sp_ang, v1=9.0)), 0.10, 0.96, 0.0, 1.0, "SMOOTHSTEP")
    arc2 = map_range(nt, math_n(nt, "SINE", math_n(nt, "MULTIPLY", sp_ang, v1=18.0)), 0.35, 1.0, 0.0, 0.55, "SMOOTHSTEP")
    streak = math_n(nt, "MAXIMUM", arc1, arc2, clamp=True)
    sw_str = val_node(nt, str_nm, 0.85)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", arc1, col_a, col_b), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, streak, 0.0, 1.0, 1.6, 4.2), sw_str), em.inputs["Strength"])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", rad_m, streak, clamp=True), math_n(nt, "MULTIPLY", sw_str, v1=0.62, clamp=True), clamp=True)
    mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_earth_atmosphere_pair(earth_root: Any) -> tuple[bpy.types.Material, bpy.types.Material]:
    """Outer-limb Fresnel rolloff (`facing 0.72->1.0 => 1->0`) + faint wide `1.028x` Rayleigh halo (ZERO hard blue bar)."""
    def _make_atmo(name: str, pow_v: float, roll_lo: float, col_a: RGBA, col_b: RGBA, str_nm: str, str_def: float) -> bpy.types.Material:
        mat, nt, out = new_mat(name)
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.50
        f_raw = lw.outputs["Facing"]
        inner_rise = math_n(nt, "POWER", f_raw, v1=pow_v, clamp=True)
        outer_rolloff = map_range(nt, f_raw, roll_lo, 1.0, 1.0, 0.0, "SMOOTHSTEP")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, earth_root), sep.inputs["Vector"])
        sun_hemi = map_range(nt, sep.outputs["Z"], -0.15, 0.95, 0.26, 1.0, "SMOOTHSTEP")
        limb = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", inner_rise, outer_rolloff, clamp=True), sun_hemi, clamp=True)
        col = mix_n(nt, "RGBA", map_range(nt, f_raw, 0.35, 0.80, 0.0, 1.0, "SMOOTHSTEP"), col_a, col_b)
        wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", limb, val_node(nt, str_nm, str_def)), out)
        return mat
    return (
        _make_atmo("Mat_Rkt_EarthAtmosphereFresnel", 4.2, 0.72, ATMO_AZURE, ATMO_BRIGHT, "Atmo_Limb_Strength", 4.6),
        _make_atmo("Mat_Rkt_EarthRayleighHalo", 2.0, 0.56, (0.02, 0.16, 0.85, 1.0), ATMO_AZURE, "Atmo_Halo_Strength", 1.25),
    )


def _build_rcs_coldgas_puff(_root: Any) -> bpy.types.Material:
    """Feathered wispy translucent RCS cold-gas plume."""
    mat, nt, out = new_mat("Mat_Rkt_RCSColdGasPuff")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    ax = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], -1.42, -0.35, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], -0.18, -0.32, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (3.2, 3.2, 2.2)), 2.8, 0.20, 9.0, detail=5.5, rough=0.62, dist=1.15)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", abs_dot_ni_pow(nt, 2.5, front_only_att=0.0), ax, clamp=True), map_range(nt, wisp, 0.24, 0.84, 0.20, 1.0, "SMOOTHSTEP"), clamp=True)
    wire_additive_emission(nt, mix_n(nt, "RGBA", sig, LOX_BLUE, LOX_ICE), math_n(nt, "MULTIPLY", sig, val_node(nt, "RCS_Puff_Strength", 3.5)), out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all V2.3 AgX-calibrated, noiseless, 100% local-space & shadow-bypassed VFX shaders for S2-28."""
    rkt_r, plume_r = pick_root(local_roots, "rocket", "hero", "vfx"), pick_root(local_roots, "plume", "vfx", "rocket", "hero")
    earth_r = pick_root(local_roots, "earth", "env")
    jet_f, jet_s, jet_e = _build_jet_flameout_pair()
    ch_outer, ch_core = _build_chamber_plasma_pair(rkt_r)
    inj_mist, inj_drop = _build_injector_spray_pair(rkt_r)
    atmo_main, atmo_halo = _build_earth_atmosphere_pair(earth_r)
    return {
        "lox_liquid": _build_propellant_fluid("Mat_Rkt_LOXLiquid", rkt_r, LOX_BLUE, LOX_ICE, ior=1.22, phase_nm="LOX_Flow_Phase", glow_nm="LOX_Glow_Strength", glow_def=0.045, vol_col=(0.14, 0.62, 0.98, 1.0), vol_density=0.75),
        "rp1_fuel_liquid": _build_propellant_fluid("Mat_Rkt_RP1FuelLiquid", rkt_r, RP1_AMBER, RP1_HONEY, ior=1.44, phase_nm="Fuel_Flow_Phase", glow_nm="Fuel_Glow_Strength", glow_def=0.038, vol_col=(0.72, 0.26, 0.03, 1.0), vol_density=1.15),
        "lox_bubbles": _build_lox_bubbles(), "cryo_frost_vapor": _build_cryo_frost_vapor(rkt_r),
        "jet_flameout_sparks": jet_f, "jet_choke_smoke": jet_s, "jet_flameout_embers": jet_e,
        "chamber_plasma_3300c": ch_outer, "chamber_plasma_core": ch_core,
        "injector_spray_mist": inj_mist, "injector_droplets": inj_drop,
        "throat_choke_arrows": _build_vector_arrow("Mat_Rkt_ThroatChokeArrows", rkt_r, (0.95, 0.22, 0.004, 1.0), (1.00, 0.56, 0.020, 1.0), (1.00, 0.94, 0.56, 1.0), "Throat_Phase", "Throat_Arrow_Strength", 3.6),
        "chamber_pressure_arrows": _build_vector_arrow("Mat_Rkt_ChamberPressureArrows", rkt_r, (0.95, 0.22, 0.004, 1.0), (1.00, 0.54, 0.018, 1.0), (1.00, 0.93, 0.52, 1.0), "Pressure_Phase", "Pressure_Arrow_Strength", 3.6),
        "vacuum_plume_outer": _build_vacuum_plume_sheath("Mat_Rkt_VacuumPlumeOuter", plume_r, edge_pow=3.8, z_tail=-11.6, alpha_hi=0.56, str_lo=1.9, str_hi=5.4, violet_bias=0.88),
        "vacuum_plume_mid": _build_vacuum_plume_sheath("Mat_Rkt_VacuumPlumeMid", plume_r, edge_pow=3.0, z_tail=-9.6, alpha_hi=0.64, str_lo=2.4, str_hi=6.8, violet_bias=0.55),
        "vacuum_plume_core": _build_vacuum_plume_core(plume_r),
        "newton_action_arrow": _build_vector_arrow("Mat_Rkt_NewtonActionArrow", plume_r, (0.92, 0.20, 0.004, 1.0), (1.00, 0.52, 0.016, 1.0), (1.00, 0.92, 0.48, 1.0), "Action_Phase", "Action_Arrow_Strength", 3.4),
        "newton_reaction_arrow": _build_vector_arrow("Mat_Rkt_NewtonReactionArrow", rkt_r, (0.02, 0.52, 1.00, 1.0), (0.20, 0.86, 1.00, 1.0), (0.84, 0.99, 1.00, 1.0), "Reaction_Phase", "Reaction_Arrow_Strength", 3.4),
        "impeller_swirl_fuel": _build_impeller_swirl("Mat_Rkt_ImpellerSwirlFuel", MOLTEN_AMBER, AMBER_GOLD, "Swirl_Fuel_Phase", "Swirl_Fuel_Strength", -1.0),
        "impeller_swirl_lox": _build_impeller_swirl("Mat_Rkt_ImpellerSwirlLOX", REACT_CYAN, LOX_ICE, "Swirl_LOX_Phase", "Swirl_LOX_Strength", 1.0),
        "earth_atmosphere_fresnel": atmo_main, "earth_rayleigh_halo": atmo_halo, "rcs_coldgas_puff": _build_rcs_coldgas_puff(rkt_r),
    }
