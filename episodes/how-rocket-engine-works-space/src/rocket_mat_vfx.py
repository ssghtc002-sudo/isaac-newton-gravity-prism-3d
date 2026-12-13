"""rocket_mat_vfx.py — Blender 5.3 Node Helpers & V2.2 AgX Cryogenic/Plasma/Vacuum-Plume VFX Shaders (S2-28, <= 350 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

from rocket_mat_nodes import (  # noqa: F401
    RGBA, VEC3, add_bump, domain_warped_noise, facing_core, facing_rim, map_range,
    math_n, mix_n, mix_transparent, new_mat, noise, obj_vec, pick_root,
    scroll_vec_z as _scroll_vec_z, set_bsdf, shadow_bypass, val_node, vmath,
    wave_z as _wave_z, wire_additive_emission,
)

LOX_BLUE: RGBA = (0.05, 0.56, 1.00, 1.0); LOX_ICE: RGBA = (0.42, 0.86, 1.00, 1.0)
RP1_AMBER: RGBA = (0.94, 0.38, 0.015, 1.0); RP1_HONEY: RGBA = (1.00, 0.66, 0.08, 1.0)
CRIMSON_EDGE: RGBA = (0.86, 0.032, 0.002, 1.0); MOLTEN_AMBER: RGBA = (1.00, 0.42, 0.010, 1.0)
AMBER_GOLD: RGBA = (1.00, 0.70, 0.035, 1.0); AMBER_WHITE: RGBA = (1.00, 0.96, 0.72, 1.0)
VAC_SAPPHIRE: RGBA = (0.07, 0.38, 1.00, 1.0); VAC_VIOLET: RGBA = (0.28, 0.12, 1.00, 1.0)
REACT_CYAN: RGBA = (0.06, 0.68, 1.00, 1.0); ATMO_AZURE: RGBA = (0.04, 0.30, 1.00, 1.0); ATMO_BRIGHT: RGBA = (0.22, 0.70, 1.00, 1.0)


def _build_propellant_fluid(name: str, root: Any, col_a: RGBA, col_b: RGBA, *, ior: float, phase_nm: str, glow_nm: str, glow_def: float) -> bpy.types.Material:
    """Glossy jewel cryo LOX / RP-1 (`Roughness=0.05, Transmission=0.90, Emission=0.10..0.16`) with crisp meniscus."""
    mat, nt, bsdf, out = new_mat(name, principled=True)
    turb = domain_warped_noise(nt, _scroll_vec_z(nt, root, (1.8, 1.8, 1.4), phase_nm), 2.2, 0.12, 6.8, detail=5.5, rough=0.55, dist=0.75)
    col = mix_n(nt, "RGBA", map_range(nt, turb, 0.22, 0.80, 0.0, 1.0, "SMOOTHSTEP"), col_a, col_b)
    nt.links.new(col, bsdf.inputs["Base Color"]); nt.links.new(col, bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, turb, 0.20, 0.85, 0.72, 1.28), val_node(nt, glow_nm, glow_def)), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Roughness",), 0.05), (("Metallic",), 0.0), (("IOR",), ior), (("Transmission Weight", "Transmission"), 0.90), (("Coat Weight", "Clearcoat"), 0.48), (("Coat Roughness", "Clearcoat Roughness"), 0.04)))
    add_bump(nt, turb, bsdf, strength=0.07, distance=0.003)
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_lox_bubbles() -> bpy.types.Material:
    """Crisp refractive rising cryogenic LOX boil-off bubbles with icy Fresnel rim glint."""
    mat, nt, bsdf, out = new_mat("Mat_Rkt_LOXBoilBubbles", principled=True)
    rim = facing_rim(nt, 0.42, 1.8)
    set_bsdf(bsdf, ((("Base Color",), (0.86, 0.96, 1.00, 1.0)), (("Roughness",), 0.03), (("Metallic",), 0.0), (("IOR",), 1.08), (("Transmission Weight", "Transmission"), 0.92), (("Coat Weight", "Clearcoat"), 0.80), (("Coat Roughness", "Clearcoat Roughness"), 0.02), (("Emission Color",), LOX_ICE)))
    nt.links.new(math_n(nt, "MULTIPLY", rim, v1=0.65), bsdf.inputs["Emission Strength"])
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_cryo_frost_vapor(root: Any) -> bpy.types.Material:
    """Soft wispy `-183C` cryo-LOX vapor with axial end feathering."""
    mat, nt, bsdf, out = new_mat("Mat_Rkt_CryoFrostVapor", principled=True)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ax_fade = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], 0.16, 0.36, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], 0.84, 0.64, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    s_vec = _scroll_vec_z(nt, root, (1.6, 1.6, 1.0), "Vapor_Phase")
    wisp = domain_warped_noise(nt, s_vec, 2.2, 0.22, 7.6, detail=6.5, rough=0.64, dist=1.18)
    set_bsdf(bsdf, ((("Base Color",), (0.84, 0.95, 1.00, 1.0)), (("Roughness",), 0.84), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.10), (("Emission Color",), LOX_ICE), (("Emission Strength",), 0.26)))
    soft = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", facing_core(nt, 0.44, 2.5), ax_fade, clamp=True), map_range(nt, wisp, 0.36, 0.84, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, math_n(nt, "MULTIPLY", soft, val_node(nt, "Cryo_Vapor_Alpha", 0.20), clamp=True), bsdf.outputs["BSDF"], out)
    return mat


def _build_cryo_frost_crystals(root: Any) -> bpy.types.Material:
    """Micro-clustered `-183C` crisp white-cyan crystalline rime frost glints."""
    mat, nt, out = new_mat("Mat_Rkt_CryoFrostCrystals")
    sp = map_range(nt, noise(nt, _scroll_vec_z(nt, root, (7.0, 7.0, 7.0), "Vapor_Phase"), 22.0, detail=3.0).outputs["Fac"], 0.35, 0.84, 0.35, 1.0, "SMOOTHSTEP")
    col = mix_n(nt, "RGBA", facing_rim(nt, 0.36, 1.5), (0.86, 0.96, 1.00, 1.0), (1.00, 1.00, 1.00, 1.0))
    wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", sp, val_node(nt, "Cryo_Crystal_Strength", 1.5)), out)
    return mat


def _build_jet_flameout_pair() -> tuple[bpy.types.Material, bpy.types.Material, bpy.types.Material]:
    """Beat-1A sharp asymmetric coughing flame tongue + dark billowing choke-smoke + hot orange embers."""
    mat_f, nt, out = new_mat("Mat_Rkt_JetFlameoutSparks")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    ax = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], -1.94, -1.08, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], -0.80, -0.92, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    n = domain_warped_noise(nt, _scroll_vec_z(nt, None, (3.6, 3.6, 1.1), "Jet_Sputter_Phase"), 2.8, 0.28, 10.5, detail=7.0, rough=0.66, dist=1.55)
    root_hot = map_range(nt, sep.outputs["Z"], -1.28, -0.86, 0.0, 1.0, "SMOOTHSTEP")
    c_mid = mix_n(nt, "RGBA", map_range(nt, n, 0.34, 0.78, 0.0, 1.0, "SMOOTHSTEP"), CRIMSON_EDGE, MOLTEN_AMBER)
    col = mix_n(nt, "RGBA", math_n(nt, "MULTIPLY", root_hot, map_range(nt, n, 0.45, 0.82, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), MOLTEN_AMBER, AMBER_WHITE, a_sock=c_mid)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", facing_core(nt, 0.44, 2.2), ax, clamp=True), map_range(nt, n, 0.30, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", sig, val_node(nt, "Jet_Flame_Strength", 18.0)), out)

    mat_s, ns, bsdf_s, out_s = new_mat("Mat_Rkt_JetChokeSmoke", principled=True)
    sep_s = ns.nodes.new("ShaderNodeSeparateXYZ"); ns.links.new(obj_vec(ns, None), sep_s.inputs["Vector"])
    ax_s = math_n(ns, "MULTIPLY", map_range(ns, sep_s.outputs["Z"], -2.18, -1.22, 0.0, 1.0, "SMOOTHSTEP"), map_range(ns, sep_s.outputs["Z"], -0.86, -1.04, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    sn = domain_warped_noise(ns, _scroll_vec_z(ns, None, (2.2, 2.2, 1.0), "Jet_Sputter_Phase"), 2.4, 0.26, 8.2, detail=6.0, rough=0.68, dist=1.35)
    glow_r = map_range(ns, sep_s.outputs["Z"], -1.48, -0.94, 0.0, 1.0, "SMOOTHSTEP")
    set_bsdf(bsdf_s, ((("Base Color",), (0.025, 0.026, 0.030, 1.0)), (("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.03), (("Emission Color",), MOLTEN_AMBER)))
    ns.links.new(math_n(ns, "MULTIPLY", math_n(ns, "MULTIPLY", glow_r, map_range(ns, sn, 0.45, 0.85, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), val_node(ns, "Jet_Smoke_Glow", 1.8)), bsdf_s.inputs["Emission Strength"])
    alpha_s = math_n(ns, "MULTIPLY", math_n(ns, "MULTIPLY", facing_core(ns, 0.42, 2.4), ax_s, clamp=True), math_n(ns, "MULTIPLY", map_range(ns, sn, 0.34, 0.80, 0.0, 1.0, "SMOOTHSTEP"), val_node(ns, "Jet_Smoke_Alpha", 0.62), clamp=True), clamp=True)
    mix_transparent(ns, alpha_s, bsdf_s.outputs["BSDF"], out_s)

    mat_e, ne, out_e = new_mat("Mat_Rkt_JetFlameoutEmbers")
    en = map_range(ne, noise(ne, obj_vec(ne, None, (9.0, 9.0, 9.0)), 14.0, detail=2.0).outputs["Fac"], 0.25, 0.85, 0.45, 1.0, "SMOOTHSTEP")
    wire_additive_emission(ne, mix_n(ne, "RGBA", en, MOLTEN_AMBER, AMBER_WHITE), math_n(ne, "MULTIPLY", en, val_node(ne, "Jet_Ember_Strength", 22.0)), out_e)
    return mat_f, mat_s, mat_e


def _build_chamber_plasma_pair(root: Any) -> tuple[bpy.types.Material, bpy.types.Material]:
    """Wall-to-wall AgX 3,300C plasma: deep crimson edges -> molten amber-gold (1.0,0.42,0.01) -> white-gold core."""
    mat_o, nt, out = new_mat("Mat_Rkt_ChamberPlasma3300C")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, root), sep.inputs["Vector"])
    throat_w = map_range(nt, sep.outputs["Z"], -1.38, -1.66, 0.0, 1.0, "SMOOTHSTEP")
    turb = domain_warped_noise(nt, _scroll_vec_z(nt, root, (2.6, 2.6, 1.2), "Chamber_Phase"), 2.4, 0.24, 9.0, detail=7.0, rough=0.62, dist=1.40)
    core_f = facing_core(nt, 0.44, 1.75)
    c1 = mix_n(nt, "RGBA", map_range(nt, turb, 0.22, 0.62, 0.0, 1.0, "SMOOTHSTEP"), CRIMSON_EDGE, MOLTEN_AMBER)
    c2 = mix_n(nt, "RGBA", map_range(nt, turb, 0.56, 0.88, 0.0, 1.0, "SMOOTHSTEP"), MOLTEN_AMBER, AMBER_GOLD, a_sock=c1)
    col_o = mix_n(nt, "RGBA", math_n(nt, "MULTIPLY", throat_w, core_f, clamp=True), AMBER_GOLD, AMBER_WHITE, a_sock=c2)
    sig_o = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", core_f, map_range(nt, turb, 0.22, 0.82, 0.16, 1.0, "SMOOTHSTEP"), clamp=True), map_range(nt, throat_w, 0.0, 1.0, 0.85, 1.35))
    wire_additive_emission(nt, col_o, math_n(nt, "MULTIPLY", sig_o, val_node(nt, "Chamber_Intensity", 9.5)), out)

    mat_c, nc, out_c = new_mat("Mat_Rkt_ChamberPlasmaCore")
    fil = domain_warped_noise(nc, _scroll_vec_z(nc, root, (8.5, 8.5, 0.42), "Chamber_Phase"), 2.2, 0.14, 7.8, detail=6.0, rough=0.58, dist=1.05)
    cf = facing_core(nc, 0.46, 2.1)
    c_core = mix_n(nc, "RGBA", map_range(nc, math_n(nc, "MULTIPLY", fil, cf, clamp=True), 0.20, 0.72, 0.0, 1.0, "SMOOTHSTEP"), MOLTEN_AMBER, AMBER_WHITE)
    sig_c = math_n(nc, "MULTIPLY", cf, map_range(nc, fil, 0.24, 0.82, 0.28, 1.0, "SMOOTHSTEP"), clamp=True)
    wire_additive_emission(nc, c_core, math_n(nc, "MULTIPLY", sig_c, val_node(nc, "Chamber_Core_Intensity", 15.5)), out_c)
    return mat_o, mat_c


def _build_injector_spray_pair(root: Any) -> tuple[bpy.types.Material, bpy.types.Material]:
    """Atomized intersecting amber/cyan propellant spray mists + fine glinting micro-droplets."""
    mat, nt, out = new_mat("Mat_Rkt_InjectorSprayMist")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, root), sep.inputs["Vector"])
    ax = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], -1.32, -0.96, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], -0.73, -0.80, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    mist = domain_warped_noise(nt, _scroll_vec_z(nt, root, (5.8, 5.8, 1.35), "Injector_Phase"), 2.6, 0.18, 9.5, detail=6.5, rough=0.64, dist=1.20)
    mix_x = map_range(nt, math_n(nt, "ADD", sep.outputs["X"], math_n(nt, "MULTIPLY", math_n(nt, "SUBTRACT", mist, v1=0.5), v1=0.18)), -0.18, 0.18, 0.0, 1.0, "SMOOTHSTEP")
    col = mix_n(nt, "RGBA", mix_x, MOLTEN_AMBER, REACT_CYAN)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", facing_core(nt, 0.48, 3.2), ax, clamp=True), map_range(nt, mist, 0.28, 0.82, 0.08, 1.0, "SMOOTHSTEP"), clamp=True)
    wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", sig, val_node(nt, "Injector_Strength", 3.6)), out)

    mat_d, nd, out_d = new_mat("Mat_Rkt_InjectorDroplets")
    sepd = nd.nodes.new("ShaderNodeSeparateXYZ"); nd.links.new(obj_vec(nd, root), sepd.inputs["Vector"])
    d_col = mix_n(nd, "RGBA", map_range(nd, sepd.outputs["X"], -0.14, 0.14, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, LOX_ICE)
    sp = map_range(nd, noise(nd, _scroll_vec_z(nd, root, (12.0, 12.0, 4.0), "Injector_Phase"), 16.0, detail=2.0).outputs["Fac"], 0.30, 0.85, 0.35, 1.0, "SMOOTHSTEP")
    wire_additive_emission(nd, d_col, math_n(nd, "MULTIPLY", sp, val_node(nd, "Injector_Droplet_Strength", 6.2)), out_d)
    return mat, mat_d


def _build_vacuum_plume_outer(root: Any) -> bpy.types.Material:
    """Aggressively feathered (`facing_core power=5.0`) vacuum sheath with Z-stretched sapphire-violet filaments."""
    mat, nt, out = new_mat("Mat_Rkt_VacuumPlumeOuter")
    sep, geom = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(obj_vec(nt, root), sep.inputs["Vector"])
    exit_hot = map_range(nt, sep.outputs["Z"], -4.45, -2.10, 0.0, 1.0, "SMOOTHSTEP")
    mid_trans = map_range(nt, sep.outputs["Z"], -5.60, -3.25, 0.0, 1.0, "SMOOTHSTEP")
    axial_fade = map_range(nt, sep.outputs["Z"], -11.80, -2.10, 0.0, 1.0, "SMOOTHSTEP")
    bf_att = mix_n(nt, "FLOAT", geom.outputs["Backfacing"], 1.0, 0.28)
    fil = domain_warped_noise(nt, _scroll_vec_z(nt, root, (10.5, 10.5, 0.24), "Plume_Phase"), 1.8, 0.12, 6.2, detail=5.5, rough=0.58, dist=0.85)
    outer_col = mix_n(nt, "RGBA", map_range(nt, facing_rim(nt, 0.34, 2.0), 0.08, 0.84, 0.0, 1.0, "SMOOTHSTEP"), VAC_SAPPHIRE, VAC_VIOLET)
    p_col = mix_n(nt, "RGBA", mid_trans, MOLTEN_AMBER, MOLTEN_AMBER, a_sock=outer_col)
    p_col = mix_n(nt, "RGBA", exit_hot, MOLTEN_AMBER, AMBER_GOLD, a_sock=p_col)
    shape = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", facing_core(nt, 0.48, 5.0), bf_att, clamp=True), axial_fade, clamp=True), map_range(nt, fil, 0.24, 0.84, 0.22, 1.0, "SMOOTHSTEP"), clamp=True)
    wire_additive_emission(nt, p_col, math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", shape, map_range(nt, exit_hot, 0.0, 1.0, 5.2, 15.0)), val_node(nt, "Plume_Intensity", 1.0)), out)
    return mat


def _build_vacuum_plume_core(root: Any) -> bpy.types.Material:
    """Longitudinal Z-stretched flow filaments (`scale=(14,14,0.25)`) + radially-pinched Mach-diamond glow (ZERO TexWave bars!)."""
    mat, nt, out = new_mat("Mat_Rkt_VacuumPlumeCore")
    o_vec, sep, geom = obj_vec(nt, root), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(o_vec, sep.inputs["Vector"])
    ax = map_range(nt, sep.outputs["Z"], -8.20, -1.95, 0.0, 1.0, "SMOOTHSTEP")
    throat_flare = map_range(nt, sep.outputs["Z"], -3.85, -1.78, 0.0, 1.0, "SMOOTHSTEP")
    front_only = mix_n(nt, "FLOAT", geom.outputs["Backfacing"], 1.0, 0.18)
    # Radial-pinch brilliance: tighter pinch radius R_xy at Mach shock nodes blazes white-gold!
    r2 = math_n(nt, "ADD", math_n(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]), math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]))
    r_xy = math_n(nt, "SQRT", r2)
    pinch_hot = map_range(nt, r_xy, 0.48, 0.12, 0.0, 1.0, "SMOOTHSTEP")
    fil = domain_warped_noise(nt, _scroll_vec_z(nt, root, (14.0, 14.0, 0.25), "Plume_Core_Phase"), 1.6, 0.10, 6.4, detail=5.5, rough=0.56, dist=0.72)
    node_boost = map_range(nt, math_n(nt, "MAXIMUM", pinch_hot, throat_flare, clamp=True), 0.0, 1.0, 0.28, 1.25)
    core = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", facing_core(nt, 0.46, 2.8), front_only, clamp=True), math_n(nt, "MULTIPLY", ax, node_boost, clamp=True), clamp=True), map_range(nt, fil, 0.22, 0.84, 0.42, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, math_n(nt, "MULTIPLY", math_n(nt, "MAXIMUM", pinch_hot, throat_flare, clamp=True), facing_core(nt, 0.48, 1.5), clamp=True), 0.18, 0.80, 0.0, 1.0, "SMOOTHSTEP"), MOLTEN_AMBER, AMBER_WHITE)
    wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", core, val_node(nt, "Plume_Core_Strength", 13.5)), out)
    return mat


def _build_vector_arrow(name: str, root: Any, col_a: RGBA, col_b: RGBA, phase_nm: str, str_nm: str, default_str: float) -> bpy.types.Material:
    """High-contrast beveled silhouette 3D arrow: dark metallic silhouette rim framing vivid scrolling core."""
    mat, nt, bsdf, out = new_mat(name, principled=True)
    pulse = map_range(nt, _wave_z(nt, obj_vec(nt, root, (1.2, 1.2, 1.2)), 3.6, 0.25, phase_nm, "SAW"), 0.24, 0.94, 0.56, 1.0, "SMOOTHSTEP")
    rim_dark = map_range(nt, facing_rim(nt, 0.40, 1.8), 0.36, 0.84, 1.0, 0.06, "SMOOTHSTEP")
    col = mix_n(nt, "RGBA", map_range(nt, facing_core(nt, 0.45, 1.4), 0.20, 0.88, 0.0, 1.0, "SMOOTHSTEP"), col_a, col_b)
    set_bsdf(bsdf, ((("Base Color",), (0.016, 0.018, 0.024, 1.0)), (("Roughness",), 0.22), (("Metallic",), 0.48), (("Coat Weight", "Clearcoat"), 0.65), (("Coat Roughness", "Clearcoat Roughness"), 0.08)))
    nt.links.new(col, bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", pulse, rim_dark, clamp=True), val_node(nt, str_nm, default_str)), bsdf.inputs["Emission Strength"])
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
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

    atmo_main = _make_atmo("Mat_Rkt_EarthAtmosphereFresnel", 4.2, 0.72, ATMO_AZURE, ATMO_BRIGHT, "Atmo_Limb_Strength", 4.6)
    atmo_halo = _make_atmo("Mat_Rkt_EarthRayleighHalo", 2.0, 0.56, (0.02, 0.16, 0.85, 1.0), ATMO_AZURE, "Atmo_Halo_Strength", 1.25)
    return atmo_main, atmo_halo


def _build_rcs_coldgas_puff(_root: Any) -> bpy.types.Material:
    """Feathered wispy translucent RCS cold-gas plume."""
    mat, nt, out = new_mat("Mat_Rkt_RCSColdGasPuff")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    ax = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], -1.42, -0.35, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], -0.18, -0.32, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (3.2, 3.2, 2.2)), 2.8, 0.20, 9.0, detail=5.5, rough=0.62, dist=1.15)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", facing_core(nt, 0.42, 2.5), ax, clamp=True), map_range(nt, wisp, 0.24, 0.84, 0.20, 1.0, "SMOOTHSTEP"), clamp=True)
    wire_additive_emission(nt, mix_n(nt, "RGBA", sig, LOX_BLUE, LOX_ICE), math_n(nt, "MULTIPLY", sig, val_node(nt, "RCS_Puff_Strength", 3.5)), out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all V2.2 AgX-calibrated, 100% local-space & shadow-bypassed VFX shaders for S2-28."""
    rkt_r, plume_r = pick_root(local_roots, "rocket", "hero", "vfx"), pick_root(local_roots, "plume", "vfx", "rocket", "hero")
    earth_r = pick_root(local_roots, "earth", "env")
    jet_f, jet_s, jet_e = _build_jet_flameout_pair()
    ch_outer, ch_core = _build_chamber_plasma_pair(rkt_r)
    inj_mist, inj_drop = _build_injector_spray_pair(rkt_r)
    atmo_main, atmo_halo = _build_earth_atmosphere_pair(earth_r)
    return {
        "lox_liquid": _build_propellant_fluid("Mat_Rkt_LOXLiquid", rkt_r, LOX_BLUE, LOX_ICE, ior=1.22, phase_nm="LOX_Flow_Phase", glow_nm="LOX_Glow_Strength", glow_def=0.12),
        "rp1_fuel_liquid": _build_propellant_fluid("Mat_Rkt_RP1FuelLiquid", rkt_r, RP1_AMBER, RP1_HONEY, ior=1.44, phase_nm="Fuel_Flow_Phase", glow_nm="Fuel_Glow_Strength", glow_def=0.11),
        "lox_bubbles": _build_lox_bubbles(),
        "cryo_frost_vapor": _build_cryo_frost_vapor(rkt_r), "cryo_frost_crystals": _build_cryo_frost_crystals(rkt_r),
        "jet_flameout_sparks": jet_f, "jet_choke_smoke": jet_s, "jet_flameout_embers": jet_e,
        "chamber_plasma_3300c": ch_outer, "chamber_plasma_core": ch_core,
        "injector_spray_mist": inj_mist, "injector_droplets": inj_drop,
        "throat_choke_arrows": _build_vector_arrow("Mat_Rkt_ThroatChokeArrows", rkt_r, MOLTEN_AMBER, AMBER_GOLD, "Throat_Phase", "Throat_Arrow_Strength", 4.6),
        "chamber_pressure_arrows": _build_vector_arrow("Mat_Rkt_ChamberPressureArrows", rkt_r, CRIMSON_EDGE, AMBER_GOLD, "Pressure_Phase", "Pressure_Arrow_Strength", 4.4),
        "vacuum_plume_outer": _build_vacuum_plume_outer(plume_r), "vacuum_plume_core": _build_vacuum_plume_core(plume_r),
        "newton_action_arrow": _build_vector_arrow("Mat_Rkt_NewtonActionArrow", plume_r, MOLTEN_AMBER, AMBER_GOLD, "Action_Phase", "Action_Arrow_Strength", 5.0),
        "newton_reaction_arrow": _build_vector_arrow("Mat_Rkt_NewtonReactionArrow", rkt_r, REACT_CYAN, (0.36, 0.88, 1.00, 1.0), "Reaction_Phase", "Reaction_Arrow_Strength", 5.0),
        "earth_atmosphere_fresnel": atmo_main, "earth_rayleigh_halo": atmo_halo, "rcs_coldgas_puff": _build_rcs_coldgas_puff(rkt_r),
    }
