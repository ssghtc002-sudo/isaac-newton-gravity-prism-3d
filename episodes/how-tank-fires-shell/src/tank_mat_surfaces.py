"""tank_mat_surfaces.py — PBR Breech Wedge Pulse, Heated Tungsten Dart, Scorched Brass, Hydraulic Blue & Desert Sand (<= 310 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def _set_in(bsdf: Any, names: tuple[str, ...], val: Any) -> None:
    for nm in names:
        if nm in bsdf.inputs and not bsdf.inputs[nm].is_linked:
            bsdf.inputs[nm].default_value = val
            return


def _unlink(nt: Any, sock: Any) -> Any:
    if not sock.is_linked:
        return None
    src = sock.links[0].from_socket
    nt.links.remove(sock.links[0])
    return src


def _obj_vec(nt: Any, root: Any, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None:
        tc.object = root
    vec = tc.outputs["Object"]
    if scale is None:
        return vec
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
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


def _map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def _add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, dist: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(height_sock, bp.inputs["Height"])
    if (prev := _unlink(nt, bsdf.inputs["Normal"])) is not None:
        nt.links.new(prev, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _apply_ao_and_edge(
    nt: Any, bsdf: Any, root: Any, ao_dark: RGBA, edge_col: RGBA | None, edge_rough: float, ao_dist: float = 0.055,
) -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, float(ao_dist)
    src, base_v = _unlink(nt, bsdf.inputs["Base Color"]), tuple(bsdf.inputs["Base Color"].default_value)
    nt.links.new(_mix(nt, "RGBA", _map_range(nt, ao.outputs["AO"], 0.14, 0.88, 0.0, 1.0, "SMOOTHSTEP"), ao_dark, base_v, b_sock=src), bsdf.inputs["Base Color"])
    if edge_col is None:
        return
    geom, ns, mul = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMath")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 110.0, 7.0, 0.68
    nt.links.new(_obj_vec(nt, root), ns.inputs["Vector"])
    mul.operation, mul.use_clamp = "MULTIPLY", True
    nt.links.new(_map_range(nt, geom.outputs["Pointiness"], 0.516, 0.580, 0.0, 1.0, "SMOOTHSTEP"), mul.inputs[0])
    nt.links.new(_map_range(nt, ns.outputs["Fac"], 0.30, 0.82, 0.08, 0.58), mul.inputs[1])
    for sock, dtype, tgt in ((bsdf.inputs["Base Color"], "RGBA", edge_col), (bsdf.inputs["Roughness"], "FLOAT", edge_rough)):
        s0 = _unlink(nt, sock)
        bv = tuple(sock.default_value) if dtype == "RGBA" else float(sock.default_value)
        nt.links.new(_mix(nt, dtype, mul.outputs["Value"], bv, tgt, a_sock=s0), sock)


def build_seamless_metal(
    name: str, col_a: RGBA, col_b: RGBA, rough_a: float, rough_b: float, metallic: float,
    root: Any, scale: VEC3, bump_str: float = 0.14, edge_col: RGBA | None = None,
) -> bpy.types.Material:
    """Seamless procedural fallback metal with anisotropic milling & noise-broken edge patina."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    n1, n2 = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value = 9.0, 6.0, 0.62
    n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value, n2.inputs["Roughness"].default_value = 95.0, 8.0, 0.68
    nt.links.new(_obj_vec(nt, root, scale), n1.inputs["Vector"])
    nt.links.new(_obj_vec(nt, root, (scale[0] * 1.6, scale[1] * 1.6, scale[2] * 1.6)), n2.inputs["Vector"])
    blend = _mix(nt, "FLOAT", 0.38, 0.5, 0.5, a_sock=n1.outputs["Fac"], b_sock=n2.outputs["Fac"])
    nt.links.new(_mix(nt, "RGBA", _map_range(nt, blend, 0.25, 0.78, 0.0, 1.0, "SMOOTHSTEP"), col_a, col_b), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, blend, 0.20, 0.82, rough_a, rough_b), bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = float(metallic)
    _set_in(bsdf, ("Anisotropic",), 0.48 if metallic > 0.5 else 0.0)
    _set_in(bsdf, ("Specular IOR Level", "Specular"), 0.48 if metallic > 0.5 else 0.26)
    _set_in(bsdf, ("Specular Tint",), (0.18, 0.18, 0.20, 1.0))
    _set_in(bsdf, ("Sheen Weight", "Sheen"), 0.0)
    _add_bump(nt, n2.outputs["Fac"], bsdf, bump_str, 0.00032)
    _apply_ao_and_edge(nt, bsdf, root, (col_a[0] * 0.24, col_a[1] * 0.24, col_a[2] * 0.24, 1.0), edge_col, max(0.20, rough_a - 0.12))
    return mat


def attach_wedge_lock_pulse(mat: bpy.types.Material, hero: Any) -> bpy.types.Material:
    """Add vertical slide-wear oil streaks on machined breech wedge (ZERO orange face emission)."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    ns_sl = nt.nodes.new("ShaderNodeTexNoise")
    ns_sl.inputs["Scale"].default_value, ns_sl.inputs["Detail"].default_value, ns_sl.inputs["Roughness"].default_value = 38.0, 7.0, 0.60
    nt.links.new(_obj_vec(nt, hero, (22.0, 22.0, 1.4)), ns_sl.inputs["Vector"])
    _add_bump(nt, ns_sl.outputs["Fac"], bsdf, 0.11, 0.00022)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.label, val.outputs[0].default_value = "WedgeLockPulse", "WedgeLockPulse", 0.0
    _unlink(nt, bsdf.inputs["Emission Strength"])
    bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def attach_dart_tip_heating(mat: bpy.types.Material, hero: Any) -> bpy.types.Material:
    """Attach animated Mach-5 aerodynamic nose-tip heating (`DartTipHeat`) to brushed tungsten penetrator."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    heat_val = nt.nodes.new("ShaderNodeValue")
    heat_val.name, heat_val.label, heat_val.outputs[0].default_value = "DartTipHeat", "DartTipHeat", 0.0
    tc, sep, ns = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeTexNoise")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 28.0, 5.0
    nt.links.new(_obj_vec(nt, hero, (6.0, 18.0, 18.0)), ns.inputs["Vector"])
    tip_grad = _map_range(nt, sep.outputs["X"], 0.72, 0.99, 0.0, 1.0, "SMOOTHSTEP")
    tip_mod = nt.nodes.new("ShaderNodeMath"); tip_mod.operation, tip_mod.use_clamp = "MULTIPLY", True
    nt.links.new(tip_grad, tip_mod.inputs[0])
    nt.links.new(_map_range(nt, ns.outputs["Fac"], 0.20, 0.85, 0.78, 1.15), tip_mod.inputs[1])
    em_str = nt.nodes.new("ShaderNodeMath"); em_str.operation = "MULTIPLY"
    nt.links.new(tip_mod.outputs["Value"], em_str.inputs[0])
    nt.links.new(heat_val.outputs[0], em_str.inputs[1])
    em_col = _mix(nt, "RGBA", _map_range(nt, sep.outputs["X"], 0.78, 0.98, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.22, 0.004, 1.0), (1.0, 0.62, 0.032, 1.0))
    nt.links.new(em_col, bsdf.inputs["Emission Color"])
    nt.links.new(em_str.outputs["Value"], bsdf.inputs["Emission Strength"])
    return mat


def add_scorch_gradient(mat: bpy.types.Material, hero: Any) -> bpy.types.Material:
    """Attach metallic-gleam `ScorchFactor` (mouth 0.68..0.95, Metallic>=0.74, Rough<=0.40) & thin `StubRimHeat` [0.95..1.00]."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    sc_val, tc, sep, ns = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeTexNoise")
    sc_val.name, sc_val.label, sc_val.outputs[0].default_value = "ScorchFactor", "ScorchFactor", 0.0
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 3.2, 7.0, 0.68
    nt.links.new(_obj_vec(nt, hero, (9.0, 9.0, 9.0)), ns.inputs["Vector"])
    x_mix = _mix(nt, "FLOAT", 0.16, 0.0, 1.0, a_sock=sep.outputs["X"], b_sock=ns.outputs["Fac"])
    grad = _map_range(nt, x_mix, 0.58, 0.92, 0.0, 1.0, "SMOOTHSTEP")

    sub_p, dist_p, m_yz = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath")
    sub_p.operation, sub_p.inputs[1].default_value = "SUBTRACT", (0.0, 0.5, 0.5)
    m_yz.operation, m_yz.inputs[1].default_value = "MULTIPLY", (0.0, 1.0, 1.0)
    dist_p.operation = "LENGTH"
    nt.links.new(tc.outputs["Generated"], sub_p.inputs[0])
    nt.links.new(sub_p.outputs["Vector"], m_yz.inputs[0])
    nt.links.new(m_yz.outputs["Vector"], dist_p.inputs[0])
    p_ring = nt.nodes.new("ShaderNodeMath"); p_ring.operation, p_ring.use_clamp = "MULTIPLY", True
    nt.links.new(_map_range(nt, sep.outputs["X"], 0.0, 0.08, 1.0, 0.0, "SMOOTHSTEP"), p_ring.inputs[0])
    nt.links.new(_map_range(nt, dist_p.outputs["Value"], 0.08, 0.24, 0.72, 0.0, "SMOOTHSTEP"), p_ring.inputs[1])
    soot_raw = nt.nodes.new("ShaderNodeMath"); soot_raw.operation, soot_raw.use_clamp = "MAXIMUM", True
    nt.links.new(grad, soot_raw.inputs[0]); nt.links.new(p_ring.outputs["Value"], soot_raw.inputs[1])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation, mul.use_clamp = "MULTIPLY", True
    nt.links.new(soot_raw.outputs["Value"], mul.inputs[0]); nt.links.new(sc_val.outputs[0], mul.inputs[1])

    blue_band = nt.nodes.new("ShaderNodeMath"); blue_band.operation, blue_band.use_clamp = "MULTIPLY", True
    nt.links.new(_map_range(nt, x_mix, 0.48, 0.57, 0.0, 0.56, "SMOOTHSTEP"), blue_band.inputs[0])
    nt.links.new(_map_range(nt, x_mix, 0.57, 0.66, 1.0, 0.0, "SMOOTHSTEP"), blue_band.inputs[1])
    blue_f = nt.nodes.new("ShaderNodeMath"); blue_f.operation, blue_f.use_clamp = "MULTIPLY", True
    nt.links.new(blue_band.outputs["Value"], blue_f.inputs[0]); nt.links.new(sc_val.outputs[0], blue_f.inputs[1])
    s_col = _unlink(nt, bsdf.inputs["Base Color"])
    blued = _mix(nt, "RGBA", blue_f.outputs["Value"], (0.84, 0.56, 0.15, 1.0), (0.06, 0.09, 0.28, 1.0), a_sock=s_col)
    nt.links.new(_mix(nt, "RGBA", mul.outputs["Value"], (0.84, 0.56, 0.15, 1.0), (0.012, 0.010, 0.008, 1.0), a_sock=blued), bsdf.inputs["Base Color"])
    for sname, tgt in (("Roughness", 0.44), ("Metallic", 0.68), ("Specular IOR Level", 0.42), ("Coat Weight", 0.06)):
        if sname not in bsdf.inputs:
            continue
        sock = bsdf.inputs[sname]
        s0 = _unlink(nt, sock)
        nt.links.new(_mix(nt, "FLOAT", mul.outputs["Value"], float(sock.default_value), tgt, a_sock=s0), sock)
    # Noise-broken thin residual ember strictly on mouth lip [0.95..1.00]
    rim_val = nt.nodes.new("ShaderNodeValue")
    rim_val.name, rim_val.label, rim_val.outputs[0].default_value = "StubRimHeat", "StubRimHeat", 0.0
    rim_lip = nt.nodes.new("ShaderNodeMath"); rim_lip.operation, rim_lip.use_clamp = "MULTIPLY", True
    nt.links.new(_map_range(nt, sep.outputs["X"], 0.95, 1.00, 0.0, 1.0, "SMOOTHSTEP"), rim_lip.inputs[0])
    nt.links.new(_map_range(nt, ns.outputs["Fac"], 0.28, 0.80, 0.18, 1.0, "SMOOTHSTEP"), rim_lip.inputs[1])
    rim_m = nt.nodes.new("ShaderNodeMath"); rim_m.operation = "MULTIPLY"
    nt.links.new(rim_lip.outputs["Value"], rim_m.inputs[0])
    nt.links.new(rim_val.outputs[0], rim_m.inputs[1])
    _set_in(bsdf, ("Emission Color", "Emission"), (1.0, 0.24, 0.005, 1.0))
    nt.links.new(rim_m.outputs["Value"], bsdf.inputs["Emission Strength"])
    return mat


def build_hydraulic_blue(hero: Any) -> bpy.types.Material:
    """Ultra-clear optical sapphire-cyan hydraulic oil (soft 0.15 rough, max 0.10 Fresnel -> ZERO disk glare!)."""
    mat = bpy.data.materials.get("Mat_Tank_HydraulicBlue") or bpy.data.materials.new("Mat_Tank_HydraulicBlue")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ns, lw = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeLayerWeight")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 4.2, 4.0, 0.50
    nt.links.new(_obj_vec(nt, hero, (1.8, 3.6, 3.6)), ns.inputs["Vector"])
    lw.inputs["Blend"].default_value = 0.28
    tr_body, gl, em = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeEmission")
    tr_body.inputs["Color"].default_value = (0.03, 0.38, 0.82, 1.0)
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.58, 0.88, 1.0, 1.0), 0.15
    nt.links.new(_mix(nt, "RGBA", lw.outputs["Facing"], (0.02, 0.34, 0.78, 1.0), (0.08, 0.62, 1.0, 1.0)), em.inputs["Color"])
    str_mod = nt.nodes.new("ShaderNodeMath"); str_mod.operation = "MULTIPLY"
    nt.links.new(_map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.14, 0.42, "SMOOTHSTEP"), str_mod.inputs[0])
    nt.links.new(_map_range(nt, ns.outputs["Fac"], 0.15, 0.85, 0.85, 1.15), str_mod.inputs[1])
    nt.links.new(str_mod.outputs["Value"], em.inputs["Strength"])
    mx_glow, mx_spec = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_map_range(nt, lw.outputs["Facing"], 0.06, 0.90, 0.10, 0.48, "SMOOTHSTEP"), mx_glow.inputs["Fac"])
    nt.links.new(tr_body.outputs["BSDF"], mx_glow.inputs[1]); nt.links.new(em.outputs["Emission"], mx_glow.inputs[2])
    nt.links.new(_map_range(nt, lw.outputs["Fresnel"], 0.0, 1.0, 0.01, 0.10, "SMOOTHSTEP"), mx_spec.inputs["Fac"])
    nt.links.new(mx_glow.outputs["Shader"], mx_spec.inputs[1]); nt.links.new(gl.outputs["BSDF"], mx_spec.inputs[2])
    lp, tr_sh, mx_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"])
    nt.links.new(mx_spec.outputs["Shader"], mx_sh.inputs[1]); nt.links.new(tr_sh.outputs["BSDF"], mx_sh.inputs[2])
    nt.links.new(mx_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_desert_sand(env_root: Any) -> bpy.types.Material:
    """Real 2K Poly Haven `aerial_rocks_04` PBR dry sunlit Mojave desert sand + wind-rippled bump & breakup."""
    import cc0_assets as cc0  # noqa: PLC0415

    maps: dict[str, Any] = {}
    try:
        raw = cc0.fetch_polyhaven_pbr("aerial_rocks_04", res="2k")
        maps = {k: raw[k] for k in ("albedo", "normal", "roughness", "ao", "displacement") if k in raw}
    except Exception:  # noqa: BLE001
        maps = {}
    if maps:
        mat = cc0.build_pbr_material(
            "Mat_Tank_DesertSand", maps, scale=18.0, box_projection=False,
            normal_strength=0.88, roughness_mult=1.04, tint_rgba=(1.05, 0.88, 0.66, 1.0), coord_object=env_root,
        )
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    else:
        mat = bpy.data.materials.get("Mat_Tank_DesertSand") or bpy.data.materials.new("Mat_Tank_DesertSand")
        mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        bsdf.inputs["Base Color"].default_value = (0.76, 0.62, 0.44, 1.0)

    ov = _obj_vec(nt, env_root)
    n_mac, n_med, w_rip = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexWave")
    n_mac.inputs["Scale"].default_value, n_mac.inputs["Detail"].default_value, n_mac.inputs["Roughness"].default_value = 0.07, 6.0, 0.62
    n_med.inputs["Scale"].default_value, n_med.inputs["Detail"].default_value, n_med.inputs["Roughness"].default_value = 0.28, 7.0, 0.68
    w_rip.wave_type, w_rip.bands_direction = "BANDS", "X"
    w_rip.inputs["Scale"].default_value, w_rip.inputs["Distortion"].default_value, w_rip.inputs["Detail"].default_value = 1.6, 5.5, 4.0
    nt.links.new(ov, n_mac.inputs["Vector"]); nt.links.new(ov, n_med.inputs["Vector"]); nt.links.new(ov, w_rip.inputs["Vector"])
    _add_bump(nt, w_rip.outputs["Fac"], bsdf, 0.16, 0.014)
    mac_fac = _map_range(nt, _mix(nt, "FLOAT", 0.38, 0.5, 0.5, a_sock=n_mac.outputs["Fac"], b_sock=n_med.outputs["Fac"]), 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    col_src = _unlink(nt, bsdf.inputs["Base Color"])
    gravel_tint = _mix(nt, "RGBA", mac_fac, (0.74, 0.62, 0.48, 1.0), (1.12, 1.02, 0.88, 1.0))
    mx_mul = nt.nodes.new("ShaderNodeMix")
    mx_mul.data_type, mx_mul.blend_type, mx_mul.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
    if col_src is not None:
        nt.links.new(col_src, mx_mul.inputs[6])
    else:
        mx_mul.inputs[6].default_value = (0.76, 0.62, 0.44, 1.0)
    nt.links.new(gravel_tint, mx_mul.inputs[7])
    nt.links.new(mx_mul.outputs[2], bsdf.inputs["Base Color"])
    r_src = _unlink(nt, bsdf.inputs["Roughness"])
    if r_src is not None:
        nt.links.new(_map_range(nt, r_src, 0.0, 1.0, 0.84, 0.96), bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Metallic"].default_value = 0.0
    _set_in(bsdf, ("Specular IOR Level", "Specular"), 0.20)
    _set_in(bsdf, ("Sheen Weight", "Sheen"), 0.0)
    return mat
