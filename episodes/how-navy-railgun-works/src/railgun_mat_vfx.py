"""railgun_mat_vfx.py — Blender 5.3 Node Helpers & AgX Electrodynamic/Plasma VFX Shaders (S2-25, <= 350 lines).

100% local-space (`TexCoord(object=local_root).Object`), Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT,
`[6]/[7]->[2]` RGBA), 2-stage domain-warped organic 3D `Noise` (ZERO Voronoi, ZERO Principled Volume),
AgX-calibrated saturated cyan/violet/amber emission (ZERO chalk-white clipping), feathered UV axial+radial
fades on plasma jet & dart slipstream, and 100% `LightPath.Is Shadow Ray -> Transparent BSDF` bypass.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

# AgX-Calibrated Saturated Electrodynamic & Mach-7 Plasma Palette (ZERO chalk-white washout)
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

def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None: tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None: return vec
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"])
    return mp.outputs["Vector"]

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
        if isinstance(s, (int, float)): m.inputs[idx].default_value = float(s)
        elif s is not None: nt.links.new(s, m.inputs[idx])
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

def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR", clamp: bool = True) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, clamp
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]

def mix_n(nt: Any, dtype: str, fac: Any, a_val: Any, b_val: Any, a_sock: Any = None, b_sock: Any = None, clamp: bool = True) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.clamp_factor = dtype, clamp
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a_val, b_val
    nt.links.new(fac, mx.inputs[0]) if not isinstance(fac, (int, float)) else setattr(mx.inputs[0], "default_value", float(fac))
    if a_sock is not None: nt.links.new(a_sock, mx.inputs[ia])
    if b_sock is not None: nt.links.new(b_sock, mx.inputs[ib])
    return mx.outputs[io]

def val_node(nt: Any, name: str, default: float) -> Any:
    vn = nt.nodes.new("ShaderNodeValue")
    vn.name, vn.label, vn.outputs[0].default_value = name, name, float(default)
    return vn.outputs[0]

def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float = 0.0015, normal_in: Any = None) -> Any:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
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
    nt.links.new(lp.outputs["Is Shadow Ray"], ms.inputs["Fac"])
    nt.links.new(shader_sock, ms.inputs[1]); nt.links.new(tr.outputs["BSDF"], ms.inputs[2])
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

def _uv_axial_fade(nt: Any, ramp_in: float = 0.08, fade_start: float = 0.28, tail_pow: float = 1.7) -> tuple[Any, Any]:
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    u = sep.outputs["X"]
    return u, math_n(nt, "MULTIPLY", map_range(nt, u, 0.0, ramp_in, 0.0, 1.0, "SMOOTHSTEP"), math_n(nt, "POWER", map_range(nt, u, fade_start, 1.0, 1.0, 0.0, "SMOOTHSTEP"), v1=tail_pow, clamp=True), clamp=True)

def _wave_node(nt: Any, vec_sock: Any, wtype: str, direction: str, profile: str, scale: float, dist: float, phase_nm: str) -> Any:
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.wave_profile = wtype, profile
    setattr(wv, "bands_direction" if wtype == "BANDS" else "rings_direction", direction)
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = float(scale), float(dist)
    nt.links.new(vec_sock, wv.inputs["Vector"]); nt.links.new(val_node(nt, phase_nm, 0.0), wv.inputs["Phase Offset"])
    return wv.outputs["Fac"]

def _build_current_surge(name: str, root: Any, col_a: RGBA, col_b: RGBA, *, default_str: float) -> bpy.types.Material:
    """Sleek crisp glowing electric-cyan edge-current ribbons (smooth longitudinal flow, ZERO zebra blocks)."""
    mat, nt, out = new_mat(name)
    o_vec = obj_vec(nt, root, (0.9, 2.0, 2.0))
    turb = domain_warped_noise(nt, o_vec, 2.2, 0.10, 7.5, detail=5.0, rough=0.55, dist=0.75)
    pulse = map_range(nt, _wave_node(nt, o_vec, "BANDS", "X", "SIN", 2.2, 0.65, "Surge_Phase"), 0.0, 1.0, 0.42, 1.0, "SMOOTHSTEP")
    fil = map_range(nt, turb, 0.25, 0.85, 0.55, 1.0, "SMOOTHSTEP")
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", pulse, fil, clamp=True), _facing_core(nt, 0.52, 1.15), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, sig, 0.20, 0.88, 0.0, 1.0, "SMOOTHSTEP"), col_a, col_b)
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", sig, val_node(nt, "Surge_Strength", default_str)), out)
    return mat


def _build_armature_plasma_arc(root: Any) -> bpy.types.Material:
    """Incandescent cyan-white branching armature plasma filaments (`Arc_Strength=9..12`)."""
    mat, nt, out = new_mat("Mat_Rail_ArmatureArc")
    arc = domain_warped_noise(nt, obj_vec(nt, root, (3.6, 3.6, 1.8)), 4.6, 0.20, 15.0, detail=6.5, rough=0.62, dist=1.35)
    core = math_n(nt, "MULTIPLY", map_range(nt, arc, 0.28, 0.84, 0.34, 1.0, "SMOOTHSTEP"), _facing_core(nt, 0.54, 1.15), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, core, 0.32, 0.86, 0.0, 1.0, "SMOOTHSTEP"), (0.00, 0.58, 1.00, 1.0), (0.78, 0.96, 1.00, 1.0))
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", core, val_node(nt, "Arc_Strength", 11.0)), out)
    return mat

def _build_bfield_rings(root: Any) -> bpy.types.Material:
    """Cyan-violet B-field torus depth: `VIOLET_BFIELD` outer grazing arcs -> `CYAN_ELECTRIC` inner bore (`5.4`)."""
    mat, nt, out = new_mat("Mat_Rail_BFieldRings")
    o_vec = obj_vec(nt, root, (1.0, 1.0, 1.0))
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(o_vec, sep.inputs["Vector"])
    outer_z = map_range(nt, math_n(nt, "ABSOLUTE", math_n(nt, "SUBTRACT", sep.outputs["Z"], v1=2.10)), 0.045, 0.185, 0.0, 1.0, "SMOOTHSTEP")
    graz = _facing_rim(nt, 0.42, 1.30)
    v_fac = math_n(nt, "ADD", math_n(nt, "MULTIPLY", outer_z, v1=0.60), math_n(nt, "MULTIPLY", graz, v1=0.45), clamp=True)
    band = map_range(nt, _wave_node(nt, obj_vec(nt, root, (1.6, 1.6, 1.6)), "RINGS", "X", "SIN", 4.4, 0.55, "BField_Phase"), 0.16, 0.88, 0.54, 1.0, "SMOOTHSTEP")
    rim = math_n(nt, "ADD", math_n(nt, "MULTIPLY", graz, v1=0.58), math_n(nt, "MULTIPLY", band, v1=0.58), clamp=True)
    col = mix_n(nt, "RGBA", v_fac, CYAN_ELECTRIC, VIOLET_BFIELD)
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", rim, val_node(nt, "BField_Strength", 5.4)), out)
    return mat

def _build_lorentz_chevrons(root: Any) -> bpy.types.Material:
    """Distinct molten amber-gold Lorentz forward thrust arrows (`(1.0, 0.48, 0.04)` @ Emission 5.5-7.5)."""
    mat, nt, out = new_mat("Mat_Rail_LorentzChevrons")
    glow = map_range(nt, _wave_node(nt, obj_vec(nt, root, (1.4, 1.4, 1.4)), "BANDS", "X", "SIN", 3.4, 0.25, "Lorentz_Phase"), 0.14, 0.90, 0.62, 1.0, "SMOOTHSTEP")
    col = mix_n(nt, "RGBA", map_range(nt, _facing_rim(nt, 0.42, 1.20), 0.10, 0.85, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.32, 0.008, 1.0), (1.00, 0.48, 0.040, 1.0))
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", glow, val_node(nt, "Lorentz_Strength", 6.5)), out)
    return mat

def _build_mach7_plasma_plume(root: Any) -> bpy.types.Material:
    """Deep electric-blue/violet copper-vapor root (`u=0..0.28`) -> AgX molten amber-gold wake (`(1.0,0.42,0.012)->(1.0,0.80,0.18)`)."""
    mat, nt, out = new_mat("Mat_Rail_Mach7PlasmaPlume")
    u, ax_fade = _uv_axial_fade(nt, ramp_in=0.05, fade_start=0.28, tail_pow=1.75)
    turb = domain_warped_noise(nt, obj_vec(nt, root, (1.1, 2.6, 2.6)), 3.2, 0.18, 10.5, detail=6.5, rough=0.60, dist=1.30)
    mask = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", ax_fade, _facing_core(nt, 0.50, 2.05), clamp=True), map_range(nt, turb, 0.24, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    c_gold = mix_n(nt, "RGBA", map_range(nt, turb, 0.28, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.42, 0.012, 1.0), (1.00, 0.80, 0.18, 1.0))
    c_root = mix_n(nt, "RGBA", map_range(nt, u, 0.00, 0.14, 0.0, 1.0, "SMOOTHSTEP"), VIOLET_BFIELD, CYAN_ELECTRIC)
    c_jet = mix_n(nt, "RGBA", map_range(nt, u, 0.04, 0.28, 1.0, 0.0, "SMOOTHSTEP"), AMBER_HOT, CYAN_ELECTRIC, a_sock=c_gold, b_sock=c_root)
    _wire_additive_emission(nt, c_jet, math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", mask, v1=21.0), val_node(nt, "Plume_Intensity", 1.0)), out)
    return mat

def _build_mach7_plasma_core(root: Any) -> bpy.types.Material:
    """Sleek feathered inner muzzle & armor-breach molten plasma needle (`Core_Strength=19.5`)."""
    mat, nt, out = new_mat("Mat_Rail_Mach7PlasmaCore")
    _, ax_fade = _uv_axial_fade(nt, ramp_in=0.04, fade_start=0.26, tail_pow=1.75)
    turb = domain_warped_noise(nt, obj_vec(nt, root, (1.6, 2.8, 2.8)), 3.6, 0.16, 12.0, detail=6.0, rough=0.58, dist=1.20)
    core = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", ax_fade, _facing_core(nt, 0.52, 2.15), clamp=True), map_range(nt, turb, 0.22, 0.82, 0.24, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, core, 0.28, 0.88, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.42, 0.012, 1.0), (1.00, 0.86, 0.30, 1.0))
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", core, val_node(nt, "Core_Strength", 16.5)), out)
    return mat

def _build_mach7_shock_envelope(root: Any) -> bpy.types.Material:
    """Soft core-weighted feathered Mach shock-diamond vapor halo (`pow(1-Facing,2.6)*noise, Shock_Strength=1.4`, ZERO cellophane rim!)."""
    mat, nt, out = new_mat("Mat_Rail_Mach7ShockEnvelope")
    _, ax_fade = _uv_axial_fade(nt, ramp_in=0.10, fade_start=0.22, tail_pow=1.90)
    o_vec = obj_vec(nt, root, (1.2, 2.4, 2.4))
    turb = domain_warped_noise(nt, o_vec, 2.8, 0.14, 9.5, detail=5.5, rough=0.56, dist=0.95)
    diam = map_range(nt, _wave_node(nt, o_vec, "BANDS", "X", "SIN", 4.6, 0.35, "Shock_Phase"), 0.0, 1.0, 0.52, 1.0, "SMOOTHSTEP")
    halo = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", _facing_core(nt, 0.48, 2.60), map_range(nt, turb, 0.22, 0.84, 0.18, 1.0, "SMOOTHSTEP"), clamp=True), diam, clamp=True)
    col = mix_n(nt, "RGBA", halo, (0.52, 0.76, 1.00, 1.0), (1.00, 0.78, 0.38, 1.0))
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", ax_fade, halo, clamp=True), val_node(nt, "Shock_Strength", 1.4)), out)
    return mat

def _build_armor_spall_plume(root: Any) -> bpy.types.Material:
    """Expanding conical hypervelocity spall/plasma burst (molten orange-gold feathered edges, ZERO white marshmallow)."""
    mat, nt, out = new_mat("Mat_Rail_ArmorSpallPlume")
    u, ax_fade = _uv_axial_fade(nt, ramp_in=0.04, fade_start=0.22, tail_pow=1.85)
    turb = domain_warped_noise(nt, obj_vec(nt, root, (1.8, 3.2, 3.2)), 3.8, 0.22, 12.5, detail=6.5, rough=0.64, dist=1.35)
    mask = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", ax_fade, _facing_core(nt, 0.50, 2.25), clamp=True), map_range(nt, turb, 0.28, 0.82, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    c_edge = mix_n(nt, "RGBA", map_range(nt, turb, 0.24, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.32, 0.006, 1.0), (1.00, 0.68, 0.06, 1.0))
    col = mix_n(nt, "RGBA", map_range(nt, u, 0.0, 0.28, 1.0, 0.0, "SMOOTHSTEP"), AMBER_GOLD, (1.00, 0.82, 0.22, 1.0), a_sock=c_edge)
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", mask, val_node(nt, "Spall_Plume_Str", 13.5)), out)
    return mat

def _build_rail_contact_trail(root: Any) -> bpy.types.Material:
    """Heated cyan-amber plasma wake streak behind accelerating armature sled (`f=1237..1326`)."""
    mat, nt, out = new_mat("Mat_Rail_ContactTrail")
    u, ax_fade = _uv_axial_fade(nt, ramp_in=0.04, fade_start=0.20, tail_pow=1.65)
    turb = domain_warped_noise(nt, obj_vec(nt, root, (2.2, 4.0, 4.0)), 4.0, 0.16, 13.0, detail=5.5, rough=0.58, dist=1.10)
    mask = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", ax_fade, _facing_core(nt, 0.50, 1.75), clamp=True), map_range(nt, turb, 0.22, 0.84, 0.20, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, u, 0.05, 0.72, 0.0, 1.0, "SMOOTHSTEP"), CYAN_PULSE, (1.00, 0.52, 0.025, 1.0))
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", mask, val_node(nt, "Trail_Strength", 11.0)), out)
    return mat

def _build_dart_slipstream(root: Any) -> bpy.types.Material:
    """Clean pure-additive incandescent amber-gold dart plasma wake (ZERO muddy brown sky darkening)."""
    mat, nt, out = new_mat("Mat_Rail_DartSlipstream")
    _, ax_fade = _uv_axial_fade(nt, ramp_in=0.06, fade_start=0.24, tail_pow=1.75)
    turb = domain_warped_noise(nt, obj_vec(nt, root, (1.5, 3.4, 3.4)), 3.2, 0.14, 11.5, detail=6.0, rough=0.58, dist=1.10)
    raw = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", ax_fade, _facing_core(nt, 0.48, 2.05), clamp=True), map_range(nt, turb, 0.26, 0.82, 0.10, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, turb, 0.28, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.42, 0.012, 1.0), (1.00, 0.80, 0.18, 1.0))
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", raw, v1=8.5), val_node(nt, "Slipstream_Strength", 1.0)), out)
    return mat

def _build_muzzle_copper_arc(root: Any) -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_Rail_MuzzleCopperArc")
    turb = domain_warped_noise(nt, obj_vec(nt, root, (2.4, 2.4, 2.4)), 4.0, 0.22, 13.0, detail=6.0, rough=0.64, dist=1.45)
    core = math_n(nt, "MULTIPLY", map_range(nt, turb, 0.28, 0.82, 0.25, 1.0, "SMOOTHSTEP"), _facing_core(nt, 0.48, 1.3), clamp=True)
    _wire_additive_emission(nt, mix_n(nt, "RGBA", map_range(nt, turb, 0.30, 0.78, 0.0, 1.0, "SMOOTHSTEP"), VIOLET_BFIELD, CYAN_ELECTRIC), math_n(nt, "MULTIPLY", core, val_node(nt, "Muzzle_Arc_Strength", 14.0)), out)
    return mat

def _build_armor_spall_sparks(root: Any) -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_Rail_ArmorSpallSparks")
    n = noise(nt, obj_vec(nt, root, (6.5, 6.5, 6.5)), 20.0, detail=4.5, rough=0.56).outputs["Fac"]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, n, 0.18, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.36, 0.008, 1.0), (1.00, 0.74, 0.10, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, n, 0.14, 0.88, 0.65, 1.50), val_node(nt, "Spark_Strength", 24.0)), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat

def _build_armor_melted_rim(root: Any) -> bpy.types.Material:
    """Thin sheared inner fracture rim emission ONLY: AgX molten amber-gold -> white-hot core (ZERO peach washout)."""
    mat, nt, bsdf, _ = new_mat("Mat_Rail_ArmorMeltedRim", principled=True)
    turb = domain_warped_noise(nt, obj_vec(nt, root, (4.8, 4.8, 4.8)), 3.2, 0.14, 12.5, detail=6.0, rough=0.62, dist=1.05)
    hot = map_range(nt, turb, 0.16, 0.86, 0.0, 1.0, "SMOOTHSTEP")
    set_bsdf(bsdf, ((("Base Color",), (0.03, 0.02, 0.018, 1.0)), (("Metallic",), 0.80), (("Roughness",), 0.44)))
    c_ra = mix_n(nt, "RGBA", map_range(nt, hot, 0.0, 0.55, 0.0, 1.0, "SMOOTHSTEP"), (0.95, 0.16, 0.004, 1.0), (1.00, 0.40, 0.010, 1.0))
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, hot, 0.52, 0.95, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.40, 0.010, 1.0), (1.00, 0.86, 0.36, 1.0), a_sock=c_ra), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, hot, 0.0, 1.0, 5.5, 14.0), val_node(nt, "Rim_Heat", 1.0)), bsdf.inputs["Emission Strength"])
    add_bump(nt, turb, bsdf, strength=0.38, distance=0.0035)
    return mat

def _build_simple_glow(name: str, rgba: RGBA, val_name: str, default_str: float) -> bpy.types.Material:
    mat, nt, out = new_mat(name)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = rgba
    nt.links.new(val_node(nt, val_name, default_str), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat

def _build_stencil_brand() -> bpy.types.Material:
    mat, nt, bsdf, _ = new_mat("Mat_Rail_StencilBrand", principled=True)
    grit = noise(nt, obj_vec(nt, None, (7.0, 7.0, 7.0)), 18.0, detail=6.0, rough=0.64).outputs["Fac"]
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, grit, 0.24, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (0.68, 0.70, 0.72, 1.0), (0.90, 0.92, 0.93, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, grit, 0.0, 1.0, 0.68, 0.88), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ((("Metallic",), 0.02), (("Specular IOR Level", "Specular"), 0.30), (("Emission Strength",), 0.0)))
    add_bump(nt, grit, bsdf, strength=0.12, distance=0.0010)
    return mat

def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all AgX-calibrated, 100% local-space & shadow-bypassed VFX shaders for S2-25."""
    rail_r, plume_r, tgt_r = pick_root(local_roots, "railgun", "hero", "vfx"), pick_root(local_roots, "vfx", "dart", "hero"), pick_root(local_roots, "target", "vfx", "env")
    return {
        "current_surge_rail1": _build_current_surge("Mat_Rail_CurrentSurgeR1", rail_r, (0.00, 0.50, 1.0, 1.0), CYAN_PULSE, default_str=7.2),
        "current_surge_rail2": _build_current_surge("Mat_Rail_CurrentSurgeR2", rail_r, (0.00, 0.44, 1.0, 1.0), CYAN_ELECTRIC, default_str=6.8),
        "armature_plasma_arc": _build_armature_plasma_arc(rail_r),
        "bfield_ring_glow": _build_bfield_rings(rail_r),
        "lorentz_force_chevron": _build_lorentz_chevrons(rail_r),
        "mach7_plasma_plume": _build_mach7_plasma_plume(plume_r),
        "mach7_plasma_core": _build_mach7_plasma_core(plume_r),
        "mach7_shock_envelope": _build_mach7_shock_envelope(plume_r),
        "armor_spall_plume": _build_armor_spall_plume(tgt_r),
        "rail_contact_trail": _build_rail_contact_trail(rail_r),
        "dart_slipstream": _build_dart_slipstream(plume_r),
        "muzzle_copper_arc": _build_muzzle_copper_arc(plume_r),
        "armor_spall_sparks": _build_armor_spall_sparks(tgt_r),
        "armor_melted_rim": _build_armor_melted_rim(tgt_r),
        "capacitor_charge_glow": _build_simple_glow("Mat_Rail_CapacitorGlow", (0.00, 0.56, 1.0, 1.0), "Cap_Glow_Strength", 5.8),
        "contactor_spark": _build_simple_glow("Mat_Rail_ContactorSpark", CYAN_ELECTRIC, "Contactor_Arc_Strength", 9.0),
        "worklamp_glow": _build_simple_glow("Mat_Rail_WorklampGlow", (1.0, 0.74, 0.40, 1.0), "Worklamp_Strength", 10.0),
        "stencil_brand": _build_stencil_brand(),
    }
