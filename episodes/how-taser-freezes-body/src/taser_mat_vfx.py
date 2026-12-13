"""taser_mat_vfx.py — V19 Round-2 AgX Jagged Lightning, Smooth Gaussian Nerves & Pressurized N2 Plume Shaders (<= 315 lines).

Strictly Blender 5.3 safe:
  - Exact `ShaderNodeMix` indices (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA).
  - 100% local-space `TexCoord(object=local_root).Object` + `Generated` envelopes.
  - 2-stage domain-warped 3D organic `Noise` (ZERO `Voronoi(DISTANCE_TO_EDGE)`, ZERO `VolumePrincipled`, ZERO zebra `TexWave` on nerves!).
  - 100% `LightPath.Is Shadow Ray -> Transparent BSDF` bypass on all VFX shaders.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

COL_ARC_VIOLET: RGBA = (0.28, 0.12, 1.00, 1.0)
COL_ARC_CYAN: RGBA = (0.08, 0.78, 1.00, 1.0)
COL_ARC_CORE: RGBA = (0.92, 0.98, 1.00, 1.0)
COL_NERVE_DEEP: RGBA = (0.02, 0.24, 0.78, 1.0)
COL_NERVE_CYAN: RGBA = (0.06, 0.86, 1.00, 1.0)
COL_NERVE_PEAK: RGBA = (0.88, 0.98, 1.00, 1.0)
COL_XRAY_EDGE: RGBA = (0.14, 0.68, 0.98, 1.0)
COL_XRAY_PALE: RGBA = (0.58, 0.90, 1.00, 1.0)
COL_HEART_CRIMSON: RGBA = (0.86, 0.09, 0.06, 1.0)
COL_HEART_GOLD: RGBA = (1.00, 0.42, 0.12, 1.0)


def _pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return next((v for v in local_roots.values() if v is not None), None)


def _new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def _obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    if scale is None:
        return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 7.0, rough: float = 0.62, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns


def _math(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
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
    detail: float = 8.0, rough: float = 0.64, dist: float = 1.45,
) -> Any:
    n1 = _noise(nt, obj_vec, s1, detail=4.5, rough=0.58, dist=0.70).outputs["Color"]
    shift = _vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    warped = _vmath(nt, "ADD", obj_vec, s1=shift)
    return _noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _soft_fresnel(nt: Any, blend: float = 0.45, power: float = 1.45) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    inv = _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True)
    return _math(nt, "POWER", inv, v1=float(power), clamp=True)


def _shadow_bypass(nt: Any, surf_sock: Any, out: Any) -> None:
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(surf_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])


def _emissive_out(nt: Any, alpha_sock: Any, color_sock: Any, strength_sock: Any, out: Any) -> None:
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


def _build_arc_50kv_sheath(root: Any) -> bpy.types.Material:
    """50,000 V vivid electric sapphire corona (`(0.02, 0.22, 1.0) -> (0.12, 0.52, 1.0)`, Fresnel 3.4, `Em 10-18`)."""
    mat, nt, out = _new_mat("Mat_Taser_Arc_50kV")
    turb = _domain_warped_noise(nt, _obj_vec(nt, root, (54.0, 54.0, 54.0)), 2.8, 0.45, 7.0, detail=8.0, rough=0.66, dist=1.55)
    turb_s = _map_range(nt, turb, 0.24, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    core = _soft_fresnel(nt, blend=0.42, power=3.4)
    hot = _math(nt, "MULTIPLY", core, _map_range(nt, turb_s, 0.0, 1.0, 0.50, 1.0), clamp=True)
    col = _mix(nt, "RGBA", _map_range(nt, hot, 0.14, 0.86, 0.0, 1.0, "SMOOTHSTEP"), (0.02, 0.22, 1.00, 1.0), (0.12, 0.52, 1.00, 1.0))
    gain = nt.nodes.new("ShaderNodeValue"); gain.name, gain.label, gain.outputs[0].default_value = "ArcGain", "ArcGain", 1.0
    alpha = _math(nt, "MULTIPLY", _map_range(nt, core, 0.04, 0.78, 0.0, 0.84, "SMOOTHSTEP"), _map_range(nt, turb_s, 0.0, 1.0, 0.55, 1.0), clamp=True)
    _emissive_out(nt, alpha, col, _math(nt, "MULTIPLY", _mix(nt, "FLOAT", hot, 10.0, 18.0), gain.outputs[0]), out)
    return mat


def _build_arc_50kv_core(root: Any) -> bpy.types.Material:
    """Blinding white-hot 50 kV fractal lightning core (`Em 36-46`, sapphire-white edge)."""
    mat, nt, out = _new_mat("Mat_Taser_Arc_50kV_Core")
    flick = _map_range(nt, _noise(nt, _obj_vec(nt, root, (72.0, 72.0, 72.0)), 9.0, 5.0, 0.60).outputs["Fac"], 0.20, 0.82, 0.84, 1.0, "SMOOTHSTEP")
    core = _soft_fresnel(nt, blend=0.35, power=1.15)
    gain = nt.nodes.new("ShaderNodeValue"); gain.name, gain.label, gain.outputs[0].default_value = "ArcGain", "ArcGain", 1.0
    col = _mix(nt, "RGBA", core, (0.08, 0.48, 1.00, 1.0), (0.96, 0.99, 1.00, 1.0))
    alpha = _map_range(nt, core, 0.03, 0.44, 0.72, 1.0, "SMOOTHSTEP")
    _emissive_out(nt, alpha, col, _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _mix(nt, "FLOAT", core, 36.0, 46.0), flick), gain.outputs[0]), out)
    return mat


def _build_cloth_penetration_spark(root: Any) -> bpy.types.Material:
    """AgX-calibrated sharp golden-white directional micro-spark droplets (`Em 34-56`)."""
    mat, nt, out = _new_mat("Mat_Taser_Cloth_Spark")
    core = _soft_fresnel(nt, blend=0.36, power=1.25)
    gain = nt.nodes.new("ShaderNodeValue"); gain.name, gain.label, gain.outputs[0].default_value = "SparkGain", "SparkGain", 1.0
    col = _mix(nt, "RGBA", core, (1.00, 0.48, 0.04, 1.0), (1.00, 0.95, 0.72, 1.0))
    alpha = _map_range(nt, core, 0.04, 0.48, 0.56, 1.0, "SMOOTHSTEP")
    _emissive_out(nt, alpha, col, _math(nt, "MULTIPLY", _mix(nt, "FLOAT", core, 34.0, 56.0), gain.outputs[0]), out)
    return mat


def _build_pulse_19hz_sheath(root: Any) -> bpy.types.Material:
    """Vivid electric cyan 1,200 V / 19 Hz corona (`(0.01, 0.56, 1.0) -> (0.10, 0.88, 1.0)`, Fresnel 3.4, `Em 9-16`)."""
    mat, nt, out = _new_mat("Mat_Taser_Pulse_19Hz")
    turb = _domain_warped_noise(nt, _obj_vec(nt, root, (48.0, 48.0, 48.0)), 2.4, 0.36, 5.8, detail=6.0, rough=0.58, dist=1.25)
    core = _soft_fresnel(nt, blend=0.42, power=3.4)
    col = _mix(nt, "RGBA", _map_range(nt, core, 0.14, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (0.01, 0.56, 1.00, 1.0), (0.10, 0.88, 1.00, 1.0))
    gain = nt.nodes.new("ShaderNodeValue"); gain.name, gain.label, gain.outputs[0].default_value = "Pulse19Gain", "Pulse19Gain", 1.0
    alpha = _math(nt, "MULTIPLY", _map_range(nt, core, 0.04, 0.78, 0.0, 0.84, "SMOOTHSTEP"), _map_range(nt, turb, 0.22, 0.80, 0.55, 1.0, "SMOOTHSTEP"), clamp=True)
    _emissive_out(nt, alpha, col, _math(nt, "MULTIPLY", _mix(nt, "FLOAT", core, 9.0, 16.0), gain.outputs[0]), out)
    return mat


def _build_pulse_19hz_core(root: Any) -> bpy.types.Material:
    """Blinding white-hot 19 Hz fractal lightning core (`Em 34-44`, vivid electric cyan edge)."""
    mat, nt, out = _new_mat("Mat_Taser_Pulse_19Hz_Core")
    flick = _map_range(nt, _noise(nt, _obj_vec(nt, root, (64.0, 64.0, 64.0)), 8.0, 5.0, 0.58).outputs["Fac"], 0.20, 0.82, 0.84, 1.0, "SMOOTHSTEP")
    core = _soft_fresnel(nt, blend=0.36, power=1.15)
    gain = nt.nodes.new("ShaderNodeValue"); gain.name, gain.label, gain.outputs[0].default_value = "Pulse19Gain", "Pulse19Gain", 1.0
    col = _mix(nt, "RGBA", core, (0.04, 0.62, 1.00, 1.0), (0.96, 1.00, 1.00, 1.0))
    alpha = _map_range(nt, core, 0.03, 0.44, 0.72, 1.0, "SMOOTHSTEP")
    _emissive_out(nt, alpha, col, _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _mix(nt, "FLOAT", core, 34.0, 44.0), flick), gain.outputs[0]), out)
    return mat


def _build_probe_halo_19hz(root: Any) -> bpy.types.Material:
    """Crisp pinpoint cyan-white micro-contact glow at barb tips (`Pulse19Gain`, ZERO fuzzy cotton ball)."""
    mat, nt, out = _new_mat("Mat_Taser_Probe_Halo_19Hz")
    core = _soft_fresnel(nt, blend=0.38, power=3.8)
    gain = nt.nodes.new("ShaderNodeValue"); gain.name, gain.label, gain.outputs[0].default_value = "Pulse19Gain", "Pulse19Gain", 1.0
    col = _mix(nt, "RGBA", core, (0.04, 0.56, 1.00, 1.0), (0.96, 1.00, 1.00, 1.0))
    alpha = _math(nt, "MULTIPLY", _map_range(nt, core, 0.20, 0.88, 0.0, 0.90, "SMOOTHSTEP"), gain.outputs[0], clamp=True)
    _emissive_out(nt, alpha, col, _math(nt, "MULTIPLY", _mix(nt, "FLOAT", core, 18.0, 36.0), gain.outputs[0]), out)
    return mat


def _build_nerve_pulse_19hz(root: Any) -> bpy.types.Material:
    """Deep saturated electric cyan-blue trunks (`(0.01, 0.34, 1.0)`, `Em 1.8-2.6`) + narrow 19Hz Gaussian pulse beads (`Em 11-15`)."""
    mat, nt, out = _new_mat("Mat_Taser_Nerve_Pulse_19Hz")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(_obj_vec(nt, root), sep.inputs["Vector"])
    turb = _domain_warped_noise(nt, _obj_vec(nt, root, (18.0, 18.0, 18.0)), 1.8, 0.28, 4.0, detail=5.0, rough=0.54, dist=0.80)
    phase_v = nt.nodes.new("ShaderNodeValue"); phase_v.name, phase_v.label, phase_v.outputs[0].default_value = "PulsePhase", "PulsePhase", 0.0
    z_jitter = _math(nt, "ADD", _math(nt, "ADD", _math(nt, "MULTIPLY", sep.outputs["Z"], v1=5.6), phase_v.outputs[0]), _map_range(nt, turb, 0.0, 1.0, -0.10, 0.10))
    d_norm = _math(nt, "DIVIDE", _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", _math(nt, "FRACT", z_jitter), v1=0.5)), v1=0.16)
    bell = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=_math(nt, "MULTIPLY", d_norm, d_norm), clamp=True), v1=4.0, clamp=True)
    core = _soft_fresnel(nt, blend=0.45, power=1.25)
    col_b = _mix(nt, "RGBA", _map_range(nt, bell, 0.12, 0.88, 0.0, 1.0, "SMOOTHSTEP"), (0.01, 0.34, 1.00, 1.0), (0.65, 0.96, 1.00, 1.0))
    gain = nt.nodes.new("ShaderNodeValue"); gain.name, gain.label, gain.outputs[0].default_value = "PulseGain", "PulseGain", 1.0
    alpha = _map_range(nt, _math(nt, "MULTIPLY", core, _mix(nt, "FLOAT", bell, 0.80, 1.0), clamp=True), 0.02, 0.65, 0.80, 1.0, "SMOOTHSTEP")
    base_em = _mix(nt, "FLOAT", core, 1.8, 2.5)
    em_s = _mix(nt, "FLOAT", bell, 2.2, 13.5, a_sock=base_em)
    _emissive_out(nt, alpha, col_b, _math(nt, "MULTIPLY", em_s, gain.outputs[0]), out)
    return mat


def _build_nitrogen_puff(hero: Any) -> bpy.types.Material:
    """Feathered cryogenic N2 vapor plume (`alpha <= 0.28`, boosted contrast, 100% shadow-bypassed)."""
    mat, nt, out = _new_mat("Mat_Taser_Nitrogen_Puff")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero, (70.0, 12.0, 70.0)), 3.6, 0.62, 9.0, detail=10.0, rough=0.74, dist=1.40)
    turb_s = _map_range(nt, turb, 0.30, 0.74, 0.0, 1.0, "SMOOTHSTEP")
    sep_g = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep_g.inputs["Vector"])
    axial = _math(nt, "MULTIPLY", _map_range(nt, sep_g.outputs["Y"], 0.0, 0.18, 0.28, 1.0, "SMOOTHSTEP"), _map_range(nt, sep_g.outputs["Y"], 0.38, 0.98, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    soft = _soft_fresnel(nt, blend=0.46, power=1.60)
    gain = nt.nodes.new("ShaderNodeValue"); gain.name, gain.label, gain.outputs[0].default_value = "PuffGain", "PuffGain", 1.0
    wisp = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", axial, soft, clamp=True), _map_range(nt, turb_s, 0.0, 1.0, 0.08, 1.0), clamp=True)
    alpha = _math(nt, "MULTIPLY", _map_range(nt, wisp, 0.05, 0.72, 0.0, 0.28, "SMOOTHSTEP"), gain.outputs[0], clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix(nt, "RGBA", turb_s, (0.28, 0.50, 0.70, 1.0), (0.90, 0.96, 1.00, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Emission Color" in bsdf.inputs:
        nt.links.new(_mix(nt, "RGBA", turb_s, (0.22, 0.50, 0.76, 1.0), (0.86, 0.95, 1.00, 1.0)), bsdf.inputs["Emission Color"])
        nt.links.new(_math(nt, "MULTIPLY", _mix(nt, "FLOAT", wisp, 0.0, 0.16), gain.outputs[0]), bsdf.inputs["Emission Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_scorch_smoke(root: Any) -> bpy.types.Material:
    """Ultra-wispy low-opacity (`alpha <= 0.14`) curling dark-grey scorch smoke (ZERO white cotton-worms!)."""
    mat, nt, out = _new_mat("Mat_Taser_Scorch_Smoke")
    turb = _domain_warped_noise(nt, _obj_vec(nt, root, (36.0, 36.0, 16.0)), 2.6, 0.60, 6.8, detail=8.0, rough=0.70, dist=1.50)
    turb_s = _map_range(nt, turb, 0.34, 0.80, 0.0, 1.0, "SMOOTHSTEP")
    sep_g = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep_g.inputs["Vector"])
    axial = _math(nt, "MULTIPLY", _map_range(nt, sep_g.outputs["Z"], 0.0, 0.22, 0.0, 1.0, "SMOOTHSTEP"), _map_range(nt, sep_g.outputs["Z"], 0.42, 0.98, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    soft = _soft_fresnel(nt, blend=0.46, power=2.2)
    gain = nt.nodes.new("ShaderNodeValue"); gain.name, gain.label, gain.outputs[0].default_value = "SmokeGain", "SmokeGain", 1.0
    wisp = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", axial, soft, clamp=True), _map_range(nt, turb_s, 0.0, 1.0, 0.06, 1.0), clamp=True)
    alpha = _math(nt, "MULTIPLY", _map_range(nt, wisp, 0.08, 0.78, 0.0, 0.14, "SMOOTHSTEP"), gain.outputs[0], clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix(nt, "RGBA", turb_s, (0.04, 0.045, 0.055, 1.0), (0.16, 0.17, 0.20, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.96
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.02
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_scorch_ember(root: Any) -> bpy.types.Material:
    """AgX molten amber-gold cloth-scorch ember ring right at both dart penetration holes (`Em 10-24`)."""
    mat, nt, out = _new_mat("Mat_Taser_Scorch_Ember")
    turb = _domain_warped_noise(nt, _obj_vec(nt, root, (120.0, 120.0, 120.0)), 3.2, 0.40, 8.0, detail=6.0, rough=0.62, dist=1.1)
    core = _soft_fresnel(nt, blend=0.40, power=1.8)
    gain = nt.nodes.new("ShaderNodeValue"); gain.name, gain.label, gain.outputs[0].default_value = "EmberGain", "EmberGain", 1.0
    col = _mix(nt, "RGBA", _map_range(nt, turb, 0.25, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.32, 0.008, 1.0), (1.00, 0.78, 0.14, 1.0))
    alpha = _math(nt, "MULTIPLY", _map_range(nt, core, 0.08, 0.82, 0.0, 0.92, "SMOOTHSTEP"), gain.outputs[0], clamp=True)
    _emissive_out(nt, alpha, col, _math(nt, "MULTIPLY", _mix(nt, "FLOAT", turb, 10.0, 24.0), gain.outputs[0]), out)
    return mat


def _build_xray_shell(root: Any) -> bpy.types.Material:
    """Hollow clinical Fresnel X-Ray cutaway shell (`pow(Facing, 3.8)`)."""
    mat, nt, out = _new_mat("Mat_Taser_Xray_Shell")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.48
    rim = _math(nt, "POWER", lw.outputs["Facing"], v1=3.8, clamp=True)
    x_alpha = nt.nodes.new("ShaderNodeValue"); x_alpha.name, x_alpha.label, x_alpha.outputs[0].default_value = "XrayAlpha", "XrayAlpha", 0.75
    _emissive_out(nt, _math(nt, "MULTIPLY", rim, x_alpha.outputs[0], clamp=True), _mix(nt, "RGBA", rim, COL_XRAY_EDGE, COL_XRAY_PALE), _mix(nt, "FLOAT", rim, 1.2, 3.8), out)
    return mat


def _build_heart_glow(root: Any) -> bpy.types.Material:
    """Warm red-gold rhythmic heartbeat aura contrasting frozen electric-cyan chest muscles (`HeartPulse`)."""
    mat, nt, out = _new_mat("Mat_Taser_Heart_Glow")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    rim = _math(nt, "POWER", lw.outputs["Facing"], v1=2.4, clamp=True)
    turb = _domain_warped_noise(nt, _obj_vec(nt, root, (24.0, 24.0, 24.0)), 1.6, 0.25, 3.6, detail=5.0, rough=0.55, dist=0.80)
    pulse_v = nt.nodes.new("ShaderNodeValue"); pulse_v.name, pulse_v.label, pulse_v.outputs[0].default_value = "HeartPulse", "HeartPulse", 1.0
    col = _mix(nt, "RGBA", _map_range(nt, turb, 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP"), COL_HEART_CRIMSON, COL_HEART_GOLD)
    alpha = _math(nt, "MULTIPLY", _map_range(nt, rim, 0.08, 0.88, 0.04, 0.46, "SMOOTHSTEP"), pulse_v.outputs[0], clamp=True)
    _emissive_out(nt, alpha, col, _math(nt, "MULTIPLY", _mix(nt, "FLOAT", rim, 1.2, 3.8), pulse_v.outputs[0]), out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all AgX-calibrated, 100% shadow-bypassed Taser & clinical cutaway VFX shaders."""
    hero = _pick_root(local_roots, "hero", "stage1")
    dummy = _pick_root(local_roots, "dummy", "heart", "hero", "stage1")
    return {
        "arc_50kv": _build_arc_50kv_sheath(dummy),
        "arc_50kv_core": _build_arc_50kv_core(dummy),
        "spark_penetration": _build_cloth_penetration_spark(dummy),
        "pulse_19hz": _build_pulse_19hz_sheath(dummy),
        "pulse_19hz_core": _build_pulse_19hz_core(dummy),
        "probe_halo_19hz": _build_probe_halo_19hz(dummy),
        "nerve_pulse_19hz": _build_nerve_pulse_19hz(dummy),
        "nitrogen_puff": _build_nitrogen_puff(hero),
        "scorch_smoke": _build_scorch_smoke(dummy),
        "scorch_ember": _build_scorch_ember(dummy),
        "xray_shell": _build_xray_shell(dummy),
        "heart_glow": _build_heart_glow(dummy),
    }
