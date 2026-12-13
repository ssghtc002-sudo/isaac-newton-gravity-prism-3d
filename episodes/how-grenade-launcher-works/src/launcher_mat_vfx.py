"""launcher_mat_vfx.py — Blender 5.3 Node Helpers, Transparent X-Ray & AgX Shadow-Bypassed VFX Shaders (Ep #19, <= 350 lines)."""
from __future__ import annotations

from typing import Any
import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

# AgX-Calibrated Molten Amber-Gold, Fiery Orange & Emerald-Cyan Palette (ZERO salmon-pink under AgX)
AMBER_DEEP: RGBA = (1.0, 0.36, 0.008, 1.0)
AMBER_FIERY: RGBA = (1.0, 0.48, 0.018, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.68, 0.035, 1.0)
WHITE_GOLD: RGBA = (1.0, 0.94, 0.45, 1.0)
SOOT_VOLCANIC: RGBA = (0.010, 0.009, 0.009, 1.0)
CYAN_OPTICAL: RGBA = (0.08, 0.84, 1.0, 1.0)
EMERALD_CYAN: RGBA = (0.04, 0.92, 0.72, 1.0)
XRAY_STEEL_RIM: RGBA = (0.34, 0.80, 1.0, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots: return None
    for k in keys:
        if local_roots.get(k) is not None: return local_roots[k]
    return local_roots.get("env") or next((v for v in local_roots.values() if v is not None), None)

def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled: return mat, nt, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out

def set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs and hasattr(bsdf.inputs[nm], "default_value"):
                dv = bsdf.inputs[nm].default_value
                bsdf.inputs[nm].default_value = float(value[0]) if (isinstance(value, tuple) and not hasattr(dv, "__len__")) else value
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
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = op; nt.links.new(s0, vm.inputs[0])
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
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
    if dtype == "RGBA" and blend != "MIX": mx.blend_type = blend
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None: nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]

def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float, normal_in: Any = None) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None: nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

def shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = tint; nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(shader_sock, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])

def domain_warped_noise(nt: Any, o_vec: Any, s1: float, amp: float, s2: float, detail: float = 6.5, rough: float = 0.62, dist: float = 1.15) -> Any:
    n1 = noise(nt, o_vec, s1, detail=4.0, rough=0.56, dist=0.55).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]

def _facing_core(nt: Any, blend: float = 0.44, power: float = 1.65) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=power, clamp=True)

def _add_em_bypass(nt: Any, col_sock: Any, str_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    tr.inputs["Color"].default_value = tint
    if isinstance(col_sock, tuple): em.inputs["Color"].default_value = col_sock
    else: nt.links.new(col_sock, em.inputs["Color"])
    nt.links.new(str_sock, em.inputs["Strength"]); nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)

def _val_node(nt: Any, name: str, val: float) -> Any:
    v = nt.nodes.new("ShaderNodeValue"); v.name, v.outputs[0].default_value = name, float(val)
    return v.outputs[0]


def _build_xray_glass() -> bpy.types.Material:
    """Crystal-clear Fresnel Transparent X-Ray Gun/Barrel/Warhead Shader (`pow(Facing, 3.2)` + shadow bypass)."""
    mat, nt, out = new_mat("Mat_M203_XRay_Glass")
    lw, lp, geom = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeNewGeometry")
    lw.inputs["Blend"].default_value = 0.42
    rim = math_n(nt, "POWER", lw.outputs["Facing"], v1=3.2, clamp=True)
    vis = math_n(nt, "MULTIPLY", lp.outputs["Is Camera Ray"], math_n(nt, "SUBTRACT", v0=1.0, s1=geom.outputs["Backfacing"], clamp=True), clamp=True)
    rim_str = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", rim, vis, clamp=True), _val_node(nt, "XRay_Rim_Strength", 1.55))
    tr, gl, mx_g = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.68, 0.84, 0.96, 1.0), 0.14
    nt.links.new(math_n(nt, "MULTIPLY", rim, math_n(nt, "MULTIPLY", vis, v1=0.22, clamp=True), clamp=True), mx_g.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx_g.inputs[1]); nt.links.new(gl.outputs["BSDF"], mx_g.inputs[2])
    em, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    em.inputs["Color"].default_value = XRAY_STEEL_RIM; nt.links.new(rim_str, em.inputs["Strength"])
    nt.links.new(mx_g.outputs["Shader"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)
    return mat


def _build_flow_arrow_mat() -> bpy.types.Material:
    """Glowing `@zackdfilms` 3D gas-bleed arrow (fiery amber tail -> emerald-cyan tip, shadow bypass)."""
    mat, nt, out = new_mat("Mat_FlowArrow_AmberCyan")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    col = mix_n(nt, "RGBA", map_range(nt, sep.outputs["Z"], 0.001, 0.0105, 0.0, 1.0, "SMOOTHSTEP"), AMBER_FIERY, EMERALD_CYAN)
    vs = _val_node(nt, "FlowArrow_Strength", 4.8)
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(col, em.inputs["Color"]); nt.links.new(vs, em.inputs["Strength"])
    nt.links.new(map_range(nt, vs, 0.0, 0.4, 0.0, 0.90, "SMOOTHSTEP"), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_hp_ignition_flash() -> bpy.types.Material:
    """Richer amber-gold 35,000 PSI copper cup ignition flash (peaked at 8.5, tight hot core)."""
    mat, nt, out = new_mat("Mat_Launcher_HP_Ignition_Flash")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (2.4, 3.2, 3.2)), 6.0, 0.14, 15.0, detail=6.0, rough=0.60, dist=1.15)
    sig = math_n(nt, "MULTIPLY", _facing_core(nt, 0.44, 1.75), map_range(nt, turb, 0.24, 0.82, 0.25, 1.0, "SMOOTHSTEP"), clamp=True)
    c1 = mix_n(nt, "RGBA", map_range(nt, sig, 0.08, 0.52, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.24, 0.004, 1.0), AMBER_GOLD)
    c2 = mix_n(nt, "RGBA", map_range(nt, sig, 0.68, 0.96, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, WHITE_GOLD, a_sock=c1)
    _add_em_bypass(nt, c2, math_n(nt, "MULTIPLY", sig, _val_node(nt, "HP_Flash_Strength", 8.5)), out)
    return mat


def _build_vent_jet_plume() -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_Launcher_Vent_Jet_Plume")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    turb = domain_warped_noise(nt, obj_vec(nt, None, (5.5, 5.5, 1.6)), 10.0, 0.10, 24.0, detail=5.5, rough=0.58, dist=0.85)
    axial = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], 0.0, 0.0018, 0.5, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], 0.0075, 0.0148, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", _facing_core(nt, 0.36, 1.8), axial, clamp=True), map_range(nt, turb, 0.20, 0.80, 0.48, 1.0, "SMOOTHSTEP"), clamp=True)
    c_mid = mix_n(nt, "RGBA", map_range(nt, sep.outputs["Z"], 0.002, 0.012, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, EMERALD_CYAN)
    col = mix_n(nt, "RGBA", map_range(nt, turb, 0.42, 0.86, 0.0, 1.0, "SMOOTHSTEP"), EMERALD_CYAN, WHITE_GOLD, a_sock=c_mid)
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, _val_node(nt, "Vent_Jet_Strength", 9.0)), out)
    return mat


def _build_vent_metering_gas() -> bpy.types.Material:
    """Deep translucent EMERALD-CYAN 3,000 PSI low-pressure expansion swirl (peak strength 1.8)."""
    mat, nt, out = new_mat("Mat_Launcher_Vent_Metering_Gas")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (2.4, 3.8, 3.8)), 6.4, 0.20, 16.0, detail=6.0, rough=0.64, dist=1.30)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    feather = math_n(nt, "POWER", math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True), v1=2.1, clamp=True)
    wisp = map_range(nt, turb, 0.32, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    em_col = mix_n(nt, "RGBA", map_range(nt, turb, 0.45, 0.88, 0.0, 1.0, "SMOOTHSTEP"), (0.014, 0.44, 0.38, 1.0), (0.03, 0.80, 0.64, 1.0))
    em_str = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", wisp, feather, clamp=True), _val_node(nt, "Vent_Gas_Strength", 1.8))
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), (0.04, 0.20, 0.19, 1.0)), (("Roughness",), 0.92), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.03)))
    tr, m_mist = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", feather, wisp, clamp=True), _val_node(nt, "Vent_Gas_Opacity", 0.16), clamp=True), m_mist.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_mist.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m_mist.inputs[2])
    em, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(em_col, em.inputs["Color"]); nt.links.new(em_str, em.inputs["Strength"])
    nt.links.new(m_mist.outputs["Shader"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)
    return mat


def _build_feathered_smoke(name: str, op_name: str, scale_v: VEC3, col_lo: RGBA, col_hi: RGBA, dot_pow: float, max_op: float, heat_name: str = "", heat_val: float = 0.0, axial_x_span: tuple[float, float] | None = None) -> bpy.types.Material:
    mat, nt, out = new_mat(name)
    ov = obj_vec(nt, None)
    wisp = domain_warped_noise(nt, obj_vec(nt, None, scale_v), 4.6, 0.16, 11.5, detail=6.0, rough=0.62, dist=0.95)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    raw_a = math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=dot_pow, clamp=True), map_range(nt, wisp, 0.22, 0.80, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    if axial_x_span is not None:
        x0, x1 = axial_x_span; span = max(1e-4, x1 - x0)
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(ov, sep.inputs["Vector"])
        raw_a = math_n(nt, "MULTIPLY", raw_a, math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], x0, x0 + 0.22 * span, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["X"], x1 - 0.28 * span, x1, 1.0, 0.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, col_lo, col_hi), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.94), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.04), (("Sheen Weight",), 0.0)))
    if heat_name:
        bsdf.inputs["Emission Color"].default_value = AMBER_GOLD
        nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, wisp, 0.54, 0.88, 0.0, 1.0, "SMOOTHSTEP"), _val_node(nt, heat_name, heat_val)), bsdf.inputs["Emission Strength"])
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_n(nt, "MULTIPLY", raw_a, _val_node(nt, op_name, max_op), clamp=True), m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_muzzle_embers() -> bpy.types.Material:
    """AgX-calibrated fiery molten orange (1.0, 0.38, 0.01) to amber-gold (1.0, 0.72, 0.08) sparks (ZERO white blowout)."""
    mat, nt, out = new_mat("Mat_Launcher_Muzzle_Embers")
    turb = noise(nt, obj_vec(nt, None, (1.8, 1.8, 1.8)), 2.6, detail=4.0, rough=0.58).outputs["Fac"]
    col = mix_n(nt, "RGBA", map_range(nt, turb, 0.24, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.38, 0.01, 1.0), (1.0, 0.72, 0.08, 1.0))
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", map_range(nt, turb, 0.18, 0.82, 0.55, 1.0, "SMOOTHSTEP"), _val_node(nt, "Ember_Strength", 12.5)), out)
    return mat


def _build_spin_arming_glow() -> bpy.types.Material:
    """Clean luminous `@zackdfilms` cyan-gold curved rotational spin arrow ribbon (shadow bypass)."""
    mat, nt, out = new_mat("Mat_Launcher_Spin_Arming_Glow")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    grad = map_range(nt, sep.outputs["Z"], -0.022, 0.020, 0.0, 1.0, "SMOOTHSTEP")
    col = mix_n(nt, "RGBA", grad, CYAN_OPTICAL, AMBER_GOLD)
    vs = _val_node(nt, "Spin_Glow_Strength", 3.8)
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(col, em.inputs["Color"]); nt.links.new(vs, em.inputs["Strength"])
    nt.links.new(map_range(nt, vs, 0.0, 0.4, 0.0, 0.92, "SMOOTHSTEP"), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_airburst_fireball() -> bpy.types.Material:
    """Violent AgX fireball: 45-55% volcanic soot black (Rough 0.94, Emit 0) + core-vein emission strictly capped 6-14."""
    mat, nt, out = new_mat("Mat_Launcher_Airburst_Fireball")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (1.15, 1.15, 1.25)), 1.7, 0.52, 4.2, detail=7.5, rough=0.68, dist=1.25)
    core_f = _facing_core(nt, 0.46, 1.35)
    # 45-55% deep matte volcanic soot crust (soot_cut=0.46), cracking open into fiery ember/orange/gold fissures
    fire_m = map_range(nt, turb, 0.46, 0.65, 0.0, 1.0, "SMOOTHSTEP")
    mid_m = map_range(nt, turb, 0.52, 0.70, 0.0, 1.0, "SMOOTHSTEP")
    hot_m = math_n(nt, "MULTIPLY", map_range(nt, turb, 0.66, 0.84, 0.0, 1.0, "SMOOTHSTEP"), core_f, clamp=True)
    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(soot, ((("Base Color",), (0.012, 0.010, 0.009, 1.0)), (("Roughness",), 0.94), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02), (("Emission Strength",), 0.0)))
    c_mid = mix_n(nt, "RGBA", mid_m, (0.95, 0.14, 0.004, 1.0), AMBER_DEEP)
    c_hi = mix_n(nt, "RGBA", hot_m, AMBER_DEEP, AMBER_GOLD, a_sock=c_mid)
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(c_hi, em.inputs["Color"])
    vein_w = math_n(nt, "MULTIPLY", map_range(nt, turb, 0.46, 0.82, 0.20, 1.0, "SMOOTHSTEP"), map_range(nt, core_f, 0.0, 1.0, 0.42, 1.0, "SMOOTHSTEP"), clamp=True)
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", fire_m, vein_w, clamp=True), _val_node(nt, "Fireball_Strength", 11.2)), em.inputs["Strength"])
    m_sf, tr, m_tr = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fire_m, m_sf.inputs["Fac"]); nt.links.new(soot.outputs["BSDF"], m_sf.inputs[1]); nt.links.new(em.outputs["Emission"], m_sf.inputs[2])
    nt.links.new(map_range(nt, core_f, 0.0, 0.10, 0.0, 1.0, "SMOOTHSTEP"), m_tr.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_tr.inputs[1]); nt.links.new(m_sf.outputs["Shader"], m_tr.inputs[2])
    shadow_bypass(nt, m_tr.outputs["Shader"], out)
    return mat


def _build_airburst_smoke_plume() -> bpy.types.Material:
    """Dense dark charcoal-grey (0.05, 0.05, 0.055) billowing smoke crown (LayerWeight Pow 2.2 feather, ZERO sky curtain)."""
    mat, nt, out = new_mat("Mat_Launcher_Airburst_Smoke")
    ov = obj_vec(nt, None)
    turb = domain_warped_noise(nt, obj_vec(nt, None, (1.2, 1.2, 1.3)), 2.2, 0.42, 4.4, detail=6.5, rough=0.66, dist=0.85)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(ov, sep.inputs["Vector"])
    edge_a = math_n(nt, "MULTIPLY", _facing_core(nt, 0.44, 2.2), map_range(nt, turb, 0.18, 0.64, 0.58, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", turb, (0.036, 0.036, 0.040, 1.0), (0.064, 0.062, 0.066, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02), (("Sheen Weight",), 0.0)))
    base_glow = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], -0.82, -0.22, 1.0, 0.0, "SMOOTHSTEP"), map_range(nt, turb, 0.42, 0.84, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf.inputs["Emission Color"].default_value = AMBER_DEEP
    nt.links.new(math_n(nt, "MULTIPLY", base_glow, _val_node(nt, "Airburst_Base_Glow", 0.85)), bsdf.inputs["Emission Strength"])
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_n(nt, "MULTIPLY", edge_a, _val_node(nt, "Airburst_Smoke_Opacity", 0.94), clamp=True), m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_mach_shockwave() -> bpy.types.Material:
    """Visible wide ground-hugging gritty dusty khaki-brown (0.26, 0.21, 0.14) radial dust skirt (feathered edges + shadow bypass)."""
    mat, nt, out = new_mat("Mat_Airburst_DustShockwave")
    ov = obj_vec(nt, None)
    turb = domain_warped_noise(nt, obj_vec(nt, None, (2.0, 2.0, 2.8)), 3.0, 0.28, 7.2, detail=6.0, rough=0.66, dist=0.80)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(ov, sep.inputs["Vector"])
    r_xy = vmath(nt, "LENGTH", vmath(nt, "MULTIPLY", ov, vec1=(1.0, 1.0, 0.0)))
    r_fade = math_n(nt, "MULTIPLY", map_range(nt, r_xy, 0.40, 0.56, 0.30, 1.0, "SMOOTHSTEP"), map_range(nt, r_xy, 0.96, 1.28, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    z_fade = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], 0.0, 0.05, 0.55, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], 0.24, 0.39, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    raw_a = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", _facing_core(nt, 0.42, 1.25), math_n(nt, "MULTIPLY", r_fade, z_fade, clamp=True), clamp=True), map_range(nt, turb, 0.16, 0.72, 0.48, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", turb, (0.19, 0.15, 0.10, 1.0), (0.33, 0.27, 0.18, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.04)))
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_n(nt, "MULTIPLY", raw_a, _val_node(nt, "Shockwave_Opacity", 0.78), clamp=True), m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_shrapnel_hot_rim() -> bpy.types.Material:
    mat, nt, bsdf, _ = new_mat("Mat_Launcher_Shrapnel_Hot_Rim", principled=True)
    turb = noise(nt, obj_vec(nt, None, (8.0, 8.0, 8.0)), 14.0, detail=5.0, rough=0.58).outputs["Fac"]
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, turb, 0.22, 0.80, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, WHITE_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, turb, 0.18, 0.82, 0.55, 1.0, "SMOOTHSTEP"), _val_node(nt, "Shrapnel_Glow_Strength", 12.0)), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Base Color",), (0.06, 0.055, 0.05, 1.0)), (("Metallic",), 0.92), (("Roughness",), 0.30)))
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    _ = local_roots
    return {
        "xray_glass": _build_xray_glass(), "flow_arrow_amber_cyan": _build_flow_arrow_mat(),
        "hp_ignition_flash": _build_hp_ignition_flash(), "vent_jet_plume": _build_vent_jet_plume(),
        "vent_metering_gas": _build_vent_metering_gas(),
        "muzzle_blast_smoke": _build_feathered_smoke("Mat_Launcher_Muzzle_Blast_Smoke", "Muzzle_Smoke_Opacity", (1.2, 1.5, 1.5), (0.18, 0.17, 0.17, 1.0), (0.48, 0.44, 0.38, 1.0), 1.65, 0.56, "Muzzle_Heat_Strength", 3.6, axial_x_span=(-0.14, 0.14)),
        "muzzle_embers": _build_muzzle_embers(), "spin_arming_glow": _build_spin_arming_glow(),
        "airburst_fireball": _build_airburst_fireball(), "airburst_smoke_plume": _build_airburst_smoke_plume(),
        "mach_shockwave": _build_mach_shockwave(), "shrapnel_hot_rim": _build_shrapnel_hot_rim(),
        "dud_dust_puff": _build_feathered_smoke("Mat_Launcher_Dud_Dust_Puff", "Dud_Dust_Opacity", (1.8, 1.8, 2.0), (0.48, 0.38, 0.24, 1.0), (0.82, 0.70, 0.52, 1.0), 1.9, 0.34),
    }
