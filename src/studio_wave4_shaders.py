"""studio_wave4_shaders.py — Wave-4 (S3-22..S3-31) Photoreal Material & Diamond Geometry Recipes (Blender 5.3; <= 330L).

100% local-space TexCoord(object=ref_obj).Object, Blender 5.3 safe ShaderNodeMix indices, binary Metallic,
wired Tangent+Gabor anisotropy, native OpenPBR Cauchy spectral dispersion, and TIR/shadow-safe optics.
"""
from __future__ import annotations

import math
from typing import Any, Sequence

def _rgba(rgb: Sequence[float], s: float = 1.0) -> tuple[float, float, float, float]:
    return (min(1.0, max(0.0, float(rgb[0]) * s)), min(1.0, max(0.0, float(rgb[1]) * s)), min(1.0, max(0.0, float(rgb[2]) * s)), 1.0)

def _feed(nt: Any, src: Any, dst: Any, as_rgba: bool = False) -> None:
    if hasattr(src, "node"): nt.links.new(src, dst)
    elif as_rgba: dst.default_value = _rgba(src) if len(src) == 3 else tuple(src)
    else: dst.default_value = float(src)

def _new_mat(name: str, ref_obj: Any = None) -> tuple[Any, Any, Any, Any, Any]:
    import bpy  # type: ignore[import-not-found]
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if mat.node_tree is None: mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexCoord")
    if ref_obj is not None: tc.object = ref_obj
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, out, bsdf, tc.outputs["Object"]

def _set(bsdf: Any, **vals: Any) -> None:
    for k, v in vals.items():
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v

def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp; _feed(nt, a, nd.inputs[0])
    if b is not None: _feed(nt, b, nd.inputs[1])
    return nd.outputs["Value"]

def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, smooth: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.clamp = True
    if smooth: nd.interpolation_type = "SMOOTHSTEP"
    for k, v in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)): nd.inputs[k].default_value = float(v)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]

def _noise(nt: Any, vec: Any, scale: float, detail: float = 5.0, rough: float = 0.55) -> Any:
    nd = nt.nodes.new("ShaderNodeTexNoise")
    nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = float(scale), float(detail), float(rough)
    nt.links.new(vec, nd.inputs["Vector"]); return nd.outputs[0]

def _voronoi(nt: Any, vec: Any, scale: float, feature: str = "F1") -> Any:
    nd = nt.nodes.new("ShaderNodeTexVoronoi"); nd.feature, nd.inputs["Scale"].default_value = feature, float(scale)
    nt.links.new(vec, nd.inputs["Vector"]); return nd

def _mix_flt(nt: Any, fac: Any, a: Any, b: Any, clamp: bool = True) -> Any:
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.clamp_factor, mx.clamp_result = "FLOAT", clamp, clamp
    _feed(nt, fac, mx.inputs[0]); _feed(nt, a, mx.inputs[2]); _feed(nt, b, mx.inputs[3]); return mx.outputs[0]

def _mix_rgb(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.clamp_factor, mx.clamp_result = "RGBA", blend, True, True
    _feed(nt, fac, mx.inputs[0]); _feed(nt, a, mx.inputs[6], True); _feed(nt, b, mx.inputs[7], True); return mx.outputs[2]

def _bump(nt: Any, height: Any, strength: Any, dist: Any, normal: Any = None) -> Any:
    bp = nt.nodes.new("ShaderNodeBump")
    _feed(nt, strength, bp.inputs["Strength"]); _feed(nt, dist, bp.inputs["Distance"]); nt.links.new(height, bp.inputs["Height"])
    if normal is not None: nt.links.new(normal, bp.inputs["Normal"])
    return bp.outputs["Normal"]

def _ao_mul(nt: Any, col: Any, dist: float = 0.018, ao_lo: float = 0.48) -> tuple[Any, Any]:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, float(dist)
    return _mix_rgb(nt, 1.0, col, _mr(nt, ao.outputs["AO"], 0.0, 1.0, ao_lo, 1.0), blend="MULTIPLY"), ao.outputs["AO"]

def _bevel_wear(nt: Any, vec: Any, radius: float = 0.0010, wear_scale: float = 28.0) -> tuple[Any, Any]:
    bev, geo, dot = nt.nodes.new("ShaderNodeBevel"), nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath")
    bev.samples, bev.inputs["Radius"].default_value, dot.operation = 4, max(0.0002, float(radius)), "DOT_PRODUCT"
    nt.links.new(bev.outputs["Normal"], dot.inputs[0]); nt.links.new(geo.outputs["Normal"], dot.inputs[1])
    curv = _mr(nt, _math(nt, "SUBTRACT", 1.0, dot.outputs["Value"], clamp=True), 0.015, 0.18, 0.0, 1.0)
    wear = _math(nt, "MULTIPLY", curv, _mr(nt, _noise(nt, vec, wear_scale, 6.0, 0.62), 0.28, 0.78, 0.0, 1.0), clamp=True)
    return bev.outputs["Normal"], wear

def _shadow_tir_bypass(nt: Any, out: Any, surface_sock: Any, tint_rgb: Sequence[float], max_trans_depth: int = 6) -> None:
    """Bypass Shadow rays + excess TIR Transmission Depth to Transparent BSDF so thick optics never turn black."""
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = _rgba(tint_rgb)
    fac = lp.outputs["Is Shadow Ray"]
    if max_trans_depth > 0:
        fac = _math(nt, "MAXIMUM", fac, _math(nt, "GREATER_THAN", lp.outputs["Transmission Depth"], float(max_trans_depth)), clamp=True)
    nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(surface_sock, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])

def _gabor(nt: Any, vec: Any, scale: float = 135.0, aniso: float = 0.92) -> Any:
    try:
        gb = nt.nodes.new("ShaderNodeTexGabor")
        if hasattr(gb, "gabor_type"): gb.gabor_type = "3D"
        nt.links.new(vec, gb.inputs["Vector"])
        for k, v in (("Scale", float(scale)), ("Frequency", 2.2), ("Anisotropy", float(aniso))):
            if k in gb.inputs: gb.inputs[k].default_value = v
        orient = next((s for s in gb.inputs if s.name == "Orientation" and s.type == "VECTOR" and s.enabled), None)
        if orient is not None: orient.default_value = (1.0, 0.0, 0.0)
        return gb.outputs["Value"] if "Value" in gb.outputs else gb.outputs[0]
    except Exception:
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.4, 24.0, 24.0)
        nt.links.new(vec, mp.inputs["Vector"]); return _noise(nt, mp.outputs["Vector"], scale, 6.0, 0.58)


def build_ice_block_mat(name: str, ref_obj: Any = None, *, density: float = 2.0) -> Any:
    """S3-22 Clear crystal ice: IOR 1.309, Trans 0.96, 0.02..0.11 frost, arctic Beer-Lambert Volume & TIR/shadow bypass."""
    mat, nt, out, bsdf, vec = _new_mat(name, ref_obj)
    frost = _mix_flt(nt, 0.35, _noise(nt, vec, 16.0, 5.0, 0.58), _noise(nt, vec, 110.0, 6.0, 0.62))
    nt.links.new(_mr(nt, frost, 0.18, 0.82, 0.02, 0.11, smooth=True), bsdf.inputs["Roughness"])
    bev_n, _ = _bevel_wear(nt, vec, radius=0.0014, wear_scale=18.0)
    nt.links.new(_bump(nt, frost, 0.045, 0.00045, normal=bev_n), bsdf.inputs["Normal"])
    _set(bsdf, **{"Base Color": (0.97, 0.992, 1.0, 1.0), "Metallic": 0.0, "IOR": 1.309, "Transmission Weight": 0.96,
                  "Diffuse Roughness": 0.32, "Specular IOR Level": 0.55, "Coat Weight": 0.18, "Coat Roughness": 0.02, "Coat IOR": 1.309})
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value, va.inputs["Density"].default_value = (0.72, 0.93, 1.0, 1.0), float(density)
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    _shadow_tir_bypass(nt, out, bsdf.outputs["BSDF"], (0.88, 0.96, 1.0), max_trans_depth=6)
    return mat


def build_ice_snowplug_mat(name: str, ref_obj: Any = None) -> Any:
    """S3-22 Opaque crystalline crushed pressure-melt snow plug: SSS 0.85, Rough 0.58 + view-driven Voronoi glints."""
    mat, nt, _out, bsdf, vec = _new_mat(name, ref_obj)
    n_mac, n_gr = _noise(nt, vec, 28.0, 5.0, 0.58), _noise(nt, vec, 190.0, 6.0, 0.65)
    nt.links.new(_mix_rgb(nt, n_mac, (0.86, 0.93, 0.99), (0.985, 0.994, 1.0)), bsdf.inputs["Base Color"])
    geo, vm = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMix")
    vm.data_type, vm.inputs[0].default_value = "VECTOR", 0.048
    nt.links.new(vec, vm.inputs[4]); nt.links.new(geo.outputs["Incoming"], vm.inputs[5])
    glint = _mr(nt, _voronoi(nt, vm.outputs[1], 720.0).outputs["Distance"], 0.0, 0.16, 1.0, 0.0, smooth=True)
    nt.links.new(_mix_flt(nt, glint, _mr(nt, n_gr, 0.20, 0.80, 0.50, 0.66), 0.05), bsdf.inputs["Roughness"])
    nt.links.new(_mix_flt(nt, glint, 0.50, 0.96), bsdf.inputs["Specular IOR Level"])
    nt.links.new(_bump(nt, _mix_flt(nt, 0.45, _voronoi(nt, vec, 310.0).outputs["Distance"], n_gr), 0.36, 0.0012), bsdf.inputs["Normal"])
    bsdf.subsurface_method = "RANDOM_WALK"
    _set(bsdf, **{"Metallic": 0.0, "IOR": 1.309, "Diffuse Roughness": 0.68, "Subsurface Weight": 0.85, "Subsurface Scale": 0.012,
                  "Subsurface Radius": (0.55, 0.82, 1.0), "Subsurface IOR": 1.309, "Subsurface Anisotropy": 0.65, "Coat Weight": 0.12, "Coat Roughness": 0.08, "Coat IOR": 1.309})
    return mat


def build_diamond_mat(name: str, ref_obj: Any = None, *, abbe: float = 34.0) -> Any:
    """S3-26 Native Blender 5.3 spectral-dispersive diamond (IOR 2.417, Abbe Cauchy fire, RGB Glass fallback, shadow+TIR safe)."""
    mat, nt, out, bsdf, vec = _new_mat(name, ref_obj)
    _set(bsdf, **{"Base Color": (0.996, 0.998, 1.0, 1.0), "Metallic": 0.0, "IOR": 2.417, "Transmission Weight": 1.0,
                  "Roughness": 0.004, "Specular IOR Level": 1.0, "Coat Weight": 0.35, "Coat Roughness": 0.004, "Coat IOR": 2.417, "Thin Wall": False})
    nt.links.new(_bump(nt, _noise(nt, vec, 180.0, 3.0, 0.50), 0.006, 0.00006), bsdf.inputs["Normal"])
    if "Transmission Dispersion Scale" in bsdf.inputs:
        _set(bsdf, **{"Transmission Dispersion Scale": 1.0, "Transmission Dispersion Abbe Number": float(abbe)})
        surf = bsdf.outputs["BSDF"]
    else:
        gs = []
        for col_c, ior_c in (((1.0, 0.0, 0.0, 1.0), 2.407), ((0.0, 1.0, 0.0, 1.0), 2.417), ((0.0, 0.0, 1.0, 1.0), 2.451)):
            g = nt.nodes.new("ShaderNodeBsdfGlass")
            g.inputs["Color"].default_value, g.inputs["Roughness"].default_value, g.inputs["IOR"].default_value = col_c, 0.004, ior_c
            gs.append(g.outputs["BSDF"])
        a1, a2, mx_c = nt.nodes.new("ShaderNodeAddShader"), nt.nodes.new("ShaderNodeAddShader"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(gs[0], a1.inputs[0]); nt.links.new(gs[1], a1.inputs[1]); nt.links.new(a1.outputs["Shader"], a2.inputs[0]); nt.links.new(gs[2], a2.inputs[1])
        mx_c.inputs["Fac"].default_value = 0.22; nt.links.new(a2.outputs["Shader"], mx_c.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx_c.inputs[2]); surf = mx_c.outputs["Shader"]
    _shadow_tir_bypass(nt, out, surf, (0.98, 0.99, 1.0), max_trans_depth=7)
    return mat


def build_cleavage_plane_mat(name: str, ref_obj: Any = None) -> Any:
    """S3-26 Glowing-white Fresnel grazing internal {111} diamond cleavage plane (zero dark shadow inside gem)."""
    mat, nt, out, bsdf, vec = _new_mat(name, ref_obj)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction = "BANDS", "DIAGONAL"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 26.0, 1.8, 4.0
    nt.links.new(vec, wv.inputs["Vector"])
    pat = _mix_flt(nt, 0.40, wv.outputs["Factor"], _noise(nt, vec, 70.0, 4.0, 0.55))
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    graz = _math(nt, "MAXIMUM", _math(nt, "POWER", lw.outputs["Facing"], 2.1, clamp=True), lw.outputs["Fresnel"], clamp=True)
    alpha = _mr(nt, _math(nt, "MULTIPLY", graz, _mr(nt, pat, 0.0, 1.0, 0.68, 1.0), clamp=True), 0.06, 0.92, 0.16, 0.94, smooth=True)
    nt.links.new(_bump(nt, pat, 0.08, 0.00015), bsdf.inputs["Normal"])
    _set(bsdf, **{"Base Color": (0.96, 0.985, 1.0, 1.0), "Metallic": 0.0, "Roughness": 0.03, "IOR": 2.417, "Specular IOR Level": 1.0,
                  "Coat Weight": 0.65, "Coat Roughness": 0.015, "Emission Color": (0.94, 0.975, 1.0, 1.0)})
    nt.links.new(_mr(nt, graz, 0.10, 0.92, 1.1, 5.2, smooth=True), bsdf.inputs["Emission Strength"])
    tr, mx_g = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx_g.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_g.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx_g.inputs[2])
    _shadow_tir_bypass(nt, out, mx_g.outputs["Shader"], (1.0, 1.0, 1.0), max_trans_depth=0)
    return mat


def build_oobleck_mat(name: str, ref_obj: Any = None, cracked: bool = False) -> Any:
    """S3-30 Non-Newtonian 2:1 cornstarch: wet creamy ivory (cracked=False) <-> dry chalky fractured concrete (cracked=True)."""
    mat, nt, _out, bsdf, vec = _new_mat(name, ref_obj)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "W4_OobleckCrack", (1.0 if cracked else 0.0)
    ck, n_sm, n_ch = val.outputs[0], _noise(nt, vec, 14.0, 4.0, 0.50), _noise(nt, vec, 160.0, 6.0, 0.68)
    vw, ws, nw = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeTexNoise")
    vw.operation, ws.operation, ws.inputs["Scale"].default_value = "ADD", "SCALE", 0.025
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value = 18.0, 4.0
    nt.links.new(vec, nw.inputs["Vector"]); nt.links.new(nw.outputs["Color"], ws.inputs[0]); nt.links.new(vec, vw.inputs[0]); nt.links.new(ws.outputs["Vector"], vw.inputs[1])
    cr_edge = _mr(nt, _voronoi(nt, vw.outputs["Vector"], 26.0, "DISTANCE_TO_EDGE").outputs["Distance"], 0.0, 0.095, 0.0, 1.0, smooth=True)
    col_liq = _mix_rgb(nt, n_sm, (0.925, 0.905, 0.855), (0.952, 0.932, 0.885))
    col_dry = _mix_rgb(nt, cr_edge, (0.74, 0.72, 0.68), _mix_rgb(nt, n_ch, (0.93, 0.915, 0.87), (0.965, 0.952, 0.91)))
    col_ao, _ = _ao_mul(nt, _mix_rgb(nt, ck, col_liq, col_dry), dist=0.015, ao_lo=0.62)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    nt.links.new(_mix_flt(nt, ck, _mr(nt, n_sm, 0.2, 0.8, 0.11, 0.17), _mr(nt, n_ch, 0.2, 0.8, 0.76, 0.88)), bsdf.inputs["Roughness"])
    nt.links.new(_mix_flt(nt, ck, 0.28, 0.88), bsdf.inputs["Diffuse Roughness"])
    nt.links.new(_mix_flt(nt, ck, 0.75, 0.12), bsdf.inputs["Subsurface Weight"])
    nt.links.new(_mix_flt(nt, ck, 0.72, 0.04), bsdf.inputs["Coat Weight"])
    nt.links.new(_mix_flt(nt, ck, 0.06, 0.45), bsdf.inputs["Coat Roughness"])
    nt.links.new(_bump(nt, _mix_flt(nt, ck, n_sm, _mix_flt(nt, 0.24, cr_edge, n_ch)), _mix_flt(nt, ck, 0.03, 0.76), _mix_flt(nt, ck, 0.00045, 0.0026)), bsdf.inputs["Normal"])
    bsdf.subsurface_method = "RANDOM_WALK"
    _set(bsdf, **{"Metallic": 0.0, "IOR": 1.38, "Diffuse Roughness": 0.88 if cracked else 0.28, "Specular IOR Level": 0.48,
                  "Subsurface Scale": 0.008, "Subsurface Radius": (1.0, 0.94, 0.82), "Subsurface IOR": 1.38, "Subsurface Anisotropy": 0.60, "Coat IOR": 1.35})
    return mat


def build_watermelon_flesh_mat(name: str, ref_obj: Any = None) -> Any:
    """S3-25 Juicy wet translucent crimson watermelon flesh: SSS 0.70, Coat 0.85/0.06, cellular Voronoi sugar-pulp."""
    mat, nt, _out, bsdf, vec = _new_mat(name, ref_obj)
    n_mac, v_cell = _noise(nt, vec, 26.0, 5.0, 0.60), _voronoi(nt, vec, 240.0).outputs["Distance"]
    col_ao, _ = _ao_mul(nt, _mix_rgb(nt, _mix_flt(nt, 0.35, n_mac, v_cell), (0.60, 0.030, 0.038), (0.78, 0.062, 0.068)), dist=0.012, ao_lo=0.58)
    nt.links.new(col_ao, bsdf.inputs["Base Color"]); nt.links.new(_mr(nt, n_mac, 0.20, 0.80, 0.18, 0.32), bsdf.inputs["Roughness"])
    nt.links.new(_mr(nt, v_cell, 0.10, 0.85, 0.04, 0.09), bsdf.inputs["Coat Roughness"])
    nt.links.new(_bump(nt, _mix_flt(nt, 0.38, v_cell, n_mac), 0.38, 0.0012), bsdf.inputs["Normal"])
    if "Coat Normal" in bsdf.inputs: nt.links.new(_bump(nt, n_mac, 0.12, 0.0006), bsdf.inputs["Coat Normal"])
    bsdf.subsurface_method = "RANDOM_WALK"
    _set(bsdf, **{"Metallic": 0.0, "IOR": 1.34, "Diffuse Roughness": 0.35, "Subsurface Weight": 0.70, "Subsurface Scale": 0.018,
                  "Subsurface Radius": (1.0, 0.18, 0.14), "Subsurface IOR": 1.34, "Subsurface Anisotropy": 0.65, "Coat Weight": 0.85, "Coat IOR": 1.34, "Specular IOR Level": 0.52})
    return mat


def build_watermelon_rind_mat(name: str, ref_obj: Any = None) -> Any:
    """S3-25 Dark-green / pale-lime striped waxy watermelon rind: distorted TexWave stripes + Coat 0.45/0.14."""
    mat, nt, _out, bsdf, vec = _new_mat(name, ref_obj)
    n_warp, n_mott = _noise(nt, vec, 9.0, 5.0, 0.60), _noise(nt, vec, 42.0, 6.0, 0.62)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value, wv.inputs["Detail Roughness"].default_value = 4.8, 6.5, 6.0, 0.62
    nt.links.new(vec, wv.inputs["Vector"])
    stripe = _mr(nt, _mix_flt(nt, 0.22, wv.outputs["Factor"], n_warp), 0.34, 0.66, 0.0, 1.0, smooth=True)
    dark_g, lime_g = _mix_rgb(nt, n_mott, (0.012, 0.052, 0.011), (0.026, 0.088, 0.020)), _mix_rgb(nt, n_mott, (0.20, 0.35, 0.065), (0.31, 0.48, 0.105))
    col_ao, _ = _ao_mul(nt, _mix_rgb(nt, stripe, dark_g, lime_g), dist=0.018, ao_lo=0.52)
    nt.links.new(col_ao, bsdf.inputs["Base Color"]); nt.links.new(_mr(nt, n_mott, 0.20, 0.80, 0.30, 0.44), bsdf.inputs["Roughness"])
    nt.links.new(_mr(nt, n_warp, 0.20, 0.80, 0.10, 0.20), bsdf.inputs["Coat Roughness"])
    nt.links.new(_bump(nt, _noise(nt, vec, 68.0, 5.0, 0.58), 0.11, 0.0005), bsdf.inputs["Normal"])
    bsdf.subsurface_method = "RANDOM_WALK"
    _set(bsdf, **{"Metallic": 0.0, "IOR": 1.44, "Diffuse Roughness": 0.32, "Subsurface Weight": 0.10, "Subsurface Scale": 0.004,
                  "Subsurface Radius": (0.35, 0.85, 0.22), "Coat Weight": 0.45, "Coat IOR": 1.44})
    return mat


def build_abs_lego_mat(name: str, color_rgb: Sequence[float], ref_obj: Any = None) -> Any:
    """S3-23 Injection-molded glossy ABS LEGO plastic: IOR 1.54, micro-bevel studs, subtle SSS & fingerprint smudges."""
    mat, nt, _out, bsdf, vec = _new_mat(name, ref_obj)
    n_oil, n_mic = _noise(nt, vec, 18.0, 4.0, 0.52), _noise(nt, vec, 145.0, 5.0, 0.55)
    col_ao, _ = _ao_mul(nt, _mix_rgb(nt, n_mic, _rgba(color_rgb, 0.96), _rgba(color_rgb, 1.04)), dist=0.008, ao_lo=0.58)
    nt.links.new(col_ao, bsdf.inputs["Base Color"]); nt.links.new(_mr(nt, _mix_flt(nt, 0.35, n_oil, n_mic), 0.20, 0.80, 0.08, 0.16), bsdf.inputs["Roughness"])
    nt.links.new(_mr(nt, n_oil, 0.22, 0.78, 0.05, 0.11), bsdf.inputs["Coat Roughness"])
    bev_n, _ = _bevel_wear(nt, vec, radius=0.00035, wear_scale=35.0)
    nt.links.new(_bump(nt, n_mic, 0.025, 0.00008, normal=bev_n), bsdf.inputs["Normal"]); bsdf.subsurface_method = "RANDOM_WALK"
    _set(bsdf, **{"Metallic": 0.0, "IOR": 1.54, "Specular IOR Level": 0.55, "Diffuse Roughness": 0.28, "Subsurface Weight": 0.08, "Subsurface Scale": 0.003, "Coat Weight": 0.28, "Coat IOR": 1.54})
    return mat


def build_vulcanized_rubber_mat(name: str, color_rgb: Sequence[float] = (0.018, 0.019, 0.021), ref_obj: Any = None) -> Any:
    """S3-27/S3-29 Matte vulcanized elastomer rubber: Oren-Nayar 0.72, micro-pebble Noise+Voronoi bump, mold wear."""
    mat, nt, _out, bsdf, vec = _new_mat(name, ref_obj)
    n_wear, n_peb = _noise(nt, vec, 16.0, 5.0, 0.58), _noise(nt, vec, 260.0, 6.0, 0.62)
    col_ao, _ = _ao_mul(nt, _mix_rgb(nt, n_wear, _rgba(color_rgb, 0.84), _rgba(color_rgb, 1.24)), dist=0.016, ao_lo=0.42)
    nt.links.new(col_ao, bsdf.inputs["Base Color"]); nt.links.new(_mr(nt, _mix_flt(nt, 0.35, n_wear, n_peb), 0.18, 0.82, 0.58, 0.78), bsdf.inputs["Roughness"])
    bev_n, _ = _bevel_wear(nt, vec, radius=0.0008, wear_scale=24.0)
    nt.links.new(_bump(nt, _mix_flt(nt, 0.45, n_peb, _voronoi(nt, vec, 520.0).outputs["Distance"]), 0.22, 0.00045, normal=bev_n), bsdf.inputs["Normal"])
    _set(bsdf, **{"Metallic": 0.0, "IOR": 1.52, "Specular IOR Level": 0.36, "Diffuse Roughness": 0.72, "Coat Weight": 0.0})
    return mat


def build_terracotta_brick_mat(name: str, ref_obj: Any = None) -> Any:
    """S3-31 Fired porous terracotta kiln brick: kiln-scorch + mineral flecks, Oren-Nayar 0.86, gritty clay bump."""
    mat, nt, _out, bsdf, vec = _new_mat(name, ref_obj)
    n_kiln, n_clay, n_pit = _noise(nt, vec, 14.0, 5.0, 0.62), _noise(nt, vec, 75.0, 6.0, 0.68), _noise(nt, vec, 260.0, 6.0, 0.72)
    v_sand = _voronoi(nt, vec, 380.0).outputs["Distance"]
    base = _mix_rgb(nt, n_kiln, (0.18, 0.052, 0.028), (0.37, 0.105, 0.052))
    col_ao, _ = _ao_mul(nt, _mix_rgb(nt, _mr(nt, v_sand, 0.0, 0.22, 0.55, 0.0, smooth=True), base, (0.58, 0.42, 0.32)), dist=0.022, ao_lo=0.42)
    nt.links.new(col_ao, bsdf.inputs["Base Color"]); nt.links.new(_mr(nt, _mix_flt(nt, 0.40, n_kiln, n_pit), 0.18, 0.82, 0.74, 0.94), bsdf.inputs["Roughness"])
    bev_n, _ = _bevel_wear(nt, vec, radius=0.0015, wear_scale=22.0)
    nt.links.new(_bump(nt, _mix_flt(nt, 0.45, _mix_flt(nt, 0.50, n_clay, n_pit), v_sand), 0.55, 0.0018, normal=bev_n), bsdf.inputs["Normal"])
    _set(bsdf, **{"Metallic": 0.0, "IOR": 1.50, "Specular IOR Level": 0.32, "Diffuse Roughness": 0.86, "Coat Weight": 0.0})
    return mat


def build_aniso_metal_mat(
    name: str, color_rgb: Sequence[float], rough: float = 0.22, aniso: float = 0.52, ref_obj: Any = None,
    *, tangent_mode: str = "RADIAL", radial_axis: str = "Z",
) -> Any:
    """S3-24/S3-28 Binary Metallic=1.0 F0/F82 metal: wired Tangent, Gabor grain, Bevel edge-wear & oil smudges."""
    mat, nt, _out, bsdf, vec = _new_mat(name, ref_obj)
    r_c = min(0.85, max(0.06, float(rough)))
    gabor, oil = _gabor(nt, vec, scale=135.0, aniso=0.92), _noise(nt, vec, 12.0, 4.0, 0.55)
    bev_n, edge_wear = _bevel_wear(nt, vec, radius=0.0010, wear_scale=28.0)
    f82 = tuple(min(1.0, 0.35 * float(c) + 0.65 * 0.96) for c in color_rgb[:3])
    col_ao, ao_val = _ao_mul(nt, _mix_rgb(nt, edge_wear, _mix_rgb(nt, gabor, _rgba(color_rgb, 0.90), _rgba(color_rgb, 1.06)), _rgba(f82)), dist=0.015, ao_lo=0.50)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    r_base = _mr(nt, _noise(nt, vec, 58.0, 6.0, 0.58), 0.20, 0.80, max(0.04, r_c - 0.06), min(0.92, r_c + 0.08))
    r_sum = _math(nt, "ADD", _math(nt, "ADD", r_base, _mr(nt, oil, 0.25, 0.75, -0.065, 0.085)), _mr(nt, gabor, 0.0, 1.0, -0.028, 0.028))
    r_ao = _math(nt, "ADD", r_sum, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, ao_val, clamp=True), 0.05))
    nt.links.new(_mr(nt, _math(nt, "SUBTRACT", r_ao, _math(nt, "MULTIPLY", edge_wear, 0.095)), 0.04, 0.94, 0.04, 0.94), bsdf.inputs["Roughness"])
    nt.links.new(_bump(nt, gabor, 0.050, 0.00014, normal=bev_n), bsdf.inputs["Normal"])
    tan = nt.nodes.new("ShaderNodeTangent")
    tan.direction_type = "RADIAL" if str(tangent_mode).upper() == "RADIAL" else "UV_MAP"
    if tan.direction_type == "RADIAL": tan.axis = str(radial_axis).upper() if str(radial_axis).upper() in ("X", "Y", "Z") else "Z"
    if "Tangent" in bsdf.inputs: nt.links.new(tan.outputs["Tangent"], bsdf.inputs["Tangent"])
    _set(bsdf, **{"Metallic": 1.0, "Specular Tint": _rgba(f82), "Specular IOR Level": 0.50, "Anisotropic": float(aniso), "Coat Weight": 0.0})
    return mat


def build_brilliant_diamond_mesh(name: str, radius: float = 0.016, mat: Any = None, cleavage_mat: Any = None) -> tuple[Any, Any | None]:
    """S3-26 Watertight flat-faceted Tolkowsky round brilliant diamond (+ inscribed internal {111} crack plane)."""
    import bmesh, bpy  # type: ignore[import-not-found]
    bm, R = bmesh.new(), float(radius)
    ring = lambda n, r, z, ph=0.0: [bm.verts.new((r * math.cos(math.tau * i / n + ph), r * math.sin(math.tau * i / n + ph), z)) for i in range(n)]
    vt, vs, vgu, vgl, vp = ring(8, 0.56 * R, 0.324 * R), ring(8, 0.78 * R, 0.185 * R, math.pi / 8), ring(16, R, 0.020 * R), ring(16, R, -0.020 * R), ring(8, 0.76 * R, -0.220 * R, math.pi / 8)
    vc = bm.verts.new((0.0, 0.0, -0.862 * R)); bm.faces.new(vt)
    for i in range(8):
        j, g0, g1, g2 = (i + 1) % 8, 2 * i, 2 * i + 1, (2 * i + 2) % 16
        for f in ((vt[i], vs[i], vt[j]), (vt[i], vgu[g0], vs[i]), (vt[j], vs[i], vgu[g2]), (vs[i], vgu[g0], vgu[g1]), (vs[i], vgu[g1], vgu[g2]),
                  (vgl[g0], vp[i], vgl[g1]), (vgl[g1], vp[i], vgl[g2]), (vgl[g0], vc, vp[i]), (vp[i], vc, vgl[g2])): bm.faces.new(f)
    for i in range(16): bm.faces.new((vgu[i], vgl[i], vgl[(i + 1) % 16], vgu[(i + 1) % 16]))
    for f in bm.faces: f.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me = bpy.data.meshes.new(f"Mesh_{name}")
    if mat is not None: me.materials.append(mat)
    bm.to_mesh(me); bm.free(); ob, cl_ob = bpy.data.objects.new(name, me), None
    if cleavage_mat is not None:
        bmc, a = bmesh.new(), math.radians(54.7356)
        pts = [((0.56 * R) * math.cos(t), (0.48 * R) * math.sin(t) * math.cos(a), (0.48 * R) * math.sin(t) * math.sin(a) - 0.18 * R) for k in range(12) for t in (math.tau * k / 12,)]
        bmc.faces.new([bmc.verts.new(p) for p in pts]); bmc.normal_update()
        mec = bpy.data.meshes.new(f"Mesh_{name}_Cleavage"); mec.materials.append(cleavage_mat); bmc.to_mesh(mec); bmc.free()
        cl_ob = bpy.data.objects.new(f"{name}_Cleavage111", mec); cl_ob.parent = ob
    return ob, cl_ob
