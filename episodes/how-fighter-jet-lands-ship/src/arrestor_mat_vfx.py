"""arrestor_mat_vfx.py — Blender 5.3 Node Helpers & Shadow-Bypassed AgX VFX Shaders (Ep #17, <= 345 lines)."""
from __future__ import annotations
from typing import Any
import bpy  # type: ignore[import-not-found]

RGBA, VEC3 = tuple[float, float, float, float], tuple[float, float, float]
AMBER_DEEP: RGBA = (1.0, 0.36, 0.008, 1.0)
SPARK_AMBER: RGBA = (1.0, 0.48, 0.030, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.68, 0.035, 1.0)
AMBER_CORE: RGBA = (1.0, 0.88, 0.28, 1.0)
MACH_BLUE_RIM: RGBA = (0.24, 0.50, 1.0, 1.0)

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

def _dot_ni_feather(nt: Any, power: float = 2.10, lo: float = 0.14, hi: float = 0.88) -> Any:
    """True volumetric edge feathering `abs(dot(N, I))^power` -> strictly 0.000 at silhouette edges."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    return math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=power, clamp=True), map_range(nt, dot_ni, lo, hi, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)

def _facing_core(nt: Any, blend: float = 0.44, power: float = 1.50) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=power, clamp=True)

def _add_em_bypass(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(col_sock, em.inputs["Color"]); nt.links.new(str_sock, em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)


def _build_afterburner_plume() -> bpy.types.Material:
    """Feathered AgX outer supersonic afterburner sheath (`abs(dot(N,I))^2.1`, molten amber-gold + subtle hot-blue rim, ZERO stripes)."""
    mat, nt, out = new_mat("Mat_Arrestor_Afterburner_Plume")
    raw_v = obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(raw_v, sep.inputs["Vector"])
    exit_f = map_range(nt, sep.outputs["X"], -0.22, -0.01, 1.0, 0.25, "SMOOTHSTEP")
    tail_f = math_n(nt, "POWER", map_range(nt, sep.outputs["X"], -3.90, -0.08, 0.0, 1.0, "SMOOTHSTEP"), v1=1.55, clamp=True)
    axial = math_n(nt, "MULTIPLY", exit_f, tail_f, clamp=True)
    turb = domain_warped_noise(nt, obj_vec(nt, None, (0.85, 2.4, 2.4)), 2.4, 0.16, 6.4, detail=5.5, rough=0.60, dist=0.85)
    feath = _dot_ni_feather(nt, power=2.10, lo=0.14, hi=0.88)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", feath, map_range(nt, turb, 0.22, 0.84, 0.42, 1.0, "SMOOTHSTEP"), clamp=True), axial, clamp=True)
    warm_m = math_n(nt, "MULTIPLY", feath, map_range(nt, sep.outputs["X"], -3.2, -0.05, 0.35, 1.0, "SMOOTHSTEP"), clamp=True)
    col_b = mix_n(nt, "RGBA", map_range(nt, warm_m, 0.08, 0.55, 0.0, 1.0, "SMOOTHSTEP"), (0.14, 0.34, 0.96, 1.0), AMBER_DEEP)
    col = mix_n(nt, "RGBA", map_range(nt, warm_m, 0.48, 0.92, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD, a_sock=col_b)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "Afterburner_Strength", 2.1
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_afterburner_core() -> bpy.types.Material:
    """Feathered hot-blue/amber supersonic inner core cone (`abs(dot(N,I))^2.1`, ZERO TexWave periodic rings!)."""
    mat, nt, out = new_mat("Mat_Arrestor_Afterburner_Core")
    raw_v = obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(raw_v, sep.inputs["Vector"])
    axial = math_n(nt, "POWER", map_range(nt, sep.outputs["X"], -2.90, -0.04, 0.0, 1.0, "SMOOTHSTEP"), v1=1.35, clamp=True)
    turb = domain_warped_noise(nt, obj_vec(nt, None, (0.95, 2.8, 2.8)), 2.8, 0.12, 6.8, detail=5.0, rough=0.58, dist=0.70)
    feath = _dot_ni_feather(nt, power=2.15, lo=0.16, hi=0.90)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", feath, map_range(nt, turb, 0.20, 0.85, 0.60, 1.0, "SMOOTHSTEP"), clamp=True), axial, clamp=True)
    throat_blue = map_range(nt, sep.outputs["X"], -1.35, -0.08, 0.0, 0.55, "SMOOTHSTEP")
    c_gold = mix_n(nt, "RGBA", map_range(nt, feath, 0.25, 0.85, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    col = mix_n(nt, "RGBA", throat_blue, AMBER_GOLD, MACH_BLUE_RIM, a_sock=c_gold)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "Afterburner_Core_Strength", 4.8
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_afterburner_diamond() -> bpy.types.Material:
    """Soft feathered 3D Mach shock-diamond focal pods (`abs(dot(N,I))^2.35`, molten amber-gold, zero hard edge)."""
    mat, nt, out = new_mat("Mat_Arrestor_Afterburner_Diamond")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (1.6, 3.2, 3.2)), 3.2, 0.10, 7.5, detail=4.5, rough=0.55, dist=0.50)
    feath = _dot_ni_feather(nt, power=2.35, lo=0.22, hi=0.94)
    sig = math_n(nt, "MULTIPLY", feath, map_range(nt, turb, 0.18, 0.86, 0.68, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, feath, 0.20, 0.88, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "Afterburner_Diamond_Strength", 10.5
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_flameholder_glow() -> bpy.types.Material:
    """Recessed glowing inner F414 afterburner flameholder ring (warm amber-orange glow animated with throttle)."""
    mat, nt, bsdf, _ = new_mat("Mat_Arrestor_Flameholder_Glow", principled=True)
    turb = noise(nt, obj_vec(nt, None, (8.0, 8.0, 8.0)), 6.0, detail=5.0, rough=0.60).outputs["Fac"]
    gv = nt.nodes.new("ShaderNodeValue"); gv.name, gv.outputs[0].default_value = "Flameholder_Glow", 8.5
    nt.links.new(mix_n(nt, "RGBA", turb, AMBER_DEEP, AMBER_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, turb, 0.2, 0.85, 0.70, 1.15), gv.outputs[0]), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Base Color",), (0.04, 0.035, 0.035, 1.0)), (("Metallic",), 0.88), (("Roughness",), 0.42)))
    return mat


def _build_emissive_vfx(name: str, val_name: str, scale: VEC3, s1: float, amp: float, s2: float, blend: float, pwr: float, default_v: float, c_lo: RGBA, c_hi: RGBA) -> bpy.types.Material:
    mat, nt, out = new_mat(name)
    turb = domain_warped_noise(nt, obj_vec(nt, None, scale), s1, amp, s2, detail=5.5, rough=0.60)
    sig = math_n(nt, "MULTIPLY", _facing_core(nt, blend, pwr), map_range(nt, turb, 0.20, 0.80, 0.56, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, sig, 0.28, 0.90, 0.0, 1.0, "SMOOTHSTEP"), c_lo, c_hi)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = val_name, default_v
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_wire_tension_glow() -> bpy.types.Material:
    """Vivid racing amber-gold kinetic tension pulses along taut Wire #3 & feed cables into deck sheaves."""
    mat, nt, out = new_mat("Mat_Arrestor_Wire_Tension_Glow")
    raw_v = obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(raw_v, sep.inputs["Vector"])
    phase_v = nt.nodes.new("ShaderNodeValue"); phase_v.name, phase_v.outputs[0].default_value = "Wire_Pulse_Phase", 0.0
    heat_v = nt.nodes.new("ShaderNodeValue"); heat_v.name, heat_v.outputs[0].default_value = "Wire_Heat_Glow", 0.0
    dist_apex = math_n(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["X"], clamp=True)
    arg1 = math_n(nt, "SUBTRACT", math_n(nt, "MULTIPLY", dist_apex, v1=25.13), phase_v.outputs[0])
    arg2 = math_n(nt, "SUBTRACT", math_n(nt, "MULTIPLY", dist_apex, v1=50.26), math_n(nt, "MULTIPLY", phase_v.outputs[0], v1=1.6))
    c1 = math_n(nt, "POWER", map_range(nt, map_range(nt, math_n(nt, "SINE", arg1), -1.0, 1.0, 0.0, 1.0), 0.25, 0.96, 0.0, 1.0, "SMOOTHSTEP"), v1=1.8, clamp=True)
    c2 = math_n(nt, "POWER", map_range(nt, map_range(nt, math_n(nt, "SINE", arg2), -1.0, 1.0, 0.0, 1.0), 0.42, 0.98, 0.0, 1.0, "SMOOTHSTEP"), v1=2.2, clamp=True)
    crest = math_n(nt, "MAXIMUM", c1, math_n(nt, "MULTIPLY", c2, v1=0.65), clamp=True)
    sig = math_n(nt, "MULTIPLY", _dot_ni_feather(nt, power=1.55, lo=0.12, hi=0.86), math_n(nt, "ADD", v0=0.34, s1=math_n(nt, "MULTIPLY", crest, v1=1.25)))
    col_a = mix_n(nt, "RGBA", crest, AMBER_DEEP, AMBER_GOLD)
    col = mix_n(nt, "RGBA", map_range(nt, crest, 0.65, 1.0, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, AMBER_CORE, a_sock=col_a)
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, heat_v.outputs[0]), out)
    return mat


def _build_tire_smoke() -> bpy.types.Material:
    """Soft feathered multi-shell burnt-rubber tire smoke (`abs(dot(N,I))^2.1 * domain_warped_noise`, `shadow_bypass`, `alpha <= 0.45`)."""
    mat, nt, out = new_mat("Mat_Arrestor_Tire_Smoke")
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (1.6, 1.6, 1.6)), 2.8, 0.22, 6.2, detail=6.5, rough=0.62, dist=0.90)
    edge_soft = _dot_ni_feather(nt, power=2.10, lo=0.18, hi=0.90)
    op_v = nt.nodes.new("ShaderNodeValue"); op_v.name, op_v.outputs[0].default_value = "Tire_Smoke_Opacity", 0.38
    raw_a = math_n(nt, "MULTIPLY", edge_soft, map_range(nt, wisp, 0.24, 0.80, 0.0, 0.78, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, (0.46, 0.49, 0.54, 1.0), (0.76, 0.79, 0.84, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.01), (("Sheen Weight",), 0.0)))
    tr, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_n(nt, "MINIMUM", math_n(nt, "MULTIPLY", raw_a, op_v.outputs[0], clamp=True), v1=0.45, clamp=True), mix_sh.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    shadow_bypass(nt, mix_sh.outputs["Shader"], out)
    return mat


def inject_deck_xray_glass(nt: Any, opaque_sock: Any, out: Any, env_root: Any, alpha_xray: float = 0.0, grid_strength: float = -1.0) -> Any:
    """100% pure crystal-clear deck cutaway strictly inside Mk 7 bay (X=12.4..38.2, Y=-5.4..+5.0) — ZERO blurry foreground glass slab!"""
    _ = (alpha_xray, grid_strength)
    vec = obj_vec(nt, env_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs["Vector"])
    wx = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], 12.35, 12.50, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["X"], 38.10, 38.25, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    wy = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Y"], -5.45, -5.30, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Y"], 4.90, 5.05, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    w_xy = math_n(nt, "MULTIPLY", wx, wy, clamp=True)
    xv = nt.nodes.new("ShaderNodeValue"); xv.name, xv.outputs[0].default_value = "Deck_XRay_Factor", 0.0
    mask = math_n(nt, "MULTIPLY", xv.outputs[0], w_xy, clamp=True)
    tr_clear, mix_x = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_clear.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(mask, mix_x.inputs["Fac"])
    nt.links.new(opaque_sock, mix_x.inputs[1]); nt.links.new(tr_clear.outputs["BSDF"], mix_x.inputs[2])
    nt.links.new(mix_x.outputs["Shader"], out.inputs["Surface"])
    return xv


def _build_hydraulic_fluid() -> bpy.types.Material:
    """Translucent pressurized cyan/gold surging hydraulic fluid (`Transmission 0.84 + VolumeAbsorption`, ZERO flat peach glow!)."""
    mat, nt, out = new_mat("Mat_Arrestor_Hydraulic_Fluid")
    o_vec = obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(o_vec, sep.inputs["Vector"])
    flow = domain_warped_noise(nt, obj_vec(nt, None, (1.6, 5.2, 5.2)), 3.0, 0.22, 8.8, detail=6.0, rough=0.56, dist=1.15)
    surge = math_n(nt, "MAXIMUM", map_range(nt, flow, 0.56, 0.86, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["X"], 0.72, 1.0, 0.0, 0.82, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", flow, (0.02, 0.56, 0.88, 1.0), (0.14, 0.88, 1.0, 1.0)), bsdf.inputs["Base Color"])
    add_bump(nt, flow, bsdf, 0.10, 0.0028)
    gv = nt.nodes.new("ShaderNodeValue"); gv.name, gv.outputs[0].default_value = "Hydraulic_Glow", 1.85
    em_col = mix_n(nt, "RGBA", surge, (0.04, 0.76, 1.0, 1.0), (1.0, 0.74, 0.10, 1.0))
    nt.links.new(em_col, bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", gv.outputs[0], map_range(nt, flow, 0.18, 0.88, 0.42, 1.28, "SMOOTHSTEP")), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Roughness",), 0.035), (("Metallic",), 0.0), (("IOR",), 1.46), (("Transmission Weight", "Transmission"), 0.84), (("Specular IOR Level", "Specular"), 0.66), (("Coat Weight", "Clearcoat"), 0.70), (("Coat Roughness", "Clearcoat Roughness"), 0.02)))
    shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(0.35, 0.82, 0.96, 1.0))
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value, va.inputs["Density"].default_value = (0.04, 0.62, 0.94, 1.0), 1.65
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_cutaway_glass() -> bpy.types.Material:
    """TIR-proof thick beveled borosilicate hydraulic cylinder sight-glass (`Transparent + Fresnel Glass`, shadow_bypass)."""
    mat, nt, out = new_mat("Mat_Arrestor_Cutaway_Glass")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.22
    tr, gl, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (0.95, 0.98, 1.0, 1.0)
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.86, 0.95, 1.0, 1.0), 0.025
    nt.links.new(map_range(nt, lw.outputs["Fresnel"], 0.0, 1.0, 0.05, 0.36, "SMOOTHSTEP"), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(gl.outputs["BSDF"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out, tint=(0.96, 0.98, 1.0, 1.0))
    return mat


def _build_hydraulic_arrow() -> bpy.types.Material:
    """Glowing cyan-to-gold kinetic flow chevrons surging through the Mk 7 hydraulic chamber into CRCV."""
    mat, nt, out = new_mat("Mat_Arrestor_Hydraulic_Arrow")
    gv = nt.nodes.new("ShaderNodeValue"); gv.name, gv.outputs[0].default_value = "Hyd_Arrow_Glow", 4.6
    feath = _dot_ni_feather(nt, power=1.15, lo=0.06, hi=0.80)
    col = mix_n(nt, "RGBA", feath, (0.08, 0.88, 1.0, 1.0), (1.0, 0.80, 0.14, 1.0))
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", map_range(nt, feath, 0.0, 1.0, 0.55, 1.15), gv.outputs[0]), out)
    return mat


def _build_gold_highlight() -> bpy.types.Material:
    mat, nt, bsdf, _ = new_mat("Mat_Arrestor_Gold_Highlight", principled=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    glow = nt.nodes.new("ShaderNodeValue"); glow.name, glow.outputs[0].default_value = "Highlight_Glow", 0.0
    nt.links.new(math_n(nt, "MULTIPLY", glow.outputs[0], map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.52, 1.35)), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Base Color",), (0.90, 0.68, 0.18, 1.0)), (("Metallic",), 0.90), (("Roughness",), 0.20), (("Specular IOR Level", "Specular"), 0.58), (("Specular Tint",), (0.96, 0.80, 0.34, 1.0)), (("Emission Color", "Emission"), AMBER_GOLD)))
    return mat


def _build_stencil_brand() -> bpy.types.Material:
    """Crisp high-contrast matte white `'GOYAL S MO HOOK-3'` stencil readable even under tail shadow."""
    mat, nt, bsdf, _ = new_mat("Mat_Arrestor_Stencil_Brand", principled=True)
    grain = noise(nt, obj_vec(nt, None, (22.0, 22.0, 22.0)), 18.0, detail=6.0, rough=0.62).outputs["Fac"]
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, grain, 0.28, 0.78, 0.0, 1.0), (0.84, 0.86, 0.88, 1.0), (0.96, 0.97, 0.98, 1.0)), bsdf.inputs["Base Color"])
    add_bump(nt, grain, bsdf, 0.12, 0.0003)
    set_bsdf(bsdf, ((("Metallic",), 0.08), (("Roughness",), 0.44), (("Specular IOR Level", "Specular"), 0.34), (("Emission Color", "Emission"), (0.92, 0.94, 0.96, 1.0)), (("Emission Strength",), 0.09), (("Sheen Weight",), 0.02)))
    return mat


def _build_simple_emissive(name: str, base: RGBA, em_col: RGBA, em_str: float, rough: float = 0.14, trans: float = 0.0, val_name: str = "") -> bpy.types.Material:
    mat, nt, out = new_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    specs: list[tuple[tuple[str, ...], Any]] = [(("Base Color",), base), (("Roughness",), rough), (("Emission Color", "Emission"), em_col)]
    if trans > 0.0: specs.append((("Transmission Weight", "Transmission"), trans))
    if val_name:
        lv = nt.nodes.new("ShaderNodeValue"); lv.name, lv.outputs[0].default_value = val_name, em_str
        nt.links.new(lv.outputs[0], bsdf.inputs["Emission Strength"])
    else: specs.append((("Emission Strength",), em_str))
    set_bsdf(bsdf, tuple(specs))
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    _ = local_roots
    return {
        "afterburner_plume": _build_afterburner_plume(), "afterburner_core": _build_afterburner_core(),
        "afterburner_diamond": _build_afterburner_diamond(), "flameholder_glow": _build_flameholder_glow(),
        "spark_amber": _build_emissive_vfx("Mat_Arrestor_Spark_Amber", "Spark_Strength", (6.0, 6.0, 6.0), 5.0, 0.08, 14.0, 0.30, 0.85, 22.0, (1.0, 0.44, 0.012, 1.0), (1.0, 0.82, 0.22, 1.0)),
        "spark_ember": _build_emissive_vfx("Mat_Arrestor_Spark_Ember", "Ember_Strength", (6.0, 6.0, 6.0), 5.0, 0.10, 14.0, 0.34, 0.95, 16.0, (1.0, 0.24, 0.004, 1.0), (1.0, 0.56, 0.035, 1.0)),
        "tire_smoke": _build_tire_smoke(), "hydraulic_fluid": _build_hydraulic_fluid(), "cutaway_glass": _build_cutaway_glass(),
        "hydraulic_arrow": _build_hydraulic_arrow(), "gold_highlight": _build_gold_highlight(),
        "stencil_brand": _build_stencil_brand(), "wire_tension_glow": _build_wire_tension_glow(),
        "worklight_tungsten": _build_simple_emissive("Mat_Arrestor_Worklight_Tungsten", (1.0, 0.84, 0.54, 1.0), (1.0, 0.72, 0.34, 1.0), 22.0),
        "worklight_led": _build_simple_emissive("Mat_Arrestor_Worklight_LED", (0.92, 0.97, 1.0, 1.0), (0.88, 0.96, 1.0, 1.0), 18.0),
        "landing_light": _build_simple_emissive("Mat_Arrestor_LandingLight", (1.0, 0.94, 0.80, 1.0), (1.0, 0.86, 0.58, 1.0), 28.0, 0.06, 0.0, "LandingLight_Strength"),
        "hud_green": _build_simple_emissive("Mat_Arrestor_HUD_Green", (0.12, 0.95, 0.34, 1.0), (0.14, 1.0, 0.36, 1.0), 4.6, 0.05, 0.72),
        "nav_light_red": _build_simple_emissive("Mat_Arrestor_NavLight_Red", (1.0, 0.10, 0.05, 1.0), (1.0, 0.08, 0.03, 1.0), 18.0, 0.06),
        "nav_light_green": _build_simple_emissive("Mat_Arrestor_NavLight_Green", (0.08, 1.0, 0.32, 1.0), (0.06, 1.0, 0.28, 1.0), 18.0, 0.06),
        "nav_light_strobe": _build_simple_emissive("Mat_Arrestor_NavLight_Strobe", (1.0, 0.96, 0.88, 1.0), (1.0, 0.95, 0.85, 1.0), 22.0, 0.05),
    }
