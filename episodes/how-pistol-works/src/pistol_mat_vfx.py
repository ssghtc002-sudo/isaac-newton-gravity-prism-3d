"""pistol_mat_vfx.py — V19 AgX Molten Amber-Gold Ballistic VFX & Mach Shock Ring Shaders (100% Shadow-Bypassed, <= 345 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

# AgX - Punchy calibrated molten amber-gold fire stops (zero salmon-pink shift)
COL_SOOT: RGBA = (0.012, 0.008, 0.005, 1.0)
COL_FIRE_LO: RGBA = (1.0, 0.34, 0.004, 1.0)
COL_FIRE_MID: RGBA = (1.0, 0.52, 0.015, 1.0)
COL_FIRE_HI: RGBA = (1.0, 0.72, 0.040, 1.0)
COL_FIRE_CORE: RGBA = (1.0, 0.86, 0.140, 1.0)


def _pick_hero_root(local_roots: dict[str, Any] | None) -> Any:
    if not local_roots:
        return None
    if local_roots.get("hero") is not None:
        return local_roots["hero"]
    return next((v for v in local_roots.values() if v is not None), None)


def _new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return mat, nt, out


def _obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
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


def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 7.0, rough: float = 0.62, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = float(scale)
    ns.inputs["Detail"].default_value = float(detail)
    ns.inputs["Roughness"].default_value = float(rough)
    ns.inputs["Distortion"].default_value = float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns


def _math(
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


def _vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None:
        nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None:
        vm.inputs[1].default_value = vec1
    if scale is not None:
        vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op == "LENGTH" else "Vector"]


def _map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def _mix(nt: Any, dtype: str, fac_sock: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac_sock, (int, float)):
        mx.inputs[0].default_value = float(fac_sock)
    else:
        nt.links.new(fac_sock, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None:
            nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]


def _domain_warped_noise(
    nt: Any, obj_vec: Any, s1: float, amp: float, s2: float,
    detail: float = 8.0, rough: float = 0.66, dist: float = 1.50,
) -> Any:
    """2-stage domain-warped 3D organic Noise turbulence (ZERO Voronoi webs)."""
    n1 = _noise(nt, obj_vec, s1, detail=4.5, rough=0.58, dist=0.75).outputs["Color"]
    shift = _vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    warped = _vmath(nt, "ADD", obj_vec, s1=shift)
    return _noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _soft_fresnel(nt: Any, blend: float = 0.45, power: float = 1.45) -> Any:
    """Edge feathering (`1.0` facing camera -> `0.0` at grazing edges)."""
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    inv = _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True)
    return _math(nt, "POWER", inv, v1=float(power), clamp=True)


def _shadow_bypass(nt: Any, surf_sock: Any, out: Any) -> None:
    """Mandatory `LightPath.Is Shadow Ray -> Transparent BSDF` bypass."""
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(surf_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])


def _emissive_out(nt: Any, alpha_sock: Any, color_sock: Any, strength_sock: Any, out: Any) -> None:
    """Surface `MixShader(Transparent, Emission)` + shadow bypass."""
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(color_sock, em.inputs["Color"])
    nt.links.new(strength_sock, em.inputs["Strength"])
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_sock, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)


def _build_primer_spark(hero: Any) -> bpy.types.Material:
    """Sharp AgX molten amber-gold primer anvil spark burst (Emission 12-20, zero peach cone)."""
    mat, nt, out = _new_mat("Mat_Pistol_Primer_Spark")
    ov = _obj_vec(nt, hero, (140.0, 140.0, 140.0))
    turb = _domain_warped_noise(nt, ov, 3.2, 0.48, 7.2, detail=8.0, rough=0.70, dist=1.65)
    turb_s = _map_range(nt, turb, 0.28, 0.78, 0.0, 1.0, "SMOOTHSTEP")

    gen = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    dist = _vmath(nt, "LENGTH", _vmath(nt, "SUBTRACT", gen, vec1=(0.5, 0.5, 0.5)))
    rad = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.05, 0.47, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soft = _soft_fresnel(nt, blend=0.38, power=1.25)
    erode = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.58)
    mask = _map_range(nt, _math(nt, "SUBTRACT", rad, erode, clamp=True), 0.0, 0.36, 0.0, 1.0, "SMOOTHSTEP")
    alpha = _math(nt, "MULTIPLY", mask, soft, clamp=True)

    hot = _math(nt, "MULTIPLY", rad, _map_range(nt, turb_s, 0.0, 1.0, 0.35, 1.0), clamp=True)
    col_a = _mix(nt, "RGBA", _map_range(nt, hot, 0.14, 0.56, 0.0, 1.0, "SMOOTHSTEP"), COL_FIRE_LO, COL_FIRE_HI)
    col_b = _mix(nt, "RGBA", _map_range(nt, hot, 0.52, 0.90, 0.0, 1.0, "SMOOTHSTEP"), COL_FIRE_HI, COL_FIRE_CORE, a_sock=col_a)

    gain = nt.nodes.new("ShaderNodeValue")
    gain.name, gain.outputs[0].default_value = "SparkGain", 1.0
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", hot, 12.0, 20.0), gain.outputs[0])
    _emissive_out(nt, alpha, col_b, strength, out)
    return mat


def _build_chamber_blast(hero: Any) -> bpy.types.Material:
    """35,000 PSI chamber & rifled-bore propellant jet (rich molten amber + dark volcanic soot, ZERO peach)."""
    mat, nt, out = _new_mat("Mat_Pistol_Chamber_Blast")
    ov = _obj_vec(nt, hero, (28.0, 140.0, 140.0))
    turb = _domain_warped_noise(nt, ov, 2.0, 0.46, 4.8, detail=8.0, rough=0.68, dist=1.55)
    fine = _noise(nt, _obj_vec(nt, hero, (54.0, 240.0, 240.0)), 3.6, detail=6.0, rough=0.65, dist=0.95).outputs["Fac"]
    t_mix = _mix(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=turb, b_sock=fine)
    turb_s = _map_range(nt, t_mix, 0.24, 0.78, 0.0, 1.0, "SMOOTHSTEP")

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    ax_lo = _map_range(nt, sep.outputs["X"], 0.0, 0.08, 0.0, 1.0, "SMOOTHSTEP")
    ax_hi = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["X"], 0.90, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    ax = _math(nt, "MULTIPLY", ax_lo, ax_hi, clamp=True)
    heat = _map_range(nt, sep.outputs["X"], 0.04, 0.88, 0.52, 1.0, "SMOOTHSTEP")

    soft = _soft_fresnel(nt, blend=0.38, power=1.15)
    soot_cut = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.45)
    alpha_raw = _map_range(nt, _math(nt, "SUBTRACT", _math(nt, "MULTIPLY", ax, soft, clamp=True), soot_cut, clamp=True), 0.0, 0.42, 0.0, 0.94, "SMOOTHSTEP")
    op_nd = nt.nodes.new("ShaderNodeValue")
    op_nd.name, op_nd.outputs[0].default_value = "GasOpacity", 1.0
    alpha = _math(nt, "MULTIPLY", alpha_raw, op_nd.outputs[0], clamp=True)

    hot = _math(nt, "MULTIPLY", heat, turb_s, clamp=True)
    soot_mask = _map_range(nt, hot, 0.36, 0.62, 0.0, 1.0, "SMOOTHSTEP")
    col_soot = _mix(nt, "RGBA", soot_mask, COL_SOOT, COL_FIRE_LO)
    col_mid = _mix(nt, "RGBA", _map_range(nt, hot, 0.54, 0.80, 0.0, 1.0, "SMOOTHSTEP"), COL_FIRE_MID, COL_FIRE_HI, a_sock=col_soot)
    col_hot = _mix(nt, "RGBA", _map_range(nt, hot, 0.78, 0.96, 0.0, 1.0, "SMOOTHSTEP"), COL_FIRE_HI, COL_FIRE_CORE, a_sock=col_mid)

    gain = nt.nodes.new("ShaderNodeValue")
    gain.name, gain.outputs[0].default_value = "BlastGain", 1.0
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", soot_mask, 1.5, 12.5), gain.outputs[0])
    _emissive_out(nt, alpha, col_hot, strength, out)
    return mat


def _build_muzzle_flame(hero: Any) -> bpy.types.Material:
    """High-velocity AgX molten amber-gold muzzle fireball & star blast (f=615..654)."""
    mat, nt, out = _new_mat("Mat_Pistol_Muzzle_Flame")
    ov = _obj_vec(nt, hero)
    turb = _domain_warped_noise(nt, ov, 44.0, 0.015, 118.0, detail=9.0, rough=0.68, dist=1.60)
    fine = _noise(nt, ov, 240.0, detail=6.0, rough=0.64, dist=0.90).outputs["Fac"]
    t_mix = _mix(nt, "FLOAT", 0.32, 0.5, 0.5, a_sock=turb, b_sock=fine)
    turb_s = _map_range(nt, t_mix, 0.28, 0.76, 0.0, 1.0, "SMOOTHSTEP")

    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    r_yz = _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(0.35, 1.0, 1.0)))
    rad_env = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, r_yz, 0.14, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soft = _soft_fresnel(nt, blend=0.45, power=1.45)
    erode = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.60)
    mask = _map_range(nt, _math(nt, "SUBTRACT", rad_env, erode, clamp=True), 0.0, 0.41, 0.0, 1.0, "SMOOTHSTEP")
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", mask, soft, clamp=True), v1=0.95, clamp=True)

    hot = _math(nt, "MULTIPLY", rad_env, turb_s, clamp=True)
    col_mid = _mix(nt, "RGBA", _map_range(nt, hot, 0.12, 0.56, 0.0, 1.0, "SMOOTHSTEP"), COL_FIRE_LO, COL_FIRE_MID)
    col_hi = _mix(nt, "RGBA", _map_range(nt, hot, 0.48, 0.86, 0.0, 1.0, "SMOOTHSTEP"), COL_FIRE_MID, COL_FIRE_HI, a_sock=col_mid)
    col_core = _mix(nt, "RGBA", _map_range(nt, hot, 0.78, 0.96, 0.0, 1.0, "SMOOTHSTEP"), COL_FIRE_HI, COL_FIRE_CORE, a_sock=col_hi)

    gain = nt.nodes.new("ShaderNodeValue")
    gain.name, gain.outputs[0].default_value = "FlameGain", 1.0
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", hot, 18.0, 34.0), gain.outputs[0])
    _emissive_out(nt, alpha, col_core, strength, out)
    return mat


def _build_spark_amber(hero: Any) -> bpy.types.Material:
    """Incandescent AgX golden-amber flying gunpowder spark streaks (motion-blur ready)."""
    mat, nt, out = _new_mat("Mat_Pistol_Spark_Amber")
    n = _noise(nt, _obj_vec(nt, hero, (140.0, 140.0, 140.0)), 4.0, detail=4.0, rough=0.55).outputs["Fac"]
    col = _mix(nt, "RGBA", _map_range(nt, n, 0.25, 0.78, 0.0, 1.0, "SMOOTHSTEP"), COL_FIRE_LO, COL_FIRE_CORE)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"])
    em.inputs["Strength"].default_value = 95.0
    _shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _build_smoke_wisp(hero: Any, name: str = "Mat_Pistol_Smoke_Wisp", max_alpha: float = 0.56, bright: bool = False) -> bpy.types.Material:
    """Feathery surface-based silvery-grey hot gunsmoke curl (ZERO VolumePrincipled haze blobs, shadow-bypassed)."""
    mat, nt, out = _new_mat(name)
    ov = _obj_vec(nt, hero, (22.0, 22.0, 22.0))
    turb = _domain_warped_noise(nt, ov, 1.8, 0.44, 4.0, detail=8.0, rough=0.66, dist=1.70)
    turb_s = _map_range(nt, turb, 0.28, 0.76, 0.0, 1.0, "SMOOTHSTEP")

    gen = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    dist = _vmath(nt, "LENGTH", _vmath(nt, "SUBTRACT", gen, vec1=(0.5, 0.5, 0.5)))
    rad = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.08, 0.49, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soft = _soft_fresnel(nt, blend=0.48, power=1.45)

    wisp = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", rad, soft, clamp=True), turb_s, clamp=True)
    alpha = _map_range(nt, wisp, 0.03, 0.78, 0.0, max_alpha, "SMOOTHSTEP")

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    c0 = (0.50, 0.53, 0.58, 1.0) if bright else (0.34, 0.36, 0.40, 1.0)
    c1 = (0.82, 0.85, 0.90, 1.0) if bright else (0.64, 0.67, 0.72, 1.0)
    nt.links.new(_mix(nt, "RGBA", turb_s, c0, c1), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08
    if bright and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.72, 0.75, 0.80, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.22

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_bullet_wake(hero: Any) -> bpy.types.Material:
    """Supersonic bullet wake (f=1530..1555): cool grey compressed-air + fine propellant-smoke trail, sparse hot amber specks near the base (NO cream emissive streak)."""
    mat, nt, out = _new_mat("Mat_Pistol_Bullet_Wake")
    ov = _obj_vec(nt, hero, (6.0, 48.0, 48.0))
    turb = _domain_warped_noise(nt, ov, 1.8, 0.32, 4.2, detail=6.0, rough=0.58, dist=1.10)
    turb_s = _map_range(nt, turb, 0.22, 0.78, 0.25, 1.0, "SMOOTHSTEP")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    # Generated X=1.0 is bullet base (+X head), X=0.0 is trailing tail (-X)
    ax = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.0, 0.88, 0.0, 1.0, "SMOOTHSTEP"),
               _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["X"], 0.94, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    soft = _soft_fresnel(nt, blend=0.45, power=1.55)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ax, soft, clamp=True), _math(nt, "MULTIPLY", turb_s, v1=0.16), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix(nt, "RGBA", turb_s, (0.30, 0.32, 0.36, 1.0), (0.62, 0.64, 0.68, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.06
    speck = _map_range(nt, _noise(nt, _obj_vec(nt, hero, (60.0, 400.0, 400.0)), 1.0, detail=2.0, rough=0.5).outputs["Fac"], 0.74, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    near = _map_range(nt, sep.outputs["X"], 0.55, 0.95, 0.0, 1.0, "SMOOTHSTEP")
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.24, 0.002, 1.0)
        nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", speck, near, clamp=True), v1=7.0), bsdf.inputs["Emission Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_shock_ring(hero: Any) -> bpy.types.Material:
    """Delicate schlieren vapor shockwave ring: inverted (1-Facing)**2.6 Fresnel + domain-warped noise, alpha<=0.115."""
    mat, nt, out = _new_mat("Mat_Pistol_Shock_Ring")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero, (28.0, 28.0, 28.0)), 3.2, 0.38, 9.5, detail=7.0, rough=0.68, dist=1.45)
    turb_m = _map_range(nt, turb, 0.24, 0.78, 0.22, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.45
    core = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=2.6, clamp=True)
    oi, sep_c = nt.nodes.new("ShaderNodeObjectInfo"), nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(oi.outputs["Color"], sep_c.inputs["Color"])
    fade = sep_c.outputs["Red"]
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", core, turb_m, clamp=True), fade, clamp=True), v1=0.115, clamp=True)
    col = _mix(nt, "RGBA", core, (0.78, 0.86, 0.94, 1.0), (0.96, 0.93, 0.88, 1.0))
    _emissive_out(nt, alpha, col, _math(nt, "MULTIPLY", _mix(nt, "FLOAT", core, 0.32, 0.86), fade), out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 8 AgX-calibrated, 100% shadow-bypassed pistol VFX shaders."""
    hero = _pick_hero_root(local_roots)
    return {
        "primer_spark": _build_primer_spark(hero), "chamber_blast": _build_chamber_blast(hero),
        "muzzle_flame": _build_muzzle_flame(hero), "spark_amber": _build_spark_amber(hero),
        "smoke_wisp": _build_smoke_wisp(hero, "Mat_Pistol_Smoke_Wisp", max_alpha=0.52, bright=False),
        "casing_smoke": _build_smoke_wisp(hero, "Mat_Pistol_Casing_Smoke", max_alpha=0.68, bright=True),
        "bullet_wake": _build_bullet_wake(hero), "shock_ring": _build_shock_ring(hero),
    }
