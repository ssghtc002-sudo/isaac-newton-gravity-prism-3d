"""tank_mat_vfx.py — Episode #05 AgX Molten Amber-Gold Fire, Cyan Plasma Arcs, Golden N2 Gas & Feathered Mach Cone (<= 345 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def _new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def _obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None: tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None: return vec
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns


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
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def _mix(nt: Any, dtype: str, fac_sock: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac_sock, (int, float)): mx.inputs[0].default_value = float(fac_sock)
    else: nt.links.new(fac_sock, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None: nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]


def _domain_warped_noise(nt: Any, obj_vec: Any, s1: float, amp: float, s2: float, detail: float = 7.0, rough: float = 0.62, dist: float = 1.25) -> Any:
    n1 = _noise(nt, obj_vec, s1, detail=4.0, rough=0.56, dist=0.65).outputs["Color"]
    shift = _vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return _noise(nt, _vmath(nt, "ADD", obj_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _shadow_bypass(nt: Any, surf_sock: Any, out: Any) -> None:
    lp, tr, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(surf_sock, mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def _soft_fresnel(nt: Any, blend: float = 0.44, power: float = 1.40, invert: bool = True) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    fac = _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True) if invert else lw.outputs["Facing"]
    return _math(nt, "POWER", fac, v1=float(power), clamp=True)


def _emissive_out(nt: Any, alpha_sock: Any, color_sock: Any, strength_sock: Any, out: Any) -> None:
    tr, em, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(color_sock, em.inputs["Color"])
    nt.links.new(strength_sock, em.inputs["Strength"])
    nt.links.new(alpha_sock, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)


def _fire_soot_out(nt: Any, alpha_sock: Any, heat_sock: Any, flame_col: Any, flame_str: Any, out: Any) -> None:
    """Smooth continuous incandescent fire: translucent dark charcoal fringe -> deep molten orange -> AgX amber-gold."""
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    soot = nt.nodes.new("ShaderNodeBsdfDiffuse")
    soot.inputs["Color"].default_value, soot.inputs["Roughness"].default_value = (0.015, 0.012, 0.010, 1.0), 1.0
    mx_fringe = nt.nodes.new("ShaderNodeMixShader")
    mx_fringe.inputs["Fac"].default_value = 0.52
    nt.links.new(tr.outputs["BSDF"], mx_fringe.inputs[1]); nt.links.new(soot.outputs["BSDF"], mx_fringe.inputs[2])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(flame_col, em.inputs["Color"]); nt.links.new(flame_str, em.inputs["Strength"])
    mx_fire = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(heat_sock, mx_fire.inputs["Fac"]); nt.links.new(mx_fringe.outputs["Shader"], mx_fire.inputs[1]); nt.links.new(em.outputs["Emission"], mx_fire.inputs[2])
    mx_a = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_sock, mx_a.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(mx_fire.outputs["Shader"], mx_a.inputs[2])
    _shadow_bypass(nt, mx_a.outputs["Shader"], out)


def _value_node(nt: Any, name: str, default: float = 1.0) -> Any:
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.label, val.outputs[0].default_value = name, name, float(default)
    return val.outputs[0]


def _build_electric_arc(hero: Any) -> bpy.types.Material:
    """Razor-thin jagged primer plasma core: crisp white-cyan center + saturated electric cyan (0.02, 0.62, 1.0) rim."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_ElectricArc")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    core_fac = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.45, clamp=True)
    turb = _noise(nt, _obj_vec(nt, hero, (28.0, 56.0, 56.0)), 3.2, detail=6.0, rough=0.60, dist=1.10).outputs["Fac"]
    gain = _value_node(nt, "ArcGain", 1.0)
    col = _mix(nt, "RGBA", _map_range(nt, core_fac, 0.22, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (0.02, 0.62, 1.0, 1.0), (0.90, 0.98, 1.0, 1.0))
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", core_fac, 6.0, 14.0), _math(nt, "MULTIPLY", _map_range(nt, turb, 0.15, 0.85, 0.78, 1.12), gain))
    alpha = _math(nt, "MULTIPLY", _map_range(nt, core_fac, 0.0, 0.35, 0.42, 1.0, "SMOOTHSTEP"), gain, clamp=True)
    _emissive_out(nt, alpha, col, strength, out)
    return mat


def _build_electric_arc_sheath(hero: Any) -> bpy.types.Material:
    """Soft translucent deep-cyan outer glow sheath wrapping razor-thin primer lightning cores."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_ElectricArcSheath")
    fres = _soft_fresnel(nt, blend=0.46, power=1.90, invert=True)
    turb = _noise(nt, _obj_vec(nt, hero, (22.0, 44.0, 44.0)), 2.6, detail=5.0, rough=0.58, dist=0.80).outputs["Fac"]
    gain = _value_node(nt, "ArcSheathGain", 1.0)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", fres, _map_range(nt, turb, 0.15, 0.85, 0.14, 0.34), clamp=True), gain, clamp=True)
    col = _mix(nt, "RGBA", fres, (0.02, 0.42, 1.0, 1.0), (0.04, 0.55, 1.0, 1.0))
    _emissive_out(nt, alpha, col, _math(nt, "MULTIPLY", v0=3.5, s1=gain), out)
    return mat


def _build_chamber_fire(hero: Any) -> bpy.types.Material:
    """80,000 PSI chamber ignition: wispy Fresnel-eroded continuous AgX amber-gold flame (emit 2.8..7.4, alpha<=0.76)."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_ChamberFire")
    ov = _obj_vec(nt, hero, (2.6, 5.2, 5.2))
    turb = _domain_warped_noise(nt, ov, 1.8, 0.58, 3.8, detail=7.0, rough=0.65, dist=1.35)
    fine = _noise(nt, _obj_vec(nt, hero, (7.5, 14.0, 14.0)), 3.6, detail=5.0, rough=0.62, dist=0.90).outputs["Fac"]
    turb_s = _map_range(nt, _mix(nt, "FLOAT", 0.34, 0.5, 0.5, a_sock=turb, b_sock=fine), 0.14, 0.84, 0.0, 1.0, "SMOOTHSTEP")

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    ax = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.0, 0.18, 0.0, 1.0, "SMOOTHSTEP"), _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["X"], 0.78, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    soft = _soft_fresnel(nt, blend=0.45, power=2.05, invert=True)
    gain = _value_node(nt, "ChamberFireGain", 1.0)
    wisp_env = _math(nt, "SUBTRACT", _math(nt, "MULTIPLY", ax, soft, clamp=True), _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.44), clamp=True)
    alpha = _math(nt, "MULTIPLY", _map_range(nt, wisp_env, 0.0, 0.42, 0.0, 0.76, "SMOOTHSTEP"), gain, clamp=True)

    heat = _math(nt, "MULTIPLY", _map_range(nt, soft, 0.0, 1.0, 0.24, 1.0), turb_s, clamp=True)
    heat_cut = _map_range(nt, heat, 0.14, 0.54, 0.0, 1.0, "SMOOTHSTEP")
    c_mid = _mix(nt, "RGBA", _map_range(nt, heat, 0.10, 0.48, 0.0, 1.0, "SMOOTHSTEP"), (0.015, 0.012, 0.010, 1.0), (1.0, 0.16, 0.002, 1.0))
    flame_col = _mix(nt, "RGBA", _map_range(nt, heat, 0.44, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.16, 0.002, 1.0), (1.0, 0.42, 0.010, 1.0), a_sock=c_mid)
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", _map_range(nt, heat, 0.22, 0.92, 0.0, 1.0, "SMOOTHSTEP"), 2.8, 7.4), gain)
    _fire_soot_out(nt, alpha, heat_cut, flame_col, strength, out)
    return mat


def _build_muzzle_blast(hero: Any) -> bpy.types.Material:
    """Colossal 120mm L/44 desert fireball: roaring wispy AgX molten orange->amber-gold (emit 2.8..7.5, alpha<=0.78)."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_MuzzleBlast")
    ov = _obj_vec(nt, hero, (1.5, 2.0, 2.0))
    turb = _domain_warped_noise(nt, ov, 1.8, 0.56, 3.8, detail=8.0, rough=0.66, dist=1.42)
    fine = _noise(nt, _obj_vec(nt, hero, (5.5, 7.5, 7.5)), 3.6, detail=6.0, rough=0.62, dist=0.90).outputs["Fac"]
    turb_s = _map_range(nt, _mix(nt, "FLOAT", 0.34, 0.5, 0.5, a_sock=turb, b_sock=fine), 0.16, 0.84, 0.0, 1.0, "SMOOTHSTEP")

    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    r_yz = _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(0.48, 1.0, 1.0)))
    rad_env = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, r_yz, 0.12, 0.50, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soft = _soft_fresnel(nt, blend=0.46, power=1.95, invert=True)
    mask = _map_range(nt, _math(nt, "SUBTRACT", rad_env, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.46), clamp=True), 0.0, 0.40, 0.0, 0.78, "SMOOTHSTEP")
    gain = _value_node(nt, "MuzzleBlastGain", 1.0)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", mask, soft, clamp=True), gain, clamp=True)

    hot = _math(nt, "MULTIPLY", _map_range(nt, rad_env, 0.0, 1.0, 0.28, 1.0), turb_s, clamp=True)
    heat_cut = _map_range(nt, hot, 0.15, 0.55, 0.0, 1.0, "SMOOTHSTEP")
    c_mid = _mix(nt, "RGBA", _map_range(nt, hot, 0.12, 0.50, 0.0, 1.0, "SMOOTHSTEP"), (0.015, 0.012, 0.010, 1.0), (1.0, 0.16, 0.002, 1.0))
    flame_col = _mix(nt, "RGBA", _map_range(nt, hot, 0.45, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.16, 0.002, 1.0), (1.0, 0.42, 0.010, 1.0), a_sock=c_mid)
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", _map_range(nt, hot, 0.20, 0.92, 0.0, 1.0, "SMOOTHSTEP"), 2.8, 7.5), gain)
    _fire_soot_out(nt, alpha, heat_cut, flame_col, strength, out)
    return mat


def _build_muzzle_smoke(hero: Any) -> bpy.types.Material:
    """Deep volcanic charcoal-black cordite muzzle smoke framing the amber-gold fireball (ZERO specular glare)."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_MuzzleSmoke")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero, (1.9, 2.3, 2.3)), 1.8, 0.44, 4.4, detail=7.0, rough=0.66, dist=1.35)
    wisp = _map_range(nt, turb, 0.36, 0.80, 0.0, 1.0, "SMOOTHSTEP")
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wisp, _soft_fresnel(nt, 0.46, 1.55, True), clamp=True), v1=0.64, clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfDiffuse")
    nt.links.new(_mix(nt, "RGBA", wisp, (0.004, 0.004, 0.004, 1.0), (0.016, 0.014, 0.013, 1.0)), bsdf.inputs["Color"])
    bsdf.inputs["Roughness"].default_value = 1.0
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_spark_amber(hero: Any) -> bpy.types.Material:
    mat, nt, out = _new_mat("Mat_Tank_VFX_SparkAmber")
    n = _noise(nt, _obj_vec(nt, hero, (18.0, 18.0, 18.0)), 4.0, detail=5.0, rough=0.55).outputs["Fac"]
    col = _mix(nt, "RGBA", _map_range(nt, n, 0.25, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.24, 0.004, 1.0), (1.0, 0.56, 0.020, 1.0))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"]); nt.links.new(_mix(nt, "FLOAT", n, 18.0, 34.0), em.inputs["Strength"])
    _shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _build_nitrogen_glow(hero: Any) -> bpy.types.Material:
    """Translucent glowing golden-amber pressurized nitrogen gas (Fresnel falloff + piston-face compression glow)."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_NitrogenGlow")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero, (2.2, 5.0, 5.0)), 1.6, 0.30, 3.2, detail=5.0, rough=0.56, dist=0.80)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    piston_glow = _map_range(nt, sep.outputs["X"], 0.45, 0.98, 0.32, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.46
    fres = _map_range(nt, lw.outputs["Facing"], 0.05, 0.88, 0.26, 0.92, "SMOOTHSTEP")
    gain = _value_node(nt, "NitrogenGain", 1.0)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", fres, _map_range(nt, turb, 0.15, 0.85, 0.42, 0.86), clamp=True), _math(nt, "MULTIPLY", _map_range(nt, piston_glow, 0.32, 1.0, 0.62, 0.92), gain), clamp=True)
    col = _mix(nt, "RGBA", _math(nt, "MULTIPLY", piston_glow, _map_range(nt, turb, 0.2, 0.8, 0.4, 1.0), clamp=True), (0.96, 0.30, 0.008, 1.0), (1.0, 0.66, 0.040, 1.0))
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", piston_glow, 1.8, 7.6), gain)
    _emissive_out(nt, alpha, col, strength, out)
    return mat


def _build_hyd_chevron(hero: Any) -> bpy.types.Material:
    """High-contrast glowing cyan-white compression chevron arrows & micro-bubbles inside clear blue hydraulic oil."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_HydChevron")
    fres = _soft_fresnel(nt, blend=0.38, power=1.15, invert=True)
    col = _mix(nt, "RGBA", fres, (0.08, 0.80, 1.0, 1.0), (0.84, 0.97, 1.0, 1.0))
    _emissive_out(nt, _map_range(nt, fres, 0.0, 1.0, 0.50, 0.94), col, _mix(nt, "FLOAT", fres, 3.6, 7.6), out)
    return mat


def _build_stub_smoke(hero: Any) -> bpy.types.Material:
    mat, nt, out = _new_mat("Mat_Tank_VFX_StubSmoke")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero, (7.5, 7.5, 4.2)), 2.4, 0.36, 5.2, detail=7.0, rough=0.66, dist=1.40)
    wisp = _map_range(nt, turb, 0.34, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    z_fade = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["Z"], 0.0, 0.18, 0.0, 1.0, "SMOOTHSTEP"), _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["Z"], 0.65, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wisp, z_fade, clamp=True), _math(nt, "MULTIPLY", _soft_fresnel(nt, 0.48, 1.65, True), v1=0.52), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix(nt, "RGBA", wisp, (0.14, 0.15, 0.17, 1.0), (0.38, 0.36, 0.32, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.06
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_mach_cone(hero: Any) -> bpy.types.Material:
    """Atmospheric Fresnel edge-only Mach-5 vapor cone (silhouette alpha<=0.48, rim emit 0.9..2.2, center alpha<0.05)."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_ShockRing")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero, (3.2, 5.0, 5.0)), 1.6, 0.24, 3.6, detail=5.0, rough=0.55, dist=0.65)
    wisp = _map_range(nt, turb, 0.18, 0.86, 0.60, 1.0, "SMOOTHSTEP")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    rear_fade = _map_range(nt, sep.outputs["X"], 0.02, 0.50, 0.0, 1.0, "SMOOTHSTEP")
    nose_fade = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["X"], 0.88, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    ax = _math(nt, "MULTIPLY", rear_fade, nose_fade, clamp=True)
    # True Fresnel edge-only fade (invert=False -> <0.02 at center over dart, peaks cleanly along cone silhouette!)
    edge_fres = _map_range(nt, _soft_fresnel(nt, blend=0.44, power=2.2, invert=False), 0.0, 1.0, 0.02, 1.0, "SMOOTHSTEP")
    gain = _value_node(nt, "ShockGain", 1.0)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ax, wisp, clamp=True), _math(nt, "MULTIPLY", edge_fres, v1=0.48), clamp=True), gain, clamp=True)
    col = _mix(nt, "RGBA", wisp, (0.80, 0.88, 0.97, 1.0), (0.92, 0.96, 1.0, 1.0))
    _emissive_out(nt, alpha, col, _math(nt, "MULTIPLY", _mix(nt, "FLOAT", edge_fres, 0.90, 2.20), gain), out)
    return mat


def _build_shock_diamond(hero: Any) -> bpy.types.Material:
    """Crisp amber-gold Mach shock-diamond jet core at muzzle (4.2..9.6 emit, tight alpha 0.30..0.68, ZERO AgX bleach)."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_ShockDiamond")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero, (2.5, 4.5, 4.5)), 1.8, 0.28, 3.6, detail=5.0, rough=0.58, dist=0.85)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    ax = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.0, 0.22, 0.0, 1.0, "SMOOTHSTEP"), _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["X"], 0.58, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    core = _math(nt, "MULTIPLY", ax, _soft_fresnel(nt, 0.45, 2.05, True), clamp=True)
    alpha = _math(nt, "MULTIPLY", core, _map_range(nt, turb, 0.20, 0.80, 0.30, 0.68), clamp=True)
    col = _mix(nt, "RGBA", core, (1.0, 0.20, 0.002, 1.0), (1.0, 0.46, 0.015, 1.0))
    _emissive_out(nt, alpha, col, _mix(nt, "FLOAT", core, 4.2, 9.6), out)
    return mat


def _build_dust_wave(hero: Any) -> bpy.types.Material:
    """Expanding desert sand-dust ground kick-up wave beneath muzzle blast."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_DustWave")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero, (1.6, 1.6, 2.4)), 1.8, 0.40, 4.2, detail=6.0, rough=0.64, dist=1.20)
    wisp = _map_range(nt, turb, 0.30, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wisp, _soft_fresnel(nt, 0.48, 1.60, True), clamp=True), v1=0.46, clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix(nt, "RGBA", wisp, (0.36, 0.24, 0.14, 1.0), (0.58, 0.42, 0.26, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.94
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    _ = local_roots
    hero = None
    return {
        "electric_arc": _build_electric_arc(hero), "electric_arc_sheath": _build_electric_arc_sheath(hero),
        "chamber_fire": _build_chamber_fire(hero), "muzzle_blast": _build_muzzle_blast(hero),
        "muzzle_smoke": _build_muzzle_smoke(hero), "spark_amber": _build_spark_amber(hero),
        "nitrogen_glow": _build_nitrogen_glow(hero), "hyd_chevron": _build_hyd_chevron(hero),
        "stub_smoke": _build_stub_smoke(hero), "shock_ring": _build_mach_cone(hero),
        "shock_diamond": _build_shock_diamond(hero), "dust_wave": _build_dust_wave(hero),
    }
