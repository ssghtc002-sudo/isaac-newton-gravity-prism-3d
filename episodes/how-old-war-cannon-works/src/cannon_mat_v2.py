"""cannon_mat_v2.py — V2.1 Bronze-Amber X-Ray, Layered AgX Muzzle Blast, Bore Jets & Redcoat/Splinter PBR (<= 310 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import cannon_mat_vfx as MV
import cc0_assets as cc0


def _build_bronze_xray() -> bpy.types.Material:
    """High-contrast smoked bronze Fresnel glass shell (`pow(1-|N.V|, 3.3)`) with crisp metallic rims & crystal-clear interior."""
    mat, nt, out = MV.new_mat("Mat_Cannon_Bronze_XRay")
    o_vec = MV.obj_vec(nt, None, (1.0, 1.0, 1.0))

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndv = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    rim = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=ndv, clamp=True), v1=3.3, clamp=True)

    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "X", "SIN"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 10.0, 0.12
    nt.links.new(o_vec, wv.inputs["Vector"])
    band = MV.map_range(nt, wv.outputs["Fac"], 0.86, 0.98, 0.0, 0.06, "SMOOTHSTEP")

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", rim, (0.16, 0.085, 0.028, 1.0), (0.74, 0.42, 0.11, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.90),
        (("Roughness",), 0.20),
        (("Specular IOR Level", "Specular"), 0.46),
        (("Specular Tint",), (0.80, 0.48, 0.14, 1.0)),
        (("Coat Weight", "Clearcoat"), 0.16),
    ))
    bsdf.inputs["Emission Color"].default_value = (0.88, 0.46, 0.10, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "ADD", rim, band, clamp=True), v1=0.82), bsdf.inputs["Emission Strength"])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.86, 0.78, 0.68, 1.0)
    mx = nt.nodes.new("ShaderNodeMixShader")
    fac = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", rim, v1=0.86, clamp=True), MV.math_n(nt, "ADD", band, v1=0.06, clamp=True), clamp=True)
    nt.links.new(fac, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_bore_jet() -> bpy.types.Material:
    """Layered molten amber-gold fire + dark black-powder smoke turbulence inside X-ray bore (ZERO flat white cone)."""
    mat, nt, out = MV.new_mat("Mat_Bore_FlameJet")
    o_vec = MV.obj_vec(nt, None, (0.9, 6.0, 6.0))
    turb = MV.domain_warped_noise(nt, o_vec, 4.8, 0.16, 15.0, detail=7.5, rough=0.66, dist=1.30)
    fire_m = MV.map_range(nt, turb, 0.38, 0.68, 0.0, 1.0, "SMOOTHSTEP")
    hot_m = MV.map_range(nt, turb, 0.56, 0.88, 0.0, 1.0, "SMOOTHSTEP")
    feather = MV._dot_ni(nt, 1.65)
    soot, em = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeEmission")
    MV.set_bsdf(soot, ((("Base Color",), (0.014, 0.013, 0.013, 1.0)), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.02)))
    em_c = MV.mix_n(nt, "RGBA", hot_m, (1.0, 0.28, 0.005, 1.0), (1.0, 0.62, 0.025, 1.0))
    nt.links.new(em_c, em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", fire_m, feather, clamp=True), v1=7.4), em.inputs["Strength"])
    m_sf, tr, m_tr = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fire_m, m_sf.inputs["Fac"])
    nt.links.new(soot.outputs["BSDF"], m_sf.inputs[1])
    nt.links.new(em.outputs["Emission"], m_sf.inputs[2])
    op = MV.map_range(nt, MV.math_n(nt, "MULTIPLY", feather, MV.map_range(nt, turb, 0.20, 0.72, 0.25, 1.0, "SMOOTHSTEP"), clamp=True), 0.05, 0.65, 0.0, 0.88, "SMOOTHSTEP")
    nt.links.new(op, m_tr.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_tr.inputs[1])
    nt.links.new(m_sf.outputs["Shader"], m_tr.inputs[2])
    MV.shadow_bypass(nt, m_tr.outputs["Shader"], out)
    return mat


def _build_bore_shock_ring() -> bpy.types.Material:
    """Thin hollow molten-amber pressure shock rings (`Strength=3.8`, rich orange-gold, ZERO pale-cream wire hoops)."""
    mat, nt, out = MV.new_mat("Mat_Bore_ShockRing")
    turb = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (7.0, 7.0, 7.0)), 6.0, 0.08, 16.0, detail=5.0, rough=0.58)
    sig = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, MV._dot_ni(nt, 1.35), 0.14, 0.95, 0.30, 1.0, "SMOOTHSTEP"),
                    MV.map_range(nt, turb, 0.15, 0.85, 0.55, 1.0, "SMOOTHSTEP"), clamp=True)
    col = MV.mix_n(nt, "RGBA", MV.map_range(nt, sig, 0.28, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.24, 0.004, 1.0), (1.0, 0.48, 0.014, 1.0))
    MV._add_em_bypass(nt, col, MV.math_n(nt, "MULTIPLY", sig, v1=3.8), out)
    return mat


def _build_muzzle_core() -> bpy.types.Material:
    """Shell 1 — Feathered AgX Molten Amber-Gold Fireball Core (em 8.5..12.8, soot_cut 0.44, ZERO grainy speckle/cream)."""
    mat, nt, out = MV.new_mat("Mat_Muzzle_GoldCore")
    o_vec = MV.obj_vec(nt, None, (0.85, 2.1, 2.1))
    turb = MV.domain_warped_noise(nt, o_vec, 2.6, 0.24, 5.2, detail=5.0, rough=0.60, dist=0.72)
    feather = MV._dot_ni(nt, 2.10)
    fire_m = MV.map_range(nt, turb, 0.43, 0.74, 0.0, 1.0, "SMOOTHSTEP")
    hot_m = MV.map_range(nt, turb, 0.56, 0.88, 0.0, 1.0, "SMOOTHSTEP")
    soot, em = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeEmission")
    MV.set_bsdf(soot, ((("Base Color",), (0.028, 0.030, 0.035, 1.0)), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.01)))
    col = MV.mix_n(nt, "RGBA", hot_m, (1.0, 0.36, 0.008, 1.0), (1.0, 0.68, 0.035, 1.0))
    nt.links.new(col, em.inputs["Color"])
    nt.links.new(MV.map_range(nt, MV.math_n(nt, "MULTIPLY", fire_m, feather, clamp=True), 0.08, 0.92, 8.5, 12.8, "SMOOTHSTEP"), em.inputs["Strength"])
    m_sf, tr, mx = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, fire_m, 0.0, 1.0, 0.18, 0.96, "SMOOTHSTEP"), m_sf.inputs["Fac"])
    nt.links.new(soot.outputs["BSDF"], m_sf.inputs[1])
    nt.links.new(em.outputs["Emission"], m_sf.inputs[2])
    sig = MV.math_n(nt, "MULTIPLY", feather, MV.map_range(nt, turb, 0.24, 0.76, 0.28, 1.0, "SMOOTHSTEP"), clamp=True)
    nt.links.new(MV.map_range(nt, sig, 0.06, 0.72, 0.0, 0.90, "SMOOTHSTEP"), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(m_sf.outputs["Shader"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_muzzle_flame() -> bpy.types.Material:
    """Shell 2 — Turbulent Fiery Amber-Orange Flame Envelope (em 6.0..8.8) interleaved with dark charcoal soot eddies."""
    mat, nt, out = MV.new_mat("Mat_Muzzle_FlameTongues")
    o_vec = MV.obj_vec(nt, None, (0.85, 2.0, 2.0))
    turb = MV.domain_warped_noise(nt, o_vec, 2.5, 0.26, 5.0, detail=5.0, rough=0.60, dist=0.70)
    feather = MV._dot_ni(nt, 2.15)
    fire_m = MV.map_range(nt, turb, 0.44, 0.76, 0.0, 1.0, "SMOOTHSTEP")
    hot_m = MV.map_range(nt, turb, 0.58, 0.90, 0.0, 1.0, "SMOOTHSTEP")
    gas, em = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeEmission")
    MV.set_bsdf(gas, ((("Base Color",), (0.034, 0.036, 0.042, 1.0)), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.01)))
    em_c = MV.mix_n(nt, "RGBA", hot_m, (1.0, 0.26, 0.005, 1.0), (1.0, 0.56, 0.020, 1.0))
    nt.links.new(em_c, em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", fire_m, feather, clamp=True), v1=8.6), em.inputs["Strength"])
    m_sf, tr, m_tr = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, fire_m, 0.0, 1.0, 0.14, 0.88, "SMOOTHSTEP"), m_sf.inputs["Fac"])
    nt.links.new(gas.outputs["BSDF"], m_sf.inputs[1])
    nt.links.new(em.outputs["Emission"], m_sf.inputs[2])
    op = MV.map_range(nt, MV.math_n(nt, "MULTIPLY", feather, MV.map_range(nt, turb, 0.22, 0.80, 0.22, 1.0, "SMOOTHSTEP"), clamp=True),
                      0.06, 0.78, 0.0, 0.74, "SMOOTHSTEP")
    nt.links.new(op, m_tr.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_tr.inputs[1])
    nt.links.new(m_sf.outputs["Shader"], m_tr.inputs[2])
    MV.shadow_bypass(nt, m_tr.outputs["Shader"], out)
    return mat


def _build_volcanic_soot() -> bpy.types.Material:
    """Shell 3 — Rolling Organic Dark-Grey Black-Powder Smoke Puffs (`Rough 0.96`, feathered wisps + subtle fire bounce)."""
    mat, nt, out = MV.new_mat("Mat_Muzzle_VolcanicSoot")
    wisp = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (1.2, 1.8, 1.8)), 2.8, 0.26, 5.4, detail=5.5, rough=0.62, dist=0.66)
    soft = MV._dot_ni(nt, 2.10)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", wisp, (0.024, 0.026, 0.032, 1.0), (0.115, 0.112, 0.108, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.01)))
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.34, 0.008, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.map_range(nt, wisp, 0.76, 0.96, 0.0, 1.0, "SMOOTHSTEP"), v1=0.18), bsdf.inputs["Emission Strength"])
    cloud_d = MV.map_range(nt, wisp, 0.26, 0.80, 0.06, 1.0, "SMOOTHSTEP")
    alpha = MV.map_range(nt, MV.math_n(nt, "MULTIPLY", soft, cloud_d, clamp=True), 0.06, 0.72, 0.0, 0.78, "SMOOTHSTEP")
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_muzzle_ember() -> bpy.types.Material:
    """AgX-calibrated hot glowing ember streaks (`(1.0,0.34,0.010)->(1.0,0.68,0.04)`, em 5.5..11.5, zero yellow pancakes)."""
    mat, nt, out = MV.new_mat("Mat_Muzzle_Ember")
    turb = MV.noise(nt, MV.obj_vec(nt, None, (6.0, 6.0, 6.0)), 10.0, detail=4.0, rough=0.55).outputs["Fac"]
    sig = MV.map_range(nt, turb, 0.14, 0.86, 0.0, 1.0, "SMOOTHSTEP")
    col = MV.mix_n(nt, "RGBA", sig, (1.0, 0.34, 0.010, 1.0), (1.0, 0.68, 0.04, 1.0))
    MV._add_em_bypass(nt, col, MV.map_range(nt, sig, 0.0, 1.0, 5.5, 11.5, "SMOOTHSTEP"), out)
    return mat


def _build_impact_dust() -> bpy.types.Material:
    """Feathered multi-shell charcoal-grey & muted oak-dust wispy plumes (`abs(dot(N,I))^2.15`, zero flat beige blotch)."""
    mat, nt, out = MV.new_mat("Mat_Impact_DustPuff")
    wisp = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (1.2, 2.8, 2.8)), 3.8, 0.24, 7.2, detail=6.5, rough=0.64, dist=0.82)
    soft = MV._dot_ni(nt, 2.15)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", wisp, (0.075, 0.080, 0.092, 1.0), (0.27, 0.23, 0.185, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.01)))
    wisp_cut = MV.map_range(nt, wisp, 0.34, 0.82, 0.0, 1.0, "SMOOTHSTEP")
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", soft, wisp_cut, clamp=True), v1=0.44, clamp=True)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_impact_ball_wake() -> bpy.types.Material:
    """Warm muted oak sawdust + feathered charcoal-slate smoke wisps trailing cannonball (kills white-silver smear)."""
    mat, nt, out = MV.new_mat("Mat_Impact_BallWake")
    o_vec = MV.obj_vec(nt, None, (0.85, 5.8, 5.8))
    wisp = MV.domain_warped_noise(nt, o_vec, 4.2, 0.26, 8.6, detail=6.5, rough=0.68, dist=0.88)
    dust_g = MV.noise(nt, MV.obj_vec(nt, None, (3.0, 14.0, 14.0)), 14.0, detail=6.0, rough=0.72).outputs["Fac"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(MV.obj_vec(nt, None, (1.0, 1.0, 1.0)), sep.inputs["Vector"])
    tail_fade = MV.map_range(nt, sep.outputs["X"], -0.52, -0.06, 0.0, 1.0, "SMOOTHSTEP")
    soft = MV._dot_ni(nt, 2.35)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    c_mix = MV.mix_n(nt, "RGBA", MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=wisp, b_sock=dust_g),
                     (0.042, 0.046, 0.054, 1.0), (0.25, 0.165, 0.088, 1.0))
    nt.links.new(c_mix, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.01)))
    wisp_cut = MV.map_range(nt, wisp, 0.36, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    sig = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", soft, tail_fade, clamp=True), wisp_cut, clamp=True)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.math_n(nt, "MULTIPLY", sig, v1=0.30, clamp=True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_impact_ember() -> bpy.types.Material:
    """Subtle burnt-amber hot ember micro-streaks for breach impact (ZERO bright yellow confetti)."""
    mat, nt, out = MV.new_mat("Mat_Impact_Ember")
    turb = MV.noise(nt, MV.obj_vec(nt, None, (6.0, 6.0, 6.0)), 8.0, detail=3.0, rough=0.50).outputs["Fac"]
    sig = MV.math_n(nt, "MULTIPLY", MV._dot_ni(nt, 1.45), MV.map_range(nt, turb, 0.20, 0.85, 0.45, 1.0, "SMOOTHSTEP"), clamp=True)
    col = MV.mix_n(nt, "RGBA", sig, (0.85, 0.16, 0.004, 1.0), (1.0, 0.42, 0.010, 1.0))
    MV._add_em_bypass(nt, col, MV.math_n(nt, "MULTIPLY", sig, v1=3.6), out)
    return mat


def _build_residual_smoke() -> bpy.types.Material:
    """Visible curling sunlit grey-white gunsmoke ribbons rising from hot muzzle mouth & touch-hole vent."""
    mat, nt, out = MV.new_mat("Mat_Residual_Gunsmoke")
    wisp = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (2.2, 2.2, 1.1)), 3.8, 0.20, 9.8, detail=6.5, rough=0.62, dist=0.95)
    soft = MV._dot_ni(nt, 1.75)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", wisp, (0.36, 0.35, 0.34, 1.0), (0.76, 0.74, 0.71, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.94), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.03)))
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", soft, MV.map_range(nt, wisp, 0.22, 0.76, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), v1=0.56, clamp=True)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_redcoat_brass() -> bpy.types.Material:
    """Antique brushed 18th-century military brass for buttons, hat braid & buckle (never blinding chrome)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Redcoat_Brass", principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, None, (16.0, 16.0, 16.0)), 42.0, detail=6.5, rough=0.58).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", grain, (0.48, 0.31, 0.07, 1.0), (0.72, 0.50, 0.14, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, grain, 0.2, 0.8, 0.28, 0.42), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.92), (("Anisotropic",), 0.45), (("Specular IOR Level", "Specular"), 0.42)))
    MV.add_bump(nt, grain, bsdf, 0.09, 0.00025)
    return mat


def _build_tricorne_felt() -> bpy.types.Material:
    """Matte charcoal-black 18th-century British wool-felt tricorne (`Rough 0.88`, deep black silhouette)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Tricorne_Felt", principled=True)
    felt = MV.noise(nt, MV.obj_vec(nt, None, (34.0, 34.0, 34.0)), 54.0, detail=8.0, rough=0.74).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", felt, (0.008, 0.008, 0.010, 1.0), (0.020, 0.019, 0.022, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.88), (("Specular IOR Level", "Specular"), 0.08), (("Sheen Weight",), 0.22), (("Sheen Tint",), (0.04, 0.04, 0.05, 1.0))))
    MV.add_bump(nt, felt, bsdf, 0.30, 0.0006)
    return mat


def _build_plume_feather() -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_Plume_Feather", principled=True)
    barb = MV.noise(nt, MV.obj_vec(nt, None, (6.0, 36.0, 36.0)), 22.0, detail=6.0, rough=0.60).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", barb, (0.80, 0.76, 0.68, 1.0), (0.96, 0.94, 0.89, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.78), (("Sheen Weight",), 0.45), (("Subsurface Weight",), 0.20)))
    MV.add_bump(nt, barb, bsdf, 0.18, 0.0005)
    return mat


def _build_target_wood(name: str = "Mat_Target_Splinter_Wood", tint: tuple[float, float, float, float] = (0.72, 0.50, 0.26, 1.0)) -> bpy.types.Material:
    """Real 2K PBR fractured oak splinter heartwood (`brown_planks_03`/`oak_wood_planks`) for jagged wood debris."""
    for aid in ("brown_planks_03", "oak_wood_planks", "wood_table_001"):
        try:
            pbr = cc0.fetch_polyhaven_pbr(aid, res="2k")
            return cc0.build_pbr_material(name, pbr, scale=2.4, box_projection=True, normal_strength=0.95, roughness_mult=1.08, tint_rgba=tint)
        except Exception:  # noqa: BLE001
            continue
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, None, (1.4, 14.0, 14.0)), 11.0, detail=8.0, rough=0.68).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", grain, (tint[0] * 0.48, tint[1] * 0.42, tint[2] * 0.36, 1.0), tint), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, grain, 0.2, 0.85, 0.60, 0.86), bsdf.inputs["Roughness"])
    MV.add_bump(nt, grain, bsdf, 0.36, 0.0014)
    return mat


def build_v2_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all V2.7 X-ray, bore jet, 3-shell AgX muzzle blast, embers, dust, wake, smoke & Redcoat 2K PBR shaders."""
    import hero_target_mats as TMAT

    _ = local_roots
    return {
        "bronze_xray": _build_bronze_xray(), "bore_jet": _build_bore_jet(), "bore_shock_ring": _build_bore_shock_ring(),
        "muzzle_core": _build_muzzle_core(), "muzzle_flame": _build_muzzle_flame(), "volcanic_soot": _build_volcanic_soot(),
        "muzzle_ember": _build_muzzle_ember(), "impact_dust": _build_impact_dust(),
        "impact_ball_wake": _build_impact_ball_wake(), "impact_ember": _build_impact_ember(),
        "residual_smoke": _build_residual_smoke(), "redcoat_brass": _build_redcoat_brass(),
        "tricorne_felt": _build_tricorne_felt(), "plume_feather": _build_plume_feather(),
        "target_wood": _build_target_wood(), "raw_split_wood": _build_target_wood("Mat_Raw_Split_Oak", (0.50, 0.35, 0.21, 1.0)),
        **TMAT.build_target_wardrobe_and_rigging_mats(),
    }


