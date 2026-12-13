"""sub_mat_vfx_extra.py — Specialized Feathered Flow Ribbons, Ragged Bow/Breach Foam & Runoff Shaders (<= 175 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]
import sub_mat_vfx as MV

RGBA, VEC3 = MV.RGBA, MV.VEC3


def build_flow_ribbon_mat(
    name: str, core_c: RGBA, tip_c: RGBA, em_lo: float, em_hi: float,
    alpha_peak: float, wins: tuple[tuple[int, int, float], ...],
) -> bpy.types.Material:
    """Sleek translucent UV-tapered flow ribbon & chevron shader (AgX-saturated, soft tail/edge feather, shadow-bypassed)."""
    mat, nt, out = MV.new_mat(name)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    u_s, v_s = sep.outputs["X"], sep.outputs["Y"]

    # Smooth cross-ribbon U feather (soft glowing edges, zero hard block borders) & tail-to-tip V taper
    u_arch = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", u_s, MV.math_n(nt, "SUBTRACT", v0=1.0, s1=u_s, clamp=True)), v1=4.0, clamp=True)
    u_soft = MV.math_n(nt, "POWER", u_arch, v1=0.65, clamp=True)
    v_tail = MV.map_range(nt, v_s, 0.0, 0.36, 0.0, 1.0, "SMOOTHSTEP")
    v_tip = MV.map_range(nt, v_s, 0.92, 1.0, 1.0, 0.15, "SMOOTHSTEP")
    v_env = MV.math_n(nt, "MULTIPLY", v_tail, v_tip, clamp=True)

    # Subtle internal energy flow shimmer along ribbon length
    flow_n = MV.domain_warp_noise(nt, MV.obj_vec(nt, None, (0.45, 0.45, 0.45)), 0.9, 0.22, 2.2, detail=4.0, rough=0.50)
    col = MV.mix_n(nt, "RGBA", MV.map_range(nt, v_s, 0.20, 0.92, 0.0, 1.0, "SMOOTHSTEP"), core_c, tip_c)
    pulse = MV._pulse_value(nt, f"{name}_Pulse", wins)
    em_base = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, v_s, 0.05, 0.92, em_lo, em_hi, "SMOOTHSTEP"), MV.map_range(nt, flow_n, 0.2, 0.8, 0.86, 1.14))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", em_base, pulse), em.inputs["Strength"])

    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", u_soft, v_env, clamp=True), MV.math_n(nt, "MULTIPLY", MV.map_range(nt, flow_n, 0.15, 0.85, 0.82, 1.0), v1=alpha_peak), clamp=True)
    MV.mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def build_expel_billow_plume() -> bpy.types.Material:
    """High-contrast per-plume domain-warped turbulent billow exhaust (ObjectInfo seed + ragged cauliflower alpha!)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_VFX_ExpelBubblePlume", principled=True)
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    seed_off = MV.vmath(nt, "SCALE", MV.vmath(nt, "ADD", oi.outputs["Location"], vec1=(11.3, 17.9, 5.7)), scale=0.45)
    vec = MV.vmath(nt, "ADD", MV.obj_vec(nt, None, (0.92, 0.92, 0.58)), seed_off)
    billow = MV.domain_warp_noise(nt, vec, 1.45, 0.92, 4.8, detail=11.0, rough=0.78)
    eddy = MV.noise(nt, vec, 11.5, detail=8.5, rough=0.74).outputs["Fac"]
    fine = MV.noise(nt, vec, 28.0, detail=7.0, rough=0.70).outputs["Fac"]
    froth = MV.mix_n(nt, "FLOAT", 0.28, 0.5, 0.5, a_sock=MV.mix_n(nt, "FLOAT", 0.40, 0.5, 0.5, a_sock=billow, b_sock=eddy), b_sock=fine)
    # High-contrast shadowed ocean-teal troughs vs crisp sunlit aerated whitewater crests
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, froth, 0.30, 0.74, 0.0, 1.0, "SMOOTHSTEP"), (0.05, 0.24, 0.38, 1.0), (0.98, 1.0, 1.0, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, froth, 0.24, 0.78, 0.22, 0.54), bsdf.inputs["Roughness"])
    MV.add_bump(nt, froth, bsdf, 0.98, 0.095)
    MV.set_bsdf(bsdf, ((("IOR",), 1.333), (("Specular IOR Level",), 0.32), (("Coat Weight",), 0.14), (("Coat Roughness",), 0.22), (("Subsurface Weight",), 0.0), (("Emission Color",), (0.52, 0.88, 0.98, 1.0))))
    nt.links.new(MV.map_range(nt, froth, 0.45, 0.84, 0.04, 0.26, "SMOOTHSTEP"), bsdf.inputs["Emission Strength"])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.34
    core = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.95, clamp=True)
    # Aggressive turbulent erosion carving distinct billowing lobes & transparent pockets
    turbulent_a = MV.map_range(nt, froth, 0.39, 0.74, 0.0, 0.88, "SMOOTHSTEP")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    v_erode = MV.math_n(nt, "ADD", sep.outputs["Y"], MV.map_range(nt, billow, 0.12, 0.88, -0.18, 0.26))
    v_env = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Y"], 0.0, 0.12, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, v_erode, 0.40, 0.86, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    raw_a = MV.math_n(nt, "MULTIPLY", core, turbulent_a, clamp=True)
    MV.mix_transparent(nt, MV.math_n(nt, "MULTIPLY", raw_a, v_env, clamp=True), bsdf.outputs["BSDF"], out)
    return mat


def build_expel_micro_bubble() -> bpy.types.Material:
    """Crisp refractive high-contrast underwater micro-bubble clusters detaching & curling upward on f=1680."""
    mat, nt, bsdf, out = MV.new_mat("Mat_VFX_ExpelMicroBubble", principled=True)
    sh = MV.domain_warp_noise(nt, MV.obj_vec(nt, None, (2.6, 2.6, 2.6)), 1.0, 0.28, 3.8, detail=5.0, rough=0.56)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, sh, 0.22, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (0.76, 0.94, 1.0, 1.0), (0.98, 1.0, 1.0, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.04), (("IOR",), 1.333), (("Transmission Weight", "Transmission"), 0.86), (("Specular IOR Level",), 0.78), (("Coat Weight",), 0.88), (("Coat Roughness",), 0.03), (("Subsurface Weight",), 0.0), (("Emission Color",), (0.80, 0.96, 1.0, 1.0)), (("Emission Strength",), 0.18)))
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    rim = MV.map_range(nt, lw.outputs["Facing"], 0.08, 0.84, 0.28, 0.88, "SMOOTHSTEP")
    alpha = MV.math_n(nt, "MULTIPLY", rim, MV.map_range(nt, sh, 0.18, 0.85, 0.65, 1.0, "SMOOTHSTEP"), clamp=True)
    MV.mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out)
    return mat


def build_hull_bow_foam() -> bpy.types.Material:
    """High-freq ragged lacy bow-wave foam hugging the wet submarine hull (0090/0280/0540/0720; leaves 1210 untouched!)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_VFX_HullBowFoam", principled=True)
    vec = MV.obj_vec(nt, None, (1.55, 1.55, 1.55))
    lacy = MV.domain_warp_noise(nt, vec, 1.85, 0.68, 6.2, detail=10.5, rough=0.76)
    bubbles = MV.noise(nt, vec, 22.0, detail=8.0, rough=0.72).outputs["Fac"]
    foam = MV.mix_n(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=lacy, b_sock=bubbles)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, foam, 0.34, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.72, 0.88, 0.96, 1.0), (0.98, 0.995, 1.0, 1.0)), bsdf.inputs["Base Color"])
    MV.add_bump(nt, foam, bsdf, 0.85, 0.045)
    MV.set_bsdf(bsdf, ((("Roughness",), 0.56), (("Specular IOR Level",), 0.14), (("Coat Weight",), 0.0), (("Subsurface Weight",), 0.0), (("Emission Color",), (0.86, 0.95, 1.0, 1.0)), (("Emission Strength",), 0.08)))
    # High-contrast ragged lacy tendrils breaking cleanly against dark ocean water
    ragged_a = MV.map_range(nt, foam, 0.44, 0.74, 0.0, 0.88, "SMOOTHSTEP")
    MV.mix_transparent(nt, MV.math_n(nt, "MULTIPLY", ragged_a, MV._uv_envelope(nt, lacy, four_side=False), clamp=True), bsdf.outputs["BSDF"], out)
    return mat


def build_breach_crater_turbulent() -> bpy.types.Material:
    """Smooth boiling aerated white sea-foam crater bed (Roughness 0.56-0.74, ZERO translucent blue ice/wax chunks!)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_VFX_BreachCraterWater", principled=True)
    vec = MV.obj_vec(nt, None, (0.42, 0.42, 0.42))
    turb = MV.domain_warp_noise(nt, vec, 1.75, 0.72, 6.2, detail=11.0, rough=0.76)
    chop = MV.noise(nt, vec, 24.0, detail=9.5, rough=0.74).outputs["Fac"]
    fine = MV.noise(nt, vec, 68.0, detail=8.5, rough=0.72).outputs["Fac"]
    h_mix = MV.mix_n(nt, "FLOAT", 0.34, 0.5, 0.5, a_sock=MV.mix_n(nt, "FLOAT", 0.44, 0.5, 0.5, a_sock=turb, b_sock=chop), b_sock=fine)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    # Heavy aerated white sea-foam masking across BOTH base and crests (kills dark glossy ice look!)
    base_boost = MV.map_range(nt, sep.outputs["Y"], 0.0, 0.72, 0.86, 0.24, "SMOOTHSTEP")
    foam_drive = MV.math_n(nt, "ADD", base_boost, MV.map_range(nt, h_mix, 0.22, 0.78, -0.24, 0.62))
    crest = MV.map_range(nt, foam_drive, 0.30, 0.74, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", crest, (0.52, 0.78, 0.88, 1.0), (0.99, 0.996, 1.0, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.mix_n(nt, "FLOAT", crest, 0.56, 0.74), bsdf.inputs["Roughness"])
    MV.add_bump(nt, h_mix, bsdf, 0.85, 0.065)
    MV.set_bsdf(bsdf, ((("Specular IOR Level",), 0.14), (("Coat Weight",), 0.0), (("Subsurface Weight",), 0.0), (("Emission Color",), (0.90, 0.97, 1.0, 1.0))))
    nt.links.new(MV.math_n(nt, "MULTIPLY", crest, v1=0.08), bsdf.inputs["Emission Strength"])
    env = MV._uv_envelope(nt, turb, four_side=False)
    lacy = MV.map_range(nt, h_mix, 0.30, 0.66, 0.0, 0.94, "SMOOTHSTEP")
    MV.mix_transparent(nt, MV.math_n(nt, "MULTIPLY", env, MV.mix_n(nt, "FLOAT", crest, 0.22, 0.94, a_sock=lacy), clamp=True), bsdf.outputs["BSDF"], out)
    return mat


def build_breach_runoff_froth() -> bpy.types.Material:
    """Organic irregular domain-warped cascading water ribbons pouring off keel (ZERO uniform shower-curtain stripes!)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_VFX_BreachRunoff", principled=True)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    # 3D object-space multi-scale domain-warped pouring streams (each staggered ribbon gets unique organic breakup!)
    v_coarse = MV.obj_vec(nt, None, (0.28, 0.28, 0.055))
    v_med = MV.obj_vec(nt, None, (0.88, 0.88, 0.16))
    clump = MV.domain_warp_noise(nt, v_coarse, 1.15, 0.72, 2.4, detail=6.5, rough=0.66)
    ribbons = MV.domain_warp_noise(nt, v_med, 1.45, 0.64, 4.2, detail=9.5, rough=0.72)
    mist = MV.noise(nt, MV.obj_vec(nt, None, (2.2, 2.2, 0.55)), 11.5, detail=8.0, rough=0.70).outputs["Fac"]
    froth = MV.mix_n(nt, "FLOAT", 0.30, 0.5, 0.5, a_sock=MV.mix_n(nt, "FLOAT", 0.52, 0.5, 0.5, a_sock=clump, b_sock=ribbons), b_sock=mist)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, froth, 0.26, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.78, 0.92, 0.98, 1.0), (0.995, 1.0, 1.0, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, froth, 0.24, 0.78, 0.26, 0.58), bsdf.inputs["Roughness"])
    MV.add_bump(nt, froth, bsdf, 0.58, 0.032)
    MV.set_bsdf(bsdf, ((("Specular IOR Level",), 0.30), (("Coat Weight",), 0.20), (("Coat Roughness",), 0.12), (("Subsurface Weight",), 0.0), (("Emission Color",), (0.90, 0.97, 1.0, 1.0)), (("Emission Strength",), 0.12)))
    # Heavy irregular noise erosion on side edges & bottom edge -> ZERO straight horizontal bottom cutoff!
    u_erode = MV.math_n(nt, "ADD", sep.outputs["X"], MV.map_range(nt, ribbons, 0.12, 0.88, -0.18, 0.18))
    u_env = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, u_erode, 0.06, 0.28, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, u_erode, 0.72, 0.94, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    v_erode = MV.math_n(nt, "ADD", sep.outputs["Y"], MV.map_range(nt, clump, 0.14, 0.86, -0.26, 0.24))
    v_env = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Y"], 0.0, 0.14, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, v_erode, 0.52, 0.94, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    stream_cut = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, clump, 0.36, 0.68, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, froth, 0.38, 0.76, 0.0, 0.78, "SMOOTHSTEP"), clamp=True)
    alpha = MV.math_n(nt, "MULTIPLY", stream_cut, MV.math_n(nt, "MULTIPLY", u_env, v_env, clamp=True), clamp=True)
    MV.mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out)
    return mat


def build_breach_foam_turbulent() -> bpy.types.Material:
    """Boiling aerated white surf collar & multi-shell spray billow shader (Roughness 0.58-0.74, exclusively f>=1848!)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_VFX_BreachFoamTurb", principled=True)
    vec = MV.obj_vec(nt, None, (1.05, 1.05, 1.05))
    lacy = MV.domain_warp_noise(nt, vec, 2.0, 0.78, 7.2, detail=11.5, rough=0.76)
    grain = MV.noise(nt, vec, 32.0, detail=9.5, rough=0.74).outputs["Fac"]
    foam = MV.mix_n(nt, "FLOAT", 0.38, 0.5, 0.5, a_sock=lacy, b_sock=grain)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, foam, 0.28, 0.72, 0.0, 1.0, "SMOOTHSTEP"), (0.76, 0.91, 0.97, 1.0), (0.995, 0.998, 1.0, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, foam, 0.24, 0.78, 0.58, 0.74), bsdf.inputs["Roughness"])
    MV.add_bump(nt, foam, bsdf, 0.88, 0.068)
    MV.set_bsdf(bsdf, ((("Specular IOR Level",), 0.12), (("Coat Weight",), 0.0), (("Subsurface Weight",), 0.0), (("Emission Color",), (0.92, 0.97, 1.0, 1.0)), (("Emission Strength",), 0.10)))
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.28
    feather = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=0.65, clamp=True)
    ragged_a = MV.math_n(nt, "MULTIPLY", feather, MV.map_range(nt, foam, 0.34, 0.68, 0.0, 0.92, "SMOOTHSTEP"), clamp=True)
    MV.mix_transparent(nt, MV.math_n(nt, "MULTIPLY", ragged_a, MV._uv_envelope(nt, lacy, four_side=False), clamp=True), bsdf.outputs["BSDF"], out)
    return mat
