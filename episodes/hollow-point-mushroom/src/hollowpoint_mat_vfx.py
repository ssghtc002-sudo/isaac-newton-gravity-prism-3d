"""hollowpoint_mat_vfx.py — V19 AgX Action VFX & YouTube-Safe Translucent X-Ray Torso Shaders (<= 290 lines).

Blender 5.3 safe: `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA), ZERO Voronoi,
100% local-space `TexCoord(object=hero)`, mandatory `Is Shadow Ray -> Transparent BSDF` bypass.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

VEC3 = tuple[float, float, float]


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled:
        return mat, nt, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = value
                break


def obj_vec(nt: Any, hero: Any, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if hero is not None:
        tc.object = hero
    vec = tc.outputs["Object"]
    if scale is None:
        return vec
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"])
    return mp.outputs["Vector"]


def noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.55, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns


def math_n(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None:
            nt.links.new(s, m.inputs[idx])
        elif v is not None:
            m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]


def vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None:
        nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None:
        vm.inputs[1].default_value = vec1
    if scale is not None:
        vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op == "LENGTH" else "Vector"]


def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_n(nt: Any, dtype: str, fac_sock: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    nt.links.new(fac_sock, mx.inputs[0])
    if a_sock is not None:
        nt.links.new(a_sock, mx.inputs[ia])
    if b_sock is not None:
        nt.links.new(b_sock, mx.inputs[ib])
    return mx.outputs[io]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def shadow_bypass(nt: Any, shader_sock: Any, out: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (shader_sock, mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)


def domain_warped_noise(nt: Any, vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.64, dist: float = 1.45) -> Any:
    n1 = noise(nt, vec, s1, detail=4.0, rough=0.55, dist=0.70).outputs["Color"]
    warp = vmath(nt, "ADD", vec, s1=vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return noise(nt, warp, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _build_xray_tissue_core(hero: Any) -> bpy.types.Material:
    """100% YouTube-safe luminous translucent sapphire-amber ballistic/anatomical torso chamber (fast Fresnel + Transparent)."""
    mat, nt, out = new_mat("Mat_HP_XRay_Tissue_Core")
    turb = domain_warped_noise(nt, obj_vec(nt, hero), 12.0, 0.025, 28.0, detail=5.0, rough=0.52, dist=0.8)
    lw, geom = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeNewGeometry")
    lw.inputs["Blend"].default_value = 0.34
    fres = math_n(nt, "POWER", lw.outputs["Facing"], v1=2.0, clamp=True)
    tint = mix_n(nt, "RGBA", map_range(nt, turb, 0.25, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.08, 0.46, 0.94, 1.0), (1.0, 0.56, 0.12, 1.0))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(tint, em.inputs["Color"])
    nt.links.new(map_range(nt, fres, 0.0, 1.0, 0.25, 1.65), em.inputs["Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(mix_n(nt, "RGBA", fres, (0.90, 0.95, 1.0, 1.0), (0.55, 0.78, 0.98, 1.0)), tr.inputs["Color"])
    fac = math_n(nt, "MULTIPLY", map_range(nt, fres, 0.0, 1.0, 0.06, 0.42), map_range(nt, geom.outputs["Backfacing"], 0.0, 1.0, 1.0, 0.30), clamp=True)
    mx = nt.nodes.new("ShaderNodeMixShader")
    for src, dst in ((fac, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_xray_bone(hero: Any) -> bpy.types.Material:
    """Clean luminous white-ivory / medical-blue X-ray rib & spine silhouette (100% YouTube-safe)."""
    mat, nt, out = new_mat("Mat_HP_XRay_Bone")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    fres = math_n(nt, "POWER", lw.outputs["Facing"], v1=1.7, clamp=True)
    tr, em = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission")
    tr.inputs["Color"].default_value = (0.94, 0.97, 1.0, 1.0)
    nt.links.new(mix_n(nt, "RGBA", fres, (0.76, 0.88, 1.0, 1.0), (1.0, 0.98, 0.93, 1.0)), em.inputs["Color"])
    nt.links.new(map_range(nt, fres, 0.0, 1.0, 0.35, 1.55), em.inputs["Strength"])
    mx = nt.nodes.new("ShaderNodeMixShader")
    for src, dst in ((map_range(nt, fres, 0.0, 1.0, 0.14, 0.58), mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_cavity_wall_glass(hero: Any) -> bpy.types.Material:
    """Sleek glossy-Fresnel stretch-cavity wall (`Facing^2.4`, cyan-amber caustic rim, fast transparent bypass)."""
    mat, nt, out = new_mat("Mat_HP_Cavity_Wall_Glass")
    turb = domain_warped_noise(nt, obj_vec(nt, hero, (0.7, 2.2, 2.2)), 24.0, 0.014, 62.0, detail=6.0, rough=0.58, dist=1.1)
    rim_col = mix_n(nt, "RGBA", map_range(nt, turb, 0.25, 0.75, 0.0, 1.0, "SMOOTHSTEP"), (0.18, 0.88, 1.0, 1.0), (1.0, 0.62, 0.14, 1.0))
    lw, geom = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeNewGeometry")
    lw.inputs["Blend"].default_value = 0.30
    fres = math_n(nt, "POWER", lw.outputs["Facing"], v1=2.4, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(rim_col, em.inputs["Color"])
    nt.links.new(map_range(nt, fres, 0.0, 1.0, 0.35, 2.85), em.inputs["Strength"])
    edge_fac = math_n(nt, "MULTIPLY", map_range(nt, fres, 0.0, 1.0, 0.05, 0.56), map_range(nt, geom.outputs["Backfacing"], 0.0, 1.0, 1.0, 0.35), clamp=True)
    tr_clear, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_clear.inputs["Color"].default_value = (0.98, 0.99, 1.0, 1.0)
    for src, dst in ((edge_fac, mx.inputs["Fac"]), (tr_clear.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_hydraulic_jet_vol(hero: Any) -> bpy.types.Material:
    """Fast razor-sharp luminous translucent amber-cyan hydraulic pressure ribbons (zero slow volume marching)."""
    mat, nt, out = new_mat("Mat_HP_Hydraulic_Jet_Vol")
    turb = domain_warped_noise(nt, obj_vec(nt, hero), 38.0, 0.015, 86.0, detail=7.0, rough=0.62, dist=1.45)
    turb_s = map_range(nt, turb, 0.24, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    core = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.25, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", turb_s, (0.18, 0.86, 1.0, 1.0), (1.0, 0.64, 0.14, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", core, map_range(nt, turb_s, 0.0, 1.0, 2.2, 6.8)), em.inputs["Strength"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    vis = math_n(nt, "MULTIPLY", core, map_range(nt, turb_s, 0.0, 1.0, 0.30, 0.85), clamp=True)
    for src, dst in ((vis, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_agx_flash_mat(name: str, val_name: str, hero: Any, c_outer: tuple[float, float, float, float], c_inner: tuple[float, float, float, float], noise_scale: float = 36.0) -> bpy.types.Material:
    """AgX-calibrated organic molten amber-gold / white-gold energy flash (ZERO Voronoi, shadow bypass)."""
    mat, nt, out = new_mat(name)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.label, val.outputs[0].default_value = val_name, val_name, 0.0
    turb = domain_warped_noise(nt, obj_vec(nt, hero), noise_scale, 0.016, noise_scale * 2.2, detail=7.0, rough=0.65, dist=1.60)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    core = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.9, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", math_n(nt, "POWER", core, v1=2.4, clamp=True), c_outer, c_inner), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", val.outputs[0], math_n(nt, "MULTIPLY", core, map_range(nt, turb, 0.25, 0.82, 0.45, 1.35, "SMOOTHSTEP"))), em.inputs["Strength"])
    vis = math_n(nt, "MULTIPLY", map_range(nt, val.outputs[0], 0.0, 0.25, 0.0, 1.0, "SMOOTHSTEP"), math_n(nt, "MULTIPLY", core, map_range(nt, turb, 0.28, 0.82, 0.35, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((vis, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def build_vfx_materials(hero: Any) -> dict[str, Any]:
    """Build all YouTube-safe X-ray torso & organic AgX action VFX materials."""
    return {
        "xray_tissue_core": _build_xray_tissue_core(hero),
        "xray_bone": _build_xray_bone(hero),
        "cavity_wall_glass": _build_cavity_wall_glass(hero),
        "hydraulic_jet_vol": _build_hydraulic_jet_vol(hero),
        "muzzle_flash": _build_agx_flash_mat(
            "Mat_HP_Muzzle_Flash", "MuzzleStrength", hero,
            (1.0, 0.30, 0.005, 1.0), (1.0, 0.68, 0.08, 1.0), noise_scale=38.0,
        ),
        "cavitation_flash": _build_agx_flash_mat(
            "Mat_HP_Cavitation_Flash", "FlashStrength", hero,
            (1.0, 0.46, 0.03, 1.0), (1.0, 0.88, 0.48, 1.0), noise_scale=46.0,
        ),
        "impact_shock_ring": _build_agx_flash_mat(
            "Mat_HP_Impact_Shock_Ring", "ImpactStrength", hero,
            (1.0, 0.58, 0.08, 1.0), (1.0, 0.94, 0.72, 1.0), noise_scale=52.0,
        ),
    }
