"""c4_mat_vfx.py — Blender 5.3 Node Helpers & AgX Shadow-Bypassed VFX Shaders (Ep S2-22, <= 350 lines)."""
from __future__ import annotations
from typing import Any
import bpy  # type: ignore[import-not-found]
RGBA, VEC3 = tuple[float, float, float, float], tuple[float, float, float]
AMBER_DEEP: RGBA = (1.0, 0.36, 0.008, 1.0); AMBER_GOLD: RGBA = (1.0, 0.68, 0.035, 1.0); AMBER_CORE: RGBA = (1.0, 0.94, 0.40, 1.0)
SOOT_BLACK: RGBA = (0.012, 0.011, 0.010, 1.0); TORCH_BLUE: RGBA = (0.03, 0.24, 1.0, 1.0); TORCH_CORE: RGBA = (0.18, 0.72, 1.0, 1.0)
SHOCK_CYAN: RGBA = (0.24, 0.84, 1.0, 1.0); SHOCK_WHITE: RGBA = (0.96, 0.98, 1.0, 1.0)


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
        if isinstance(s, (int, float)): m.inputs[idx].default_value = float(s)
        elif s is not None: nt.links.new(s, m.inputs[idx])
        elif v is not None: m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]

def vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None: nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None: vm.inputs[1].default_value = vec1
    if scale is not None: vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else "Vector"]

def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]

def mix_n(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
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
    lp, tr, m = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = tint
    nt.links.new(lp.outputs["Is Shadow Ray"], m.inputs["Fac"])
    nt.links.new(shader_sock, m.inputs[1]); nt.links.new(tr.outputs["BSDF"], m.inputs[2])
    nt.links.new(m.outputs["Shader"], out.inputs["Surface"])

def domain_warped_noise(nt: Any, o_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.35) -> Any:
    n1 = noise(nt, o_vec, s1, detail=4.5, rough=0.58, dist=0.70).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]

def _facing_core(nt: Any, blend: float = 0.44, power: float = 1.45) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], clamp=True), power, clamp=True)

def _add_em_bypass(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(col_sock, em.inputs["Color"]); nt.links.new(str_sock, em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)

def _val_node(nt: Any, name: str, default_val: float) -> Any:
    v = nt.nodes.new("ShaderNodeValue"); v.name, v.outputs[0].default_value = name, float(default_val)
    return v.outputs[0]


def _build_torch_flame_blue() -> bpy.types.Material:
    """Beat 1A propane blowtorch jet: saturated cobalt-blue outer feather + sharp inner blue-cyan lance."""
    mat, nt, out = new_mat("Mat_C4_Torch_Flame_Blue")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    turb = domain_warped_noise(nt, obj_vec(nt, None, (2.2, 6.5, 6.5)), 5.0, 0.06, 13.0, detail=5.0, rough=0.56, dist=0.85)
    core = _facing_core(nt, 0.44, 1.90)
    inner_x = map_range(nt, sep.outputs["X"], 0.001, 0.058, 1.0, 0.0, "SMOOTHSTEP")
    tip_fade = map_range(nt, sep.outputs["X"], 0.052, 0.098, 1.0, 0.0, "SMOOTHSTEP")
    lance = math_n(nt, "MULTIPLY", map_range(nt, core, 0.34, 0.78, 0.0, 1.0, "SMOOTHSTEP"), inner_x, clamp=True)
    c_in = mix_n(nt, "RGBA", lance, (0.02, 0.18, 1.0, 1.0), (0.36, 0.88, 1.0, 1.0))
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", core, tip_fade, clamp=True), map_range(nt, turb, 0.22, 0.78, 0.30, 1.0, "SMOOTHSTEP"), clamp=True)
    _add_em_bypass(nt, c_in, math_n(nt, "MULTIPLY", math_n(nt, "ADD", sig, math_n(nt, "MULTIPLY", lance, 0.55)), _val_node(nt, "Torch_Flame_Strength", 8.8)), out)
    return mat


def _build_torch_heat_wrap() -> bpy.types.Material:
    """Beat 1A tight organic amber/blue heat-wrap glow hugging putty top surface 1-2mm above contact patch."""
    mat, nt, out = new_mat("Mat_C4_Torch_Heat_Wrap")
    o_vec = obj_vec(nt, None)
    r_dist = vmath(nt, "LENGTH", vmath(nt, "MULTIPLY", o_vec, vec1=(1.0, 1.15, 2.2)))
    turb = domain_warped_noise(nt, obj_vec(nt, None, (12.0, 12.0, 12.0)), 3.2, 0.12, 8.5, detail=5.0, rough=0.58, dist=0.90)
    r_env = map_range(nt, r_dist, 0.004, 0.024, 1.0, 0.0, "SMOOTHSTEP")
    blue_ctr = map_range(nt, r_dist, 0.002, 0.011, 1.0, 0.0, "SMOOTHSTEP")
    c_amb = mix_n(nt, "RGBA", map_range(nt, turb, 0.25, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.34, 0.006, 1.0), (1.0, 0.65, 0.025, 1.0))
    c_fin = mix_n(nt, "RGBA", blue_ctr, (1.0, 0.55, 0.02, 1.0), (0.14, 0.62, 1.0, 1.0), a_sock=c_amb)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", r_env, _facing_core(nt, 0.50, 1.55), clamp=True), map_range(nt, turb, 0.20, 0.80, 0.28, 1.0, "SMOOTHSTEP"), clamp=True)
    _add_em_bypass(nt, c_fin, math_n(nt, "MULTIPLY", sig, _val_node(nt, "Torch_Wrap_Strength", 7.2)), out)
    return mat


def _build_wax_flame_calm() -> bpy.types.Material:
    """Beat 1B pure clean warm orange-gold candle flame (`Wax_Flame_Strength=7.5`) + tiny cobalt-blue wick rim."""
    mat, nt, out = new_mat("Mat_C4_Wax_Flame_Calm")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    turb = domain_warped_noise(nt, obj_vec(nt, None, (4.8, 4.8, 2.5)), 4.0, 0.12, 9.5, detail=5.0, rough=0.58, dist=0.95)
    core = _facing_core(nt, 0.52, 1.90)
    z_blue = map_range(nt, sep.outputs["Z"], 0.001, 0.011, 0.0, 1.0, "SMOOTHSTEP")
    z_env = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], 0.0, 0.008, 0.16, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], 0.046, 0.078, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    c_mid = mix_n(nt, "RGBA", map_range(nt, core, 0.26, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.34, 0.006, 1.0), (1.0, 0.65, 0.025, 1.0))
    c_hot = mix_n(nt, "RGBA", map_range(nt, core, 0.78, 0.96, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.65, 0.025, 1.0), (1.0, 0.86, 0.20, 1.0), a_sock=c_mid)
    c_fin = mix_n(nt, "RGBA", z_blue, (0.06, 0.22, 1.0, 1.0), (1.0, 0.55, 0.02, 1.0), b_sock=c_hot)
    edge_n = map_range(nt, math_n(nt, "MULTIPLY", core, map_range(nt, turb, 0.22, 0.78, 0.14, 1.0, "SMOOTHSTEP"), clamp=True), 0.10, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    sig = math_n(nt, "MULTIPLY", edge_n, z_env, clamp=True)
    _add_em_bypass(nt, c_fin, math_n(nt, "MULTIPLY", sig, _val_node(nt, "Wax_Flame_Strength", 7.5)), out)
    return mat


def _build_cap_spark_flash() -> bpy.types.Material:
    """Beat 3B electric blasting-cap filament spark flash (electric cyan-white-gold arc core)."""
    mat, nt, out = new_mat("Mat_C4_Cap_Spark_Flash")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (9.0, 9.0, 9.0)), 10.0, 0.06, 26.0, detail=6.5, rough=0.62, dist=1.20)
    core = _facing_core(nt, 0.36, 1.35)
    c1 = mix_n(nt, "RGBA", map_range(nt, core, 0.18, 0.68, 0.0, 1.0, "SMOOTHSTEP"), SHOCK_CYAN, SHOCK_WHITE)
    c2 = mix_n(nt, "RGBA", map_range(nt, turb, 0.55, 0.88, 0.0, 0.42, "SMOOTHSTEP"), SHOCK_WHITE, AMBER_CORE, a_sock=c1)
    sig = math_n(nt, "MULTIPLY", core, map_range(nt, turb, 0.20, 0.82, 0.50, 1.0, "SMOOTHSTEP"), clamp=True)
    _add_em_bypass(nt, c2, math_n(nt, "MULTIPLY", sig, _val_node(nt, "Spark_Flash_Strength", 20.0)), out)
    return mat


def _build_shockwave_8092_front() -> bpy.types.Material:
    """Razor-sharp +30% boosted electric-cyan/white 8,092 m/s shock plane slicing cleanly through RDX lattice."""
    mat, nt, out = new_mat("Mat_C4_Shockwave_8092_Front")
    raw_v = obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw_v, sep.inputs["Vector"])
    lead = map_range(nt, sep.outputs["X"], 0.0020, 0.0066, 0.0, 1.0, "SMOOTHSTEP")
    o_vec = obj_vec(nt, None, (4.0, 6.0, 6.0))
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 12.0, 2.0
    nt.links.new(o_vec, wv.inputs["Vector"])
    nt.links.new(_val_node(nt, "Shock_Wave_Phase", 0.0), wv.inputs["Phase Offset"])
    band = mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=wv.outputs["Fac"], b_sock=domain_warped_noise(nt, o_vec, 8.0, 0.05, 18.0, 6.0, 0.60, 1.05))
    c1 = mix_n(nt, "RGBA", map_range(nt, band, 0.22, 0.68, 0.0, 1.0, "SMOOTHSTEP"), SHOCK_CYAN, SHOCK_WHITE)
    c2 = mix_n(nt, "RGBA", lead, SHOCK_WHITE, (1.0, 1.0, 1.0, 1.0), a_sock=c1)
    sig = math_n(nt, "MULTIPLY", _facing_core(nt, 0.40, 1.45), map_range(nt, band, 0.18, 0.80, 0.36, 1.0, "SMOOTHSTEP"), clamp=True)
    boost = math_n(nt, "ADD", sig, math_n(nt, "MULTIPLY", lead, 0.55))
    _add_em_bypass(nt, c2, math_n(nt, "MULTIPLY", boost, _val_node(nt, "Shock_Front_Strength", 21.0)), out)
    return mat


def _dot_ni(nt: Any) -> Any:
    g = nt.nodes.new("ShaderNodeNewGeometry")
    return math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", g.outputs["Normal"], g.outputs["Incoming"]), clamp=True)


def _build_detonation_fireball_core() -> bpy.types.Material:
    """Inner blinding incandescent core (r~0.65x low over bench, AgX white-gold, |N.I|^1.6 feathered, shadow_bypass)."""
    mat, nt, out = new_mat("Mat_C4_Fireball_Core")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (1.4, 1.4, 1.5)), 2.6, 0.24, 6.2, detail=6.5, rough=0.62, dist=1.05)
    core_f = math_n(nt, "POWER", _dot_ni(nt), 1.6, clamp=True)
    sig = math_n(nt, "MULTIPLY", core_f, map_range(nt, turb, 0.14, 0.80, 0.32, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, sig, 0.18, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.45, 0.012, 1.0), (1.0, 0.92, 0.35, 1.0))
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, _val_node(nt, "Fireball_Core_Strength", 32.0)), out)
    return mat


def _build_detonation_fireball() -> bpy.types.Material:
    """Mid roaring flame mantle: feathered |N.I|^2.2*noise alpha, searing molten orange-gold + soot, shadow_bypass."""
    mat, nt, out = new_mat("Mat_C4_Detonation_Fireball")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (1.15, 1.15, 1.25)), 2.2, 0.30, 5.2, detail=7.5, rough=0.65, dist=1.20)
    edge_raw = math_n(nt, "MULTIPLY", math_n(nt, "POWER", _dot_ni(nt), 2.2, clamp=True), map_range(nt, turb, 0.16, 0.78, 0.18, 1.35, "SMOOTHSTEP"), clamp=True)
    alpha = math_n(nt, "MULTIPLY", map_range(nt, edge_raw, 0.04, 0.58, 0.0, 1.0, "SMOOTHSTEP"), _val_node(nt, "Fireball_Opacity", 0.96), clamp=True)
    fire_m = map_range(nt, turb, 0.40, 0.68, 0.0, 1.0, "SMOOTHSTEP")
    hot_m = map_range(nt, turb, 0.56, 0.86, 0.0, 1.0, "SMOOTHSTEP")
    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, turb, 0.14, 0.52, 0.0, 1.0), (0.014, 0.012, 0.011, 1.0), (0.044, 0.038, 0.032, 1.0)), soot.inputs["Base Color"])
    set_bsdf(soot, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02)))
    add_bump(nt, turb, soot, 0.55, 0.038)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", hot_m, (1.0, 0.28, 0.004, 1.0), (1.0, 0.62, 0.025, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", fire_m, _val_node(nt, "Fireball_Strength", 22.0)), em.inputs["Strength"])
    m_sf, tr, m_op = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fire_m, m_sf.inputs["Fac"]); nt.links.new(soot.outputs["BSDF"], m_sf.inputs[1]); nt.links.new(em.outputs["Emission"], m_sf.inputs[2])
    nt.links.new(alpha, m_op.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], m_op.inputs[1]); nt.links.new(m_sf.outputs["Shader"], m_op.inputs[2])
    shadow_bypass(nt, m_op.outputs["Shader"], out)
    return mat


def _build_ember_smoke(
    name: str, op_name: str, op_def: float, emb_name: str, emb_def: float,
    power: float, s1: float, s2: float, col_lo: RGBA, col_hi: RGBA,
    rim_hi: RGBA | None = None, z_lo: float = -0.85, z_hi: float = -0.05,
) -> bpy.types.Material:
    """Soft edge-feathered volumetric-look charcoal smoke (`|N.I|^power * noise`) + optional sunlit rim & lower embers."""
    mat, nt, out = new_mat(name)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    turb = domain_warped_noise(nt, obj_vec(nt, None, (0.95, 0.95, 0.92)), s1, 0.26, s2, detail=6.0, rough=0.60, dist=0.82)
    dni = _dot_ni(nt)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "POWER", dni, power, clamp=True), map_range(nt, turb, 0.16, 0.78, 0.08, 1.35, "SMOOTHSTEP"), clamp=True), _val_node(nt, op_name, op_def), clamp=True)
    bsdf, tr, m1 = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    c_base = mix_n(nt, "RGBA", map_range(nt, turb, 0.18, 0.82, 0.0, 1.0, "SMOOTHSTEP"), col_lo, col_hi)
    if rim_hi is not None:
        s_rim = math_n(nt, "MULTIPLY", math_n(nt, "POWER", math_n(nt, "SUBTRACT", 1.0, dni, clamp=True), 1.8, clamp=True), map_range(nt, sep.outputs["Z"], -0.25, 0.85, 0.12, 0.58, "SMOOTHSTEP"), clamp=True)
        c_base = mix_n(nt, "RGBA", s_rim, col_hi, rim_hi, a_sock=c_base)
    nt.links.new(c_base, bsdf.inputs["Base Color"])
    add_bump(nt, turb, bsdf, 0.40, 0.032)
    z_low = map_range(nt, sep.outputs["Z"], z_lo, z_hi, 1.0, 0.0, "SMOOTHSTEP")
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.31, 0.005, 1.0)
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", z_low, map_range(nt, turb, 0.56, 0.85, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), _val_node(nt, emb_name, emb_def)), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02), (("Sheen Weight",), 0.0)))
    nt.links.new(alpha, m1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_mach_blast_ring() -> bpy.types.Material:
    """Razor-thin crisp ice-white Wilson shock-edge (Fresnel^4.2 grazing rim only, Opacity <= 0.10, ZERO grey fill)."""
    mat, nt, out = new_mat("Mat_C4_Mach_Blast_Ring")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    z_env = map_range(nt, sep.outputs["Z"], 0.01, 0.14, 0.0, 1.0, "SMOOTHSTEP")
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (2.6, 2.6, 2.6)), 3.2, 0.08, 8.5, 4.5, 0.54, 0.45)
    rim = math_n(nt, "POWER", math_n(nt, "SUBTRACT", 1.0, _dot_ni(nt), clamp=True), 4.2, clamp=True)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", rim, map_range(nt, wisp, 0.18, 0.84, 0.52, 1.0, "SMOOTHSTEP"), clamp=True), z_env, clamp=True)
    bsdf, tr, m_op, add_em = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeAddShader")
    set_bsdf(bsdf, ((("Base Color",), SHOCK_WHITE), (("Roughness",), 0.55), (("Specular IOR Level", "Specular"), 0.02)))
    nt.links.new(math_n(nt, "MULTIPLY", sig, _val_node(nt, "Blast_Ring_Opacity", 0.09), clamp=True), m_op.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_op.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m_op.inputs[2])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = SHOCK_WHITE
    nt.links.new(math_n(nt, "MULTIPLY", sig, _val_node(nt, "Blast_Ring_Glow", 2.4)), em.inputs["Strength"])
    nt.links.new(m_op.outputs["Shader"], add_em.inputs[0]); nt.links.new(em.outputs["Emission"], add_em.inputs[1])
    shadow_bypass(nt, add_em.outputs["Shader"], out)
    return mat


def _build_ibeam_shear_sparks() -> bpy.types.Material:
    """Needle-fine hot-amber/orange ballistic ember streaks with per-instance varied temperature & intensity."""
    mat, nt, out = new_mat("Mat_C4_IBeam_Shear_Sparks")
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (0.6, 18.0, 18.0)), 10.0, 0.04, 28.0, 5.0, 0.58, 0.95)
    sig = math_n(nt, "MULTIPLY", _facing_core(nt, 0.30, 1.25), map_range(nt, turb, 0.20, 0.80, 0.45, 1.0, "SMOOTHSTEP"), clamp=True)
    c1 = mix_n(nt, "RGBA", oi.outputs["Random"], (1.0, 0.24, 0.004, 1.0), (1.0, 0.62, 0.030, 1.0))
    c2 = mix_n(nt, "RGBA", map_range(nt, sig, 0.68, 0.98, 0.0, 0.70, "SMOOTHSTEP"), (1.0, 0.62, 0.030, 1.0), (1.0, 0.86, 0.24, 1.0), a_sock=c1)
    v_mul = map_range(nt, oi.outputs["Random"], 0.0, 1.0, 0.42, 1.18)
    _add_em_bypass(nt, c2, math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", sig, v_mul), _val_node(nt, "Shear_Spark_Strength", 42.0)), out)
    return mat


def _build_aftermath_smoke() -> bpy.types.Material:
    """Soft edge-feathered volumetric-look charcoal smoke (|N.I|^2.1*noise, sunlit rim, warm lower embers, shadow_bypass)."""
    return _build_ember_smoke("Mat_C4_Fireball_Soot_Wisps", "Smoke_Opacity", 0.90, "Smoke_Ember_Strength", 2.8, 2.1, 1.5, 3.8, (0.032, 0.030, 0.028, 1.0), (0.13, 0.12, 0.11, 1.0), (0.30, 0.26, 0.22, 1.0), -0.85, -0.05)


def _build_feathered_smoke(
    name: str, val_name: str, default_op: float, col_lo: RGBA, col_hi: RGBA,
    power: float = 2.1, s1: float = 2.0, s2: float = 4.6,
) -> bpy.types.Material:
    """Feathered local-space dust/smoke shell (`abs(dot(N,I))^power`, low-freq billowing noise, shadow bypass)."""
    mat, nt, out = new_mat(name)
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (1.2, 1.2, 1.4)), s1, 0.18, s2, 5.5, 0.60, 0.72)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "POWER", _dot_ni(nt), power, clamp=True), map_range(nt, wisp, 0.24, 0.80, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), _val_node(nt, val_name, default_op), clamp=True)
    bsdf, tr, m1 = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mix_n(nt, "RGBA", wisp, col_lo, col_hi), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02), (("Sheen Weight",), 0.0)))
    nt.links.new(alpha, m1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_cutaway_obsidian() -> bpy.types.Material:
    """Ultra-matte pitch-obsidian chamber liner for high-contrast RDX molecular cutaway interior."""
    mat, _, bsdf, _ = new_mat("Mat_C4_Cutaway_Obsidian", principled=True)
    set_bsdf(bsdf, ((("Base Color",), (0.007, 0.008, 0.011, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.02), (("Sheen Weight",), 0.0)))
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 15 AgX-calibrated, 100% local-space VFX shaders for Ep S2-22."""
    _ = local_roots
    outer_veil = _build_ember_smoke("Mat_C4_Fireball_Outer_Veil", "Outer_Veil_Opacity", 0.78, "Veil_Ember_Strength", 2.4, 2.3, 1.8, 4.4, (0.015, 0.014, 0.013, 1.0), (0.072, 0.064, 0.056, 1.0), (0.18, 0.15, 0.12, 1.0), -0.75, 0.12)
    return {
        "torch_flame_blue": _build_torch_flame_blue(),
        "torch_heat_wrap": _build_torch_heat_wrap(),
        "wax_flame_calm": _build_wax_flame_calm(),
        "wax_smoke_wisp": _build_feathered_smoke("Mat_C4_Wax_Smoke_Wisp", "Wax_Smoke_Opacity", 0.24, (0.08, 0.08, 0.09, 1.0), (0.28, 0.27, 0.25, 1.0), 2.1, 2.6, 6.2),
        "hammer_impact_dust": _build_feathered_smoke("Mat_C4_Hammer_Impact_Dust", "Hammer_Dust_Opacity", 0.78, (0.34, 0.29, 0.22, 1.0), (0.66, 0.58, 0.46, 1.0), 1.55, 2.2, 5.2),
        "cap_spark_flash": _build_cap_spark_flash(),
        "shockwave_8092_front": _build_shockwave_8092_front(),
        "detonation_fireball_core": _build_detonation_fireball_core(),
        "detonation_fireball": _build_detonation_fireball(),
        "detonation_outer_veil": outer_veil,
        "fireball_soot_wisps": _build_aftermath_smoke(),
        "mach_blast_ring": _build_mach_blast_ring(),
        "ibeam_shear_sparks": _build_ibeam_shear_sparks(),
        "blast_dust_plume": _build_feathered_smoke("Mat_C4_Blast_Dust_Plume", "Dust_Opacity", 0.62, (0.22, 0.18, 0.14, 1.0), (0.58, 0.49, 0.37, 1.0), 1.85, 1.8, 4.2),
        "cutaway_chamber_obsidian": _build_cutaway_obsidian(),
    }
