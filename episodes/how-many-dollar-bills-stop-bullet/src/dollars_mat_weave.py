"""dollars_mat_weave.py — Seamless Analytical Bill-Bowing & Crisp Hair-Thin Emissive Cotton/Linen Micro-Fiber Shaders (<= 230 lines)."""
from __future__ import annotations

import math
from typing import Any

import dollars_contract as C


def _math(nt: Any, op: str, a: Any = None, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath")
    nd.operation, nd.use_clamp = op, clamp
    if a is not None:
        if isinstance(a, (int, float)):
            nd.inputs[0].default_value = float(a)
        else:
            nt.links.new(a, nd.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            nd.inputs[1].default_value = float(b)
        else:
            nt.links.new(b, nd.inputs[1])
    return nd.outputs["Value"]


def _map_range(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0, smooth: bool = True) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP" if smooth else "LINEAR"
    mr.clamp = True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, mr.inputs["Value"])
    return mr.outputs["Result"]


def wire_seamless_bill_bowing(nt: Any, vec: Any) -> tuple[Any, Any, Any, Any]:
    """Apply smooth 2D radial/Gaussian (X,Z) bill bowing tapering to 0.0 inside brick height (ZERO rectangular patch seam!).

    Returns `(warped_vec, x_warped, z_raw, bow_mask)`.
    """
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])

    v_nx = nt.nodes.new("ShaderNodeValue")
    v_nx.name = v_nx.label = "BulletNoseX"
    v_nx.outputs[0].default_value = C.STACK_X0

    v_amp = nt.nodes.new("ShaderNodeValue")
    v_amp.name = v_amp.label = "BulgeAmp"
    v_amp.outputs[0].default_value = 0.0

    # Smooth C1 radial-Gaussian falloff in Z (0.0 well inside +-0.065m brick height) & X (ahead of nose)
    dx = _math(nt, "SUBTRACT", sep.outputs["X"], v_nx.outputs[0])
    az = _math(nt, "ABSOLUTE", sep.outputs["Z"])
    wz = _map_range(nt, az, 0.002, 0.038, 1.0, 0.0, smooth=True)
    wx_hi = _map_range(nt, dx, 0.002, 0.032, 1.0, 0.0, smooth=True)
    wx_lo = _map_range(nt, dx, -0.004, 0.003, 0.0, 1.0, smooth=True)
    # Only bow on cutaway face (Y near Y_CUT, fading cleanly toward rear +Y)
    wy = _map_range(nt, sep.outputs["Y"], C.Y_CUT + 0.002, C.Y_CUT + 0.045, 1.0, 0.0, smooth=True)

    m_xz = _math(nt, "MULTIPLY", wz, _math(nt, "MULTIPLY", wx_hi, wx_lo))
    bow_mask = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", m_xz, wy), v_amp.outputs[0], clamp=True)

    # Subtle curved X warp: bills bow smoothly forward (+X) around the bullet nose
    shift = _math(nt, "MULTIPLY", bow_mask, 0.0088)
    x_warped = _math(nt, "SUBTRACT", sep.outputs["X"], shift)

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(x_warped, comb.inputs["X"])
    nt.links.new(sep.outputs["Y"], comb.inputs["Y"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Z"])
    return comb.outputs["Vector"], x_warped, sep.outputs["Z"], bow_mask


def _hair_thin_filament_layer(
    nt: Any, vec_in: Any, rot_y_deg: float, scale_xyz: tuple[float, float, float],
    wave_scale: float, dist: float, detail: float, lo: float, hi: float,
    breakup_scale: float = 26.0, breakup_lo: float = 0.34, breakup_hi: float = 0.68, breakup_floor: float = 0.0,
) -> Any:
    """Razor-thin filament strand mask (`~3–5%` area per layer) with natural finite-fiber length breakup."""
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, math.radians(rot_y_deg), 0.0)
    mp.inputs["Scale"].default_value = scale_xyz
    nt.links.new(vec_in, mp.inputs["Vector"])

    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value = float(wave_scale)
    wv.inputs["Distortion"].default_value = float(dist)
    wv.inputs["Detail"].default_value = float(detail)
    wv.inputs["Detail Scale"].default_value = 1.65
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    strand = _map_range(nt, wv.outputs["Fac"], lo, hi, 0.0, 1.0, smooth=True)

    # Organic finite-length fiber breakup so filaments start, weave, and taper instead of wallpaper stripes
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = float(breakup_scale)
    ns.inputs["Detail"].default_value = 3.5
    ns.inputs["Roughness"].default_value = 0.58
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    mod = _map_range(nt, ns.outputs["Fac"], breakup_lo, breakup_hi, breakup_floor, 1.0, smooth=True)
    return _math(nt, "MULTIPLY", strand, mod, clamp=True)


def wire_organic_cotton_linen_emission(
    nt: Any, warped_vec: Any, raw_vec: Any, bsdf: Any,
    cot_keys: list[tuple[int, float]], cot_scan: list[tuple[int, float]],
    lin_keys: list[tuple[int, float]], lin_scan: list[tuple[int, float]],
    keyframe_fn: Any, mat: Any,
) -> None:
    """Hair-thin diegetic glowing micro-fibers: Cotton 75% (f=415 curly cyan Em=4.5) vs Linen 25% (f=515 straight amber-gold Em=4.8)."""
    # Domain warp for organic curly cotton fibers (breaks macro grid periodicity completely)
    w_ns = nt.nodes.new("ShaderNodeTexNoise")
    w_ns.inputs["Scale"].default_value, w_ns.inputs["Detail"].default_value, w_ns.inputs["Roughness"].default_value = 46.0, 4.0, 0.62
    nt.links.new(warped_vec, w_ns.inputs["Vector"])
    w_sub = nt.nodes.new("ShaderNodeVectorMath")
    w_sub.operation, w_sub.inputs[1].default_value = "SUBTRACT", (0.5, 0.5, 0.5)
    nt.links.new(w_ns.outputs["Color"], w_sub.inputs[0])
    w_scl = nt.nodes.new("ShaderNodeVectorMath")
    w_scl.operation, w_scl.inputs["Scale"].default_value = "SCALE", 0.0065
    nt.links.new(w_sub.outputs["Vector"], w_scl.inputs[0])
    w_add = nt.nodes.new("ShaderNodeVectorMath")
    w_add.operation = "ADD"
    nt.links.new(warped_vec, w_add.inputs[0])
    nt.links.new(w_scl.outputs["Vector"], w_add.inputs[1])
    curly_v = w_add.outputs["Vector"]

    # Gate strictly to cutaway front face (Y near Y_CUT, inside bill height) so exterior/top never glow or dim
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw_vec, sep.inputs["Vector"])
    gate_y = _map_range(nt, sep.outputs["Y"], C.Y_CUT + 0.0025, C.Y_CUT + 0.010, 1.0, 0.0, smooth=True)
    gate_z = _map_range(nt, _math(nt, "ABSOLUTE", sep.outputs["Z"]), C.BILL_HALF_H - 0.003, C.BILL_HALF_H - 0.0005, 1.0, 0.0, smooth=True)
    face_gate = _math(nt, "MULTIPLY", gate_y, gate_z)

    # Extra local compression warp around bullet nose so straight Linen fibers visibly bow & tense around impact wave
    v_nx = nt.nodes.get("BulletNoseX")
    v_amp = nt.nodes.get("BulgeAmp")
    linen_vec = warped_vec
    if v_nx is not None and v_amp is not None:
        sep_w = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(warped_vec, sep_w.inputs["Vector"])
        dx_l = _math(nt, "SUBTRACT", sep.outputs["X"], v_nx.outputs[0])
        az_l = _math(nt, "ABSOLUTE", sep.outputs["Z"])
        l_wz = _map_range(nt, az_l, 0.004, 0.052, 1.0, 0.0, smooth=True)
        l_wx = _math(nt, "MULTIPLY", _map_range(nt, dx_l, -0.010, 0.006, 0.0, 1.0), _map_range(nt, dx_l, 0.004, 0.062, 1.0, 0.0))
        l_bow = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", l_wz, l_wx), v_amp.outputs[0], clamp=True)
        x_lin = _math(nt, "SUBTRACT", sep_w.outputs["X"], _math(nt, "MULTIPLY", l_bow, 0.011))
        comb_l = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(x_lin, comb_l.inputs["X"])
        nt.links.new(sep_w.outputs["Y"], comb_l.inputs["Y"])
        nt.links.new(sep_w.outputs["Z"], comb_l.inputs["Z"])
        linen_vec = comb_l.outputs["Vector"]

    # 75% Cotton (f=415): crisp hair-thin curly/wavy tangled filaments (~11-14% lit area -> electric cyan/ivory glow!)
    c_a = _hair_thin_filament_layer(nt, curly_v,  18.0, (1.0, 1.0, 1.15), 36.0, 7.6, 3.5, 0.948, 0.994, 28.0, 0.36, 0.68, 0.0)
    c_b = _hair_thin_filament_layer(nt, curly_v, -34.0, (1.15, 1.0, 1.0), 44.0, 8.8, 3.5, 0.952, 0.994, 32.0, 0.38, 0.70, 0.0)
    c_c = _hair_thin_filament_layer(nt, curly_v,  72.0, (1.0, 1.0, 1.05), 54.0, 6.8, 3.0, 0.958, 0.995, 36.0, 0.40, 0.72, 0.0)
    c_pat = _math(nt, "MAXIMUM", _math(nt, "MAXIMUM", c_a, c_b, clamp=True), c_c, clamp=True)

    # 25% Linen (f=515): razor-thin straight high-tensile cross-hatched flax strands (~9-12% lit area -> warm amber-gold glow!)
    l_a = _hair_thin_filament_layer(nt, linen_vec,  52.0, (1.0, 1.0, 1.0), 42.0, 0.38, 2.0, 0.962, 0.996, 22.0, 0.32, 0.70, 0.12)
    l_b = _hair_thin_filament_layer(nt, linen_vec, -52.0, (1.0, 1.0, 1.0), 44.0, 0.38, 2.0, 0.962, 0.996, 24.0, 0.32, 0.70, 0.12)
    l_c = _hair_thin_filament_layer(nt, linen_vec,   7.0, (1.0, 1.0, 1.0), 52.0, 0.30, 2.0, 0.970, 0.997, 26.0, 0.42, 0.74, 0.00)
    l_pat = _math(nt, "MAXIMUM", _math(nt, "MAXIMUM", l_a, l_b, clamp=True), l_c, clamp=True)

    def _make_pulse(pat_sock: Any, val_name: str, amp: float) -> tuple[Any, Any]:
        v_g = nt.nodes.new("ShaderNodeValue")
        v_g.name = v_g.label = val_name
        v_g.outputs[0].default_value = 0.0
        v_s = nt.nodes.new("ShaderNodeValue")
        v_s.name = v_s.label = f"{val_name}_ScanX"
        v_s.outputs[0].default_value = C.STACK_CX
        adx = _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", sep.outputs["X"], v_s.outputs[0]))
        band = _map_range(nt, adx, 0.0, 0.155, 1.0, 0.84, smooth=True)
        w = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", pat_sock, band), face_gate)
        return _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", w, v_g.outputs[0]), amp), v_g.outputs[0]

    c_str, vc_sock = _make_pulse(c_pat, "Glow_Cotton75", 4.50)
    l_str, vl_sock = _make_pulse(l_pat, "Glow_Linen25", 4.80)
    tot_str = _math(nt, "ADD", c_str, l_str)
    l_ratio = _math(nt, "DIVIDE", l_str, _math(nt, "ADD", tot_str, 1e-4), clamp=True)

    # High-contrast dark bill-edge base ONLY during active Cotton/Linen pulse on cutaway face so hair-thin filaments POP!
    if bsdf.inputs["Base Color"].is_linked:
        prev_col = bsdf.inputs["Base Color"].links[0].from_socket
        pulse_env = _math(nt, "MULTIPLY", _math(nt, "MAXIMUM", vc_sock, vl_sock, clamp=True), face_gate, clamp=True)
        dim_fac = _math(nt, "MULTIPLY", pulse_env, 0.78, clamp=True)
        dim_m = nt.nodes.new("ShaderNodeMix")
        dim_m.data_type, dim_m.clamp_factor = "RGBA", True
        dim_m.inputs[7].default_value = (0.022, 0.036, 0.028, 1.0)
        nt.links.new(dim_fac, dim_m.inputs[0])
        nt.links.new(prev_col, dim_m.inputs[6])
        nt.links.new(dim_m.outputs[2], bsdf.inputs["Base Color"])

    col_m = nt.nodes.new("ShaderNodeMix")
    col_m.data_type, col_m.clamp_factor = "RGBA", True
    col_m.inputs[6].default_value = (0.35, 0.92, 1.00, 1.0)  # Electric cool-cyan / ivory 75% cotton filaments
    col_m.inputs[7].default_value = (1.00, 0.54, 0.04, 1.0)  # Vivid warm-amber/gold 25% high-tensile linen strands
    nt.links.new(l_ratio, col_m.inputs[0])
    nt.links.new(col_m.outputs[2], bsdf.inputs["Emission Color"])
    nt.links.new(tot_str, bsdf.inputs["Emission Strength"])

    keyframe_fn(mat, "Glow_Cotton75", cot_keys)
    keyframe_fn(mat, "Glow_Cotton75_ScanX", cot_scan)
    keyframe_fn(mat, "Glow_Linen25", lin_keys)
    keyframe_fn(mat, "Glow_Linen25_ScanX", lin_scan)
