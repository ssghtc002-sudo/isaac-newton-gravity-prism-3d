"""railgun_mat_vfx.py — Blender 5.3 Node Helpers & AgX Electrodynamic/Plasma VFX Shaders (S2-25, <= 350 lines)."""
from __future__ import annotations
from typing import Any
import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]
CYAN_DEEP: RGBA = (0.00, 0.45, 1.00, 1.0)
CYAN_ELECTRIC: RGBA = (0.00, 0.65, 1.00, 1.0)
CYAN_PULSE: RGBA = (0.02, 0.78, 1.00, 1.0)
VIOLET_BFIELD: RGBA = (0.42, 0.08, 1.00, 1.0)
AMBER_DEEP: RGBA = (1.00, 0.34, 0.006, 1.0)
AMBER_GOLD: RGBA = (1.00, 0.48, 0.020, 1.0)
AMBER_HOT: RGBA = (1.00, 0.72, 0.080, 1.0)
AMBER_WHITE: RGBA = (1.00, 0.90, 0.42, 1.0)

def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots: return None
    for k in keys:
        if local_roots.get(k) is not None: return local_roots[k]
    return local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)

def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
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
    return vm.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector"]

def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR", clamp: bool = True) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = interp, clamp
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]

def mix_n(nt: Any, dtype: str, fac: Any, a_val: Any, b_val: Any, a_sock: Any = None, b_sock: Any = None, clamp: bool = True) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.clamp_factor = dtype, clamp
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a_val, b_val
    nt.links.new(fac, mx.inputs[0]) if not isinstance(fac, (int, float)) else setattr(mx.inputs[0], "default_value", float(fac))
    if a_sock is not None: nt.links.new(a_sock, mx.inputs[ia])
    if b_sock is not None: nt.links.new(b_sock, mx.inputs[ib])
    return mx.outputs[io]

def val_node(nt: Any, name: str, default: float) -> Any:
    vn = nt.nodes.new("ShaderNodeValue"); vn.name, vn.label, vn.outputs[0].default_value = name, name, float(default)
    return vn.outputs[0]

def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float = 0.0015, normal_in: Any = None) -> Any:
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None: nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return bp.outputs["Normal"]

def domain_warped_noise(nt: Any, vec_sock: Any, s1: float, amp: float, s2: float, detail: float = 7.0, rough: float = 0.62, dist: float = 1.20) -> Any:
    n1 = noise(nt, vec_sock, s1, detail=4.5, rough=0.56, dist=0.55).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", vec_sock, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]

def shadow_bypass(nt: Any, shader_sock: Any, out: Any) -> None:
    lp, tr, ms = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], ms.inputs["Fac"]); nt.links.new(shader_sock, ms.inputs[1]); nt.links.new(tr.outputs["BSDF"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out.inputs["Surface"])

def mix_transparent(nt: Any, alpha_sock: Any, shader_sock: Any, out: Any) -> None:
    tr, ms = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_sock, ms.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(shader_sock, ms.inputs[2])
    shadow_bypass(nt, ms.outputs["Shader"], out)

def _wire_additive_emission(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(col_sock, em.inputs["Color"]); nt.links.new(str_sock, em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)

def _facing_core(nt: Any, blend: float = 0.45, power: float = 1.45) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=power, clamp=True)

def _facing_rim(nt: Any, blend: float = 0.34, power: float = 1.80) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", lw.outputs["Facing"], v1=power, clamp=True)

def _abs_dot_ni_power(nt: Any, power: float = 2.1) -> Any:
    g = nt.nodes.new("ShaderNodeNewGeometry")
    return math_n(nt, "POWER", math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", g.outputs["Normal"], g.outputs["Incoming"]), clamp=True), v1=power, clamp=True)

def _uv_axial_fade(nt: Any, ramp_in: float = 0.08, fade_start: float = 0.28, tail_pow: float = 1.7) -> tuple[Any, Any]:
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"]); u = sep.outputs["X"]
    return u, math_n(nt, "MULTIPLY", map_range(nt, u, 0.0, ramp_in, 0.0, 1.0, "SMOOTHSTEP"), math_n(nt, "POWER", map_range(nt, u, fade_start, 1.0, 1.0, 0.0, "SMOOTHSTEP"), v1=tail_pow, clamp=True), clamp=True)

def _wave_node(nt: Any, vec_sock: Any, wtype: str, direction: str, profile: str, scale: float, dist: float, phase_nm: str) -> Any:
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.wave_profile = wtype, profile
    setattr(wv, "bands_direction" if wtype == "BANDS" else "rings_direction", direction)
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = float(scale), float(dist)
    nt.links.new(vec_sock, wv.inputs["Vector"]); nt.links.new(val_node(nt, phase_nm, 0.0), wv.inputs["Phase Offset"])
    return wv.outputs["Fac"]

def _build_agx_fire_soot(
    name: str, root: Any, *, col_a: RGBA, col_b: RGBA, soot_rgba: RGBA, soot_cut: float,
    em_lo: float, em_hi: float, val_name: str, default_val: float,
    vec_scale: VEC3, turb_s2: float, ramp_in: float = 0.04, fade_start: float = 0.24, tail_pow: float = 1.75, edge_pow: float = 2.1,
) -> bpy.types.Material:
    """AgX multi-shell feathered fire+soot (`abs(dot(N,I))^2.1 * noise` -> `MixShader(Transparent, Mix(Soot, Fire))`)."""
    mat, nt, out = new_mat(name)
    u, ax_fade = _uv_axial_fade(nt, ramp_in=ramp_in, fade_start=fade_start, tail_pow=tail_pow)
    turb = domain_warped_noise(nt, obj_vec(nt, root, vec_scale), 3.4, 0.24, turb_s2, detail=7.5, rough=0.66, dist=1.45)
    core_ang = _abs_dot_ni_power(nt, edge_pow)
    density = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", ax_fade, core_ang, clamp=True), map_range(nt, turb, 0.20, 0.74, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    # Hot eddies above `soot_cut` blaze molten amber-gold; turbulent pockets below `soot_cut` form dark burnt soot fringes!
    heat_raw = math_n(nt, "MULTIPLY", turb, map_range(nt, u, 0.0, 0.88, 1.18, 0.62, "SMOOTHSTEP"), clamp=True)
    fire_mask = map_range(nt, heat_raw, soot_cut - 0.08, soot_cut + 0.14, 0.0, 1.0, "SMOOTHSTEP")

    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(soot, ((("Base Color",), soot_rgba), (("Roughness",), 0.90), (("Metallic",), 0.08), (("Specular IOR Level", "Specular"), 0.14)))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, heat_raw, soot_cut, 0.92, 0.0, 1.0, "SMOOTHSTEP"), col_a, col_b), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, heat_raw, soot_cut, 0.92, em_lo, em_hi, "SMOOTHSTEP"), val_node(nt, val_name, default_val)), em.inputs["Strength"])

    ms_fs = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fire_mask, ms_fs.inputs["Fac"]); nt.links.new(soot.outputs["BSDF"], ms_fs.inputs[1]); nt.links.new(em.outputs["Emission"], ms_fs.inputs[2])
    mix_transparent(nt, density, ms_fs.outputs["Shader"], out)
    return mat

def _build_current_surge(name: str, root: Any, col_a: RGBA, col_b: RGBA, *, default_str: float) -> bpy.types.Material:
    """Crisp electric-cyan directional current ribbons & flow chevrons (smooth longitudinal flow)."""
    mat, nt, out = new_mat(name)
    o_vec = obj_vec(nt, root, (0.9, 2.0, 2.0))
    turb = domain_warped_noise(nt, o_vec, 2.2, 0.10, 7.5, detail=5.0, rough=0.55, dist=0.75)
    pulse = map_range(nt, _wave_node(nt, o_vec, "BANDS", "X", "SIN", 2.2, 0.65, "Surge_Phase"), 0.0, 1.0, 0.52, 1.0, "SMOOTHSTEP")
    fil = map_range(nt, turb, 0.25, 0.85, 0.62, 1.0, "SMOOTHSTEP")
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", pulse, fil, clamp=True), _facing_core(nt, 0.52, 1.05), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, sig, 0.20, 0.88, 0.0, 1.0, "SMOOTHSTEP"), col_a, col_b)
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", sig, val_node(nt, "Surge_Strength", default_str)), out)
    return mat

def _build_armature_plasma_arc(root: Any) -> bpy.types.Material:
    """Blazing hot-white/cyan branching armature plasma contact arcs (`Arc_Strength=13.5`)."""
    mat, nt, out = new_mat("Mat_Rail_ArmatureArc")
    arc = domain_warped_noise(nt, obj_vec(nt, root, (4.2, 4.2, 2.0)), 5.0, 0.24, 16.0, detail=7.0, rough=0.64, dist=1.45)
    core = math_n(nt, "MULTIPLY", map_range(nt, arc, 0.24, 0.82, 0.42, 1.0, "SMOOTHSTEP"), _abs_dot_ni_power(nt, 1.25), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, core, 0.30, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (0.00, 0.65, 1.00, 1.0), (0.92, 0.99, 1.00, 1.0))
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", core, val_node(nt, "Arc_Strength", 13.5)), out)
    return mat

def _build_bfield_rings(root: Any) -> bpy.types.Material:
    """Vibrant translucent electric cyan-blue B-field loops (`(0.02,0.40,1.0)->(0.14,0.94,1.0)`, ZERO magenta!)."""
    mat, nt, out = new_mat("Mat_Rail_BFieldRings")
    graz = _facing_rim(nt, 0.42, 1.25)
    band = map_range(nt, _wave_node(nt, obj_vec(nt, root, (1.6, 1.6, 1.6)), "RINGS", "X", "SIN", 4.2, 0.45, "BField_Phase"), 0.14, 0.86, 0.52, 1.0, "SMOOTHSTEP")
    sig = math_n(nt, "MULTIPLY", math_n(nt, "ADD", math_n(nt, "MULTIPLY", graz, v1=0.66), math_n(nt, "MULTIPLY", band, v1=0.52), clamp=True), _abs_dot_ni_power(nt, 0.48), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, sig, 0.16, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (0.02, 0.40, 1.00, 1.0), (0.14, 0.94, 1.00, 1.0))
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", sig, val_node(nt, "BField_Strength", 6.8)), out)
    return mat

def _build_lorentz_chevrons(root: Any) -> bpy.types.Material:
    """Luminous molten-amber Lorentz forward thrust chevrons (`(1.0,0.36,0.008)->(1.0,0.86,0.24)`, Strength 13.5)."""
    mat, nt, out = new_mat("Mat_Rail_LorentzChevrons")
    glow = map_range(nt, _wave_node(nt, obj_vec(nt, root, (1.5, 1.5, 1.5)), "BANDS", "X", "SIN", 3.6, 0.20, "Lorentz_Phase"), 0.10, 0.88, 0.70, 1.0, "SMOOTHSTEP")
    core = _abs_dot_ni_power(nt, 0.88)
    col = mix_n(nt, "RGBA", map_range(nt, core, 0.10, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.36, 0.008, 1.0), (1.00, 0.86, 0.24, 1.0))
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", glow, val_node(nt, "Lorentz_Strength", 13.5)), out)
    return mat

def _build_feathered_additive(
    name: str, root: Any, *, col_a: RGBA, col_b: RGBA, val_name: str, default_val: float,
    vec_scale: VEC3, s1: float, amp: float, s2: float, ramp_in: float, fade_start: float, tail_pow: float, edge_pow: float,
    t_lo: float = 0.22, t_hi: float = 0.82, t_min: float = 0.20,
) -> bpy.types.Material:
    mat, nt, out = new_mat(name)
    _, ax_fade = _uv_axial_fade(nt, ramp_in=ramp_in, fade_start=fade_start, tail_pow=tail_pow)
    turb = domain_warped_noise(nt, obj_vec(nt, root, vec_scale), s1, amp, s2, detail=6.5, rough=0.60, dist=1.25)
    mask = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", ax_fade, _abs_dot_ni_power(nt, edge_pow), clamp=True), map_range(nt, turb, t_lo, t_hi, t_min, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, mask, 0.24, 0.86, 0.0, 1.0, "SMOOTHSTEP"), col_a, col_b)
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", mask, val_node(nt, val_name, default_val)), out)
    return mat

def _build_muzzle_torch_mat(
    name: str, root: Any, *, col_a: RGBA, col_b: RGBA, em_lo: float, em_hi: float, val_name: str, default_val: float,
    vec_scale: VEC3, s1: float, amp: float, s2: float, t_lo: float, t_hi: float,
    ramp_in: float = 0.03, fade_start: float = 0.16, tail_pow: float = 2.0, edge_pow: float = 2.3,
) -> bpy.types.Material:
    """Feathered AgX muzzle torch fire (`abs(dot(N,I))^edge_pow * domain_warped_noise * axial_fade` -> `MixShader(Transparent, Emission)`)."""
    mat, nt, out = new_mat(name)
    u, ax_fade = _uv_axial_fade(nt, ramp_in=ramp_in, fade_start=fade_start, tail_pow=tail_pow)
    turb = domain_warped_noise(nt, obj_vec(nt, root, vec_scale), s1, amp, s2, detail=7.5, rough=0.68, dist=1.55)
    wisp = map_range(nt, turb, t_lo, t_hi, 0.0, 1.0, "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", ax_fade, _abs_dot_ni_power(nt, edge_pow), clamp=True), wisp, clamp=True)
    heat = math_n(nt, "MULTIPLY", map_range(nt, turb, t_lo * 0.85, 0.86, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, u, 0.0, 0.90, 1.15, 0.35, "SMOOTHSTEP"), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", heat, col_a, col_b), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, heat, 0.0, 1.0, em_lo, em_hi, "SMOOTHSTEP"), val_node(nt, val_name, default_val)), em.inputs["Strength"])
    mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat

def _build_mach7_shock_cone(root: Any) -> bpy.types.Material:
    """Razor-thin grazing-Fresnel supersonic Mach-7 shockwave cone & impact shock ring (alpha <= 0.20, ZERO cellophane!)."""
    mat, nt, out = new_mat("Mat_Rail_Mach7ShockCone")
    u, ax_fade = _uv_axial_fade(nt, ramp_in=0.04, fade_start=0.18, tail_pow=1.85)
    turb = domain_warped_noise(nt, obj_vec(nt, root, (2.0, 5.2, 5.2)), 3.6, 0.14, 13.0, detail=5.5, rough=0.56, dist=0.95)
    rim = math_n(nt, "MULTIPLY", _facing_rim(nt, 0.28, 2.35), _abs_dot_ni_power(nt, 0.35), clamp=True)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", ax_fade, rim, clamp=True), map_range(nt, turb, 0.24, 0.86, 0.05, 0.20, "SMOOTHSTEP"), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, u, 0.0, 0.65, 0.0, 1.0, "SMOOTHSTEP"), (0.72, 0.96, 1.00, 1.0), (1.00, 0.56, 0.08, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, u, 0.0, 0.85, 12.5, 4.5, "SMOOTHSTEP"), val_node(nt, "Shock_Cone_Str", 1.0)), em.inputs["Strength"])
    mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat

def _build_rail_contact_trail(root: Any) -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_Rail_ContactTrail")
    u, ax_fade = _uv_axial_fade(nt, ramp_in=0.04, fade_start=0.18, tail_pow=1.55)
    turb = domain_warped_noise(nt, obj_vec(nt, root, (2.4, 4.4, 4.4)), 4.2, 0.20, 14.0, detail=6.0, rough=0.62, dist=1.25)
    mask = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", ax_fade, _abs_dot_ni_power(nt, 1.75), clamp=True), map_range(nt, turb, 0.20, 0.82, 0.22, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, u, 0.04, 0.62, 0.0, 1.0, "SMOOTHSTEP"), (0.72, 0.96, 1.00, 1.0), (1.00, 0.48, 0.018, 1.0))
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", mask, val_node(nt, "Trail_Strength", 15.5)), out)
    return mat

def _build_muzzle_copper_arc(root: Any) -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_Rail_MuzzleCopperArc")
    turb = domain_warped_noise(nt, obj_vec(nt, root, (2.6, 2.6, 2.6)), 4.4, 0.24, 14.0, detail=6.5, rough=0.64, dist=1.45)
    core = math_n(nt, "MULTIPLY", map_range(nt, turb, 0.24, 0.82, 0.25, 1.0, "SMOOTHSTEP"), _abs_dot_ni_power(nt, 1.5), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, turb, 0.28, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.42, 0.012, 1.0), (0.82, 0.96, 1.00, 1.0))
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", core, val_node(nt, "Muzzle_Arc_Strength", 13.5)), out)
    return mat

def _build_armor_spall_sparks(root: Any) -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_Rail_ArmorSpallSparks")
    n = noise(nt, obj_vec(nt, root, (6.5, 6.5, 6.5)), 20.0, detail=4.5, rough=0.56).outputs["Fac"]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, n, 0.14, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.42, 0.010, 1.0), (1.00, 0.90, 0.34, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, n, 0.14, 0.88, 0.78, 1.65), val_node(nt, "Spark_Strength", 36.0)), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat

def _build_armor_melted_rim(root: Any) -> bpy.types.Material:
    """Blinding red-hot torn/curled steel exit petals & sheared inner hole rim."""
    mat, nt, bsdf, _ = new_mat("Mat_Rail_ArmorMeltedRim", principled=True)
    turb = domain_warped_noise(nt, obj_vec(nt, root, (5.2, 5.2, 5.2)), 3.6, 0.16, 13.5, detail=6.5, rough=0.64, dist=1.15)
    hot = map_range(nt, turb, 0.14, 0.86, 0.0, 1.0, "SMOOTHSTEP")
    set_bsdf(bsdf, ((("Base Color",), (0.025, 0.016, 0.014, 1.0)), (("Metallic",), 0.82), (("Roughness",), 0.44)))
    c_ra = mix_n(nt, "RGBA", map_range(nt, hot, 0.0, 0.56, 0.0, 1.0, "SMOOTHSTEP"), (0.98, 0.12, 0.002, 1.0), (1.00, 0.40, 0.010, 1.0))
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, hot, 0.52, 0.94, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.40, 0.010, 1.0), (1.00, 0.78, 0.12, 1.0), a_sock=c_ra), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, hot, 0.0, 1.0, 8.0, 16.0), val_node(nt, "Rim_Heat", 1.0)), bsdf.inputs["Emission Strength"])
    add_bump(nt, turb, bsdf, strength=0.40, distance=0.0035)
    return mat

def _build_simple_glow(name: str, rgba: RGBA, val_name: str, default_str: float) -> bpy.types.Material:
    mat, nt, out = new_mat(name)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = rgba
    nt.links.new(val_node(nt, val_name, default_str), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat

def _build_stencil_brand() -> bpy.types.Material:
    mat, nt, bsdf, _ = new_mat("Mat_Rail_StencilBrand", principled=True)
    grit = noise(nt, obj_vec(nt, None, (7.0, 7.0, 7.0)), 18.0, detail=6.0, rough=0.64).outputs["Fac"]
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, grit, 0.24, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (0.78, 0.80, 0.82, 1.0), (0.96, 0.97, 0.98, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, grit, 0.0, 1.0, 0.64, 0.84), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ((("Metallic",), 0.02), (("Specular IOR Level", "Specular"), 0.30), (("Emission Strength",), 0.0)))
    add_bump(nt, grit, bsdf, strength=0.12, distance=0.0010)
    return mat

def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all AgX-calibrated, 100% local-space & shadow-bypassed VFX shaders for S2-25."""
    rail_r, plume_r, tgt_r = pick_root(local_roots, "railgun", "hero", "vfx"), pick_root(local_roots, "vfx", "dart", "hero"), pick_root(local_roots, "target", "vfx", "env")
    torch_wisps = _build_muzzle_torch_mat("Mat_Rail_MuzzleTorchWisps", plume_r, col_a=(0.98, 0.22, 0.003, 1.0), col_b=(1.00, 0.54, 0.018, 1.0), em_lo=4.5, em_hi=10.5, val_name="Torch_Wisp_Str", default_val=1.0, vec_scale=(2.0, 4.2, 4.2), s1=4.2, amp=0.30, s2=16.0, t_lo=0.45, t_hi=0.80, fade_start=0.14, tail_pow=2.2, edge_pow=2.65)
    return {
        "current_surge_rail1": _build_current_surge("Mat_Rail_CurrentSurgeR1", rail_r, (0.00, 0.62, 1.0, 1.0), CYAN_PULSE, default_str=10.5),
        "current_surge_rail2": _build_current_surge("Mat_Rail_CurrentSurgeR2", rail_r, (0.00, 0.52, 1.0, 1.0), CYAN_ELECTRIC, default_str=9.8),
        "armature_plasma_arc": _build_armature_plasma_arc(rail_r),
        "bfield_ring_glow": _build_bfield_rings(rail_r),
        "lorentz_force_chevron": _build_lorentz_chevrons(rail_r),
        "mach7_shock_cone": _build_mach7_shock_cone(plume_r),
        "mach7_plasma_throat": _build_feathered_additive("Mat_Rail_Mach7PlasmaThroat", plume_r, col_a=(0.20, 0.82, 1.0, 1.0), col_b=(0.94, 0.99, 1.0, 1.0), val_name="Throat_Strength", default_val=13.5, vec_scale=(2.4, 3.8, 3.8), s1=4.2, amp=0.18, s2=14.0, ramp_in=0.04, fade_start=0.22, tail_pow=1.85, edge_pow=2.0, t_min=0.28),
        "mach7_plasma_core": _build_feathered_additive("Mat_Rail_Mach7PlasmaCore", plume_r, col_a=(1.00, 0.68, 0.040, 1.0), col_b=(1.00, 0.96, 0.58, 1.0), val_name="Core_Strength", default_val=15.0, vec_scale=(1.8, 3.2, 3.2), s1=3.8, amp=0.20, s2=13.5, ramp_in=0.04, fade_start=0.24, tail_pow=1.80, edge_pow=2.1, t_min=0.20),
        "muzzle_torch_throat": _build_muzzle_torch_mat("Mat_Rail_MuzzleTorchThroat", plume_r, col_a=(0.18, 0.84, 1.00, 1.0), col_b=(1.00, 0.95, 0.72, 1.0), em_lo=11.0, em_hi=15.8, val_name="Torch_Throat_Str", default_val=1.0, vec_scale=(2.2, 4.2, 4.2), s1=4.0, amp=0.22, s2=14.5, t_lo=0.28, t_hi=0.76, fade_start=0.14, tail_pow=2.1, edge_pow=2.3),
        "muzzle_torch_core": _build_muzzle_torch_mat("Mat_Rail_MuzzleTorchCore", plume_r, col_a=(1.00, 0.48, 0.015, 1.0), col_b=(1.00, 0.88, 0.34, 1.0), em_lo=8.5, em_hi=14.2, val_name="Torch_Core_Str", default_val=1.0, vec_scale=(1.6, 3.6, 3.6), s1=3.8, amp=0.24, s2=14.0, t_lo=0.33, t_hi=0.78, fade_start=0.18, tail_pow=2.0, edge_pow=2.3),
        "muzzle_torch_fire": _build_muzzle_torch_mat("Mat_Rail_MuzzleTorchFire", plume_r, col_a=(1.00, 0.36, 0.008, 1.0), col_b=(1.00, 0.68, 0.035, 1.0), em_lo=5.5, em_hi=12.4, val_name="Torch_Fire_Str", default_val=1.0, vec_scale=(1.8, 3.8, 3.8), s1=3.6, amp=0.28, s2=14.5, t_lo=0.38, t_hi=0.78, fade_start=0.16, tail_pow=2.0, edge_pow=2.3),
        "muzzle_torch_wisps": torch_wisps,
        "muzzle_precharge_glow": _build_feathered_additive("Mat_Rail_MuzzlePreCharge", rail_r, col_a=(0.04, 0.54, 1.0, 1.0), col_b=(0.64, 0.95, 1.0, 1.0), val_name="PreCharge_Strength", default_val=8.2, vec_scale=(3.2, 6.0, 6.0), s1=4.5, amp=0.22, s2=14.0, ramp_in=0.14, fade_start=0.45, tail_pow=1.50, edge_pow=1.75, t_min=0.18),
        "dart_slipstream": _build_feathered_additive("Mat_Rail_DartSlipstream", plume_r, col_a=(1.00, 0.40, 0.010, 1.0), col_b=(1.00, 0.80, 0.14, 1.0), val_name="Slipstream_Strength", default_val=13.5, vec_scale=(1.6, 3.6, 3.6), s1=3.4, amp=0.16, s2=12.0, ramp_in=0.05, fade_start=0.22, tail_pow=1.75, edge_pow=2.0, t_min=0.14),
        "mach7_plasma_plume": _build_agx_fire_soot("Mat_Rail_Mach7PlasmaPlume", plume_r, col_a=(1.00, 0.36, 0.008, 1.0), col_b=(1.00, 0.68, 0.035, 1.0), soot_rgba=(0.018, 0.012, 0.009, 1.0), soot_cut=0.44, em_lo=8.0, em_hi=13.5, val_name="Plume_Intensity", default_val=1.0, vec_scale=(1.2, 2.8, 2.8), turb_s2=11.5),
        "mach7_shock_envelope": torch_wisps,
        "armor_spall_plume": _build_agx_fire_soot("Mat_Rail_ArmorSpallPlume", tgt_r, col_a=(1.00, 0.34, 0.006, 1.0), col_b=(1.00, 0.76, 0.09, 1.0), soot_rgba=(0.014, 0.013, 0.014, 1.0), soot_cut=0.40, em_lo=10.0, em_hi=15.5, val_name="Spall_Plume_Str", default_val=1.0, vec_scale=(1.6, 3.2, 3.2), turb_s2=13.0, fade_start=0.20, tail_pow=1.80),
        "rail_contact_trail": _build_rail_contact_trail(rail_r),
        "muzzle_copper_arc": _build_muzzle_copper_arc(plume_r),
        "armor_spall_sparks": _build_armor_spall_sparks(tgt_r),
        "armor_melted_rim": _build_armor_melted_rim(tgt_r),
        "capacitor_charge_glow": _build_simple_glow("Mat_Rail_CapacitorGlow", (0.04, 0.68, 1.0, 1.0), "Cap_Glow_Strength", 2.8),
        "contactor_spark": _build_simple_glow("Mat_Rail_ContactorSpark", (0.72, 0.96, 1.0, 1.0), "Contactor_Arc_Strength", 10.5),
        "worklamp_glow": _build_simple_glow("Mat_Rail_WorklampGlow", (1.0, 0.78, 0.46, 1.0), "Worklamp_Strength", 8.5),
        "stencil_brand": _build_stencil_brand(),
    }
