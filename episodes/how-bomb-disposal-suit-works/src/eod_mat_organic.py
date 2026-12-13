"""eod_mat_organic.py — High-Contrast Woven Burlap Sandbags, Translucent X-Ray Organs, Eardrum & Barotrauma Waves (<= 195 lines)."""
from __future__ import annotations

from typing import Any, Callable

import bpy  # type: ignore[import-not-found]

import eod_mat_vfx as MV

RGBA = MV.RGBA


def _burlap_weave_mask(nt: Any, vec_raw: Any, freq: float = 18.0) -> Any:
    """Coarse cross-woven jute thread mask (scale ~18 repeats/m) reinforcing 2K hessian_230 above Nyquist at 2-5m."""
    wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction, wx.inputs["Scale"].default_value = "BANDS", "X", freq
    wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value = "BANDS", "Y", freq
    wx.inputs["Distortion"].default_value, wy.inputs["Distortion"].default_value = 0.45, 0.45
    wx.inputs["Detail"].default_value, wy.inputs["Detail"].default_value = 3.0, 3.0
    nt.links.new(vec_raw, wx.inputs["Vector"])
    nt.links.new(vec_raw, wy.inputs["Vector"])
    wz = nt.nodes.new("ShaderNodeTexWave")
    wz.wave_type, wz.bands_direction, wz.inputs["Scale"].default_value = "BANDS", "Z", freq
    wz.inputs["Distortion"].default_value, wz.inputs["Detail"].default_value = 0.45, 3.0
    nt.links.new(vec_raw, wz.inputs["Vector"])
    xy = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=wx.outputs["Fac"], b_sock=wy.outputs["Fac"])
    return MV.mix_n(nt, "FLOAT", 0.35, 0.5, 0.5, a_sock=xy, b_sock=wz.outputs["Fac"])


def build_sandbag_burlap(fetch_pbr_fn: Callable[..., dict[str, Any]], wire_pbr_fn: Callable[..., tuple[Any, Any]]) -> bpy.types.Material:
    """High-contrast woven military burlap PBR: 2K hessian_230 + coarse jute weave + cloth crease bump + per-bag khaki variation."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_EOD_Sandbag_Burlap", principled=True)
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    raw_o = MV.obj_vec(nt, None)
    off = MV.vmath(nt, "SCALE", oi.outputs["Location"], scale=0.73)
    # Scale=1.35 puts hessian_230's 70-thread tile at ~95 threads/m (~45 crisp jute cells per 0.5m bag, zero Nyquist blur!)
    vec_pbr = MV.vmath(nt, "ADD", MV.obj_vec(nt, None, (1.35, 1.35, 1.35)), s1=off)
    vec_wv = MV.vmath(nt, "ADD", raw_o, s1=MV.vmath(nt, "SCALE", oi.outputs["Location"], scale=0.19))

    maps = fetch_pbr_fn("polyhaven", "hessian_230", ("ambientcg", "Fabric031"))
    base_s, norm_s = wire_pbr_fn(
        nt, bsdf, maps, vec_pbr, box=True, tint=(1.0, 1.0, 1.0, 1.0), fallback_rgba=(0.30, 0.23, 0.14, 1.0),
        rough_range=(0.86, 0.96), metallic_val=0.0, relief_str=1.0, ao_mix=0.78, bump_dist=0.0056, contrast_bump=True,
    )
    # Boost 2K burlap weave contrast + overlay coarse 18 repeats/m jute cross-weave so weave reads crisply at 2-5m!
    wv = _burlap_weave_mask(nt, vec_wv, freq=18.0)
    wv_contrast = MV.map_range(nt, wv, 0.18, 0.82, 0.44, 1.32, "SMOOTHSTEP")
    mottle = MV.map_range(nt, MV.noise(nt, vec_wv, 6.5, detail=6.5, rough=0.72).outputs["Fac"], 0.22, 0.80, 0.72, 1.18, "SMOOTHSTEP")
    tint_var = MV.mix_n(nt, "RGBA", oi.outputs["Random"], (0.32, 0.25, 0.14, 1.0), (0.60, 0.48, 0.30, 1.0))

    col_s = MV.mix_n(nt, "RGBA", 1.0, (0.30, 0.23, 0.14, 1.0), (0.50, 0.40, 0.24, 1.0), a_sock=base_s, b_sock=tint_var) if base_s else tint_var
    if base_s is not None:
        col_s.node.blend_type = "MULTIPLY"
    col_s = MV.mix_n(nt, "RGBA", 1.0, (0.30, 0.23, 0.14, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=col_s, b_sock=wv_contrast)
    col_s.node.blend_type = "MULTIPLY"
    col_s = MV.mix_n(nt, "RGBA", 1.0, (0.30, 0.23, 0.14, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=col_s, b_sock=mottle)
    col_s.node.blend_type = "MULTIPLY"

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 8, 0.18
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.06, 0.045, 0.025, 1.0), (0.30, 0.23, 0.14, 1.0), b_sock=col_s), bsdf.inputs["Base Color"])

    # Chain burlap weave relief bump + medium-scale cloth wrinkle/crease bump (Noise scale=10.0)
    bp1 = nt.nodes.new("ShaderNodeBump")
    bp1.inputs["Strength"].default_value, bp1.inputs["Distance"].default_value = 1.0, 0.0052
    nt.links.new(wv, bp1.inputs["Height"])
    if norm_s is not None:
        nt.links.new(norm_s, bp1.inputs["Normal"])
    wrinkle = MV.noise(nt, vec_wv, 10.0, detail=7.5, rough=0.72, dist=0.52).outputs["Fac"]
    MV.add_bump(nt, wrinkle, bsdf, 0.92, 0.0048, normal_in=bp1.outputs["Normal"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.05), (("Sheen Weight",), 0.25), (("Sheen Roughness",), 0.84), (("Sheen Tint",), (0.26, 0.21, 0.14, 1.0))))
    return mat


def build_wet_organ(
    name: str, col_a: RGBA, col_b: RGBA, sss_w: float, sss_rad: tuple[float, float, float], coat_w: float, coat_r: float,
    rough: float, scale: float, bump_str: float, glow_name: str = "", glow_col: RGBA = MV.CLINICAL_BLUE,
    vascular: bool = False, translucent_alpha: float = 1.0, default_glow: float = 0.0,
    fresnel_translucent: bool = False, ao_sculpt: bool = False, rim_em_pow: float = 0.0, rim_em_floor: float = 0.45,
) -> bpy.types.Material:
    """Photoreal wet clinical organ shader with optional Fresnel lung translucency, AO sculpting & Fresnel rim emission."""
    mat, nt, out = MV.new_mat(name)
    bsdf, vec = nt.nodes.new("ShaderNodeBsdfPrincipled"), MV.obj_vec(nt, None, (scale, scale, scale))
    mottle, lobule = MV.noise(nt, vec, 12.0, detail=7.5, rough=0.64, dist=0.52).outputs["Fac"], MV.noise(nt, vec, 68.0, detail=6.5, rough=0.66).outputs["Fac"]
    col_s = MV.mix_n(nt, "RGBA", MV.map_range(nt, mottle, 0.18, 0.82, 0.0, 1.0, "SMOOTHSTEP"), col_a, col_b)
    if vascular:
        ridge = MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", MV.noise(nt, vec, 22.0, detail=6.5, rough=0.64, dist=1.35).outputs["Fac"], v1=0.50))
        col_s = MV.mix_n(nt, "RGBA", MV.map_range(nt, ridge, 0.006, 0.048, 0.88, 0.0, "SMOOTHSTEP"), col_a, (0.048, 0.006, 0.012, 1.0), a_sock=col_s)
    ao_m = None
    if ao_sculpt:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.022
        ao_m = MV.map_range(nt, ao.outputs["AO"], 0.22, 0.90, 0.14, 1.0, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", ao_m, (col_a[0] * 0.14, col_a[1] * 0.12, col_a[2] * 0.10, 1.0), col_b, b_sock=col_s)
    nt.links.new(col_s, bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, lobule, 0.2, 0.8, max(0.10, rough - 0.06), min(0.55, rough + 0.06)), bsdf.inputs["Roughness"])
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=mottle, b_sock=lobule), bsdf, bump_str, 0.0010)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Subsurface Weight",), sss_w), (("Subsurface Scale",), 0.012), (("Subsurface Radius",), sss_rad), (("Specular IOR Level", "Specular"), 0.54), (("Coat Weight", "Clearcoat"), coat_w), (("Coat Roughness", "Clearcoat Roughness"), coat_r), (("Sheen Weight",), 0.02)))
    lw_org = None
    if fresnel_translucent or rim_em_pow > 0.0:
        lw_org = nt.nodes.new("ShaderNodeLayerWeight")
        lw_org.inputs["Blend"].default_value = 0.44
    if glow_name:
        gv = nt.nodes.new("ShaderNodeValue")
        gv.name, gv.outputs[0].default_value, bsdf.inputs["Emission Color"].default_value = glow_name, default_glow, glow_col
        mod_s = ao_m if ao_m is not None else MV.map_range(nt, mottle, 0.18, 0.84, 0.55, 1.0, "SMOOTHSTEP")
        if rim_em_pow > 0.0 and lw_org is not None:
            rim_em = MV.math_n(nt, "POWER", lw_org.outputs["Facing"], v1=rim_em_pow, clamp=True)
            rim_scale = MV.map_range(nt, rim_em, 0.0, 1.0, rim_em_floor, 1.0, "SMOOTHSTEP")
            mod_s = MV.math_n(nt, "MULTIPLY", mod_s, rim_scale, clamp=True)
        nt.links.new(MV.math_n(nt, "MULTIPLY", gv.outputs[0], mod_s), bsdf.inputs["Emission Strength"])

    if fresnel_translucent:
        # Single-sided Fresnel translucency: crystal-clear center for bronchi + unmistakable sculpted coral-crimson lung rims!
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        fres = MV.math_n(nt, "POWER", lw_org.outputs["Facing"], v1=1.35, clamp=True)
        op_front = MV.map_range(nt, fres, 0.0, 1.0, translucent_alpha * 0.58, min(0.72, translucent_alpha * 1.85), "SMOOTHSTEP")
        alpha = MV.math_n(nt, "MULTIPLY", op_front, MV.math_n(nt, "SUBTRACT", v0=1.0, s1=geom.outputs["Backfacing"], clamp=True), clamp=True)
        tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(alpha, mx.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
        nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
        MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    elif translucent_alpha < 0.99:
        tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        mx.inputs["Fac"].default_value = translucent_alpha
        nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
        nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
        MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_eardrum_membrane() -> bpy.types.Material:
    """Translucent crimson-amber vibrating tympanic membrane with concentric acoustic trauma rings (ZERO flat peach blob!)."""
    mat, nt, out = MV.new_mat("Mat_EOD_InnerEar_Tissue")
    raw = MV.obj_vec(nt, None)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.46
    rim = MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=1.55, clamp=True)
    ring_w = nt.nodes.new("ShaderNodeTexWave")
    ring_w.wave_type, ring_w.rings_direction = "RINGS", "SPHERICAL"
    ring_w.inputs["Scale"].default_value, ring_w.inputs["Distortion"].default_value = 18.0, 0.65
    nt.links.new(raw, ring_w.inputs["Vector"])
    rip = MV.map_range(nt, ring_w.outputs["Fac"], 0.45, 0.92, 0.0, 1.0, "SMOOTHSTEP")

    gv = nt.nodes.new("ShaderNodeValue")
    gv.name, gv.outputs[0].default_value = "Ear_Tissue_Glow", 2.2
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", rim, (0.42, 0.04, 0.02, 1.0), (0.95, 0.24, 0.04, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.mix_n(nt, "RGBA", rip, MV.CRIMSON_STRESS, MV.AMBER_GOLD), bsdf.inputs["Emission Color"])
    em_m = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", rim, v1=0.95), MV.math_n(nt, "MULTIPLY", rip, v1=0.65), clamp=True)
    nt.links.new(MV.math_n(nt, "MULTIPLY", gv.outputs[0], em_m), bsdf.inputs["Emission Strength"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.22), (("Metallic",), 0.0), (("Coat Weight", "Clearcoat"), 0.82)))
    alpha = MV.map_range(nt, MV.math_n(nt, "ADD", rim, MV.math_n(nt, "MULTIPLY", rip, v1=0.35), clamp=True), 0.0, 1.0, 0.24, 0.88, "SMOOTHSTEP")
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def build_barotrauma_wave(
    name: str, val_name: str, default_str: float, c_lo: RGBA, c_hi: RGBA,
    rim_pow: float = 1.9, max_alpha: float = 0.34,
) -> bpy.types.Material:
    """Visceral feathered amber-crimson Fresnel barotrauma pressure wave (`alpha 0.22-0.38` on rims, `Emission 4-7`, ZERO opaque slabs!)."""
    mat, nt, out = MV.new_mat(name)
    geom, val = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = val_name, default_str
    raw = MV.obj_vec(nt, None)
    dot_ni = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    rim = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=dot_ni, clamp=True), v1=rim_pow, clamp=True)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw, sep.inputs["Vector"])
    x_feath = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", sep.outputs["X"]), 0.0, 0.026, 1.0, 0.15, "SMOOTHSTEP")
    pulse = MV.map_range(nt, MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (9.0, 9.0, 9.0)), 1.8, 0.18, 4.8, detail=4.5, rough=0.58, dist=0.55), 0.18, 0.82, 0.58, 1.0, "SMOOTHSTEP")

    core_sig = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", rim, v1=0.78), v1=0.28, clamp=True), MV.math_n(nt, "MULTIPLY", x_feath, pulse, clamp=True), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, rim, 0.08, 0.85, 0.0, 1.0, "SMOOTHSTEP"), c_lo, c_hi), em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", core_sig, val.outputs[0]), em.inputs["Strength"])

    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    alpha = MV.math_n(nt, "MULTIPLY", core_sig, v1=max_alpha, clamp=True)
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def build_chest_barotrauma_shell(
    name: str, val_name: str, default_str: float, c_amber: RGBA, c_crimson: RGBA, max_alpha: float = 0.24,
) -> bpy.types.Material:
    """Sleek feathered translucent curved concentric amber-crimson pressure-wavefront arcs (ZERO bulky orange pillow!)."""
    mat, nt, out = MV.new_mat(name)
    geom, val = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = val_name, default_str
    raw = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw, sep.inputs["Vector"])
    # Smooth leading/trailing X-edge feathering so each curved wavefront arc dissolves cleanly into thorax!
    x_feath = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", sep.outputs["X"]), 0.002, 0.024, 1.0, 0.0, "SMOOTHSTEP")
    z_feath = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", sep.outputs["Z"]), 0.085, 0.136, 1.0, 0.18, "SMOOTHSTEP")
    dot_ni = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    rim = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=dot_ni, clamp=True), v1=2.05, clamp=True)
    turb = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (9.0, 9.0, 9.0)), 1.8, 0.20, 5.2, detail=4.5, rough=0.58, dist=0.58)
    pulse = MV.map_range(nt, turb, 0.20, 0.82, 0.56, 1.0, "SMOOTHSTEP")

    # Rim-weighted sleek translucency (very low core opacity so lungs, heart & white bronchi remain razor-sharp!)
    core_w = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", rim, v1=0.88), v1=0.14, clamp=True)
    sig = MV.math_n(nt, "MULTIPLY", core_w, MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", x_feath, z_feath, clamp=True), pulse, clamp=True), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, rim, 0.08, 0.86, 0.0, 1.0, "SMOOTHSTEP"), c_crimson, c_amber), em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", sig, val.outputs[0]), em.inputs["Strength"])

    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.math_n(nt, "MULTIPLY", sig, v1=max_alpha, clamp=True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def build_trachea_cartilage() -> bpy.types.Material:
    """Subtle translucent white-ivory vertical trachea stem connecting bronchial tree smoothly up into the neck/throat."""
    mat, nt, out = MV.new_mat("Mat_EOD_Trachea_Cartilage")
    raw = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw, sep.inputs["Vector"])
    # Subtle C-ring cartilaginous banding + gentle upper throat fade (z_local 0.0..0.142)
    rings = nt.nodes.new("ShaderNodeTexWave")
    rings.wave_type, rings.bands_direction = "BANDS", "Z"
    rings.inputs["Scale"].default_value, rings.inputs["Distortion"].default_value = 46.0, 0.35
    nt.links.new(raw, rings.inputs["Vector"])
    ring_m = MV.map_range(nt, rings.outputs["Fac"], 0.15, 0.85, 0.68, 1.0, "SMOOTHSTEP")
    top_fade = MV.map_range(nt, sep.outputs["Z"], 0.108, 0.142, 1.0, 0.08, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.44
    fres = MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=1.45, clamp=True)

    gv = nt.nodes.new("ShaderNodeValue")
    gv.name, gv.outputs[0].default_value = "Trachea_Glow", 0.82
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    MV.set_bsdf(bsdf, ((("Base Color",), (0.86, 0.90, 0.94, 1.0)), (("Roughness",), 0.28), (("Metallic",), 0.0), (("Coat Weight", "Clearcoat"), 0.55), (("Emission Color",), (0.76, 0.92, 1.0, 1.0))))
    nt.links.new(MV.math_n(nt, "MULTIPLY", gv.outputs[0], MV.math_n(nt, "MULTIPLY", ring_m, top_fade, clamp=True)), bsdf.inputs["Emission Strength"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    op = MV.map_range(nt, fres, 0.0, 1.0, 0.28, 0.62, "SMOOTHSTEP")
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", op, top_fade, clamp=True), MV.math_n(nt, "SUBTRACT", v0=1.0, s1=geom.outputs["Backfacing"], clamp=True), clamp=True)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def build_chest_smoke_wisp() -> bpy.types.Material:
    """Continuous translucent neutral warm-grey scorch smoke plume fading smoothly at crater base, tip & grazing rim."""
    mat, nt, out = MV.new_mat("Mat_EOD_Chest_Smoke_Wisp")
    raw = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw, sep.inputs["Vector"])
    # Smooth height fade to 0.0 at BOTH crater base rim (z=0.004..0.056) and upper tip (z=0.275..0.398)
    base_fade = MV.map_range(nt, sep.outputs["Z"], 0.004, 0.056, 0.0, 1.0, "SMOOTHSTEP")
    top_fade = MV.map_range(nt, sep.outputs["Z"], 0.275, 0.398, 1.0, 0.0, "SMOOTHSTEP")
    h_fade = MV.math_n(nt, "MULTIPLY", base_fade, top_fade, clamp=True)

    # Smooth 3D noise (Scale=2.4, Detail=3.5, Roughness=0.50) stretched gently along rise for sinuous curls
    vec_n = MV.obj_vec(nt, None, (3.2, 3.2, 1.75))
    wisp_n = MV.noise(nt, vec_n, 2.4, detail=3.5, rough=0.50, dist=0.25).outputs["Fac"]
    wisp_m = MV.map_range(nt, wisp_n, 0.24, 0.78, 0.18, 1.0, "SMOOTHSTEP")

    # Grazing rim feather abs(dot(N, I))^2.4 + single-sided front-wall gate (peak alpha 0.24 <= 0.26, ZERO whiteout!)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = MV.math_n(nt, "ABSOLUTE", MV.vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    rim_feath = MV.math_n(nt, "POWER", dot_ni, v1=2.4, clamp=True)
    front_m = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=geom.outputs["Backfacing"], clamp=True)
    feath = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", rim_feath, h_fade, clamp=True), front_m, clamp=True)
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", feath, wisp_m, clamp=True), v1=0.24, clamp=True)

    # Neutral dark-to-mid warm grey scorch smoke: linear (0.16, 0.155, 0.15) -> authentic sunlit warm-grey plume
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", wisp_n, (0.125, 0.121, 0.117, 1.0), (0.175, 0.170, 0.165, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.005), (("Sheen Weight",), 0.0)))
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    MV.shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat
