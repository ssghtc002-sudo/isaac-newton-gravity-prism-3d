"""chute_mat_env.py — 12,000-ft Aerial Dropzone Landscape, Vibrant Backlit Ripstop Nylon & Braided Spectra (<= 350 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
import cc0_assets as cc0
import chute_mat_vfx as MV

RGBA = MV.RGBA
RAYLEIGH_HORIZON_BLUE: RGBA = (0.38, 0.58, 0.86, 1.0)


def _load_tex_node(nt: Any, maps: dict[str, Path], key: str, vec_sock: Any, colorspace: str = "sRGB") -> Any | None:
    p = maps.get(key)
    if not p or not Path(p).is_file():
        return None
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(p), check_existing=True)
    if hasattr(img, "colorspace_settings"):
        img.colorspace_settings.name = colorspace
    tex.image, tex.projection, tex.projection_blend = img, "BOX", 0.25
    nt.links.new(vec_sock, tex.inputs["Vector"])
    return tex.outputs["Color"]


def _new_pbr_base(
    name: str, maps: dict[str, Path], *, scale: float = 1.0, box: bool = True,
    norm_str: float = 0.50, tint: RGBA | None = None, coord_obj: Any = None,
) -> tuple[bpy.types.Material, Any, Any, Any]:
    old = bpy.data.materials.get(name)
    if old is not None and old.users == 0:
        bpy.data.materials.remove(old)
    mat = cc0.build_pbr_material(
        name, maps, scale=scale, box_projection=box, box_blend=0.25,
        normal_strength=norm_str, roughness_mult=1.0, tint_rgba=tint, coord_object=coord_obj,
    )
    nt = mat.node_tree
    return mat, nt, next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")


def _tint_desat_base(nt: Any, bsdf: Any, tint: RGBA, lo: float = 0.82, hi: float = 1.15) -> Any:
    inp = bsdf.inputs["Base Color"]
    if inp.is_linked:
        src = inp.links[0].from_socket
        nt.links.remove(inp.links[0])
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(src, bw.inputs["Color"])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value, mx.inputs[7].default_value = "RGBA", "MULTIPLY", 1.0, tint
        nt.links.new(MV.map_range(nt, bw.outputs["Val"], 0.14, 0.88, lo, hi), mx.inputs[6])
        col = mx.outputs[2]
    else:
        col = MV.mix_n(nt, "RGBA", 0.0, tint, tint)
    nt.links.new(col, inp)
    return col


def _add_ripstop_grid_bump(nt: Any, bsdf: Any, vec_sock: Any, grid_scale: float, strength: float) -> None:
    wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction, wx.wave_profile = "BANDS", "X", "SIN"
    wy.wave_type, wy.bands_direction, wy.wave_profile = "BANDS", "Y", "SIN"
    wx.inputs["Scale"].default_value = wy.inputs["Scale"].default_value = float(grid_scale)
    wx.inputs["Distortion"].default_value = wy.inputs["Distortion"].default_value = 0.06
    nt.links.new(vec_sock, wx.inputs["Vector"])
    nt.links.new(vec_sock, wy.inputs["Vector"])
    grid = MV.math_n(
        nt, "MAXIMUM",
        MV.map_range(nt, wx.outputs["Fac"], 0.80, 0.98, 0.0, 1.0, "SMOOTHSTEP"),
        MV.map_range(nt, wy.outputs["Fac"], 0.80, 0.98, 0.0, 1.0, "SMOOTHSTEP"),
        clamp=True,
    )
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, grid, bsdf, strength=strength, distance=0.00065, normal_in=prev_n)


def build_backlit_canopy_nylon(
    name: str, maps: dict[str, Path], tint: RGBA, glow_tint: RGBA, *,
    scale: float = 2.6, grid_scale: float = 68.0, translucency: float = 0.48,
    shadow_transmit: float = 0.46, pulse_val_name: str | None = None, coord_obj: Any = None,
    ao_darken: float = 0.42,
) -> bpy.types.Material:
    """Backlit ripstop nylon: crisp woven ripstop grid + sunlit `Translucent/SSS` glow + deep interior cell AO shading."""
    mat, nt, bsdf, out = _new_pbr_base(name, maps, scale=scale, box=True, norm_str=0.48, coord_obj=coord_obj)
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    col = _tint_desat_base(nt, bsdf, tint, 0.82, 1.14)
    # Local AO deepens interior cell cavities & oval cross-port ribs so ports read as shadowed nylon, not bright cutouts!
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.58
    ao_mul = nt.nodes.new("ShaderNodeMix")
    ao_mul.data_type, ao_mul.blend_type, ao_mul.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
    nt.links.new(col, ao_mul.inputs[6])
    nt.links.new(MV.map_range(nt, ao.outputs["AO"], 0.12, 0.94, ao_darken, 1.0, "SMOOTHSTEP"), ao_mul.inputs[7])
    nt.links.new(ao_mul.outputs[2], bsdf.inputs["Base Color"])
    if bsdf.inputs["Roughness"].is_linked:
        nt.links.remove(bsdf.inputs["Roughness"].links[0])
    nt.links.new(MV.map_range(nt, MV.noise(nt, vec, 90.0, detail=5.0).outputs["Fac"], 0.2, 0.8, 0.30, 0.50), bsdf.inputs["Roughness"])
    sheen_t = (min(1.0, tint[0] * 0.46 + 0.12), min(1.0, tint[1] * 0.46 + 0.12), min(1.0, tint[2] * 0.46 + 0.12), 1.0)
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.42),
        (("Sheen Weight",), 0.36), (("Sheen Roughness",), 0.40), (("Sheen Tint",), sheen_t),
        (("Subsurface Weight",), 0.26), (("Subsurface Scale",), 0.042),
        (("Coat Weight",), 0.10), (("Coat Roughness",), 0.26),
    ))
    _add_ripstop_grid_bump(nt, bsdf, vec, grid_scale=grid_scale, strength=0.62)
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, MV.noise(nt, vec, 6.0, detail=4.5, rough=0.58, dist=0.40).outputs["Fac"], bsdf, strength=0.18, distance=0.0025, normal_in=prev_n)

    if pulse_val_name:
        bsdf.inputs["Emission Color"].default_value = glow_tint
        nt.links.new(MV.math_n(nt, "MULTIPLY", MV.val_node(nt, pulse_val_name, 0.0), v1=0.36), bsdf.inputs["Emission Strength"])
    else:
        bsdf.inputs["Emission Strength"].default_value = 0.0

    tr_bsdf = nt.nodes.new("ShaderNodeBsdfTranslucent")
    tr_bsdf.inputs["Color"].default_value = glow_tint
    if bsdf.inputs["Normal"].is_linked:
        nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, tr_bsdf.inputs["Normal"])
    ms_surf = nt.nodes.new("ShaderNodeMixShader")
    ms_surf.inputs["Fac"].default_value = float(translucency)
    nt.links.new(bsdf.outputs["BSDF"], ms_surf.inputs[1])
    nt.links.new(tr_bsdf.outputs["BSDF"], ms_surf.inputs[2])

    # Neutralize saturated orange/blue canopy bounce ONLY on Glossy rays (kills pink/cyan reflections on stainless grommets; 0 effect on camera!)
    lp, df_gl, ms_gl = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeMixShader")
    df_gl.inputs["Color"].default_value = (0.48, 0.50, 0.52, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", lp.outputs["Is Glossy Ray"], v1=0.88, clamp=True), ms_gl.inputs["Fac"])
    nt.links.new(ms_surf.outputs["Shader"], ms_gl.inputs[1])
    nt.links.new(df_gl.outputs["BSDF"], ms_gl.inputs[2])

    tr_sh, ms_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = glow_tint
    nt.links.new(MV.math_n(nt, "MULTIPLY", lp.outputs["Is Shadow Ray"], v1=shadow_transmit, clamp=True), ms_sh.inputs["Fac"])
    nt.links.new(ms_gl.outputs["Shader"], ms_sh.inputs[1])
    nt.links.new(tr_sh.outputs["BSDF"], ms_sh.inputs[2])
    nt.links.new(ms_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_brushed_stainless_grommet(coord_obj: Any = None) -> bpy.types.Material:
    """Clean neutral brushed stainless steel #8 grommet (`Metallic=0.90, Rough=0.30-0.34, Coat=0`, ZERO rainbow/magenta halos!)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Grommet_Stainless", principled=True)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brush = MV.noise(nt, MV.vmath(nt, "SCALE", tc.outputs["Object"], scale=140.0), 4.5, detail=5.0, rough=0.58).outputs["Fac"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.018
    base_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.94, 0.0, 1.0, "SMOOTHSTEP"), (0.46, 0.48, 0.50, 1.0), (0.68, 0.70, 0.72, 1.0))
    nt.links.new(base_col, bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, brush, 0.18, 0.82, 0.30, 0.34, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.90), (("Anisotropic",), 0.0), (("Anisotropic Rotation",), 0.0),
        (("Specular IOR Level", "Specular"), 0.50), (("Specular Tint",), (1.0, 1.0, 1.0, 1.0)),
        (("Coat Weight",), 0.0), (("Coat IOR",), 1.5), (("Sheen Weight",), 0.0), (("Emission Strength",), 0.0),
    ))
    MV.add_bump(nt, brush, bsdf, strength=0.05, distance=0.00012)
    _ = coord_obj
    return mat


def build_braided_dacron_line(maps: dict[str, Path], coord_obj: Any = None) -> bpy.types.Material:
    """Authentic braided silver-ash Spectra cord w/ dual crimson 20x shock pulse (Beat 2A) & cool-cyan slider glide glow (Beat 3B)."""
    mat, nt, bsdf, _ = _new_pbr_base("Mat_Suspension_Lines", maps, scale=22.0, box=True, norm_str=0.34, coord_obj=coord_obj)
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    w1, w2 = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    w1.wave_type, w1.bands_direction, w1.wave_profile = "BANDS", "DIAGONAL", "SIN"
    w2.wave_type, w2.bands_direction, w2.wave_profile = "BANDS", "Z", "SIN"
    w1.inputs["Scale"].default_value, w2.inputs["Scale"].default_value = 90.0, 130.0
    w1.inputs["Distortion"].default_value, w2.inputs["Distortion"].default_value = 0.22, 0.14
    nt.links.new(vec, w1.inputs["Vector"])
    nt.links.new(vec, w2.inputs["Vector"])
    braid = MV.mix_n(nt, "FLOAT", 0.5, None, None, a_sock=w1.outputs["Fac"], b_sock=w2.outputs["Fac"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.016
    raw_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, braid, 0.16, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (0.35, 0.345, 0.335, 1.0), (0.48, 0.47, 0.45, 1.0))
    mx_ao = nt.nodes.new("ShaderNodeMix")
    mx_ao.data_type, mx_ao.blend_type, mx_ao.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
    nt.links.new(raw_col, mx_ao.inputs[6])
    nt.links.new(MV.map_range(nt, ao.outputs["AO"], 0.14, 0.92, 0.38, 1.0, "SMOOTHSTEP"), mx_ao.inputs[7])
    nt.links.new(mx_ao.outputs[2], bsdf.inputs["Base Color"])
    if bsdf.inputs["Roughness"].is_linked:
        nt.links.remove(bsdf.inputs["Roughness"].links[0])
    nt.links.new(MV.map_range(nt, braid, 0.15, 0.85, 0.56, 0.68), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.10),
        (("Sheen Weight",), 0.34), (("Sheen Roughness",), 0.62),
        (("Subsurface Weight",), 0.03), (("Subsurface Scale",), 0.003), (("Coat Weight",), 0.0),
    ))
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, braid, bsdf, strength=0.28, distance=0.00028, normal_in=prev_n)
    g_red, g_cyn = MV.val_node(nt, "Line_Shock_Glow", 0.0), MV.val_node(nt, "Line_Cyan_Glow", 0.0)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, g_cyn, 0.0, 0.25, 0.0, 1.0), (1.00, 0.18, 0.010, 1.0), (0.08, 0.84, 1.00, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "ADD", g_red, g_cyn), bsdf.inputs["Emission Strength"])
    return mat


def build_aerial_landscape_material(
    m_rocks: dict[str, Path], m_grass: dict[str, Path], env_root: Any,
) -> bpy.types.Material:
    """Sunlit midday 12,000-ft 2K PBR aerial farmland: diverse crops, crisp furrows, stippled hedgerows & exponential horizon haze."""
    mat, nt, bsdf, out = MV.new_mat("Mat_Env_AerialValley", principled=True)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    if env_root is not None:
        tc.object = env_root
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    comb_xy = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["X"], comb_xy.inputs["X"])
    nt.links.new(sep.outputs["Y"], comb_xy.inputs["Y"])
    comb_xy.inputs["Z"].default_value = 0.0
    mp_f = nt.nodes.new("ShaderNodeMapping")
    mp_f.inputs["Rotation"].default_value, mp_f.inputs["Scale"].default_value = (0.0, 0.0, 0.314), (0.0024, 0.0019, 0.0)
    nt.links.new(comb_xy.outputs["Vector"], mp_f.inputs["Vector"])

    # Coarse + selective 2x rectilinear sub-parcels for natural irregular rectangular agricultural mosaics
    wn_c, wn_s = nt.nodes.new("ShaderNodeTexWhiteNoise"), nt.nodes.new("ShaderNodeTexWhiteNoise")
    wn_c.noise_dimensions = wn_s.noise_dimensions = "2D"
    nt.links.new(MV.vmath(nt, "FLOOR", mp_f.outputs["Vector"]), wn_c.inputs["Vector"])
    nt.links.new(MV.vmath(nt, "FLOOR", MV.vmath(nt, "MULTIPLY", mp_f.outputs["Vector"], vec1=(2.0, 2.0, 0.0))), wn_s.inputs["Vector"])
    sep_wc, sep_ws = nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(wn_c.outputs["Color"], sep_wc.inputs["Color"])
    nt.links.new(wn_s.outputs["Color"], sep_ws.inputs["Color"])
    use_sub = MV.map_range(nt, sep_wc.outputs["Red"], 0.44, 0.46, 0.0, 1.0)
    r_id = MV.mix_n(nt, "FLOAT", use_sub, None, None, a_sock=sep_wc.outputs["Red"], b_sock=sep_ws.outputs["Red"])
    g_id = MV.mix_n(nt, "FLOAT", use_sub, None, None, a_sock=sep_wc.outputs["Green"], b_sock=sep_ws.outputs["Green"])
    b_id = MV.mix_n(nt, "FLOAT", use_sub, None, None, a_sock=sep_wc.outputs["Blue"], b_sock=sep_ws.outputs["Blue"])

    # Dual 2K Poly Haven aerial PBR maps scaled crisply for altitude
    mp_g2 = nt.nodes.new("ShaderNodeMapping")
    mp_g2.inputs["Rotation"].default_value, mp_g2.inputs["Scale"].default_value = (0.0, 0.0, 0.66), (0.026, 0.026, 0.0)
    nt.links.new(comb_xy.outputs["Vector"], mp_g2.inputs["Vector"])
    c_g1 = _load_tex_node(nt, m_grass, "albedo", MV.obj_vec(nt, env_root, (0.011, 0.011, 0.011)))
    c_g2 = _load_tex_node(nt, m_grass, "albedo", mp_g2.outputs["Vector"])
    c_rk = _load_tex_node(nt, m_rocks, "albedo", MV.obj_vec(nt, env_root, (0.0068, 0.0068, 0.0068)))

    fbm_lg = MV.noise(nt, comb_xy.outputs["Vector"], 0.0014, detail=6.0, rough=0.62).outputs["Fac"]
    fbm_md = MV.noise(nt, comb_xy.outputs["Vector"], 0.0095, detail=7.0, rough=0.68).outputs["Fac"]
    fbm_sm = MV.noise(nt, comb_xy.outputs["Vector"], 0.048, detail=8.0, rough=0.74).outputs["Fac"]
    stipple = MV.noise(nt, comb_xy.outputs["Vector"], 0.16, detail=8.5, rough=0.78).outputs["Fac"]

    # Sunlit midday aerial crop mosaic: olive/sage pasture, sunlit golden-tan wheat, warm barley & rich plowed loam!
    f_pasture = MV.mix_n(nt, "RGBA", r_id, (0.072, 0.122, 0.042, 1.0), (0.148, 0.174, 0.068, 1.0))
    f_wheat = MV.mix_n(nt, "RGBA", g_id, (0.320, 0.242, 0.108, 1.0), (0.118, 0.082, 0.048, 1.0))
    land = MV.mix_n(nt, "RGBA", MV.map_range(nt, b_id, 0.30, 0.72, 0.0, 1.0, "SMOOTHSTEP"), None, None, a_sock=f_pasture, b_sock=f_wheat)

    # Crisp parallel orthogonal plowed-furrow micro-stripes alternating X/Y per parcel
    fr_x, fr_y = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    fr_x.wave_type = fr_y.wave_type = "BANDS"
    fr_x.bands_direction, fr_y.bands_direction = "X", "Y"
    fr_x.inputs["Scale"].default_value = fr_y.inputs["Scale"].default_value = 54.0
    fr_x.inputs["Distortion"].default_value = fr_y.inputs["Distortion"].default_value = 0.08
    nt.links.new(mp_f.outputs["Vector"], fr_x.inputs["Vector"])
    nt.links.new(mp_f.outputs["Vector"], fr_y.inputs["Vector"])
    furrow = MV.mix_n(nt, "FLOAT", MV.map_range(nt, r_id, 0.48, 0.52, 0.0, 1.0), None, None, a_sock=fr_x.outputs["Fac"], b_sock=fr_y.outputs["Fac"])
    mx_fr = nt.nodes.new("ShaderNodeMix")
    mx_fr.data_type, mx_fr.blend_type, mx_fr.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
    nt.links.new(land, mx_fr.inputs[6])
    nt.links.new(MV.map_range(nt, furrow, 0.08, 0.92, 0.84, 1.14), mx_fr.inputs[7])
    land = mx_fr.outputs[2]

    blotch = MV.mix_n(nt, "RGBA", fbm_lg, (0.068, 0.108, 0.040, 1.0), (0.245, 0.195, 0.095, 1.0))
    land = MV.mix_n(nt, "RGBA", MV.map_range(nt, fbm_md, 0.22, 0.78, 0.12, 0.32, "SMOOTHSTEP"), None, None, a_sock=land, b_sock=blotch)
    for tex_c, btype, wt in ((c_g1, "SOFT_LIGHT", 0.58), (c_g2, "OVERLAY", 0.32), (c_rk, "SOFT_LIGHT", 0.34)):
        if tex_c is not None:
            mx_p = nt.nodes.new("ShaderNodeMix")
            mx_p.data_type, mx_p.blend_type, mx_p.inputs[0].default_value = "RGBA", btype, wt
            nt.links.new(land, mx_p.inputs[6])
            nt.links.new(tex_c, mx_p.inputs[7])
            land = mx_p.outputs[2]

    af_dx = MV.math_n(nt, "SUBTRACT", sep.outputs["X"], v1=-270.0)
    af_dy = MV.math_n(nt, "SUBTRACT", sep.outputs["Y"], v1=550.0)
    af_r = MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", af_dx, af_dx), MV.math_n(nt, "MULTIPLY", af_dy, af_dy)))
    af_clear = MV.map_range(nt, af_r, 380.0, 560.0, 0.0, 1.0, "SMOOTHSTEP")

    # Crisp narrow noise-stippled dark-forest hedgerows (2.5-6m wide, ZERO blurry airbrushed neon-green gridlines!)
    sep_fr = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(MV.vmath(nt, "FRACTION", mp_f.outputs["Vector"]), sep_fr.inputs["Vector"])
    h_w = MV.map_range(nt, stipple, 0.22, 0.78, 0.005, 0.015, "SMOOTHSTEP")
    hx = MV.math_n(nt, "MAXIMUM", MV.map_range(nt, MV.math_n(nt, "SUBTRACT", sep_fr.outputs["X"], h_w), -0.004, 0.004, 1.0, 0.0, "SMOOTHSTEP"), MV.map_range(nt, MV.math_n(nt, "ADD", sep_fr.outputs["X"], h_w), 0.996, 1.004, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    hy = MV.math_n(nt, "MAXIMUM", MV.map_range(nt, MV.math_n(nt, "SUBTRACT", sep_fr.outputs["Y"], h_w), -0.004, 0.004, 1.0, 0.0, "SMOOTHSTEP"), MV.map_range(nt, MV.math_n(nt, "ADD", sep_fr.outputs["Y"], h_w), 0.996, 1.004, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    hedge_m = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MAXIMUM", hx, hy, clamp=True), MV.map_range(nt, stipple, 0.36, 0.64, 0.0, 0.96, "SMOOTHSTEP"), clamp=True)
    woods_n = MV.domain_warped_noise(nt, comb_xy.outputs["Vector"], 0.00065, 140.0, 0.0024, detail=6.5, rough=0.70, dist=0.45)
    woods_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, woods_n, 0.56, 0.64, 0.0, 0.98, "SMOOTHSTEP"), MV.map_range(nt, stipple, 0.24, 0.74, 0.55, 1.0, "SMOOTHSTEP"), clamp=True)
    tree_m = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MAXIMUM", woods_m, hedge_m, clamp=True), af_clear, clamp=True)
    tree_col = MV.mix_n(nt, "RGBA", stipple, (0.014, 0.032, 0.012, 1.0), (0.038, 0.058, 0.020, 1.0))
    land = MV.mix_n(nt, "RGBA", tree_m, None, None, a_sock=land, b_sock=tree_col)

    # Sparse muted weathered country asphalt/dirt roads along major section boundaries
    rd_x, rd_y = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    rd_x.wave_type = rd_y.wave_type = "BANDS"
    rd_x.bands_direction, rd_y.bands_direction = "X", "Y"
    rd_x.wave_profile = rd_y.wave_profile = "TRI"
    rd_x.inputs["Scale"].default_value = rd_y.inputs["Scale"].default_value = 0.12
    nt.links.new(mp_f.outputs["Vector"], rd_x.inputs["Vector"]); nt.links.new(mp_f.outputs["Vector"], rd_y.inputs["Vector"])
    road_raw = MV.math_n(nt, "MAXIMUM", MV.map_range(nt, rd_x.outputs["Fac"], 0.989, 0.998, 0.0, 0.52, "SMOOTHSTEP"), MV.map_range(nt, rd_y.outputs["Fac"], 0.989, 0.998, 0.0, 0.52, "SMOOTHSTEP"), clamp=True)
    road_m = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", road_raw, af_clear, clamp=True), MV.math_n(nt, "SUBTRACT", v0=1.0, s1=woods_m, clamp=True), clamp=True)
    land = MV.mix_n(nt, "RGBA", road_m, None, (0.095, 0.088, 0.076, 1.0), a_sock=land)

    # Natural meandering river w/ tight soil/gravel sandbank + crisp stippled brush (ZERO 62m green glow aura!)
    riv_w = MV.noise(nt, MV.vmath(nt, "MULTIPLY", comb_xy.outputs["Vector"], vec1=(0.00010, 0.00048, 0.0)), 1.2, detail=1.2, rough=0.28).outputs["Fac"]
    riv_cx = MV.math_n(nt, "ADD", v0=410.0, s1=MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "SUBTRACT", riv_w, v1=0.5), v1=540.0))
    riv_dist = MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", sep.outputs["X"], riv_cx))
    riv_edge = MV.math_n(nt, "SUBTRACT", riv_dist, MV.map_range(nt, fbm_lg, 0.2, 0.8, 14.0, 24.0, "SMOOTHSTEP"))
    riv_m = MV.map_range(nt, riv_edge, -4.0, 4.0, 1.0, 0.0, "SMOOTHSTEP")
    bank_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, riv_edge, 0.0, 9.0, 0.85, 0.0, "SMOOTHSTEP"), MV.math_n(nt, "SUBTRACT", v0=1.0, s1=riv_m, clamp=True), clamp=True)
    rip_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, riv_edge, 3.0, 16.0, 0.90, 0.0, "SMOOTHSTEP"), MV.map_range(nt, stipple, 0.42, 0.68, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    land = MV.mix_n(nt, "RGBA", bank_m, None, (0.115, 0.098, 0.074, 1.0), a_sock=land)
    land = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", rip_m, MV.math_n(nt, "SUBTRACT", v0=1.0, s1=riv_m, clamp=True), clamp=True), None, None, a_sock=land, b_sock=tree_col)
    riv_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, riv_edge, -12.0, 2.0, 0.0, 1.0, "SMOOTHSTEP"), (0.016, 0.044, 0.058, 1.0), (0.032, 0.062, 0.068, 1.0))
    land = MV.mix_n(nt, "RGBA", riv_m, None, None, a_sock=land, b_sock=riv_col)

    # Smooth exponential aerial-perspective haze feathering far terrain seamlessly into 4K HDRI sky (ZERO hard horizon band!)
    dist_r = MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]), MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"])))
    d_n = MV.map_range(nt, dist_r, 900.0, 7400.0, 0.0, 1.0, "LINEAR")
    haze = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=d_n, clamp=True), v1=2.2, clamp=True), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", haze, v1=0.86, clamp=True), None, (0.34, 0.50, 0.74, 1.0), a_sock=land), bsdf.inputs["Base Color"])
    bsdf.inputs["Emission Color"].default_value = (0.34, 0.50, 0.74, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "POWER", haze, v1=2.2, clamp=True), v1=0.26, clamp=True), bsdf.inputs["Emission Strength"])
    nt.links.new(MV.mix_n(nt, "FLOAT", riv_m, 0.92, 0.18), bsdf.inputs["Roughness"])
    nt.links.new(MV.mix_n(nt, "FLOAT", riv_m, 0.06, 0.44), bsdf.inputs["Specular IOR Level"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Coat Weight",), 0.0)))
    w_rip = MV.noise(nt, comb_xy.outputs["Vector"], 0.24, detail=4.5, rough=0.55).outputs["Fac"]
    tree_bump = MV.math_n(nt, "ADD", fbm_sm, MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MAXIMUM", tree_m, rip_m, clamp=True), v1=0.85))
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", riv_m, None, None, a_sock=tree_bump, b_sock=MV.math_n(nt, "MULTIPLY", w_rip, v1=0.14)), bsdf, strength=0.58, distance=2.6)
    alpha_fade = MV.math_n(nt, "POWER", MV.map_range(nt, dist_r, 2600.0, 7600.0, 1.0, 0.0, "SMOOTHSTEP"), v1=1.35, clamp=True)
    MV.mix_transparent(nt, alpha_fade, bsdf.outputs["BSDF"], out)
    return mat
