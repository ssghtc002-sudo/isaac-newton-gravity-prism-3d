"""torpedo_mat_blast.py — AgX Molten-Amber Blast, IOR-1.05 Thin-Shell Bubble, Collapse Pancake & Water-Hammer Jet Shaders (R7, <= 165 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]
import torpedo_mat_vfx as MV


def _build_subsea_blast(root: Any) -> bpy.types.Material:
    """V2: Multi-lobe AgX molten underwater blast (white-gold 26 -> amber-orange 16 -> volcanic soot ~0.40)."""
    mat, nt, out = MV.new_mat("Mat_VFX_SubseaBlast")
    fl = nt.nodes.new("ShaderNodeValue"); fl.name = "FlashIntensity"; fl.outputs[0].default_value = 1.0
    vec = MV.obj_vec(nt, root, (0.44, 0.44, 0.44))
    t_coarse = MV.domain_warp_noise(nt, vec, 0.85, 0.82, 1.75, detail=7.0, rough=0.66)
    t_fine = MV.domain_warp_noise(nt, vec, 1.85, 0.55, 4.6, detail=8.0, rough=0.70)
    turb = MV.mix_n(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=t_coarse, b_sock=t_fine)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.40
    core = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.28, clamp=True)
    heat = MV.math_n(nt, "MULTIPLY", turb, MV.map_range(nt, core, 0.0, 1.0, 0.48, 1.24), clamp=True)
    soot_m = MV.map_range(nt, heat, 0.35, 0.45, 0.0, 1.0, "SMOOTHSTEP")
    amber_m = MV.map_range(nt, heat, 0.45, 0.66, 0.0, 1.0, "SMOOTHSTEP")
    white_m = MV.map_range(nt, heat, 0.64, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    c_amb = MV.mix_n(nt, "RGBA", amber_m, (1.0, 0.36, 0.008, 1.0), (1.0, 0.68, 0.035, 1.0))
    c_hot = MV.mix_n(nt, "RGBA", white_m, (1.0, 0.68, 0.035, 1.0), (1.0, 0.96, 0.78, 1.0), a_sock=c_amb)
    col = MV.mix_n(nt, "RGBA", soot_m, MV.SOOT_BLACK, (1.0, 0.36, 0.008, 1.0), b_sock=c_hot)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"])
    s_amb = MV.map_range(nt, heat, 0.39, 0.66, 0.06, 16.5, "SMOOTHSTEP")
    s_core = MV.map_range(nt, heat, 0.64, 0.86, 0.0, 26.0, "SMOOTHSTEP")
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "ADD", s_amb, s_core), fl.outputs[0]), em.inputs["Strength"])
    alpha = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, core, 0.04, 0.50, 0.30, 1.0),
                      MV.map_range(nt, turb, 0.20, 0.54, 0.40, 1.0), clamp=True)
    MV._mix_transparent(nt, MV.math_n(nt, "MULTIPLY", alpha, fl.outputs[0], clamp=True), em.outputs["Emission"], out)
    return mat


def _build_gas_bubble(root: Any) -> bpy.types.Material:
    """V2.2: Deep translucent pressurized cavitation gas (smoky-teal/charcoal boiling turbulence + amber combustion veins + silvery-aqua Fresnel rim, ZERO BsdfGlass white sticker!)."""
    mat, nt, out = MV.new_mat("Mat_VFX_GasBubble")
    gl = nt.nodes.new("ShaderNodeValue"); gl.name = "BubbleGlow"; gl.outputs[0].default_value = 0.55
    vec = MV.obj_vec(nt, root, (0.34, 0.34, 0.34))
    w_big = MV.domain_warp_noise(nt, vec, 1.15, 0.85, 2.8, detail=7.5, rough=0.66)
    w_fin = MV.domain_warp_noise(nt, vec, 2.60, 0.50, 7.2, detail=7.0, rough=0.68)
    boil = MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=w_big, b_sock=w_fin)
    vein = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MULTIPLY", w_fin, v1=2.0), v1=1.0)), clamp=True), v1=3.2, clamp=True)

    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.34
    rim = MV.math_n(nt, "POWER", lw.outputs["Fresnel"], v1=2.3, clamp=True)
    deep_ctr = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=2.4, clamp=True)

    # Dark smoky-teal / volcanic-charcoal boiling gas body (ZERO flat white glass center!)
    body = nt.nodes.new("ShaderNodeBsdfDiffuse"); body.inputs["Roughness"].default_value = 0.88
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, boil, 0.24, 0.82, 0.0, 1.0, "SMOOTHSTEP"),
                          (0.005, 0.013, 0.020, 1.0), (0.032, 0.118, 0.150, 1.0)), body.inputs["Color"])
    MV.add_bump(nt, boil, body, 0.58, 0.09)

    # Crisp silvery-aqua grazing Fresnel cavitation interface rim
    rim_gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    rim_gl.inputs["Color"].default_value, rim_gl.inputs["Roughness"].default_value = (0.58, 0.88, 0.96, 1.0), 0.16
    MV.add_bump(nt, boil, rim_gl, 0.42, 0.06)
    rim_em = nt.nodes.new("ShaderNodeEmission")
    rim_em.inputs["Color"].default_value, rim_em.inputs["Strength"].default_value = (0.48, 0.84, 0.94, 1.0), 0.92
    rim_sh = nt.nodes.new("ShaderNodeMixShader"); rim_sh.inputs["Fac"].default_value = 0.44
    nt.links.new(rim_gl.outputs["BSDF"], rim_sh.inputs[1]); nt.links.new(rim_em.outputs["Emission"], rim_sh.inputs[2])

    shell = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, rim, 0.10, 0.88, 0.06, 0.78, "SMOOTHSTEP"), shell.inputs["Fac"])
    nt.links.new(body.outputs["BSDF"], shell.inputs[1]); nt.links.new(rim_sh.outputs["Shader"], shell.inputs[2])

    # Subtle warm amber residual combustion veins deep inside boiling core (strength <= 1.65)
    vein_m = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", deep_ctr, vein), MV.map_range(nt, boil, 0.44, 0.84, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, boil, 0.62, 0.88, 0.0, 1.0, "SMOOTHSTEP"),
                          (1.0, 0.36, 0.012, 1.0), (1.0, 0.64, 0.045, 1.0)), em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", vein_m, gl.outputs[0]), v1=1.65), em.inputs["Strength"])

    final_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.math_n(nt, "MULTIPLY", vein_m, v1=0.52, clamp=True), final_sh.inputs["Fac"])
    nt.links.new(shell.outputs["Shader"], final_sh.inputs[1]); nt.links.new(em.outputs["Emission"], final_sh.inputs[2])

    alpha = MV.math_n(nt, "ADD", MV.map_range(nt, rim, 0.02, 0.86, 0.58, 0.94, "SMOOTHSTEP"),
                      MV.map_range(nt, boil, 0.30, 0.84, 0.0, 0.22, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, final_sh.outputs["Shader"], out)
    return mat


def _build_toroid_froth(root: Any) -> bpy.types.Material:
    """V2.1: Dense turbulent collapsing cavitation foam/water vortex (deep dark-teal pockets + churning backlit crests, ZERO glass UFO!)."""
    mat, nt, out = MV.new_mat("Mat_VFX_ToroidFroth")
    vec = MV.obj_vec(nt, root, (0.58, 0.58, 0.42))
    t_big = MV.domain_warp_noise(nt, vec, 1.35, 0.78, 3.6, detail=8.0, rough=0.68)
    t_fin = MV.domain_warp_noise(nt, vec, 2.80, 0.45, 8.4, detail=7.0, rough=0.70)
    turb = MV.mix_n(nt, "FLOAT", 0.38, 0.5, 0.5, a_sock=t_big, b_sock=t_fin)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.36
    core = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.35, clamp=True)

    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Roughness"].default_value = 0.86
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, turb, 0.28, 0.78, 0.0, 1.0, "SMOOTHSTEP"),
                          (0.014, 0.062, 0.095, 1.0), (0.54, 0.80, 0.88, 1.0)), dif.inputs["Color"])
    MV.add_bump(nt, turb, dif, 0.48, 0.06)

    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.38, 0.74, 0.86, 1.0), 0.16
    MV.add_bump(nt, turb, gl, 0.42, 0.05)

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", turb, (0.06, 0.34, 0.48, 1.0), (0.64, 0.88, 0.96, 1.0)), em.inputs["Color"])
    nt.links.new(MV.map_range(nt, turb, 0.48, 0.86, 0.04, 0.92, "SMOOTHSTEP"), em.inputs["Strength"])

    ms1 = nt.nodes.new("ShaderNodeMixShader"); ms1.inputs["Fac"].default_value = 0.24
    nt.links.new(dif.outputs["BSDF"], ms1.inputs[1]); nt.links.new(gl.outputs["BSDF"], ms1.inputs[2])
    ms2 = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(MV.map_range(nt, turb, 0.46, 0.84, 0.10, 0.44, "SMOOTHSTEP"), ms2.inputs["Fac"])
    nt.links.new(ms1.outputs["Shader"], ms2.inputs[1]); nt.links.new(em.outputs["Emission"], ms2.inputs[2])

    alpha = MV.math_n(nt, "MULTIPLY", core, MV.map_range(nt, turb, 0.26, 0.68, 0.0, 0.84, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, ms2.outputs["Shader"], out)
    return mat


def _build_void_core(root: Any) -> bpy.types.Material:
    """V2.2: Deep abyssal pitch-navy implosion vacuum pocket with crisp cyan-white outer shear rim (clearly legible at f=1290)."""
    mat, nt, out = MV.new_mat("Mat_VFX_VoidCore")
    turb = MV.domain_warp_noise(nt, MV.obj_vec(nt, root, (0.65, 0.65, 0.55)), 1.4, 0.62, 4.4, detail=7.0, rough=0.68)
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Color"].default_value = (0.0004, 0.0022, 0.006, 1.0)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.34, 0.84, 0.98, 1.0)
    nt.links.new(MV.map_range(nt, turb, 0.42, 0.86, 0.18, 1.15, "SMOOTHSTEP"), em.inputs["Strength"])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.34
    core = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.20, clamp=True)
    rim = MV.math_n(nt, "POWER", lw.outputs["Fresnel"], v1=3.2, clamp=True)
    ms = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(MV.map_range(nt, rim, 0.18, 0.88, 0.0, 0.72, "SMOOTHSTEP"), ms.inputs["Fac"])
    nt.links.new(dif.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    MV._mix_transparent(nt, MV.map_range(nt, core, 0.06, 0.72, 0.25, 0.94, "SMOOTHSTEP"), ms.outputs["Shader"], out)
    return mat


def _build_water_hammer_jet(root: Any) -> bpy.types.Material:
    """V2.1: Fast translucent high-energy vertical liquid hammer (vertical velocity streaks + refractive sheen + feathered mist, ZERO opaque white diffuse)."""
    mat, nt, out = MV.new_mat("Mat_VFX_WaterHammerJet")
    # Strongly stretched along Z for crisp upward hydrostatic velocity streaks
    streak = MV.domain_warp_noise(nt, MV.obj_vec(nt, root, (1.45, 1.45, 0.14)), 1.25, 0.65, 4.4, detail=8.0, rough=0.68)
    fine_s = MV.domain_warp_noise(nt, MV.obj_vec(nt, root, (2.60, 2.60, 0.28)), 1.80, 0.38, 7.6, detail=7.0, rough=0.66)
    fil = MV.mix_n(nt, "FLOAT", 0.40, 0.5, 0.5, a_sock=streak, b_sock=fine_s)

    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    v_fade = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Y"], 0.0, 0.12, 0.0, 1.0, "SMOOTHSTEP"),
                       MV.map_range(nt, sep.outputs["Y"], 0.86, 1.0, 1.0, 0.22, "SMOOTHSTEP"), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.34
    edge_soft = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.75, clamp=True)

    glass = nt.nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value, glass.inputs["Roughness"].default_value, glass.inputs["IOR"].default_value = (0.50, 0.84, 0.94, 1.0), 0.08, 1.333
    MV.add_bump(nt, fil, glass, 0.38, 0.04)

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, fil, 0.42, 0.82, 0.0, 1.0, "SMOOTHSTEP"),
                          (0.32, 0.78, 0.94, 1.0), (0.88, 0.97, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(MV.map_range(nt, fil, 0.34, 0.84, 0.32, 1.55, "SMOOTHSTEP"), em.inputs["Strength"])

    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, fil, 0.38, 0.78, 0.25, 0.68, "SMOOTHSTEP"), ms.inputs["Fac"])
    nt.links.new(glass.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])

    holes = MV.map_range(nt, fil, 0.34, 0.74, 0.0, 0.72, "SMOOTHSTEP")
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", edge_soft, v_fade), holes, clamp=True)
    MV._mix_transparent(nt, alpha, ms.outputs["Shader"], out)
    return mat


def _build_spray_breakup(root: Any) -> bpy.types.Material:
    """V2.1: Feathered translucent backlit whitewater impact spray & mist breakup (ZERO chalky opaque paper)."""
    mat, nt, out = MV.new_mat("Mat_VFX_SprayBreakup")
    turb = MV.domain_warp_noise(nt, MV.obj_vec(nt, root, (0.85, 0.85, 0.48)), 1.45, 0.68, 6.0, detail=8.0, rough=0.70)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.36
    soft = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.65, clamp=True)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.76, 0.92, 0.98, 1.0), 0.14
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", turb, (0.44, 0.80, 0.94, 1.0), (0.90, 0.98, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(MV.map_range(nt, turb, 0.34, 0.82, 0.22, 1.18, "SMOOTHSTEP"), em.inputs["Strength"])
    ms = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(MV.map_range(nt, turb, 0.35, 0.80, 0.30, 0.74, "SMOOTHSTEP"), ms.inputs["Fac"])
    nt.links.new(gl.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    alpha = MV.math_n(nt, "MULTIPLY", soft, MV.map_range(nt, turb, 0.36, 0.76, 0.0, 0.68, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, ms.outputs["Shader"], out)
    return mat


def _build_blast_compression(root: Any) -> bpy.types.Material:
    """V2.2: Soft-feathered underwater acoustic pressure ripple (strictly alpha <= 0.22, zero spiky jellyfish!)."""
    mat, nt, out = MV.new_mat("Mat_VFX_BlastCompression")
    vec = MV.obj_vec(nt, root, (0.42, 0.42, 0.42))
    rip = MV.domain_warp_noise(nt, vec, 1.2, 0.42, 3.8, detail=6.0, rough=0.60)
    caust = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MULTIPLY", rip, v1=2.0), v1=1.0)), clamp=True), v1=3.0, clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.28
    rim = MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=3.2, clamp=True)
    mod = MV.math_n(nt, "MULTIPLY", rim, MV.map_range(nt, rip, 0.24, 0.84, 0.28, 1.0, "SMOOTHSTEP"), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", caust, (0.42, 0.84, 0.98, 1.0), (0.86, 0.96, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(MV.map_range(nt, mod, 0.0, 1.0, 0.0, 1.35), em.inputs["Strength"])
    alpha = MV.math_n(nt, "ADD", MV.map_range(nt, mod, 0.05, 0.92, 0.0, 0.19, "SMOOTHSTEP"), MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", caust, rim), v1=0.03), clamp=True)
    MV._mix_transparent(nt, MV.math_n(nt, "MINIMUM", alpha, v1=0.22), em.outputs["Emission"], out)
    return mat


def build_blast_materials(local_roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    r_env = MV.pick_root(local_roots, "env", "ocean", "hero")
    return {
        "subsea_blast": _build_subsea_blast(r_env),
        "blast_compression": _build_blast_compression(r_env),
        "gas_bubble": _build_gas_bubble(r_env),
        "toroid_froth": _build_toroid_froth(r_env),
        "void_core": _build_void_core(r_env),
        "water_hammer_jet": _build_water_hammer_jet(r_env),
        "spray_breakup": _build_spray_breakup(r_env),
    }
