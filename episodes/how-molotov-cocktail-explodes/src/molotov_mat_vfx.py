"""molotov_mat_vfx.py — Blender 5.3 Node Helpers & AgX Shadow-Bypassed VFX Shaders (Ep #21, <= 350 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

WICK_BLUE_BASE: RGBA = (0.15, 0.45, 1.0, 1.0)
FIRE_DEEP_ORANGE: RGBA = (1.0, 0.24, 0.004, 1.0)
FIRE_AMBER_RICH: RGBA = (1.0, 0.36, 0.008, 1.0)
FIRE_AMBER_GOLD: RGBA = (1.0, 0.68, 0.035, 1.0)
FIRE_WHITE_GOLD: RGBA = (1.0, 0.88, 0.240, 1.0)
SOOT_VOLCANIC: RGBA = (0.014, 0.012, 0.011, 1.0)
VAPOR_AMBER_WARM: RGBA = (0.98, 0.62, 0.12, 1.0)
VAPOR_MIST_TINT: RGBA = (0.82, 0.72, 0.54, 1.0)
O2_SAPPHIRE: RGBA = (0.08, 0.48, 1.0, 1.0)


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

def warped_noise(nt: Any, vec_sock: Any, phase_sock: Any, s1: float, s2: float, warp_amp: float = 0.42, rise_z: float = 0.85) -> Any:
    """Two-stage domain-warped 3D organic Noise (ZERO Voronoi giraffe patterns)."""
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(math_n(nt, "MULTIPLY", phase_sock, v1=-rise_z), comb.inputs["Z"])
    v_anim = vmath(nt, "ADD", vec_sock, comb.outputs["Vector"])
    n1 = noise(nt, v_anim, s1, detail=5.0, rough=0.58)
    w_vec = vmath(nt, "SCALE", vmath(nt, "ADD", n1.outputs["Color"], vec1=(-0.5, -0.5, -0.5)), scale=warp_amp)
    return noise(nt, vmath(nt, "ADD", v_anim, w_vec), s2, detail=8.0, rough=0.62).outputs["Fac"]


def _build_wick_flame(root: Any) -> Any:
    """Soft feathered multi-shell volumetric wick flame: blue-cyan base, molten amber core, wispy orange-red curling tips."""
    mat, nt, out = new_mat("Mat_Wick_Flame")
    vec = obj_vec(nt, root)
    phase, gain = val_node(nt, "Flame_Phase", 0.0), val_node(nt, "Flame_Gain", 1.0)
    turb = warped_noise(nt, vec, phase, s1=5.4, s2=12.5, warp_amp=0.52, rise_z=2.8)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs["Vector"])
    z_jit = math_n(nt, "ADD", sep.outputs["Z"], map_range(nt, turb, 0.0, 1.0, -0.022, 0.022))
    blue_zone = map_range(nt, z_jit, -0.016, 0.018, 1.0, 0.0, "SMOOTHSTEP")
    tip_fade = map_range(nt, z_jit, 0.045, 0.132, 1.0, 0.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.44
    soft = map_range(nt, lw.outputs["Facing"], 0.0, 0.48, 1.0, 0.0, "SMOOTHSTEP")
    soft_cu = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", soft, soft), soft, clamp=True)
    heat = math_n(nt, "ADD", math_n(nt, "MULTIPLY", soft, v1=0.48), math_n(nt, "MULTIPLY", turb, v1=0.54), clamp=True)
    warm_col = ramp(nt, heat, ((0.18, (1.0, 0.18, 0.004, 1.0)), (0.52, (1.0, 0.34, 0.008, 1.0)), (0.86, (1.0, 0.58, 0.028, 1.0))))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", blue_zone, FIRE_AMBER_RICH, (0.10, 0.52, 1.0, 1.0), a_sock=warm_col), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", map_range(nt, heat, 0.18, 0.92, 1.15, 3.15), mix_n(nt, "FLOAT", blue_zone, 1.0, 0.52)), gain), em.inputs["Strength"])
    wisp_cut = map_range(nt, math_n(nt, "ADD", math_n(nt, "MULTIPLY", turb, v1=0.66), math_n(nt, "MULTIPLY", tip_fade, v1=0.56)), 0.46, 0.86, 0.0, 1.0, "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", wisp_cut, math_n(nt, "MULTIPLY", soft_cu, map_range(nt, z_jit, -0.020, 0.006, 0.08, 0.58, "SMOOTHSTEP")), clamp=True)
    _alpha_mix_out(nt, em.outputs["Emission"], alpha, out)
    return mat

def _build_wick_soot_curl(root: Any) -> Any:
    mat, nt, bsdf, out = new_mat("Mat_Wick_Soot_Curl", principled=True)
    turb = warped_noise(nt, obj_vec(nt, root, (7.0, 7.0, 5.5)), val_node(nt, "Flame_Phase", 0.0), s1=2.4, s2=5.8, warp_amp=0.45, rise_z=1.5)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    edge = map_range(nt, lw.outputs["Facing"], 0.0, 0.65, 1.0, 0.0, "SMOOTHSTEP")
    set_bsdf(bsdf, ((("Base Color",), SOOT_VOLCANIC), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.02)))
    _alpha_mix_out(nt, bsdf.outputs["BSDF"], math_n(nt, "MULTIPLY", map_range(nt, turb, 0.38, 0.80, 0.0, 0.28, "SMOOTHSTEP"), math_n(nt, "MULTIPLY", edge, edge), clamp=True), out)
    return mat

def _build_headspace_vapor(root: Any) -> Any:
    """Softly feathered swirling golden-amber gasoline vapor strictly inside glass shoulder/neck chamber."""
    mat, nt, out = new_mat("Mat_Headspace_Vapor")
    phase, dens = val_node(nt, "Vapor_Phase", 0.0), val_node(nt, "Vapor_Density", 0.80)
    turb = warped_noise(nt, obj_vec(nt, root, (26.0, 26.0, 15.0)), phase, s1=2.8, s2=7.2, warp_amp=0.60, rise_z=1.15)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.46
    soft = map_range(nt, lw.outputs["Facing"], 0.0, 0.62, 1.0, 0.0, "SMOOTHSTEP")
    soft_cu = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", soft, soft), soft, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp(nt, turb, ((0.22, (0.86, 0.44, 0.05, 1.0)), (0.56, VAPOR_AMBER_WARM), (0.88, (1.0, 0.82, 0.34, 1.0)))), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, turb, 0.26, 0.90, 0.85, 2.55), dens), em.inputs["Strength"])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", map_range(nt, turb, 0.28, 0.80, 0.0, 0.66, "SMOOTHSTEP"), soft_cu), dens, clamp=True)
    _alpha_mix_out(nt, em.outputs["Emission"], alpha, out)
    return mat

def _build_o2_molecule() -> Any:
    """Glossy 3D sapphire O=O molecule with rim-only emission (0.35..0.95 * Facing^2, zero blown-out white circles)."""
    mat, nt, bsdf, out = new_mat("Mat_O2_Molecule", principled=True)
    pulse = val_node(nt, "O2_Pulse", 1.25)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.36
    f_sq = math_n(nt, "MULTIPLY", lw.outputs["Facing"], lw.outputs["Facing"], clamp=True)
    set_bsdf(bsdf, ((("Base Color",), (0.04, 0.34, 0.94, 1.0)), (("Metallic",), 0.28), (("Roughness",), 0.08),
                    (("IOR",), 1.48), (("Transmission Weight", "Transmission"), 0.08), (("Coat Weight",), 1.0),
                    (("Coat Roughness",), 0.02), (("Emission Color", "Emission"), (0.16, 0.72, 1.0, 1.0))))
    nt.links.new(math_n(nt, "MULTIPLY", f_sq, map_range(nt, pulse, 0.0, 2.0, 0.35, 0.95)), bsdf.inputs["Emission Strength"])
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat

def _build_fuel_mist_droplet() -> Any:
    """Pale straw-tinted translucent gasoline splash/droplets (Transmission 0.94, IOR 1.44, Rough 0.04, ZERO emission!)."""
    mat, nt, bsdf, out = new_mat("Mat_Fuel_Mist_Droplet", principled=True)
    val_node(nt, "Mist_Glow", 0.0)
    set_bsdf(bsdf, (
        (("Base Color",), (0.96, 0.92, 0.78, 1.0)), (("Roughness",), 0.04), (("IOR",), 1.44),
        (("Transmission Weight", "Transmission"), 0.94), (("Specular IOR Level", "Specular"), 0.85),
        (("Coat Weight",), 0.88), (("Coat Roughness",), 0.02), (("Emission Strength",), 0.0),
    ))
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value, va.inputs["Density"].default_value = (0.94, 0.86, 0.60, 1.0), 0.38
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat

def _build_vapor_cloud(root: Any) -> Any:
    """Soft feathered swirling hydrocarbon vapor wisps (inverted Fresnel -> edges dissolve smoothly to alpha=0)."""
    mat, nt, out = new_mat("Mat_Vapor_Cloud")
    phase, op = val_node(nt, "Cloud_Phase", 0.0), val_node(nt, "Cloud_Opacity", 0.55)
    turb = warped_noise(nt, obj_vec(nt, root, (1.45, 1.45, 1.45)), phase, s1=1.9, s2=4.8, warp_amp=0.50, rise_z=0.30)
    rad = map_range(nt, vmath(nt, "LENGTH", obj_vec(nt, root)), 0.15, 1.18, 1.0, 0.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.44
    soft_f = map_range(nt, lw.outputs["Facing"], 0.0, 0.74, 1.0, 0.0, "SMOOTHSTEP")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp(nt, turb, ((0.18, (0.44, 0.50, 0.58, 1.0)), (0.56, VAPOR_MIST_TINT), (0.88, (0.98, 0.78, 0.44, 1.0)))), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, turb, 0.22, 0.88, 0.18, 0.88), op), em.inputs["Strength"])
    _alpha_mix_out(nt, em.outputs["Emission"], math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", map_range(nt, turb, 0.26, 0.78, 0.0, 0.44, "SMOOTHSTEP"), math_n(nt, "MULTIPLY", rad, math_n(nt, "MULTIPLY", soft_f, soft_f))), op, clamp=True), out)
    return mat

def _build_flash_ignition_tendrils(root: Any) -> Any:
    """Unified spherical-turbulent mid-air vapor-cloud flash (2-stage warped Noise + soft feathered Fresnel edges)."""
    mat, nt, out = new_mat("Mat_Flash_Ignition_Tendrils")
    phase, gain = val_node(nt, "Flash_Phase", 0.0), val_node(nt, "Flash_Gain", 1.0)
    turb = warped_noise(nt, obj_vec(nt, root, (2.1, 2.1, 2.1)), phase, s1=2.2, s2=5.8, warp_amp=0.62, rise_z=0.95)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    soft = map_range(nt, lw.outputs["Facing"], 0.0, 0.66, 1.0, 0.0, "SMOOTHSTEP")
    soft_sq = math_n(nt, "MULTIPLY", soft, soft, clamp=True)
    heat = math_n(nt, "ADD", math_n(nt, "MULTIPLY", turb, v1=0.76), math_n(nt, "MULTIPLY", soft, v1=0.24), clamp=True)
    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(soot, ((("Base Color",), SOOT_VOLCANIC), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.02)))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp(nt, heat, ((0.32, (0.92, 0.12, 0.002, 1.0)), (0.58, (1.0, 0.28, 0.006, 1.0)), (0.90, (1.0, 0.56, 0.025, 1.0)))), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, heat, 0.40, 0.95, 1.0, 2.9), gain), em.inputs["Strength"])
    m_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(map_range(nt, heat, 0.42, 0.58, 0.0, 1.0, "SMOOTHSTEP"), m_sh.inputs["Fac"])
    nt.links.new(soot.outputs["BSDF"], m_sh.inputs[1]); nt.links.new(em.outputs["Emission"], m_sh.inputs[2])
    alpha = math_n(nt, "MULTIPLY", map_range(nt, turb, 0.30, 0.72, 0.0, 0.86, "SMOOTHSTEP"), soft_sq, clamp=True)
    _alpha_mix_out(nt, m_sh.outputs["Shader"], math_n(nt, "MULTIPLY", alpha, map_range(nt, gain, 0.0, 0.30, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), out)
    return mat


def _build_fireball(root: Any) -> Any:
    """AgX molten amber-crimson cauliflower fireball (0.95..2.85, soot_cut 0.43..0.58 wrapping lower lobes, ZERO whiteout)."""
    mat, nt, out = new_mat("Mat_Molotov_Fireball")
    phase, em_gain = val_node(nt, "Fire_Phase", 0.0), val_node(nt, "Fire_Emission", 1.0)
    vec = obj_vec(nt, root, (1.65, 1.65, 1.25))
    turb = warped_noise(nt, vec, phase, s1=2.4, s2=6.8, warp_amp=0.70, rise_z=1.75)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, root), sep.inputs["Vector"])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    soft = map_range(nt, lw.outputs["Facing"], 0.0, 0.76, 1.0, 0.0, "SMOOTHSTEP")
    z_heat = map_range(nt, sep.outputs["Z"], -0.55, 1.25, -0.02, -0.18, "SMOOTHSTEP")
    heat = math_n(nt, "ADD", math_n(nt, "ADD", math_n(nt, "MULTIPLY", turb, v1=0.80), math_n(nt, "MULTIPLY", soft, v1=0.20)), z_heat, clamp=True)
    soot_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(soot_bsdf, ((("Base Color",), SOOT_VOLCANIC), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.02)))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp(nt, heat, ((0.34, (0.92, 0.12, 0.002, 1.0)), (0.56, (1.0, 0.28, 0.006, 1.0)), (0.82, (1.0, 0.45, 0.015, 1.0)), (0.98, (1.0, 0.56, 0.025, 1.0)))), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, heat, 0.42, 0.96, 0.95, 2.85), em_gain), em.inputs["Strength"])
    m_fire = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(map_range(nt, heat, 0.43, 0.58, 0.0, 1.0, "SMOOTHSTEP"), m_fire.inputs["Fac"])
    nt.links.new(soot_bsdf.outputs["BSDF"], m_fire.inputs[1]); nt.links.new(em.outputs["Emission"], m_fire.inputs[2])
    erode = map_range(nt, math_n(nt, "ADD", math_n(nt, "MULTIPLY", turb, v1=0.60), math_n(nt, "MULTIPLY", soft, v1=0.58)), 0.36, 0.74, 0.0, 0.95, "SMOOTHSTEP")
    _alpha_mix_out(nt, m_fire.outputs["Shader"], math_n(nt, "MULTIPLY", erode, map_range(nt, em_gain, 0.0, 0.20, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), out)
    return mat


def _build_fireball_soot(root: Any) -> Any:
    """Rolling 3D volcanic-black soot plumes with faint underlit amber ember fissures & feathered silhouettes."""
    mat, nt, out = new_mat("Mat_Fireball_Soot_Plume")
    phase, op = val_node(nt, "Soot_Phase", 0.0), val_node(nt, "Soot_Opacity", 0.85)
    turb = warped_noise(nt, obj_vec(nt, root, (1.35, 1.35, 1.05)), phase, s1=2.0, s2=5.8, warp_amp=0.65, rise_z=1.45)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.45
    soft = map_range(nt, lw.outputs["Facing"], 0.0, 0.76, 1.0, 0.0, "SMOOTHSTEP")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), SOOT_VOLCANIC), (("Roughness",), 0.97), (("Specular IOR Level", "Specular"), 0.01),
                    (("Emission Color", "Emission"), FIRE_DEEP_ORANGE)))
    nt.links.new(map_range(nt, turb, 0.68, 0.94, 0.0, 1.10, "SMOOTHSTEP"), bsdf.inputs["Emission Strength"])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", map_range(nt, turb, 0.28, 0.72, 0.0, 0.88, "SMOOTHSTEP"), soft), op, clamp=True)
    _alpha_mix_out(nt, bsdf.outputs["BSDF"], alpha, out)
    return mat


def _build_flaming_fuel_drop() -> Any:
    """Fine deep molten orange-amber fiery fuel streaks (`(1.0, 0.30, 0.006)` @ 3.6, ZERO white pills)."""
    mat, nt, bsdf, out = new_mat("Mat_Flaming_Fuel_Drop", principled=True)
    set_bsdf(bsdf, ((("Base Color",), (1.0, 0.30, 0.006, 1.0)), (("Roughness",), 0.10), (("Coat Weight",), 0.85),
                    (("Emission Color", "Emission"), (1.0, 0.30, 0.006, 1.0)), (("Emission Strength",), 3.6)))
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_wall_fire_rivulet(root: Any) -> Any:
    """3D billowing volumetric curling wall flame plumes (soft feathered Fresnel + 2-stage Noise, ZERO spiky edges)."""
    mat, nt, out = new_mat("Mat_Wall_Fire_Rivulet")
    phase, burn = val_node(nt, "Fire_Phase", 0.0), val_node(nt, "Wall_Burn_Gain", 0.0)
    turb = warped_noise(nt, obj_vec(nt, root, (1.75, 1.75, 1.25)), phase, s1=2.2, s2=5.8, warp_amp=0.66, rise_z=1.55)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    soft = map_range(nt, lw.outputs["Facing"], 0.0, 0.66, 1.0, 0.0, "SMOOTHSTEP")
    soft_sq = math_n(nt, "MULTIPLY", soft, soft, clamp=True)
    heat = math_n(nt, "ADD", math_n(nt, "MULTIPLY", turb, v1=0.76), math_n(nt, "MULTIPLY", soft, v1=0.24), clamp=True)
    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(soot, ((("Base Color",), SOOT_VOLCANIC), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.02)))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp(nt, heat, ((0.34, (0.92, 0.12, 0.002, 1.0)), (0.58, (1.0, 0.28, 0.006, 1.0)), (0.90, (1.0, 0.56, 0.025, 1.0)))), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, heat, 0.40, 0.95, 0.95, 2.85), burn), em.inputs["Strength"])
    m_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(map_range(nt, heat, 0.43, 0.58, 0.0, 1.0, "SMOOTHSTEP"), m_sh.inputs["Fac"])
    nt.links.new(soot.outputs["BSDF"], m_sh.inputs[1]); nt.links.new(em.outputs["Emission"], m_sh.inputs[2])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", map_range(nt, turb, 0.30, 0.74, 0.0, 0.88, "SMOOTHSTEP"), soft_sq), burn, clamp=True)
    _alpha_mix_out(nt, m_sh.outputs["Shader"], alpha, out)
    return mat


def _build_ember_spark() -> Any:
    mat, nt, out = new_mat("Mat_Ember_Spark")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.52, 0.04, 1.0), 7.5
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat

def _build_glass_shard_edge() -> Any:
    """Deep emerald-green fractured glass rim glinting sharply on broken bottle chunks & slivers."""
    mat, nt, bsdf, out = new_mat("Mat_Glass_Shard_Edge", principled=True)
    set_bsdf(bsdf, ((("Base Color",), (0.10, 0.62, 0.22, 1.0)), (("Roughness",), 0.018), (("IOR",), 1.52),
                    (("Transmission Weight", "Transmission"), 0.92), (("Specular IOR Level", "Specular"), 0.92),
                    (("Coat Weight",), 0.82), (("Coat Roughness",), 0.008)))
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value, va.inputs["Density"].default_value = (0.04, 0.38, 0.14, 1.0), 85.0
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat

def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "wick_flame": _build_wick_flame(pick_root(local_roots, "wick", "bottle")), "wick_soot_curl": _build_wick_soot_curl(pick_root(local_roots, "wick", "bottle")),
        "headspace_vapor": _build_headspace_vapor(pick_root(local_roots, "bottle", "vapor")), "o2_molecule": _build_o2_molecule(),
        "fuel_mist_droplet": _build_fuel_mist_droplet(), "vapor_cloud": _build_vapor_cloud(pick_root(local_roots, "vapor_cloud", "impact")),
        "flash_tendrils": _build_flash_ignition_tendrils(pick_root(local_roots, "vapor_cloud", "impact")),
        "fireball": _build_fireball(pick_root(local_roots, "fireball", "impact")), "fireball_soot": _build_fireball_soot(pick_root(local_roots, "fireball", "impact")),
        "flaming_fuel_drop": _build_flaming_fuel_drop(), "wall_fire_rivulet": _build_wall_fire_rivulet(pick_root(local_roots, "impact", "wall")),
        "ember_spark": _build_ember_spark(), "glass_shard_edge": _build_glass_shard_edge(),
    }
