"""airbag_mat_fx2.py — Round-2 AgX VFX materials for `how-car-airbag-works` (S2-27, <= 350 lines).

Thin smooth MEMS telemetry beam, amber-gold NaN3 flame flash (soot_cut 0.5, 2-stage domain-warped noise, ZERO Voronoi),
ember sparks, thin optical shock ring and chalk-white sodium-azide talc puffs (solid instanced meshes, ZERO volumes).
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import airbag_mat_vfx as MV

SOOT_CUT = 0.45


def _abs_dot_ni(nt: Any, power: float = 2.4) -> Any:
    """Exact Fresnel core feather: `abs(dot(N, I)) ** power` (1.0 at center -> 0.0 at grazing edge)."""
    gm = nt.nodes.new("ShaderNodeNewGeometry")
    dp = MV.vmath(nt, "DOT_PRODUCT", gm.outputs["Normal"], gm.outputs["Incoming"])
    return MV.math_n(nt, "POWER", MV.math_n(nt, "ABSOLUTE", dp, clamp=True), float(power), clamp=True)


def build_mems_pulse(local_root: Any) -> bpy.types.Material:
    """Fresnel-feathered (`abs(dot(N,I))^2.4`) vivid amber-gold energy streaks (Em 18, ZERO glass-pill rim)."""
    mat, nt, out = MV.new_mat("Mat_MEMS_Telemetry_Pulse")
    vec = MV.obj_vec(nt, local_root, (1.0, 1.0, 1.0))
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction, wave.wave_profile = "BANDS", "X", "SIN"
    wave.inputs["Scale"].default_value, wave.inputs["Distortion"].default_value = 3.8, 0.0
    nt.links.new(vec, wave.inputs["Vector"])
    nt.links.new(MV.val_node(nt, "Pulse_Phase", 0.0), wave.inputs["Phase Offset"])
    core = _abs_dot_ni(nt, 2.4)
    travel = MV.map_range(nt, wave.outputs["Fac"], 0.08, 0.92, 0.55, 1.0, "SMOOTHSTEP")
    col = MV.mix_n(nt, "RGBA", core, (1.00, 0.40, 0.015, 1.0), (1.00, 0.60, 0.035, 1.0))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", travel, 18.0), MV.val_node(nt, "Pulse_Intensity", 1.0)), em.inputs["Strength"])
    opac = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", core, 0.94, clamp=True), MV.val_node(nt, "Pulse_Opacity", 1.0), clamp=True)
    MV._mix_transp(nt, opac, em.outputs["Emission"], out)
    return mat


def build_mems_halo(local_root: Any) -> bpy.types.Material:
    """Feathered (`abs(dot(N,I))^2.4`) electric amber-gold trigger aura around the MEMS circuit harness."""
    mat, nt, out = MV.new_mat("Mat_MEMS_Pulse_Halo")
    feather = _abs_dot_ni(nt, 2.4)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.00, 0.52, 0.03, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", feather, MV.math_n(nt, "MULTIPLY", MV.val_node(nt, "Pulse_Halo_Strength", 1.0), 7.5)), em.inputs["Strength"])
    MV._mix_transp(nt, MV.math_n(nt, "MULTIPLY", feather, 0.30, clamp=True), em.outputs["Emission"], out)
    return mat


def build_flame_flash(local_root: Any) -> bpy.types.Material:
    """Ferocious AgX molten amber-gold NaN3 flash ((1.0,0.30,0.005)->(1.0,0.65,0.025), Em 16-22, soot_cut=0.45, ZERO beige diffuse!)."""
    mat, nt, out = MV.new_mat("Mat_NaN3_Thermal_Flash")
    vec = MV.obj_vec(nt, local_root, (13.0, 13.0, 13.0))
    turb = MV.domain_warp_noise(nt, vec, warp_scale=3.4, warp_amp=0.58, main_scale=7.8, detail=7.5, rough=0.68)
    core_rim = _abs_dot_ni(nt, 2.1)
    heat = MV.math_n(nt, "MULTIPLY", core_rim, MV.map_range(nt, turb, 0.22, 0.86, 0.06, 1.0, "SMOOTHSTEP"), clamp=True)
    soot_m = MV.map_range(nt, turb, 0.42, 0.56, 0.0, 1.0, "SMOOTHSTEP")
    c_mid = MV.mix_n(nt, "RGBA", MV.map_range(nt, heat, 0.16, 0.62, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.20, 0.002, 1.0), (1.00, 0.34, 0.006, 1.0))
    c_amber = MV.mix_n(nt, "RGBA", MV.map_range(nt, heat, 0.58, 0.96, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.34, 0.006, 1.0), (1.00, 0.65, 0.022, 1.0), a_sock=c_mid)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(c_amber, em.inputs["Color"])
    em_str = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", soot_m, MV.map_range(nt, heat, 0.18, 0.92, 16.0, 22.0, "SMOOTHSTEP")), MV.val_node(nt, "Flash_Intensity", 1.0))
    nt.links.new(em_str, em.inputs["Strength"])
    soot_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    soot_bsdf.inputs["Base Color"].default_value = (0.004, 0.003, 0.003, 1.0)
    MV.set_bsdf(soot_bsdf, ((("Roughness",), 0.98), (("Specular IOR Level", "Specular"), 0.0)))
    ms_fire = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(soot_m, ms_fire.inputs["Fac"])
    nt.links.new(soot_bsdf.outputs["BSDF"], ms_fire.inputs[1])
    nt.links.new(em.outputs["Emission"], ms_fire.inputs[2])
    alpha = MV.map_range(nt, heat, 0.14, 0.68, 0.0, 0.84, "SMOOTHSTEP")
    MV._mix_transp(nt, alpha, ms_fire.outputs["Shader"], out)
    return mat


def build_ember_spark() -> bpy.types.Material:
    """Fierce AgX molten amber-gold spark streak: (1.0,0.32,0.005)->(1.0,0.65,0.024), Strength 18.0."""
    mat, nt, out = MV.new_mat("Mat_Ember_Spark")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.facing_rim(nt, 0.38, 1.3), (1.00, 0.32, 0.005, 1.0), (1.00, 0.65, 0.024, 1.0)), em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.val_node(nt, "Ember_Glow", 1.0), 18.0), em.inputs["Strength"])
    MV.shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def build_shock_ring() -> bpy.types.Material:
    """Thin optical electric-violet/cyan shock ring (open lathe ribbon, feathered edges)."""
    mat, nt, out = MV.new_mat("Mat_Shock_Ring")
    rim = MV.facing_rim(nt, 0.4, 1.2)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", rim, (0.42, 0.22, 1.0, 1.0), MV.CYAN_CORE), em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.val_node(nt, "Shock_Glow", 1.0), 9.0), em.inputs["Strength"])
    MV._mix_transp(nt, MV.math_n(nt, "MULTIPLY", MV.map_range(nt, rim, 0.0, 0.9, 0.0, 0.85, "SMOOTHSTEP"), MV.val_node(nt, "Shock_Glow", 1.0), clamp=True), em.outputs["Emission"], out)
    return mat


def build_talc_puff(local_root: Any = None) -> bpy.types.Material:
    """Cool-white N2 vent plume: linear (0.86,0.94,1.0) Emission(0.85)+Principled(rough=0.75), pow(|N.I|,1.6), shadow-bypass."""
    mat, nt, out = MV.new_mat("Mat_Talc_Puff")
    cool_n2 = (0.86, 0.94, 1.00, 1.0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    MV.set_bsdf(bsdf, ((("Base Color",), cool_n2), (("Metallic",), 0.0), (("Roughness",), 0.75), (("Specular IOR Level", "Specular"), 0.05), (("Coat Weight",), 0.0)))
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = cool_n2, 0.85
    ms_gas = nt.nodes.new("ShaderNodeMixShader")
    ms_gas.inputs["Fac"].default_value = 0.56
    nt.links.new(bsdf.outputs["BSDF"], ms_gas.inputs[1])
    nt.links.new(em.outputs["Emission"], ms_gas.inputs[2])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    mouth_in = MV.map_range(nt, sep.outputs["Y"], 0.0, 0.05, 0.82, 1.0, "SMOOTHSTEP")
    tip_out = MV.map_range(nt, sep.outputs["Y"], 0.14, 1.00, 1.0, 0.0, "SMOOTHSTEP")
    axial = MV.math_n(nt, "MULTIPLY", mouth_in, tip_out, clamp=True)
    streak_vec = MV.obj_vec(nt, None, (9.0, 9.0, 2.2))
    turb = MV.domain_warp_noise(nt, streak_vec, warp_scale=2.2, warp_amp=0.28, main_scale=4.4, detail=5.0, rough=0.56)
    wisps_base = MV.map_range(nt, turb, 0.22, 0.80, 0.48, 1.0, "SMOOTHSTEP")
    wisps_tail = MV.map_range(nt, turb, 0.36, 0.78, 0.20, 1.0, "SMOOTHSTEP")
    wisps = MV.mix_n(nt, "FLOAT", MV.map_range(nt, sep.outputs["Y"], 0.25, 0.85, 0.0, 1.0, "SMOOTHSTEP"), 0.5, 0.5, a_sock=wisps_base, b_sock=wisps_tail)
    feather = _abs_dot_ni(nt, 1.6)
    opac = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", feather, axial, clamp=True), MV.math_n(nt, "MULTIPLY", wisps, 0.22, clamp=True), clamp=True)
    MV._mix_transp(nt, opac, ms_gas.outputs["Shader"], out)
    return mat


def build_fx2_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    mems_root = MV.pick_root(local_roots, "mems", "sedan", "hero")
    infl_root = MV.pick_root(local_roots, "inflator", "steering", "hero")
    bag_root = MV.pick_root(local_roots, "airbag", "vent", "hero")
    return {
        "mems_telemetry_pulse": build_mems_pulse(mems_root), "mems_pulse_halo": build_mems_halo(mems_root),
        "nan3_thermal_flash": build_flame_flash(infl_root), "ember_spark": build_ember_spark(),
        "shock_ring": build_shock_ring(), "talc_puff": build_talc_puff(bag_root),
    }
