"""airbag_mat_fx2.py — Round-2 AgX VFX materials for `how-car-airbag-works` (S2-27, <= 350 lines).

Thin smooth MEMS telemetry beam, amber-gold NaN3 flame flash (soot_cut 0.5, 2-stage domain-warped noise, ZERO Voronoi),
ember sparks, thin optical shock ring and chalk-white sodium-azide talc puffs (solid instanced meshes, ZERO volumes).
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import airbag_mat_vfx as MV

SOOT_CUT = 0.42


def build_mems_pulse(local_root: Any) -> bpy.types.Material:
    """Thin smooth electric-cyan telemetry beam: soft facing falloff + gently travelling brightness (no dashes)."""
    mat, nt, out = MV.new_mat("Mat_MEMS_Telemetry_Pulse")
    vec = MV.obj_vec(nt, local_root, (1.0, 1.0, 1.0))
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction, wave.wave_profile = "BANDS", "X", "SIN"
    wave.inputs["Scale"].default_value, wave.inputs["Distortion"].default_value = 1.6, 0.0
    nt.links.new(vec, wave.inputs["Vector"])
    nt.links.new(MV.val_node(nt, "Pulse_Phase", 0.0), wave.inputs["Phase Offset"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    core = MV.math_n(nt, "POWER", lw.outputs["Facing"], 1.6, clamp=True)              # bright spine, soft edge
    travel = MV.map_range(nt, wave.outputs["Fac"], 0.0, 1.0, 0.7, 1.0)
    col = MV.mix_n(nt, "RGBA", core, MV.CYAN_DEEP, MV.CYAN_CORE)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", travel, 9.0), MV.val_node(nt, "Pulse_Intensity", 1.0)), em.inputs["Strength"])
    MV._mix_transp(nt, MV.math_n(nt, "MULTIPLY", MV.map_range(nt, core, 0.0, 0.8, 0.12, 0.95, "SMOOTHSTEP"), MV.val_node(nt, "Pulse_Opacity", 1.0), clamp=True), em.outputs["Emission"], out)
    return mat


def build_mems_halo(local_root: Any) -> bpy.types.Material:
    """Very faint feathered cyan sheath hugging the thin beam."""
    mat, nt, out = MV.new_mat("Mat_MEMS_Pulse_Halo")
    feather = MV.facing_rim(nt, 0.5, 1.4)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = MV.CYAN_ELECTRIC
    nt.links.new(MV.math_n(nt, "MULTIPLY", feather, MV.math_n(nt, "MULTIPLY", MV.val_node(nt, "Pulse_Halo_Strength", 1.0), 3.0)), em.inputs["Strength"])
    MV._mix_transp(nt, MV.math_n(nt, "MULTIPLY", feather, 0.35, clamp=True), em.outputs["Emission"], out)
    return mat


def build_flame_flash(local_root: Any) -> bpy.types.Material:
    """Blazing AgX molten amber-gold NaN3 ignition (1.0,0.36,0.008)->(1.0,0.68,0.035) + soot_cut=0.40, Em 9.0-15.5."""
    mat, nt, out = MV.new_mat("Mat_NaN3_Thermal_Flash")
    vec = MV.obj_vec(nt, local_root, (8.0, 8.0, 8.0))
    turb = MV.domain_warp_noise(nt, vec, warp_scale=2.4, warp_amp=0.42, main_scale=5.2, detail=7.0, rough=0.62)
    core_rim = MV.facing_rim(nt, 0.42, 1.45, invert=True)
    heat = MV.math_n(nt, "MULTIPLY", core_rim, MV.map_range(nt, turb, 0.18, 0.86, 0.20, 1.0, "SMOOTHSTEP"), clamp=True)
    # Dark volcanic soot veins below soot_cut=0.40 contrasting against blazing molten amber-gold (ZERO milky white!)
    soot_m = MV.map_range(nt, turb, 0.32, 0.48, 0.0, 1.0, "SMOOTHSTEP")
    c_amber = MV.mix_n(nt, "RGBA", MV.map_range(nt, heat, 0.36, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.36, 0.008, 1.0), (1.00, 0.68, 0.035, 1.0))
    c_soot = MV.mix_n(nt, "RGBA", soot_m, MV.SOOT_VOLCANIC, (1.00, 0.36, 0.008, 1.0), b_sock=c_amber)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = MV.SOOT_VOLCANIC
    MV.set_bsdf(bsdf, ((("Roughness",), 0.92), (("Specular IOR Level", "Specular"), 0.04)))
    nt.links.new(c_soot, bsdf.inputs["Emission Color"])
    em_str = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", soot_m, MV.map_range(nt, heat, 0.30, 0.92, 9.0, 15.5, "SMOOTHSTEP")), MV.val_node(nt, "Flash_Intensity", 1.0))
    nt.links.new(em_str, bsdf.inputs["Emission Strength"])
    alpha = MV.map_range(nt, heat, 0.08, 0.58, 0.0, 0.92, "SMOOTHSTEP")
    MV._mix_transp(nt, alpha, bsdf.outputs["BSDF"], out)
    return mat


def build_ember_spark() -> bpy.types.Material:
    """Sharp bright golden-orange motion-blurred spark streak: (1.0, 0.42, 0.012)->(1.0, 0.70, 0.04), Strength 26."""
    mat, nt, out = MV.new_mat("Mat_Ember_Spark")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.facing_rim(nt, 0.35, 1.2), (1.00, 0.40, 0.010, 1.0), (1.00, 0.70, 0.040, 1.0)), em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.val_node(nt, "Ember_Glow", 1.0), 26.0), em.inputs["Strength"])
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
    """Crisp translucent rearward nitrogen vent mist plumes (domain-warped organic Noise + sleek 0.26m fade)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_Talc_Puff", principled=True)
    bsdf.inputs["Base Color"].default_value = (0.86, 0.90, 0.94, 1.0)
    MV.set_bsdf(bsdf, ((("Roughness",), 0.94), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.04), (("Sheen Weight",), 0.0), (("Emission Color",), (0.84, 0.89, 0.94, 1.0)), (("Emission Strength",), 0.24)))
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    tip_fade = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.0, 0.025, 0.35, 1.0, "SMOOTHSTEP"), MV.map_range(nt, sep.outputs["Z"], 0.06, 0.25, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    vec = MV.obj_vec(nt, local_root, (6.5, 6.5, 3.8))
    wisps = MV.map_range(nt, MV.domain_warp_noise(nt, vec, warp_scale=2.8, warp_amp=0.32, main_scale=6.4, detail=5.5, rough=0.62), 0.26, 0.80, 0.18, 1.0, "SMOOTHSTEP")
    feather = MV.facing_rim(nt, 0.46, 2.0, invert=True)
    opac = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", feather, tip_fade, clamp=True), MV.math_n(nt, "MULTIPLY", wisps, 0.30, clamp=True), clamp=True)
    MV._mix_transp(nt, opac, bsdf.outputs["BSDF"], out)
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
