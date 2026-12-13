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
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled") if principled else None
    if bsdf is not None:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def set_bsdf(bsdf: Any, props: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, val in props:
        for nm in names:
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = val; break


def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    if scale is None:
        return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def noise(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.55, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec, ns.inputs["Vector"])
    return ns


def math_n(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = op, clamp
    if s0 is not None: nt.links.new(s0, m.inputs[0])
    elif v0 is not None: m.inputs[0].default_value = float(v0)
    if s1 is not None: nt.links.new(s1, m.inputs[1])
    elif v1 is not None: m.inputs[1].default_value = float(v1)
    return m.outputs["Value"]


def vmath(nt: Any, op: str, s0: Any = None, s1: Any = None, v1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = op
    if s0 is not None: nt.links.new(s0, vm.inputs[0])
    if s1 is not None: nt.links.new(s1, vm.inputs[1])
    elif v1 is not None: vm.inputs[1].default_value = v1
    if scale is not None and "Scale" in vm.inputs: vm.inputs["Scale"].default_value = float(scale)
    return vm


def map_r(nt: Any, sock: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_f(nt: Any, fac: float = 0.5, a: float = 0.0, b: float = 1.0) -> tuple[Any, Any, Any, Any]:
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "FLOAT"
    mx.inputs[0].default_value, mx.inputs[2].default_value, mx.inputs[3].default_value = float(fac), float(a), float(b)
    return mx.inputs[0], mx.inputs[2], mx.inputs[3], mx.outputs[0]


def mix_c(nt: Any, fac: float = 0.5, a: RGBA = (0.0, 0.0, 0.0, 1.0), b: RGBA = (1.0, 1.0, 1.0, 1.0), blend: str = "MIX") -> tuple[Any, Any, Any, Any]:
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type = "RGBA", blend
    mx.inputs[0].default_value, mx.inputs[6].default_value, mx.inputs[7].default_value = float(fac), a, b
    return mx.inputs[0], mx.inputs[6], mx.inputs[7], mx.outputs[2]


def transparent_shadow_bypass(nt: Any, out: Any, fac: Any, shader: Any, tr_rgba: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    """Mix `Transparent BSDF` with shader and bypass `LightPath.Is Shadow Ray` to pure white Transparent."""
    tr_v, m_v = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_v.inputs["Color"].default_value = tr_rgba
    nt.links.new(fac, m_v.inputs["Fac"]); nt.links.new(tr_v.outputs["BSDF"], m_v.inputs[1]); nt.links.new(shader, m_v.inputs[2])
    lp, tr_s, m_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_s.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], m_s.inputs["Fac"]); nt.links.new(m_v.outputs["Shader"], m_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], m_s.inputs[2])
    nt.links.new(m_s.outputs["Shader"], out.inputs["Surface"])


def build_scope_lens_emerald() -> bpy.types.Material:
    """High-clarity multi-coated emerald-tinted anti-reflective optical scope glass (`Is Shadow Ray` bypass)."""
    mat, nt, _, out = new_mat("Mat_Sniper_Scope_Lens_Emerald")
    bsdf, lw = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    f_c, _, _, ar_col = mix_c(nt, a=(0.015, 0.22, 0.12, 1.0), b=(0.04, 0.86, 0.56, 1.0))
    nt.links.new(math_n(nt, "POWER", s0=lw.outputs["Facing"], v1=1.45, clamp=True), f_c)
    nt.links.new(ar_col, bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Metallic",), 0.18), (("Roughness",), 0.012), (("IOR",), 1.54), (("Specular IOR Level", "Specular"), 1.0),
                    (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.008),
                    (("Emission Color", "Emission"), (0.04, 0.78, 0.48, 1.0))))
    nt.links.new(map_r(nt, lw.outputs["Facing"], 0.12, 0.95, 0.04, 0.38, "SMOOTHSTEP"), bsdf.inputs["Emission Strength"])
    transparent_shadow_bypass(nt, out, map_r(nt, lw.outputs["Facing"], 0.0, 1.0, 0.56, 0.96, "SMOOTHSTEP"), bsdf.outputs["BSDF"], tr_rgba=(0.14, 0.42, 0.28, 1.0))
    return mat


def _turb_2stage(nt: Any, o_vec: Any, warp_sc: float, warp_amp: float, lo_sc: float, hi_sc: float) -> tuple[Any, Any]:
    """Pure 2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi)."""
    warp_c = vmath(nt, "SUBTRACT", s0=noise(nt, o_vec, warp_sc, detail=5.0, rough=0.62).outputs["Color"], v1=(0.5, 0.5, 0.5)).outputs["Vector"]
    warped = vmath(nt, "ADD", s0=o_vec, s1=vmath(nt, "SCALE", s0=warp_c, scale=warp_amp).outputs["Vector"]).outputs["Vector"]
    turb_lo = noise(nt, warped, lo_sc, detail=8.0, rough=0.66, dist=1.50).outputs["Fac"]
    turb_hi = noise(nt, warped, hi_sc, detail=6.0, rough=0.62, dist=0.85).outputs["Fac"]
    _, t_a, t_b, turb_mix = mix_f(nt, fac=0.34)
    nt.links.new(turb_lo, t_a); nt.links.new(turb_hi, t_b)
    return turb_mix, map_r(nt, turb_mix, 0.25, 0.75, 0.0, 1.0, "SMOOTHSTEP")


def build_propellant_vol(hero: Any) -> bpy.types.Material:
    """2-stage organic 3D `Noise` blazing AgX molten amber-gold bore/chamber propellant pushing right behind bullet base."""
    mat, nt, _, out = new_mat("Mat_Sniper_Propellant_Vol")
    vol, g_sep = nt.nodes.new("ShaderNodeVolumePrincipled"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], g_sep.inputs["Vector"])
    # Radial distance strictly in YZ (0..0.5) so long bore columns stay blazing all the way to the bullet base (X -> 1.0)!
    dy, dz = math_n(nt, "SUBTRACT", s0=g_sep.outputs["Y"], v1=0.5), math_n(nt, "SUBTRACT", s0=g_sep.outputs["Z"], v1=0.5)
    rad = math_n(nt, "SQRT", s0=math_n(nt, "ADD", s0=math_n(nt, "MULTIPLY", s0=dy, s1=dy), s1=math_n(nt, "MULTIPLY", s0=dz, s1=dz)), clamp=True)
    ax_hot = math_n(nt, "MULTIPLY", s0=map_r(nt, g_sep.outputs["X"], 0.08, 0.92, 0.25, 1.0, "SMOOTHSTEP"),
                    s1=math_n(nt, "SUBTRACT", v0=1.0, s1=map_r(nt, g_sep.outputs["X"], 0.96, 1.00, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    turb_mix, turb_s = _turb_2stage(nt, obj_vec(nt, hero, (0.38, 1.85, 1.85)), 22.0, 0.055, 68.0, 160.0)
    r_out = math_n(nt, "SUBTRACT", v0=1.0, s1=map_r(nt, rad, 0.16, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    r_core = math_n(nt, "SUBTRACT", v0=1.0, s1=map_r(nt, rad, 0.04, 0.40, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    erode = math_n(nt, "MULTIPLY", s0=math_n(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.58)
    mask = map_r(nt, math_n(nt, "SUBTRACT", s0=math_n(nt, "MULTIPLY", s0=r_out, s1=ax_hot, clamp=True), s1=erode, clamp=True), 0.0, 0.46, 0.0, 1.0, "SMOOTHSTEP")
    f_d, _, _, d_pk = mix_f(nt, a=10.0, b=34.0)
    nt.links.new(turb_s, f_d); nt.links.new(math_n(nt, "MULTIPLY", s0=mask, s1=d_pk), vol.inputs["Density"])
    core_ax = math_n(nt, "MULTIPLY", s0=r_core, s1=ax_hot, clamp=True)
    f_sc, _, _, scat = mix_c(nt, a=(0.018, 0.015, 0.012, 1.0), b=(0.28, 0.14, 0.018, 1.0))
    nt.links.new(map_r(nt, core_ax, 0.15, 0.85, 0.0, 1.0, "SMOOTHSTEP"), f_sc)
    nt.links.new(scat, vol.inputs["Color"]); vol.inputs["Anisotropy"].default_value = 0.52
    flame_m = math_n(nt, "MULTIPLY", s0=core_ax, s1=map_r(nt, turb_mix, 0.22, 0.78, 0.25, 1.45, "SMOOTHSTEP"), clamp=True)
    nt.links.new(math_n(nt, "MULTIPLY", s0=flame_m, v1=72.0), vol.inputs["Emission Strength"])
    f_e1, _, _, em_mid = mix_c(nt, a=(1.0, 0.48, 0.015, 1.0), b=(1.0, 0.66, 0.026, 1.0))
    nt.links.new(map_r(nt, core_ax, 0.12, 0.72, 0.0, 1.0, "SMOOTHSTEP"), f_e1)
    f_e2, em2_a, _, em_hot = mix_c(nt, b=(1.0, 0.78, 0.048, 1.0))
    nt.links.new(map_r(nt, math_n(nt, "MULTIPLY", s0=flame_m, s1=turb_s, clamp=True), 0.35, 0.84, 0.0, 1.0, "SMOOTHSTEP"), f_e2)
    nt.links.new(em_mid, em2_a); nt.links.new(em_hot, vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _agx_amber_ramp3(nt: Any, hot_sock: Any) -> Any:
    """Strict 3-stop AgX molten amber-gold ramp `(1.0, 0.36, 0.008) -> (1.0, 0.68, 0.035) -> (1.0, 0.92, 0.35)`."""
    f1, _, _, mid = mix_c(nt, a=(1.0, 0.36, 0.008, 1.0), b=(1.0, 0.68, 0.035, 1.0))
    nt.links.new(map_r(nt, hot_sock, 0.08, 0.62, 0.0, 1.0, "SMOOTHSTEP"), f1)
    f2, m2_a, _, col = mix_c(nt, b=(1.0, 0.92, 0.35, 1.0))
    nt.links.new(map_r(nt, hot_sock, 0.56, 0.92, 0.0, 1.0, "SMOOTHSTEP"), f2)
    nt.links.new(mid, m2_a)
    return col


def build_muzzle_plume_vol(hero: Any) -> bpy.types.Material:
    """Pure zero-diffuse `Transparent + Emission` turbulent AgX amber-gold muzzle flame (ZERO VolumePrincipled!)."""
    mat, nt, _, out = new_mat("Mat_Sniper_Muzzle_Plume_Vol")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    u_ax = math_n(nt, "ABSOLUTE", s0=sep.outputs["Y"], clamp=True)
    ax_fade = math_n(nt, "MULTIPLY", s0=map_r(nt, u_ax, 0.0, 0.05, 0.28, 1.0, "SMOOTHSTEP"),
                     s1=math_n(nt, "POWER", s0=math_n(nt, "SUBTRACT", v0=1.0, s1=map_r(nt, u_ax, 0.12, 0.96, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), v1=1.35, clamp=True), clamp=True)
    turb_mix, turb_s = _turb_2stage(nt, obj_vec(nt, hero, (1.6, 0.72, 1.6)), 30.0, 0.072, 72.0, 180.0)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.44
    edge_soft = math_n(nt, "POWER", s0=math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=2.2, clamp=True)
    opac = math_n(nt, "MULTIPLY", s0=math_n(nt, "MULTIPLY", s0=edge_soft, s1=ax_fade, clamp=True), s1=map_r(nt, turb_mix, 0.34, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    opac = math_n(nt, "MULTIPLY", s0=opac, v1=0.68, clamp=True)
    hot = math_n(nt, "MULTIPLY", s0=math_n(nt, "SUBTRACT", v0=1.0, s1=map_r(nt, u_ax, 0.04, 0.68, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), s1=turb_s, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(_agx_amber_ramp3(nt, hot), em.inputs["Color"]); nt.links.new(map_r(nt, hot, 0.0, 1.0, 14.0, 22.0, "SMOOTHSTEP"), em.inputs["Strength"])
    transparent_shadow_bypass(nt, out, opac, em.outputs["Emission"])
    return mat


def build_muzzle_jet_core(hero: Any, name: str = "Mat_Sniper_Muzzle_Jet_Core", bore_mode: bool = False) -> bpy.types.Material:
    """Sharp zero-diffuse `Transparent + Emission` 2-stage organic Noise AgX amber-gold flame core (`Is Shadow Ray` bypass)."""
    mat, nt, _, out = new_mat(name)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    if bore_mode:
        nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
        ax = math_n(nt, "MULTIPLY", s0=map_r(nt, sep.outputs["X"], 0.04, 0.82, 0.12, 1.0, "SMOOTHSTEP"),
                    s1=math_n(nt, "SUBTRACT", v0=1.0, s1=map_r(nt, sep.outputs["X"], 0.94, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
        turb_mix, turb_s = _turb_2stage(nt, obj_vec(nt, hero, (0.30, 2.2, 2.2)), 26.0, 0.055, 72.0, 175.0)
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
        edge_soft = math_n(nt, "POWER", s0=math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.65, clamp=True)
        opac = math_n(nt, "MULTIPLY", s0=math_n(nt, "MULTIPLY", s0=edge_soft, s1=ax, clamp=True), s1=map_r(nt, turb_mix, 0.34, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
        f_c, _, _, col = mix_c(nt, a=(1.0, 0.44, 0.012, 1.0), b=(1.0, 0.75, 0.040, 1.0))
        nt.links.new(map_r(nt, math_n(nt, "MULTIPLY", s0=ax, s1=turb_s, clamp=True), 0.18, 0.82, 0.0, 1.0, "SMOOTHSTEP"), f_c)
        em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(col, em.inputs["Color"]); em.inputs["Strength"].default_value = 28.0
        transparent_shadow_bypass(nt, out, math_n(nt, "MULTIPLY", s0=opac, v1=0.78, clamp=True), em.outputs["Emission"])
        return mat
    nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    u_ax = math_n(nt, "ABSOLUTE", s0=sep.outputs["Y"], clamp=True)
    ax = math_n(nt, "MULTIPLY", s0=map_r(nt, u_ax, 0.0, 0.05, 0.32, 1.0, "SMOOTHSTEP"),
                s1=math_n(nt, "POWER", s0=math_n(nt, "SUBTRACT", v0=1.0, s1=map_r(nt, u_ax, 0.10, 0.94, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), v1=1.30, clamp=True), clamp=True)
    turb_mix, turb_s = _turb_2stage(nt, obj_vec(nt, hero, (1.8, 0.62, 1.8)), 34.0, 0.068, 76.0, 190.0)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.44
    edge_soft = math_n(nt, "POWER", s0=math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=2.2, clamp=True)
    opac = math_n(nt, "MULTIPLY", s0=math_n(nt, "MULTIPLY", s0=edge_soft, s1=ax, clamp=True), s1=map_r(nt, turb_mix, 0.30, 0.76, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    hot = math_n(nt, "MULTIPLY", s0=ax, s1=turb_s, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(_agx_amber_ramp3(nt, hot), em.inputs["Color"]); nt.links.new(map_r(nt, hot, 0.0, 1.0, 18.0, 28.0, "SMOOTHSTEP"), em.inputs["Strength"])
    transparent_shadow_bypass(nt, out, math_n(nt, "MULTIPLY", s0=opac, v1=0.78, clamp=True), em.outputs["Emission"])
    return mat


def build_powder_grain_hot(hero: Any) -> bpy.types.Material:
    """Scorching granular extruded stick gunpowder: dark graphite pellets -> pure incandescent amber-gold."""
    mat, nt, bsdf, _ = new_mat("Mat_Sniper_Powder_Grain_Hot", principled=True)
    o_vec = obj_vec(nt, hero)
    grain_n = noise(nt, o_vec, 180.0, detail=6.0, rough=0.65).outputs["Fac"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(o_vec, sep.inputs["Vector"])
    rear_heat = math_n(nt, "SUBTRACT", v0=1.0, s1=map_r(nt, sep.outputs["X"], -0.246, -0.182, 0.0, 0.70, "SMOOTHSTEP"), clamp=True)
    heat = math_n(nt, "MULTIPLY", s0=rear_heat, s1=map_r(nt, grain_n, 0.18, 0.82, 0.45, 1.25, "SMOOTHSTEP"), clamp=True)
    set_bsdf(bsdf, ((("Base Color",), (0.035, 0.032, 0.030, 1.0)), (("Metallic",), 0.18), (("Roughness",), 0.58)))
    f_c, _, _, em_col = mix_c(nt, a=(1.0, 0.48, 0.015, 1.0), b=(1.0, 0.74, 0.032, 1.0))
    nt.links.new(heat, f_c); nt.links.new(em_col, bsdf.inputs["Emission Color"])
    val = nt.nodes.new("ShaderNodeValue"); val.outputs[0].default_value = 0.0
    for f, strength in ((1, 0.0), (31, 0.0), (34, 6.5), (38, 22.0), (46, 34.0), (54, 32.0), (76, 16.0), (110, 3.0), (140, 0.0)):
        val.outputs[0].default_value = float(strength); val.outputs[0].keyframe_insert("default_value", frame=f)
    nt.links.new(math_n(nt, "MULTIPLY", s0=val.outputs[0], s1=heat), bsdf.inputs["Emission Strength"])
    return mat


def build_mach_diamond_core(hero: Any) -> bpy.types.Material:
    """Pure incandescent amber-gold chamber primer-flash jet shader (`VFX_Primer_Flash`, `Is Shadow Ray` bypass)."""
    mat, nt, _, out = new_mat("Mat_Sniper_Mach_Diamond_Core")
    turb = noise(nt, obj_vec(nt, hero, (55.0, 32.0, 55.0)), 6.0, detail=5.0, rough=0.58, dist=0.65).outputs["Fac"]
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.40
    core = math_n(nt, "POWER", s0=math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.25, clamp=True)
    f_c, _, _, col = mix_c(nt, a=(1.0, 0.48, 0.015, 1.0), b=(1.0, 0.74, 0.032, 1.0))
    nt.links.new(map_r(nt, core, 0.15, 0.88, 0.0, 1.0, "SMOOTHSTEP"), f_c)
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(col, em.inputs["Color"]); em.inputs["Strength"].default_value = 24.0
    opac = math_n(nt, "MULTIPLY", s0=map_r(nt, core, 0.05, 0.85, 0.0, 0.88, "SMOOTHSTEP"),
                  s1=map_r(nt, turb, 0.22, 0.82, 0.55, 1.0, "SMOOTHSTEP"), clamp=True)
    transparent_shadow_bypass(nt, out, opac, em.outputs["Emission"])
    return mat


def build_muzzle_sparks() -> bpy.types.Material:
    """Fast velocity-stretched incandescent amber-gold spark streaks (ZERO white bead blowout)."""
    mat, nt, _, out = new_mat("Mat_Sniper_Muzzle_Sparks")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.36
    core = math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True)
    f_c, _, _, col = mix_c(nt, a=(1.0, 0.48, 0.015, 1.0), b=(1.0, 0.86, 0.16, 1.0))
    nt.links.new(map_r(nt, core, 0.12, 0.88, 0.0, 1.0, "SMOOTHSTEP"), f_c)
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(col, em.inputs["Color"]); em.inputs["Strength"].default_value = 28.0
    transparent_shadow_bypass(nt, out, map_r(nt, core, 0.02, 0.72, 0.32, 0.98, "SMOOTHSTEP"), em.outputs["Emission"])
    return mat


def build_copper_glint_streak() -> bpy.types.Material:
    """Spinning metallic copper-gold specular glint streak arcs illustrating 150,000 RPM rotation in Beat 4."""
    mat, nt, _, out = new_mat("Mat_Sniper_Copper_Glint_Streak")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    soft = math_n(nt, "POWER", s0=math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.15, clamp=True)
    x_fade = math_n(nt, "MULTIPLY", s0=map_r(nt, sep.outputs["X"], 0.0, 0.28, 0.0, 1.0, "SMOOTHSTEP"),
                    s1=math_n(nt, "SUBTRACT", v0=1.0, s1=map_r(nt, sep.outputs["X"], 0.72, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    f_c, _, _, col = mix_c(nt, a=(1.0, 0.48, 0.12, 1.0), b=(1.0, 0.90, 0.54, 1.0))
    nt.links.new(soft, f_c)
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(col, em.inputs["Color"]); em.inputs["Strength"].default_value = 5.4
    opac = math_n(nt, "MULTIPLY", s0=map_r(nt, soft, 0.05, 0.92, 0.0, 0.72, "SMOOTHSTEP"),
                  s1=map_r(nt, x_fade, 0.0, 1.0, 0.30, 1.0, "SMOOTHSTEP"), clamp=True)
    transparent_shadow_bypass(nt, out, opac, em.outputs["Emission"])
    return mat


def build_slipstream_ribbon(hero: Any) -> bpy.types.Material:
    """Crisp translucent helical supersonic air-vortex vapor ribbon (`Is Shadow Ray` bypass, axial wake fade)."""
    mat, nt, _, out = new_mat("Mat_Sniper_Slipstream_Ribbon")
    wisps = noise(nt, obj_vec(nt, hero, (9.0, 48.0, 48.0)), 5.2, detail=6.0, rough=0.58, dist=1.25).outputs["Fac"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    axial_fade = map_r(nt, sep.outputs["X"], 0.02, 0.92, 0.12, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.38
    soft = math_n(nt, "POWER", s0=math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.40, clamp=True)
    opac = math_n(nt, "MULTIPLY", s0=math_n(nt, "MULTIPLY", s0=map_r(nt, soft, 0.08, 0.94, 0.02, 0.58, "SMOOTHSTEP"), s1=axial_fade, clamp=True),
                  s1=map_r(nt, wisps, 0.24, 0.80, 0.32, 1.0, "SMOOTHSTEP"), clamp=True)
    f_c, _, _, em_c = mix_c(nt, a=(0.60, 0.86, 1.0, 1.0), b=(1.0, 0.92, 0.74, 1.0))
    nt.links.new(map_r(nt, wisps, 0.32, 0.82, 0.0, 0.48, "SMOOTHSTEP"), f_c)
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(em_c, em.inputs["Color"]); em.inputs["Strength"].default_value = 1.65
    transparent_shadow_bypass(nt, out, opac, em.outputs["Emission"])
    return mat


def build_mach_shock_shimmer(hero: Any) -> bpy.types.Material:
    """Razor-sharp supersonic Mach bow-wave shimmer cone (crisp Fresnel rim, ZERO muddy grey dome)."""
    mat, nt, _, out = new_mat("Mat_Sniper_Mach_Shock_Shimmer")
    rip = noise(nt, obj_vec(nt, hero, (28.0, 64.0, 64.0)), 7.2, detail=5.0, rough=0.52, dist=0.65).outputs["Fac"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    env_x = math_n(nt, "MULTIPLY", s0=map_r(nt, sep.outputs["X"], 0.00, 0.20, 0.0, 1.0, "SMOOTHSTEP"),
                   s1=math_n(nt, "SUBTRACT", v0=1.0, s1=map_r(nt, sep.outputs["X"], 0.72, 1.00, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.24
    edge = math_n(nt, "POWER", s0=lw.outputs["Facing"], v1=2.75, clamp=True)
    opac = math_n(nt, "MULTIPLY", s0=math_n(nt, "MULTIPLY", s0=edge, s1=env_x, clamp=True),
                  s1=map_r(nt, rip, 0.18, 0.84, 0.45, 0.96, "SMOOTHSTEP"), clamp=True)
    opac = math_n(nt, "MULTIPLY", s0=opac, v1=0.76, clamp=True)
    f_c, _, _, col = mix_c(nt, a=(0.74, 0.92, 1.0, 1.0), b=(1.0, 0.88, 0.62, 1.0))
    nt.links.new(map_r(nt, rip, 0.28, 0.78, 0.0, 0.56, "SMOOTHSTEP"), f_c)
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(col, em.inputs["Color"]); em.inputs["Strength"].default_value = 2.95
    transparent_shadow_bypass(nt, out, opac, em.outputs["Emission"])
    return mat


def build_vfx_materials(hero: Any) -> dict[str, Any]:
    scope_em = build_scope_lens_emerald()
    return {
        "crystal_rifled_barrel": scope_em, "scope_lens_emerald": scope_em,
        "propellant_vol": build_propellant_vol(hero),
        "muzzle_plume_vol": build_muzzle_plume_vol(hero),
        "muzzle_jet_core": build_muzzle_jet_core(hero, "Mat_Sniper_Muzzle_Jet_Core", bore_mode=False),
        "bore_gas_streaks": build_muzzle_jet_core(hero, "Mat_Sniper_Bore_Gas_Streaks", bore_mode=True),
        "powder_grain_hot": build_powder_grain_hot(hero),
        "mach_diamond_core": build_mach_diamond_core(hero),
        "muzzle_sparks": build_muzzle_sparks(),
        "copper_glint_streak": build_copper_glint_streak(),
        "slipstream_ribbon": build_slipstream_ribbon(hero),
        "mach_shock_shimmer": build_mach_shock_shimmer(hero),
    }
