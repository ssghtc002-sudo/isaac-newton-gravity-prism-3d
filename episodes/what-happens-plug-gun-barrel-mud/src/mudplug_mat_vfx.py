"""mudplug_mat_vfx.py — Blender 5.3 Node Helpers & AgX Ballistic/Rupture VFX Shaders (S2-30, <= 350 lines).

100% local-space (`TexCoord(object=local_root).Object`), 100% `LightPath.Is Shadow Ray -> Transparent BSDF`,
Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA), 2-stage domain-warped organic 3D
`Noise` turbulence on all fire/gas/smoke/spray (ZERO `Principled Volume`, ZERO `Voronoi(DISTANCE_TO_EDGE)`).
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

# AgX - Punchy calibrated molten fire/overpressure palette (zero salmon-pink clipping)
SOOT_BLACK: RGBA = (0.008, 0.008, 0.010, 1.0)
EMBER_DARK: RGBA = (0.42, 0.095, 0.003, 1.0)
AMBER_DEEP: RGBA = (1.0, 0.36, 0.008, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.72, 0.045, 1.0)
WHITE_GOLD: RGBA = (1.0, 0.93, 0.56, 1.0)
SHOCK_CRIMSON: RGBA = (1.0, 0.14, 0.012, 1.0)
SHOCK_AMBER: RGBA = (1.0, 0.58, 0.032, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots: return None
    for k in keys:
        if local_roots.get(k) is not None: return local_roots[k]
    return local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled: return mat, nt, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs and hasattr(bsdf.inputs[nm], "default_value"):
                dv = bsdf.inputs[nm].default_value
                bsdf.inputs[nm].default_value = float(value[0]) if (isinstance(value, tuple) and not hasattr(dv, "__len__")) else value
                break


def val_node(nt: Any, name: str, default: float) -> Any:
    vn = nt.nodes.new("ShaderNodeValue")
    vn.name, vn.label, vn.outputs[0].default_value = name, name, float(default)
    return vn.outputs[0]


def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None: tc.object = local_root
    if scale is None: return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def shift_vec_x(nt: Any, vec_sock: Any, phase_sock: Any, speed: float = 1.0) -> Any:
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(math_n(nt, "MULTIPLY", phase_sock, v1=-float(speed)), comb.inputs["X"])
    return vmath(nt, "ADD", vec_sock, s1=comb.outputs["Vector"])


def noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns


def math_n(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None: nt.links.new(s, m.inputs[idx])
        elif v is not None: m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]


def vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None: nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None: vm.inputs[1].default_value = vec1
    if scale is not None: vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector"]


def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_n(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, mx.inputs[0])
    nt.links.new(a_sock, mx.inputs[ia]) if a_sock is not None else setattr(mx.inputs[ia], "default_value", a)
    nt.links.new(b_sock, mx.inputs[ib]) if b_sock is not None else setattr(mx.inputs[ib], "default_value", b)
    return mx.outputs[io]


def domain_warp_noise(nt: Any, vec_sock: Any, warp_scale: float, warp_amp: float, main_scale: float, detail: float = 8.0, rough: float = 0.66, dist: float = 0.35) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi)."""
    w1 = noise(nt, vec_sock, warp_scale, detail=4.5, rough=0.56, dist=0.25).outputs["Color"]
    offset = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", w1, vec1=(0.5, 0.5, 0.5)), scale=warp_amp)
    return noise(nt, vmath(nt, "ADD", vec_sock, s1=offset), main_scale, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, dist: float = 0.0015) -> Any:
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(height_sock, bmp.inputs["Height"])
    if bsdf is not None: nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return bmp.outputs["Normal"]


def shadow_bypass(nt: Any, shader_sock: Any, out_node: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    lp, tr, ms = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = tint
    nt.links.new(lp.outputs["Is Shadow Ray"], ms.inputs["Fac"])
    nt.links.new(shader_sock, ms.inputs[1]); nt.links.new(tr.outputs["BSDF"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out_node.inputs["Surface"])


def mix_transparent(nt: Any, alpha_sock: Any, active_shader: Any, out_node: Any) -> None:
    tr, ms = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_sock, ms.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(active_shader, ms.inputs[2])
    shadow_bypass(nt, ms.outputs["Shader"], out_node)


def _build_agx_fire_shader(
    name: str, root: Any, scale_vec: VEC3, warp_s: float, warp_amp: float, main_s: float,
    soot_cut: float, em_peak: float, flow_speed: float, max_alpha: float = 0.62,
) -> bpy.types.Material:
    """AgX molten amber-gold `(1.0, 0.36, 0.008) -> (1.0, 0.68, 0.035)` + deep volcanic soot (ZERO whiteout)."""
    mat, nt, out = new_mat(name)
    phase, inten = val_node(nt, "VFX_Phase", 0.0), val_node(nt, "VFX_Intensity", 1.0)
    o_vec = shift_vec_x(nt, obj_vec(nt, root, scale_vec), phase, speed=flow_speed)
    turb = domain_warp_noise(nt, o_vec, warp_s, warp_amp, main_s, detail=8.5, rough=0.68, dist=0.45)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.40
    core_f = math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True)

    heat = map_range(nt, math_n(nt, "ADD", math_n(nt, "MULTIPLY", turb, v1=0.60), math_n(nt, "MULTIPLY", core_f, v1=0.40)), 0.16, 0.92, 0.0, 1.0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.00, SOOT_BLACK
    cr.elements[1].position, cr.elements[1].color = soot_cut, EMBER_DARK
    for pos, col in ((soot_cut + 0.14, AMBER_DEEP), (0.76, (1.0, 0.56, 0.020, 1.0)), (0.94, (1.0, 0.68, 0.035, 1.0))):
        cr.elements.new(pos).color = col
    nt.links.new(heat, ramp.inputs["Fac"])

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, heat, soot_cut, 0.95, 1.6, em_peak), inten), em.inputs["Strength"])

    soot = nt.nodes.new("ShaderNodeBsdfDiffuse")
    soot.inputs["Color"].default_value, soot.inputs["Roughness"].default_value = SOOT_BLACK, 0.96
    hot_m = nt.nodes.new("ShaderNodeMixShader")
    soot_mask = map_range(nt, math_n(nt, "ADD", heat, math_n(nt, "MULTIPLY", core_f, v1=0.22)), soot_cut + 0.04, soot_cut + 0.22, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(soot_mask, hot_m.inputs["Fac"])
    nt.links.new(soot.outputs["BSDF"], hot_m.inputs[1])
    nt.links.new(em.outputs["Emission"], hot_m.inputs[2])

    edge_f = math_n(nt, "POWER", core_f, v1=2.25, clamp=True)
    raw_a = math_n(nt, "MULTIPLY", edge_f, map_range(nt, turb, 0.24, 0.82, 0.08, max_alpha, "SMOOTHSTEP"), clamp=True)
    alpha = math_n(nt, "MULTIPLY", raw_a, map_range(nt, inten, 0.0, 0.25, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, alpha, hot_m.outputs["Shader"], out)
    return mat


def _build_compressed_air_cushion(root: Any) -> bpy.types.Material:
    """Translucent feathered Fresnel cyan pressure gradient inside bore (ZERO clipped white)."""
    mat, nt, out = new_mat("Mat_MudPlug_CompressedAir")
    phase, inten = val_node(nt, "VFX_Phase", 0.0), val_node(nt, "VFX_Intensity", 1.0)
    o_vec = shift_vec_x(nt, obj_vec(nt, root, (12.0, 24.0, 24.0)), phase, speed=0.6)
    wisp = domain_warp_noise(nt, o_vec, 1.4, 0.35, 3.2, detail=5.5, rough=0.58, dist=0.20)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38
    fres = math_n(nt, "MULTIPLY", map_range(nt, lw.outputs["Facing"], 0.08, 0.78, 0.32, 0.92, "SMOOTHSTEP"),
                  map_range(nt, lw.outputs["Facing"], 0.80, 0.98, 1.0, 0.08, "SMOOTHSTEP"), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", wisp, (0.02, 0.52, 1.0, 1.0), (0.18, 0.85, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, wisp, 0.18, 0.85, 1.4, 3.4), inten), em.inputs["Strength"])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", fres, map_range(nt, wisp, 0.20, 0.84, 0.10, 0.40, "SMOOTHSTEP"), clamp=True),
                   map_range(nt, inten, 0.0, 0.25, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_directional_wave_mat(
    name: str, root: Any, c_outer: RGBA, c_core: RGBA, em_lo: float, em_hi: float, flow_speed: float,
) -> bpy.types.Material:
    """AgX-saturated directional shockwave crescent & chevron-arrow shader (ZERO clipped white)."""
    mat, nt, out = new_mat(name)
    phase, inten = val_node(nt, "VFX_Phase", 0.0), val_node(nt, "VFX_Intensity", 1.0)
    o_vec = shift_vec_x(nt, obj_vec(nt, root, (24.0, 24.0, 24.0)), phase, speed=flow_speed)
    turb = domain_warp_noise(nt, o_vec, 1.8, 0.28, 4.6, detail=5.5, rough=0.58, dist=0.22)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    core = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=0.72, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", math_n(nt, "ADD", math_n(nt, "MULTIPLY", core, v1=0.65), math_n(nt, "MULTIPLY", turb, v1=0.35), clamp=True), c_outer, c_core), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, turb, 0.18, 0.86, em_lo, em_hi), inten), em.inputs["Strength"])
    alpha = math_n(nt, "MULTIPLY", map_range(nt, core, 0.06, 0.68, 0.30, 0.86, "SMOOTHSTEP"),
                   map_range(nt, inten, 0.0, 0.18, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_pressure_wave_rings(root: Any) -> bpy.types.Material:
    """Soft axial-Gaussian bore-wall heat-map & collision pressure-spike glow (AgX saturated amber)."""
    mat, nt, out = new_mat("Mat_MudPlug_PressureWaveRings")
    phase, inten = val_node(nt, "VFX_Phase", 0.0), val_node(nt, "VFX_Intensity", 1.0)
    o_vec = shift_vec_x(nt, obj_vec(nt, root, (18.0, 18.0, 18.0)), phase, speed=-1.2)
    turb = domain_warp_noise(nt, o_vec, 2.0, 0.36, 4.8, detail=6.0, rough=0.62, dist=0.25)
    tc_g, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_g.outputs["Generated"], sep.inputs["Vector"])
    ax_bell = math_n(nt, "POWER", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", sep.outputs["X"], math_n(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["X"])), v1=4.0, clamp=True), v1=2.2, clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    core = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.35, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", turb, (1.0, 0.24, 0.006, 1.0), (1.0, 0.62, 0.025, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, turb, 0.20, 0.85, 1.8, 4.8), inten), em.inputs["Strength"])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", core, ax_bell), map_range(nt, turb, 0.20, 0.82, 0.14, 0.48, "SMOOTHSTEP"), clamp=True),
                   map_range(nt, inten, 0.0, 0.20, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_feathered_plume(
    name: str, root: Any, c_dark: RGBA, c_light: RGBA, scale_vec: VEC3,
    warp_s: float, main_s: float, max_alpha: float, rim_pow: float,
) -> bpy.types.Material:
    """Organic feathered wispy mud-mist or gunpowder smoke (ZERO solid balloons, ZERO Principled Volume)."""
    mat, nt, out = new_mat(name)
    phase, inten = val_node(nt, "VFX_Phase", 0.0), val_node(nt, "VFX_Intensity", 1.0)
    o_vec = shift_vec_x(nt, obj_vec(nt, root, scale_vec), phase, speed=0.65)
    wisp = domain_warp_noise(nt, o_vec, warp_s, 0.52, main_s, detail=8.5, rough=0.68, dist=0.55)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    core = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=rim_pow, clamp=True)
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    dif.inputs["Roughness"].default_value = 0.94
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, wisp, 0.26, 0.80, 0.0, 1.0), c_dark, c_light), dif.inputs["Color"])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", core, map_range(nt, wisp, 0.34, 0.80, 0.0, max_alpha, "SMOOTHSTEP"), clamp=True),
                   map_range(nt, inten, 0.0, 0.25, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, alpha, dif.outputs["BSDF"], out)
    return mat


def _build_barrel_hot_fracture(root: Any) -> bpy.types.Material:
    """Sheared metallic steel rim with crisp incandescent molten amber-gold tear seam glow on rupture."""
    mat, nt, bsdf, out = new_mat("Mat_MudPlug_BarrelHotFracture", principled=True)
    inten = val_node(nt, "VFX_Intensity", 1.0)
    grain = domain_warp_noise(nt, obj_vec(nt, root, (45.0, 45.0, 45.0)), 2.8, 0.22, 9.0, detail=7.5, rough=0.64, dist=0.25)
    set_bsdf(bsdf, ((("Base Color",), (0.24, 0.26, 0.30, 1.0)), (("Metallic",), 0.92), (("Roughness",), 0.28), (("Coat Weight", "Clearcoat"), 0.0)))
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, grain, 0.22, 0.84, 0.0, 1.0), AMBER_DEEP, (1.0, 0.68, 0.035, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, grain, 0.22, 0.88, 2.2, 8.2, "SMOOTHSTEP"), inten), bsdf.inputs["Emission Strength"])
    add_bump(nt, grain, bsdf, 0.42, 0.0005)
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_incandescent_sparks(root: Any) -> bpy.types.Material:
    """Hot glowing metallic shrapnel & spark streaks spraying from torn muzzle steel."""
    mat, nt, out = new_mat("Mat_MudPlug_IncandescentSparks")
    inten = val_node(nt, "VFX_Intensity", 1.0)
    flick = noise(nt, obj_vec(nt, root, (60.0, 60.0, 60.0)), 4.0, detail=4.0, rough=0.55).outputs["Fac"]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", flick, (1.0, 0.46, 0.015, 1.0), (1.0, 0.78, 0.14, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, flick, 0.20, 0.85, 10.0, 22.0), inten), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all AgX surface-based local-space shadow-bypassed ballistic & rupture VFX shaders."""
    r_bore = pick_root(local_roots, "vfx", "bore", "rifle", "hero")
    r_rupt = pick_root(local_roots, "rupture", "vfx", "rifle", "hero")
    return {
        "propellant_ignition_fire": _build_agx_fire_shader(
            "Mat_MudPlug_PropellantFire", r_bore, (18.0, 32.0, 32.0), 2.4, 0.36, 6.2,
            soot_cut=0.36, em_peak=8.5, flow_speed=1.6, max_alpha=0.84,
        ),
        "trapped_gas_overpressure": _build_agx_fire_shader(
            "Mat_MudPlug_TrappedGasOverpressure", r_rupt, (20.0, 30.0, 30.0), 2.4, 0.42, 6.0,
            soot_cut=0.42, em_peak=10.5, flow_speed=2.4, max_alpha=0.54,
        ),
        "compressed_air_cushion": _build_compressed_air_cushion(r_bore),
        "cyan_shockwave": _build_directional_wave_mat(
            "Mat_MudPlug_CyanShockwave", r_bore, (0.02, 0.52, 1.0, 1.0), (0.18, 0.85, 1.0, 1.0), 1.8, 4.2, flow_speed=-1.6,
        ),
        "amber_wave_arrow": _build_directional_wave_mat(
            "Mat_MudPlug_AmberWaveArrow", r_bore, (1.0, 0.28, 0.005, 1.0), (1.0, 0.62, 0.02, 1.0), 1.8, 4.2, flow_speed=1.8,
        ),
        "pressure_wave_rings": _build_pressure_wave_rings(r_bore),
        "muzzle_mud_spray": _build_feathered_plume(
            "Mat_MudPlug_MuzzleMudSpray", r_rupt, (0.015, 0.008, 0.004, 1.0), (0.045, 0.024, 0.012, 1.0), (6.5, 6.5, 6.5), 1.8, 5.2, 0.45, 2.45,
        ),
        "rupture_smoke_plume": _build_feathered_plume(
            "Mat_MudPlug_RuptureSmoke", r_rupt, (0.018, 0.019, 0.022, 1.0), (0.088, 0.086, 0.092, 1.0), (3.6, 3.6, 3.6), 1.4, 3.8, 0.56, 2.35,
        ),
        "barrel_hot_fracture": _build_barrel_hot_fracture(r_rupt),
        "incandescent_sparks": _build_incandescent_sparks(r_rupt),
    }
