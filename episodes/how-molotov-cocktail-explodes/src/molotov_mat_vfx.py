"""molotov_mat_vfx.py — Blender 5.3 Node Helpers & AgX Molten Fire/Vapor/Glass Shaders (Ep #21, <= 350 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

# Strict AgX Molten Fire Palette (saturated molten orange-amber-gold, ZERO pastel peach-cream blowout!)
FIRE_CRIMSON_EDGE: RGBA = (0.76, 0.06, 0.001, 1.0)
FIRE_DEEP_ORANGE: RGBA = (1.0, 0.22, 0.004, 1.0)
FIRE_MOLTEN_ORANGE: RGBA = (1.0, 0.45, 0.012, 1.0)
FIRE_AMBER_CORE: RGBA = (1.0, 0.72, 0.040, 1.0)
SOOT_VOLCANIC: RGBA = (0.012, 0.011, 0.010, 1.0)
VAPOR_AMBER_WARM: RGBA = (1.0, 0.58, 0.09, 1.0)
VAPOR_MIST_TINT: RGBA = (1.0, 0.66, 0.16, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots: return None
    for k in keys:
        if local_roots.get(k) is not None: return local_roots[k]
    return local_roots.get("env") or next((v for v in local_roots.values() if v is not None), None)

def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes, nt = True, mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled: return mat, nt, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out

def set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, val in specs:
        for nm in names:
            if nm in bsdf.inputs and hasattr(bsdf.inputs[nm], "default_value"):
                dv = bsdf.inputs[nm].default_value
                bsdf.inputs[nm].default_value = float(val[0]) if (isinstance(val, tuple) and not hasattr(dv, "__len__")) else val
                break

def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None: tc.object = local_root
    if scale is None: return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]

def noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns

def math_n(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None: nt.links.new(s, m.inputs[idx])
        elif v is not None: m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]

def vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None: nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None: vm.inputs[1].default_value = vec1
    if scale is not None: vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector"]

def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]

def mix_n(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None, blend: str = "MIX") -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
    if dtype == "RGBA" and blend != "MIX": mx.blend_type = blend
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, mx.inputs[0])
    if a_sock is not None: nt.links.new(a_sock, mx.inputs[ia])
    if b_sock is not None: nt.links.new(b_sock, mx.inputs[ib])
    return mx.outputs[io]

def ramp(nt: Any, fac_sock: Any, stops: tuple[tuple[float, RGBA], ...]) -> Any:
    cr = nt.nodes.new("ShaderNodeValToRGB"); elems = cr.color_ramp.elements
    while len(elems) > 2: elems.remove(elems[-1])
    elems[0].position, elems[0].color = stops[0]; elems[1].position, elems[1].color = stops[-1]
    for pos, col in stops[1:-1]: elems.new(pos).color = col
    nt.links.new(fac_sock, cr.inputs["Fac"])
    return cr.outputs["Color"]

def val_node(nt: Any, name: str, default: float) -> Any:
    v = nt.nodes.new("ShaderNodeValue"); v.name, v.label, v.outputs[0].default_value = name, name, float(default)
    return v.outputs[0]

def shadow_bypass(nt: Any, shader_sock: Any, out_node: Any) -> Any:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(shader_sock, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out_node.inputs["Surface"])
    return mx

def _alpha_mix_out(nt: Any, shader_sock: Any, alpha_sock: Any, out_node: Any) -> None:
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_sock, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(shader_sock, mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out_node)

def fresnel_feather(nt: Any, power: float = 2.1) -> Any:
    """Exact `abs(dot(N, I))^power` grazing rolloff dissolving volumetric shell silhouettes to alpha=0."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    return math_n(nt, "POWER", dot_ni, v1=float(power), clamp=True)

def warped_noise(nt: Any, vec_sock: Any, phase_sock: Any, s1: float, s2: float, warp_amp: float = 0.42, rise_z: float = 0.85) -> Any:
    """Two-stage domain-warped 3D organic Noise (ZERO Voronoi giraffe patterns)."""
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(math_n(nt, "MULTIPLY", phase_sock, v1=-rise_z), comb.inputs["Z"])
    v_anim = vmath(nt, "ADD", vec_sock, comb.outputs["Vector"])
    n1 = noise(nt, v_anim, s1, detail=5.0, rough=0.58)
    w_vec = vmath(nt, "SCALE", vmath(nt, "ADD", n1.outputs["Color"], vec1=(-0.5, -0.5, -0.5)), scale=warp_amp)
    return noise(nt, vmath(nt, "ADD", v_anim, w_vec), s2, detail=8.0, rough=0.62).outputs["Fac"]


def _build_wick_flame(root: Any, name: str = "Mat_Wick_Flame", *, tumbling: bool = False) -> Any:
    """Turbulent multi-tongue flame (`tumbling=True`: rich AgX molten amber-orange + tiny blue root, ZERO white-cyan dart!)."""
    mat, nt, out = new_mat(name)
    vec = obj_vec(nt, root)
    phase, gain = val_node(nt, "Flame_Phase", 0.0), val_node(nt, "Flame_Gain", 1.0)
    turb = warped_noise(nt, vec, phase, s1=8.5, s2=22.0, warp_amp=0.82, rise_z=4.2)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs["Vector"])
    z_jit = math_n(nt, "ADD", sep.outputs["Z"], map_range(nt, turb, 0.0, 1.0, -0.018, 0.018))
    blue_zone = map_range(nt, z_jit, -0.022 if tumbling else -0.024, 0.002 if tumbling else 0.020, 0.68 if tumbling else 1.0, 0.0, "SMOOTHSTEP")
    tip_fade = map_range(nt, z_jit, 0.036, 0.155, 1.0, 0.0, "SMOOTHSTEP")
    feather = fresnel_feather(nt, power=2.25)
    heat = math_n(nt, "ADD", math_n(nt, "MULTIPLY", feather, v1=0.42), math_n(nt, "MULTIPLY", turb, v1=0.60), clamp=True)
    w_stops = (
        ((0.20, (0.82, 0.08, 0.002, 1.0)), (0.48, (1.0, 0.36, 0.008, 1.0)), (0.78, (1.0, 0.62, 0.028, 1.0)), (0.95, (1.0, 0.74, 0.065, 1.0)))
        if tumbling else
        ((0.18, FIRE_CRIMSON_EDGE), (0.46, (1.0, 0.34, 0.006, 1.0)), (0.78, (1.0, 0.64, 0.025, 1.0)), (0.95, (1.0, 0.86, 0.24, 1.0)))
    )
    warm_col = ramp(nt, heat, w_stops)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", blue_zone, (1.0, 0.36, 0.008, 1.0), (0.05, 0.56, 1.0, 1.0), a_sock=warm_col), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", map_range(nt, heat, 0.18, 0.94, 2.6 if tumbling else 3.0, 7.6 if tumbling else 9.6), mix_n(nt, "FLOAT", blue_zone, 1.0, 0.72 if tumbling else 0.85)), gain), em.inputs["Strength"])
    wisp_cut = map_range(nt, math_n(nt, "ADD", math_n(nt, "MULTIPLY", turb, v1=0.76), math_n(nt, "MULTIPLY", tip_fade, v1=0.44)), 0.50, 0.86, 0.0, 1.0, "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", wisp_cut, math_n(nt, "MULTIPLY", feather, map_range(nt, z_jit, -0.026, 0.004, 0.24, 0.68, "SMOOTHSTEP")), clamp=True)
    _alpha_mix_out(nt, em.outputs["Emission"], alpha, out)
    return mat

def _build_wick_soot_curl(root: Any) -> Any:
    mat, nt, bsdf, out = new_mat("Mat_Wick_Soot_Curl", principled=True)
    turb = warped_noise(nt, obj_vec(nt, root, (7.0, 7.0, 5.5)), val_node(nt, "Flame_Phase", 0.0), s1=2.4, s2=5.8, warp_amp=0.45, rise_z=1.5)
    feather = fresnel_feather(nt, power=2.0)
    set_bsdf(bsdf, ((("Base Color",), SOOT_VOLCANIC), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.02)))
    _alpha_mix_out(nt, bsdf.outputs["BSDF"], math_n(nt, "MULTIPLY", map_range(nt, turb, 0.36, 0.80, 0.0, 0.34, "SMOOTHSTEP"), feather, clamp=True), out)
    return mat

def _build_headspace_vapor(root: Any, name: str = "Mat_Headspace_Vapor", pearlescent: bool = False) -> Any:
    """Delicate feathered rising vapor inside bottle shoulder (`0300`) or ultra-soft gossamer wick shimmer (`0620`, max alpha <=0.19)."""
    mat, nt, out = new_mat(name)
    phase, dens = val_node(nt, "Vapor_Phase", 0.0), val_node(nt, "Vapor_Density", 0.86)
    p_raw = obj_vec(nt, root)
    sc3 = (32.0, 32.0, 18.0) if pearlescent else (24.0, 24.0, 14.0)
    turb = warped_noise(nt, obj_vec(nt, root, sc3), phase, s1=2.8, s2=7.8, warp_amp=0.72, rise_z=1.85)
    feather = fresnel_feather(nt, power=(3.15 if pearlescent else 2.45))
    em = nt.nodes.new("ShaderNodeEmission")
    stops = (
        ((0.35, (0.86, 0.82, 0.74, 1.0)), (0.68, (0.98, 0.86, 0.62, 1.0)), (0.92, (1.0, 0.92, 0.76, 1.0)))
        if pearlescent
        else ((0.22, (0.85, 0.34, 0.02, 1.0)), (0.56, VAPOR_AMBER_WARM), (0.88, (1.0, 0.76, 0.24, 1.0)))
    )
    nt.links.new(ramp(nt, turb, stops), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, turb, 0.36 if pearlescent else 0.26, 0.88, 0.32 if pearlescent else 0.70, 0.92 if pearlescent else 2.05), dens), em.inputs["Strength"])
    wisp_a = map_range(nt, turb, 0.48 if pearlescent else 0.36, 0.86 if pearlescent else 0.80, 0.0, 0.19 if pearlescent else 0.36, "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", wisp_a, feather), dens, clamp=True)
    if pearlescent:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(p_raw, sep.inputs["Vector"])
        z_env = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], 0.304, 0.332, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], 0.356, 0.388, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
        alpha = math_n(nt, "MULTIPLY", alpha, z_env, clamp=True)
    _alpha_mix_out(nt, em.outputs["Emission"], alpha, out)
    return mat

def _build_transmissive_mat(
    name: str, base_rgba: RGBA, abs_rgba: RGBA, abs_dens: float, rough: float,
    ior: float = 1.52, trans: float = 0.96, tir_mix: float = 0.0, rim_glint: float = 0.0,
) -> Any:
    """Refractive emerald glass shard / glossy translucent amber gasoline (`VolumeAbsorption`, crisp specular rim, ZERO matte brown)."""
    mat, nt, bsdf, out = new_mat(name, principled=True)
    set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Roughness",), rough), (("IOR",), ior),
                    (("Transmission Weight", "Transmission"), trans), (("Specular IOR Level", "Specular"), 1.0),
                    (("Coat Weight",), 1.0), (("Coat Roughness",), 0.006), (("Emission Strength",), 0.0)))
    if rim_glint > 0.0:
        lw_r = nt.nodes.new("ShaderNodeLayerWeight"); lw_r.inputs["Blend"].default_value = 0.24
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.78, 0.32, 1.0)
        nt.links.new(map_range(nt, lw_r.outputs["Fresnel"], 0.56, 0.95, 0.0, rim_glint, "SMOOTHSTEP"), bsdf.inputs["Emission Strength"])
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value, va.inputs["Density"].default_value = abs_rgba, abs_dens
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    if tir_mix > 0.0:
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.28
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = base_rgba
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(map_range(nt, lw.outputs["Facing"], 0.0, 0.78, tir_mix, 0.0, "SMOOTHSTEP"), mx.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
        shadow_bypass(nt, mx.outputs["Shader"], out)
    else:
        shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat

def _build_flash_core(
    root: Any, name: str = "Mat_Flash_Ignition_Core", gain_name: str = "Flash_Gain",
    phase_name: str = "Flash_Phase", *, hot_core: bool = False,
) -> Any:
    """AgX scorching incandescent core (`hot_core=True`: 1368 golden-white Emission 14-21 heart; 1485 fireball_core untouched!)."""
    mat, nt, out = new_mat(name)
    phase, gain = val_node(nt, phase_name, 0.0), val_node(nt, gain_name, 1.0)
    turb = warped_noise(nt, obj_vec(nt, root, (2.3, 2.3, 1.9)), phase, s1=2.6, s2=6.8, warp_amp=0.68, rise_z=1.45)
    feather = fresnel_feather(nt, power=(2.65 if hot_core else 2.25))
    heat = math_n(nt, "ADD", math_n(nt, "MULTIPLY", feather, v1=0.46 if hot_core else 0.42), math_n(nt, "MULTIPLY", turb, v1=0.54 if hot_core else 0.58), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    stops = (
        ((0.24, (0.85, 0.08, 0.002, 1.0)), (0.50, (1.0, 0.34, 0.008, 1.0)), (0.74, (1.0, 0.58, 0.024, 1.0)), (0.90, (1.0, 0.78, 0.18, 1.0)))
        if hot_core
        else ((0.20, FIRE_CRIMSON_EDGE), (0.48, FIRE_DEEP_ORANGE), (0.74, FIRE_MOLTEN_ORANGE), (0.94, FIRE_AMBER_CORE))
    )
    nt.links.new(ramp(nt, heat, stops), em.inputs["Color"])
    em_lo, em_hi = (9.0, 21.0) if hot_core else (4.8, 9.6)
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, heat, 0.24 if hot_core else 0.22, 0.96, em_lo, em_hi), gain), em.inputs["Strength"])
    alpha = math_n(nt, "MULTIPLY", map_range(nt, turb, 0.36 if hot_core else 0.30, 0.82 if hot_core else 0.80, 0.0, 0.74 if hot_core else 0.62, "SMOOTHSTEP"), math_n(nt, "MULTIPLY", feather, map_range(nt, gain, 0.0, 0.22, 0.0, 1.0, "SMOOTHSTEP")), clamp=True)
    _alpha_mix_out(nt, em.outputs["Emission"], alpha, out)
    return mat

def _soot_mix(nt: Any, em_sock: Any, heat_sock: Any, lo: float, hi: float, soot_cap: float) -> Any:
    soot_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    soot_c = (0.005, 0.004, 0.004, 1.0) if soot_cap >= 0.97 else SOOT_VOLCANIC
    set_bsdf(soot_bsdf, ((("Base Color",), soot_c), (("Roughness",), 0.98), (("Specular IOR Level", "Specular"), 0.01)))
    m_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(map_range(nt, heat_sock, lo, hi, soot_cap, 0.0, "SMOOTHSTEP"), m_s.inputs["Fac"])
    nt.links.new(em_sock, m_s.inputs[1]); nt.links.new(soot_bsdf.outputs["BSDF"], m_s.inputs[2])
    return m_s.outputs["Shader"]

def _build_soot_fire_shell(root: Any, name: str, phase_nm: str, gain_nm: str, scale3: VEC3, s1: float, s2: float,
                           em_lo: float, em_hi: float, soot_lo: float, soot_hi: float, soot_cap: float, alpha_hi: float,
                           *, z_cool_on: bool = False, gain_alpha_ramp: bool = True) -> Any:
    """AgX saturated molten orange-amber-gold fire carved with dark soot crevices (soot_cut ~0.44, ZERO peach blowout!)."""
    mat, nt, out = new_mat(name)
    phase, gain = val_node(nt, phase_nm, 0.0), val_node(nt, gain_nm, 1.0 if gain_nm != "Wall_Burn_Gain" else 0.0)
    turb = warped_noise(nt, obj_vec(nt, root, scale3), phase, s1=s1, s2=s2, warp_amp=(0.86 if soot_cap >= 0.97 else 0.76), rise_z=1.80)
    feather = fresnel_feather(nt, power=2.20)
    heat = math_n(nt, "ADD", math_n(nt, "MULTIPLY", turb, v1=0.68), math_n(nt, "MULTIPLY", feather, v1=0.32), clamp=True)
    if z_cool_on:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, root), sep.inputs["Vector"])
        heat = math_n(nt, "ADD", heat, map_range(nt, sep.outputs["Z"], -0.10, 1.25, 0.04, -0.24, "SMOOTHSTEP"), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    f_stops = (
        ((soot_lo, (0.85, 0.08, 0.002, 1.0)), (0.62, (1.0, 0.24, 0.004, 1.0)), (0.78, (1.0, 0.34, 0.008, 1.0)), (0.95, (1.0, 0.76, 0.16, 1.0)))
        if soot_cap >= 0.97 else
        ((soot_lo, FIRE_CRIMSON_EDGE), (0.56, FIRE_DEEP_ORANGE), (0.76, FIRE_MOLTEN_ORANGE), (0.94, FIRE_AMBER_CORE))
    )
    nt.links.new(ramp(nt, heat, f_stops), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, heat, soot_lo, 0.96, em_lo, em_hi), gain), em.inputs["Strength"])
    sh = _soot_mix(nt, em.outputs["Emission"], heat, soot_lo, soot_hi, soot_cap)
    erode = math_n(nt, "MULTIPLY", map_range(nt, turb, 0.30 if soot_cap >= 0.97 else 0.28, 0.76 if soot_cap >= 0.97 else 0.78, 0.0, alpha_hi, "SMOOTHSTEP"), feather, clamp=True)
    g_env = map_range(nt, gain, 0.0, 0.21, 0.0, 1.0, "SMOOTHSTEP") if gain_alpha_ramp else gain
    _alpha_mix_out(nt, sh, math_n(nt, "MULTIPLY", erode, g_env, clamp=True), out)
    return mat

def _build_fireball_soot(root: Any) -> Any:
    """Billowing optically dense black petroleum smoke rising above 1368/1485 fireballs with deep crimson-orange underlight."""
    mat, nt, out = new_mat("Mat_Fireball_Soot_Plume")
    phase, op = val_node(nt, "Soot_Phase", 0.0), val_node(nt, "Soot_Opacity", 0.92)
    turb = warped_noise(nt, obj_vec(nt, root, (1.45, 1.45, 1.15)), phase, s1=2.2, s2=6.2, warp_amp=0.72, rise_z=1.65)
    feather = fresnel_feather(nt, power=1.9)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    under = map_range(nt, vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], vec1=(0.0, 0.0, -1.0)), 0.12, 0.88, 0.0, 1.0, "SMOOTHSTEP")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), SOOT_VOLCANIC), (("Roughness",), 0.97), (("Specular IOR Level", "Specular"), 0.01),
                    (("Emission Color", "Emission"), FIRE_CRIMSON_EDGE)))
    nt.links.new(math_n(nt, "MULTIPLY", under, map_range(nt, turb, 0.52, 0.92, 0.04, 0.72, "SMOOTHSTEP")), bsdf.inputs["Emission Strength"])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", map_range(nt, turb, 0.22, 0.70, 0.0, 0.90, "SMOOTHSTEP"), feather), op, clamp=True)
    _alpha_mix_out(nt, bsdf.outputs["BSDF"], alpha, out)
    return mat

def _build_flaming_fuel_drop() -> Any:
    mat, nt, bsdf, out = new_mat("Mat_Flaming_Fuel_Drop", principled=True)
    set_bsdf(bsdf, ((("Base Color",), FIRE_DEEP_ORANGE), (("Roughness",), 0.08), (("Coat Weight",), 0.85),
                    (("Emission Color", "Emission"), FIRE_MOLTEN_ORANGE), (("Emission Strength",), 6.2)))
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat

def _build_ember_spark(name: str = "Mat_Ember_Spark", rgb: RGBA = (1.0, 0.44, 0.012, 1.0), strength: float = 9.5) -> Any:
    mat, nt, out = new_mat(name)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = rgb, strength
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat

def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    import molotov_mat_vfx_ext as MVE

    r_w, r_b = pick_root(local_roots, "wick", "bottle"), pick_root(local_roots, "bottle", "vapor")
    r_vc, r_fb, r_im = pick_root(local_roots, "vapor_cloud", "impact"), pick_root(local_roots, "fireball", "impact"), pick_root(local_roots, "impact", "wall")
    return {
        "wick_flame": _build_wick_flame(r_w),
        "tumbling_wick_flame": MVE.build_tumbling_wick_flame_mat(r_w),
        "wick_soot_curl": _build_wick_soot_curl(r_w),
        "headspace_vapor": _build_headspace_vapor(r_b),
        "wick_vapor_wisps": _build_headspace_vapor(r_b, "Mat_Wick_Vapor_Wisps", pearlescent=True),
        "fuel_mist_droplet": _build_transmissive_mat(
            "Mat_Fuel_Mist_Droplet", (1.0, 0.88, 0.48, 1.0), (1.0, 0.52, 0.06, 1.0), 8.5, 0.022, 1.44, 0.94, tir_mix=0.0, rim_glint=0.62,
        ),
        "fuel_splash_liquid": _build_transmissive_mat(
            "Mat_Fuel_Splash_Liquid", (0.98, 0.86, 0.46, 1.0), (0.98, 0.56, 0.08, 1.0), 5.4, 0.030, 1.44, 0.96, tir_mix=0.0, rim_glint=0.0,
        ),
        "vapor_cloud": MVE.build_localized_vapor_cloud_mat(r_vc),
        "vapor_wisp_tendril": MVE.build_vapor_wisp_tendril_mat(r_vc),
        "flash_core": MVE.build_flash_ignition_core_mat(r_vc),
        "flash_tendrils": MVE.build_flash_ignition_tendrils_mat(r_vc),
        "flash_soot_wrap": MVE.build_flash_soot_wrap_mat(r_vc),
        "fireball": _build_soot_fire_shell(r_fb, "Mat_Molotov_Fireball", "Fire_Phase", "Fire_Emission", (1.85, 1.85, 1.40), 2.6, 7.8, 3.4, 8.2, 0.42, 0.56, 0.96, 0.82, z_cool_on=True),
        "fireball_core": _build_flash_core(r_fb, "Mat_Molotov_Fireball_Core", "Fire_Emission", "Fire_Phase", hot_core=False),
        "fireball_soot": _build_fireball_soot(r_fb), "flaming_fuel_drop": _build_flaming_fuel_drop(),
        "wall_fire_rivulet": _build_soot_fire_shell(r_im, "Mat_Wall_Fire_Rivulet", "Fire_Phase", "Wall_Burn_Gain", (2.10, 2.10, 1.55), 2.6, 7.4, 3.0, 7.4, 0.34, 0.48, 0.86, 0.78, gain_alpha_ramp=False),
        "ember_spark": _build_ember_spark(),
        "flight_ember_spark": _build_ember_spark("Mat_Flight_Ember_Spark", (1.0, 0.80, 0.28, 1.0), 22.0),
        "tumble_ember_spark": _build_ember_spark("Mat_Tumble_Ember_Spark", (1.0, 0.45, 0.010, 1.0), 34.0),
        "glass_shard_body": _build_transmissive_mat("Mat_Glass_Shard_Body", (0.78, 0.96, 0.80, 1.0), (0.12, 0.68, 0.20, 1.0), 36.0, 0.012, 1.52, 0.98),
        "glass_shard_edge": _build_transmissive_mat("Mat_Glass_Shard_Edge", (0.86, 0.98, 0.88, 1.0), (0.16, 0.74, 0.24, 1.0), 42.0, 0.020, 1.52, 0.96),
    }
