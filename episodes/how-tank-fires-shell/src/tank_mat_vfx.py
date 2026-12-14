"""tank_mat_vfx.py — Cinema V2 AgX Multi-Shell Molten Fire (`|N·I|^2.1`), Thin Mach Cone (`<=0.15`), Arc & Smoke (<= 348 lines)."""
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


def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.60, dist: float = 0.0) -> Any:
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
    return vm.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector"]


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


def _ndoti_feather(nt: Any, power: float = 2.1, invert_edge: bool = False) -> Any:
    """True volumetric shell feathering via `abs(dot(Normal, Incoming))^power` (ZERO hard potato silhouettes!)."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ndoti = _math(nt, "ABSOLUTE", _vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    base = _math(nt, "SUBTRACT", v0=1.0, s1=ndoti, clamp=True) if invert_edge else ndoti
    return _math(nt, "POWER", base, v1=float(power), clamp=True)


def _shadow_bypass(nt: Any, surf_sock: Any, out: Any) -> None:
    lp, tr, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(surf_sock, mix.inputs[1]); nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def _emissive_out(nt: Any, alpha_sock: Any, color_sock: Any, strength_sock: Any, out: Any) -> None:
    tr, em, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(color_sock, em.inputs["Color"]); nt.links.new(strength_sock, em.inputs["Strength"])
    nt.links.new(alpha_sock, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)


def _fire_soot_out(nt: Any, alpha_sock: Any, heat_sock: Any, flame_col: Any, flame_str: Any, out: Any) -> None:
    """AgX molten fire: translucent near-black soot fringe -> molten amber-gold `(1.0,0.36,0.008)->(1.0,0.68,0.035)`."""
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    soot = nt.nodes.new("ShaderNodeBsdfDiffuse")
    soot.inputs["Color"].default_value, soot.inputs["Roughness"].default_value = (0.004, 0.003, 0.003, 1.0), 1.0
    mx_fringe = nt.nodes.new("ShaderNodeMixShader"); mx_fringe.inputs["Fac"].default_value = 0.56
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
    """Razor-sharp 28V electric primer plasma core: white-cyan core (`emit 10..20`) + electric cyan rim."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_ElectricArc")
    core_fac = _ndoti_feather(nt, power=1.35, invert_edge=False)
    turb = _noise(nt, _obj_vec(nt, hero, (32.0, 62.0, 62.0)), 3.6, detail=6.0, rough=0.60, dist=1.20).outputs["Fac"]
    gain = _value_node(nt, "ArcGain", 1.0)
    col = _mix(nt, "RGBA", _map_range(nt, core_fac, 0.20, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.02, 0.58, 1.0, 1.0), (0.92, 0.99, 1.0, 1.0))
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", core_fac, 10.0, 20.0), _math(nt, "MULTIPLY", _map_range(nt, turb, 0.15, 0.85, 0.80, 1.15), gain))
    alpha = _math(nt, "MULTIPLY", _map_range(nt, core_fac, 0.0, 0.32, 0.45, 1.0, "SMOOTHSTEP"), gain, clamp=True)
    _emissive_out(nt, alpha, col, strength, out)
    return mat


def _build_electric_arc_sheath(hero: Any) -> bpy.types.Material:
    """Delicate translucent electric-cyan corona sheath (`|N·I|^2.0`, alpha<=0.28) around jagged primer arcs."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_ElectricArcSheath")
    fres = _ndoti_feather(nt, power=2.0, invert_edge=False)
    turb = _noise(nt, _obj_vec(nt, hero, (24.0, 48.0, 48.0)), 2.8, detail=5.0, rough=0.58, dist=0.85).outputs["Fac"]
    gain = _value_node(nt, "ArcSheathGain", 1.0)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", fres, _map_range(nt, turb, 0.15, 0.85, 0.12, 0.28), clamp=True), gain, clamp=True)
    col = _mix(nt, "RGBA", fres, (0.01, 0.40, 1.0, 1.0), (0.08, 0.68, 1.0, 1.0))
    _emissive_out(nt, alpha, col, _math(nt, "MULTIPLY", v0=4.2, s1=gain), out)
    return mat


def _build_chamber_fire(hero: Any) -> bpy.types.Material:
    """80,000 PSI chamber burn: AgX molten amber-gold `(1.0,0.36,0.008)->(1.0,0.68,0.035)`, emit 6.5..11.5, soot_cut=0.46."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_ChamberFire")
    ov = _obj_vec(nt, hero, (2.8, 5.6, 5.6))
    turb = _domain_warped_noise(nt, ov, 1.9, 0.62, 4.0, detail=7.0, rough=0.66, dist=1.40)
    fine = _noise(nt, _obj_vec(nt, hero, (8.0, 15.0, 15.0)), 3.8, detail=5.0, rough=0.64, dist=0.95).outputs["Fac"]
    turb_s = _map_range(nt, _mix(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=turb, b_sock=fine), 0.12, 0.84, 0.0, 1.0, "SMOOTHSTEP")

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    ax = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.0, 0.16, 0.0, 1.0, "SMOOTHSTEP"), _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["X"], 0.80, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    soft = _ndoti_feather(nt, power=2.0, invert_edge=False)
    gain = _value_node(nt, "ChamberFireGain", 1.0)
    wisp_env = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ax, soft, clamp=True), _map_range(nt, turb_s, 0.10, 0.84, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    alpha = _math(nt, "MULTIPLY", _map_range(nt, wisp_env, 0.015, 0.44, 0.0, 0.86, "SMOOTHSTEP"), gain, clamp=True)

    heat = _math(nt, "MULTIPLY", _map_range(nt, soft, 0.0, 1.0, 0.28, 1.0), turb_s, clamp=True)
    heat_cut = _map_range(nt, heat, 0.24, 0.46, 0.0, 1.0, "SMOOTHSTEP")
    c_mid = _mix(nt, "RGBA", _map_range(nt, heat, 0.20, 0.46, 0.0, 1.0, "SMOOTHSTEP"), (0.004, 0.003, 0.003, 1.0), (1.0, 0.36, 0.008, 1.0))
    flame_col = _mix(nt, "RGBA", _map_range(nt, heat, 0.46, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.36, 0.008, 1.0), (1.0, 0.68, 0.035, 1.0), a_sock=c_mid)
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", _map_range(nt, heat, 0.24, 0.92, 0.0, 1.0, "SMOOTHSTEP"), 6.5, 11.5), gain)
    _fire_soot_out(nt, alpha, heat_cut, flame_col, strength, out)
    return mat


def _build_muzzle_blast(hero: Any) -> bpy.types.Material:
    """Colossal desert 120mm muzzle fireball: AgX molten amber-gold `(1.0,0.36,0.008)->(1.0,0.68,0.035)`, emit 6.5..12.5, alpha<=0.72."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_MuzzleBlast")
    ov = _obj_vec(nt, hero, (1.6, 2.2, 2.2))
    turb = _domain_warped_noise(nt, ov, 1.8, 0.60, 4.0, detail=8.0, rough=0.68, dist=1.45)
    fine = _noise(nt, _obj_vec(nt, hero, (5.8, 8.0, 8.0)), 3.8, detail=6.0, rough=0.64, dist=0.95).outputs["Fac"]
    turb_s = _map_range(nt, _mix(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=turb, b_sock=fine), 0.14, 0.84, 0.0, 1.0, "SMOOTHSTEP")

    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    r_yz = _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(0.48, 1.0, 1.0)))
    rad_env = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, r_yz, 0.10, 0.50, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soft = _ndoti_feather(nt, power=2.1, invert_edge=False)
    gain = _value_node(nt, "MuzzleBlastGain", 1.0)
    mask = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", rad_env, soft, clamp=True), turb_s, clamp=True)
    alpha = _math(nt, "MULTIPLY", _map_range(nt, mask, 0.02, 0.46, 0.0, 0.72, "SMOOTHSTEP"), gain, clamp=True)

    hot = _math(nt, "MULTIPLY", _map_range(nt, rad_env, 0.0, 1.0, 0.28, 1.0), turb_s, clamp=True)
    heat_cut = _map_range(nt, hot, 0.24, 0.46, 0.0, 1.0, "SMOOTHSTEP")
    c_mid = _mix(nt, "RGBA", _map_range(nt, hot, 0.20, 0.46, 0.0, 1.0, "SMOOTHSTEP"), (0.004, 0.003, 0.003, 1.0), (1.0, 0.36, 0.008, 1.0))
    flame_col = _mix(nt, "RGBA", _map_range(nt, hot, 0.46, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.36, 0.008, 1.0), (1.0, 0.68, 0.035, 1.0), a_sock=c_mid)
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", _map_range(nt, hot, 0.24, 0.92, 0.0, 1.0, "SMOOTHSTEP"), 6.5, 12.5), gain)
    _fire_soot_out(nt, alpha, heat_cut, flame_col, strength, out)
    return mat


def _build_muzzle_smoke(hero: Any) -> bpy.types.Material:
    """Rich dark billowing charcoal-cordite muzzle smoke curls (`|N·I|^1.9 * noise`, alpha up to 0.72)."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_MuzzleSmoke")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero, (2.0, 2.4, 2.4)), 1.9, 0.48, 4.6, detail=7.0, rough=0.66, dist=1.35)
    wisp = _map_range(nt, turb, 0.30, 0.80, 0.0, 1.0, "SMOOTHSTEP")
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wisp, _ndoti_feather(nt, 1.9, False), clamp=True), v1=0.72, clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfDiffuse")
    nt.links.new(_mix(nt, "RGBA", wisp, (0.005, 0.005, 0.005, 1.0), (0.020, 0.017, 0.015, 1.0)), bsdf.inputs["Color"])
    bsdf.inputs["Roughness"].default_value = 1.0
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_spark_amber(hero: Any) -> bpy.types.Material:
    mat, nt, out = _new_mat("Mat_Tank_VFX_SparkAmber")
    n = _noise(nt, _obj_vec(nt, hero, (18.0, 18.0, 18.0)), 4.0, detail=5.0, rough=0.55).outputs["Fac"]
    col = _mix(nt, "RGBA", _map_range(nt, n, 0.25, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.36, 0.008, 1.0), (1.0, 0.68, 0.035, 1.0))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"]); nt.links.new(_mix(nt, "FLOAT", n, 14.0, 28.0), em.inputs["Strength"])
    _shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _build_nitrogen_glow(hero: Any) -> bpy.types.Material:
    """Translucent Fresnel rim-weighted amber nitrogen (center alpha 0.16..0.36, emit 1.6..5.0 -> chrome rod visible!)."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_NitrogenGlow")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero, (2.2, 5.0, 5.0)), 1.6, 0.32, 3.4, detail=5.0, rough=0.56, dist=0.80)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    piston_glow = _map_range(nt, sep.outputs["X"], 0.42, 0.98, 0.34, 1.0, "SMOOTHSTEP")
    fres = _map_range(nt, _ndoti_feather(nt, 1.8, True), 0.04, 0.92, 0.16, 0.68, "SMOOTHSTEP")
    gain = _value_node(nt, "NitrogenGain", 1.0)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", fres, _map_range(nt, turb, 0.15, 0.85, 0.62, 1.0), clamp=True), _math(nt, "MULTIPLY", _map_range(nt, piston_glow, 0.34, 1.0, 0.65, 1.0), gain), clamp=True)
    col = _mix(nt, "RGBA", _math(nt, "MULTIPLY", piston_glow, _map_range(nt, turb, 0.2, 0.8, 0.4, 1.0), clamp=True), (1.0, 0.36, 0.008, 1.0), (1.0, 0.56, 0.022, 1.0))
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", piston_glow, 1.6, 5.0), gain)
    _emissive_out(nt, alpha, col, strength, out)
    return mat


def _build_hyd_chevron(hero: Any) -> bpy.types.Material:
    """High-contrast cyan-white compression chevron arrows & micro-bubbles inside optical blue hydraulic oil."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_HydChevron")
    fres = _ndoti_feather(nt, power=1.15, invert_edge=False)
    col = _mix(nt, "RGBA", fres, (0.08, 0.82, 1.0, 1.0), (0.88, 0.98, 1.0, 1.0))
    _emissive_out(nt, _map_range(nt, fres, 0.0, 1.0, 0.52, 0.94), col, _mix(nt, "FLOAT", fres, 3.8, 7.8), out)
    return mat


def _build_stub_smoke(hero: Any) -> bpy.types.Material:
    """Subtle cool blue-grey translucent cordite smoke wisps `(0.26,0.30,0.36)` (`|N·I|^1.9`, alpha<=0.28)."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_StubSmoke")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero, (7.5, 7.5, 4.2)), 2.4, 0.40, 5.4, detail=7.0, rough=0.66, dist=1.45)
    wisp = _map_range(nt, turb, 0.36, 0.82, 0.0, 1.0, "SMOOTHSTEP")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    z_fade = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["Z"], 0.0, 0.20, 0.0, 1.0, "SMOOTHSTEP"), _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["Z"], 0.62, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wisp, z_fade, clamp=True), _math(nt, "MULTIPLY", _ndoti_feather(nt, 1.9, False), v1=0.28), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfDiffuse")
    nt.links.new(_mix(nt, "RGBA", wisp, (0.18, 0.22, 0.28, 1.0), (0.28, 0.32, 0.38, 1.0)), bsdf.inputs["Color"])
    bsdf.inputs["Roughness"].default_value = 1.0
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_mach_cone(hero: Any) -> bpy.types.Material:
    """Thin Fresnel grazing Mach-5 shockwave cone (max alpha <= 0.15, center < 0.008 -> ZERO cellophane shell!)."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_ShockRing")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero, (3.4, 5.2, 5.2)), 1.6, 0.24, 3.8, detail=5.0, rough=0.55, dist=0.65)
    wisp = _map_range(nt, turb, 0.20, 0.88, 0.52, 1.0, "SMOOTHSTEP")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    rear_fade = _map_range(nt, sep.outputs["X"], 0.04, 0.56, 0.0, 1.0, "SMOOTHSTEP")
    nose_fade = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["X"], 0.88, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    ax = _math(nt, "MULTIPLY", rear_fade, nose_fade, clamp=True)
    edge_fres = _ndoti_feather(nt, power=2.8, invert_edge=True)
    gain = _value_node(nt, "ShockGain", 1.0)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ax, wisp, clamp=True), _math(nt, "MULTIPLY", edge_fres, v1=0.145), clamp=True), gain, clamp=True)
    col = _mix(nt, "RGBA", wisp, (0.82, 0.90, 0.98, 1.0), (0.96, 0.98, 1.0, 1.0))
    _emissive_out(nt, alpha, col, _math(nt, "MULTIPLY", _mix(nt, "FLOAT", edge_fres, 0.65, 1.55), gain), out)
    return mat


def _build_shock_diamond(hero: Any) -> bpy.types.Material:
    """Translucent supersonic 3-node Mach-diamond jet: fiery orange-amber mantle `(1.0,0.36,0.008)` + golden-white core `(1.0,0.72,0.14)`."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_ShockDiamond")
    ov = _obj_vec(nt, hero, (2.6, 4.6, 4.6))
    turb = _domain_warped_noise(nt, ov, 1.9, 0.20, 3.8, detail=5.0, rough=0.54, dist=0.70)
    core = _ndoti_feather(nt, 1.85, False)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    ax = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.0, 0.08, 0.0, 1.0, "SMOOTHSTEP"), _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["X"], 0.82, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    glow = _math(nt, "MULTIPLY", core, ax, clamp=True)
    alpha = _math(nt, "MULTIPLY", glow, _map_range(nt, turb, 0.14, 0.86, 0.22, 0.58), clamp=True)
    col = _mix(nt, "RGBA", _map_range(nt, glow, 0.34, 0.88, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.36, 0.008, 1.0), (1.0, 0.72, 0.14, 1.0))
    _emissive_out(nt, alpha, col, _mix(nt, "FLOAT", glow, 7.5, 12.0), out)
    return mat


def _build_dust_wave(hero: Any) -> bpy.types.Material:
    """Vertical billowing Mojave sand plumes: radial noise-broken perimeter fade to 0.0, sunlit sand, alpha<=0.30."""
    mat, nt, out = _new_mat("Mat_Tank_VFX_DustWave")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero, (1.4, 1.4, 1.9)), 1.7, 0.46, 4.2, detail=6.0, rough=0.66, dist=1.25)
    wisp = _map_range(nt, turb, 0.26, 0.82, 0.0, 1.0, "SMOOTHSTEP")
    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.25))
    r_xy = _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(1.0, 1.0, 0.65)))
    rad_fade = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, _math(nt, "ADD", r_xy, _map_range(nt, turb, 0.0, 1.0, -0.10, 0.10)), 0.18, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wisp, rad_fade, clamp=True), _ndoti_feather(nt, 1.85, False), clamp=True), v1=0.30, clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfDiffuse")
    nt.links.new(_mix(nt, "RGBA", wisp, (0.64, 0.52, 0.37, 1.0), (0.86, 0.72, 0.52, 1.0)), bsdf.inputs["Color"])
    bsdf.inputs["Roughness"].default_value = 1.0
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
