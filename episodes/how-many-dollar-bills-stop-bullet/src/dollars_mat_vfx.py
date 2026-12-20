"""dollars_mat_vfx.py — Slipstream, AgX Sparks, Warm Currency-Ivory Wrap Fibers, Shredded Paper Cavity Tunnel & Entry Scorch (<= 330 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]


def obj_vec(nt: Any, root: Any) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None:
        tc.object = root
    return tc.outputs["Object"]


def shadow_bypass(nt: Any, shader_out: Any, mat_out: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(shader_out, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], mat_out.inputs["Surface"])


def _new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0, smooth: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange")
    nd.interpolation_type, nd.clamp = ("SMOOTHSTEP" if smooth else "LINEAR"), True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = float(f0), float(f1)
    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"])
    return nd.outputs["Result"]


def _math(nt: Any, op: str, a: Any, b: Any = None, c: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath")
    nd.operation, nd.use_clamp = op, clamp
    for idx, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            nd.inputs[idx].default_value = float(v)
        else:
            nt.links.new(v, nd.inputs[idx])
    return nd.outputs["Value"]


def _mix_rgba(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix")
    nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    if isinstance(fac, (int, float)):
        nd.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, nd.inputs[0])
    for idx, v in ((6, a), (7, b)):
        if isinstance(v, tuple):
            nd.inputs[idx].default_value = v
        else:
            nt.links.new(v, nd.inputs[idx])
    return nd.outputs[2]


def make_mach_slipstream_mat(root: Any) -> bpy.types.Material:
    """Delicate feathered Fresnel Mach slipstream (`alpha <= 0.105`, ZERO cellophane cone!) w/ shadow bypass."""
    mat, nt, out = _new_mat("Mat_Mach_Slipstream")
    vec = obj_vec(nt, root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    ax = _mr(nt, sep.outputs["X"], -0.145, -0.008, 0.0, 1.0, smooth=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    pw = _math(nt, "POWER", lw.outputs["Fresnel"], 2.4, clamp=True)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 26.0, 4.0
    nt.links.new(vec, ns.inputs["Vector"])
    ns_r = _mr(nt, ns.outputs["Fac"], 0.0, 1.0, 0.55, 1.0)
    fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ax, pw), ns_r), 0.105, clamp=True)

    tr, em, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.84, 0.94, 1.00, 1.0), 1.65
    nt.links.new(fac, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def make_agx_spark_mat(root: Any) -> bpy.types.Material:
    """Pure `MixShader(Transparent, Emission)` AgX molten amber-gold sparks (ZERO flat opaque cards!)."""
    mat, nt, out = _new_mat("Mat_AgX_AmberSparks")
    vec = obj_vec(nt, root)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 42.0, 3.0
    nt.links.new(vec, ns.inputs["Vector"])

    geom, dot_ni = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath")
    dot_ni.operation = "DOT_PRODUCT"
    nt.links.new(geom.outputs["Normal"], dot_ni.inputs[0])
    nt.links.new(geom.outputs["Incoming"], dot_ni.inputs[1])
    pow_ni = _math(nt, "POWER", _math(nt, "ABSOLUTE", dot_ni.outputs["Value"], clamp=True), 1.4, clamp=True)

    cr = nt.nodes.new("ShaderNodeValToRGB")
    el = cr.color_ramp.elements
    el[0].position, el[0].color = 0.15, (1.00, 0.36, 0.008, 1.0)
    el[1].position, el[1].color = 0.85, (1.00, 0.68, 0.035, 1.0)
    nt.links.new(ns.outputs["Fac"], cr.inputs["Fac"])

    tr, em, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
    em.inputs["Strength"].default_value = 10.5
    nt.links.new(cr.outputs["Color"], em.inputs["Color"])
    nt.links.new(pow_ni, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def make_wrap_fiber_mat(root: Any, keys: list[tuple[int, float]], keyframe_fn: Any) -> bpy.types.Material:
    """V6 natural warm currency cotton-ivory strands (`(0.64,0.62,0.52)` high / `(0.43,0.43,0.34)` shadow, Rough 0.84)."""
    mat, nt, out = _new_mat("Mat_CottonLinen_WrapFiber")
    vec = obj_vec(nt, root)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 120.0, 5.4, 6.0
    nt.links.new(vec, wv.inputs["Vector"])

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 280.0, 8.0, 0.78
    nt.links.new(vec, ns.inputs["Vector"])

    ns_var = nt.nodes.new("ShaderNodeTexNoise")
    ns_var.inputs["Scale"].default_value, ns_var.inputs["Detail"].default_value = 90.0, 3.0
    nt.links.new(vec, ns_var.inputs["Vector"])

    var_m = _math(nt, "MULTIPLY_ADD", wv.outputs["Fac"], 0.55, ns_var.outputs["Fac"], clamp=True)
    col_s = _mix_rgba(nt, var_m, (0.43, 0.43, 0.34, 1.0), (0.64, 0.62, 0.52, 1.0))
    nt.links.new(col_s, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.84, 0.06
    for k_in, val in (("Sheen Weight", 0.12), ("Sheen Roughness", 0.72), ("Subsurface Weight", 0.06), ("Subsurface Scale", 0.0008)):
        if k_in in bsdf.inputs:
            bsdf.inputs[k_in].default_value = val

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.58, 0.00035
    nt.links.new(_math(nt, "MULTIPLY_ADD", wv.outputs["Fac"], 0.55, ns.outputs["Fac"]), bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.32
    pw = _math(nt, "POWER", lw.outputs["Fresnel"], 2.4, clamp=True)
    v = nt.nodes.new("ShaderNodeValue")
    v.name = v.label = "Glow_WrapFiber"
    v.outputs[0].default_value = 0.0
    bsdf.inputs["Emission Color"].default_value = (0.88, 0.80, 0.58, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", v.outputs[0], 0.03), pw), bsdf.inputs["Emission Strength"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    keyframe_fn(mat, "Glow_WrapFiber", keys)
    return mat


def make_cavity_fray_mat(root: Any) -> bpy.types.Material:
    """V6 shredded US currency cotton-linen paper tunnel: crisp 700-bill X-stripes + pale ivory-sage lips -> warm taupe groove."""
    mat, nt, out = _new_mat("Mat_Cavity_TornFray")
    vec = obj_vec(nt, root)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    wv_fine = nt.nodes.new("ShaderNodeTexWave")
    wv_fine.wave_type, wv_fine.bands_direction = "BANDS", "X"
    wv_fine.inputs["Scale"].default_value, wv_fine.inputs["Distortion"].default_value, wv_fine.inputs["Detail"].default_value = 620.0, 2.6, 5.0
    nt.links.new(vec, wv_fine.inputs["Vector"])

    wv_grp = nt.nodes.new("ShaderNodeTexWave")
    wv_grp.wave_type, wv_grp.bands_direction = "BANDS", "X"
    wv_grp.inputs["Scale"].default_value, wv_grp.inputs["Distortion"].default_value, wv_grp.inputs["Detail"].default_value = 225.0, 2.2, 4.0
    nt.links.new(vec, wv_grp.inputs["Vector"])

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 230.0, 12.0, 0.84
    nt.links.new(vec, ns.inputs["Vector"])

    w_mix = _math(nt, "MULTIPLY_ADD", wv_fine.outputs["Fac"], 0.58, _math(nt, "MULTIPLY", wv_grp.outputs["Fac"], 0.42))
    st_raw = _math(nt, "MULTIPLY_ADD", w_mix, 0.72, _math(nt, "MULTIPLY", ns.outputs["Fac"], 0.28))
    st_m = _mr(nt, st_raw, 0.22, 0.82, 0.0, 1.0, smooth=True)

    # Concave depth + centerline Z mask -> dark friction-scorch ONLY along deepest groove; lips stay pale currency ivory-sage!
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    depth_y = _mr(nt, sep.outputs["Y"], -0.0075, 0.0085, 0.0, 1.0, smooth=True)
    center_z = _mr(nt, _math(nt, "ABSOLUTE", sep.outputs["Z"]), 0.0165, 0.0030, 0.0, 1.0, smooth=True)
    groove_m = _math(nt, "MULTIPLY", depth_y, center_z, clamp=True)

    cm_lip = _mix_rgba(nt, st_m, (0.175, 0.195, 0.145, 1.0), (0.360, 0.390, 0.310, 1.0))
    cm_deep = _mix_rgba(nt, st_m, (0.052, 0.056, 0.046, 1.0), (0.128, 0.136, 0.112, 1.0))
    cm_all = _mix_rgba(nt, groove_m, cm_lip, cm_deep)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.only_local, ao.inputs["Distance"].default_value = True, 0.018
    nt.links.new(cm_all, ao.inputs["Color"])
    ao_r = _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.56, 1.00)
    scorch = _mr(nt, sep.outputs["X"], 0.000, 0.018, 0.45, 1.00, smooth=True)
    m_ao = _math(nt, "MULTIPLY", ao_r, scorch, clamp=True)
    nt.links.new(_mix_rgba(nt, 1.0, ao.outputs["Color"], m_ao, blend="MULTIPLY"), bsdf.inputs["Base Color"])

    nt.links.new(_mr(nt, ns.outputs["Fac"], 0.20, 0.80, 0.80, 0.92), bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.07
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.12

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.95, 0.0018
    nt.links.new(st_m, bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_entry_crater_fray_mat(root: Any) -> bpy.types.Material:
    """LOCKED 10/10 charred torn-paper entry crater material for `Hero_Front_EntryCrater_Full` (f<=258 bit-identical!)."""
    mat, nt, out = _new_mat("Mat_EntryCrater_TornFray")
    vec = obj_vec(nt, root)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 195.0, 10.0, 0.80
    nt.links.new(vec, ns.inputs["Vector"])
    nt.links.new(_mix_rgba(nt, ns.outputs["Fac"], (0.045, 0.048, 0.039, 1.0), (0.105, 0.110, 0.088, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.90, 0.08
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.85, 0.0020
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_entry_scorch_mat(root: Any) -> bpy.types.Material:
    """Crisp dark gunpowder/friction charcoal-brown scorched entry crater halo on Bill #1 (shadow bypass)."""
    mat, nt, out = _new_mat("Mat_Entry_ScorchRim")
    vec = obj_vec(nt, root)
    sep, comb = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    nt.links.new(sep.outputs["Y"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    rad = nt.nodes.new("ShaderNodeVectorMath")
    rad.operation = "LENGTH"
    nt.links.new(comb.outputs["Vector"], rad.inputs[0])

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 140.0, 8.0, 0.72
    nt.links.new(vec, ns.inputs["Vector"])
    ns_r = _mr(nt, ns.outputs["Fac"], 0.25, 0.78, 0.42, 1.0)
    fall = _mr(nt, rad.outputs["Value"], 0.010, 0.029, 0.94, 0.0, smooth=True)
    mul = _math(nt, "MULTIPLY", fall, ns_r, clamp=True)

    tr, bsdf, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_mix_rgba(nt, fall, (0.068, 0.044, 0.026, 1.0), (0.012, 0.010, 0.008, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.95, 0.05
    nt.links.new(mul, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def make_micro_lint_mat(root: Any) -> bpy.types.Material:
    """Muted dark sage-olive torn micro-shred flecks (localized strictly to cavity wake; ZERO puffy white dots!)."""
    mat, nt, out = _new_mat("Mat_Cotton_MicroLint")
    _ = obj_vec(nt, root)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.28, 0.30, 0.22, 1.0)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.94, 0.06
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.14
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat
