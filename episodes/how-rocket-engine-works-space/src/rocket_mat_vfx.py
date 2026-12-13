"""rocket_mat_vfx.py — Blender 5.3 Node Helpers & AgX Cryogenic/Vacuum-Plume VFX Shaders (S2-28, <= 350 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

LOX_BLUE: RGBA = (0.06, 0.58, 1.00, 1.0); LOX_ICE: RGBA = (0.38, 0.82, 1.00, 1.0)
RP1_AMBER: RGBA = (0.95, 0.42, 0.02, 1.0); RP1_HONEY: RGBA = (1.00, 0.68, 0.12, 1.0)
AMBER_DEEP: RGBA = (1.00, 0.24, 0.005, 1.0); AMBER_GOLD: RGBA = (1.00, 0.62, 0.028, 1.0)
AMBER_WHITE: RGBA = (1.00, 0.94, 0.66, 1.0); SOOT_BLACK: RGBA = (0.04, 0.008, 0.001, 1.0)
VAC_VIOLET: RGBA = (0.34, 0.16, 1.00, 1.0); VAC_CYAN: RGBA = (0.10, 0.48, 1.00, 1.0)
REACT_CYAN: RGBA = (0.06, 0.62, 1.00, 1.0); ATMO_AZURE: RGBA = (0.05, 0.34, 1.00, 1.0); ATMO_BRIGHT: RGBA = (0.24, 0.72, 1.00, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return local_roots.get("rocket") or local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)

def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled:
        return mat, nt, out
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
    if local_root is not None:
        tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None:
        return vec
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
        if isinstance(s, (int, float)):
            m.inputs[idx].default_value = float(s)
        elif s is not None:
            nt.links.new(s, m.inputs[idx])
        elif v is not None:
            m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]

def vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None:
        nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None:
        vm.inputs[1].default_value = vec1
    if scale is not None:
        vm.inputs["Scale"].default_value = float(scale)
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
    if a_sock is not None:
        nt.links.new(a_sock, mx.inputs[ia])
    if b_sock is not None:
        nt.links.new(b_sock, mx.inputs[ib])
    return mx.outputs[io]

def val_node(nt: Any, name: str, default: float) -> Any:
    vn = nt.nodes.new("ShaderNodeValue")
    vn.name, vn.label, vn.outputs[0].default_value = name, name, float(default)
    return vn.outputs[0]

def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float = 0.002, normal_in: Any = None) -> Any:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None:
        nt.links.new(normal_in, bp.inputs["Normal"])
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
    nt.links.new(alpha_sock, ms.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(shader_sock, ms.inputs[2])
    shadow_bypass(nt, ms.outputs["Shader"], out)

def wire_additive_emission(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(col_sock, em.inputs["Color"]); nt.links.new(str_sock, em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)

def facing_core(nt: Any, blend: float = 0.45, power: float = 1.45) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=power, clamp=True)

def facing_rim(nt: Any, blend: float = 0.34, power: float = 2.0) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", lw.outputs["Facing"], v1=power, clamp=True)

def _scroll_vec_z(nt: Any, local_root: Any, scale: VEC3, phase_name: str) -> Any:
    comb = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(val_node(nt, phase_name, 0.0), comb.inputs["Z"])
    return vmath(nt, "ADD", obj_vec(nt, local_root, scale), s1=comb.outputs["Vector"])

def _wave_z(nt: Any, vec_sock: Any, scale: float, dist: float, phase_nm: str, profile: str = "SAW") -> Any:
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "Z", profile
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = float(scale), float(dist)
    nt.links.new(vec_sock, wv.inputs["Vector"]); nt.links.new(val_node(nt, phase_nm, 0.0), wv.inputs["Phase Offset"])
    return wv.outputs["Fac"]


def _build_propellant_fluid(name: str, root: Any, col_a: RGBA, col_b: RGBA, *, ior: float, trans: float, phase_nm: str, glow_nm: str, glow_def: float) -> bpy.types.Material:
    """Translucent jewel cryogenic LOX (`-183C`) or amber RP-1 fluid (Rough=0.15, Coat=0.15: zero softbox glare)."""
    mat, nt, bsdf, out = new_mat(name, principled=True)
    turb = domain_warped_noise(nt, _scroll_vec_z(nt, root, (1.8, 1.8, 1.4), phase_nm), 2.2, 0.14, 7.2, detail=6.0, rough=0.58, dist=0.85)
    col = mix_n(nt, "RGBA", map_range(nt, turb, 0.24, 0.80, 0.0, 1.0, "SMOOTHSTEP"), col_a, col_b)
    nt.links.new(col, bsdf.inputs["Base Color"]); nt.links.new(col, bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, turb, 0.20, 0.85, 0.65, 1.35), val_node(nt, glow_nm, glow_def)), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Roughness",), 0.15), (("Metallic",), 0.0), (("IOR",), ior), (("Transmission Weight", "Transmission"), trans), (("Coat Weight", "Clearcoat"), 0.15), (("Coat Roughness", "Clearcoat Roughness"), 0.18)))
    add_bump(nt, turb, bsdf, strength=0.18, distance=0.005)
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_cryo_frost_vapor(root: Any) -> bpy.types.Material:
    """Boiling `-183C` cryo-LOX vapor with 0->1->0 soft-feathered axial Z rim fade (>=16% before open ends)."""
    mat, nt, bsdf, out = new_mat("Mat_Rkt_CryoFrostVapor", principled=True)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ax_fade = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], 0.16, 0.36, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], 0.84, 0.64, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    s_vec = _scroll_vec_z(nt, root, (1.6, 1.6, 1.0), "Vapor_Phase")
    wisp = domain_warped_noise(nt, s_vec, 2.2, 0.22, 7.6, detail=6.5, rough=0.64, dist=1.18)
    glint = map_range(nt, noise(nt, s_vec, 44.0, detail=4.0, rough=0.45).outputs["Fac"], 0.70, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    set_bsdf(bsdf, ((("Base Color",), (0.76, 0.92, 1.00, 1.0)), (("Roughness",), 0.82), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.12), (("Emission Color",), LOX_ICE)))
    nt.links.new(map_range(nt, glint, 0.0, 1.0, 0.22, 1.35), bsdf.inputs["Emission Strength"])
    soft = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", facing_core(nt, 0.44, 2.4), ax_fade, clamp=True), map_range(nt, wisp, 0.34, 0.82, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, math_n(nt, "MULTIPLY", soft, val_node(nt, "Cryo_Vapor_Alpha", 0.24), clamp=True), bsdf.outputs["BSDF"], out)
    return mat


def _build_cryo_frost_crystals(root: Any) -> bpy.types.Material:
    """Micro-clustered `-183C` icy-blue cryo-LOX frost crystal glints (`1.2..2.2` strength, zero white confetti)."""
    mat, nt, out = new_mat("Mat_Rkt_CryoFrostCrystals")
    sp = map_range(nt, noise(nt, _scroll_vec_z(nt, root, (7.0, 7.0, 7.0), "Vapor_Phase"), 22.0, detail=3.0).outputs["Fac"], 0.38, 0.86, 0.30, 1.0, "SMOOTHSTEP")
    col = mix_n(nt, "RGBA", facing_rim(nt, 0.36, 1.6), LOX_BLUE, LOX_ICE)
    wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", sp, val_node(nt, "Cryo_Crystal_Strength", 1.6)), map_range(nt, facing_rim(nt, 0.40, 1.4), 0.0, 1.0, 0.40, 1.0)), out)
    return mat


def _build_jet_flameout_sparks(_root: Any) -> bpy.types.Material:
    """Beat-1A vivid dying molten-orange afterburner sputter & dark choke smoke curls (local nozzle space)."""
    mat, nt, out = new_mat("Mat_Rkt_JetFlameoutSparks")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    ax = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], -1.84, -1.20, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], -0.82, -0.95, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    n = domain_warped_noise(nt, _scroll_vec_z(nt, None, (2.6, 2.6, 1.6), "Jet_Sputter_Phase"), 2.8, 0.24, 9.8, detail=6.5, rough=0.68, dist=1.40)
    wisp = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", facing_core(nt, 0.42, 2.0), ax, clamp=True), map_range(nt, n, 0.32, 0.82, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    ember = map_range(nt, n, 0.46, 0.80, 0.0, 1.0, "SMOOTHSTEP")
    smoke, em, ms = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
    set_bsdf(smoke, ((("Base Color",), (0.032, 0.034, 0.040, 1.0)), (("Roughness",), 0.94), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.04)))
    nt.links.new(mix_n(nt, "RGBA", ember, AMBER_DEEP, AMBER_GOLD), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", ember, val_node(nt, "Jet_Flame_Strength", 16.5)), em.inputs["Strength"])
    nt.links.new(ember, ms.inputs["Fac"]); nt.links.new(smoke.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    mix_transparent(nt, math_n(nt, "MULTIPLY", wisp, v1=0.78, clamp=True), ms.outputs["Shader"], out)
    return mat


def _build_chamber_plasma_3300c(root: Any) -> bpy.types.Material:
    """High-contrast AgX 3,300C plasma: dark soot pockets -> crimson-amber -> molten gold (white-gold ONLY at throat)."""
    mat, nt, out = new_mat("Mat_Rkt_ChamberPlasma3300C")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, root), sep.inputs["Vector"])
    throat_w = map_range(nt, sep.outputs["Z"], -1.42, -1.62, 0.0, 1.0, "SMOOTHSTEP")
    turb = domain_warped_noise(nt, _scroll_vec_z(nt, root, (2.2, 2.2, 1.3), "Chamber_Phase"), 2.6, 0.24, 9.6, detail=7.0, rough=0.65, dist=1.45)
    core_f = facing_core(nt, 0.42, 2.2)
    fire_m = map_range(nt, turb, 0.34, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    hot_m = map_range(nt, turb, 0.54, 0.88, 0.0, 1.0, "SMOOTHSTEP")
    c_soot = mix_n(nt, "RGBA", map_range(nt, turb, 0.24, 0.52, 0.0, 1.0, "SMOOTHSTEP"), SOOT_BLACK, AMBER_DEEP)
    c_gold = mix_n(nt, "RGBA", hot_m, AMBER_DEEP, AMBER_GOLD, a_sock=c_soot)
    col = mix_n(nt, "RGBA", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", hot_m, core_f, clamp=True), throat_w, clamp=True), AMBER_GOLD, AMBER_WHITE, a_sock=c_gold)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", core_f, map_range(nt, fire_m, 0.0, 1.0, 0.04, 1.0), clamp=True), map_range(nt, throat_w, 0.0, 1.0, 0.88, 1.12))
    wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", sig, val_node(nt, "Chamber_Intensity", 10.0)), out)
    return mat


def _build_injector_spray_mist(root: Any) -> bpy.types.Material:
    """Motion-streaked dual-propellant atomization jet cones: amber RP-1 (-X) meeting icy-cyan LOX (+X)."""
    mat, nt, out = new_mat("Mat_Rkt_InjectorSprayMist")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, root), sep.inputs["Vector"])
    ax = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], -1.30, -1.02, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], -0.74, -0.80, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    streak = domain_warped_noise(nt, _scroll_vec_z(nt, root, (8.0, 8.0, 1.2), "Injector_Phase"), 2.4, 0.10, 6.0, detail=5.5, rough=0.58, dist=0.65)
    col = mix_n(nt, "RGBA", map_range(nt, sep.outputs["X"], -0.22, 0.22, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.44, 0.02, 1.0), REACT_CYAN)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", facing_core(nt, 0.45, 2.8), ax, clamp=True), map_range(nt, streak, 0.30, 0.84, 0.14, 1.0, "SMOOTHSTEP"), clamp=True)
    wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", sig, val_node(nt, "Injector_Strength", 3.2)), out)
    return mat


def _build_vacuum_plume_outer(root: Any) -> bpy.types.Material:
    """Parabolic vacuum bell plume: molten amber-gold exit -> luminous electric violet-sapphire halo (0.35x backface)."""
    mat, nt, out = new_mat("Mat_Rkt_VacuumPlumeOuter")
    sep, geom = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(obj_vec(nt, root), sep.inputs["Vector"])
    exit_hot = map_range(nt, sep.outputs["Z"], -4.5, -2.1, 0.0, 1.0, "SMOOTHSTEP")
    mid_amber = map_range(nt, sep.outputs["Z"], -6.0, -3.2, 0.0, 1.0, "SMOOTHSTEP")
    axial_fade = map_range(nt, sep.outputs["Z"], -11.6, -2.0, 0.0, 1.0, "SMOOTHSTEP")
    bf_att = mix_n(nt, "FLOAT", geom.outputs["Backfacing"], 1.0, 0.35)
    wisp = domain_warped_noise(nt, _scroll_vec_z(nt, root, (0.95, 0.95, 0.36), "Plume_Phase"), 2.0, 0.18, 6.6, detail=6.0, rough=0.60, dist=1.12)
    outer_col = mix_n(nt, "RGBA", map_range(nt, facing_rim(nt, 0.32, 2.1), 0.10, 0.82, 0.0, 1.0, "SMOOTHSTEP"), VAC_CYAN, VAC_VIOLET)
    plume_col = mix_n(nt, "RGBA", mid_amber, (1.00, 0.44, 0.02, 1.0), (1.00, 0.44, 0.02, 1.0), a_sock=outer_col)
    plume_col = mix_n(nt, "RGBA", exit_hot, (1.00, 0.44, 0.02, 1.0), AMBER_GOLD, a_sock=plume_col)
    shape = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", facing_core(nt, 0.45, 3.2), bf_att, clamp=True), axial_fade, clamp=True), map_range(nt, wisp, 0.22, 0.82, 0.32, 1.0, "SMOOTHSTEP"), clamp=True)
    wire_additive_emission(nt, plume_col, math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", shape, map_range(nt, exit_hot, 0.0, 1.0, 4.8, 14.5)), val_node(nt, "Plume_Intensity", 1.0)), out)
    return mat


def _build_vacuum_plume_core(root: Any) -> bpy.types.Material:
    """Front-gated Mach-diamond core (`Scale=0.46`, 3-4 standing diamonds tapering below Z=-7.2m, zero Slinky!)."""
    mat, nt, out = new_mat("Mat_Rkt_VacuumPlumeCore")
    o_vec, sep, geom = obj_vec(nt, root), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(o_vec, sep.inputs["Vector"])
    ax = map_range(nt, sep.outputs["Z"], -7.8, -2.0, 0.0, 1.0, "SMOOTHSTEP")
    d_taper = map_range(nt, sep.outputs["Z"], -7.3, -3.0, 0.0, 1.0, "SMOOTHSTEP")
    throat_flare = map_range(nt, sep.outputs["Z"], -3.9, -1.78, 0.0, 1.0, "SMOOTHSTEP")
    front_only = mix_n(nt, "FLOAT", geom.outputs["Backfacing"], 1.0, 0.0)
    turb = domain_warped_noise(nt, _scroll_vec_z(nt, root, (1.4, 1.4, 0.52), "Plume_Core_Phase"), 2.4, 0.12, 8.2, detail=5.5, rough=0.58, dist=1.10)
    wv_d = nt.nodes.new("ShaderNodeTexWave")
    wv_d.wave_type, wv_d.bands_direction, wv_d.wave_profile = "BANDS", "Z", "SIN"
    wv_d.inputs["Scale"].default_value, wv_d.inputs["Distortion"].default_value = 0.46, 0.14
    nt.links.new(o_vec, wv_d.inputs["Vector"])
    nt.links.new(val_node(nt, "Plume_Diamond_Flutter", 0.0), wv_d.inputs["Phase Offset"])
    cusps = math_n(nt, "MULTIPLY", math_n(nt, "POWER", map_range(nt, wv_d.outputs["Fac"], 0.18, 0.96, 0.0, 1.0, "SMOOTHSTEP"), v1=2.4, clamp=True), d_taper, clamp=True)
    diamonds = math_n(nt, "MAXIMUM", map_range(nt, cusps, 0.0, 1.0, 0.16, 1.0), throat_flare, clamp=True)
    core = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", facing_core(nt, 0.44, 2.6), front_only, clamp=True), math_n(nt, "MULTIPLY", ax, diamonds, clamp=True), clamp=True), map_range(nt, turb, 0.22, 0.82, 0.56, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, math_n(nt, "MULTIPLY", math_n(nt, "MAXIMUM", cusps, throat_flare, clamp=True), facing_core(nt, 0.48, 1.6), clamp=True), 0.18, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.42, 0.02, 1.0), AMBER_WHITE)
    wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", core, val_node(nt, "Plume_Core_Strength", 13.0)), out)
    return mat


def _build_vector_arrow(name: str, root: Any, col_a: RGBA, col_b: RGBA, phase_nm: str, str_nm: str, default_str: float) -> bpy.types.Material:
    """Diegetic saturated scrolling flow/force arrow shader (amber-orange pressure vs electric cyan reaction)."""
    mat, nt, out = new_mat(name)
    pulse = map_range(nt, _wave_z(nt, obj_vec(nt, root, (1.2, 1.2, 1.2)), 3.8, 0.35, phase_nm, "SAW"), 0.24, 0.94, 0.48, 1.0, "SMOOTHSTEP")
    col = mix_n(nt, "RGBA", map_range(nt, facing_rim(nt, 0.36, 1.6), 0.18, 0.86, 0.0, 1.0, "SMOOTHSTEP"), col_a, col_b)
    wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", pulse, val_node(nt, str_nm, default_str)), out)
    return mat


def _build_earth_atmosphere_fresnel(earth_root: Any) -> bpy.types.Material:
    """Razor-thin glowing `1.018x` sapphire-azure orbital Fresnel limb (`power=5.8`, `Strength=3.6`, zero white bar)."""
    mat, nt, out = new_mat("Mat_Rkt_EarthAtmosphereFresnel")
    rim_sharp, rim_soft = facing_rim(nt, 0.24, 5.8), facing_rim(nt, 0.34, 3.6)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, earth_root), sep.inputs["Vector"])
    sun_hemi = map_range(nt, sep.outputs["Z"], -0.15, 0.95, 0.30, 1.0, "SMOOTHSTEP")
    limb = math_n(nt, "MULTIPLY", math_n(nt, "ADD", math_n(nt, "MULTIPLY", rim_sharp, v1=0.90), math_n(nt, "MULTIPLY", rim_soft, v1=0.10), clamp=True), sun_hemi, clamp=True)
    wire_additive_emission(nt, mix_n(nt, "RGBA", map_range(nt, rim_sharp, 0.22, 0.88, 0.0, 1.0, "SMOOTHSTEP"), ATMO_AZURE, ATMO_BRIGHT), math_n(nt, "MULTIPLY", limb, val_node(nt, "Atmo_Limb_Strength", 3.6)), out)
    return mat


def _build_rcs_coldgas_puff(_root: Any) -> bpy.types.Material:
    """Feathered wispy translucent RCS cold-gas plume (local `-Z` axial fade + `pow(Facing, 2.5)` radial falloff)."""
    mat, nt, out = new_mat("Mat_Rkt_RCSColdGasPuff")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    ax = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], -1.42, -0.35, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], -0.18, -0.32, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (3.2, 3.2, 2.2)), 2.8, 0.20, 9.0, detail=5.5, rough=0.62, dist=1.15)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", facing_core(nt, 0.42, 2.5), ax, clamp=True), map_range(nt, wisp, 0.24, 0.84, 0.20, 1.0, "SMOOTHSTEP"), clamp=True)
    wire_additive_emission(nt, mix_n(nt, "RGBA", sig, LOX_BLUE, LOX_ICE), math_n(nt, "MULTIPLY", sig, val_node(nt, "RCS_Puff_Strength", 3.5)), out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all 15 AgX-calibrated, 100% local-space & shadow-bypassed VFX shaders for S2-28."""
    rkt_r, plume_r = pick_root(local_roots, "rocket", "hero", "vfx"), pick_root(local_roots, "plume", "vfx", "rocket", "hero")
    jet_r, earth_r = pick_root(local_roots, "jet", "vfx", "rocket"), pick_root(local_roots, "earth", "env")
    return {
        "lox_liquid": _build_propellant_fluid("Mat_Rkt_LOXLiquid", rkt_r, LOX_BLUE, LOX_ICE, ior=1.22, trans=0.84, phase_nm="LOX_Flow_Phase", glow_nm="LOX_Glow_Strength", glow_def=0.28),
        "rp1_fuel_liquid": _build_propellant_fluid("Mat_Rkt_RP1FuelLiquid", rkt_r, RP1_AMBER, RP1_HONEY, ior=1.44, trans=0.80, phase_nm="Fuel_Flow_Phase", glow_nm="Fuel_Glow_Strength", glow_def=0.26),
        "cryo_frost_vapor": _build_cryo_frost_vapor(rkt_r), "cryo_frost_crystals": _build_cryo_frost_crystals(rkt_r),
        "jet_flameout_sparks": _build_jet_flameout_sparks(jet_r), "chamber_plasma_3300c": _build_chamber_plasma_3300c(rkt_r),
        "injector_spray_mist": _build_injector_spray_mist(rkt_r),
        "throat_choke_arrows": _build_vector_arrow("Mat_Rkt_ThroatChokeArrows", rkt_r, (1.00, 0.36, 0.01, 1.0), AMBER_GOLD, "Throat_Phase", "Throat_Arrow_Strength", 5.8),
        "chamber_pressure_arrows": _build_vector_arrow("Mat_Rkt_ChamberPressureArrows", rkt_r, AMBER_DEEP, (1.00, 0.54, 0.02, 1.0), "Pressure_Phase", "Pressure_Arrow_Strength", 5.2),
        "vacuum_plume_outer": _build_vacuum_plume_outer(plume_r), "vacuum_plume_core": _build_vacuum_plume_core(plume_r),
        "newton_action_arrow": _build_vector_arrow("Mat_Rkt_NewtonActionArrow", plume_r, AMBER_DEEP, AMBER_GOLD, "Action_Phase", "Action_Arrow_Strength", 6.2),
        "newton_reaction_arrow": _build_vector_arrow("Mat_Rkt_NewtonReactionArrow", rkt_r, REACT_CYAN, (0.28, 0.84, 1.00, 1.0), "Reaction_Phase", "Reaction_Arrow_Strength", 6.0),
        "earth_atmosphere_fresnel": _build_earth_atmosphere_fresnel(earth_r), "rcs_coldgas_puff": _build_rcs_coldgas_puff(rkt_r),
    }
