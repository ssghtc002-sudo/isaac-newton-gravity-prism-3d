"""era_mat_vfx.py — Blender 5.3 Node Helpers & AgX Shadow-Bypassed VFX Shaders for S2-24 V2.2 (<= 350 lines).

100% local-space (`TexCoord(object=local_root).Object`), Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT,
`[6]/[7]->[2]` RGBA), 2-stage domain-warped organic 3D `Noise` (ZERO Voronoi, ZERO Principled Volume),
high-contrast AgX molten amber-gold `(1.0, 0.42, 0.01) -> (1.0, 0.72, 0.04)` vs deep volcanic-black soot
(`soot_cut = 0.42, albedo < 0.015`), bold molten copper slugs, and 100% LightPath shadow bypass on all VFX.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

AMBER_DEEP: RGBA = (1.0, 0.42, 0.010, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.72, 0.040, 1.0)
AMBER_WHITE: RGBA = (1.0, 0.88, 0.260, 1.0)
SOOT_BLACK: RGBA = (0.008, 0.007, 0.007, 1.0)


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
            if nm in bsdf.inputs:
                inp = bsdf.inputs[nm]
                if hasattr(inp, "default_value"):
                    dv = inp.default_value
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


def val_node(nt: Any, name: str, default: float) -> Any:
    vn = nt.nodes.new("ShaderNodeValue")
    vn.name, vn.label, vn.outputs[0].default_value = name, name, float(default)
    return vn.outputs[0]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float, normal_in: Any = None) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None: nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    """Route Shadow Rays to Transparent BSDF so VFX shells never cast dark opaque shadows."""
    lp, tr_sh, mix_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = tint
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"]); nt.links.new(shader_sock, mix_sh.inputs[1]); nt.links.new(tr_sh.outputs["BSDF"], mix_sh.inputs[2]); nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


def domain_warped_noise(nt: Any, o_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.45) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi)."""
    n1 = noise(nt, o_vec, s1, detail=4.5, rough=0.58, dist=0.70).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _facing_core_mask(nt: Any, blend: float = 0.44, power: float = 1.55) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=float(power), clamp=True)


def _axial_fade(nt: Any, x_in: float = 0.08, x_out: float = 0.34, reverse_x: bool = False) -> Any:
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    gx = math_n(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["X"], clamp=True) if reverse_x else sep.outputs["X"]
    return math_n(nt, "MULTIPLY", map_range(nt, gx, 0.0, x_in, 0.0, 1.0, "SMOOTHSTEP"), math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, gx, x_out, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)


def _mix_transparent(nt: Any, fac_sock: Any, shader_sock: Any, out: Any) -> None:
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac_sock, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(shader_sock, mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)


def _facing_rim(nt: Any, blend: float, power: float) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", lw.outputs["Facing"], v1=float(power), clamp=True)


def _wire_additive_emission(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(col_sock, em.inputs["Color"]); nt.links.new(str_sock, em.inputs["Strength"])
    tr, add_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)


def _wire_soot_fire_shell(nt: Any, out: Any, turb: Any, core_f: Any, soot_cut: float, em_lo: float, em_hi: float, intensity_sock: Any | None = None, edge_max: float = 0.96, axial_mask: Any | None = None) -> None:
    """High-contrast volcanic-black soot (`albedo < 0.015`) + AgX molten amber-gold fire shell w/ shadow bypass."""
    fire_mask = map_range(nt, turb, soot_cut, soot_cut + 0.18, 0.0, 1.0, "SMOOTHSTEP")
    hot_mask = map_range(nt, turb, soot_cut + 0.10, min(0.92, soot_cut + 0.34), 0.0, 1.0, "SMOOTHSTEP")
    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(soot, ((("Base Color",), SOOT_BLACK), (("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02)))
    em_col = mix_n(nt, "RGBA", hot_mask, AMBER_DEEP, AMBER_GOLD)
    em_peak = mix_n(nt, "RGBA", math_n(nt, "MULTIPLY", hot_mask, core_f, clamp=True), AMBER_GOLD, AMBER_WHITE, a_sock=em_col)
    em_str = map_range(nt, fire_mask, 0.0, 1.0, em_lo, em_hi)
    if intensity_sock is not None:
        em_str = math_n(nt, "MULTIPLY", em_str, intensity_sock)
    if axial_mask is not None:
        em_str = math_n(nt, "MULTIPLY", em_str, axial_mask)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em_peak, em.inputs["Color"]); nt.links.new(em_str, em.inputs["Strength"])
    mix_sf = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fire_mask, mix_sf.inputs["Fac"]); nt.links.new(soot.outputs["BSDF"], mix_sf.inputs[1]); nt.links.new(em.outputs["Emission"], mix_sf.inputs[2])
    edge_op = map_range(nt, math_n(nt, "MULTIPLY", core_f, map_range(nt, turb, 0.24, 0.64, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), 0.05, 0.40, 0.0, edge_max, "SMOOTHSTEP")
    if axial_mask is not None:
        edge_op = math_n(nt, "MULTIPLY", edge_op, axial_mask, clamp=True)
    _mix_transparent(nt, edge_op, mix_sf.outputs["Shader"], out)


def _build_copper_jet_glow(vfx_root: Any) -> bpy.types.Material:
    """Searing Mach-25 (8,500 m/s) molten copper bow-shock sheath with smooth axial taper."""
    mat, nt, out = new_mat("Mat_ERA_Copper_Jet_Glow")
    streak = domain_warped_noise(nt, obj_vec(nt, vfx_root, (2.2, 28.0, 28.0)), 14.0, 0.025, 38.0, detail=5.5, rough=0.60, dist=0.95)
    taper = _axial_fade(nt, 0.08, 0.88, reverse_x=False)
    glow = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", _facing_rim(nt, 0.30, 2.2), taper, clamp=True), map_range(nt, streak, 0.34, 0.84, 0.22, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, glow, 0.15, 0.88, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_WHITE)
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", glow, val_node(nt, "Jet_Glow_Strength", 8.4)), out)
    return mat


def _build_copper_molten_slug(vfx_root: Any) -> bpy.types.Material:
    """Bold sheared molten copper slug: incandescent copper-gold core `(1.0, 0.55, 0.06)` fading to heated dark-copper edges."""
    mat, nt, bsdf, _ = new_mat("Mat_ERA_Copper_MoltenSlug", principled=True)
    vec = obj_vec(nt, vfx_root, (18.0, 18.0, 18.0))
    turb = domain_warped_noise(nt, vec, 4.5, 0.08, 14.0, detail=6.0, rough=0.62, dist=1.15)
    core = _facing_core_mask(nt, 0.42, 1.25)
    hot = math_n(nt, "MULTIPLY", map_range(nt, core, 0.05, 0.85, 0.28, 1.0, "SMOOTHSTEP"), map_range(nt, turb, 0.24, 0.82, 0.42, 1.0, "SMOOTHSTEP"), clamp=True)
    base_col = mix_n(nt, "RGBA", hot, (0.24, 0.085, 0.032, 1.0), (0.98, 0.50, 0.14, 1.0))
    nt.links.new(base_col, bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, hot, 0.0, 1.0, 0.32, 0.10), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ((("Metallic",), 0.96), (("Specular IOR Level", "Specular"), 0.65), (("Coat Weight", "Clearcoat"), 0.08)))
    add_bump(nt, turb, bsdf, 0.28, 0.0008)
    em_col = mix_n(nt, "RGBA", map_range(nt, hot, 0.45, 0.95, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.44, 0.025, 1.0), (1.0, 0.68, 0.10, 1.0))
    nt.links.new(em_col, bsdf.inputs["Emission Color"])
    nt.links.new(map_range(nt, hot, 0.20, 0.92, 0.35, 10.5, "SMOOTHSTEP"), bsdf.inputs["Emission Strength"])
    return mat


def _build_copper_splash_glow(vfx_root: Any) -> bpy.types.Material:
    """Entry impact molten steel/copper splash: AgX amber-gold `(1,0.42,0.01)->(1,0.72,0.04)`, soot_cut=0.42."""
    mat, nt, out = new_mat("Mat_ERA_Copper_Splash_Glow")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (3.2, 5.4, 5.4)), 9.0, 0.085, 24.0, detail=8.0, rough=0.68, dist=1.65)
    _wire_soot_fire_shell(nt, out, turb, _facing_core_mask(nt, 0.44, 1.45), soot_cut=0.42, em_lo=3.0, em_hi=12.5, intensity_sock=val_node(nt, "Splash_Glow_Strength", 1.25), edge_max=0.94)
    return mat


def _build_ordinary_exit_jet(vfx_root: Any) -> bpy.types.Material:
    """Beat-1C wispy plasma-jet exit plume with strong axial fade (0.05->0.56 fading to 0 before u=1.0)."""
    mat, nt, out = new_mat("Mat_ERA_Ordinary_Exit_Jet")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (1.6, 11.5, 11.5)), 8.5, 0.08, 26.0, detail=7.5, rough=0.68, dist=1.55)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    gx = sep.outputs["X"]
    f_in = map_range(nt, gx, 0.0, 0.05, 0.0, 1.0, "SMOOTHSTEP")
    f_out = math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, gx, 0.14, 0.62, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    ax = math_n(nt, "MULTIPLY", f_in, math_n(nt, "POWER", f_out, v1=1.35, clamp=True), clamp=True)
    _wire_soot_fire_shell(nt, out, turb, _facing_core_mask(nt, 0.46, 1.60), soot_cut=0.42, em_lo=2.4, em_hi=11.0, intensity_sock=val_node(nt, "Exit_Jet_Strength", 1.25), edge_max=0.88, axial_mask=ax)
    return mat


def _build_era_blast_wave(vfx_root: Any) -> bpy.types.Material:
    """High-contrast AgX molten amber-gold `(1,0.42,0.01)->(1,0.72,0.04)` + deep volcanic soot (`soot_cut=0.42`, peak 18-26)."""
    mat, nt, out = new_mat("Mat_ERA_Blast_Wave")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (3.2, 3.2, 2.6)), 7.5, 0.12, 21.0, detail=8.0, rough=0.68, dist=1.55)
    _wire_soot_fire_shell(nt, out, turb, _facing_core_mask(nt, 0.46, 1.40), soot_cut=0.42, em_lo=1.2, em_hi=2.6, intensity_sock=val_node(nt, "Blast_Intensity", 9.5), edge_max=0.95)
    return mat


def _build_era_blast_flash(vfx_root: Any) -> bpy.types.Material:
    """AgX molten amber-gold ERA detonation & PG-7V warhead detonation wave core (peak 20-26, deep amber contrast)."""
    mat, nt, out = new_mat("Mat_ERA_Blast_Flash")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (3.4, 3.4, 2.8)), 7.8, 0.09, 22.0, detail=7.5, rough=0.66, dist=1.45)
    core = math_n(nt, "MULTIPLY", _facing_core_mask(nt, 0.46, 1.38), map_range(nt, turb, 0.34, 0.84, 0.18, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, core, 0.22, 0.84, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    col_hi = mix_n(nt, "RGBA", map_range(nt, core, 0.68, 0.97, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, AMBER_WHITE, a_sock=col)
    _wire_additive_emission(nt, col_hi, math_n(nt, "MULTIPLY", core, val_node(nt, "Flash_Strength", 22.0)), out)
    return mat


def _build_rpg_det_wave(vfx_root: Any) -> bpy.types.Material:
    """Blazing molten amber-gold explosive detonation wave inside solid-cutaway PG-7V warhead squeezing the copper cone."""
    mat, nt, out = new_mat("Mat_ERA_RPG_DetWave")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (5.5, 5.5, 5.5)), 9.0, 0.08, 24.0, detail=7.5, rough=0.66, dist=1.50)
    _wire_soot_fire_shell(nt, out, turb, _facing_core_mask(nt, 0.42, 1.20), soot_cut=0.38, em_lo=6.0, em_hi=22.0, intensity_sock=val_node(nt, "RPG_Det_Strength", 1.15), edge_max=0.96)
    return mat


def _build_deflection_sparks(vfx_root: Any) -> bpy.types.Material:
    """Crisp golden-white shear sparks & ballistic detonation spark streaks (100% shadow-bypassed)."""
    mat, nt, out = new_mat("Mat_ERA_Deflection_Sparks")
    n = noise(nt, obj_vec(nt, vfx_root, (6.0, 18.0, 18.0)), 42.0, detail=4.5, rough=0.58).outputs["Fac"]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, n, 0.25, 0.82, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, AMBER_WHITE), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, n, 0.18, 0.84, 0.72, 1.35), val_node(nt, "Spark_Strength", 44.0)), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _build_rpg_exhaust(vfx_root: Any) -> bpy.types.Material:
    """Blazing RPG-7 rocket motor exhaust plume (AgX amber-gold + white core, shadow bypass)."""
    mat, nt, out = new_mat("Mat_ERA_RPG_Exhaust")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (1.2, 4.8, 4.8)), 7.2, 0.06, 21.0, detail=7.0, rough=0.66, dist=1.55)
    core = math_n(nt, "MULTIPLY", _facing_core_mask(nt, 0.42, 1.75), _axial_fade(nt, 0.04, 0.32, reverse_x=True), clamp=True)
    sig = math_n(nt, "MULTIPLY", core, map_range(nt, turb, 0.28, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, sig, 0.14, 0.82, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_WHITE)
    _wire_additive_emission(nt, col, map_range(nt, sig, 0.0, 1.0, 0.0, 44.0), out)
    return mat


def _build_dust_kickup_plume(vfx_root: Any, name: str = "Mat_ERA_Dust_Kickup_Plume", tint: RGBA = (0.58, 0.48, 0.34, 1.0), val_name: str = "Dust_Opacity", default_op: float = 0.08, *, axial_wisp: bool = False) -> bpy.types.Material:
    """Ultra-feathered wind-sheared desert dust / low-opacity exhaust wisps (`<=0.08`, ZERO circular cotton balls)."""
    mat, nt, out = new_mat(name)
    wisp = domain_warped_noise(nt, obj_vec(nt, vfx_root, (1.2, 2.4, 0.9)), 7.4, 0.14, 20.0, detail=6.5, rough=0.68, dist=1.25)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    edge = math_n(nt, "POWER", dot_ni, v1=3.8, clamp=True)
    mask = math_n(nt, "MULTIPLY", edge, map_range(nt, wisp, 0.42, 0.86, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    if axial_wisp:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
        fz = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], 0.0, 0.18, 0.0, 1.0, "SMOOTHSTEP"), math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, sep.outputs["Z"], 0.45, 0.96, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
        mask = math_n(nt, "MULTIPLY", mask, fz, clamp=True)
    alpha = math_n(nt, "MULTIPLY", mask, val_node(nt, val_name, default_op), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), tint), (("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02), (("Sheen Weight",), 0.0)))
    _mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out)
    return mat


def _build_hull_scorch_splatter(vfx_root: Any) -> bpy.types.Material:
    """Broad charred soot fan + bright scattered metallic copper flecks across 100% UNBREACHED dark RHA hull."""
    mat, nt, bsdf, out = new_mat("Mat_ERA_Hull_Scorch_Splatter", principled=True)
    o_vec = obj_vec(nt, vfx_root, (1.0, 1.0, 1.0))
    fan_vec = obj_vec(nt, vfx_root, (1.0, 1.10, 0.68))
    turb = domain_warped_noise(nt, fan_vec, 10.5, 0.048, 34.0, detail=6.5, rough=0.68, dist=1.30)
    flecks = map_range(nt, noise(nt, o_vec, 92.0, detail=5.5, rough=0.72).outputs["Fac"], 0.54, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    rad_mask = math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, vmath(nt, "LENGTH", fan_vec), 0.070, 0.280, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soot_a = math_n(nt, "MULTIPLY", rad_mask, map_range(nt, turb, 0.20, 0.68, 0.22, 0.78, "SMOOTHSTEP"), clamp=True)
    fleck_a = math_n(nt, "MULTIPLY", rad_mask, flecks, clamp=True)
    tot_a = math_n(nt, "MAXIMUM", soot_a, fleck_a, clamp=True)
    nt.links.new(mix_n(nt, "RGBA", flecks, (0.010, 0.009, 0.009, 1.0), (0.98, 0.52, 0.20, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_n(nt, "FLOAT", flecks, 0.05, 0.96), bsdf.inputs["Metallic"])
    nt.links.new(mix_n(nt, "FLOAT", flecks, 0.94, 0.16), bsdf.inputs["Roughness"])
    bsdf.inputs["Emission Color"].default_value = AMBER_DEEP
    nt.links.new(math_n(nt, "MULTIPLY", fleck_a, val_node(nt, "Scorch_Heat", 0.55)), bsdf.inputs["Emission Strength"])
    _mix_transparent(nt, tot_a, bsdf.outputs["BSDF"], out)
    return mat


def _build_shock_ring_optical(vfx_root: Any) -> bpy.types.Material:
    """Wispy feathered optical shockwave ring expanding from ERA blast (ZERO plastic opaque dome)."""
    mat, nt, out = new_mat("Mat_ERA_Shock_Ring_Optical")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (3.0, 3.0, 3.0)), 8.0, 0.05, 22.0, detail=5.0, rough=0.60, dist=0.80)
    sig = math_n(nt, "MULTIPLY", _facing_rim(nt, 0.24, 2.6), map_range(nt, turb, 0.30, 0.80, 0.25, 1.0, "SMOOTHSTEP"), clamp=True)
    _wire_additive_emission(nt, mix_n(nt, "RGBA", sig, (1.0, 0.86, 0.62, 1.0), (1.0, 0.97, 0.88, 1.0)), math_n(nt, "MULTIPLY", sig, val_node(nt, "Shock_Ring_Strength", 4.5)), out)
    return mat


def _build_velocity_arrow_mat() -> bpy.types.Material:
    """Bright `@zackdfilms` emissive cyan directional flyer-plate velocity arrow (shadow-bypassed)."""
    mat, nt, out = new_mat("Mat_ERA_Velocity_Arrow")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.14, 0.90, 1.0, 1.0)
    nt.links.new(val_node(nt, "Arrow_Glow_Strength", 5.8), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 14 AgX-calibrated, 100% local-space & shadow-bypassed VFX materials for S2-24 V2.2."""
    vfx_root = pick_root(local_roots, "vfx", "era", "hero")
    scorch_root = pick_root(local_roots, "hull", "armor", "hero")
    return {
        "copper_jet_glow": _build_copper_jet_glow(vfx_root),
        "copper_molten_slug": _build_copper_molten_slug(vfx_root),
        "copper_splash_glow": _build_copper_splash_glow(vfx_root),
        "ordinary_exit_jet": _build_ordinary_exit_jet(vfx_root),
        "era_blast_wave": _build_era_blast_wave(vfx_root),
        "era_blast_flash": _build_era_blast_flash(vfx_root),
        "rpg_det_wave": _build_rpg_det_wave(vfx_root),
        "deflection_sparks": _build_deflection_sparks(vfx_root),
        "rpg_rocket_exhaust": _build_rpg_exhaust(vfx_root),
        "dust_kickup_plume": _build_dust_kickup_plume(vfx_root),
        "blast_smoke_pale": _build_dust_kickup_plume(vfx_root, "Mat_ERA_Blast_Smoke", (0.34, 0.32, 0.30, 1.0), "Smoke_Opacity", 0.065, axial_wisp=True),
        "hull_scorch_splatter": _build_hull_scorch_splatter(scorch_root),
        "shock_ring_optical": _build_shock_ring_optical(vfx_root),
        "velocity_arrow": _build_velocity_arrow_mat(),
    }
