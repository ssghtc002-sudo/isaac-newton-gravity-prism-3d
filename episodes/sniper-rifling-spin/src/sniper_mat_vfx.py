"""sniper_mat_vfx.py — Episode #3 (`sniper-rifling-spin`) Optical Glass, AgX Fire & Supersonic VFX Shaders.

Blender 5.3.0 Cycles safe: `ShaderNodeMix` indices (`[2]/[3]` FLOAT, `[6]/[7]` RGBA -> `[2]`),
local-space `TexCoord.Object`, `Is Shadow Ray` bypass on all glass/VFX, ZERO Voronoi on fire/plasma.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def new_mat(name: str, principled: bool = False) -> tuple[bpy.types.Material, Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled") if principled else None
    if bsdf is not None:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def set_bsdf(bsdf: Any, props: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, val in props:
        for nm in names:
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = val
                break


def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    if scale is None:
        return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def noise(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.55, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec, ns.inputs["Vector"])
    return ns


def math_n(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    if s0 is not None:
        nt.links.new(s0, m.inputs[0])
    elif v0 is not None:
        m.inputs[0].default_value = float(v0)
    if s1 is not None:
        nt.links.new(s1, m.inputs[1])
    elif v1 is not None:
        m.inputs[1].default_value = float(v1)
    return m.outputs["Value"]


def vmath(nt: Any, op: str, s0: Any = None, s1: Any = None, v1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = op
    if s0 is not None:
        nt.links.new(s0, vm.inputs[0])
    if s1 is not None:
        nt.links.new(s1, vm.inputs[1])
    elif v1 is not None:
        vm.inputs[1].default_value = v1
    if scale is not None and "Scale" in vm.inputs:
        vm.inputs["Scale"].default_value = float(scale)
    return vm


def map_r(nt: Any, sock: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_f(nt: Any, fac: float = 0.5, a: float = 0.0, b: float = 1.0) -> tuple[Any, Any, Any, Any]:
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "FLOAT"
    mx.inputs[0].default_value, mx.inputs[2].default_value, mx.inputs[3].default_value = float(fac), float(a), float(b)
    return mx.inputs[0], mx.inputs[2], mx.inputs[3], mx.outputs[0]


def mix_c(nt: Any, fac: float = 0.5, a: RGBA = (0.0, 0.0, 0.0, 1.0), b: RGBA = (1.0, 1.0, 1.0, 1.0), blend: str = "MIX") -> tuple[Any, Any, Any, Any]:
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", blend
    mx.inputs[0].default_value, mx.inputs[6].default_value, mx.inputs[7].default_value = float(fac), a, b
    return mx.inputs[0], mx.inputs[6], mx.inputs[7], mx.outputs[2]


def transparent_shadow_bypass(nt: Any, out: Any, fac: Any, shader: Any, tr_rgba: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    """Mix `Transparent BSDF` with shader and bypass `LightPath.Is Shadow Ray` to pure white Transparent."""
    tr_v, m_v = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_v.inputs["Color"].default_value = tr_rgba
    nt.links.new(fac, m_v.inputs["Fac"])
    nt.links.new(tr_v.outputs["BSDF"], m_v.inputs[1])
    nt.links.new(shader, m_v.inputs[2])
    lp, tr_s, m_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_s.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], m_s.inputs["Fac"])
    nt.links.new(m_v.outputs["Shader"], m_s.inputs[1])
    nt.links.new(tr_s.outputs["BSDF"], m_s.inputs[2])
    nt.links.new(m_s.outputs["Shader"], out.inputs["Surface"])


def build_crystal_rifled_barrel() -> bpy.types.Material:
    """Ultra-clear optical sapphire cutaway barrel (`Is Shadow Ray` bypass, crisp Fresnel rim, zero milky haze)."""
    mat, nt, _, out = new_mat("Mat_Sniper_Crystal_Rifled_Barrel")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, (
        (("Base Color",), (0.09, 0.28, 0.84, 1.0)),
        (("Roughness",), 0.022),
        (("IOR",), 1.76),
        (("Specular IOR Level", "Specular"), 0.92),
        (("Coat Weight", "Clearcoat"), 1.0),
        (("Coat Roughness", "Clearcoat Roughness"), 0.015),
    ))
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.24
    edge = map_r(nt, math_n(nt, "POWER", s0=lw.outputs["Facing"], v1=2.55, clamp=True), 0.0, 1.0, 0.018, 0.42)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    fac = math_n(nt, "MULTIPLY", s0=edge, s1=map_r(nt, geom.outputs["Backfacing"], 0.0, 1.0, 1.0, 0.14), clamp=True)
    transparent_shadow_bypass(nt, out, fac, bsdf.outputs["BSDF"], tr_rgba=(0.88, 0.94, 1.0, 1.0))
    return mat


def build_scope_lens_emerald() -> bpy.types.Material:
    """High-clarity multi-coated emerald-tinted anti-reflective optical scope glass (`Is Shadow Ray` bypass)."""
    mat, nt, _, out = new_mat("Mat_Sniper_Scope_Lens_Emerald")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    # Multi-layer AR coating shifts from deep emerald interior to luminous cyan-emerald grazing glint
    f_c, _, _, ar_col = mix_c(nt, a=(0.015, 0.22, 0.12, 1.0), b=(0.04, 0.86, 0.56, 1.0))
    nt.links.new(math_n(nt, "POWER", s0=lw.outputs["Facing"], v1=1.45, clamp=True), f_c)
    nt.links.new(ar_col, bsdf.inputs["Base Color"])
    set_bsdf(bsdf, (
        (("Metallic",), 0.18),
        (("Roughness",), 0.012),
        (("IOR",), 1.54),
        (("Specular IOR Level", "Specular"), 1.0),
        (("Coat Weight", "Clearcoat"), 1.0),
        (("Coat Roughness", "Clearcoat Roughness"), 0.008),
        (("Emission Color", "Emission"), (0.04, 0.78, 0.48, 1.0)),
    ))
    nt.links.new(map_r(nt, lw.outputs["Facing"], 0.12, 0.95, 0.04, 0.38, "SMOOTHSTEP"), bsdf.inputs["Emission Strength"])
    fac = map_r(nt, lw.outputs["Facing"], 0.0, 1.0, 0.56, 0.96, "SMOOTHSTEP")
    transparent_shadow_bypass(nt, out, fac, bsdf.outputs["BSDF"], tr_rgba=(0.14, 0.42, 0.28, 1.0))
    return mat


def build_propellant_vol(hero: Any) -> bpy.types.Material:
    """Pure 2-stage domain-warped organic 3D `Noise` AgX molten amber-gold fire + dark volcanic gunpowder soot."""
    mat, nt, _, out = new_mat("Mat_Sniper_Propellant_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    o_vec = obj_vec(nt, hero)
    sub_g = vmath(nt, "SUBTRACT", s0=nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], v1=(0.5, 0.5, 0.5)).outputs["Vector"]
    dist = vmath(nt, "LENGTH", s0=vmath(nt, "MULTIPLY", s0=sub_g, v1=(0.82, 1.0, 1.0)).outputs["Vector"]).outputs["Value"]

    # 2-stage organic 3D domain-warped Noise turbulence (ZERO Voronoi webs, ZERO pink tint!)
    warp_c = vmath(nt, "SUBTRACT", s0=noise(nt, o_vec, 26.0, detail=5.0, rough=0.60).outputs["Color"], v1=(0.5, 0.5, 0.5)).outputs["Vector"]
    warped = vmath(nt, "ADD", s0=o_vec, s1=vmath(nt, "SCALE", s0=warp_c, scale=0.052).outputs["Vector"]).outputs["Vector"]
    turb = noise(nt, warped, 74.0, detail=9.0, rough=0.68, dist=1.55).outputs["Fac"]
    fine_t = noise(nt, warped, 165.0, detail=6.0, rough=0.62, dist=0.85).outputs["Fac"]
    _, t_a, t_b, turb_mix = mix_f(nt, fac=0.30)
    nt.links.new(turb, t_a)
    nt.links.new(fine_t, t_b)
    turb_s = map_r(nt, turb_mix, 0.28, 0.74, 0.0, 1.0, "SMOOTHSTEP")

    outer_r = math_n(nt, "SUBTRACT", v0=1.0, s1=map_r(nt, dist, 0.14, 0.46, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core_r = math_n(nt, "SUBTRACT", v0=1.0, s1=map_r(nt, dist, 0.05, 0.34, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    erode = math_n(nt, "MULTIPLY", s0=math_n(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.72)
    mask = map_r(nt, math_n(nt, "SUBTRACT", s0=outer_r, s1=erode, clamp=True), 0.0, 0.56, 0.0, 1.0, "SMOOTHSTEP")

    # Low wispy dark-soot density (18..62) so daylight NEVER turns the blast into opaque peach cotton balls!
    f_d, _, _, d_pk = mix_f(nt, a=18.0, b=62.0)
    nt.links.new(turb_s, f_d)
    nt.links.new(math_n(nt, "MULTIPLY", s0=mask, s1=d_pk), vol.inputs["Density"])
    # Deep volcanic charcoal gunpowder soot (soot_cut ~0.40) around blazing core
    f_sc, _, _, scat = mix_c(nt, a=(0.018, 0.016, 0.015, 1.0), b=(0.24, 0.085, 0.010, 1.0))
    nt.links.new(map_r(nt, core_r, 0.25, 0.85, 0.0, 1.0, "SMOOTHSTEP"), f_sc)
    nt.links.new(scat, vol.inputs["Color"])
    vol.inputs["Anisotropy"].default_value = 0.55

    # Roaring AgX-calibrated molten amber-gold -> white-gold core emission (cuts cleanly through Alpine daylight)
    flame_mask = math_n(nt, "MULTIPLY", s0=math_n(nt, "POWER", s0=core_r, v1=1.22, clamp=True),
                        s1=map_r(nt, turb_mix, 0.26, 0.76, 0.18, 1.35, "SMOOTHSTEP"), clamp=True)
    nt.links.new(math_n(nt, "MULTIPLY", s0=flame_mask, v1=72.0), vol.inputs["Emission Strength"])
    f_e1, _, _, em_mid = mix_c(nt, a=(1.0, 0.34, 0.006, 1.0), b=(1.0, 0.68, 0.032, 1.0))
    nt.links.new(map_r(nt, core_r, 0.15, 0.72, 0.0, 1.0, "SMOOTHSTEP"), f_e1)
    f_e2, em2_a, _, em_hot = mix_c(nt, b=(1.0, 0.86, 0.26, 1.0))
    nt.links.new(map_r(nt, math_n(nt, "MULTIPLY", s0=core_r, s1=turb_s, clamp=True), 0.45, 0.88, 0.0, 1.0, "SMOOTHSTEP"), f_e2)
    nt.links.new(em_mid, em2_a)
    nt.links.new(em_hot, vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_muzzle_sparks() -> bpy.types.Material:
    """Incandescent hot gunpowder embers/sparks streaking cleanly from muzzle brake side ports."""
    mat, nt, _, out = new_mat("Mat_Sniper_Muzzle_Sparks")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.68, 0.09, 1.0)
    em.inputs["Strength"].default_value = 34.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def build_slipstream_ribbon(hero: Any) -> bpy.types.Material:
    """Crisp translucent helical supersonic air-vortex vapor ribbon (`Is Shadow Ray` bypass, axial wake fade)."""
    mat, nt, _, out = new_mat("Mat_Sniper_Slipstream_Ribbon")
    wisps = noise(nt, obj_vec(nt, hero, (9.0, 48.0, 48.0)), 5.2, detail=6.0, rough=0.58, dist=1.25).outputs["Fac"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    # Generated.X runs 0 (far tail) -> 1 (bullet boat-tail): crispest near bullet, wispy tail dissipation
    axial_fade = map_r(nt, sep.outputs["X"], 0.02, 0.92, 0.12, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38
    soft = math_n(nt, "POWER", s0=math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.40, clamp=True)
    opac = math_n(nt, "MULTIPLY",
                  s0=math_n(nt, "MULTIPLY", s0=map_r(nt, soft, 0.08, 0.94, 0.02, 0.56, "SMOOTHSTEP"), s1=axial_fade, clamp=True),
                  s1=map_r(nt, wisps, 0.24, 0.80, 0.32, 1.0, "SMOOTHSTEP"), clamp=True)
    # Sunlit icy-silver / subtle cyan condensation sheen
    f_c, _, _, em_c = mix_c(nt, a=(0.56, 0.84, 1.0, 1.0), b=(1.0, 0.94, 0.82, 1.0))
    nt.links.new(map_r(nt, wisps, 0.35, 0.85, 0.0, 0.42, "SMOOTHSTEP"), f_c)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em_c, em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.45
    transparent_shadow_bypass(nt, out, opac, em.outputs["Emission"])
    return mat


def build_mach_shock_shimmer(hero: Any) -> bpy.types.Material:
    """Translucent supersonic Mach shockwave cone & shimmer ring (feathered Fresnel, ZERO plastic dome)."""
    mat, nt, _, out = new_mat("Mat_Sniper_Mach_Shock_Shimmer")
    rip = noise(nt, obj_vec(nt, hero, (22.0, 52.0, 52.0)), 6.0, detail=5.0, rough=0.55, dist=0.75).outputs["Fac"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    # Feather both leading & trailing ends smoothly along X so no hard geometric rim ever appears
    fade_l = map_r(nt, sep.outputs["X"], 0.00, 0.24, 0.0, 1.0, "SMOOTHSTEP")
    fade_t = math_n(nt, "SUBTRACT", v0=1.0, s1=map_r(nt, sep.outputs["X"], 0.70, 1.00, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    env_x = math_n(nt, "MULTIPLY", s0=fade_l, s1=fade_t, clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    # Sharp grazing Mach air-compression Fresnel highlight (nearly invisible face-on, luminous on rim)
    edge = math_n(nt, "POWER", s0=lw.outputs["Facing"], v1=2.15, clamp=True)
    opac = math_n(nt, "MULTIPLY", s0=math_n(nt, "MULTIPLY", s0=edge, s1=env_x, clamp=True),
                  s1=map_r(nt, rip, 0.20, 0.82, 0.35, 0.88, "SMOOTHSTEP"), clamp=True)
    opac = math_n(nt, "MULTIPLY", s0=opac, v1=0.62, clamp=True)
    f_c, _, _, col = mix_c(nt, a=(0.76, 0.90, 1.0, 1.0), b=(1.0, 0.88, 0.66, 1.0))
    nt.links.new(map_r(nt, rip, 0.30, 0.80, 0.0, 0.50, "SMOOTHSTEP"), f_c)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"])
    em.inputs["Strength"].default_value = 2.15
    transparent_shadow_bypass(nt, out, opac, em.outputs["Emission"])
    return mat


def build_vfx_materials(hero: Any) -> dict[str, Any]:
    return {
        "crystal_rifled_barrel": build_crystal_rifled_barrel(),
        "scope_lens_emerald": build_scope_lens_emerald(),
        "propellant_vol": build_propellant_vol(hero),
        "muzzle_sparks": build_muzzle_sparks(),
        "slipstream_ribbon": build_slipstream_ribbon(hero),
        "mach_shock_shimmer": build_mach_shock_shimmer(hero),
    }
