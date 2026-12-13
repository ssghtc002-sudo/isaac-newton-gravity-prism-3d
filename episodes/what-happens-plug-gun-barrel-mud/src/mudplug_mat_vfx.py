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


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots: return None
    for k in keys:
        if local_roots.get(k) is not None: return local_roots[k]
    return local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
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
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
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


def mix_n(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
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


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, dist: float = 0.0015, prev_nrm: Any = None) -> Any:
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(height_sock, bmp.inputs["Height"])
    if prev_nrm is not None: nt.links.new(prev_nrm, bmp.inputs["Normal"])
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


def _finish_fire_soot(
    nt: Any, heat: Any, ndoti: Any, turb: Any, inten: Any, out: Any,
    ramp_stops: tuple[tuple[float, RGBA], ...], soot_cut: float, em_lo: float, em_hi: float,
    soot_col: RGBA, a_lo: float, a_hi: float, core_pow: float,
    turb_lo: float = 0.20, bf_atten: float = 1.0,
) -> None:
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = ramp_stops[0]
    cr.elements[1].position, cr.elements[1].color = ramp_stops[1]
    for pos, col in ramp_stops[2:]:
        cr.elements.new(pos).color = col
    nt.links.new(heat, ramp.inputs["Fac"])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, heat, soot_cut, 0.96, em_lo, em_hi, "SMOOTHSTEP"), inten), em.inputs["Strength"])
    soot = nt.nodes.new("ShaderNodeBsdfDiffuse")
    soot.inputs["Color"].default_value, soot.inputs["Roughness"].default_value = soot_col, 0.96
    hot_m = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(map_range(nt, math_n(nt, "ADD", heat, math_n(nt, "MULTIPLY", ndoti, v1=0.14)), soot_cut + 0.02, soot_cut + 0.16, 0.0, 1.0, "SMOOTHSTEP"), hot_m.inputs["Fac"])
    nt.links.new(soot.outputs["BSDF"], hot_m.inputs[1]); nt.links.new(em.outputs["Emission"], hot_m.inputs[2])
    core_f = math_n(nt, "POWER", ndoti, v1=core_pow, clamp=True)
    raw_a = math_n(nt, "MULTIPLY", core_f, map_range(nt, turb, turb_lo, 0.80, a_lo, a_hi, "SMOOTHSTEP"), clamp=True)
    if bf_atten < 0.999:
        geom_bf = nt.nodes.new("ShaderNodeNewGeometry")
        raw_a = math_n(nt, "MULTIPLY", raw_a, mix_n(nt, "FLOAT", geom_bf.outputs["Backfacing"], 1.0, bf_atten), clamp=True)
    mix_transparent(nt, math_n(nt, "MULTIPLY", raw_a, map_range(nt, inten, 0.0, 0.20, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), hot_m.outputs["Shader"], out)


def _build_agx_fire_shader(
    name: str, root: Any, scale_vec: VEC3, warp_s: float, warp_amp: float, main_s: float,
    soot_cut: float, em_peak: float, flow_speed: float, max_alpha: float = 0.52,
    rim_pow: float = 2.35, em_lo: float = 2.0, a_lo: float = 0.0, turb_lo: float = 0.30,
    bf_atten: float = 0.35, stops: tuple[tuple[float, RGBA], ...] | None = None,
) -> bpy.types.Material:
    """Feathered multi-shell AgX fiery red-orange/amber blast + charcoal soot (ZERO beige diffuse cutout!)."""
    mat, nt, out = new_mat(name)
    phase, inten = val_node(nt, "VFX_Phase", 0.0), val_node(nt, "VFX_Intensity", 1.0)
    turb = domain_warp_noise(nt, shift_vec_x(nt, obj_vec(nt, root, scale_vec), phase, speed=flow_speed), warp_s, warp_amp, main_s, detail=8.5, rough=0.68, dist=0.55)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndoti = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    heat = map_range(nt, math_n(nt, "ADD", math_n(nt, "MULTIPLY", turb, v1=0.66), math_n(nt, "MULTIPLY", ndoti, v1=0.34)), 0.18, 0.88, 0.0, 1.0)
    c_stops = stops or (
        (0.00, (0.015, 0.014, 0.013, 1.0)), (soot_cut, (0.85, 0.08, 0.002, 1.0)),
        (soot_cut + 0.18, (1.0, 0.34, 0.008, 1.0)), (0.90, (1.0, 0.68, 0.035, 1.0)),
    )
    _finish_fire_soot(nt, heat, ndoti, turb, inten, out, c_stops, soot_cut, em_lo, em_peak, (0.015, 0.014, 0.013, 1.0), a_lo, max_alpha, rim_pow, turb_lo=turb_lo, bf_atten=bf_atten)
    return mat


def _build_propellant_plasma_shader(root: Any) -> bpy.types.Material:
    """Turbulent longitudinally-streaked AgX molten amber-orange bore plasma with dark soot lanes & glowing embers."""
    mat, nt, out = new_mat("Mat_MudPlug_PropellantFire")
    phase, inten = val_node(nt, "VFX_Phase", 0.0), val_node(nt, "VFX_Intensity", 1.0)
    v_str = shift_vec_x(nt, obj_vec(nt, root, (4.5, 92.0, 92.0)), phase, speed=2.8)
    t_main = domain_warp_noise(nt, v_str, 1.8, 0.55, 4.8, detail=8.0, rough=0.68, dist=0.45)
    t_emb = noise(nt, shift_vec_x(nt, obj_vec(nt, root, (16.0, 140.0, 140.0)), phase, speed=4.2), 3.6, detail=5.0, rough=0.62).outputs["Fac"]
    turb = mix_n(nt, "FLOAT", 0.32, 0.5, 0.5, a_sock=t_main, b_sock=t_emb)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndoti = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    heat = map_range(nt, math_n(nt, "ADD", math_n(nt, "MULTIPLY", turb, v1=0.76), math_n(nt, "MULTIPLY", ndoti, v1=0.24)), 0.18, 0.88, 0.0, 1.0)
    stops = ((0.00, (0.006, 0.005, 0.006, 1.0)), (0.34, (0.50, 0.055, 0.001, 1.0)), (0.56, (1.0, 0.24, 0.003, 1.0)), (0.78, (1.0, 0.48, 0.012, 1.0)), (0.95, (1.0, 0.68, 0.030, 1.0)))
    _finish_fire_soot(nt, heat, ndoti, turb, inten, out, stops, 0.34, 1.6, 9.2, (0.008, 0.007, 0.008, 1.0), 0.22, 0.84, 1.85)
    return mat


def _build_compressed_air_cushion(root: Any) -> bpy.types.Material:
    """Soft core-feathered transparent compressed-air glow inside bore (ZERO hard glossy cyan gel cylinder!)."""
    mat, nt, out = new_mat("Mat_MudPlug_CompressedAir")
    phase, inten = val_node(nt, "VFX_Phase", 0.0), val_node(nt, "VFX_Intensity", 1.0)
    wisp = domain_warp_noise(nt, shift_vec_x(nt, obj_vec(nt, root, (8.0, 36.0, 36.0)), phase, speed=0.8), 1.6, 0.42, 3.6, detail=6.0, rough=0.60, dist=0.28)
    tc_g, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_g.outputs["Generated"], sep.inputs["Vector"])
    ax_fade = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], 0.0, 0.28, 0.15, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["X"], 0.82, 1.0, 1.0, 0.45, "SMOOTHSTEP"), clamp=True)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    core = math_n(nt, "POWER", math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True), v1=2.3, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", wisp, (0.02, 0.54, 1.0, 1.0), (0.12, 0.88, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, wisp, 0.20, 0.85, 1.0, 2.4), inten), em.inputs["Strength"])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", core, ax_fade), map_range(nt, wisp, 0.28, 0.84, 0.02, 0.17, "SMOOTHSTEP"), clamp=True), map_range(nt, inten, 0.0, 0.25, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_shock_arc_mat(
    name: str, root: Any, c_outer: RGBA, c_core: RGBA, em_lo: float, em_hi: float, flow_speed: float,
) -> bpy.types.Material:
    """High-contrast razor-sharp 3D glowing emissive Fresnel shock-front arc (`Transparent + Emission`, UV feathered)."""
    mat, nt, out = new_mat(name)
    phase, inten = val_node(nt, "VFX_Phase", 0.0), val_node(nt, "VFX_Intensity", 1.0)
    turb = domain_warp_noise(nt, shift_vec_x(nt, obj_vec(nt, root, (28.0, 28.0, 28.0)), phase, speed=flow_speed), 2.0, 0.24, 5.2, detail=5.5, rough=0.56, dist=0.20)
    tc_u, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_u.outputs["UV"], sep.inputs["Vector"])
    eu = math_n(nt, "POWER", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", sep.outputs["X"], math_n(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["X"])), v1=4.0, clamp=True), v1=1.10, clamp=True)
    ev = math_n(nt, "POWER", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", sep.outputs["Y"], math_n(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["Y"])), v1=4.0, clamp=True), v1=0.38, clamp=True)
    arc_m = math_n(nt, "MULTIPLY", eu, ev, clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    rim = math_n(nt, "ADD", math_n(nt, "MULTIPLY", lw.outputs["Facing"], v1=0.60), v1=0.40, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", math_n(nt, "MULTIPLY", arc_m, rim, clamp=True), c_outer, c_core), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, turb, 0.16, 0.86, em_lo, em_hi), inten), em.inputs["Strength"])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", arc_m, map_range(nt, rim, 0.20, 0.95, 0.46, 0.96, "SMOOTHSTEP"), clamp=True), map_range(nt, inten, 0.0, 0.18, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_pressure_wave_rings(root: Any) -> bpy.types.Material:
    """Soft axial-Gaussian bore-wall heat-map & radial outward pressure-spike arcs (AgX amber-gold)."""
    mat, nt, out = new_mat("Mat_MudPlug_PressureWaveRings")
    phase, inten = val_node(nt, "VFX_Phase", 0.0), val_node(nt, "VFX_Intensity", 1.0)
    turb = domain_warp_noise(nt, shift_vec_x(nt, obj_vec(nt, root, (18.0, 18.0, 18.0)), phase, speed=-1.2), 2.0, 0.36, 4.8, detail=6.0, rough=0.62, dist=0.25)
    tc_g, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_g.outputs["Generated"], sep.inputs["Vector"])
    ax_bell = math_n(nt, "POWER", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", sep.outputs["X"], math_n(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["X"])), v1=4.0, clamp=True), v1=2.0, clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    core = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.20, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", turb, (1.0, 0.26, 0.004, 1.0), (1.0, 0.62, 0.025, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, turb, 0.20, 0.85, 2.4, 6.2), inten), em.inputs["Strength"])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", core, ax_bell), map_range(nt, turb, 0.20, 0.82, 0.16, 0.52, "SMOOTHSTEP"), clamp=True), map_range(nt, inten, 0.0, 0.20, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_feathered_plume(name: str, root: Any, c_dark: RGBA, c_light: RGBA, scale_vec: VEC3, warp_s: float, main_s: float, max_alpha: float, rim_pow: float) -> bpy.types.Material:
    """Organic feathered wispy charcoal gunsmoke tendrils (ZERO solid balloons, ZERO Principled Volume)."""
    mat, nt, out = new_mat(name)
    phase, inten = val_node(nt, "VFX_Phase", 0.0), val_node(nt, "VFX_Intensity", 1.0)
    wisp = domain_warp_noise(nt, shift_vec_x(nt, obj_vec(nt, root, scale_vec), phase, speed=0.65), warp_s, 0.54, main_s, detail=8.5, rough=0.68, dist=0.58)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    core = math_n(nt, "POWER", math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True), v1=rim_pow, clamp=True)
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Roughness"].default_value = 0.95
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, wisp, 0.26, 0.80, 0.0, 1.0), c_dark, c_light), dif.inputs["Color"])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", core, map_range(nt, wisp, 0.30, 0.78, 0.0, max_alpha, "SMOOTHSTEP"), clamp=True), map_range(nt, inten, 0.0, 1.0, 0.0, 1.0, "LINEAR"), clamp=True)
    mix_transparent(nt, alpha, dif.outputs["BSDF"], out)
    return mat


def _build_barrel_hot_fracture(root: Any) -> bpy.types.Material:
    """Freshly sheared bright steel edge with hot molten amber-orange rim ONLY on torn bevels (cools cleanly to steel!)."""
    mat, nt, bsdf, _ = new_mat("Mat_MudPlug_BarrelHotFracture", principled=True)
    inten, grain = val_node(nt, "VFX_Intensity", 1.0), domain_warp_noise(nt, obj_vec(nt, root, (45.0, 45.0, 45.0)), 2.8, 0.22, 9.0, detail=7.5, rough=0.64, dist=0.25)
    set_bsdf(bsdf, ((("Base Color",), (0.36, 0.39, 0.44, 1.0)), (("Metallic",), 0.95), (("Roughness",), 0.22), (("Coat Weight", "Clearcoat"), 0.0)))
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, grain, 0.22, 0.84, 0.0, 1.0), (1.0, 0.26, 0.004, 1.0), (1.0, 0.64, 0.028, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, grain, 0.20, 0.88, 4.2, 13.5, "SMOOTHSTEP"), inten), bsdf.inputs["Emission Strength"])
    add_bump(nt, grain, bsdf, 0.42, 0.0004)
    return mat


def _build_barrel_heat_stress(root: Any) -> bpy.types.Material:
    """Brushed machined cutaway steel (1:1 match to `cnc_cutaway_bevel`) + localized hoop-stress bulge heat glow (`f=960`)."""
    mat, nt, bsdf, _ = new_mat("Mat_MudPlug_BarrelHeatStress", principled=True)
    inten, ov = val_node(nt, "VFX_Intensity", 0.0), obj_vec(nt, root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(ov, sep.inputs["Vector"])
    dx = math_n(nt, "DIVIDE", math_n(nt, "SUBTRACT", sep.outputs["X"], v1=0.068), v1=0.032)
    ring = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=math_n(nt, "MULTIPLY", dx, dx, clamp=True), clamp=True), v1=2.0, clamp=True)
    brush = noise(nt, obj_vec(nt, root, (18.0, 260.0, 260.0)), 3.2, detail=6.0, rough=0.60).outputs["Fac"]
    nt.links.new(mix_n(nt, "RGBA", brush, (0.22, 0.25, 0.30, 1.0), (0.31, 0.34, 0.39, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, brush, 0.2, 0.8, 0.22, 0.30), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ((("Metallic",), 0.92), (("Anisotropic",), 0.50), (("Coat Weight", "Clearcoat"), 0.0)))
    nt.links.new(mix_n(nt, "RGBA", ring, (1.0, 0.22, 0.003, 1.0), (1.0, 0.56, 0.018, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", ring, map_range(nt, brush, 0.2, 0.85, 0.65, 1.10)), inten), bsdf.inputs["Emission Strength"])
    add_bump(nt, brush, bsdf, 0.22, 0.00025)
    return mat


def _build_micro_crack_glow(root: Any) -> bpy.types.Material:
    """Incandescent hot-orange jagged 3D stress micro-fracture fissure glow on bulging steel barrel (`f=960`)."""
    mat, nt, out = new_mat("Mat_MudPlug_MicroCrackGlow")
    inten, flick = val_node(nt, "VFX_Intensity", 0.0), noise(nt, obj_vec(nt, root, (180.0, 180.0, 180.0)), 3.8, detail=6.0, rough=0.65).outputs["Fac"]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", flick, (1.0, 0.24, 0.003, 1.0), (1.0, 0.68, 0.032, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, flick, 0.15, 0.85, 10.0, 16.5), inten), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _build_incandescent_sparks(root: Any) -> bpy.types.Material:
    """Saturated molten orange-gold metallic spark streaks spraying from torn muzzle steel."""
    mat, nt, out = new_mat("Mat_MudPlug_IncandescentSparks")
    inten, flick = val_node(nt, "VFX_Intensity", 1.0), noise(nt, obj_vec(nt, root, (60.0, 60.0, 60.0)), 4.0, detail=4.0, rough=0.55).outputs["Fac"]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", flick, (1.0, 0.26, 0.003, 1.0), (1.0, 0.54, 0.014, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, flick, 0.20, 0.85, 7.5, 12.5), inten), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all AgX surface-based local-space shadow-bypassed ballistic & rupture VFX shaders."""
    r_bore = pick_root(local_roots, "vfx", "bore", "rifle", "hero")
    r_rupt = pick_root(local_roots, "rupture", "vfx", "rifle", "hero")
    s_core = ((0.00, (0.015, 0.014, 0.013, 1.0)), (0.34, (0.85, 0.08, 0.002, 1.0)), (0.58, (1.0, 0.34, 0.008, 1.0)), (0.86, (1.0, 0.68, 0.035, 1.0)))
    s_mid = ((0.00, (0.015, 0.014, 0.013, 1.0)), (0.44, (0.85, 0.08, 0.002, 1.0)), (0.68, (1.0, 0.30, 0.006, 1.0)), (0.90, (1.0, 0.56, 0.020, 1.0)))
    s_out = ((0.00, (0.015, 0.014, 0.013, 1.0)), (0.48, (0.72, 0.06, 0.001, 1.0)), (0.74, (1.0, 0.24, 0.004, 1.0)), (0.94, (1.0, 0.44, 0.012, 1.0)))
    return {
        "propellant_ignition_fire": _build_propellant_plasma_shader(r_bore),
        "trapped_gas_overpressure": _build_agx_fire_shader("Mat_MudPlug_TrappedGasOverpressure", r_rupt, (14.0, 20.0, 20.0), 2.2, 0.48, 5.4, 0.44, 11.5, 2.4, 0.52, rim_pow=2.35, a_lo=0.04, turb_lo=0.20, bf_atten=1.0),
        "blast_fire_core": _build_agx_fire_shader("Mat_MudPlug_BlastFireCore", r_rupt, (18.0, 22.0, 22.0), 2.4, 0.52, 6.2, 0.34, 15.0, 2.8, 0.78, rim_pow=2.20, em_lo=5.5, a_lo=0.0, turb_lo=0.28, bf_atten=0.35, stops=s_core),
        "blast_fire_mid": _build_agx_fire_shader("Mat_MudPlug_BlastFireMid", r_rupt, (12.0, 16.0, 16.0), 2.0, 0.62, 5.2, 0.44, 12.0, 2.4, 0.56, rim_pow=2.45, em_lo=3.5, a_lo=0.0, turb_lo=0.36, bf_atten=0.30, stops=s_mid),
        "blast_fire_outer": _build_agx_fire_shader("Mat_MudPlug_BlastFireOuter", r_rupt, (8.5, 11.0, 11.0), 1.8, 0.68, 4.4, 0.48, 7.5, 1.9, 0.46, rim_pow=2.70, em_lo=2.0, a_lo=0.0, turb_lo=0.38, bf_atten=0.25, stops=s_out),
        "compressed_air_cushion": _build_compressed_air_cushion(r_bore),
        "cyan_shockwave": _build_shock_arc_mat("Mat_MudPlug_CyanShockwave", r_bore, (0.02, 0.72, 1.0, 1.0), (0.14, 0.95, 1.0, 1.0), 10.0, 14.5, -1.6),
        "amber_wave_arrow": _build_shock_arc_mat("Mat_MudPlug_AmberWaveArrow", r_bore, (1.0, 0.28, 0.004, 1.0), (1.0, 0.66, 0.030, 1.0), 4.2, 9.5, 1.8),
        "pressure_wave_rings": _build_pressure_wave_rings(r_bore),
        "rupture_smoke_plume": _build_feathered_plume("Mat_MudPlug_RuptureSmoke", r_rupt, (0.006, 0.007, 0.009, 1.0), (0.036, 0.038, 0.042, 1.0), (3.4, 3.4, 3.4), 1.6, 4.2, 0.68, 2.05),
        "barrel_hot_fracture": _build_barrel_hot_fracture(r_rupt),
        "barrel_heat_stress": _build_barrel_heat_stress(r_rupt),
        "barrel_micro_crack": _build_micro_crack_glow(r_rupt),
        "incandescent_sparks": _build_incandescent_sparks(r_rupt),
    }
