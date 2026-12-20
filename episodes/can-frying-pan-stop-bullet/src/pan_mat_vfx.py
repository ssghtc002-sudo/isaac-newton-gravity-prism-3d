"""pan_mat_vfx.py — V4 Local-Space AgX VFX Shaders: Animated Cracks, Cooling Rim, Sparks, Flash & Slipstream (<= 220 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]
import pan_contract as C


def _new_mat(name: str, principled: bool = True) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled:
        return mat, nt, None, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _obj_vec(nt: Any, root: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None:
        tc.object = root
    if scale == (1.0, 1.0, 1.0):
        return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any) -> Any:
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.clamp_factor = dtype, True
    if hasattr(fac, "bl_idname"):
        nt.links.new(fac, mx.inputs[0])
    else:
        mx.inputs[0].default_value = float(fac)
    i_a, i_b, o_idx = (6, 7, 2) if dtype == "RGBA" else (2, 3, 0)
    for idx, val in ((i_a, a), (i_b, b)):
        if hasattr(val, "bl_idname"):
            nt.links.new(val, mx.inputs[idx])
        else:
            mx.inputs[idx].default_value = val
    return mx.outputs[o_idx]


def _math(nt: Any, op: str, a: Any, b: Any | None = None, clamp: bool = False) -> Any:
    n = nt.nodes.new("ShaderNodeMath")
    n.operation, n.use_clamp = op, clamp
    if hasattr(a, "bl_idname"):
        nt.links.new(a, n.inputs[0])
    else:
        n.inputs[0].default_value = float(a)
    if b is not None:
        if hasattr(b, "bl_idname"):
            nt.links.new(b, n.inputs[1])
        else:
            n.inputs[1].default_value = float(b)
    return n.outputs["Value"]


def _map_range(nt: Any, src: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = f0, f1
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = t0, t1
    nt.links.new(src, mr.inputs["Value"])
    return mr.outputs["Result"]


def _noise(nt: Any, vec: Any, scale: float, detail: float = 7.0, rough: float = 0.65, dist: float = 0.0) -> Any:
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, detail, rough
    if "Distortion" in n.inputs:
        n.inputs["Distortion"].default_value = dist
    nt.links.new(vec, n.inputs["Vector"])
    return n.outputs["Fac"]


def _shadow_bypass(nt: Any, shader_sock: Any, out: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(shader_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])


def _keyframe_val(mat: Any, node_name: str, keys: tuple[tuple[int, float], ...]) -> None:
    nd = mat.node_tree.nodes.get(node_name)
    if nd is None:
        return
    for fr, val in keys:
        nd.outputs[0].default_value = float(val)
        nd.outputs[0].keyframe_insert("default_value", frame=int(fr))


def _build_stress_vein(pan_root: Any) -> Any:
    """Razor-thin saturated AgX molten amber-orange fracture veins (`(1.0,0.28,0.004)->(1.0,0.62,0.025)`, `10..14`)."""
    mat, nt, _, out = _new_mat("Mat_Brittle_Stress_Vein", principled=False)
    vec = _obj_vec(nt, pan_root)
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "CrackProg"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])

    v_front, v_int = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
    v_front.name = v_front.label = "CrackFront"
    v_int.name = v_int.label = "VeinIntensity"
    v_front.outputs[0].default_value, v_int.outputs[0].default_value = 0.0, 1.0

    # Progressive crack front reveal + razor-thin cross-section spine falloff (`CrackProg.Y`)
    delta = _math(nt, "SUBTRACT", v_front.outputs[0], sep.outputs["X"])
    reveal = _map_range(nt, delta, -0.006, 0.045, 0.0, 1.0, "SMOOTHSTEP")
    tip_dist = _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", delta, 0.026))
    tip_hot = _map_range(nt, tip_dist, 0.0, 0.11, 1.0, 0.0, "SMOOTHSTEP")
    cross_d = _math(nt, "MULTIPLY", _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", sep.outputs["Y"], 0.5)), 2.0, True)
    spine = _map_range(nt, cross_d, 0.42, 0.96, 1.0, 0.0, "SMOOTHSTEP")

    n_fine = _noise(nt, vec, 320.0, detail=7.0, rough=0.74, dist=0.40)
    n_brk = _noise(nt, vec, 115.0, detail=5.0, rough=0.66, dist=0.25)
    spark_hot = _map_range(nt, _math(nt, "MULTIPLY", n_fine, n_brk), 0.24, 0.56, 0.0, 0.55, "SMOOTHSTEP")
    hot_fac = _math(nt, "MAXIMUM", _math(nt, "MULTIPLY", tip_hot, 0.94, True), spark_hot, True)

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(_mix(nt, "RGBA", hot_fac, (1.0, 0.28, 0.004, 1.0), (1.0, 0.62, 0.025, 1.0)), em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", v_int.outputs[0], _map_range(nt, hot_fac, 0.0, 1.0, 10.0, 14.0)), em.inputs["Strength"])

    dark_lip = nt.nodes.new("ShaderNodeBsdfDiffuse")
    dark_lip.inputs["Color"].default_value = (0.004, 0.004, 0.005, 1.0)
    mx_edge = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(spine, mx_edge.inputs["Fac"])
    nt.links.new(dark_lip.outputs["BSDF"], mx_edge.inputs[1])
    nt.links.new(em.outputs["Emission"], mx_edge.inputs[2])

    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(reveal, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(mx_edge.outputs["Shader"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)

    f_frames = (1, 384, 385, 415, 445, 465, 505, 540, 565, 595, 612, 613, C.TOTAL_FRAMES)
    _keyframe_val(mat, "CrackFront", tuple((fr, C.crack_front_progress(fr)) for fr in f_frames))
    _keyframe_val(mat, "VeinIntensity", tuple((fr, C.stress_vein_progress(fr)) for fr in f_frames))
    return mat


def _build_crack_groove(pan_root: Any) -> Any:
    """Thin recessed dark fissure shadow/AO border (`linear 0.004`) flanking every brittle fracture crack."""
    mat, nt, _, out = _new_mat("Mat_Crack_DarkGroove", principled=False)
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "CrackProg"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])

    v_front = nt.nodes.new("ShaderNodeValue")
    v_front.name = v_front.label = "CrackFront"
    v_front.outputs[0].default_value = 0.0

    delta = _math(nt, "SUBTRACT", v_front.outputs[0], sep.outputs["X"])
    reveal = _map_range(nt, delta, -0.004, 0.042, 0.0, 1.0, "SMOOTHSTEP")
    cross_d = _math(nt, "MULTIPLY", _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", sep.outputs["Y"], 0.5)), 2.0, True)
    edge_a = _map_range(nt, cross_d, 0.45, 1.0, 0.92, 0.0, "SMOOTHSTEP")
    n_jit = _map_range(nt, _noise(nt, _obj_vec(nt, pan_root), 340.0, detail=5.0), 0.20, 0.78, 0.65, 1.0, "SMOOTHSTEP")
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", reveal, edge_a, True), n_jit, True)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.004, 0.004, 0.005, 1.0)
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.15, 0.94
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)

    f_frames = (1, 384, 385, 415, 445, 465, 505, 540, 565, 595, 612, 613, C.TOTAL_FRAMES)
    _keyframe_val(mat, "CrackFront", tuple((fr, C.crack_front_progress(fr)) for fr in f_frames))
    return mat


def _build_hot_sheared_rim(pan_root: Any) -> Any:
    """Dark charred iron sheared bevel (`0.025..0.045, Met 0.88, Rough 0.36`) w/ patchy amber embers cooling to `0.0` by f=900."""
    mat, nt, bsdf, _ = _new_mat("Mat_Hot_Sheared_Rim")
    vec = _obj_vec(nt, pan_root)
    n_hot = _noise(nt, vec, 260.0, detail=7.0, rough=0.74, dist=0.45)
    n_patch = _noise(nt, vec, 85.0, detail=5.0, rough=0.64)
    hot_mask = _map_range(nt, _math(nt, "MULTIPLY", n_hot, n_patch), 0.16, 0.54, 0.0, 1.0, "SMOOTHSTEP")

    v_glow = nt.nodes.new("ShaderNodeValue")
    v_glow.name = v_glow.label = "RimGlowStrength"
    v_glow.outputs[0].default_value = 0.0

    # Dark charred cast-iron base (`0.025..0.045`, Metallic 0.88, Roughness ~0.36) — ZERO chalky/pale ceramic faces!
    nt.links.new(_mix(nt, "RGBA", n_hot, (0.025, 0.024, 0.026, 1.0), (0.045, 0.044, 0.048, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.88
    nt.links.new(_map_range(nt, n_hot, 0.2, 0.8, 0.33, 0.39), bsdf.inputs["Roughness"])

    em_c = _mix(nt, "RGBA", hot_mask, (1.0, 0.28, 0.006, 1.0), (1.0, 0.44, 0.014, 1.0))
    nt.links.new(em_c, bsdf.inputs["Emission Color"])
    nt.links.new(_math(nt, "MULTIPLY", v_glow.outputs[0], _map_range(nt, hot_mask, 0.0, 1.0, 0.0, 10.5)), bsdf.inputs["Emission Strength"])

    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.56, 0.00036
    nt.links.new(n_hot, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    keys = tuple((fr, C.rim_glow_intensity(fr)) for fr in (1, 610, 613, 624, 626, 650, 690, 740, 790, 860, 900, 930, C.TOTAL_FRAMES))
    _keyframe_val(mat, "RimGlowStrength", keys)
    return mat


def _build_spark_and_flash(spall_root: Any) -> dict[str, Any]:
    """Incandescent AgX amber-gold sparks + noise-feathered impact core flash + dark feathered metallic dimple."""
    out: dict[str, Any] = {}
    m_sp, nt, _, o_sp = _new_mat("Mat_Sparks_Molten", principled=False)
    n_sp = _noise(nt, _obj_vec(nt, spall_root), 140.0, detail=4.0)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(_mix(nt, "RGBA", n_sp, (1.0, 0.38, 0.008, 1.0), (1.0, 0.72, 0.038, 1.0)), em.inputs["Color"])
    nt.links.new(_map_range(nt, n_sp, 0.2, 0.8, 11.5, 15.5), em.inputs["Strength"])
    _shadow_bypass(nt, em.outputs["Emission"], o_sp)
    out["spark_molten"] = m_sp

    # Organic feathered radial molten amber-gold core spark flash (radial dist x high-freq noise, ZERO circular edge!)
    m_fl, nt, _, o_fl = _new_mat("Mat_Impact_CoreFlash", principled=False)
    vec_fl = _obj_vec(nt, spall_root)
    vm_d = nt.nodes.new("ShaderNodeVectorMath")
    vm_d.operation = "DISTANCE"
    vm_d.inputs[1].default_value = (-0.0018, 0.0, 0.0)
    nt.links.new(vec_fl, vm_d.inputs[0])
    rad_a = _map_range(nt, vm_d.outputs["Value"], 0.0014, 0.0092, 1.0, 0.0, "SMOOTHSTEP")
    n_fl = _map_range(nt, _noise(nt, vec_fl, 380.0, detail=7.0, rough=0.74, dist=0.85), 0.24, 0.76, 0.0, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    face_a = _math(nt, "POWER", _math(nt, "SUBTRACT", 1.0, _math(nt, "MAXIMUM", lw.outputs["Facing"], 0.0), True), 1.8, True)
    v_fa = nt.nodes.new("ShaderNodeValue")
    v_fa.name = v_fa.label = "FlashAlpha"
    v_fa.outputs[0].default_value = 0.0
    a_fl = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", rad_a, n_fl, True), face_a, True), v_fa.outputs[0], True)
    em_f = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(_mix(nt, "RGBA", rad_a, (1.0, 0.42, 0.012, 1.0), (1.0, 0.58, 0.022, 1.0)), em_f.inputs["Color"])
    em_f.inputs["Strength"].default_value = 13.5
    tr_f, mx_f = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a_fl, mx_f.inputs["Fac"])
    nt.links.new(tr_f.outputs["BSDF"], mx_f.inputs[1])
    nt.links.new(em_f.outputs["Emission"], mx_f.inputs[2])
    _shadow_bypass(nt, mx_f.outputs["Shader"], o_fl)
    _keyframe_val(m_fl, "FlashAlpha", ((1, 0.0), (349, 0.0), (350, 0.95), (354, 0.90), (362, 0.34), (368, 0.0)))
    out["impact_flash"] = m_fl

    # Irregular dark hammered metallic dimple matching dark cast iron (0.035..0.060, Met 0.90, noise-feathered perimeter!)
    m_dm, nt, _, o_dm = _new_mat("Mat_Impact_MicroDimple", principled=False)
    vec_dm = _obj_vec(nt, spall_root)
    vm_dm = nt.nodes.new("ShaderNodeVectorMath")
    vm_dm.operation = "LENGTH"
    nt.links.new(vec_dm, vm_dm.inputs[0])
    n_edge = _noise(nt, vec_dm, 320.0, detail=6.0, rough=0.72, dist=0.65)
    r_jit = _math(nt, "ADD", vm_dm.outputs["Value"], _map_range(nt, n_edge, 0.0, 1.0, -0.0020, 0.0020))
    dm_a = _map_range(nt, r_jit, 0.0046, 0.0086, 1.0, 0.0, "SMOOTHSTEP")
    n_gr = _noise(nt, vec_dm, 520.0, detail=8.0, rough=0.76)
    bsdf_dm = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix(nt, "RGBA", n_gr, (0.035, 0.036, 0.040, 1.0), (0.058, 0.060, 0.064, 1.0)), bsdf_dm.inputs["Base Color"])
    bsdf_dm.inputs["Metallic"].default_value = 0.90
    nt.links.new(_map_range(nt, n_gr, 0.2, 0.8, 0.34, 0.44), bsdf_dm.inputs["Roughness"])
    bp_dm = nt.nodes.new("ShaderNodeBump")
    bp_dm.inputs["Strength"].default_value, bp_dm.inputs["Distance"].default_value = 0.62, 0.00032
    nt.links.new(n_gr, bp_dm.inputs["Height"])
    nt.links.new(bp_dm.outputs["Normal"], bsdf_dm.inputs["Normal"])
    tr_d, mx_d = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(dm_a, mx_d.inputs["Fac"])
    nt.links.new(tr_d.outputs["BSDF"], mx_d.inputs[1])
    nt.links.new(bsdf_dm.outputs["BSDF"], mx_d.inputs[2])
    _shadow_bypass(nt, mx_d.outputs["Shader"], o_dm)
    out["impact_scuff"] = m_dm
    return out


def _build_air_fx(bullet_root: Any, spall_root: Any) -> dict[str, Any]:
    """Supersonic bullet air-slipstream wisps (`alpha <= 0.11`, shadow-bypassed) + whisper-thin rear shock ripple."""
    out: dict[str, Any] = {}
    m_sl, nt, _, o_sl = _new_mat("Mat_Supersonic_Slipstream", principled=False)
    vec_b = _obj_vec(nt, bullet_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec_b, sep.inputs["Vector"])
    fade_in = _map_range(nt, sep.outputs["X"], -0.022, -0.005, 1.0, 0.0, "SMOOTHSTEP")
    fade_out = _map_range(nt, sep.outputs["X"], -0.155, -0.036, 0.0, 1.0, "SMOOTHSTEP")
    axial = _math(nt, "MULTIPLY", fade_in, fade_out, True)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    fres = _math(nt, "POWER", _math(nt, "MAXIMUM", lw.outputs["Facing"], 0.0), 2.5, True)
    streaks = _map_range(nt, _noise(nt, _obj_vec(nt, bullet_root, (5.0, 44.0, 44.0)), 2.2, detail=5.0, rough=0.58, dist=0.25), 0.30, 0.78, 0.0, 1.0, "SMOOTHSTEP")

    v_sl = nt.nodes.new("ShaderNodeValue")
    v_sl.name = v_sl.label = "SlipstreamAlpha"
    v_sl.outputs[0].default_value = 0.11
    a_sl = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", fres, axial, True), streaks, True), v_sl.outputs[0], True)
    em_sl = nt.nodes.new("ShaderNodeEmission")
    em_sl.inputs["Color"].default_value, em_sl.inputs["Strength"].default_value = (0.86, 0.95, 1.00, 1.0), 1.85
    tr_sl, mx_sl = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a_sl, mx_sl.inputs["Fac"])
    nt.links.new(tr_sl.outputs["BSDF"], mx_sl.inputs[1])
    nt.links.new(em_sl.outputs["Emission"], mx_sl.inputs[2])
    _shadow_bypass(nt, mx_sl.outputs["Shader"], o_sl)
    _keyframe_val(m_sl, "SlipstreamAlpha", ((1, 0.11), (78, 0.11), (79, 0.075), (344, 0.06), (349, 0.0)))
    out["supersonic_slipstream"] = m_sl

    # Ultra-delicate rear-only shock ripple (alpha <= 0.075, shadow bypassed)
    m_sw, nt, _, o_sw = _new_mat("Mat_Shockwave_Ring", principled=False)
    lw2 = nt.nodes.new("ShaderNodeLayerWeight")
    lw2.inputs["Blend"].default_value = 0.42
    fres2 = _math(nt, "POWER", _math(nt, "MAXIMUM", lw2.outputs["Facing"], 0.0), 3.4, True)
    n_sw = _map_range(nt, _noise(nt, _obj_vec(nt, spall_root), 34.0, detail=5.0, rough=0.62, dist=0.35), 0.28, 0.78, 0.25, 1.0, "SMOOTHSTEP")
    a_sw = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", fres2, n_sw, True), 0.075, True)
    em_sw = nt.nodes.new("ShaderNodeEmission")
    em_sw.inputs["Color"].default_value, em_sw.inputs["Strength"].default_value = (0.90, 0.95, 1.00, 1.0), 1.6
    tr_sw, mx_sw = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a_sw, mx_sw.inputs["Fac"])
    nt.links.new(tr_sw.outputs["BSDF"], mx_sw.inputs[1])
    nt.links.new(em_sw.outputs["Emission"], mx_sw.inputs[2])
    _shadow_bypass(nt, mx_sw.outputs["Shader"], o_sw)
    out["shockwave_ring"] = m_sw
    return out


def build_vfx_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble all V5 local-space AgX VFX materials."""
    mats: dict[str, Any] = {
        "stress_vein": _build_stress_vein(local_roots["pan"]),
        "crack_groove": _build_crack_groove(local_roots["pan"]),
        "hot_sheared_rim": _build_hot_sheared_rim(local_roots["pan"]),
    }
    mats.update(_build_spark_and_flash(local_roots["spall"]))
    mats.update(_build_air_fx(local_roots["bullet"], local_roots["spall"]))
    return mats
