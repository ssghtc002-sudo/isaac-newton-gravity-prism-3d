"""rpg_mat_vfx.py — Blender 5.3 Node Helpers & AgX Shadow-Bypassed VFX Shaders for Episode #04 (<= 345 lines).

100% local-space (`TexCoord(object=local_root).Object`), Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT,
`[6]/[7]->[2]` RGBA), 2-stage domain-warped organic 3D `Noise` (ZERO Voronoi, ZERO VolumePrincipled haze blobs),
AgX molten amber-gold `(1.0, 0.38, 0.01) -> (1.0, 0.72, 0.04)`, and 100% LightPath shadow bypass on every VFX.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

AMBER_DEEP: RGBA = (1.0, 0.22, 0.004, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.58, 0.020, 1.0)
AMBER_WHITE: RGBA = (1.0, 0.92, 0.450, 1.0)
SOOT_BLACK: RGBA = (0.006, 0.005, 0.005, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    """Return the first matching non-None local root object for object-space shaders."""
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    """Create or reset a Cycles node material with an OutputMaterial (and optional Principled BSDF)."""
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
    """Safely assign Principled BSDF input defaults across Blender 4/5 socket names."""
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs:
                inp = bsdf.inputs[nm]
                if hasattr(inp, "default_value"):
                    dv = inp.default_value
                    inp.default_value = float(value[0]) if (isinstance(value, tuple) and not hasattr(dv, "__len__")) else value
                break


def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    """Local-space `TexCoord(object=local_root).Object` vector with optional anisotropic Mapping scale."""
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


def math_n(
    nt: Any, op: str, s0: Any = None, s1: Any = None,
    v0: float | None = None, v1: float | None = None, clamp: bool = False,
) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None:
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
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)):
        mx.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None:
            nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float, normal_in: Any = None) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None:
        nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    """Route Shadow Rays to Transparent BSDF so VFX shells never cast dark opaque shadows."""
    lp, tr_sh, mix_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = tint
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(shader_sock, mix_sh.inputs[1])
    nt.links.new(tr_sh.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


def domain_warped_noise(
    nt: Any, o_vec: Any, s1: float, amp: float, s2: float,
    detail: float = 8.0, rough: float = 0.65, dist: float = 1.45,
) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi)."""
    n1 = noise(nt, o_vec, s1, detail=4.5, rough=0.58, dist=0.70).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _facing_core_mask(nt: Any, blend: float = 0.44, power: float = 1.65) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=float(power), clamp=True)


def _gen_gx(nt: Any, reverse_x: bool = True) -> Any:
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    return math_n(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["X"], clamp=True) if reverse_x else sep.outputs["X"]


def _axial_fade(nt: Any, x_in: float = 0.10, x_out: float = 0.28, reverse_x: bool = False) -> Any:
    gx = _gen_gx(nt, reverse_x=reverse_x)
    f_l = map_range(nt, gx, 0.0, x_in, 0.0, 1.0, "SMOOTHSTEP")
    f_r = math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, gx, x_out, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    return math_n(nt, "MULTIPLY", f_l, f_r, clamp=True)


def _wire_additive_emission(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col_sock, em.inputs["Color"])
    nt.links.new(str_sock, em.inputs["Strength"])
    tr, add_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)


def _wire_soot_fire_shell(
    nt: Any, out: Any, turb: Any, core_f: Any, soot_cut: float,
    em_lo: float, em_hi: float, edge_max: float = 0.98,
) -> None:
    """Volcanic-black soot -> fiery orange -> molten amber-gold -> white-gold core with shadow bypass."""
    fire_mask = map_range(nt, turb, soot_cut, soot_cut + 0.24, 0.0, 1.0, "SMOOTHSTEP")
    mid_mask = map_range(nt, turb, soot_cut + 0.09, min(0.92, soot_cut + 0.34), 0.0, 1.0, "SMOOTHSTEP")
    hot_mask = map_range(nt, turb, soot_cut + 0.20, min(0.96, soot_cut + 0.45), 0.0, 1.0, "SMOOTHSTEP")

    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(soot, ((("Base Color",), SOOT_BLACK), (("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02)))
    em_col = mix_n(nt, "RGBA", mid_mask, AMBER_DEEP, AMBER_GOLD)
    em_peak = mix_n(nt, "RGBA", math_n(nt, "MULTIPLY", hot_mask, core_f, clamp=True), AMBER_GOLD, AMBER_WHITE, a_sock=em_col)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em_peak, em.inputs["Color"])
    nt.links.new(map_range(nt, fire_mask, 0.0, 1.0, em_lo, em_hi), em.inputs["Strength"])

    mix_sf = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fire_mask, mix_sf.inputs["Fac"])
    nt.links.new(soot.outputs["BSDF"], mix_sf.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sf.inputs[2])

    edge_op = map_range(nt, math_n(nt, "MULTIPLY", core_f, map_range(nt, turb, 0.16, 0.60, 0.55, 1.0, "SMOOTHSTEP"), clamp=True), 0.05, 0.42, 0.0, edge_max, "SMOOTHSTEP")
    tr, mix_tr = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(edge_op, mix_tr.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix_tr.inputs[1])
    nt.links.new(mix_sf.outputs["Shader"], mix_tr.inputs[2])
    shadow_bypass(nt, mix_tr.outputs["Shader"], out)


def _build_booster_flame(vfx_root: Any) -> bpy.types.Material:
    """Dynamic fiery orange/amber-gold + volcanic-black soot booster muzzle tongues & backblast."""
    mat, nt, out = new_mat("Mat_RPG_Booster_Flame")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (2.2, 3.2, 3.2)), 6.5, 0.065, 19.0, detail=7.5, rough=0.66, dist=1.55)
    core = math_n(nt, "MULTIPLY", _facing_core_mask(nt, 0.46, 1.35), _axial_fade(nt, 0.04, 0.36, reverse_x=True), clamp=True)
    _wire_soot_fire_shell(nt, out, turb, core, soot_cut=0.40, em_lo=0.0, em_hi=18.0, edge_max=0.95)
    return mat


def _build_sustainer_core(vfx_root: Any) -> bpy.types.Material:
    """Crisp Mach diamonds (`Scale=3.8 * exp(-3.5*gx)`) -> rich amber-gold exhaust (peak 24.0, x_out=0.18)."""
    mat, nt, out = new_mat("Mat_RPG_Sustainer_Core")
    o_vec = obj_vec(nt, vfx_root, (1.1, 5.2, 5.2))
    gx = _gen_gx(nt, reverse_x=True)
    decay = math_n(nt, "EXPONENT", math_n(nt, "MULTIPLY", gx, v1=-3.5))
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction = "BANDS", "X"
    wave.inputs["Scale"].default_value, wave.inputs["Distortion"].default_value = 3.8, 0.45
    nt.links.new(o_vec, wave.inputs["Vector"])
    mach = math_n(nt, "MULTIPLY", map_range(nt, wave.outputs["Fac"], 0.18, 0.86, 0.20, 1.25, "SMOOTHSTEP"), decay, clamp=True)
    turb = domain_warped_noise(nt, o_vec, 7.0, 0.055, 20.0, detail=7.0, rough=0.66, dist=1.45)
    sig_raw = math_n(nt, "ADD", mach, math_n(nt, "MULTIPLY", map_range(nt, turb, 0.34, 0.78, 0.0, 0.72, "SMOOTHSTEP"), _axial_fade(nt, 0.04, 0.18, reverse_x=True)), clamp=True)
    sig = math_n(nt, "MULTIPLY", _facing_core_mask(nt, 0.48, 1.55), sig_raw, clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, mach, 0.14, 0.78, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, AMBER_WHITE)
    _wire_additive_emission(nt, col, map_range(nt, sig, 0.0, 1.0, 0.0, 24.0), out)
    return mat


def _build_sustainer_jet(vfx_root: Any) -> bpy.types.Material:
    """Turbulent AgX amber-orange outer sustainer flame envelope (peak 15.0, early tip feather x_out=0.18)."""
    mat, nt, out = new_mat("Mat_RPG_Sustainer_Jet")
    o_vec = obj_vec(nt, vfx_root, (1.0, 4.4, 4.4))
    turb = domain_warped_noise(nt, o_vec, 7.5, 0.060, 22.0, detail=7.5, rough=0.68, dist=1.60)
    core = math_n(nt, "MULTIPLY", _facing_core_mask(nt, 0.34, 2.15), _axial_fade(nt, 0.05, 0.18, reverse_x=True), clamp=True)
    jet = math_n(nt, "MULTIPLY", core, map_range(nt, turb, 0.34, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    em_col = mix_n(nt, "RGBA", map_range(nt, jet, 0.12, 0.80, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    _wire_additive_emission(nt, em_col, map_range(nt, jet, 0.0, 1.0, 0.0, 15.0), out)
    return mat


def _build_electric_jolt(vfx_root: Any) -> bpy.types.Material:
    """Pure electric cyan `(0.05, 0.85, 1.0)` -> razor white-hot core jagged lightning (ZERO milky mint wash)."""
    mat, nt, out = new_mat("Mat_RPG_Electric_Jolt")
    arc = domain_warped_noise(nt, obj_vec(nt, vfx_root, (10.0, 24.0, 24.0)), 18.0, 0.04, 48.0, detail=6.0, rough=0.70, dist=2.1)
    core = _facing_core_mask(nt, 0.45, 1.85)
    sig = math_n(nt, "MULTIPLY", core, map_range(nt, arc, 0.22, 0.78, 0.60, 1.0, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = "Electric_Jolt_Strength", 46.0
    col_hi = mix_n(nt, "RGBA", map_range(nt, sig, 0.45, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (0.05, 0.85, 1.0, 1.0), (0.90, 0.99, 1.0, 1.0))
    _wire_additive_emission(nt, col_hi, math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_rdx_detonation(vfx_root: Any) -> bpy.types.Material:
    """Volcanic-black soot + fiery orange/amber-gold detonation shockfront (`em_lo=0.0, em_hi=20.0`, ZERO beige!)."""
    mat, nt, out = new_mat("Mat_RPG_RDX_Detonation")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (1.8, 1.8, 1.8)), 6.0, 0.065, 18.0, detail=7.0, rough=0.65, dist=1.65)
    _wire_soot_fire_shell(nt, out, turb, _facing_core_mask(nt, 0.56, 0.85), soot_cut=0.41, em_lo=0.0, em_hi=20.0, edge_max=0.98)
    return mat


def _build_detonator_ignition(vfx_root: Any) -> bpy.types.Material:
    """Rich fiery orange -> molten amber-gold -> white-gold core ignition sphere (`em <= 18.0`, ZERO bleached cream!)."""
    mat, nt, out = new_mat("Mat_RPG_Detonator_Ignition")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (2.4, 2.4, 2.4)), 7.0, 0.05, 20.0, detail=6.5, rough=0.64, dist=1.50)
    hot = map_range(nt, math_n(nt, "MULTIPLY", _facing_core_mask(nt, 0.52, 1.05), map_range(nt, turb, 0.25, 0.78, 0.45, 1.0, "SMOOTHSTEP"), clamp=True), 0.06, 0.85, 0.0, 1.0, "SMOOTHSTEP")
    c_mid = mix_n(nt, "RGBA", map_range(nt, hot, 0.08, 0.55, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    col = mix_n(nt, "RGBA", map_range(nt, hot, 0.52, 0.92, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, AMBER_WHITE, a_sock=c_mid)
    _wire_additive_emission(nt, col, map_range(nt, hot, 0.0, 1.0, 0.0, 18.0), out)
    return mat


def _build_spear_edge_glow(vfx_root: Any) -> bpy.types.Material:
    """Ultra-tight subtle copper-amber kinetic bow-shock shimmer (ZERO blurry cream halo, shadow bypass)."""
    mat, nt, out = new_mat("Mat_RPG_Spear_Edge_Glow")
    streak = domain_warped_noise(nt, obj_vec(nt, vfx_root, (2.4, 28.0, 28.0)), 14.0, 0.02, 36.0, detail=5.0, rough=0.58, dist=0.90)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.22
    glow = math_n(nt, "MULTIPLY", math_n(nt, "POWER", lw.outputs["Facing"], v1=2.6, clamp=True), map_range(nt, streak, 0.38, 0.84, 0.15, 1.0, "SMOOTHSTEP"), clamp=True)
    _wire_additive_emission(nt, mix_n(nt, "RGBA", glow, AMBER_DEEP, AMBER_GOLD), map_range(nt, glow, 0.0, 1.0, 0.0, 4.5), out)
    return mat


def _build_spark_amber(vfx_root: Any) -> bpy.types.Material:
    """Crisp incandescent AgX amber-gold ballistic spark needles & spall (100% shadow-bypassed)."""
    mat, nt, out = new_mat("Mat_RPG_Spark_Amber")
    n = noise(nt, obj_vec(nt, vfx_root), 64.0, detail=4.0, rough=0.55).outputs["Fac"]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", n, AMBER_GOLD, AMBER_WHITE), em.inputs["Color"])
    nt.links.new(map_range(nt, n, 0.20, 0.80, 24.0, 42.0), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _build_dust_wisp(vfx_root: Any, name: str = "Mat_RPG_Dust_Wisp", rgba: RGBA = (0.52, 0.48, 0.43, 1.0), max_alpha: float = 0.28) -> bpy.types.Material:
    """Feathered proving-ground smoke/gunsmoke wisp (`abs(dot(N,I))^2.2`, ZERO VolumePrincipled)."""
    mat, nt, out = new_mat(name)
    wisp = domain_warped_noise(nt, obj_vec(nt, vfx_root, (1.4, 2.4, 2.4)), 7.5, 0.09, 18.0, detail=6.0, rough=0.64, dist=0.95)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    fade = math_n(nt, "MULTIPLY", _axial_fade(nt, 0.10, 0.36, reverse_x=True), math_n(nt, "POWER", dot_ni, v1=2.2, clamp=True), clamp=True)
    alpha = math_n(nt, "MULTIPLY", fade, map_range(nt, wisp, 0.28, 0.78, 0.0, max_alpha, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), rgba), (("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02), (("Sheen Weight",), 0.0)))
    tr, mix1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mix1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix1.inputs[2])
    shadow_bypass(nt, mix1.outputs["Shader"], out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 10 AgX-calibrated, 100% shadow-bypassed VFX materials for Episode #04."""
    vfx_root = pick_root(local_roots, "vfx", "warhead", "hero")
    return {
        "booster_flame": _build_booster_flame(vfx_root),
        "sustainer_core": _build_sustainer_core(vfx_root),
        "sustainer_jet": _build_sustainer_jet(vfx_root),
        "electric_jolt": _build_electric_jolt(vfx_root),
        "rdx_detonation": _build_rdx_detonation(vfx_root),
        "detonator_ignition": _build_detonator_ignition(vfx_root),
        "spear_edge_glow": _build_spear_edge_glow(vfx_root),
        "spark_amber": _build_spark_amber(vfx_root),
        "dust_wisp": _build_dust_wisp(vfx_root),
        "gunsmoke_collar": _build_dust_wisp(vfx_root, "Mat_RPG_Gunsmoke_Collar", (0.11, 0.10, 0.095, 1.0), 0.56),
    }
