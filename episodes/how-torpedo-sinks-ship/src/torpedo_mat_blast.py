"""torpedo_mat_blast.py — V2.4 Feathered AgX Plasma/Steam, Multi-Octave Boiling Gas Dome, Vortex Collapse, Liquid Hammer & Thin Stress Edges (<= 310 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]
import torpedo_mat_vfx as MV


def _build_subsea_micro_bubble(root: Any) -> bpy.types.Material:
    """V2.4: Physical translucent Glass/Glossy + Transparent subsea micro-bubbles (ZERO bright hollow cheerio rings, shadow bypass)."""
    mat, nt, out = MV.new_mat("Mat_VFX_SubseaMicroBubble")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.26
    glass = nt.nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value, glass.inputs["Roughness"].default_value, glass.inputs["IOR"].default_value = (0.78, 0.94, 0.99, 1.0), 0.06, 1.08
    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value, gloss.inputs["Roughness"].default_value = (0.76, 0.93, 0.99, 1.0), 0.14
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, lw.outputs["Fresnel"], 0.05, 0.85, 0.20, 0.62, "SMOOTHSTEP"), ms.inputs["Fac"])
    nt.links.new(glass.outputs["BSDF"], ms.inputs[1]); nt.links.new(gloss.outputs["BSDF"], ms.inputs[2])
    # Subtle soft depth-scatter (uniform, NO rim spike -> ZERO thick hollow rings!)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.58, 0.84, 0.94, 1.0), 0.14
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(ms.outputs["Shader"], add.inputs[0]); nt.links.new(em.outputs["Emission"], add.inputs[1])
    alpha = MV.map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.44, 0.22, "SMOOTHSTEP")
    MV._mix_transparent(nt, alpha, add.outputs["Shader"], out)
    return mat


def _build_subsea_blast(root: Any) -> bpy.types.Material:
    """V2.5 (0785): Rich molten AgX amber-gold core ((1,0.36,0.008)->(1,0.68,0.035)) punching through dark turbulent cavitation pockets."""
    mat, nt, out = MV.new_mat("Mat_VFX_SubseaBlast")
    fl = nt.nodes.new("ShaderNodeValue"); fl.name = "FlashIntensity"; fl.outputs[0].default_value = 1.0
    vec = MV.obj_vec(nt, root, (0.44, 0.44, 0.44))
    t_coarse = MV.domain_warp_noise(nt, vec, 0.92, 1.05, 2.2, detail=8.0, rough=0.68)
    t_fine = MV.domain_warp_noise(nt, vec, 2.50, 0.64, 6.2, detail=7.0, rough=0.72)
    turb = MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=t_coarse, b_sock=t_fine)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndi = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    core = MV.math_n(nt, "POWER", ndi, v1=2.30, clamp=True)
    heat = MV.math_n(nt, "MULTIPLY", core, MV.map_range(nt, turb, 0.28, 0.88, 0.08, 1.15), clamp=True)
    # Deeper dark cavitation/soot pockets (soot_cut ~0.44-0.58) so molten amber-gold punches dramatically without pale cream washout!
    soot_mask = MV.map_range(nt, turb, 0.44, 0.62, 0.0, 1.0, "SMOOTHSTEP")

    c_soot = MV.mix_n(nt, "RGBA", soot_mask, (0.014, 0.004, 0.002, 1.0), (1.0, 0.36, 0.008, 1.0))
    c_gold = MV.mix_n(nt, "RGBA", MV.map_range(nt, heat, 0.42, 0.88, 0.0, 1.0, "SMOOTHSTEP"),
                      (1.0, 0.36, 0.008, 1.0), (1.0, 0.68, 0.035, 1.0), a_sock=c_soot)
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(c_gold, em.inputs["Color"])
    s_fire = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, heat, 0.16, 0.90, 0.8, 11.8, "SMOOTHSTEP"),
                       MV.map_range(nt, soot_mask, 0.0, 1.0, 0.08, 1.0))
    nt.links.new(MV.math_n(nt, "MULTIPLY", s_fire, fl.outputs[0]), em.inputs["Strength"])
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", core, MV.map_range(nt, turb, 0.32, 0.74, 0.0, 0.92, "SMOOTHSTEP")),
                      fl.outputs[0], clamp=True)
    MV._mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_blast_compression(root: Any) -> bpy.types.Material:
    """V2.5 (0785): Wide feathered outer boiling cavitation mist shell (abs(dot(N,I))^2.35 * warped_noise, strict keel Z-clip, ZERO geode rock rind!)."""
    mat, nt, out = MV.new_mat("Mat_VFX_BlastCompression")
    max_z = nt.nodes.new("ShaderNodeValue"); max_z.name = "BlastMaxZ"; max_z.outputs[0].default_value = -7.35
    vec = MV.obj_vec(nt, root, (0.30, 0.30, 0.30))
    w1 = MV.domain_warp_noise(nt, vec, 0.78, 1.08, 2.0, detail=8.0, rough=0.70)
    w2 = MV.domain_warp_noise(nt, vec, 2.35, 0.62, 5.8, detail=7.0, rough=0.72)
    turb = MV.mix_n(nt, "FLOAT", 0.40, 0.5, 0.5, a_sock=w1, b_sock=w2)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndi = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    feath = MV.math_n(nt, "POWER", ndi, v1=2.35, clamp=True)
    psep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(MV.obj_vec(nt, root), psep.inputs["Vector"])
    z_clip = MV.map_range(nt, MV.math_n(nt, "SUBTRACT", psep.outputs["Z"], max_z.outputs[0]), -0.95, 0.0, 1.0, 0.0, "SMOOTHSTEP")

    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Roughness"].default_value = 0.94
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, turb, 0.32, 0.84, 0.0, 1.0), (0.04, 0.24, 0.34, 1.0), (0.68, 0.86, 0.94, 1.0)), dif.inputs["Color"])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, feath, 0.30, 0.88, 0.0, 1.0, "SMOOTHSTEP"),
                          (0.10, 0.44, 0.58, 1.0), (1.0, 0.44, 0.03, 1.0)), em.inputs["Color"])
    nt.links.new(MV.map_range(nt, turb, 0.36, 0.86, 0.08, 0.52, "SMOOTHSTEP"), em.inputs["Strength"])
    ms = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(MV.map_range(nt, turb, 0.38, 0.84, 0.26, 0.52, "SMOOTHSTEP"), ms.inputs["Fac"])
    nt.links.new(dif.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", feath, z_clip),
                      MV.map_range(nt, turb, 0.42, 0.82, 0.0, 0.30, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, ms.outputs["Shader"], out)
    return mat


def _build_gas_bubble(root: Any) -> bpy.types.Material:
    """V2.4 (0975): Multi-octave domain-warped billowing white-cyan gas globe (ZERO uniform Voronoi styrofoam & ZERO top brown smudge!)."""
    mat, nt, out = MV.new_mat("Mat_VFX_GasBubble")
    gl = nt.nodes.new("ShaderNodeValue"); gl.name = "BubbleGlow"; gl.outputs[0].default_value = 0.25
    vec = MV.obj_vec(nt, root, (0.22, 0.22, 0.26))
    w_macro = MV.domain_warp_noise(nt, vec, 0.52, 1.05, 1.15, detail=8.0, rough=0.66)
    w_med = MV.domain_warp_noise(nt, vec, 1.45, 0.72, 3.10, detail=8.0, rough=0.70)
    w_fine = MV.domain_warp_noise(nt, vec, 3.40, 0.38, 7.60, detail=6.0, rough=0.68)
    boil_m = MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=w_macro, b_sock=w_med)
    boil = MV.mix_n(nt, "FLOAT", 0.24, 0.5, 0.5, a_sock=boil_m, b_sock=w_fine)
    bump_n = MV.add_bump(nt, boil, None, 0.56, 0.16)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndi = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    core_soft = MV.math_n(nt, "POWER", ndi, v1=1.60, clamp=True)

    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Roughness"].default_value = 0.90
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, boil, 0.22, 0.80, 0.0, 1.0, "SMOOTHSTEP"),
                          (0.32, 0.68, 0.82, 1.0), (0.94, 0.99, 1.0, 1.0)), dif.inputs["Color"])
    nt.links.new(bump_n, dif.inputs["Normal"])

    # Clean cool-white backlit boiling steam scatter (NO muddy brown/orange top hull-contact smudge!)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, boil, 0.26, 0.84, 0.0, 1.0, "SMOOTHSTEP"),
                          (0.42, 0.80, 0.94, 1.0), (0.95, 0.99, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "ADD", MV.map_range(nt, boil, 0.28, 0.86, 0.30, 1.18, "SMOOTHSTEP"),
                           MV.math_n(nt, "MULTIPLY", gl.outputs[0], v1=0.35)), em.inputs["Strength"])
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, boil, 0.28, 0.82, 0.32, 0.64, "SMOOTHSTEP"), ms.inputs["Fac"])
    nt.links.new(dif.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    alpha = MV.math_n(nt, "MULTIPLY", core_soft, MV.map_range(nt, boil, 0.24, 0.72, 0.16, 0.92, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, ms.outputs["Shader"], out)
    return mat


def _build_gas_bubble_core(root: Any) -> bpy.types.Material:
    """V2.4 (0975): Clean luminous pressurized steam-white core (zero brown/orange top leak)."""
    mat, nt, out = MV.new_mat("Mat_VFX_GasBubbleCore")
    gl = nt.nodes.new("ShaderNodeValue"); gl.name = "BubbleGlow"; gl.outputs[0].default_value = 0.25
    turb = MV.domain_warp_noise(nt, MV.obj_vec(nt, root, (0.32, 0.32, 0.32)), 0.85, 0.76, 2.4, detail=6.0, rough=0.64)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.44
    core = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=2.50, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", turb, (0.68, 0.90, 0.98, 1.0), (0.98, 0.99, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.map_range(nt, turb, 0.25, 0.85, 1.2, 2.8), MV.math_n(nt, "ADD", gl.outputs[0], v1=0.35)), em.inputs["Strength"])
    alpha = MV.math_n(nt, "MULTIPLY", core, MV.map_range(nt, turb, 0.34, 0.78, 0.08, 0.56, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_gas_bubble_halo(root: Any) -> bpy.types.Material:
    """V2.5 (0975): Soft feathered outer cavitation mist halo STRICTLY clamped to alpha=0.0 above curved keel_bottom(x)-0.18!"""
    mat, nt, out = MV.new_mat("Mat_VFX_GasBubbleHalo")
    keel_max = nt.nodes.new("ShaderNodeValue"); keel_max.name = "HaloKeelMaxZ"; keel_max.outputs[0].default_value = -1.40
    hog_drop = nt.nodes.new("ShaderNodeValue"); hog_drop.name = "HaloHogDrop"; hog_drop.outputs[0].default_value = 0.0048
    turb = MV.domain_warp_noise(nt, MV.obj_vec(nt, root, (0.36, 0.36, 0.36)), 1.05, 0.85, 3.4, detail=7.0, rough=0.68)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndi = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    feath = MV.math_n(nt, "POWER", ndi, v1=2.25, clamp=True)
    # Hard curved-keel local-ocean Z cutoff: z_lim(x) = HaloKeelMaxZ - HaloHogDrop * x^2 -> alpha=0.0 for z >= z_lim!
    psep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(MV.obj_vec(nt, root), psep.inputs["Vector"])
    x_sq = MV.math_n(nt, "MULTIPLY", psep.outputs["X"], psep.outputs["X"])
    z_lim = MV.math_n(nt, "SUBTRACT", keel_max.outputs[0], MV.math_n(nt, "MULTIPLY", hog_drop.outputs[0], x_sq))
    z_clip = MV.map_range(nt, MV.math_n(nt, "SUBTRACT", psep.outputs["Z"], z_lim), -0.95, 0.0, 1.0, 0.0, "SMOOTHSTEP")

    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Color"].default_value, dif.inputs["Roughness"].default_value = (0.72, 0.92, 0.98, 1.0), 0.90
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.52, 0.86, 0.98, 1.0)
    nt.links.new(MV.map_range(nt, turb, 0.30, 0.84, 0.14, 0.58), em.inputs["Strength"])
    ms = nt.nodes.new("ShaderNodeMixShader"); ms.inputs["Fac"].default_value = 0.45
    nt.links.new(dif.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", feath, z_clip),
                      MV.map_range(nt, turb, 0.36, 0.80, 0.0, 0.30, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, ms.outputs["Shader"], out)
    return mat


def _build_toroid_froth(root: Any) -> bpy.types.Material:
    """V2.4 (1290 LOCKED): Asymmetric inward-imploding toroidal vortex cavity with feathered edges & deep shaded bottom jet-entry funnel."""
    mat, nt, out = MV.new_mat("Mat_VFX_ToroidFroth")
    vec = MV.obj_vec(nt, root, (0.30, 0.30, 0.24))
    t_big = MV.domain_warp_noise(nt, vec, 0.72, 1.05, 1.8, detail=8.0, rough=0.68)
    t_fin = MV.domain_warp_noise(nt, vec, 2.20, 0.56, 5.2, detail=7.0, rough=0.70)
    turb = MV.mix_n(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=t_big, b_sock=t_fin)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndi = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    core = MV.math_n(nt, "POWER", ndi, v1=2.10, clamp=True)

    nsep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geom.outputs["Normal"], nsep.inputs["Vector"])
    up_crest = MV.map_range(nt, nsep.outputs["Z"], -0.65, 0.55, 0.0, 1.0, "SMOOTHSTEP")
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Roughness"].default_value = 0.88
    c_rim = MV.mix_n(nt, "RGBA", MV.map_range(nt, turb, 0.26, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (0.14, 0.46, 0.62, 1.0), (0.92, 0.98, 1.0, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", up_crest, (0.04, 0.20, 0.30, 1.0), (0.92, 0.98, 1.0, 1.0), b_sock=c_rim), dif.inputs["Color"])
    MV.add_bump(nt, turb, dif, 0.54, 0.12)

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", up_crest, (0.08, 0.38, 0.54, 1.0), (0.86, 0.97, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.map_range(nt, turb, 0.32, 0.84, 0.24, 1.35, "SMOOTHSTEP"),
                           MV.map_range(nt, up_crest, 0.0, 1.0, 0.35, 1.0)), em.inputs["Strength"])
    ms = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(MV.map_range(nt, turb, 0.36, 0.82, 0.28, 0.62, "SMOOTHSTEP"), ms.inputs["Fac"])
    nt.links.new(dif.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    alpha = MV.math_n(nt, "MULTIPLY", core, MV.map_range(nt, turb, 0.32, 0.76, 0.0, 0.76, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, ms.outputs["Shader"], out)
    return mat


def _build_water_hammer_jet(root: Any, name: str = "Mat_VFX_WaterHammerJet", top_floor: float = 0.18, bot_lo: float = 0.06, bot_hi: float = 0.42) -> bpy.types.Material:
    """High-velocity vertical water-hammer jet shader (LOCKED default params for 1290 JetBud; V2.5 column uses dense top & soft vortex base)."""
    mat, nt, out = MV.new_mat(name)
    streak = MV.domain_warp_noise(nt, MV.obj_vec(nt, root, (2.40, 2.40, 0.08)), 1.50, 0.72, 5.4, detail=8.0, rough=0.70)
    fine_s = MV.domain_warp_noise(nt, MV.obj_vec(nt, root, (3.60, 3.60, 0.16)), 2.20, 0.45, 9.2, detail=7.0, rough=0.68)
    fil = MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=streak, b_sock=fine_s)
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    uv_er = MV.math_n(nt, "ADD", sep.outputs["Y"], MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "SUBTRACT", fil, v1=0.5), v1=0.44))
    v_fade = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, uv_er, bot_lo, bot_hi, 0.0, 1.0, "SMOOTHSTEP"),
                       MV.map_range(nt, sep.outputs["Y"], 0.84, 1.0, 1.0, top_floor, "SMOOTHSTEP"), clamp=True)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndi = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    edge_soft = MV.math_n(nt, "POWER", ndi, v1=1.95, clamp=True)

    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Roughness"].default_value = 0.84
    nt.links.new(MV.mix_n(nt, "RGBA", fil, (0.34, 0.78, 0.92, 1.0), (0.96, 0.99, 1.0, 1.0)), dif.inputs["Color"])
    MV.add_bump(nt, fil, dif, 0.44, 0.05)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, fil, 0.34, 0.82, 0.0, 1.0, "SMOOTHSTEP"),
                          (0.32, 0.80, 0.96, 1.0), (0.96, 0.99, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(MV.map_range(nt, fil, 0.28, 0.82, 0.55, 2.25, "SMOOTHSTEP"), em.inputs["Strength"])
    ms = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(MV.map_range(nt, fil, 0.30, 0.78, 0.36, 0.76, "SMOOTHSTEP"), ms.inputs["Fac"])
    nt.links.new(dif.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", edge_soft, v_fade), MV.map_range(nt, fil, 0.30, 0.72, 0.0, 0.86, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, ms.outputs["Shader"], out)
    return mat


def _build_spray_breakup(root: Any) -> bpy.types.Material:
    """V2.5 (1440): Dense boiling keel-contact mushrooming splash skirt (FULL contact core at uv.Y=0..0.44, feathered curling outer tips)."""
    mat, nt, out = MV.new_mat("Mat_VFX_SprayBreakup")
    t1 = MV.domain_warp_noise(nt, MV.obj_vec(nt, root, (0.44, 0.44, 0.36)), 1.05, 0.92, 3.4, detail=8.0, rough=0.70)
    t2 = MV.domain_warp_noise(nt, MV.obj_vec(nt, root, (1.10, 1.10, 0.85)), 1.85, 0.55, 6.8, detail=7.0, rough=0.70)
    turb = MV.mix_n(nt, "FLOAT", 0.38, 0.5, 0.5, a_sock=t1, b_sock=t2)
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    # FULL dense foam right at the keel-impact contact interface (uv.Y=0..0.46), feathering organically to 0 at curling outer tips!
    uv_er = MV.math_n(nt, "ADD", sep.outputs["Y"], MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "SUBTRACT", turb, v1=0.5), v1=0.36))
    v_fade = MV.map_range(nt, uv_er, 0.50, 0.96, 1.0, 0.0, "SMOOTHSTEP")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndi = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    soft = MV.math_n(nt, "POWER", ndi, v1=1.45, clamp=True)

    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Roughness"].default_value = 0.86
    nt.links.new(MV.mix_n(nt, "RGBA", turb, (0.28, 0.72, 0.88, 1.0), (0.95, 0.99, 1.0, 1.0)), dif.inputs["Color"])
    MV.add_bump(nt, turb, dif, 0.52, 0.08)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", turb, (0.34, 0.80, 0.94, 1.0), (0.96, 0.99, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(MV.map_range(nt, turb, 0.28, 0.82, 0.38, 1.48, "SMOOTHSTEP"), em.inputs["Strength"])
    ms = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(MV.map_range(nt, turb, 0.32, 0.80, 0.34, 0.68, "SMOOTHSTEP"), ms.inputs["Fac"])
    nt.links.new(dif.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", soft, v_fade), MV.map_range(nt, turb, 0.26, 0.72, 0.0, 0.88, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, ms.outputs["Shader"], out)
    return mat


def build_keel_stress_steel(root: Any) -> bpy.types.Material:
    """V2.4 (1700): Subtle AgX molten/stress glow (1.0, 0.32, 0.01) applied STRICTLY to thin sheared bevel fracture edges of buckled dark-steel girders!"""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Keel_StressSteel", principled=True)
    stress_v = nt.nodes.new("ShaderNodeValue"); stress_v.name = "StressGlowFactor"; stress_v.outputs[0].default_value = 0.0
    vec = MV.obj_vec(nt, None, (2.2, 2.2, 2.2))
    n_var = MV.domain_warp_noise(nt, vec, 1.4, 0.45, 4.2, detail=7.0, rough=0.66)
    hot_m = MV.math_n(nt, "MULTIPLY", stress_v.outputs[0], MV.map_range(nt, n_var, 0.24, 0.84, 0.35, 1.0, "SMOOTHSTEP"), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", hot_m, (0.06, 0.07, 0.08, 1.0), (0.34, 0.08, 0.01, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n_var, 0.20, 0.82, 0.22, 0.38), bsdf.inputs["Roughness"])
    nt.links.new(MV.mix_n(nt, "RGBA", hot_m, (0.95, 0.24, 0.008, 1.0), (1.0, 0.32, 0.01, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", hot_m, v1=4.2), bsdf.inputs["Emission Strength"])
    MV.add_bump(nt, n_var, bsdf, 0.34, 0.003)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.90), (("Specular IOR Level",), 0.50), (("Anisotropic",), 0.50)))
    return mat


def build_blast_materials(local_roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    r_env = MV.pick_root(local_roots, "env", "ocean", "hero")
    r_ship = MV.pick_root(local_roots, "ship", "hero")
    stress_steel = build_keel_stress_steel(r_ship)
    return {
        "subsea_micro_bubble": _build_subsea_micro_bubble(r_env),
        "subsea_blast": _build_subsea_blast(r_env),
        "blast_compression": _build_blast_compression(r_env),
        "gas_bubble": _build_gas_bubble(r_env),
        "gas_bubble_core": _build_gas_bubble_core(r_env),
        "gas_bubble_halo": _build_gas_bubble_halo(r_env),
        "toroid_froth": _build_toroid_froth(r_env),
        "water_hammer_jet": _build_water_hammer_jet(r_env),
        "water_hammer_column": _build_water_hammer_jet(r_env, "Mat_VFX_WaterHammerColumn", top_floor=0.92, bot_lo=0.04, bot_hi=0.34),
        "spray_breakup": _build_spray_breakup(r_env),
        "keel_stress_steel": stress_steel,
        "gold_highlight": stress_steel,
    }
