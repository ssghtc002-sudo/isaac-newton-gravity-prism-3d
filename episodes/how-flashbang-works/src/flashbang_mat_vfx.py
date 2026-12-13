"""flashbang_mat_vfx.py — Episode #12 AgX-Calibrated Flashbang & Anatomy VFX Shaders (<= 320 lines).

Exports `build_vfx_materials(local_roots)` returning 7 shadow-bypassed shaders:
  "fuse_spark", "magnesium_flash", "vent_jet", "sound_wave_175db", "retina_bleach",
  "photon_ray", "post_smoke".
ZERO ShaderNodeVolumePrincipled, ZERO Voronoi(DISTANCE_TO_EDGE), 100% local-space.
"""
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
    nt.links.new(vec, mp.inputs["Vector"]); return mp.outputs["Vector"]


def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.60, dist: float = 0.0) -> Any:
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
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = op; nt.links.new(s0, vm.inputs[0])
    if s1 is not None: nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None: vm.inputs[1].default_value = vec1
    if scale is not None: vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op == "LENGTH" else "Vector"]


def _map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"]); return mr.outputs["Result"]


def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None: nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]


def _domain_warped_noise(nt: Any, obj_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.40) -> Any:
    """2-stage domain-warped 3D organic Noise turbulence (ZERO Voronoi/cellular tiles)."""
    n1 = _noise(nt, obj_vec, s1, detail=4.5, rough=0.58, dist=0.75).outputs["Color"]
    shift = _vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return _noise(nt, _vmath(nt, "ADD", obj_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _shadow_bypass(nt: Any, surf_sock: Any, out: Any) -> None:
    """Route `LightPath.Is Shadow Ray -> Transparent BSDF` so VFX never cast dark shadows."""
    lp, tr, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"]); nt.links.new(surf_sock, mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2]); nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def _soft_fresnel(nt: Any, blend: float = 0.42, power: float = 1.35, invert: bool = True) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    fac = _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True) if invert else lw.outputs["Facing"]
    return _math(nt, "POWER", fac, v1=float(power), clamp=True)


def _emissive_out(nt: Any, alpha_sock: Any, color_sock: Any, strength_sock: Any, out: Any) -> None:
    tr, em, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(color_sock, em.inputs["Color"]); nt.links.new(strength_sock, em.inputs["Strength"])
    nt.links.new(alpha_sock, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)


def _value_node(nt: Any, name: str, default: float = 1.0) -> Any:
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.label, val.outputs[0].default_value = name, name, float(default)
    return val.outputs[0]


def _build_fuse_spark() -> bpy.types.Material:
    """1.5s pyrotechnic delay fuse spark & primer ember (AgX amber-gold -> white-hot core)."""
    mat, nt, out = _new_mat("Mat_FB_VFX_FuseSpark")
    ov = _obj_vec(nt, None, (22.0, 22.0, 28.0))
    turb = _domain_warped_noise(nt, ov, 2.4, 0.36, 6.2, detail=7.0, rough=0.64, dist=1.35)
    hot = _map_range(nt, turb, 0.28, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    soft = _soft_fresnel(nt, blend=0.38, power=1.18, invert=True)
    gain = _value_node(nt, "FuseSparkGain", 1.0)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _map_range(nt, hot, 0.0, 0.65, 0.55, 1.0), soft, clamp=True), gain, clamp=True)
    col_low = _mix(nt, "RGBA", hot, (1.0, 0.38, 0.008, 1.0), (1.0, 0.70, 0.040, 1.0))
    col_hi = _mix(nt, "RGBA", _map_range(nt, hot, 0.52, 0.94, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.70, 0.040, 1.0), (1.0, 0.97, 0.80, 1.0), a_sock=col_low)
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", hot, 32.0, 115.0), gain)
    _emissive_out(nt, alpha, col_hi, strength, out)
    return mat


def _build_magnesium_flash() -> bpy.types.Material:
    """Turbulent molten magnesium core (2-stage domain-warped Noise, amber-gold veins -> white-gold filaments)."""
    mat, nt, out = _new_mat("Mat_FB_VFX_MagnesiumFlash")
    ov = _obj_vec(nt, None, (34.0, 34.0, 26.0))
    turb = _domain_warped_noise(nt, ov, 3.2, 0.52, 8.5, detail=8.0, rough=0.68, dist=1.65)
    fine = _noise(nt, _obj_vec(nt, None, (62.0, 62.0, 48.0)), 6.0, detail=7.0, rough=0.65, dist=1.1).outputs["Fac"]
    turb_s = _map_range(nt, _mix(nt, "FLOAT", 0.35, 0.5, 0.5, a_sock=turb, b_sock=fine), 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    soft = _soft_fresnel(nt, blend=0.50, power=1.55, invert=True)
    gain = _value_node(nt, "FlashGain", 1.0)

    erode = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.55)
    core = _map_range(nt, _math(nt, "SUBTRACT", soft, erode, clamp=True), 0.04, 0.76, 0.0, 1.0, "SMOOTHSTEP")
    alpha = _math(nt, "MULTIPLY", core, gain, clamp=True)
    col_amber = _mix(nt, "RGBA", turb_s, (0.95, 0.24, 0.005, 1.0), (1.0, 0.66, 0.035, 1.0))
    col_hot = _mix(nt, "RGBA", _map_range(nt, _math(nt, "MULTIPLY", core, turb_s, clamp=True), 0.48, 0.88, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.66, 0.035, 1.0), (1.0, 0.96, 0.80, 1.0), a_sock=col_amber)
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", _math(nt, "MULTIPLY", core, turb_s, clamp=True), 8.0, 48.0), gain)
    _emissive_out(nt, alpha, col_hot, strength, out)
    return mat


def _build_blast_flash() -> bpy.types.Material:
    """Incandescent golden-white central detonation flash core (emission 38-72 peak, shadow-bypassed)."""
    mat, nt, out = _new_mat("Mat_FB_VFX_BlastFlash")
    turb = _domain_warped_noise(nt, _obj_vec(nt, None, (22.0, 22.0, 22.0)), 2.5, 0.35, 6.0, detail=6.0, rough=0.62, dist=1.2)
    soft = _soft_fresnel(nt, blend=0.44, power=1.25, invert=True)
    gain = _value_node(nt, "BlastFlashGain", 1.0)
    core = _map_range(nt, _math(nt, "MULTIPLY", soft, _map_range(nt, turb, 0.18, 0.82, 0.72, 1.0)), 0.04, 0.85, 0.0, 1.0, "SMOOTHSTEP")
    alpha = _math(nt, "MULTIPLY", core, gain, clamp=True)
    col = _mix(nt, "RGBA", core, (1.0, 0.74, 0.14, 1.0), (1.0, 0.99, 0.92, 1.0))
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", core, 38.0, 72.0), gain)
    _emissive_out(nt, alpha, col, strength, out)
    return mat


def _build_vent_jet() -> bpy.types.Material:
    """Tight supersonic vent flames: AgX molten amber-gold + searing hot throat at port exit Z < 0.18."""
    mat, nt, out = _new_mat("Mat_FB_VFX_VentJet")
    ov = _obj_vec(nt, None, (16.0, 16.0, 6.4))
    turb = _domain_warped_noise(nt, ov, 3.0, 0.45, 7.8, detail=8.0, rough=0.68, dist=1.65)
    fine = _noise(nt, _obj_vec(nt, None, (36.0, 36.0, 16.0)), 5.8, detail=6.0, rough=0.65, dist=1.05).outputs["Fac"]
    turb_s = _map_range(nt, _mix(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=turb, b_sock=fine), 0.24, 0.80, 0.0, 1.0, "SMOOTHSTEP")

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    ax_hi = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["Z"], 0.30, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    throat = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["Z"], 0.0, 0.18, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soft = _soft_fresnel(nt, blend=0.50, power=1.55, invert=True)
    gain = _value_node(nt, "VentJetGain", 1.0)

    erode = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), _mix(nt, "FLOAT", throat, 0.66, 0.03))
    mask = _map_range(nt, _math(nt, "SUBTRACT", _math(nt, "MULTIPLY", ax_hi, soft, clamp=True), erode, clamp=True), 0.02, 0.36, 0.0, 0.98, "SMOOTHSTEP")
    alpha = _math(nt, "MULTIPLY", mask, gain, clamp=True)

    hot = _math(nt, "ADD", _math(nt, "MULTIPLY", throat, v1=0.78), _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["Z"], 0.08, 0.92, 0.0, 0.78), clamp=True), turb_s, clamp=True), clamp=True)
    soot_cut = _map_range(nt, hot, 0.18, 0.40, 0.0, 1.0, "SMOOTHSTEP")
    col_amber = _mix(nt, "RGBA", _map_range(nt, hot, 0.26, 0.70, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.40, 0.01, 1.0), (1.0, 0.72, 0.04, 1.0))
    col_core = _mix(nt, "RGBA", _map_range(nt, hot, 0.68, 0.94, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.72, 0.04, 1.0), (1.0, 0.96, 0.80, 1.0), a_sock=col_amber)
    col_final = _mix(nt, "RGBA", soot_cut, (0.015, 0.012, 0.010, 1.0), (1.0, 0.40, 0.01, 1.0), b_sock=col_core)
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", hot, 4.5, 92.0), gain)
    _emissive_out(nt, alpha, col_final, strength, out)
    return mat


def _build_sound_wave_175db() -> bpy.types.Material:
    """Ultra-delicate thin-walled Fresnel air-refraction shockwave shells (Alpha<=0.14, IOR 1.04, shadow-bypass)."""
    mat, nt, out = _new_mat("Mat_FB_VFX_SoundWave175dB")
    wisp = _noise(nt, _obj_vec(nt, None, (24.0, 24.0, 24.0)), 4.0, detail=4.0, rough=0.55, dist=0.50).outputs["Fac"]
    grazing = _soft_fresnel(nt, blend=0.50, power=3.5, invert=False)
    gain = _value_node(nt, "SoundWaveGain", 1.0)
    mod = _map_range(nt, wisp, 0.20, 0.88, 0.55, 1.0, "SMOOTHSTEP")
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", grazing, mod, clamp=True), _math(nt, "MULTIPLY", gain, v1=0.14, clamp=True), clamp=True)
    tr, refr, em, mx_r, mx_a = (nt.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfRefraction", "ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    tr.inputs["Color"].default_value, refr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0), (0.92, 0.97, 1.0, 1.0)
    refr.inputs["Roughness"].default_value, refr.inputs["IOR"].default_value = 0.04, 1.04
    em.inputs["Color"].default_value = (0.82, 0.94, 1.0, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", _mix(nt, "FLOAT", grazing, 0.4, 1.5), gain), em.inputs["Strength"])
    mx_r.inputs["Fac"].default_value = 0.45
    nt.links.new(refr.outputs["BSDF"], mx_r.inputs[1]); nt.links.new(em.outputs["Emission"], mx_r.inputs[2])
    nt.links.new(alpha, mx_a.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(mx_r.outputs["Shader"], mx_a.inputs[2])
    _shadow_bypass(nt, mx_a.outputs["Shader"], out)
    return mat


def _build_ear_wave_175db() -> bpy.types.Material:
    """Delicate feathered cyan 175-dB acoustic shock arcs (alpha<=0.34, Strength 1.6..4.8, Refraction IOR 1.04)."""
    mat, nt, out = _new_mat("Mat_FB_VFX_EarWave175dB")
    wisp = _noise(nt, _obj_vec(nt, None, (32.0, 32.0, 32.0)), 4.8, detail=5.0, rough=0.58, dist=0.65).outputs["Fac"]
    graz = _soft_fresnel(nt, blend=0.48, power=1.45, invert=False)
    core_f = _soft_fresnel(nt, blend=0.44, power=1.25, invert=True)
    gain = _value_node(nt, "EarWaveGain", 1.0)
    feath = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", 0.55, 0.5, 0.5, a_sock=core_f, b_sock=graz), _map_range(nt, wisp, 0.18, 0.86, 0.52, 1.0, "SMOOTHSTEP"), clamp=True)
    alpha = _math(nt, "MULTIPLY", feath, _math(nt, "MULTIPLY", gain, v1=0.34, clamp=True), clamp=True)
    tr, refr, em, mx_r, mx_a = (nt.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfRefraction", "ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    tr.inputs["Color"].default_value, refr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0), (0.72, 0.94, 1.0, 1.0)
    refr.inputs["Roughness"].default_value, refr.inputs["IOR"].default_value = 0.04, 1.04
    nt.links.new(_mix(nt, "RGBA", feath, (0.05, 0.78, 1.0, 1.0), (0.45, 0.96, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _mix(nt, "FLOAT", feath, 1.6, 4.8), gain), em.inputs["Strength"])
    nt.links.new(_map_range(nt, graz, 0.0, 1.0, 0.42, 0.78), mx_r.inputs["Fac"])
    nt.links.new(refr.outputs["BSDF"], mx_r.inputs[1]); nt.links.new(em.outputs["Emission"], mx_r.inputs[2])
    nt.links.new(alpha, mx_a.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(mx_r.outputs["Shader"], mx_a.inputs[2])
    _shadow_bypass(nt, mx_a.outputs["Shader"], out)
    return mat

def _build_retina_bleach(eye_root: Any = None) -> bpy.types.Material:
    """Focal fovea photoreceptor overload blooming outward from (0,+0.0101,0) while preserving crisp rim."""
    mat, nt, out = _new_mat("Mat_FB_VFX_RetinaBleach")
    ov = _obj_vec(nt, eye_root)
    turb = _domain_warped_noise(nt, _obj_vec(nt, eye_root, (42.0, 42.0, 42.0)), 2.4, 0.26, 6.8, detail=6.0, rough=0.58, dist=0.95)
    fovea_d = _vmath(nt, "LENGTH", _vmath(nt, "SUBTRACT", ov, vec1=(0.0, 0.0101, 0.0)))
    bleach = _value_node(nt, "BleachFactor", 0.55)
    gain = _value_node(nt, "BleachGain", 1.0)
    front = _math(nt, "ADD", v0=0.0022, s1=_math(nt, "MULTIPLY", bleach, v1=0.0096))
    norm_d = _math(nt, "DIVIDE", _math(nt, "SUBTRACT", fovea_d, _math(nt, "MULTIPLY", turb, v1=0.0016)), front)
    bloom = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, norm_d, 0.18, 1.08, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soft = _soft_fresnel(nt, blend=0.40, power=1.20, invert=True)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", bloom, soft, clamp=True), gain, clamp=True)
    col_rod = _mix(nt, "RGBA", bloom, (1.0, 0.38, 0.025, 1.0), (1.0, 0.80, 0.24, 1.0))
    col_white = _mix(nt, "RGBA", _map_range(nt, bloom, 0.42, 0.88, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.80, 0.24, 1.0), (1.0, 0.99, 0.96, 1.0), a_sock=col_rod)
    strength = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", bloom, 4.0, 26.0), gain)
    _emissive_out(nt, alpha, col_white, strength, out)
    return mat


def _build_photon_ray() -> bpy.types.Material:
    """Translucent refractive 7M-cd optical caustic cone focusing cleanly through lens onto fovea."""
    mat, nt, out = _new_mat("Mat_FB_VFX_PhotonRay")
    caust = _noise(nt, _obj_vec(nt, None, (22.0, 8.0, 22.0)), 3.8, detail=5.0, rough=0.55, dist=0.45).outputs["Fac"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    ax_a = _map_range(nt, sep.outputs["Z"], 0.0, 0.14, 0.0, 1.0, "SMOOTHSTEP")
    ax_b = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["Z"], 0.90, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soft, gain = _soft_fresnel(nt, blend=0.48, power=2.10, invert=True), _value_node(nt, "PhotonRayGain", 1.0)
    shimmer = _map_range(nt, caust, 0.25, 0.80, 0.55, 1.0, "SMOOTHSTEP")
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ax_a, ax_b, clamp=True), _math(nt, "MULTIPLY", soft, shimmer, clamp=True), clamp=True), _math(nt, "MULTIPLY", gain, v1=0.30, clamp=True), clamp=True)
    tr, refr, em, mx_r, mx_a = (nt.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfRefraction", "ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    tr.inputs["Color"].default_value, refr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0), (1.0, 0.94, 0.78, 1.0)
    refr.inputs["Roughness"].default_value, refr.inputs["IOR"].default_value = 0.04, 1.06
    nt.links.new(_mix(nt, "RGBA", soft, (1.0, 0.72, 0.22, 1.0), (1.0, 0.97, 0.86, 1.0)), em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _mix(nt, "FLOAT", soft, 3.8, 15.0), gain), em.inputs["Strength"])
    mx_r.inputs["Fac"].default_value = 0.68
    nt.links.new(refr.outputs["BSDF"], mx_r.inputs[1]); nt.links.new(em.outputs["Emission"], mx_r.inputs[2])
    nt.links.new(alpha, mx_a.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(mx_r.outputs["Shader"], mx_a.inputs[2])
    _shadow_bypass(nt, mx_a.outputs["Shader"], out)
    return mat


def _build_post_smoke() -> bpy.types.Material:
    """Delicate wispy translucent post-flash smoke curling off the grounded Beat-4 M84."""
    mat, nt, out = _new_mat("Mat_FB_VFX_PostSmoke")
    ov = _obj_vec(nt, None, (6.0, 6.0, 3.2))
    turb = _domain_warped_noise(nt, ov, 2.0, 0.35, 5.0, detail=6.0, rough=0.60, dist=1.20)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    ax_lo = _map_range(nt, sep.outputs["Z"], 0.0, 0.15, 0.25, 1.0, "SMOOTHSTEP")
    ax_hi = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["Z"], 0.55, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soft = _soft_fresnel(nt, blend=0.46, power=1.50, invert=True)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ax_lo, ax_hi, clamp=True), soft, clamp=True), _map_range(nt, turb, 0.30, 0.78, 0.0, 0.16, "SMOOTHSTEP"), clamp=True)
    tr, bsdf, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bsdf.inputs["Base Color"].default_value = (0.58, 0.62, 0.68, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 9 AgX-calibrated, per-mesh local-space, 100% shadow-bypassed flashbang VFX shaders."""
    eye_root = (local_roots or {}).get("eye")
    return {
        "fuse_spark": _build_fuse_spark(),
        "magnesium_flash": _build_magnesium_flash(),
        "blast_flash": _build_blast_flash(),
        "vent_jet": _build_vent_jet(),
        "sound_wave_175db": _build_sound_wave_175db(),
        "ear_wave_175db": _build_ear_wave_175db(),
        "retina_bleach": _build_retina_bleach(eye_root),
        "photon_ray": _build_photon_ray(),
        "post_smoke": _build_post_smoke(),
    }
