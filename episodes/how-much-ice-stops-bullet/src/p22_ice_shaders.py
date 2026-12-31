"""p22_ice_shaders.py — S3-22 Optical Crystal Arctic-Blue Ice, 3D Cleavage Shards, Granular Slush & Gunmetal (<= 270L)."""
from __future__ import annotations

from typing import Any, Sequence
import bpy  # type: ignore[import-not-found]


def _rgba(rgb: Sequence[float], s: float = 1.0) -> tuple[float, float, float, float]:
    return (
        min(1.0, max(0.0, float(rgb[0]) * s)),
        min(1.0, max(0.0, float(rgb[1]) * s)),
        min(1.0, max(0.0, float(rgb[2]) * s)),
        1.0,
    )


def _new_mat(name: str, ref_obj: Any = None) -> tuple[Any, Any, Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if ref_obj is not None:
        tc.object = ref_obj
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, out, bsdf, tc.outputs["Object"]


def _set(bsdf: Any, **vals: Any) -> None:
    for k, v in vals.items():
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def _noise(nt: Any, vec: Any, scale: float, detail: float = 5.0, rough: float = 0.55) -> Any:
    nd = nt.nodes.new("ShaderNodeTexNoise")
    nd.inputs["Scale"].default_value = float(scale)
    nd.inputs["Detail"].default_value = float(detail)
    nd.inputs["Roughness"].default_value = float(rough)
    nt.links.new(vec, nd.inputs["Vector"])
    return nd.outputs["Fac"]


def _vor(nt: Any, vec: Any, scale: float, feat: str = "F1") -> Any:
    nd = nt.nodes.new("ShaderNodeTexVoronoi")
    nd.feature = feat
    nd.inputs["Scale"].default_value = float(scale)
    nt.links.new(vec, nd.inputs["Vector"])
    return nd.outputs["Distance"]


def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange")
    nd.clamp = True
    if smooth:
        nd.interpolation_type = "SMOOTHSTEP"
    nd.inputs["From Min"].default_value = float(f0)
    nd.inputs["From Max"].default_value = float(f1)
    nd.inputs["To Min"].default_value = float(t0)
    nd.inputs["To Max"].default_value = float(t1)
    nt.links.new(val, nd.inputs["Value"])
    return nd.outputs["Result"]


def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath")
    nd.operation, nd.use_clamp = op, clamp
    if hasattr(a, "node"):
        nt.links.new(a, nd.inputs[0])
    else:
        nd.inputs[0].default_value = float(a)
    if b is not None:
        if hasattr(b, "node"):
            nt.links.new(b, nd.inputs[1])
        else:
            nd.inputs[1].default_value = float(b)
    return nd.outputs["Value"]


def _mix_flt(nt: Any, fac: Any, a: Any, b: Any) -> Any:
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.clamp_factor, mx.clamp_result = "FLOAT", True, True
    if hasattr(fac, "node"):
        nt.links.new(fac, mx.inputs[0])
    else:
        mx.inputs[0].default_value = float(fac)
    for idx, src in ((2, a), (3, b)):
        if hasattr(src, "node"):
            nt.links.new(src, mx.inputs[idx])
        else:
            mx.inputs[idx].default_value = float(src)
    return mx.outputs[0]


def _mix_rgb(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type, mx.clamp_factor, mx.clamp_result = "RGBA", blend, True, True
    if hasattr(fac, "node"):
        nt.links.new(fac, mx.inputs[0])
    else:
        mx.inputs[0].default_value = float(fac)
    for idx, src in ((6, a), (7, b)):
        if hasattr(src, "node"):
            nt.links.new(src, mx.inputs[idx])
        else:
            mx.inputs[idx].default_value = _rgba(src) if len(src) == 3 else tuple(src)
    return mx.outputs[2]


def _bump(nt: Any, height: Any, strength: float, dist: float, normal: Any = None) -> Any:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = float(strength)
    bp.inputs["Distance"].default_value = float(dist)
    nt.links.new(height, bp.inputs["Height"])
    if normal is not None:
        nt.links.new(normal, bp.inputs["Normal"])
    return bp.outputs["Normal"]


def _shadow_tir_bypass(nt: Any, out: Any, surf: Any, tint_rgb: Sequence[float], max_td: int = 12) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = _rgba(tint_rgb)
    fac = lp.outputs["Is Shadow Ray"]
    if max_td > 0:
        fac = _math(nt, "MAXIMUM", fac, _math(nt, "GREATER_THAN", lp.outputs["Transmission Depth"], float(max_td)), clamp=True)
    nt.links.new(fac, mx.inputs["Fac"])
    nt.links.new(surf, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])


def make_arctic_ice_mat(
    name: str, ref_obj: Any, *, density: float = 1.9, vol_rgb: Sequence[float] = (0.42, 0.84, 1.0),
) -> Any:
    """Ultra-clear optical crystal ice (IOR=1.309, Rough=0.006, Trans=0.995, clean VolumeAbsorption, ZERO milky fog)."""
    mat, nt, out, bsdf, vec = _new_mat(name, ref_obj)
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples, bev.inputs["Radius"].default_value = 4, 0.0012
    melt = _noise(nt, vec, 3.2, 2.0, 0.42)
    nt.links.new(_bump(nt, melt, 0.004, 0.00020, normal=bev.outputs["Normal"]), bsdf.inputs["Normal"])
    _set(
        bsdf,
        **{
            "Base Color": (0.985, 0.997, 1.0, 1.0), "Metallic": 0.0, "Roughness": 0.006, "IOR": 1.309,
            "Transmission Weight": 0.995, "Specular IOR Level": 0.48, "Coat Weight": 0.0, "Diffuse Roughness": 0.02,
        },
    )
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value, va.inputs["Density"].default_value = _rgba(vol_rgb), float(density)
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    _shadow_tir_bypass(nt, out, bsdf.outputs["BSDF"], (0.82, 0.95, 1.0), max_td=14)
    return mat


def make_cutaway_deep_ice_mat(name: str, ref_obj: Any) -> Any:
    """Zero-veil optical crystal cutaway ice (Trans=1.0, Rough=0.005, IOR=1.309, Spec=0.5, pure VolAbs=0.65, ZERO scatter)."""
    mat, nt, out, bsdf, _vec = _new_mat(name, ref_obj)
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples, bev.inputs["Radius"].default_value = 4, 0.0010
    nt.links.new(bev.outputs["Normal"], bsdf.inputs["Normal"])
    _set(
        bsdf,
        **{
            "Base Color": (0.95, 0.99, 1.0, 1.0), "Metallic": 0.0, "Roughness": 0.005, "IOR": 1.309,
            "Transmission Weight": 1.0, "Specular IOR Level": 0.5, "Coat Weight": 0.0, "Diffuse Roughness": 0.0,
        },
    )
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value, va.inputs["Density"].default_value = (0.45, 0.85, 1.0, 1.0), 0.65
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    _shadow_tir_bypass(nt, out, bsdf.outputs["BSDF"], (0.90, 0.97, 1.0), max_td=14)
    return mat


def make_glass_crack_fresnel_mat(name: str, ref_obj: Any) -> Any:
    """Translucent glass-crack Fresnel cleavage shader (Transparent + Glass IOR=1.31/Rough=0.06, clamp(LW.Fresnel*0.65,0,0.62))."""
    mat, nt, out, bsdf, vec = _new_mat(name, ref_obj)
    nt.nodes.remove(bsdf)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.95, 0.99, 1.0, 1.0)
    gl = nt.nodes.new("ShaderNodeBsdfGlass")
    gl.inputs["Color"].default_value = (0.90, 0.97, 1.0, 1.0)
    gl.inputs["Roughness"].default_value = 0.06
    gl.inputs["IOR"].default_value = 1.31
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples, bev.inputs["Radius"].default_value = 3, 0.00030
    facet = _mix_flt(nt, 0.55, _vor(nt, vec, 165.0, "F1"), _noise(nt, vec, 95.0, 4.0, 0.54))
    nt.links.new(_bump(nt, facet, 0.16, 0.00026, normal=bev.outputs["Normal"]), gl.inputs["Normal"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.50
    clmp = nt.nodes.new("ShaderNodeClamp")
    clmp.inputs["Min"].default_value, clmp.inputs["Max"].default_value = 0.0, 0.62
    nt.links.new(_math(nt, "MULTIPLY", lw.outputs["Fresnel"], 0.65), clmp.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(clmp.outputs["Result"], mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mx.inputs[2])
    _shadow_tir_bypass(nt, out, mx.outputs["Shader"], (0.95, 0.99, 1.0), max_td=10)
    return mat


def make_crystal_cleavage_mat(name: str, ref_obj: Any) -> Any:
    """Glossy translucent refractive ice-crack plane (Rough=0.02, Trans=0.92, grazing crystal glint, ZERO chalk-white paper)."""
    mat, nt, out, bsdf, vec = _new_mat(name, ref_obj)
    fr = nt.nodes.new("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.34
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples, bev.inputs["Radius"].default_value = 3, 0.00035
    facet = _mix_flt(nt, 0.55, _vor(nt, vec, 145.0, "F1"), _noise(nt, vec, 85.0, 4.0, 0.54))
    nt.links.new(_bump(nt, facet, 0.22, 0.00032, normal=bev.outputs["Normal"]), bsdf.inputs["Normal"])
    _set(
        bsdf,
        **{
            "Base Color": (0.92, 0.98, 1.0, 1.0), "Metallic": 0.0, "Roughness": 0.02, "IOR": 1.309,
            "Transmission Weight": 0.92, "Specular IOR Level": 0.65, "Coat Weight": 0.14, "Coat Roughness": 0.015,
            "Emission Strength": 0.0,
        },
    )
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.86, 0.96, 1.0, 1.0), 0.02
    nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, gl.inputs["Normal"])
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_mr(nt, fr.outputs["Fac"], 0.18, 0.92, 0.03, 0.34), mx.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mx.inputs[2])
    _shadow_tir_bypass(nt, out, mx.outputs["Shader"], (0.90, 0.97, 1.0), max_td=10)
    return mat


def make_slab6_bore_mat(name: str, ref_obj: Any) -> Any:
    """Translucent fractured-ice ballistic bore channel for Block 1 (glossy cracked glass cavitation, ZERO chalk-white ribbon)."""
    mat, nt, out, bsdf, vec = _new_mat(name, ref_obj)
    v_f1, v_ed = _vor(nt, vec, 230.0, "F1"), _vor(nt, vec, 145.0, "DISTANCE_TO_EDGE")
    nt.links.new(_mr(nt, v_f1, 0.08, 0.82, 0.02, 0.14), bsdf.inputs["Roughness"])
    nt.links.new(_bump(nt, _mix_flt(nt, 0.50, v_f1, v_ed), 0.52, 0.0014), bsdf.inputs["Normal"])
    _set(
        bsdf,
        **{
            "Base Color": (0.86, 0.95, 1.0, 1.0), "Metallic": 0.0, "IOR": 1.309, "Transmission Weight": 0.78,
            "Specular IOR Level": 0.65, "Coat Weight": 0.22, "Coat Roughness": 0.02, "Emission Strength": 0.0,
        },
    )
    _shadow_tir_bypass(nt, out, bsdf.outputs["BSDF"], (0.84, 0.94, 1.0), max_td=8)
    return mat


def make_snowplug_mat(name: str, ref_obj: Any) -> Any:
    """High-frequency crystalline crushed-ice slush (3-tier Voronoi grit, facet glitter, deep AO crevices — ZERO toothpaste!)."""
    mat, nt, _out, bsdf, vec = _new_mat(name, ref_obj)
    n_mac, n_gr = _noise(nt, vec, 58.0, 6.0, 0.68), _noise(nt, vec, 520.0, 7.0, 0.76)
    v_chip, v_ed, v_glit = _vor(nt, vec, 420.0, "F1"), _vor(nt, vec, 310.0, "DISTANCE_TO_EDGE"), _vor(nt, vec, 960.0, "F1")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 12, True, 0.014
    crushed = _mix_flt(nt, 0.48, _mix_flt(nt, 0.55, v_chip, v_ed), n_mac)
    base = _mix_rgb(nt, crushed, (0.24, 0.48, 0.68), (0.76, 0.87, 0.94))
    nt.links.new(_mix_rgb(nt, 1.0, base, _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.22, 1.0), blend="MULTIPLY"), bsdf.inputs["Base Color"])
    nt.links.new(_mr(nt, _mix_flt(nt, 0.65, v_glit, n_gr), 0.04, 0.42, 0.03, 0.78), bsdf.inputs["Roughness"])
    nt.links.new(_mr(nt, v_glit, 0.0, 0.26, 0.78, 0.10), bsdf.inputs["Coat Weight"])
    nt.links.new(_mr(nt, v_ed, 0.0, 0.24, 0.08, 0.34), bsdf.inputs["Transmission Weight"])
    h_mix = _mix_flt(nt, 0.42, _mix_flt(nt, 0.52, v_chip, v_ed), _mix_flt(nt, 0.55, v_glit, n_gr))
    nt.links.new(_bump(nt, h_mix, 0.82, 0.0024), bsdf.inputs["Normal"])
    bsdf.subsurface_method = "RANDOM_WALK"
    _set(
        bsdf,
        **{
            "Metallic": 0.0, "IOR": 1.309, "Diffuse Roughness": 0.86, "Specular IOR Level": 0.58,
            "Subsurface Weight": 0.14, "Subsurface Scale": 0.0020, "Subsurface Radius": (0.36, 0.74, 1.0),
            "Subsurface IOR": 1.309, "Subsurface Anisotropy": 0.45, "Coat Roughness": 0.025,
        },
    )
    return mat


def make_dark_gunmetal_mat(
    name: str, rgb: Sequence[float] = (0.032, 0.036, 0.044), *, metallic: float = 0.92, rough: float = 0.34, aniso: float = 0.45, ref_obj: Any = None,
) -> Any:
    """Dark brushed gunmetal/cryo steel (wired Tangent, Gabor micro-grain, AO crevices, zero white glare blowout)."""
    mat, nt, _out, bsdf, vec = _new_mat(name, ref_obj)
    n_oil = _noise(nt, vec, 14.0, 4.0, 0.54)
    try:
        gb = nt.nodes.new("ShaderNodeTexGabor")
        if hasattr(gb, "gabor_type"):
            gb.gabor_type = "3D"
        nt.links.new(vec, gb.inputs["Vector"])
        for k, v in (("Scale", 145.0), ("Frequency", 2.2), ("Anisotropy", 0.92)):
            if k in gb.inputs:
                gb.inputs[k].default_value = v
        grain = gb.outputs["Value"] if "Value" in gb.outputs else gb.outputs[0]
    except Exception:
        grain = _noise(nt, vec, 145.0, 5.0, 0.58)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.022
    base = _mix_rgb(nt, grain, _rgba(rgb, 0.86), _rgba(rgb, 1.14))
    nt.links.new(_mix_rgb(nt, 1.0, base, _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.42, 1.0), blend="MULTIPLY"), bsdf.inputs["Base Color"])
    r_lo, r_hi = max(0.16, float(rough) - 0.04), min(0.68, float(rough) + 0.06)
    nt.links.new(_mr(nt, _mix_flt(nt, 0.40, n_oil, grain), 0.18, 0.82, r_lo, r_hi), bsdf.inputs["Roughness"])
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples, bev.inputs["Radius"].default_value = 4, 0.0010
    nt.links.new(_bump(nt, grain, 0.055, 0.00016, normal=bev.outputs["Normal"]), bsdf.inputs["Normal"])
    tan = nt.nodes.new("ShaderNodeTangent")
    tan.direction_type, tan.axis = "RADIAL", "Z"
    if "Tangent" in bsdf.inputs:
        nt.links.new(tan.outputs["Tangent"], bsdf.inputs["Tangent"])
    _set(bsdf, **{"Metallic": float(metallic), "Specular IOR Level": 0.48, "Anisotropic": float(aniso), "Coat Weight": 0.0})
    return mat


def make_emissive_mat(name: str, rgb: tuple[float, float, float], strength: float) -> Any:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if mat.node_tree is None: mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (*rgb, 1.0), float(strength)
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_frost_mist_mat(name: str, ref_obj: Any) -> Any:
    """Delicate feathered local-space ballistic cryo frost-vapor mist (zero opaque cloud blobs, shadow bypass)."""
    mat, nt, out, bsdf, vec = _new_mat(name, ref_obj)
    n = nt.nodes.new
    geo, vdt, tr, lp, mx1, mx2 = (
        n("ShaderNodeNewGeometry"), n("ShaderNodeVectorMath"), n("ShaderNodeBsdfTransparent"),
        n("ShaderNodeLightPath"), n("ShaderNodeMixShader"), n("ShaderNodeMixShader"),
    )
    vdt.operation = "DOT_PRODUCT"
    _set(bsdf, **{"Base Color": (0.76, 0.91, 1.0, 1.0), "Roughness": 0.85, "Emission Strength": 0.0})
    nt.links.new(geo.outputs["Normal"], vdt.inputs[0]); nt.links.new(geo.outputs["Incoming"], vdt.inputs[1])
    edge = _math(nt, "POWER", _math(nt, "ABSOLUTE", vdt.outputs["Value"]), 2.6)
    dens = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", edge, _mr(nt, _noise(nt, vec, 12.5, 5.0), 0.42, 0.84, 0.0, 1.0, smooth=False)), 0.085)
    nt.links.new(dens, mx1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx1.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]); nt.links.new(mx1.outputs["Shader"], mx2.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx2.inputs[2]); nt.links.new(mx2.outputs["Shader"], out.inputs["Surface"])
    return mat
