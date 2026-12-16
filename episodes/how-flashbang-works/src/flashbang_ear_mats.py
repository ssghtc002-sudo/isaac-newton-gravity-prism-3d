"""flashbang_ear_mats.py — Photoreal Inner-Ear Cutaway Materials (f=1431..1650 ONLY, <= 260 lines)."""
from __future__ import annotations

from typing import Any
import bpy  # type: ignore[import-not-found]

import flashbang_mat_vfx as MVFX

RGBA = tuple[float, float, float, float]


def _new_bsdf_mat(name: str) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _voronoi_smooth(nt: Any, vec_sock: Any, scale: float, smooth: float = 0.28) -> Any:
    v = nt.nodes.new("ShaderNodeTexVoronoi")
    v.feature = "SMOOTH_F1"
    v.inputs["Scale"].default_value = float(scale)
    if "Smoothness" in v.inputs:
        v.inputs["Smoothness"].default_value = float(smooth)
    nt.links.new(vec_sock, v.inputs["Vector"])
    return v.outputs["Distance"]


def _warp_vec(nt: Any, vec_sock: Any, n_scale: float, amp: float, detail: float = 5.0) -> Any:
    nc = MVFX._noise(nt, vec_sock, n_scale, detail=detail, rough=0.62, dist=0.55).outputs["Color"]
    sh = MVFX._vmath(nt, "SCALE", MVFX._vmath(nt, "SUBTRACT", nc, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return MVFX._vmath(nt, "ADD", vec_sock, s1=sh)


def build_ear_bone_mat() -> Any:
    """Warm glossy ivory cortical bone for ossicles (`SSS 0.25`, `Rough 0.24`, `Coat 0.35`, inter-object synovial AO)."""
    mat, nt, bsdf, _ = _new_bsdf_mat("Mat_FB_Ear_Bone")
    ov = MVFX._obj_vec(nt, None)
    n1 = MVFX._noise(nt, ov, 950.0, detail=7.0, rough=0.66).outputs["Fac"]
    n2 = MVFX._noise(nt, ov, 2200.0, detail=6.0, rough=0.70).outputs["Fac"]
    ivory = MVFX._mix(nt, "RGBA", n1, (0.71, 0.62, 0.48, 1.0), (0.81, 0.72, 0.58, 1.0))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 16, False, 0.0028
    ao_fac = MVFX._map_range(nt, ao.outputs["AO"], 0.14, 0.88, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(MVFX._mix(nt, "RGBA", ao_fac, (0.14, 0.08, 0.04, 1.0), (0.76, 0.67, 0.53, 1.0), b_sock=ivory), bsdf.inputs["Base Color"])
    nt.links.new(MVFX._map_range(nt, n1, 0.15, 0.85, 0.21, 0.27, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.48
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.25
        bsdf.inputs["Subsurface Scale"].default_value = 0.0012
    if "Subsurface Radius" in bsdf.inputs:
        bsdf.inputs["Subsurface Radius"].default_value = (0.8, 0.45, 0.25)
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.35, 0.08
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.14, 0.00008
    nt.links.new(MVFX._mix(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=n1, b_sock=n2), bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_eardrum_mat() -> Any:
    """Gossamer-thin translucent pearl-pink conical membrane (`alpha 0.28..0.42`, radial collagen sheen, shadow-bypass)."""
    mat, nt, bsdf, out = _new_bsdf_mat("Mat_FB_Eardrum_Membrane")
    ov = MVFX._obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(ov, sep.inputs["Vector"])
    r_ed = MVFX._math(nt, "SQRT", MVFX._math(nt, "ADD", MVFX._math(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]), MVFX._math(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])))
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(MVFX._math(nt, "MULTIPLY", MVFX._math(nt, "ARCTAN2", sep.outputs["Z"], sep.outputs["Y"]), v1=46.0), comb.inputs["X"])
    nt.links.new(MVFX._math(nt, "MULTIPLY", r_ed, v1=850.0), comb.inputs["Y"])
    fib = MVFX._noise(nt, comb.outputs["Vector"], 3.2, detail=6.0, rough=0.62).outputs["Fac"]
    nt.links.new(MVFX._mix(nt, "RGBA", fib, (0.90, 0.72, 0.70, 1.0), (0.98, 0.84, 0.82, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.14
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.46
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value, bsdf.inputs["Subsurface Scale"].default_value = 0.35, 0.0010
    if "Subsurface Radius" in bsdf.inputs:
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.46, 0.38)
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.85, 0.06
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.14, 0.00006
    nt.links.new(fib, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    # Gossamer translucent center (0.28) -> subtle grazing/sulcus rim sheen (0.42) so malleus handle reads cleanly behind it!
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    rim_f = MVFX._map_range(nt, r_ed, 0.0028, 0.00405, 0.0, 1.0, "SMOOTHSTEP")
    comb_a = MVFX._math(nt, "MAXIMUM", MVFX._math(nt, "MULTIPLY", lw.outputs["Facing"], v1=0.85), MVFX._math(nt, "MULTIPLY", rim_f, v1=0.65), clamp=True)
    alpha = MVFX._map_range(nt, comb_a, 0.0, 1.0, 0.28, 0.42, "SMOOTHSTEP")
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 0.98, 0.97, 1.0)
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    MVFX._shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def build_vestibule_glass_mat() -> Any:
    """Pure TIR-proof crystal-clear thin Fresnel glass labyrinth (`Rough 0.04`, `IOR 1.48`, shadow-bypass, ZERO fog)."""
    mat, nt, out = MVFX._new_mat("Mat_FB_Vestibule_Window")
    tr, gls, fr, mx = (nt.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeFresnel", "ShaderNodeMixShader"))
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    gls.inputs["Color"].default_value, gls.inputs["Roughness"].default_value = (0.88, 0.96, 1.0, 1.0), 0.04
    fr.inputs["IOR"].default_value = 1.48
    nt.links.new(fr.outputs["Fac"], mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(gls.outputs["BSDF"], mx.inputs[2])
    MVFX._shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_turquoise_streak_field(nt: Any, vec_sock: Any) -> Any:
    """Slim luminous fluid-wave filaments (ZERO blobby cotton-candy clouds!)."""
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "DIAGONAL", "SIN"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 3.2, 3.6
    wv.inputs["Detail"].default_value, wv.inputs["Detail Scale"].default_value = 3.0, 1.8
    nt.links.new(vec_sock, wv.inputs["Vector"])
    return MVFX._math(nt, "POWER", MVFX._map_range(nt, wv.outputs["Fac"], 0.25, 0.96, 0.0, 1.0, "SMOOTHSTEP"), v1=1.8, clamp=True)


def build_balance_fluid_mat() -> Any:
    """Glowing cyan-to-gold kinetic fluid pressure waves sloshing through semicircular canals (`Em 1.8->4.0`, `alpha 0.46..0.78`)."""
    mat, nt, out = MVFX._new_mat("Mat_FB_Balance_Fluid")
    ph_v = MVFX._value_node(nt, "SloshPhase", 0.0)
    fg_v = MVFX._value_node(nt, "FluidGlow", 2.35)
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (135.0, 135.0, 135.0)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(ph_v, comb.inputs["X"])
    nt.links.new(ph_v, comb.inputs["Z"])
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(comb.outputs["Vector"], mp.inputs["Location"])
    streak = _build_turquoise_streak_field(nt, mp.outputs["Vector"])
    crest = MVFX._map_range(nt, streak, 0.56, 0.94, 0.0, 1.0, "SMOOTHSTEP")
    core = MVFX._abs_ndoti_feather(nt, power=1.65)
    col_cy = MVFX._mix(nt, "RGBA", streak, (0.0, 0.40, 0.58, 1.0), (0.04, 0.82, 1.0, 1.0))
    col = MVFX._mix(nt, "RGBA", crest, (0.04, 0.82, 1.0, 1.0), (1.0, 0.72, 0.14, 1.0), a_sock=col_cy)
    em_s = MVFX._math(nt, "MULTIPLY", fg_v, MVFX._mix(nt, "FLOAT", crest, 0.72, 1.68))
    alpha = MVFX._math(nt, "MULTIPLY", core, MVFX._mix(nt, "FLOAT", streak, 0.48, 0.78), clamp=True)
    MVFX._emissive_out(nt, alpha, col, em_s, out)
    return mat


def build_cochlea_fluid_mat(ear_root: Any) -> tuple[Any, Any]:
    """Helical cochlear endolymph with traveling cyan-gold acoustic pressure crest (`Em 1.6->3.9`, `alpha 0.46..0.78`)."""
    mat, nt, out = MVFX._new_mat("Mat_FB_Cochlea_FluidWave")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    tc.object = ear_root
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    wave_x = nt.nodes.new("ShaderNodeValue")
    wave_x.name, wave_x.outputs[0].default_value = "CochleaWaveX", 0.0090
    dist_w = MVFX._math(nt, "ABSOLUTE", MVFX._math(nt, "SUBTRACT", sep.outputs["X"], wave_x.outputs[0]))
    pulse = MVFX._map_range(nt, dist_w, 0.0, 0.0072, 1.0, 0.25, "SMOOTHSTEP")
    streak = _build_turquoise_streak_field(nt, MVFX._obj_vec(nt, ear_root, (145.0, 145.0, 145.0)))
    hi = MVFX._math(nt, "MULTIPLY", pulse, MVFX._mix(nt, "FLOAT", streak, 0.44, 1.0), clamp=True)
    gold_crest = MVFX._map_range(nt, hi, 0.58, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    core = MVFX._abs_ndoti_feather(nt, power=1.65)
    col_cy = MVFX._mix(nt, "RGBA", hi, (0.0, 0.40, 0.58, 1.0), (0.04, 0.82, 1.0, 1.0))
    col = MVFX._mix(nt, "RGBA", gold_crest, (0.04, 0.82, 1.0, 1.0), (1.0, 0.74, 0.16, 1.0), a_sock=col_cy)
    em_s = MVFX._mix(nt, "FLOAT", gold_crest, 1.65, 3.85)
    alpha = MVFX._math(nt, "MULTIPLY", core, MVFX._mix(nt, "FLOAT", hi, 0.48, 0.78), clamp=True)
    MVFX._emissive_out(nt, alpha, col, em_s, out)
    return mat, wave_x


def build_fleshy_canal_mat(ear_root: Any) -> Any:
    """Oxygenated coral-pink auditory canal mucosa (`SSS 0.38, Coat 0.65`, lifted warm sulcus shadow — ZERO black slit!)."""
    mat, nt, bsdf, _ = _new_bsdf_mat("Mat_FB_AuditoryCanal_Tissue")
    ov = MVFX._obj_vec(nt, ear_root, (130.0, 130.0, 130.0))
    n_tis = MVFX._noise(nt, ov, 3.4, detail=7.0, rough=0.66).outputs["Fac"]
    w_cap = MVFX._domain_warped_noise(nt, ov, 2.4, 0.36, 6.4, detail=5.0, rough=0.60, dist=0.78)
    vein = MVFX._map_range(nt, MVFX._math(nt, "ABSOLUTE", MVFX._math(nt, "SUBTRACT", w_cap, v1=0.50)), 0.0, 0.034, 0.40, 0.0, "SMOOTHSTEP")
    col_t = MVFX._mix(nt, "RGBA", n_tis, (0.48, 0.19, 0.16, 1.0), (0.68, 0.36, 0.32, 1.0))
    col_v = MVFX._mix(nt, "RGBA", vein, (0.56, 0.26, 0.22, 1.0), (0.28, 0.055, 0.050, 1.0), a_sock=col_t)
    tc_d, sep_d = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    tc_d.object = ear_root
    nt.links.new(tc_d.outputs["Object"], sep_d.inputs["Vector"])
    dep = MVFX._map_range(nt, sep_d.outputs["Y"], 0.0026, 0.0080, 0.0, 1.0, "SMOOTHSTEP")
    col_d = MVFX._mix(nt, "RGBA", dep, (0.56, 0.26, 0.22, 1.0), (0.24, 0.080, 0.072, 1.0), a_sock=col_v)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 10, True, 0.0055
    nt.links.new(MVFX._mix(nt, "RGBA", MVFX._map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.18, 0.060, 0.054, 1.0), (0.56, 0.26, 0.22, 1.0), b_sock=col_d), bsdf.inputs["Base Color"])
    nt.links.new(MVFX._map_range(nt, n_tis, 0.18, 0.82, 0.22, 0.34, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
    bsdf.inputs["Subsurface Weight"].default_value, bsdf.inputs["Subsurface Scale"].default_value = 0.38, 0.0014
    if "Subsurface Radius" in bsdf.inputs:
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.36, 0.22)
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.65, 0.07
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.20, 0.00020
    nt.links.new(n_tis, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_annular_ring_mat() -> Any:
    """Soft pinkish fibrous tympanic annulus seamlessly fusing canal mucosa to temporal bone wall."""
    mat, nt, bsdf, _ = _new_bsdf_mat("Mat_FB_AnnularRing")
    bsdf.inputs["Base Color"].default_value = (0.72, 0.44, 0.40, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.24
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value, bsdf.inputs["Subsurface Scale"].default_value = 0.35, 0.0012
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.45, 0.08
    return mat


def build_trabecular_bone_mat(ear_root: Any) -> Any:
    """Multi-scale domain-warped organic semi-translucent spongy trabecular bone + 4mm dense warm-ivory cortical collar."""
    mat, nt, bsdf, _ = _new_bsdf_mat("Mat_FB_TemporalBone_Trabecular")
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value, bsdf.inputs["Subsurface Scale"].default_value = 0.18, 0.0014
    if "Subsurface Radius" in bsdf.inputs:
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.48, 0.26)
    tc, tc_uv, sep_o, sep_uv = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeSeparateXYZ"))
    tc.object = ear_root
    ov = tc.outputs["Object"]
    nt.links.new(ov, sep_o.inputs["Vector"])
    nt.links.new(tc_uv.outputs["UV"], sep_uv.inputs["Vector"])

    # 3 organic domain-warped porous scales (Voronoi SMOOTH_F1 + fBM Noise breakup -> ZERO uniform polka-dot wallpaper!)
    wv1 = _warp_vec(nt, ov, 190.0, 0.0022, detail=5.0)
    wv2 = _warp_vec(nt, ov, 440.0, 0.0011, detail=6.0)
    v_macro = _voronoi_smooth(nt, wv1, 460.0, smooth=0.34)
    v_med = _voronoi_smooth(nt, wv2, 980.0, smooth=0.28)
    v_fine = _voronoi_smooth(nt, wv2, 1850.0, smooth=0.22)
    fbm_mod = MVFX._noise(nt, ov, 210.0, detail=8.0, rough=0.72).outputs["Fac"]
    n_grain = MVFX._noise(nt, ov, 2400.0, detail=10.0, rough=0.78).outputs["Fac"]

    # Interconnected trabecular webbing: deep cavities where multi-scale cells dip, modulated by fBM clustering!
    p1 = MVFX._map_range(nt, v_macro, 0.14, 0.62, 0.0, 1.0, "SMOOTHSTEP")
    p2 = MVFX._map_range(nt, v_med, 0.16, 0.60, 0.0, 1.0, "SMOOTHSTEP")
    p3 = MVFX._map_range(nt, v_fine, 0.18, 0.62, 0.0, 1.0, "SMOOTHSTEP")
    trab_12 = MVFX._mix(nt, "FLOAT", MVFX._map_range(nt, fbm_mod, 0.25, 0.78, 0.28, 0.75, "SMOOTHSTEP"), 0.5, 0.5, a_sock=p1, b_sock=p2)
    trab_h = MVFX._math(nt, "MULTIPLY", trab_12, MVFX._mix(nt, "FLOAT", 0.45, 1.0, 0.5, b_sock=p3), clamp=True)
    pore_h = MVFX._mix(nt, "FLOAT", 0.24, 0.5, 0.5, a_sock=trab_h, b_sock=n_grain)
    pore_col_f = MVFX._map_range(nt, trab_h, 0.06, 0.54, 0.0, 1.0, "SMOOTHSTEP")

    # 3-5mm dense smooth pale warm-ivory cortical collar along beveled cavity rim (UV.x < 0.22 -> zero pores!)
    cort_m = MVFX._map_range(nt, sep_uv.outputs["X"], 0.12, 0.25, 0.0, 1.0, "SMOOTHSTEP")
    marrow = MVFX._mix(nt, "RGBA", fbm_mod, (0.14, 0.048, 0.028, 1.0), (0.26, 0.105, 0.060, 1.0))
    strut = MVFX._mix(nt, "RGBA", fbm_mod, (0.44, 0.34, 0.24, 1.0), (0.62, 0.51, 0.38, 1.0))
    cancellous = MVFX._mix(nt, "RGBA", pore_col_f, (0.18, 0.07, 0.04, 1.0), (0.54, 0.44, 0.32, 1.0), a_sock=marrow, b_sock=strut)
    cortical = MVFX._mix(nt, "RGBA", n_grain, (0.62, 0.54, 0.41, 1.0), (0.74, 0.65, 0.51, 1.0))
    layered = MVFX._mix(nt, "RGBA", cort_m, (0.68, 0.60, 0.46, 1.0), (0.50, 0.40, 0.29, 1.0), a_sock=cortical, b_sock=cancellous)

    # Smooth dark radial vignette falloff: rich illumination on cavity -> deep medical shadow at y<400 & y>1400!
    xs = MVFX._math(nt, "MULTIPLY", MVFX._math(nt, "SUBTRACT", sep_o.outputs["X"], v1=0.002), v1=0.52)
    r_vig = MVFX._math(nt, "SQRT", MVFX._math(nt, "ADD", MVFX._math(nt, "MULTIPLY", xs, xs), MVFX._math(nt, "MULTIPLY", sep_o.outputs["Z"], sep_o.outputs["Z"])))
    vig = MVFX._map_range(nt, r_vig, 0.0125, 0.0295, 1.0, 0.13, "SMOOTHSTEP")
    col_vig = MVFX._mix(nt, "RGBA", vig, (0.045, 0.024, 0.016, 1.0), (0.55, 0.46, 0.34, 1.0), b_sock=layered)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 12, True, 0.0050
    nt.links.new(MVFX._mix(nt, "RGBA", MVFX._map_range(nt, ao.outputs["AO"], 0.14, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.07, 0.036, 0.022, 1.0), (0.55, 0.46, 0.34, 1.0), b_sock=col_vig), bsdf.inputs["Base Color"])
    if "Specular IOR Level" in bsdf.inputs:
        nt.links.new(MVFX._map_range(nt, vig, 0.13, 1.0, 0.06, 0.28, "SMOOTHSTEP"), bsdf.inputs["Specular IOR Level"])
    r_canc = MVFX._map_range(nt, trab_h, 0.10, 0.78, 0.86, 0.62, "SMOOTHSTEP")
    nt.links.new(MVFX._mix(nt, "FLOAT", cort_m, 0.38, 0.74, b_sock=r_canc), bsdf.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Distance"].default_value = 0.00028
    nt.links.new(MVFX._mix(nt, "FLOAT", cort_m, 0.06, 0.55), bp.inputs["Strength"])
    nt.links.new(pore_h, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_chamber_wall_mat(ear_root: Any) -> Any:
    """Warm ochre 3D concave interior tympanic & labyrinth chamber bone catching crisp ossicle cast shadows."""
    mat, nt, bsdf, _ = _new_bsdf_mat("Mat_FB_TemporalBone_ChamberWall")
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.06, 0.12
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value, bsdf.inputs["Subsurface Scale"].default_value = 0.08, 0.0012
    ov = MVFX._obj_vec(nt, ear_root)
    n1 = MVFX._noise(nt, ov, 420.0, detail=7.0, rough=0.68).outputs["Fac"]
    n2 = MVFX._noise(nt, ov, 1400.0, detail=6.0, rough=0.72).outputs["Fac"]
    col_w = MVFX._mix(nt, "RGBA", n1, (0.14, 0.078, 0.048, 1.0), (0.24, 0.138, 0.086, 1.0))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 12, False, 0.0085
    nt.links.new(MVFX._mix(nt, "RGBA", MVFX._map_range(nt, ao.outputs["AO"], 0.12, 0.88, 0.0, 1.0, "SMOOTHSTEP"), (0.075, 0.036, 0.022, 1.0), (0.20, 0.11, 0.07, 1.0), b_sock=col_w), bsdf.inputs["Base Color"])
    nt.links.new(MVFX._map_range(nt, n2, 0.20, 0.80, 0.52, 0.68, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.34, 0.00018
    nt.links.new(MVFX._mix(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=n1, b_sock=n2), bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_ear_core_materials() -> dict[str, Any]:
    """Return the 3 core inner-ear materials exposed through `flashbang_materials.build_materials()`."""
    return {
        "ear_bone": build_ear_bone_mat(),
        "eardrum_membrane": build_eardrum_mat(),
        "balance_fluid": build_balance_fluid_mat(),
    }
