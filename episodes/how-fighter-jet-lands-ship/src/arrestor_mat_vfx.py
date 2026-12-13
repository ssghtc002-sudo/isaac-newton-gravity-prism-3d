"""arrestor_mat_vfx.py — Blender 5.3 Node Helpers & Shadow-Bypassed VFX Shaders (Ep #17, <= 340 lines).

100% local-space (`TexCoord.Object`, `coord_object=None` on moving VFX), Blender 5.3 safe `ShaderNodeMix`
(`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA), 2-stage domain-warped organic 3D `Noise` (ZERO
`Voronoi(DISTANCE_TO_EDGE)`, ZERO `ShaderNodeVolumePrincipled`), AgX molten amber `(1.0, 0.48, 0.03)`,
and 100% `LightPath.Is Shadow Ray -> Transparent BSDF` bypass on all transparent/VFX materials.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

AMBER_DEEP: RGBA = (1.0, 0.36, 0.008, 1.0)
SPARK_AMBER: RGBA = (1.0, 0.48, 0.030, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.68, 0.035, 1.0)
AMBER_CORE: RGBA = (1.0, 0.90, 0.36, 1.0)
MACH_BLUE_RIM: RGBA = (0.42, 0.62, 1.0, 1.0)
HYDRAULIC_CRIMSON: RGBA = (0.72, 0.065, 0.014, 1.0)
HYDRAULIC_AMBER: RGBA = (1.0, 0.42, 0.022, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots: return None
    for k in keys:
        if local_roots.get(k) is not None: return local_roots[k]
    return local_roots.get("env") or next((v for v in local_roots.values() if v is not None), None)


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
                inp = bsdf.inputs[nm]; dv = inp.default_value
                inp.default_value = float(value[0]) if (isinstance(value, tuple) and not hasattr(dv, "__len__")) else value
                break


def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None: tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None: return vec
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"])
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


def mix_n(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None: nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]


def add_bump(nt: Any, height_sock: Any, bsdf: Any | None, strength: float, distance: float, normal_in: Any = None) -> Any:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None: nt.links.new(normal_in, bp.inputs["Normal"])
    if bsdf is not None: nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return bp.outputs["Normal"]


def shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    lp, tr_sh, mix_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = tint
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(shader_sock, mix_sh.inputs[1]); nt.links.new(tr_sh.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


def domain_warped_noise(nt: Any, o_vec: Any, s1: float, amp: float, s2: float, detail: float = 7.5, rough: float = 0.62, dist: float = 1.25) -> Any:
    n1 = noise(nt, o_vec, s1, detail=4.5, rough=0.58, dist=0.65).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _facing_core(nt: Any, blend: float = 0.44, power: float = 1.50) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=power, clamp=True)


def _add_em_bypass(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(col_sock, em.inputs["Color"]); nt.links.new(str_sock, em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)


def _build_afterburner_plume() -> bpy.types.Material:
    """Tight deep-cobalt/amber supersonic outer exhaust sheath (zero lavender wash, visible from side & rear-3/4)."""
    mat, nt, out = new_mat("Mat_Arrestor_Afterburner_Plume")
    raw_v = obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(raw_v, sep.inputs["Vector"])
    exit_fade = map_range(nt, sep.outputs["X"], -0.20, -0.01, 1.0, 0.18, "SMOOTHSTEP")
    tail_fade = math_n(nt, "POWER", map_range(nt, sep.outputs["X"], -4.10, -0.12, 0.0, 1.0, "SMOOTHSTEP"), v1=1.45, clamp=True)
    axial = math_n(nt, "MULTIPLY", exit_fade, tail_fade, clamp=True)
    turb = domain_warped_noise(nt, obj_vec(nt, None, (1.05, 2.6, 2.6)), 2.8, 0.12, 7.2, detail=5.5, rough=0.58, dist=0.80)
    core = _facing_core(nt, 0.42, 2.45)
    view_f = map_range(nt, core, 0.0, 1.0, 0.14, 1.0, "SMOOTHSTEP")
    shear = math_n(nt, "MULTIPLY", view_f, map_range(nt, turb, 0.24, 0.84, 0.40, 0.92, "SMOOTHSTEP"), clamp=True)
    c_env = mix_n(nt, "RGBA", map_range(nt, core, 0.18, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.04, 0.16, 0.88, 1.0), (0.09, 0.30, 0.96, 1.0))
    c_warm = mix_n(nt, "RGBA", math_n(nt, "MULTIPLY", core, map_range(nt, sep.outputs["X"], -2.6, -0.05, 0.0, 0.68, "SMOOTHSTEP"), clamp=True), (0.09, 0.30, 0.96, 1.0), (1.0, 0.44, 0.018, 1.0), a_sock=c_env)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "Afterburner_Strength", 2.6
    _add_em_bypass(nt, c_warm, math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", shear, axial), val.outputs[0]), out)
    return mat


def _build_afterburner_core() -> bpy.types.Material:
    """5-6 sharp molten amber-gold Mach shock diamonds (Scale 1.75, POWER 3.2, Strength 14, clear dark gaps, rear-3/4 visible)."""
    mat, nt, out = new_mat("Mat_Arrestor_Afterburner_Core")
    raw_v = obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(raw_v, sep.inputs["Vector"])
    axial = math_n(nt, "POWER", map_range(nt, sep.outputs["X"], -3.45, -0.04, 0.0, 1.0, "SMOOTHSTEP"), v1=1.20, clamp=True)
    turb = domain_warped_noise(nt, obj_vec(nt, None, (1.2, 3.2, 3.2)), 3.0, 0.08, 7.2, detail=4.5, rough=0.56, dist=0.55)
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "X", "SIN"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 1.75, 0.16, 1.2
    nt.links.new(raw_v, wv.inputs["Vector"])
    peak = math_n(nt, "POWER", map_range(nt, wv.outputs["Fac"], 0.42, 0.98, 0.0, 1.0, "SMOOTHSTEP"), v1=3.2, clamp=True)
    spine = math_n(nt, "MULTIPLY", math_n(nt, "ADD", v0=0.04, s1=math_n(nt, "MULTIPLY", peak, v1=0.96), clamp=True), map_range(nt, turb, 0.18, 0.85, 0.72, 1.0, "SMOOTHSTEP"), clamp=True)
    view_f = map_range(nt, _facing_core(nt, 0.42, 1.85), 0.0, 1.0, 0.28, 1.0, "SMOOTHSTEP")
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", view_f, spine, clamp=True), axial, clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, peak, 0.15, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.46, 0.018, 1.0), (1.0, 0.72, 0.06, 1.0))
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "Afterburner_Core_Strength", 14.0
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_emissive_vfx(name: str, val_name: str, scale: VEC3, s1: float, amp: float, s2: float, blend: float, pwr: float, default_v: float, c_lo: RGBA, c_hi: RGBA) -> bpy.types.Material:
    mat, nt, out = new_mat(name)
    turb = domain_warped_noise(nt, obj_vec(nt, None, scale), s1, amp, s2, detail=5.5, rough=0.60)
    sig = math_n(nt, "MULTIPLY", _facing_core(nt, blend, pwr), map_range(nt, turb, 0.20, 0.80, 0.54, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, sig, 0.30, 0.90, 0.0, 1.0, "SMOOTHSTEP"), c_lo, c_hi)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = val_name, default_v
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_wire_tension_glow() -> bpy.types.Material:
    """Vivid warm amber-gold traveling tension wave pulses racing along BOTH arms of taut Wire #3."""
    mat, nt, out = new_mat("Mat_Arrestor_Wire_Tension_Glow")
    raw_v = obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(raw_v, sep.inputs["Vector"])
    phase_v = nt.nodes.new("ShaderNodeValue"); phase_v.name, phase_v.outputs[0].default_value = "Wire_Pulse_Phase", 0.0
    heat_v = nt.nodes.new("ShaderNodeValue"); heat_v.name, heat_v.outputs[0].default_value = "Wire_Heat_Glow", 0.0
    dist_apex = math_n(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["X"], clamp=True)
    arg = math_n(nt, "SUBTRACT", math_n(nt, "MULTIPLY", dist_apex, v1=18.85), phase_v.outputs[0])
    wave = map_range(nt, math_n(nt, "SINE", arg), -1.0, 1.0, 0.0, 1.0)
    crest = math_n(nt, "POWER", map_range(nt, wave, 0.32, 0.96, 0.0, 1.0, "SMOOTHSTEP"), v1=1.8, clamp=True)
    sig = math_n(nt, "MULTIPLY", _facing_core(nt, 0.42, 1.35), math_n(nt, "ADD", v0=0.28, s1=math_n(nt, "MULTIPLY", crest, v1=2.25)))
    col = mix_n(nt, "RGBA", crest, (1.0, 0.38, 0.012, 1.0), (1.0, 0.72, 0.06, 1.0))
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, heat_v.outputs[0]), out)
    return mat


def _build_tire_smoke() -> bpy.types.Material:
    """Swirling burnt-rubber blue-charcoal tire smoke (Opacity 0.55..0.65, soft edge falloff, zero cotton balls)."""
    mat, nt, out = new_mat("Mat_Arrestor_Tire_Smoke")
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (2.6, 2.6, 2.6)), 4.6, 0.28, 11.5, detail=7.5, rough=0.68, dist=1.35)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    edge_soft = math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=2.10, clamp=True), map_range(nt, dot_ni, 0.20, 0.84, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    op_v = nt.nodes.new("ShaderNodeValue"); op_v.name, op_v.outputs[0].default_value = "Tire_Smoke_Opacity", 0.60
    raw_a = math_n(nt, "MULTIPLY", edge_soft, map_range(nt, wisp, 0.34, 0.78, 0.0, 0.78, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, (0.18, 0.21, 0.25, 1.0), (0.42, 0.46, 0.52, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.01), (("Sheen Weight",), 0.0)))
    tr, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_n(nt, "MULTIPLY", raw_a, op_v.outputs[0], clamp=True), mix_sh.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    shadow_bypass(nt, mix_sh.outputs["Shader"], out)
    return mat


def inject_deck_xray_glass(nt: Any, opaque_sock: Any, out: Any, env_root: Any, alpha_xray: float = 0.03, grid_strength: float = 0.0) -> Any:
    """Single-sided crystal-clear X-ray deck cutaway strictly inside Mk 7 bay footprint (X=12.2..38.4, Y=-5.6..+5.2)."""
    vec = obj_vec(nt, env_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs["Vector"])
    wx = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], 12.2, 12.9, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["X"], 37.7, 38.4, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    wy = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Y"], -5.6, -5.0, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Y"], 4.6, 5.2, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    w_xy = math_n(nt, "MULTIPLY", wx, wy, clamp=True)
    xv = nt.nodes.new("ShaderNodeValue"); xv.name, xv.outputs[0].default_value = "Deck_XRay_Factor", 0.0
    mask = math_n(nt, "MULTIPLY", xv.outputs[0], w_xy, clamp=True)
    glass = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(glass, ((("Base Color",), (0.08, 0.22, 0.34, 1.0)), (("Roughness",), 0.14), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.05), (("Coat Weight", "Clearcoat"), 0.0)))
    tr_g, mix_g = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_g.inputs["Color"].default_value, mix_g.inputs["Fac"].default_value = (1.0, 1.0, 1.0, 1.0), min(0.05, float(alpha_xray))
    nt.links.new(tr_g.outputs["BSDF"], mix_g.inputs[1]); nt.links.new(glass.outputs["BSDF"], mix_g.inputs[2])
    lp, geom = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeNewGeometry")
    # Sleek thin understated beveled cutaway rim (NO loud neon-cyan border or wireframe grid!)
    border = math_n(nt, "MULTIPLY", map_range(nt, w_xy, 0.14, 0.48, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, w_xy, 0.48, 0.84, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    em_str = math_n(nt, "MULTIPLY", lp.outputs["Is Camera Ray"], math_n(nt, "MULTIPLY", border, v1=(0.55 if grid_strength >= 0.0 else 0.0)))
    em_x, add_x = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    em_x.inputs["Color"].default_value = (0.34, 0.58, 0.72, 1.0)
    nt.links.new(em_str, em_x.inputs["Strength"]); nt.links.new(mix_g.outputs["Shader"], add_x.inputs[0]); nt.links.new(em_x.outputs["Emission"], add_x.inputs[1])
    # Single-sided & top-face only: Backfacing OR Z < -0.02 -> 100% pure crystal-clear Transparent BSDF!
    is_under = map_range(nt, sep.outputs["Z"], -0.025, -0.015, 1.0, 0.0)
    cull_back = math_n(nt, "MAXIMUM", geom.outputs["Backfacing"], is_under, clamp=True)
    tr_cull, mix_1s = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cull_back, mix_1s.inputs["Fac"]); nt.links.new(add_x.outputs["Shader"], mix_1s.inputs[1]); nt.links.new(tr_cull.outputs["BSDF"], mix_1s.inputs[2])
    mix_x, tr_s, mix_s = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mask, mix_x.inputs["Fac"]); nt.links.new(opaque_sock, mix_x.inputs[1]); nt.links.new(mix_1s.outputs["Shader"], mix_x.inputs[2])
    nt.links.new(math_n(nt, "MULTIPLY", lp.outputs["Is Shadow Ray"], mask, clamp=True), mix_s.inputs["Fac"])
    nt.links.new(mix_x.outputs["Shader"], mix_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mix_s.inputs[2]); nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return xv


def _build_hydraulic_fluid() -> bpy.types.Material:
    """Glossy deep ruby-crimson pressurized hydraulic oil (Hydraulic_Glow 0.25..0.55 max, zero blown-out peach)."""
    mat, nt, out = new_mat("Mat_Arrestor_Hydraulic_Fluid")
    flow = domain_warped_noise(nt, obj_vec(nt, None, (1.4, 5.2, 5.2)), 3.6, 0.22, 11.0, detail=7.0, rough=0.58, dist=1.45)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", flow, (0.28, 0.025, 0.004, 1.0), (0.52, 0.085, 0.008, 1.0)), bsdf.inputs["Base Color"])
    add_bump(nt, flow, bsdf, 0.16, 0.004)
    gv = nt.nodes.new("ShaderNodeValue"); gv.name, gv.outputs[0].default_value = "Hydraulic_Glow", 0.42
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, flow, 0.28, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (0.68, 0.075, 0.006, 1.0), (0.85, 0.12, 0.008, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, flow, 0.22, 0.86, 0.82, 1.06, "SMOOTHSTEP"), gv.outputs[0]), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Roughness",), 0.05), (("Metallic",), 0.0), (("IOR",), 1.46), (("Specular IOR Level", "Specular"), 0.76), (("Coat Weight", "Clearcoat"), 0.92), (("Coat Roughness", "Clearcoat Roughness"), 0.025), (("Transmission Weight", "Transmission"), 0.20)))
    shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(0.58, 0.08, 0.02, 1.0))
    return mat


def _build_hydraulic_arrow() -> bpy.types.Material:
    """High-contrast bright amber-gold pressure chevrons (Hyd_Arrow_Glow 3.2..4.0) popping crisply over deep ruby oil."""
    mat, nt, out = new_mat("Mat_Arrestor_Hydraulic_Arrow")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    gv = nt.nodes.new("ShaderNodeValue"); gv.name, gv.outputs[0].default_value = "Hyd_Arrow_Glow", 3.6
    nt.links.new(gv.outputs[0], bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Base Color",), (1.0, 0.82, 0.14, 1.0)), (("Roughness",), 0.14), (("Metallic",), 0.12), (("Emission Color", "Emission"), (1.0, 0.78, 0.10, 1.0))))
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_gold_highlight() -> bpy.types.Material:
    mat, nt, bsdf, _ = new_mat("Mat_Arrestor_Gold_Highlight", principled=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    glow = nt.nodes.new("ShaderNodeValue"); glow.name, glow.outputs[0].default_value = "Highlight_Glow", 0.0
    nt.links.new(math_n(nt, "MULTIPLY", glow.outputs[0], map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.52, 1.35)), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Base Color",), (0.86, 0.64, 0.16, 1.0)), (("Metallic",), 0.88), (("Roughness",), 0.22), (("Specular IOR Level", "Specular"), 0.56), (("Specular Tint",), (0.94, 0.76, 0.30, 1.0)), (("Emission Color", "Emission"), AMBER_GOLD)))
    return mat


def _build_stencil_brand() -> bpy.types.Material:
    mat, nt, bsdf, _ = new_mat("Mat_Arrestor_Stencil_Brand", principled=True)
    grain = noise(nt, obj_vec(nt, None, (22.0, 22.0, 22.0)), 18.0, detail=6.0, rough=0.62).outputs["Fac"]
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, grain, 0.28, 0.78, 0.0, 1.0), (0.72, 0.74, 0.76, 1.0), (0.90, 0.91, 0.92, 1.0)), bsdf.inputs["Base Color"])
    add_bump(nt, grain, bsdf, 0.14, 0.0003)
    set_bsdf(bsdf, ((("Metallic",), 0.12), (("Roughness",), 0.46), (("Specular IOR Level", "Specular"), 0.32), (("Specular Tint",), (0.55, 0.56, 0.58, 1.0)), (("Sheen Weight",), 0.02)))
    return mat


def _build_worklight_tungsten() -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_Arrestor_Worklight_Tungsten")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), (1.0, 0.78, 0.44, 1.0)), (("Roughness",), 0.14), (("Emission Color", "Emission"), (1.0, 0.64, 0.24, 1.0)), (("Emission Strength",), 18.0)))
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_hud_green() -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_Arrestor_HUD_Green")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), (0.12, 0.95, 0.34, 1.0)), (("Roughness",), 0.05), (("Transmission Weight", "Transmission"), 0.72), (("Emission Color", "Emission"), (0.14, 1.0, 0.36, 1.0)), (("Emission Strength",), 4.2)))
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    _ = local_roots
    return {
        "afterburner_plume": _build_afterburner_plume(),
        "afterburner_core": _build_afterburner_core(),
        "spark_amber": _build_emissive_vfx("Mat_Arrestor_Spark_Amber", "Spark_Strength", (6.0, 6.0, 6.0), 5.0, 0.08, 14.0, 0.34, 0.85, 20.0, (1.0, 0.28, 0.004, 1.0), (1.0, 0.72, 0.14, 1.0)),
        "tire_smoke": _build_tire_smoke(),
        "hydraulic_fluid": _build_hydraulic_fluid(),
        "hydraulic_arrow": _build_hydraulic_arrow(),
        "gold_highlight": _build_gold_highlight(),
        "stencil_brand": _build_stencil_brand(),
        "wire_tension_glow": _build_wire_tension_glow(),
        "worklight_tungsten": _build_worklight_tungsten(),
        "hud_green": _build_hud_green(),
    }


