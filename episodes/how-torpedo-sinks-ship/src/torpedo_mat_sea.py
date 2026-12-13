"""torpedo_mat_sea.py — Realistic Sky-Reflecting Ocean Surface, Waterline Meniscus & Breach Spray Shaders (V2.2, <= 185 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import studio_animation as SA
import torpedo_contract as C
import torpedo_mat_vfx as MV


def _sea_height(nt: Any, root: Any, t_sock: Any) -> tuple[Any, Any, Any]:
    """3-octave animated wave height field in env-local space (swell / chop / capillary ripples)."""
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(MV.math_n(nt, "MULTIPLY", t_sock, v1=0.65), comb.inputs["X"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", t_sock, v1=0.38), comb.inputs["Y"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", t_sock, v1=0.18), comb.inputs["Z"])
    vec = MV.vmath(nt, "ADD", MV.obj_vec(nt, root), comb.outputs["Vector"])
    swell = MV.noise(nt, vec, 0.065, detail=4.0, rough=0.52, dist=0.22).outputs["Fac"]
    chop = MV.noise(nt, vec, 0.34, detail=6.0, rough=0.60, dist=0.24).outputs["Fac"]
    ripple = MV.noise(nt, vec, 2.2, detail=7.0, rough=0.62).outputs["Fac"]
    h = MV.math_n(
        nt, "ADD",
        MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", swell, v1=0.52), MV.math_n(nt, "MULTIPLY", chop, v1=0.32)),
        MV.math_n(nt, "MULTIPLY", ripple, v1=0.16),
    )
    crest = MV.map_range(
        nt, MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", chop, v1=0.72), MV.math_n(nt, "MULTIPLY", ripple, v1=0.28)),
        0.62, 0.84, 0.0, 1.0, "SMOOTHSTEP",
    )
    return h, crest, chop


def _build_ocean_surface(root: Any) -> bpy.types.Material:
    """Opaque choppy Atlantic ocean surface (IOR 1.333 Fresnel reflecting 4K HDRI sky + whitecaps + hull foam + shadow bypass)."""
    mat, nt, out = MV.new_mat("Mat_Subsea_OceanSurface")
    t = nt.nodes.new("ShaderNodeValue"); t.name = "SeaTime"; t.outputs[0].default_value = 0.0
    shock = nt.nodes.new("ShaderNodeValue"); shock.name = "ShockFoam"; shock.outputs[0].default_value = 0.0
    h, crest, chop = _sea_height(nt, root, t.outputs[0])
    bump_n = MV.add_bump(nt, h, None, 0.56, 0.32)

    # Physical water body: deep Atlantic marine navy-teal with sunlit turquoise wave-crest scatter
    body = nt.nodes.new("ShaderNodeBsdfDiffuse")
    nt.links.new(
        MV.mix_n(nt, "RGBA", MV.map_range(nt, chop, 0.30, 0.78, 0.0, 1.0, "SMOOTHSTEP"),
                 (0.005, 0.026, 0.048, 1.0), (0.018, 0.095, 0.135, 1.0)),
        body.inputs["Color"],
    )
    nt.links.new(bump_n, body.inputs["Normal"])

    # Crisp Fresnel sky reflection (reflects open 4K .exr HDRI sky & clouds naturally!)
    glint = nt.nodes.new("ShaderNodeBsdfGlossy")
    glint.inputs["Color"].default_value = (0.86, 0.94, 1.0, 1.0)
    nt.links.new(MV.map_range(nt, crest, 0.0, 1.0, 0.038, 0.115), glint.inputs["Roughness"])
    nt.links.new(bump_n, glint.inputs["Normal"])

    fr = nt.nodes.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.333
    nt.links.new(bump_n, fr.inputs["Normal"])
    water_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, fr.outputs["Fac"], 0.02, 0.96, 0.18, 0.94, "SMOOTHSTEP"), water_sh.inputs["Fac"])
    nt.links.new(body.outputs["BSDF"], water_sh.inputs[1])
    nt.links.new(glint.outputs["BSDF"], water_sh.inputs[2])

    # Natural aerated hull-contact waterline foam + detonation/sinking churn foam
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 6, False, 3.8
    fine_r = MV.noise(nt, MV.obj_vec(nt, root, (1.0, 1.0, 1.0)), 4.6, detail=8.0, rough=0.68, dist=0.25).outputs["Fac"]
    hull_foam = MV.math_n(
        nt, "MULTIPLY",
        MV.map_range(nt, ao.outputs["AO"], 0.25, 0.88, 1.0, 0.0, "SMOOTHSTEP"),
        MV.map_range(nt, fine_r, 0.34, 0.68, 0.28, 1.0), clamp=True,
    )
    pos_xy = MV.obj_vec(nt, root, (1.0, 1.0, 0.0))
    dist_xy = nt.nodes.new("ShaderNodeVectorMath"); dist_xy.operation = "LENGTH"; nt.links.new(pos_xy, dist_xy.inputs[0])
    rad_ring = MV.map_range(nt, dist_xy.outputs["Value"], 34.0, 6.0, 0.0, 1.0, "SMOOTHSTEP")
    shock_f = MV.math_n(
        nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", shock.outputs[0], rad_ring),
        MV.map_range(nt, fine_r, 0.38, 0.72, 0.0, 0.82), clamp=True,
    )
    foam = MV.math_n(
        nt, "ADD", MV.math_n(nt, "ADD", hull_foam, MV.math_n(nt, "MULTIPLY", crest, v1=0.26)), shock_f, clamp=True,
    )
    foam_sh = nt.nodes.new("ShaderNodeBsdfDiffuse")
    foam_sh.inputs["Color"].default_value, foam_sh.inputs["Roughness"].default_value = (0.80, 0.88, 0.92, 1.0), 0.78
    mix_f = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, foam, 0.16, 0.66, 0.0, 0.92, "SMOOTHSTEP"), mix_f.inputs["Fac"])
    nt.links.new(water_sh.outputs["Shader"], mix_f.inputs[1])
    nt.links.new(foam_sh.outputs["BSDF"], mix_f.inputs[2])

    # Shadow bypass so sunlight still illuminates underwater red keel cleanly
    MV.shadow_bypass(nt, mix_f.outputs["Shader"], out)
    return mat


def _build_ocean_meniscus(root: Any) -> bpy.types.Material:
    """V2.3: Subtle dark-marine feathered ocean trailing edge behind ship (ZERO bright cyan-silver ruler bar!)."""
    mat, nt, out = MV.new_mat("Mat_Ocean_Meniscus")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    rip = MV.noise(nt, MV.obj_vec(nt, root, (0.45, 0.45, 0.45)), 2.2, detail=6.0, rough=0.62).outputs["Fac"]
    v_top = MV.map_range(nt, sep.outputs["Y"], 0.0, 0.90, 0.0, 1.0, "SMOOTHSTEP")
    crest_line = MV.map_range(nt, sep.outputs["Y"], 0.80, 1.0, 0.0, 1.0, "SMOOTHSTEP")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(
        MV.mix_n(nt, "RGBA", crest_line, (0.015, 0.085, 0.135, 1.0), (0.08, 0.24, 0.34, 1.0)),
        em.inputs["Color"],
    )
    nt.links.new(MV.map_range(nt, crest_line, 0.0, 1.0, 0.20, 0.46), em.inputs["Strength"])
    alpha = MV.math_n(
        nt, "MULTIPLY",
        MV.math_n(nt, "POWER", v_top, v1=1.85, clamp=True),
        MV.map_range(nt, rip, 0.24, 0.84, 0.22, 0.56, "SMOOTHSTEP"), clamp=True,
    )
    MV._mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_spray_drop(root: Any) -> bpy.types.Material:
    """V2.6 (1740/1840): Soft wispy noise-broken sea-spray mist puffs (alpha <= 0.28, strong grazing Fresnel, ZERO radial needles!)."""
    mat, nt, out = MV.new_mat("Mat_VFX_SprayDroplet")
    vec = MV.obj_vec(nt, root, (0.55, 0.55, 0.38))
    t1 = MV.domain_warp_noise(nt, vec, 0.92, 0.85, 2.6, detail=7.0, rough=0.68)
    t2 = MV.domain_warp_noise(nt, vec, 2.35, 0.48, 6.4, detail=6.0, rough=0.70)
    turb = MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=t1, b_sock=t2)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndi = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    soft = MV.math_n(nt, "POWER", ndi, v1=2.45, clamp=True)
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Color"].default_value, dif.inputs["Roughness"].default_value = (0.86, 0.91, 0.95, 1.0), 0.94
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.80, 0.89, 0.94, 1.0), 0.12
    add = nt.nodes.new("ShaderNodeAddShader"); nt.links.new(dif.outputs["BSDF"], add.inputs[0]); nt.links.new(em.outputs["Emission"], add.inputs[1])
    alpha = MV.math_n(nt, "MULTIPLY", soft, MV.map_range(nt, turb, 0.40, 0.84, 0.0, 0.28, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, add.outputs["Shader"], out)
    return mat


def _build_geyser_spray(root: Any) -> bpy.types.Material:
    """V2.4 (1740/1840): Rich deep-teal-to-white aerated whitewater geyser with strong turbulent hole breakup (ZERO flat solid white wall!)."""
    mat, nt, out = MV.new_mat("Mat_VFX_GeyserSpray")
    ph = nt.nodes.new("ShaderNodeValue"); ph.name = "GeyserPhase"; ph.outputs[0].default_value = 0.0
    fade = nt.nodes.new("ShaderNodeValue"); fade.name = "GeyserFade"; fade.outputs[0].default_value = 1.0
    comb = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(ph.outputs[0], comb.inputs["Z"])
    vec = MV.vmath(nt, "ADD", MV.obj_vec(nt, root, (1.15, 1.15, 0.20)), comb.outputs["Vector"])
    turb = MV.domain_warp_noise(nt, vec, 0.82, 0.88, 2.5, detail=8.0, rough=0.68)
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    uv_erode = MV.math_n(nt, "ADD", sep.outputs["Y"], MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "SUBTRACT", turb, v1=0.5), v1=0.40))
    v_mask = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, uv_erode, 0.04, 0.24, 0.0, 1.0, "SMOOTHSTEP"),
                       MV.map_range(nt, uv_erode, 0.56, 0.96, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndi = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    core = MV.math_n(nt, "POWER", ndi, v1=1.95, clamp=True)
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Roughness"].default_value = 0.86
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, turb, 0.30, 0.80, 0.0, 1.0), (0.045, 0.22, 0.28, 1.0), (0.86, 0.94, 0.97, 1.0)), dif.inputs["Color"])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, turb, 0.38, 0.84, 0.0, 1.0), (0.08, 0.34, 0.44, 1.0), (0.86, 0.95, 0.98, 1.0)), em.inputs["Color"])
    nt.links.new(MV.map_range(nt, turb, 0.34, 0.84, 0.08, 0.42), em.inputs["Strength"])
    add = nt.nodes.new("ShaderNodeAddShader"); nt.links.new(dif.outputs["BSDF"], add.inputs[0]); nt.links.new(em.outputs["Emission"], add.inputs[1])
    holes = MV.map_range(nt, turb, 0.40, 0.74, 0.0, 1.0, "SMOOTHSTEP")
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", core, v_mask), holes),
                      MV.math_n(nt, "MULTIPLY", fade.outputs[0], v1=0.72), clamp=True)
    MV._mix_transparent(nt, alpha, add.outputs["Shader"], out)
    return mat


def _build_flooding_cascade(root: Any) -> bpy.types.Material:
    """V2.4 (1740/1840): Frothy dark-teal seawater pouring violently into flooded midship hull compartments."""
    mat, nt, out = MV.new_mat("Mat_VFX_FloodingCascade")
    vec = MV.obj_vec(nt, root, (0.55, 0.55, 0.16))
    flow = MV.domain_warp_noise(nt, vec, 1.05, 0.82, 3.2, detail=8.0, rough=0.70)
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    v_fade = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Y"], 0.0, 0.18, 0.0, 1.0, "SMOOTHSTEP"),
                       MV.map_range(nt, sep.outputs["Y"], 0.72, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Roughness"].default_value = 0.78
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, flow, 0.42, 0.78, 0.0, 1.0, "SMOOTHSTEP"),
                          (0.014, 0.125, 0.175, 1.0), (0.78, 0.91, 0.96, 1.0)), dif.inputs["Color"])
    gls = nt.nodes.new("ShaderNodeBsdfGlossy"); gls.inputs["Color"].default_value, gls.inputs["Roughness"].default_value = (0.52, 0.78, 0.86, 1.0), 0.16
    MV.add_bump(nt, flow, gls, 0.48, 0.06)
    ms = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(MV.map_range(nt, flow, 0.36, 0.76, 0.34, 0.08, "SMOOTHSTEP"), ms.inputs["Fac"])
    nt.links.new(dif.outputs["BSDF"], ms.inputs[1]); nt.links.new(gls.outputs["BSDF"], ms.inputs[2])
    alpha = MV.math_n(nt, "MULTIPLY", v_fade, MV.map_range(nt, flow, 0.30, 0.72, 0.0, 0.82, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, ms.outputs["Shader"], out)
    return mat


def _build_breach_subsea_foam(root: Any) -> bpy.types.Material:
    """V2.6 (1740/1840): Seamless feathered single-plume underwater cavitation froth (abs(dot(N,I))^2.35 * warped_noise + shadow bypass)."""
    mat, nt, out = MV.new_mat("Mat_VFX_BreachSubseaFoam")
    vec = MV.obj_vec(nt, root, (0.30, 0.30, 0.22))
    t_big = MV.domain_warp_noise(nt, vec, 0.76, 1.08, 2.1, detail=8.0, rough=0.70)
    t_fin = MV.domain_warp_noise(nt, vec, 2.30, 0.60, 6.2, detail=7.0, rough=0.72)
    turb = MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=t_big, b_sock=t_fin)
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    z_er = MV.math_n(nt, "ADD", sep.outputs["Z"], MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "SUBTRACT", turb, v1=0.5), v1=0.26))
    z_fade = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, z_er, 0.03, 0.30, 0.0, 1.0, "SMOOTHSTEP"),
                       MV.map_range(nt, z_er, 0.86, 1.00, 1.0, 0.32, "SMOOTHSTEP"), clamp=True)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndi = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    core = MV.math_n(nt, "POWER", ndi, v1=2.35, clamp=True)
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Roughness"].default_value = 0.90
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, turb, 0.30, 0.82, 0.0, 1.0), (0.03, 0.22, 0.32, 1.0), (0.80, 0.94, 0.98, 1.0)), dif.inputs["Color"])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, turb, 0.34, 0.84, 0.0, 1.0), (0.06, 0.34, 0.46, 1.0), (0.74, 0.93, 0.99, 1.0)), em.inputs["Color"])
    nt.links.new(MV.map_range(nt, turb, 0.34, 0.84, 0.08, 0.48, "SMOOTHSTEP"), em.inputs["Strength"])
    ms = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(MV.map_range(nt, turb, 0.36, 0.82, 0.24, 0.48, "SMOOTHSTEP"), ms.inputs["Fac"])
    nt.links.new(dif.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", core, z_fade), MV.map_range(nt, turb, 0.38, 0.78, 0.0, 0.56, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, ms.outputs["Shader"], out)
    return mat


def _build_presnap_churn(root: Any) -> bpy.types.Material:
    """V2.5 (1700/1440): Multi-octave wispy turbulent foam streaks with strong abs(dot(N,I))^2.25 edge feathering fading smoothly into dark ocean."""
    mat, nt, out = MV.new_mat("Mat_VFX_PreSnapChurn")
    vec = MV.obj_vec(nt, root, (0.28, 0.28, 0.22))
    t1 = MV.domain_warp_noise(nt, vec, 0.78, 1.08, 2.2, detail=8.0, rough=0.70)
    t2 = MV.domain_warp_noise(nt, vec, 2.20, 0.62, 6.4, detail=7.0, rough=0.72)
    turb = MV.mix_n(nt, "FLOAT", 0.44, 0.5, 0.5, a_sock=t1, b_sock=t2)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndi = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    core = MV.math_n(nt, "POWER", ndi, v1=2.25, clamp=True)
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Roughness"].default_value = 0.92
    nt.links.new(MV.mix_n(nt, "RGBA", turb, (0.04, 0.24, 0.34, 1.0), (0.76, 0.93, 0.98, 1.0)), dif.inputs["Color"])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", turb, (0.06, 0.34, 0.46, 1.0), (0.70, 0.92, 0.98, 1.0)), em.inputs["Color"])
    nt.links.new(MV.map_range(nt, turb, 0.36, 0.86, 0.10, 0.54, "SMOOTHSTEP"), em.inputs["Strength"])
    ms = nt.nodes.new("ShaderNodeMixShader"); ms.inputs["Fac"].default_value = 0.44
    nt.links.new(dif.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    alpha = MV.math_n(nt, "MULTIPLY", core, MV.map_range(nt, turb, 0.40, 0.80, 0.0, 0.44, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, ms.outputs["Shader"], out)
    return mat


def _build_debris_wake(root: Any) -> bpy.types.Material:
    """V2.6 (1740/1840): Soft noise-feathered translucent cyan-white cavitation foam trails (alpha <= 0.26, ZERO flat tan/grey planks!)."""
    mat, nt, out = MV.new_mat("Mat_VFX_DebrisWake")
    vec = MV.obj_vec(nt, root, (1.1, 1.1, 0.30))
    t1 = MV.domain_warp_noise(nt, vec, 1.05, 0.80, 3.2, detail=7.0, rough=0.70)
    t2 = MV.domain_warp_noise(nt, vec, 2.60, 0.48, 7.4, detail=6.0, rough=0.72)
    turb = MV.mix_n(nt, "FLOAT", 0.44, 0.5, 0.5, a_sock=t1, b_sock=t2)
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    uv_er = MV.math_n(nt, "ADD", sep.outputs["Y"], MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "SUBTRACT", turb, v1=0.5), v1=0.28))
    v_fade = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, uv_er, 0.04, 0.24, 0.0, 1.0, "SMOOTHSTEP"),
                       MV.map_range(nt, uv_er, 0.30, 0.96, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndi = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    soft = MV.math_n(nt, "POWER", ndi, v1=2.40, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.52, 0.86, 0.96, 1.0), 0.42
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", soft, v_fade), MV.map_range(nt, turb, 0.44, 0.84, 0.0, 0.26, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_horizon_mist(root: Any) -> bpy.types.Material:
    """V2.5 (1840): Soft feathered low-horizon sea-mist veil softening the straight dark ocean-horizon bar behind upper deck spray."""
    mat, nt, out = MV.new_mat("Mat_VFX_HorizonMist")
    turb = MV.domain_warp_noise(nt, MV.obj_vec(nt, root, (0.22, 0.22, 0.32)), 0.85, 0.72, 2.4, detail=6.0, rough=0.64)
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    u_arch = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["X"], 0.0, 0.28, 0.0, 1.0, "SMOOTHSTEP"),
                       MV.map_range(nt, sep.outputs["X"], 0.72, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    v_arch = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Y"], 0.0, 0.32, 0.0, 1.0, "SMOOTHSTEP"),
                       MV.map_range(nt, sep.outputs["Y"], 0.45, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Color"].default_value, dif.inputs["Roughness"].default_value = (0.64, 0.76, 0.82, 1.0), 0.95
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.58, 0.70, 0.78, 1.0), 0.28
    ms = nt.nodes.new("ShaderNodeMixShader"); ms.inputs["Fac"].default_value = 0.45
    nt.links.new(dif.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", u_arch, v_arch), MV.map_range(nt, turb, 0.28, 0.82, 0.14, 0.42, "SMOOTHSTEP"), clamp=True)
    MV._mix_transparent(nt, alpha, ms.outputs["Shader"], out)
    return mat


def _build_breach_steam_volume(root: Any) -> bpy.types.Material:
    """V2.3 (1740/1840): True Cycles Principled Volume billowing sea-spray mist & boiler steam (radial falloff=0 inside bounds, ZERO cotton-ball eggs!)."""
    mat, nt, out = MV.new_mat("Mat_VFX_BreachSmoke")
    if hasattr(mat, "cycles") and hasattr(mat.cycles, "volume_step_rate"):
        mat.cycles.volume_step_rate = 2.6
    tc = nt.nodes.new("ShaderNodeTexCoord")
    gen = tc.outputs["Generated"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(gen, sep.inputs["Vector"])
    p_ctr = MV.vmath(nt, "SCALE", MV.vmath(nt, "SUBTRACT", gen, vec1=(0.5, 0.5, 0.5)), scale=2.0)
    r_len = MV.vmath(nt, "LENGTH", p_ctr)
    rad_mask = MV.map_range(nt, r_len, 0.16, 0.86, 1.0, 0.0, "SMOOTHSTEP")
    z_fade = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.02, 0.18, 0.0, 1.0, "SMOOTHSTEP"),
                       MV.map_range(nt, sep.outputs["Z"], 0.58, 0.94, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    t1 = MV.domain_warp_noise(nt, gen, 1.85, 0.42, 3.2, detail=4.5, rough=0.68)
    t2 = MV.domain_warp_noise(nt, gen, 4.20, 0.24, 7.8, detail=4.0, rough=0.70)
    turb = MV.mix_n(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=t1, b_sock=t2)
    carve = MV.map_range(nt, turb, 0.44, 0.80, 0.0, 1.0, "SMOOTHSTEP")
    dens = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", rad_mask, z_fade), MV.math_n(nt, "MULTIPLY", carve, v1=0.46), clamp=True)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    nt.links.new(
        MV.mix_n(nt, "RGBA", MV.map_range(nt, sep.outputs["Z"], 0.15, 0.78, 0.0, 1.0, "SMOOTHSTEP"),
                 (0.84, 0.91, 0.96, 1.0), (0.16, 0.19, 0.23, 1.0)),
        vol.inputs["Color"],
    )
    nt.links.new(dens, vol.inputs["Density"])
    vol.inputs["Anisotropy"].default_value = 0.54
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def key_sea_time() -> None:
    """Linear SeaTime keys (0 -> 32 s) + ShockFoam pulse on the ocean material."""
    mat = bpy.data.materials.get("Mat_Subsea_OceanSurface")
    if mat is None or mat.node_tree is None:
        return
    t_n, s_n = mat.node_tree.nodes.get("SeaTime"), mat.node_tree.nodes.get("ShockFoam")
    for f in (1, C.TOTAL_FRAMES):
        t_n.outputs[0].default_value = (f - 1) / float(C.FPS)
        t_n.outputs[0].keyframe_insert("default_value", frame=f)
    det = int(C.EV["warhead_detonate"])
    snap = int(C.EV["keel_snap"])
    for f, v in ((1, 0.0), (det - 1, 0.0), (det + 14, 0.85), (det + 160, 0.60), (snap - 10, 0.35), (snap + 25, 1.0), (C.TOTAL_FRAMES, 0.85)):
        s_n.outputs[0].default_value = v
        s_n.outputs[0].keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(mat.node_tree, "LINEAR")


def build_sea_materials(local_roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    r_env = MV.pick_root(local_roots, "env", "ocean", "hero")
    return {
        "ocean_surface": _build_ocean_surface(r_env),
        "ocean_meniscus": _build_ocean_meniscus(r_env),
        "spray_drop": _build_spray_drop(r_env),
        "geyser_spray": _build_geyser_spray(r_env),
        "flooding_cascade": _build_flooding_cascade(r_env),
        "breach_subsea_foam": _build_breach_subsea_foam(r_env),
        "presnap_churn": _build_presnap_churn(r_env),
        "debris_wake": _build_debris_wake(r_env),
        "horizon_mist": _build_horizon_mist(r_env),
        "breach_smoke": _build_breach_steam_volume(r_env),
    }
