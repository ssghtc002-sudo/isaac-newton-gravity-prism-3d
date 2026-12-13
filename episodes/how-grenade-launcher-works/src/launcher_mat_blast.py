"""launcher_mat_blast.py — Feathered Multi-Shell AgX Fireball, Muzzle Smoke/Flash, Vent Plumes & Streamlines (<= 240 lines)."""
from __future__ import annotations

from typing import Any
import bpy  # type: ignore[import-not-found]

import launcher_mat_vfx as MV

RGBA = MV.RGBA


def _dot_feather(nt: Any, power: float) -> Any:
    """True viewing-angle feather `abs(dot(N, I))^power` fading cleanly to 0.0 at every outer silhouette edge."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    return MV.math_n(nt, "POWER", dot_ni, v1=power, clamp=True)


def build_airburst_fireball_core() -> bpy.types.Material:
    """Dense high-opacity (0.92-0.98 center, feathered rim) molten amber-gold detonation core (ZERO grass bleed)."""
    mat, nt, out = MV.new_mat("Mat_Launcher_Airburst_Core")
    turb = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (1.35, 1.35, 1.45)), 2.1, 0.44, 4.8, detail=6.5, rough=0.64, dist=1.15)
    # High interior opacity (0.92-0.98 at center), smoothly feathered to 0.0 at grazing edges with noise breakup
    core_f = MV.map_range(nt, _dot_feather(nt, 1.45), 0.04, 0.50, 0.0, 0.98, "SMOOTHSTEP")
    alpha = MV.math_n(nt, "MULTIPLY", core_f, MV.map_range(nt, turb, 0.10, 0.62, 0.78, 1.0, "SMOOTHSTEP"), clamp=True)
    c_lo = MV.mix_n(nt, "RGBA", MV.map_range(nt, turb, 0.24, 0.62, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.30, 0.005, 1.0), (1.0, 0.56, 0.018, 1.0))
    col = MV.mix_n(nt, "RGBA", MV.map_range(nt, turb, 0.58, 0.88, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.56, 0.018, 1.0), (1.0, 0.80, 0.10, 1.0), a_sock=c_lo)
    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    MV.set_bsdf(soot, ((("Base Color",), (0.016, 0.012, 0.010, 1.0)), (("Roughness",), 0.97), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.0)))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.map_range(nt, turb, 0.22, 0.86, 0.48, 1.0, "SMOOTHSTEP"), MV._val_node(nt, "Fireball_Core_Strength", 13.5)), em.inputs["Strength"])
    m_sf, tr, mx = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, turb, 0.24, 0.52, 0.22, 1.0, "SMOOTHSTEP"), m_sf.inputs["Fac"])
    nt.links.new(soot.outputs["BSDF"], m_sf.inputs[1]); nt.links.new(em.outputs["Emission"], m_sf.inputs[2])
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(m_sf.outputs["Shader"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def build_airburst_fireball() -> bpy.types.Material:
    """Multi-shell feathered AgX fireball: dense HE dark soot billows + molten amber-gold flame tongues."""
    mat, nt, out = MV.new_mat("Mat_Launcher_Airburst_Fireball")
    turb = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (1.15, 1.15, 1.35)), 1.9, 0.50, 4.6, detail=7.0, rough=0.68, dist=1.22)
    feather = _dot_feather(nt, 1.75)
    core_op = MV.map_range(nt, feather, 0.04, 0.54, 0.0, 0.96, "SMOOTHSTEP")
    edge_alpha = MV.math_n(nt, "MULTIPLY", core_op, MV.map_range(nt, turb, 0.14, 0.68, 0.42, 1.0, "SMOOTHSTEP"), clamp=True)
    # soot_cut ~ 0.46: dense charcoal/earth-brown HE soot breaking into bright molten amber-gold flame tongues
    fire_m = MV.map_range(nt, turb, 0.46, 0.68, 0.0, 1.0, "SMOOTHSTEP")
    hot_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, turb, 0.60, 0.86, 0.0, 1.0, "SMOOTHSTEP"), feather, clamp=True)
    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", turb, (0.013, 0.011, 0.009, 1.0), (0.036, 0.027, 0.020, 1.0)), soot.inputs["Base Color"])
    MV.set_bsdf(soot, ((("Roughness",), 0.97), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.0), (("Emission Strength",), 0.0)))
    c_mid = MV.mix_n(nt, "RGBA", MV.map_range(nt, turb, 0.46, 0.70, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.24, 0.004, 1.0), (1.0, 0.38, 0.009, 1.0))
    c_hi = MV.mix_n(nt, "RGBA", hot_m, (1.0, 0.38, 0.009, 1.0), (1.0, 0.72, 0.045, 1.0), a_sock=c_mid)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(c_hi, em.inputs["Color"])
    em_w = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, turb, 0.46, 0.86, 0.30, 1.0, "SMOOTHSTEP"), MV.map_range(nt, feather, 0.0, 1.0, 0.38, 1.0, "SMOOTHSTEP"), clamp=True)
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", fire_m, em_w, clamp=True), MV._val_node(nt, "Fireball_Strength", 12.2)), em.inputs["Strength"])
    m_sf, tr, m_tr = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fire_m, m_sf.inputs["Fac"])
    nt.links.new(soot.outputs["BSDF"], m_sf.inputs[1]); nt.links.new(em.outputs["Emission"], m_sf.inputs[2])
    nt.links.new(edge_alpha, m_tr.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_tr.inputs[1]); nt.links.new(m_sf.outputs["Shader"], m_tr.inputs[2])
    MV.shadow_bypass(nt, m_tr.outputs["Shader"], out)
    return mat


def build_airburst_smoke_plume() -> bpy.types.Material:
    """Dense dark-charcoal/earth-brown HE soot billows with warm fire scatter & feathered noise alpha."""
    mat, nt, out = MV.new_mat("Mat_Launcher_Airburst_Smoke")
    ov = MV.obj_vec(nt, None)
    turb = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (1.25, 1.25, 1.35)), 2.3, 0.44, 4.8, detail=6.5, rough=0.68, dist=0.96)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(ov, sep.inputs["Vector"])
    core_f = MV.map_range(nt, _dot_feather(nt, 1.65), 0.04, 0.52, 0.0, 0.96, "SMOOTHSTEP")
    edge_a = MV.math_n(nt, "MULTIPLY", core_f, MV.map_range(nt, turb, 0.16, 0.72, 0.36, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", turb, (0.015, 0.013, 0.012, 1.0), (0.048, 0.039, 0.031, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.0), (("Sheen Weight",), 0.0)))
    # Warm amber-orange fire scatter on fireball-facing lower billows
    base_glow = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], -0.85, 0.15, 1.0, 0.0, "SMOOTHSTEP"), MV.map_range(nt, turb, 0.34, 0.84, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.36, 0.010, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", base_glow, MV._val_node(nt, "Airburst_Base_Glow", 1.85)), bsdf.inputs["Emission Strength"])
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.math_n(nt, "MULTIPLY", edge_a, MV._val_node(nt, "Airburst_Smoke_Opacity", 0.94), clamp=True), m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    MV.shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def build_muzzle_crown_flash() -> bpy.types.Material:
    """Brief molten amber-gold propellant flash at M203 muzzle crown (`abs(dot(N,I))^2.0 * turb`, zero hard cone)."""
    mat, nt, out = MV.new_mat("Mat_Muzzle_Crown_Flash")
    ov = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(ov, sep.inputs["Vector"])
    turb = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (2.2, 4.5, 4.5)), 5.0, 0.25, 12.0, detail=6.0, rough=0.62, dist=1.05)
    ax_fade = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["X"], 0.0, 0.012, 0.5, 1.0, "SMOOTHSTEP"), MV.map_range(nt, sep.outputs["X"], 0.06, 0.16, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    sig = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", _dot_feather(nt, 2.0), ax_fade, clamp=True), MV.map_range(nt, turb, 0.22, 0.80, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    c_mid = MV.mix_n(nt, "RGBA", MV.map_range(nt, sep.outputs["X"], 0.0, 0.11, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.84, 0.26, 1.0), (1.0, 0.36, 0.008, 1.0))
    col = MV.mix_n(nt, "RGBA", MV.map_range(nt, turb, 0.45, 0.86, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.36, 0.008, 1.0), (1.0, 0.72, 0.05, 1.0), a_sock=c_mid)
    MV._add_em_bypass(nt, col, MV.math_n(nt, "MULTIPLY", sig, MV._val_node(nt, "Muzzle_Flash_Strength", 12.0)), out)
    return mat


def build_muzzle_blast_smoke() -> bpy.types.Material:
    """Soft multi-shell feathered billowing gunsmoke (`dot^2.4`, Specular=0, ZERO cellophane/glass bubble rim)."""
    mat, nt, out = MV.new_mat("Mat_Launcher_Muzzle_Blast_Smoke")
    wisp = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (1.5, 1.8, 1.8)), 4.2, 0.28, 10.5, detail=6.5, rough=0.64, dist=1.05)
    raw_a = MV.math_n(nt, "MULTIPLY", _dot_feather(nt, 2.4), MV.map_range(nt, wisp, 0.24, 0.82, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", wisp, (0.20, 0.19, 0.18, 1.0), (0.50, 0.47, 0.43, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.0), (("Sheen Weight",), 0.0)))
    # Warm muzzle-flash inner scatter strictly deep inside core (never on outer rim!)
    inner_glow = MV.math_n(nt, "MULTIPLY", _dot_feather(nt, 3.4), MV.map_range(nt, wisp, 0.56, 0.88, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.50, 0.04, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", inner_glow, MV._val_node(nt, "Muzzle_Heat_Strength", 2.2)), bsdf.inputs["Emission Strength"])
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.math_n(nt, "MULTIPLY", raw_a, MV._val_node(nt, "Muzzle_Smoke_Opacity", 0.56), clamp=True), m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    MV.shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def build_vent_jet_plume() -> bpy.types.Material:
    """Organic feathered supersonic propellant gas plumes from machined vent holes (hot amber-white -> wispy gold gas)."""
    mat, nt, out = MV.new_mat("Mat_Launcher_Vent_Jet_Plume")
    ov = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(ov, sep.inputs["Vector"])
    turb = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (6.0, 6.0, 2.4)), 9.5, 0.22, 22.0, detail=6.0, rough=0.62, dist=1.15)
    # Soft orifice ramp & long turbulent downstream fade (ZERO stiff white daisy spokes!)
    axial = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.0, 0.0014, 0.65, 1.0, "SMOOTHSTEP"), MV.map_range(nt, sep.outputs["Z"], 0.0045, 0.0195, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    feather = _dot_feather(nt, 1.95)
    sig = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", feather, axial, clamp=True), MV.map_range(nt, turb, 0.20, 0.82, 0.12, 1.0, "SMOOTHSTEP"), clamp=True)
    # Hot amber-white core at orifice -> rich molten amber-orange -> cooling smoky amber gas
    c_core = MV.mix_n(nt, "RGBA", MV.map_range(nt, sep.outputs["Z"], 0.0, 0.0055, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.86, 0.44, 1.0), (1.0, 0.46, 0.02, 1.0))
    col = MV.mix_n(nt, "RGBA", MV.map_range(nt, sep.outputs["Z"], 0.0065, 0.0180, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.46, 0.02, 1.0), (0.72, 0.44, 0.20, 1.0), a_sock=c_core)
    # Blend wispy diffuse smoke component with hot core emission so outer tail reads as organic gas
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    MV.set_bsdf(bsdf, ((("Base Color",), (0.58, 0.48, 0.36, 1.0)), (("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.0)))
    tr, m_smk = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.math_n(nt, "MULTIPLY", sig, v1=0.42, clamp=True), m_smk.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_smk.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m_smk.inputs[2])
    em, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(col, em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", sig, MV._val_node(nt, "Vent_Jet_Strength", 6.2)), em.inputs["Strength"])
    nt.links.new(m_smk.outputs["Shader"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    MV.shadow_bypass(nt, add_sh.outputs["Shader"], out)
    return mat


def build_vent_metering_gas() -> bpy.types.Material:
    """Turbulent wispy warm-amber-to-smoky-grey propellant gas filling expanding low-pressure chamber (ZERO flat mint)."""
    mat, nt, out = MV.new_mat("Mat_Launcher_Vent_Metering_Gas")
    ov = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(ov, sep.inputs["Vector"])
    turb = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (2.6, 3.8, 3.8)), 5.8, 0.28, 15.0, detail=6.5, rough=0.66, dist=1.35)
    feather = _dot_feather(nt, 2.15)
    wisp = MV.map_range(nt, turb, 0.26, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", feather, wisp, clamp=True), MV._val_node(nt, "Vent_Gas_Opacity", 0.36), clamp=True)
    # Warm sunlit wispy propellant smoke transitioning from hot amber near vents to cooler grey-gold downstream
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", turb, (0.28, 0.24, 0.20, 1.0), (0.64, 0.56, 0.46, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.0), (("Sheen Weight",), 0.0)))
    tr, m_mist = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m_mist.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_mist.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m_mist.inputs[2])
    heat_x = MV.map_range(nt, sep.outputs["X"], -0.015, 0.024, 1.0, 0.18, "SMOOTHSTEP")
    em_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, turb, 0.38, 0.86, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.44, 0.04, 1.0), (1.0, 0.78, 0.34, 1.0))
    em_str = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", feather, wisp, clamp=True), heat_x, clamp=True), MV._val_node(nt, "Vent_Gas_Strength", 1.15))
    em, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(em_col, em.inputs["Color"])
    nt.links.new(em_str, em.inputs["Strength"])
    nt.links.new(m_mist.outputs["Shader"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    MV.shadow_bypass(nt, add_sh.outputs["Shader"], out)
    return mat


def build_aero_streamline() -> bpy.types.Material:
    """Subtle faint aerodynamic grazing airflow streamlines around nose ogive (f=1398, shadow bypass)."""
    mat, nt, out = MV.new_mat("Mat_Grenade_Aero_Streamlines")
    ov = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(ov, sep.inputs["Vector"])
    wisp = MV.noise(nt, MV.obj_vec(nt, None, (22.0, 60.0, 60.0)), 6.0, detail=4.0, rough=0.55).outputs["Fac"]
    ax = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["X"], -0.002, 0.014, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, sep.outputs["X"], 0.030, 0.043, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    sig = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", ax, MV.map_range(nt, wisp, 0.25, 0.80, 0.35, 1.0, "SMOOTHSTEP"), clamp=True), MV._val_node(nt, "Aero_Stream_Strength", 0.32), clamp=True)
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    em.inputs["Color"].default_value = (0.78, 0.90, 1.0, 1.0)
    em.inputs["Strength"].default_value = 1.15
    nt.links.new(sig, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def build_sandbag_sand_spray() -> bpy.types.Material:
    """Feathered spraying ochre sand erupting from ruptured burlap bags at 22m detonation."""
    mat, nt, out = MV.new_mat("Mat_Sandbag_SandSpray")
    turb = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (2.2, 2.2, 2.2)), 5.0, 0.30, 14.0, detail=6.5, rough=0.68, dist=0.95)
    raw_a = MV.math_n(nt, "MULTIPLY", _dot_feather(nt, 2.1), MV.map_range(nt, turb, 0.28, 0.84, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", turb, (0.34, 0.26, 0.15, 1.0), (0.64, 0.52, 0.33, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.0), (("Sheen Weight",), 0.0)))
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.math_n(nt, "MULTIPLY", raw_a, MV._val_node(nt, "SandSpray_Opacity", 0.68), clamp=True), m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    MV.shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def build_target_and_debris_mats() -> dict[str, Any]:
    """Build distressed stenciled bullseye, crushed birch impact dent, varied birch splinters & mud clods."""
    # Distressed weathered stenciled range paint (chipped/scuffed paint revealing wood grain underneath)
    bull, nt_bu, bsdf_bu, _ = MV.new_mat("Mat_Range_Plywood_Bullseye", principled=True)
    bu_v = MV.obj_vec(nt_bu, None, (6.0, 6.0, 6.0))
    flake = MV.math_n(nt_bu, "MULTIPLY", MV.noise(nt_bu, bu_v, 4.2, detail=6.0, rough=0.70).outputs["Fac"], MV.noise(nt_bu, bu_v, 22.0, detail=5.0, rough=0.65).outputs["Fac"], clamp=True)
    nt_bu.links.new(MV.mix_n(nt_bu, "RGBA", MV.map_range(nt_bu, flake, 0.16, 0.42, 0.0, 1.0, "SMOOTHSTEP"), (0.38, 0.29, 0.17, 1.0), (0.048, 0.050, 0.054, 1.0)), bsdf_bu.inputs["Base Color"])
    MV.add_bump(nt_bu, flake, bsdf_bu, 0.22, 0.0008)
    MV.set_bsdf(bsdf_bu, ((("Roughness",), 0.86), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.08)))

    # Deep concave crushed birch-plywood impact crater: shadowed cavity AO + recessed X-depth darkening
    dent, nt_d, bsdf_d, _ = MV.new_mat("Mat_Plywood_BonkDent", principled=True)
    ov_d = MV.obj_vec(nt_d, None)
    sep_d = nt_d.nodes.new("ShaderNodeSeparateXYZ"); nt_d.links.new(ov_d, sep_d.inputs["Vector"])
    dn = MV.noise(nt_d, MV.obj_vec(nt_d, None, (28.0, 28.0, 28.0)), 9.5, detail=7.0, rough=0.74).outputs["Fac"]
    ao_d = nt_d.nodes.new("ShaderNodeAmbientOcclusion")
    ao_d.samples, ao_d.only_local, ao_d.inputs["Distance"].default_value = 8, True, 0.038
    # Recessed floor (X >= -0.004) darkens into deep shadowed bruised umber; torn rim (X ~ -0.015) stays lighter raw birch
    x_cav = MV.map_range(nt_d, sep_d.outputs["X"], -0.0155, 0.0015, 1.0, 0.0, "SMOOTHSTEP")
    cav_f = MV.math_n(nt_d, "MULTIPLY", x_cav, MV.map_range(nt_d, ao_d.outputs["AO"], 0.14, 0.88, 0.18, 1.0, "SMOOTHSTEP"), clamp=True)
    wood_raw = MV.mix_n(nt_d, "RGBA", dn, (0.20, 0.13, 0.062, 1.0), (0.42, 0.30, 0.155, 1.0))
    dc = MV.mix_n(nt_d, "RGBA", cav_f, (0.042, 0.025, 0.011, 1.0), (0.36, 0.25, 0.13, 1.0), b_sock=wood_raw)
    nt_d.links.new(dc, bsdf_d.inputs["Base Color"])
    MV.add_bump(nt_d, dn, bsdf_d, 0.78, 0.0028)
    MV.set_bsdf(bsdf_d, ((("Roughness",), 0.90), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.08)))

    mud, nt_m, bsdf_m, _ = MV.new_mat("Mat_Blast_MudClod", principled=True)
    mn = MV.noise(nt_m, MV.obj_vec(nt_m, None, (9.0, 9.0, 9.0)), 14.0, detail=7.0, rough=0.72).outputs["Fac"]
    nt_m.links.new(MV.mix_n(nt_m, "RGBA", mn, (0.042, 0.032, 0.022, 1.0), (0.078, 0.058, 0.038, 1.0)), bsdf_m.inputs["Base Color"])
    nt_m.links.new(MV.map_range(nt_m, mn, 0.15, 0.85, 0.88, 0.96), bsdf_m.inputs["Roughness"])
    MV.add_bump(nt_m, mn, bsdf_m, 0.65, 0.004)
    MV.set_bsdf(bsdf_m, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.10)))

    spl, nt_s, bsdf_s, _ = MV.new_mat("Mat_Plywood_BirchSplinter", principled=True)
    sp_n = MV.noise(nt_s, MV.obj_vec(nt_s, None, (22.0, 22.0, 6.0)), 16.0, detail=6.0, rough=0.66).outputs["Fac"]
    nt_s.links.new(MV.mix_n(nt_s, "RGBA", sp_n, (0.20, 0.13, 0.065, 1.0), (0.56, 0.42, 0.22, 1.0)), bsdf_s.inputs["Base Color"])
    MV.add_bump(nt_s, sp_n, bsdf_s, 0.50, 0.0014)
    MV.set_bsdf(bsdf_s, ((("Roughness",), 0.84), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.10)))

    # Scuffed & wood-dusted gold ogive nose strictly for Beat 3C bouncing dud (leaves locked gold_ogive_nose untouched!)
    dgold, nt_g, bsdf_g, _ = MV.new_mat("Mat_M406_Dud_ScuffedGold", principled=True)
    gn = MV.noise(nt_g, MV.obj_vec(nt_g, None, (18.0, 18.0, 18.0)), 14.0, detail=6.5, rough=0.68).outputs["Fac"]
    scuff = MV.map_range(nt_g, gn, 0.44, 0.78, 0.0, 0.58, "SMOOTHSTEP")
    nt_g.links.new(MV.mix_n(nt_g, "RGBA", scuff, (0.90, 0.66, 0.20, 1.0), (0.56, 0.44, 0.26, 1.0)), bsdf_g.inputs["Base Color"])
    nt_g.links.new(MV.mix_n(nt_g, "FLOAT", scuff, 0.24, 0.82), bsdf_g.inputs["Roughness"])
    nt_g.links.new(MV.mix_n(nt_g, "FLOAT", scuff, 0.94, 0.18), bsdf_g.inputs["Metallic"])
    MV.add_bump(nt_g, gn, bsdf_g, 0.28, 0.00055)
    MV.set_bsdf(bsdf_g, ((("Anisotropic",), 0.36), (("Specular IOR Level", "Specular"), 0.46)))
    return {"plywood_bullseye": bull, "plywood_dent": dent, "plywood_splinter": spl, "mud_clod": mud, "dud_scuffed_gold_ogive": dgold}


def build_comp_b_fill() -> Any:
    """Granular Comp-B explosive interior fill for cutaway M406 warhead."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_M406_CompB_Explosive", principled=True)
    vec = MV.obj_vec(nt, None, (8.0, 8.0, 8.0))
    g1 = MV.noise(nt, vec, 45.0, detail=7.0, rough=0.70).outputs["Fac"]
    vn = nt.nodes.new("ShaderNodeTexVoronoi")
    vn.feature, vn.inputs["Scale"].default_value = "F1", 220.0
    nt.links.new(vec, vn.inputs["Vector"])
    g2 = vn.outputs["Distance"]
    col = MV.mix_n(nt, "RGBA", g1, (0.065, 0.038, 0.010, 1.0), (0.145, 0.088, 0.024, 1.0))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.022
    col_ao = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (0.028, 0.016, 0.004, 1.0), (0.10, 0.06, 0.016, 1.0), b_sock=col)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, g2, 0.12, 0.85, 0.82, 0.96), bsdf.inputs["Roughness"])
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.55, 0.5, 0.5, a_sock=g1, b_sock=g2), bsdf, 0.72, 0.0012)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Subsurface Weight",), 0.0), (("Specular IOR Level", "Specular"), 0.12)))
    v = nt.nodes.new("ShaderNodeValue")
    v.name, v.outputs[0].default_value = "Pulse_Emit", 0.0
    MV.set_bsdf(bsdf, ((("Emission Color", "Emission"), MV.AMBER_GOLD),))
    nt.links.new(v.outputs[0], bsdf.inputs["Emission Strength"])
    return mat


