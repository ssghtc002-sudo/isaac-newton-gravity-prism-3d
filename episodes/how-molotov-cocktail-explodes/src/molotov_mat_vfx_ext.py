"""molotov_mat_vfx_ext.py — V2.8 Dedicated Shaders for 0960/1215/1368 ONLY (Isolated from Locked Frames, <= 260 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import molotov_mat_vfx as MV

RGBA = MV.RGBA
SOOT_CARBON: RGBA = (0.015, 0.014, 0.016, 1.0)


def _fetch_linen_pbr() -> dict[str, Path]:
    for src, aid in (("polyhaven", "rough_linen"), ("ambientcg", "Fabric080")):
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def build_tumbling_burlap_mat() -> Any:
    """Coarse Object-space cross-hatch woven burlap + bold charcoal soot charring gradient (0960/1215 ONLY!)."""
    old = bpy.data.materials.get("Mat_Tumbling_Burlap_Rag")
    if old is not None and old.users == 0:
        bpy.data.materials.remove(old)
    maps = _fetch_linen_pbr()
    if maps:
        mat = cc0.build_pbr_material(
            "Mat_Tumbling_Burlap_Rag", maps, scale=1.5, box_projection=False, box_blend=0.25,
            normal_strength=1.8, roughness_mult=1.0, tint_rgba=(0.48, 0.39, 0.28, 1.0),
        )
    else:
        mat, _, bsdf0, _ = MV.new_mat("Mat_Tumbling_Burlap_Rag", principled=True)
        bsdf0.inputs["Base Color"].default_value = (0.34, 0.26, 0.17, 1.0)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    # Strict matte burlap Roughness 0.88..0.96, zero clearcoat, dry woven sheen
    r_inp = bsdf.inputs["Roughness"]
    if r_inp.is_linked:
        r_src = r_inp.links[0].from_socket
        nt.links.remove(r_inp.links[0])
        nt.links.new(MV.map_range(nt, r_src, 0.08, 0.92, 0.88, 0.96), r_inp)
    else:
        r_inp.default_value = 0.92
    MV.set_bsdf(bsdf, (
        (("Specular IOR Level", "Specular"), 0.08),
        (("Coat Weight",), 0.0),
        (("Sheen Weight",), 0.45),
        (("Sheen Roughness",), 0.78),
        (("Sheen Tint",), (0.34, 0.30, 0.24, 1.0)),
    ))

    # Bold Object-space coarse cross-hatch burlap weave (TexWave X+Y+Z @ scale=34 -> unmistakably woven at 4-5m!)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.name = "Wick_Coord"
    obj_p = tc.outputs["Object"]
    w_socks = []
    for axis in ("X", "Y", "Z"):
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type, w.bands_direction = "BANDS", axis
        w.inputs["Scale"].default_value = 34.0
        w.inputs["Distortion"].default_value = 1.65
        w.inputs["Detail"].default_value = 2.5
        nt.links.new(obj_p, w.inputs["Vector"])
        w_socks.append(w.outputs["Fac"])
    warp = MV.math_n(nt, "MAXIMUM", w_socks[0], w_socks[1], clamp=True)
    weft = w_socks[2]
    weave_cross = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", warp, v1=0.52), MV.math_n(nt, "MULTIPLY", weft, v1=0.48), clamp=True)
    weave_hi = MV.map_range(nt, weave_cross, 0.26, 0.82, 0.0, 1.0, "SMOOTHSTEP")

    bmp_w = nt.nodes.new("ShaderNodeBump")
    bmp_w.inputs["Strength"].default_value, bmp_w.inputs["Distance"].default_value = 0.95, 0.0025
    nt.links.new(weave_hi, bmp_w.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked:
        prev_n = bsdf.inputs["Normal"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Normal"].links[0])
        nt.links.new(prev_n, bmp_w.inputs["Normal"])
    nt.links.new(bmp_w.outputs["Normal"], bsdf.inputs["Normal"])

    # High-contrast weave yarn/crevice albedo + damp grime + bold dark charcoal charring near burning tip
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_p, sep.inputs["Vector"])
    n_char = MV.noise(nt, obj_p, 22.0, detail=7.0, rough=0.76).outputs["Fac"]
    n_grime = MV.noise(nt, obj_p, 14.0, detail=5.0, rough=0.68).outputs["Fac"]
    n_emb = MV.noise(nt, obj_p, 96.0, detail=7.0, rough=0.76).outputs["Fac"]
    b2c_ch = MV.val_node(nt, "B2C_Char_Boost", 0.0)
    z_jit = MV.math_n(nt, "ADD", sep.outputs["Z"], MV.map_range(nt, n_char, 0.0, 1.0, -0.032, 0.032))
    char_fac = MV.map_range(nt, z_jit, -0.018, 0.052, 0.0, 1.0, "SMOOTHSTEP")
    soot_patch = MV.math_n(
        nt, "MULTIPLY",
        MV.map_range(nt, z_jit, -0.068, 0.012, 0.0, 0.65, "SMOOTHSTEP"),
        MV.map_range(nt, n_grime, 0.48, 0.82, 0.0, 1.0, "SMOOTHSTEP"),
        clamp=True,
    )
    char_orig = MV.math_n(nt, "MAXIMUM", char_fac, soot_patch, clamp=True)
    # Beat-2C (f>1080 ONLY!): deeper charcoal burn gradient & oil-soaked darkening (Val ~0.05-0.12)
    char_b2c = MV.math_n(
        nt, "MAXIMUM",
        MV.map_range(nt, z_jit, -0.088, 0.008, 0.0, 1.0, "SMOOTHSTEP"),
        MV.map_range(nt, n_grime, 0.28, 0.72, 0.30, 0.88, "SMOOTHSTEP"),
        clamp=True,
    )
    char_total = MV.mix_n(nt, "FLOAT", b2c_ch, 0.0, 1.0, a_sock=char_orig, b_sock=char_b2c)

    col_inp = bsdf.inputs["Base Color"]
    src_col = col_inp.links[0].from_socket if col_inp.is_linked else None
    if col_inp.is_linked:
        nt.links.remove(col_inp.links[0])
    # Bold dark weave crevices (0.04) vs coarse damp brown-tan jute threads (darkened oil-soaked in B2C)
    weave_tint = MV.mix_n(nt, "RGBA", weave_hi, (0.14, 0.11, 0.08, 1.0), (1.0, 0.86, 0.68, 1.0))
    burlap_col = MV.mix_n(nt, "RGBA", 1.0, (0.36, 0.27, 0.17, 1.0), (0.6, 0.5, 0.4, 1.0), a_sock=src_col, b_sock=weave_tint, blend="MULTIPLY")
    burlap_use = MV.mix_n(nt, "RGBA", b2c_ch, (0.28, 0.21, 0.13, 1.0), (0.36, 0.30, 0.24, 1.0), a_sock=burlap_col, blend="MULTIPLY")
    char_col = MV.mix_n(nt, "RGBA", weave_hi, (0.015, 0.014, 0.014, 1.0), (0.038, 0.032, 0.028, 1.0))
    char_col_b2c = MV.mix_n(nt, "RGBA", weave_hi, (0.006, 0.005, 0.005, 1.0), (0.016, 0.013, 0.011, 1.0))
    char_use = MV.mix_n(nt, "RGBA", b2c_ch, (0.02, 0.02, 0.02, 1.0), (0.01, 0.01, 0.01, 1.0), a_sock=char_col, b_sock=char_col_b2c)
    nt.links.new(MV.mix_n(nt, "RGBA", char_total, (0.28, 0.21, 0.13, 1.0), (0.015, 0.014, 0.013, 1.0), a_sock=burlap_use, b_sock=char_use), col_inp)

    ember_band = MV.math_n(
        nt, "MULTIPLY",
        MV.map_range(nt, z_jit, 0.044, 0.098, 0.0, 1.0, "SMOOTHSTEP"),
        MV.map_range(nt, n_emb, 0.48, 0.84, 0.0, 1.0, "SMOOTHSTEP"),
        clamp=True,
    )
    MV.set_bsdf(bsdf, ((("Emission Color", "Emission"), (1.0, 0.24, 0.005, 1.0)),))
    nt.links.new(MV.math_n(nt, "MULTIPLY", ember_band, MV.val_node(nt, "Wick_Glow", 3.8)), bsdf.inputs["Emission Strength"])
    return mat


def build_tumbling_wick_flame_mat(root: Any) -> Any:
    """Turbulent feathered AgX molten fire (`B2C_Blend=0` preserves 0960 100% bit-identical; `=1` locks 1215 molten amber-crimson!)."""
    mat, nt, out = MV.new_mat("Mat_Tumbling_Wick_Flame")
    vec = MV.obj_vec(nt, root)
    phase, gain = MV.val_node(nt, "Flame_Phase", 0.0), MV.val_node(nt, "Flame_Gain", 1.0)
    b2c = MV.val_node(nt, "B2C_Blend", 0.0)
    turb = MV.warped_noise(nt, MV.vmath(nt, "SCALE", vec, scale=1.55), phase, s1=4.4, s2=14.2, warp_amp=0.92, rise_z=4.2)
    turb_sil = MV.warped_noise(nt, MV.vmath(nt, "SCALE", vec, scale=1.20), phase, s1=3.2, s2=9.2, warp_amp=0.80, rise_z=3.4)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    z_jit = MV.math_n(nt, "ADD", sep.outputs["Z"], MV.map_range(nt, turb, 0.0, 1.0, -0.028, 0.028))
    feather = MV.fresnel_feather(nt, power=2.25)

    # High-contrast turbulent heat field (cooler crimson outer licks, tight golden-yellow inner core filaments ONLY!)
    t_hi = MV.map_range(nt, turb, 0.22, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    z_cool = MV.map_range(nt, z_jit, 0.02, 0.30, 0.14, -0.24, "SMOOTHSTEP")
    heat = MV.math_n(nt, "ADD", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", t_hi, v1=0.76), MV.math_n(nt, "MULTIPLY", feather, v1=0.24)), z_cool, clamp=True)

    em = nt.nodes.new("ShaderNodeEmission")
    col_0960 = MV.ramp(nt, heat, (
        (0.28, (0.92, 0.055, 0.002, 1.0)),
        (0.50, (1.0, 0.14, 0.004, 1.0)),
        (0.75, (1.0, 0.42, 0.012, 1.0)),
        (0.91, (1.0, 0.72, 0.065, 1.0)),
    ))
    # Beat-2C AgX molten ramp: deep crimson -> fiery orange -> saturated amber-gold (ZERO pale peach-salmon!)
    col_b2c = MV.ramp(nt, heat, (
        (0.26, (0.75, 0.04, 0.002, 1.0)),
        (0.54, (1.0, 0.28, 0.005, 1.0)),
        (0.82, (1.0, 0.58, 0.025, 1.0)),
        (0.96, (1.0, 0.64, 0.030, 1.0)),
    ))
    nt.links.new(MV.mix_n(nt, "RGBA", b2c, (1.0, 0.28, 0.005, 1.0), (1.0, 0.28, 0.005, 1.0), a_sock=col_0960, b_sock=col_b2c), em.inputs["Color"])

    # Strict AgX strength (~7-11 peak filaments on B2C, deep crimson 1.8-4.2, fiery orange 4.2-7.2 -> ZERO peach blowout!)
    str_0960 = MV.math_n(nt, "ADD", MV.map_range(nt, heat, 0.28, 0.78, 2.2, 8.0), MV.map_range(nt, heat, 0.82, 0.98, 0.0, 3.2))
    str_b2c = MV.math_n(nt, "ADD", MV.map_range(nt, heat, 0.26, 0.80, 1.8, 7.2), MV.map_range(nt, heat, 0.82, 0.98, 0.0, 3.6))
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.mix_n(nt, "FLOAT", b2c, 1.0, 1.0, a_sock=str_0960, b_sock=str_b2c), gain), em.inputs["Strength"])

    # Dark hydrocarbon soot crevices (B2C soot_cut ~0.44-0.48 carves high-contrast flame folds)
    soot_bsdf = _build_flash_soot_bsdf(nt)
    m_s = nt.nodes.new("ShaderNodeMixShader")
    s_fac_0960 = MV.map_range(nt, heat, 0.25, 0.34, 0.72, 0.0, "SMOOTHSTEP")
    s_fac_b2c = MV.map_range(nt, heat, 0.40, 0.48, 0.78, 0.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "FLOAT", b2c, 0.0, 0.0, a_sock=s_fac_0960, b_sock=s_fac_b2c), m_s.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], m_s.inputs[1])
    nt.links.new(soot_bsdf.outputs["BSDF"], m_s.inputs[2])

    # Aggressive domain-warped perimeter transparency on B2C (abs(dot(N,I))^2.25 * high-contrast 3D noise -> wispy tongues!)
    wisp_0960 = MV.map_range(nt, turb_sil, 0.34, 0.74, 0.0, 1.0, "SMOOTHSTEP")
    wisp_b2c = MV.math_n(
        nt, "MULTIPLY",
        MV.map_range(nt, turb_sil, 0.44, 0.78, 0.0, 1.0, "SMOOTHSTEP"),
        MV.map_range(nt, turb, 0.34, 0.72, 0.18, 0.72, "SMOOTHSTEP"),
        clamp=True,
    )
    wisp_use = MV.mix_n(nt, "FLOAT", b2c, 0.0, 0.0, a_sock=wisp_0960, b_sock=wisp_b2c)
    tip_fade = MV.map_range(nt, z_jit, 0.10, 0.34, 1.0, 0.0, "SMOOTHSTEP")
    base_fade = MV.map_range(nt, z_jit, -0.030, 0.010, 0.18, 0.94, "SMOOTHSTEP")
    alpha = MV.math_n(
        nt, "MULTIPLY",
        MV.math_n(nt, "MULTIPLY", feather, wisp_use),
        MV.math_n(nt, "MULTIPLY", tip_fade, base_fade),
        clamp=True,
    )
    MV._alpha_mix_out(nt, m_s.outputs["Shader"], alpha, out)
    return mat


def build_localized_vapor_cloud_mat(root: Any) -> Any:
    """Localized swirling anisotropic fuel-vapor volume (+40% strictly in 0.4-0.85m wall zone; drums/barriers/stencil crisp!)."""
    mat, nt, out = MV.new_mat("Mat_Vapor_Cloud")
    phase, op = MV.val_node(nt, "Cloud_Phase", 0.0), MV.val_node(nt, "Cloud_Opacity", 0.86)
    p_loc = MV.obj_vec(nt, root)
    p_norm = MV.vmath(nt, "SCALE", p_loc, scale=(1.0 / 0.82))
    rad = MV.map_range(nt, MV.vmath(nt, "LENGTH", p_norm), 0.16, 0.90, 1.0, 0.0, "SMOOTHSTEP")
    turb = MV.warped_noise(nt, MV.vmath(nt, "SCALE", p_loc, scale=2.35), phase, s1=2.6, s2=8.2, warp_amp=0.88, rise_z=0.70)
    wisp = MV.map_range(nt, turb, 0.44, 0.70, 0.0, 1.0, "SMOOTHSTEP")
    dens_raw = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", wisp, rad), op, clamp=True)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.96, 0.84, 0.64, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.68
    nt.links.new(MV.math_n(nt, "MULTIPLY", dens_raw, v1=0.58), vol.inputs["Density"])
    vol.inputs["Emission Color"].default_value = (1.0, 0.72, 0.34, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", dens_raw, v1=0.080), vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_vapor_wisp_tendril_mat(root: Any) -> Any:
    """Localized edge-feathered shimmering gasoline vapor tendrils (+40% strictly in 0.4-0.85m wall zone, hides before 1368!)."""
    mat, nt, out = MV.new_mat("Mat_Vapor_Wisp_Tendril")
    phase, op = MV.val_node(nt, "Cloud_Phase", 0.0), MV.val_node(nt, "Cloud_Opacity", 0.0)
    p_loc = MV.obj_vec(nt, root)
    rad = MV.map_range(nt, MV.vmath(nt, "LENGTH", p_loc), 0.34, 0.90, 1.0, 0.0, "SMOOTHSTEP")
    turb = MV.warped_noise(nt, MV.vmath(nt, "SCALE", p_loc, scale=2.60), phase, s1=3.0, s2=9.4, warp_amp=0.92, rise_z=0.76)
    feather = MV.fresnel_feather(nt, power=2.40)
    wisp = MV.map_range(nt, turb, 0.45, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.ramp(nt, turb, (
        (0.44, (0.84, 0.78, 0.70, 1.0)),
        (0.62, (1.0, 0.74, 0.38, 1.0)),
        (0.78, (1.0, 0.86, 0.56, 1.0)),
    )), em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.map_range(nt, turb, 0.44, 0.78, 0.75, 2.05), op), em.inputs["Strength"])
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", wisp, feather), rad), MV.math_n(nt, "MULTIPLY", op, v1=0.31), clamp=True)
    MV._alpha_mix_out(nt, em.outputs["Emission"], alpha, out)
    return mat


def _build_flash_soot_bsdf(nt: Any) -> Any:
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    MV.set_bsdf(bsdf, ((("Base Color",), SOOT_CARBON), (("Roughness",), 0.97), (("Specular IOR Level", "Specular"), 0.01)))
    return bsdf


def build_flash_ignition_tendrils_mat(root: Any) -> Any:
    """High-contrast AgX scorching molten fire + deep dark carbon soot (f=1340..1433 ONLY; ZERO sandy-peach washout!)."""
    mat, nt, out = MV.new_mat("Mat_Flash_Ignition_Tendrils")
    phase, gain = MV.val_node(nt, "Flash_Phase", 0.0), MV.val_node(nt, "Flash_Gain", 1.0)
    p_loc = MV.obj_vec(nt, root)
    turb = MV.warped_noise(nt, MV.obj_vec(nt, root, (2.25, 2.25, 1.85)), phase, s1=2.6, s2=7.8, warp_amp=0.90, rise_z=1.55)
    turb_sil = MV.warped_noise(nt, MV.obj_vec(nt, root, (1.55, 1.55, 1.35)), phase, s1=1.8, s2=4.6, warp_amp=0.65, rise_z=1.10)
    feather = MV.fresnel_feather(nt, power=1.70)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(p_loc, sep.inputs["Vector"])
    rad_core = MV.map_range(nt, MV.vmath(nt, "LENGTH", p_loc), 0.14, 1.05, 0.24, -0.20, "SMOOTHSTEP")
    z_cool = MV.map_range(nt, sep.outputs["Z"], 0.08, 1.05, 0.04, -0.22, "SMOOTHSTEP")
    # High-contrast heat driven by turbulence + radial core falloff (NOT lifted uniformly by feather -> bold dark soot folds!)
    t_hi = MV.map_range(nt, turb, 0.22, 0.82, 0.0, 1.0, "SMOOTHSTEP")
    heat = MV.math_n(nt, "ADD", MV.math_n(nt, "ADD", t_hi, rad_core), z_cool, clamp=True)

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.ramp(nt, heat, (
        (0.45, (0.95, 0.045, 0.003, 1.0)),
        (0.63, (1.0, 0.24, 0.006, 1.0)),
        (0.81, (1.0, 0.48, 0.015, 1.0)),
        (0.88, (1.0, 0.78, 0.22, 1.0)),
    )), em.inputs["Color"])
    # Piecewise AgX emission strength: crimson 3.5-5.0, amber-orange 8-14, tight core fissures (>0.85) 18-24
    s_crim = MV.map_range(nt, heat, 0.44, 0.62, 3.5, 5.0)
    s_amb = MV.map_range(nt, heat, 0.62, 0.82, 0.0, 8.8)
    s_core = MV.map_range(nt, heat, 0.84, 0.98, 0.0, 10.2)
    em_str = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "ADD", MV.math_n(nt, "ADD", s_crim, s_amb), s_core), gain)
    nt.links.new(em_str, em.inputs["Strength"])

    # Strict soot pocket cutout: heat 0.00..0.44 = pure dark carbon soot (0.0 emission), 0.44..0.50 = rapid flame transition
    soot_bsdf = _build_flash_soot_bsdf(nt)
    m_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, heat, 0.43, 0.50, 1.0, 0.0, "SMOOTHSTEP"), m_s.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], m_s.inputs[1])
    nt.links.new(soot_bsdf.outputs["BSDF"], m_s.inputs[2])

    # Solid opaque interior soot occlusion + organic silhouette breakup (ZERO bright peach core bleeding through soot!)
    sil = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, turb_sil, 0.16, 0.48, 0.0, 0.96, "SMOOTHSTEP"), feather, clamp=True)
    g_env = MV.map_range(nt, gain, 0.0, 0.18, 0.0, 1.0, "SMOOTHSTEP")
    MV._alpha_mix_out(nt, m_s.outputs["Shader"], MV.math_n(nt, "MULTIPLY", sil, g_env, clamp=True), out)
    return mat


def build_flash_ignition_core_mat(root: Any) -> Any:
    """Recessed jagged incandescent fissures (18-24 golden-white ONLY in ~15-20% cracks, carbon soot elsewhere; f=1340..1433!)."""
    mat, nt, out = MV.new_mat("Mat_Flash_Ignition_Core")
    phase, gain = MV.val_node(nt, "Flash_Phase", 0.0), MV.val_node(nt, "Flash_Gain", 1.0)
    turb = MV.warped_noise(nt, MV.obj_vec(nt, root, (2.8, 2.8, 2.4)), phase, s1=3.0, s2=8.6, warp_amp=0.88, rise_z=1.7)
    feather = MV.fresnel_feather(nt, power=2.35)
    heat = MV.map_range(nt, turb, 0.28, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.ramp(nt, heat, (
        (0.45, (0.95, 0.045, 0.003, 1.0)),
        (0.65, (1.0, 0.28, 0.007, 1.0)),
        (0.82, (1.0, 0.52, 0.018, 1.0)),
        (0.90, (1.0, 0.78, 0.22, 1.0)),
    )), em.inputs["Color"])
    s_base = MV.map_range(nt, heat, 0.45, 0.82, 4.5, 13.5)
    s_hot = MV.map_range(nt, heat, 0.83, 0.97, 0.0, 10.5)
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "ADD", s_base, s_hot), gain), em.inputs["Strength"])
    soot_bsdf = _build_flash_soot_bsdf(nt)
    m_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, heat, 0.44, 0.54, 1.0, 0.0, "SMOOTHSTEP"), m_s.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], m_s.inputs[1])
    nt.links.new(soot_bsdf.outputs["BSDF"], m_s.inputs[2])
    alpha = MV.math_n(
        nt, "MULTIPLY",
        MV.math_n(nt, "MULTIPLY", MV.map_range(nt, turb, 0.34, 0.78, 0.0, 0.88, "SMOOTHSTEP"), feather),
        MV.map_range(nt, gain, 0.0, 0.20, 0.0, 1.0, "SMOOTHSTEP"),
        clamp=True,
    )
    MV._alpha_mix_out(nt, m_s.outputs["Shader"], alpha, out)
    return mat


def build_flash_soot_wrap_mat(root: Any) -> Any:
    """Dark curling volcanic hydrocarbon soot plumes wrapping around 1368 fiery molten folds (f=1340..1433 ONLY!)."""
    mat, nt, out = MV.new_mat("Mat_Flash_Soot_Wrap")
    phase, gain = MV.val_node(nt, "Flash_Phase", 0.0), MV.val_node(nt, "Flash_Gain", 1.0)
    turb = MV.warped_noise(nt, MV.obj_vec(nt, root, (1.85, 1.85, 1.55)), phase, s1=2.4, s2=6.8, warp_amp=0.82, rise_z=1.50)
    feather = MV.fresnel_feather(nt, power=1.75)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    under = MV.map_range(nt, MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], vec1=(0.25, 0.0, -0.95)), 0.15, 0.88, 0.0, 1.0, "SMOOTHSTEP")
    bsdf = _build_flash_soot_bsdf(nt)
    MV.set_bsdf(bsdf, ((("Emission Color", "Emission"), (0.95, 0.045, 0.003, 1.0)),))
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", under, MV.map_range(nt, turb, 0.56, 0.90, 0.0, 1.45, "SMOOTHSTEP")), gain), bsdf.inputs["Emission Strength"])
    alpha = MV.math_n(
        nt, "MULTIPLY",
        MV.math_n(nt, "MULTIPLY", MV.map_range(nt, turb, 0.26, 0.72, 0.0, 0.92, "SMOOTHSTEP"), feather),
        MV.map_range(nt, gain, 0.0, 0.22, 0.0, 1.0, "SMOOTHSTEP"),
        clamp=True,
    )
    MV._alpha_mix_out(nt, bsdf.outputs["BSDF"], alpha, out)
    return mat
