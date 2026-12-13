"""glockswitch_materials.py — V19 AgX Photoreal PBR, VDI-30 Polymer, Crystal Rear Cutaway & Blast VFX
for Episode #10 `glock-switch-auto` (Blender 5.3.0 Cycles, STRICT <= 340 lines).

Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA); 100% local-space;
organic 2-stage domain-warped Noise on fire/smoke (ZERO Voronoi on VFX).
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


# ── Blender 5.3 Safe Shader-Node Helpers ─────────────────────────────────────

def _pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots: return None
    for k in keys:
        if local_roots.get(k) is not None: return local_roots[k]
    return next((v for v in local_roots.values() if v is not None), None)


def _new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled: return mat, nt, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = value; break


def _obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None: tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None: return vec
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"]); return mp.outputs["Vector"]


def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.55, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"]); return ns


def _math(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None: nt.links.new(s, m.inputs[idx])
        elif v is not None: m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]


def _vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None: nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None: vm.inputs[1].default_value = vec1
    if scale is not None: vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op == "LENGTH" else "Vector"]


def _map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"]); return mr.outputs["Result"]


def _mix(nt: Any, dtype: str, fac_sock: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac_sock, (int, float)): mx.inputs[0].default_value = float(fac_sock)
    else: nt.links.new(fac_sock, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None: nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]


def _add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _add_pointiness_wear(nt: Any, bsdf: Any, lo: float, hi: float, n_scale: float, n_lo: float, n_hi: float, col: RGBA, rough: float, root: Any = None) -> None:
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip_n = _noise(nt, _obj_vec(nt, root), n_scale, detail=7.0, rough=0.62).outputs["Fac"]
    wear = _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], lo, hi, 0.0, 1.0, "SMOOTHSTEP"), _map_range(nt, chip_n, 0.24, 0.80, n_lo, n_hi), clamp=True)
    for sock, dtype, worn_val in ((bsdf.inputs["Base Color"], "RGBA", col), (bsdf.inputs["Roughness"], "FLOAT", rough)):
        src = sock.links[0].from_socket if sock.is_linked else None
        if src is not None: nt.links.remove(sock.links[0])
        base_v = tuple(sock.default_value) if dtype == "RGBA" else float(sock.default_value)
        nt.links.new(_mix(nt, dtype, wear, base_v, worn_val, a_sock=src), sock)


def _add_fresnel_pulse(nt: Any, bsdf: Any, lw_facing: Any, f_pow: float, f_lo: float, t_lo: float, t_hi: float, col_rim: RGBA, col_bevel: RGBA | None = None, base_emit: float = 0.0, use_bevel: bool = True) -> None:
    """Attach controlled Fresnel/bevel rim highlight driven by `Pulse_Emit` (ZERO flat-face bleed when `t_lo=0`)."""
    if "Emission Color" not in bsdf.inputs or "Emission Strength" not in bsdf.inputs: return
    rim = _math(nt, "POWER", lw_facing, v1=f_pow, clamp=True)
    bevel = _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Pointiness"], 0.548, 0.630, 0.0, 1.0, "SMOOTHSTEP") if use_bevel else None
    mask = _math(nt, "MAXIMUM", bevel, rim, clamp=True) if bevel is not None else rim
    if col_bevel is not None and bevel is not None:
        nt.links.new(_mix(nt, "RGBA", bevel, col_rim, col_bevel), bsdf.inputs["Emission Color"])
    else:
        bsdf.inputs["Emission Color"].default_value = col_rim
    pv = nt.nodes.new("ShaderNodeValue"); pv.name, pv.outputs[0].default_value = "Pulse_Emit", 0.0
    drv = _math(nt, "ADD", v0=base_emit, s1=pv.outputs[0]) if base_emit > 0.0 else pv.outputs[0]
    nt.links.new(_math(nt, "MULTIPLY", drv, _map_range(nt, mask, f_lo, 1.0, t_lo, t_hi)), bsdf.inputs["Emission Strength"])


def _domain_warped_noise(nt: Any, obj_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.6) -> Any:
    n1 = _noise(nt, obj_vec, s1, detail=4.0, rough=0.55, dist=0.75).outputs["Color"]
    warped = _vmath(nt, "ADD", obj_vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return _noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _generated_radial_dist(nt: Any, x_weight: float) -> Any:
    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    return _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(float(x_weight), 1.0, 1.0)))


# ── Glock Slide, Gen-4 VDI-30 Pebbled Polymer, Billet Switch & CNC Tool Steel ─

def _build_glock_slide_steel(hero: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat("Mat_GlockSwitch_Slide_Steel", principled=True)
    n_bead = _noise(nt, _obj_vec(nt, hero), 480.0, detail=7.5, rough=0.62).outputs["Fac"]
    n_cnc = _noise(nt, _obj_vec(nt, hero, (12.0, 320.0, 320.0)), 3.2, detail=6.0, rough=0.56).outputs["Fac"]
    grain = _mix(nt, "FLOAT", 0.36, 0.0, 0.0, a_sock=n_bead, b_sock=n_cnc)
    nt.links.new(_mix(nt, "RGBA", grain, (0.015, 0.017, 0.020, 1.0), (0.027, 0.030, 0.036, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, 0.22, 0.33), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.94), (("Anisotropic",), 0.48), (("Coat Weight", "Clearcoat"), 0.07), (("Coat Roughness", "Clearcoat Roughness"), 0.22)))
    _add_bump(nt, grain, bsdf, 0.075, 0.00018)
    _add_pointiness_wear(nt, bsdf, 0.530, 0.592, 220.0, 0.16, 0.52, (0.48, 0.52, 0.58, 1.0), 0.14, root=hero)
    return mat


def _build_glock_polymer_frame(hero: Any) -> bpy.types.Material:
    """Continuous seamless matte charcoal VDI-30 pebbled polymer (ZERO glossy bevel/tan bands)."""
    mat, nt, bsdf, _ = _new_mat("Mat_GlockSwitch_Polymer_Frame", principled=True)
    vec = _obj_vec(nt, hero)
    n_vdi, n_macro = _noise(nt, vec, 550.0, detail=8.0, rough=0.68).outputs["Fac"], _noise(nt, vec, 130.0, detail=4.0, rough=0.55).outputs["Fac"]
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 1150.0
    if "Smoothness" in vor.inputs: vor.inputs["Smoothness"].default_value = 0.25
    nt.links.new(vec, vor.inputs["Vector"])
    stipple = _mix(nt, "FLOAT", 0.54, 0.0, 0.0, a_sock=n_vdi, b_sock=vor.outputs["Distance"])
    pebble = _mix(nt, "FLOAT", 0.18, 0.0, 0.0, a_sock=stipple, b_sock=n_macro)
    nt.links.new(_mix(nt, "RGBA", pebble, (0.008, 0.009, 0.010, 1.0), (0.014, 0.015, 0.017, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, pebble, 0.18, 0.82, 0.76, 0.62), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.16), (("Coat Weight", "Clearcoat"), 0.0)))
    _add_bump(nt, stipple, bsdf, 0.44, 0.00052)
    return mat


def _build_switch_crimson_anodized(hero: Any) -> bpy.types.Material:
    """Deep oxblood/crimson-anodized CNC billet aluminum (`Base (0.14,0.004,0.005), Met 0.92, Rough 0.24, Coat 0`)."""
    mat, nt, bsdf, _ = _new_mat("Mat_GlockSwitch_Crimson_Anodized", principled=True)
    grain = _noise(nt, _obj_vec(nt, hero, (14.0, 340.0, 340.0)), 3.6, detail=7.5, rough=0.58).outputs["Fac"]
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.26
    base_col = _mix(nt, "RGBA", grain, (0.125, 0.0036, 0.0045, 1.0), (0.152, 0.0045, 0.0056, 1.0))
    nt.links.new(_mix(nt, "RGBA", lw.outputs["Facing"], (0.14, 0.004, 0.005, 1.0), (0.085, 0.0022, 0.0030, 1.0), a_sock=base_col), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, 0.22, 0.26), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.92), (("Anisotropic",), 0.40), (("Coat Weight", "Clearcoat"), 0.0)))
    _add_bump(nt, grain, bsdf, 0.052, 0.00010)
    _add_fresnel_pulse(nt, bsdf, lw.outputs["Facing"], 4.2, 0.22, 0.0, 1.0, (1.0, 0.35, 0.02, 1.0), use_bevel=False)
    return mat


def _build_brushed_tool_steel(hero: Any) -> bpy.types.Material:
    """True brushed CNC tool steel (`Base (0.36,0.38,0.42), Met 0.95, Rough 0.22, Aniso 0.50`, ZERO flat white wash)."""
    mat, nt, bsdf, _ = _new_mat("Mat_GlockSwitch_Connector_Chrome", principled=True)
    grain = _noise(nt, _obj_vec(nt, hero, (14.0, 340.0, 340.0)), 3.8, detail=8.0, rough=0.60).outputs["Fac"]
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.24
    nt.links.new(_mix(nt, "RGBA", grain, (0.32, 0.34, 0.38, 1.0), (0.40, 0.42, 0.46, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, 0.19, 0.25), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.95), (("Anisotropic",), 0.50), (("Coat Weight", "Clearcoat"), 0.0)))
    _add_bump(nt, grain, bsdf, 0.088, 0.00014)
    _add_fresnel_pulse(nt, bsdf, lw.outputs["Facing"], 3.8, 0.22, 0.0, 0.45, (1.0, 0.68, 0.16, 1.0), base_emit=0.0, use_bevel=False)
    return mat


def _build_trigger_polymer(hero: Any) -> bpy.types.Material:
    """Gen-4 matte polymer trigger shoe with subtle warm-gold Beat 1 squeeze Fresnel edge rim (`Pulse_Emit`)."""
    mat, nt, bsdf, _ = _new_mat("Mat_GlockSwitch_Trigger_Polymer", principled=True)
    n_vdi = _noise(nt, _obj_vec(nt, hero), 520.0, detail=7.0, rough=0.65).outputs["Fac"]
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.28
    nt.links.new(_mix(nt, "RGBA", n_vdi, (0.011, 0.012, 0.015, 1.0), (0.020, 0.022, 0.026, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, n_vdi, 0.20, 0.80, 0.52, 0.64), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.24)))
    _add_bump(nt, n_vdi, bsdf, 0.28, 0.00035)
    _add_fresnel_pulse(nt, bsdf, lw.outputs["Facing"], 3.4, 0.18, 0.0, 0.55, (1.0, 0.64, 0.14, 1.0), use_bevel=False)
    return mat


def _build_machined_metal(name: str, base_rgba: RGBA, metallic: float, r_lo: float, r_hi: float, aniso: float, coat: float, coat_r: float, brush: VEC3, bump_s: float, root: Any = None, emit_col: RGBA | None = None, rim_cap: float = 0.45) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    grain = _noise(nt, _obj_vec(nt, root, brush), 3.4, detail=7.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Metallic",), metallic), (("Anisotropic",), aniso), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    if emit_col is not None and "Emission Strength" in bsdf.inputs:
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.25
        _add_fresnel_pulse(nt, bsdf, lw.outputs["Facing"], 3.6, 0.20, 0.0, rim_cap, emit_col, use_bevel=False)
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, r_lo, r_hi), bsdf.inputs["Roughness"])
    _add_bump(nt, grain, bsdf, bump_s, 0.00011)
    return mat


def _build_brand_white(hero: Any) -> bpy.types.Material:
    """Crisp silver-white laser-etched slide engraving for `GOYAL S MO 9MM`."""
    mat, nt, bsdf, _ = _new_mat("Mat_GlockSwitch_Brand_White", principled=True)
    n = _noise(nt, _obj_vec(nt, hero), 720.0, detail=5.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.93, 0.95, 0.98, 1.0)), (("Metallic",), 0.42), (("Roughness",), 0.24), (("Emission Color", "Emission"), (0.92, 0.95, 1.0, 1.0)), (("Emission Strength",), 0.22)))
    _add_bump(nt, n, bsdf, 0.020, 0.00005)
    return mat


def _build_sapphire_cutaway_slide() -> bpy.types.Material:
    """Crystal-clear neutral/ultra-subtle optical glass ONLY for rear slide cutaway (ZERO blue bleed)."""
    mat, nt, out = _new_mat("Mat_GlockSwitch_Sapphire_Cutaway")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, ((("Base Color",), (0.76, 0.86, 0.98, 1.0)), (("Roughness",), 0.022), (("IOR",), 1.77), (("Specular IOR Level", "Specular"), 0.92), (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.015)))
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.24
    rim = _map_range(nt, _math(nt, "POWER", lw.outputs["Facing"], v1=2.60, clamp=True), 0.0, 1.0, 0.018, 0.34)
    fac = _math(nt, "MULTIPLY", rim, _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.08), clamp=True)
    tr_tint, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_tint.inputs["Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    for src, dst in ((fac, mix_sh.inputs["Fac"]), (tr_tint.outputs["BSDF"], mix_sh.inputs[1]), (bsdf.outputs["BSDF"], mix_sh.inputs[2])):
        nt.links.new(src, dst)
    lp, tr_sh, bypass = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"]), (mix_sh.outputs["Shader"], bypass.inputs[1]), (tr_sh.outputs["BSDF"], bypass.inputs[2]), (bypass.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat


def _build_glow_fx(name: str, rgba: RGBA, strength: float) -> bpy.types.Material:
    """Incandescent AgX molten amber-gold powder sparks / heat-shimmer embers with shadow bypass."""
    mat, nt, out = _new_mat(name)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = rgba, float(strength)
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (em.outputs["Emission"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat


def _build_starburst_petal(vol_root: Any) -> bpy.types.Material:
    """Feathered translucent incandescent molten amber-gold spiky muzzle starburst petals (ZERO solid peach)."""
    mat, nt, out = _new_mat("Mat_GlockSwitch_Starburst_Petal")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    turb = _domain_warped_noise(nt, _obj_vec(nt, vol_root), 52.0, 0.012, 110.0, detail=7.0, rough=0.65, dist=1.4)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    soft = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.65, clamp=True)
    tip_fade = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["X"], 0.18, 0.96, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", soft, tip_fade), _map_range(nt, turb, 0.25, 0.72, 0.35, 1.0, "SMOOTHSTEP"), clamp=True)
    core_t = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["X"], 0.0, 0.45, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(_mix(nt, "RGBA", core_t, (1.0, 0.44, 0.015, 1.0), (1.0, 0.86, 0.16, 1.0)), em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _mix(nt, "FLOAT", core_t, 16.0, 48.0), alpha), em.inputs["Strength"])
    lp, tr, mx1, mx2 = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((alpha, mx1.inputs["Fac"]), (tr.outputs["BSDF"], mx1.inputs[1]), (em.outputs["Emission"], mx1.inputs[2]), (lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]), (mx1.outputs["Shader"], mx2.inputs[1]), (tr.outputs["BSDF"], mx2.inputs[2]), (mx2.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat


def _build_blast_fire_vol(vol_root: Any) -> bpy.types.Material:
    """Low-density spiky molten amber-gold volumetric core (`Density 4..11`, ZERO opaque peach cotton ball)."""
    mat, nt, out = _new_mat("Mat_GlockSwitch_Blast_Fire_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, vol_root), 58.0, 0.014, 125.0, detail=8.5, rough=0.68, dist=1.8)
    turb_s = _map_range(nt, turb, 0.38, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.72)
    core = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.04, 0.42, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    wisps = _math(nt, "MULTIPLY", core, _map_range(nt, turb_s, 0.0, 1.0, 0.15, 1.0), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", wisps, _mix(nt, "FLOAT", turb_s, 4.5, 11.0)), vol.inputs["Density"])
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.38, 0.14, 0.008, 1.0), 0.55
    em_mod = _math(nt, "MULTIPLY", _math(nt, "POWER", core, v1=1.85, clamp=True), _map_range(nt, turb, 0.30, 0.76, 0.40, 1.35, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=36.0), vol.inputs["Emission Strength"])
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", core, v1=1.8, clamp=True), (1.0, 0.44, 0.015, 1.0), (1.0, 0.84, 0.14, 1.0)), vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_blast_smoke_vol(vol_root: Any) -> bpy.types.Material:
    """Ultra-wispy translucent cool-grey 9mm cordite gunsmoke (`Density 1.6..5.5`, ZERO opaque peach fog)."""
    mat, nt, out = _new_mat("Mat_GlockSwitch_Blast_Smoke_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, vol_root), 36.0, 0.018, 84.0, detail=8.5, rough=0.68, dist=1.85)
    turb_s = _map_range(nt, turb, 0.36, 0.76, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.65)
    radial = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.12, 0.46, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    billow = _map_range(nt, _math(nt, "SUBTRACT", radial, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.72), clamp=True), 0.0, 0.55, 0.0, 1.0, "SMOOTHSTEP")
    cool_t = _map_range(nt, dist, 0.06, 0.40, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(_mix(nt, "RGBA", cool_t, (0.36, 0.38, 0.42, 1.0), (0.22, 0.25, 0.30, 1.0)), vol.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", billow, _map_range(nt, turb_s, 0.0, 1.0, 0.30, 1.0)), _mix(nt, "FLOAT", cool_t, 5.5, 1.6)), vol.inputs["Density"])
    vol.inputs["Anisotropy"].default_value, vol.inputs["Emission Color"].default_value = 0.48, (1.0, 0.44, 0.015, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", billow, _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=cool_t, clamp=True), v1=2.4, clamp=True)), v1=0.14), vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_all_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 19 AgX-calibrated PBR, VDI-30 polymer, CNC tool steel, billet switch & spiky blast materials."""
    hero, vol_root = _pick_root(local_roots, "hero", "pistol", "slide"), _pick_root(local_roots, "muzzle", "vfx", "hero", "pistol")
    return {
        "glock_slide_steel": _build_glock_slide_steel(hero), "glock_polymer_frame": _build_glock_polymer_frame(hero),
        "trigger_polymer": _build_trigger_polymer(hero), "sapphire_cutaway_slide": _build_sapphire_cutaway_slide(),
        "switch_crimson_anodized": _build_switch_crimson_anodized(hero), "connector_chrome": _build_brushed_tool_steel(hero),
        "switch_dark_steel": _build_machined_metal("Mat_GlockSwitch_Dark_Steel", (0.04, 0.04, 0.045, 1.0), 0.95, 0.24, 0.30, 0.45, 0.0, 0.20, (18.0, 320.0, 320.0), 0.032, root=hero),
        "cavity_liner": _build_machined_metal("Mat_GlockSwitch_Cavity_Liner", (0.008, 0.009, 0.011, 1.0), 0.35, 0.84, 0.92, 0.10, 0.0, 0.40, (24.0, 24.0, 24.0), 0.04, root=hero),
        "internal_sear_gold": _build_machined_metal("Mat_GlockSwitch_Internal_Sear_Gold", (0.96, 0.68, 0.14, 1.0), 0.99, 0.10, 0.16, 0.50, 0.18, 0.06, (14.0, 280.0, 280.0), 0.022, root=hero, emit_col=(1.0, 0.64, 0.10, 1.0), rim_cap=0.55),
        "sear_arm_tin": _build_machined_metal("Mat_GlockSwitch_Sear_Arm_TiN", (0.98, 0.74, 0.18, 1.0), 1.0, 0.09, 0.14, 0.52, 0.18, 0.05, (14.0, 300.0, 300.0), 0.018, root=hero, emit_col=(1.0, 0.68, 0.12, 1.0), rim_cap=0.55),
        "disconnector_steel": _build_machined_metal("Mat_GlockSwitch_Disconnector_Steel", (0.36, 0.38, 0.42, 1.0), 0.95, 0.19, 0.25, 0.50, 0.0, 0.10, (14.0, 320.0, 320.0), 0.048, root=hero, emit_col=(1.0, 0.62, 0.12, 1.0), rim_cap=0.45),
        "brass_casing": _build_machined_metal("Mat_GlockSwitch_Brass_Casing", (0.96, 0.74, 0.22, 1.0), 0.99, 0.08, 0.12, 0.24, 0.58, 0.03, (440.0, 18.0, 18.0), 0.014, root=hero),
        "copper_bullet": _build_machined_metal("Mat_GlockSwitch_Copper_Bullet", (0.90, 0.44, 0.18, 1.0), 0.99, 0.12, 0.17, 0.28, 0.32, 0.05, (16.0, 240.0, 240.0), 0.016, root=hero),
        "brand_white": _build_brand_white(hero), "blast_fire_vol": _build_blast_fire_vol(vol_root), "blast_smoke_vol": _build_blast_smoke_vol(vol_root),
        "starburst_petal": _build_starburst_petal(vol_root),
        "spark_glow": _build_glow_fx("Mat_GlockSwitch_Spark_Glow", (1.0, 0.56, 0.03, 1.0), 58.0), "ember_glow": _build_glow_fx("Mat_GlockSwitch_Ember_Glow", (1.0, 0.42, 0.018, 1.0), 22.0),
    }
