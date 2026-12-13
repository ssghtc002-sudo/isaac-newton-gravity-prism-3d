"""c4_mat_fireball.py — AgX Crushed-Blue Fireball & True Cycles Solid-Core Volumetric Slate Plume (Ep S2-22, <= 350 lines).

Strictly isolated to Beat 4A (`f=1363..1544`, hidden by `f=1545`) so locked Beat 4B `frame_1548.png`/`1650`
(`Mat_C4_Fireball_Soot_Wisps` & daytime concrete rubble) remains 100% untouched.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]
import c4_mat_blast_dust as BD
import c4_mat_vfx as MV

RGBA = MV.RGBA
VEC3 = MV.VEC3

# 4-stop crushed-blue AgX fire ramp (ZERO salmon-peach tint: crimson -> molten orange -> amber-gold -> hot yellow pinpoints)
FIRE_CRIMSON: RGBA = (0.85, 0.040, 0.001, 1.0)
FIRE_ORANGE: RGBA = (1.00, 0.280, 0.004, 1.0)
FIRE_AMBER: RGBA = (1.00, 0.620, 0.012, 1.0)
FIRE_YELLOW: RGBA = (1.00, 0.860, 0.070, 1.0)

# Deep matte volcanic charcoal soot albedo
SOOT_DEEP: RGBA = (0.015, 0.014, 0.014, 1.0)
SOOT_HIGH: RGBA = (0.052, 0.048, 0.046, 1.0)


def _fire_ramp(nt: Any, heat_sock: Any, lo: float = 0.44, mid1: float = 0.64, mid2: float = 0.84, hi: float = 0.98) -> Any:
    """4-stop crushed-blue AgX fire ramp: crimson -> molten orange -> incandescent amber-gold -> hot yellow pinpoints."""
    c1 = MV.mix_n(nt, "RGBA", MV.map_range(nt, heat_sock, lo, mid1, 0.0, 1.0, "SMOOTHSTEP"), FIRE_CRIMSON, FIRE_ORANGE)
    c2 = MV.mix_n(nt, "RGBA", MV.map_range(nt, heat_sock, mid1, mid2, 0.0, 1.0, "SMOOTHSTEP"), FIRE_ORANGE, FIRE_AMBER, a_sock=c1)
    return MV.mix_n(nt, "RGBA", MV.map_range(nt, heat_sock, mid2, hi, 0.0, 1.0, "SMOOTHSTEP"), FIRE_AMBER, FIRE_YELLOW, a_sock=c2)


def _ellipsoid_dist(nt: Any, p_vec: Any, center: VEC3, radii: VEC3) -> Any:
    """Normalized radial distance (`0.0` center -> `1.0` ellipsoid boundary) in local `[-1..+1]^3` cube space."""
    diff = MV.vmath(nt, "SUBTRACT", p_vec, vec1=center)
    inv_r = (1.0 / max(1e-4, radii[0]), 1.0 / max(1e-4, radii[1]), 1.0 / max(1e-4, radii[2]))
    return MV.vmath(nt, "LENGTH", MV.vmath(nt, "MULTIPLY", diff, vec1=inv_r))


def _box_wall_fade(nt: Any, sep: Any, x_lo: float, x_hi: float, y_lo: float, y_hi: float, z_bot: tuple[float, float], z_top: tuple[float, float]) -> Any:
    """Guarantee volume density fades strictly to `0.0` well inside all 6 domain cube faces (ZERO box edges)."""
    fx = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", sep.outputs["X"]), x_lo, x_hi, 1.0, 0.0, "SMOOTHSTEP")
    fy = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", sep.outputs["Y"]), y_lo, y_hi, 1.0, 0.0, "SMOOTHSTEP")
    fz_b = MV.map_range(nt, sep.outputs["Z"], z_bot[0], z_bot[1], 0.0, 1.0, "SMOOTHSTEP")
    fz_t = MV.map_range(nt, sep.outputs["Z"], z_top[0], z_top[1], 1.0, 0.0, "SMOOTHSTEP")
    return MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", fx, fy, clamp=True), MV.math_n(nt, "MULTIPLY", fz_b, fz_t, clamp=True), clamp=True)


def build_detonation_fireball_core() -> bpy.types.Material:
    """Opaque saturated inner ember core with crushed-blue 4-stop AgX ramp (LOCKED)."""
    mat, nt, out = MV.new_mat("Mat_C4_Fireball_Core")
    o_vec = MV.obj_vec(nt, None)
    g = nt.nodes.new("ShaderNodeNewGeometry")
    front_m = MV.math_n(nt, "SUBTRACT", 1.0, g.outputs["Backfacing"], clamp=True)
    dni = MV._dot_ni(nt)

    r_loc = MV.vmath(nt, "LENGTH", o_vec)
    t_mid = MV.domain_warped_noise(nt, o_vec, 2.2, 0.28, 5.6, detail=9.0, rough=0.65, dist=1.10)
    t_hi = MV.noise(nt, o_vec, 11.5, detail=9.5, rough=0.66, dist=0.55).outputs["Fac"]
    turb = MV.mix_n(nt, "FLOAT", 0.34, 0.5, 0.5, a_sock=t_mid, b_sock=t_hi)

    edge_zone = MV.map_range(nt, r_loc, 0.68, 0.94, 0.0, 1.0, "SMOOTHSTEP")
    tip_alpha = MV.map_range(nt, MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "POWER", dni, 1.6, clamp=True), MV.map_range(nt, turb, 0.24, 0.74, 0.0, 1.30, "SMOOTHSTEP"), clamp=True), 0.04, 0.36, 0.0, 0.99, "SMOOTHSTEP")
    alpha = MV.math_n(nt, "MULTIPLY", MV.mix_n(nt, "FLOAT", edge_zone, 0.99, 0.0, b_sock=tip_alpha), front_m, clamp=True)

    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    MV.set_bsdf(soot, ((("Base Color",), SOOT_DEEP), (("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.01), (("Sheen Weight",), 0.0)))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(_fire_ramp(nt, turb, lo=0.38, mid1=0.56, mid2=0.74, hi=0.90), em.inputs["Color"])
    e_prof = MV.map_range(nt, turb, 0.36, 0.92, 0.30, 1.00, "SMOOTHSTEP")
    nt.links.new(MV.math_n(nt, "MULTIPLY", e_prof, MV._val_node(nt, "Fireball_Core_Strength", 8.0)), em.inputs["Strength"])

    fire_m = MV.map_range(nt, turb, 0.34, 0.54, 0.0, 1.0, "SMOOTHSTEP")
    m_sf, tr, m_op = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fire_m, m_sf.inputs["Fac"]); nt.links.new(soot.outputs["BSDF"], m_sf.inputs[1]); nt.links.new(em.outputs["Emission"], m_sf.inputs[2])
    nt.links.new(alpha, m_op.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], m_op.inputs[1]); nt.links.new(m_sf.outputs["Shader"], m_op.inputs[2])
    MV.shadow_bypass(nt, m_op.outputs["Shader"], out)
    return mat


def build_detonation_fireball() -> bpy.types.Material:
    """Locked 3D turbulent AgX fireball heart carved by soot veins; fades cleanly beyond r_core>0.82 to reveal volumetric smoke."""
    mat, nt, out = MV.new_mat("Mat_C4_Detonation_Fireball")
    o_vec = MV.obj_vec(nt, None)
    g = nt.nodes.new("ShaderNodeNewGeometry")
    front_m = MV.math_n(nt, "SUBTRACT", 1.0, g.outputs["Backfacing"], clamp=True)
    dni = MV._dot_ni(nt)

    r_core = MV.vmath(nt, "DISTANCE", o_vec, vec1=(0.0, -0.42, -0.14))
    t_mid = MV.domain_warped_noise(nt, o_vec, 2.1, 0.32, 5.4, detail=9.5, rough=0.66, dist=1.22)
    t_fine = MV.noise(nt, o_vec, 12.8, detail=10.0, rough=0.68, dist=0.65).outputs["Fac"]
    turb = MV.mix_n(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=t_mid, b_sock=t_fine)
    soot_rib = MV.domain_warped_noise(nt, o_vec, 1.85, 0.40, 4.4, detail=9.5, rough=0.68, dist=1.36)

    r_turb = MV.math_n(nt, "ADD", r_core, MV.map_range(nt, t_mid, 0.18, 0.84, -0.32, 0.34, "SMOOTHSTEP"))
    temp = MV.map_range(nt, r_turb, 0.36, 1.08, 1.0, 0.0, "SMOOTHSTEP")
    t_mod = MV.map_range(nt, turb, 0.22, 0.84, 0.16, 1.24, "SMOOTHSTEP")
    vein_dip = MV.map_range(nt, soot_rib, 0.24, 0.58, 0.28, 1.08, "SMOOTHSTEP")
    heat = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", temp, t_mod, clamp=True), vein_dip, clamp=True)
    fire_m = MV.map_range(nt, heat, 0.44, 0.60, 0.0, 1.0, "SMOOTHSTEP")

    # Keep locked blazing fireball core 100% solid (r_core<=0.78), fade outer surface overhang cleanly to 0 across 0.80..1.04
    outer_r = MV.math_n(nt, "ADD", r_core, MV.map_range(nt, t_mid, 0.18, 0.82, -0.14, 0.14, "SMOOTHSTEP"))
    outer_fade = MV.map_range(nt, outer_r, 0.80, 1.04, 1.0, 0.0, "SMOOTHSTEP")
    edge_zone = MV.map_range(nt, r_core, 0.72, 0.96, 0.0, 1.0, "SMOOTHSTEP")
    edge_wisp = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "POWER", dni, 1.4, clamp=True), MV.map_range(nt, turb, 0.24, 0.74, 0.18, 1.32, "SMOOTHSTEP"), clamp=True)
    edge_alpha = MV.map_range(nt, edge_wisp, 0.04, 0.36, 0.0, 0.99, "SMOOTHSTEP")
    geo_alpha = MV.math_n(nt, "MULTIPLY", MV.mix_n(nt, "FLOAT", edge_zone, 0.99, 0.0, b_sock=edge_alpha), outer_fade, clamp=True)
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", geo_alpha, front_m, clamp=True), MV._val_node(nt, "Fireball_Opacity", 1.00), clamp=True)

    fb_str = MV._val_node(nt, "Fireball_Strength", 8.6)
    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    c_soot = MV.mix_n(nt, "RGBA", MV.map_range(nt, turb, 0.18, 0.84, 0.0, 1.0, "SMOOTHSTEP"), SOOT_DEEP, SOOT_HIGH)
    nt.links.new(c_soot, soot.inputs["Base Color"])
    MV.set_bsdf(soot, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.01), (("Sheen Weight",), 0.0)))
    MV.add_bump(nt, turb, soot, 0.90, 0.075)
    under_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, heat, 0.28, 0.44, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, t_fine, 0.34, 0.84, 0.20, 1.0, "SMOOTHSTEP"), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", under_m, FIRE_CRIMSON, FIRE_ORANGE), soot.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", under_m, MV.map_range(nt, fb_str, 0.0, 10.0, 0.0, 1.15)), soot.inputs["Emission Strength"])

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(_fire_ramp(nt, heat, lo=0.44, mid1=0.64, mid2=0.84, hi=0.98), em.inputs["Color"])
    e_prof = MV.map_range(nt, heat, 0.44, 0.96, 0.22, 1.00, "SMOOTHSTEP")
    nt.links.new(MV.math_n(nt, "MULTIPLY", e_prof, fb_str), em.inputs["Strength"])

    m_sf, tr, m_op = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fire_m, m_sf.inputs["Fac"]); nt.links.new(soot.outputs["BSDF"], m_sf.inputs[1]); nt.links.new(em.outputs["Emission"], m_sf.inputs[2])
    nt.links.new(alpha, m_op.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], m_op.inputs[1]); nt.links.new(m_sf.outputs["Shader"], m_op.inputs[2])
    MV.shadow_bypass(nt, m_op.outputs["Shader"], out)
    return mat


def build_detonation_outer_veil() -> bpy.types.Material:
    """Crisp high-freq domain-warped dark charcoal-slate volumetric cauliflower plume (`0.08-0.14` albedo, Detail=10.5, tight cutoff)."""
    mat, nt, out = MV.new_mat("Mat_C4_Fireball_Outer_Veil")
    if hasattr(mat, "cycles") and hasattr(mat.cycles, "volume_step_rate"):
        mat.cycles.volume_step_rate = 3.8

    p = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(p, sep.inputs["Vector"])
    box_fade = _box_wall_fade(nt, sep, 0.80, 0.96, 0.76, 0.96, (-0.92, -0.74), (0.82, 0.96))

    # Multi-scale high-frequency 3D domain-warped turbulence breaking lobes into crisp cauliflower folds
    p_lobe = BD._warp_vec(nt, p, 2.5, 0.13, detail=4.0, rough=0.64, dist=0.36)
    p_w1 = BD._warp_vec(nt, p, 3.8, 0.18, detail=4.5, rough=0.66, dist=0.44)
    p_w2 = BD._warp_vec(nt, p_w1, 8.6, 0.085, detail=5.5, rough=0.68, dist=0.52)
    n_crisp = MV.noise(nt, p_w2, 7.2, detail=6.0, rough=0.68, dist=0.44).outputs["Fac"]
    n_micro = MV.noise(nt, p_w2, 16.5, detail=5.5, rough=0.68, dist=0.36).outputs["Fac"]
    v_puff = BD._voronoi_puff(nt, p_w1, 5.2, smoothness=0.20)
    n_blend = MV.mix_n(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=n_crisp, b_sock=n_micro)
    cloud_raw = MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=n_blend, b_sock=v_puff)
    cloud_tex = MV.map_range(nt, cloud_raw, 0.24, 0.78, 0.0, 1.0, "SMOOTHSTEP")

    # 5 asymmetric churning mushroom lobes strictly inside |NDC X| <= 0.78 (union via radial_r = MINIMUM)
    d_a = _ellipsoid_dist(nt, p_lobe, (-0.04, 0.04,  0.12), (0.56, 0.58, 0.54))
    d_b = _ellipsoid_dist(nt, p_lobe, (-0.36, 0.02, -0.18), (0.46, 0.52, 0.48))
    d_c = _ellipsoid_dist(nt, p_lobe, ( 0.36, 0.02, -0.14), (0.44, 0.52, 0.48))
    d_d = _ellipsoid_dist(nt, p_lobe, ( 0.20, 0.06,  0.42), (0.42, 0.50, 0.42))
    d_e = _ellipsoid_dist(nt, p_lobe, (-0.22, 0.06,  0.34), (0.38, 0.48, 0.38))
    r_12 = MV.math_n(nt, "MINIMUM", d_a, d_b)
    r_34 = MV.math_n(nt, "MINIMUM", d_c, d_d)
    radial_r = MV.math_n(nt, "MINIMUM", MV.math_n(nt, "MINIMUM", r_12, r_34), d_e)

    # Solid inner core (ZERO sky holes) + tight high-contrast density ramp cutoff on outer 35% cauliflower folds (kills blurry fog halo)
    core_solid = MV.map_range(nt, radial_r, 0.56, 0.65, 1.0, 0.0, "SMOOTHSTEP")
    core_sculpt = MV.math_n(nt, "MULTIPLY", core_solid, MV.map_range(nt, cloud_tex, 0.12, 0.88, 0.74, 1.28, "SMOOTHSTEP"))
    r_edge = MV.math_n(nt, "ADD", radial_r, MV.map_range(nt, cloud_tex, 0.14, 0.86, 0.34, -0.26, "SMOOTHSTEP"))
    edge_falloff = MV.map_range(nt, r_edge, 0.70, 0.84, 1.0, 0.0, "SMOOTHSTEP")
    edge_carve = MV.math_n(nt, "MULTIPLY", edge_falloff, MV.map_range(nt, cloud_tex, 0.18, 0.80, 0.22, 1.38, "SMOOTHSTEP"), clamp=True)
    d_shape = MV.math_n(nt, "MAXIMUM", core_sculpt, edge_carve)

    # Front-only camera-facing carve strictly in front of fireball (Y_local < -0.12) so back & upper smoke stay 100% solid
    w_diff = MV.vmath(nt, "SUBTRACT", p_lobe, vec1=(0.0, -0.58, -0.36))
    w_dist = MV.vmath(nt, "LENGTH", MV.vmath(nt, "MULTIPLY", w_diff, vec1=(1.68, 1.95, 2.38)))
    front_only = MV.map_range(nt, sep.outputs["Y"], -0.24, -0.02, 1.0, 0.0, "SMOOTHSTEP")
    win_open = MV.mix_n(nt, "FLOAT", front_only, 1.0, 1.0, b_sock=MV.map_range(nt, w_dist, 0.56, 0.94, 0.0, 1.0, "SMOOTHSTEP"))

    d_norm = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", d_shape, win_open, clamp=True), box_fade, clamp=True)
    dens = BD._shadow_scaled_density(nt, MV.math_n(nt, "MULTIPLY", d_norm, MV._val_node(nt, "Outer_Veil_Density", 12.8)), 0.58)

    # Fiery amber under-glow strictly confined to lowest inner smoke folds directly kissing the fire (ZERO upper-plume beige bleed)
    belly_z = MV.map_range(nt, sep.outputs["Z"], -0.74, -0.16, 1.0, 0.0, "SMOOTHSTEP")
    core_d = MV.vmath(nt, "DISTANCE", p, vec1=(0.0, -0.18, -0.38))
    belly_r = MV.map_range(nt, core_d, 0.18, 0.58, 1.0, 0.0, "SMOOTHSTEP")
    belly_m = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", belly_z, belly_r, clamp=True), MV.map_range(nt, d_norm, 0.08, 0.65, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    em_s = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", belly_m, MV.map_range(nt, cloud_tex, 0.25, 0.84, 0.20, 1.0, "SMOOTHSTEP"), clamp=True), MV._val_node(nt, "Veil_Ember_Strength", 1.35))

    # True dark charcoal-slate scatter albedo: (0.078, 0.080, 0.086) shadowed folds -> (0.135, 0.138, 0.146) sunlit cauliflower ridges
    sun_lift = MV.map_range(nt, sep.outputs["Z"], -0.35, 0.65, 0.0, 1.0, "SMOOTHSTEP")
    outer_lit = MV.map_range(nt, radial_r, 0.45, 0.88, 0.0, 1.0, "SMOOTHSTEP")
    lit_w = MV.math_n(nt, "MULTIPLY", MV.mix_n(nt, "FLOAT", 0.48, 0.5, 0.5, a_sock=sun_lift, b_sock=outer_lit), MV.map_range(nt, cloud_tex, 0.22, 0.86, 0.18, 1.0, "SMOOTHSTEP"), clamp=True)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", lit_w, (0.078, 0.080, 0.086, 1.0), (0.135, 0.138, 0.146, 1.0)), vol.inputs["Color"])
    nt.links.new(dens, vol.inputs["Density"])
    vol.inputs["Anisotropy"].default_value = 0.16
    vol.inputs["Emission Color"].default_value = (1.00, 0.34, 0.012, 1.0)
    nt.links.new(em_s, vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


# Re-export Beat-4A dust, blast-base collar, shard contrast, pad scorch, sandbag scorch & spark builders
build_beat4a_ground_dust_vol = BD.build_beat4a_ground_dust_vol
build_beat4a_base_collar_vol = BD.build_beat4a_base_collar_vol
inject_beat4a_charred_shard_hook = BD.inject_beat4a_charred_shard_hook
inject_beat4a_sandbag_scorch = BD.inject_beat4a_sandbag_scorch
inject_beat4a_pad_scorch = BD.inject_beat4a_pad_scorch
inject_beat4a_crater_gate = BD.inject_beat4a_crater_gate
build_detonation_burst_sparks_mat = BD.build_detonation_burst_sparks_mat
build_beat4a_fg_wisp_mat = BD.build_beat4a_fg_wisp_mat
