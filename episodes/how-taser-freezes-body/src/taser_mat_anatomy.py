"""taser_mat_anatomy.py — Round-5 Wet Dark-Crimson Striated Muscle, Aged Ivory Bone, Cavity Liner & NIH Organ Shaders."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def _new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def _set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, val in specs:
        for nm in names:
            if nm in bsdf.inputs:
                sock = bsdf.inputs[nm]
                if sock.type == "RGBA" and isinstance(val, (int, float)):
                    sock.default_value = (float(val), float(val), float(val), 1.0)
                elif sock.type not in ("RGBA", "VECTOR") and isinstance(val, (tuple, list)):
                    sock.default_value = float(val[0])
                else:
                    sock.default_value = val
                break


def _unlink_src(nt: Any, sock: Any) -> Any:
    if not sock.is_linked:
        return None
    src = sock.links[0].from_socket
    nt.links.remove(sock.links[0])
    return src


def _obj_vec(nt: Any, root: Any = None, scale: VEC3 | None = None, rot: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None:
        tc.object = root
    if scale is None and rot is None:
        return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping")
    if scale is not None:
        mp.inputs["Scale"].default_value = scale
    if rot is not None:
        mp.inputs["Rotation"].default_value = rot
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.60) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value = float(rough)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns.outputs["Fac"]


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


def _map_range(
    nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR",
) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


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


def _chain_bump(nt: Any, h_sock: Any, bsdf: Any, strength: float, dist: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(h_sock, bp.inputs["Height"])
    if (prev := _unlink_src(nt, bsdf.inputs["Normal"])) is not None:
        nt.links.new(prev, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _apply_local_ao(nt: Any, bsdf: Any, dark_rgba: RGBA, dist: float = 0.025) -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, float(dist)
    src = _unlink_src(nt, bsdf.inputs["Base Color"])
    base_v = tuple(bsdf.inputs["Base Color"].default_value)
    fac = _map_range(nt, ao.outputs["AO"], 0.14, 0.90, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(_mix(nt, "RGBA", fac, dark_rgba, base_v, b_sock=src), bsdf.inputs["Base Color"])


def _build_muscle_variant(
    name: str, dummy: Any, bands_dir: str, wave_scale: VEC3, rot_rad: VEC3,
) -> bpy.types.Material:
    """Deep AgX arterial oxblood muscle with high-detail fascicle bump + razor-thin pure electric cyan-sapphire TetanyGlow."""
    mat, nt, bsdf = _new_mat(name)
    obj_raw = _obj_vec(nt, dummy)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_raw, sep.inputs["Vector"])

    # High-detail anatomical muscle fascicles (fine striated relief + cellular noise)
    fvec = _obj_vec(nt, dummy, scale=wave_scale, rot=rot_rad)
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", bands_dir
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 22.0, 3.8
    wv.inputs["Detail"].default_value = 10.0
    nt.links.new(fvec, wv.inputs["Vector"])
    grain = _noise(nt, fvec, 28.0, detail=8.0, rough=0.64)
    fib = _mix(
        nt, "FLOAT", 0.42, 0.0, 0.0,
        a_sock=_map_range(nt, wv.outputs["Fac"], 0.12, 0.88, 0.0, 1.0, "SMOOTHSTEP"),
        b_sock=grain,
    )
    # Deep AgX-calibrated arterial oxblood (`(0.025, 0.0018, 0.0015)` -> `(0.065, 0.0045, 0.0038)`)
    nt.links.new(
        _mix(nt, "RGBA", fib, (0.025, 0.0018, 0.0015, 1.0), (0.065, 0.0045, 0.0038, 1.0)),
        bsdf.inputs["Base Color"],
    )
    nt.links.new(_map_range(nt, fib, 0.0, 1.0, 0.26, 0.32, "SMOOTHSTEP"), bsdf.inputs["Roughness"])

    # Probe-bounded Z zone (`1.00..1.42`) + razor-thin `0.002` pure electric cyan-sapphire capillary veins (ZERO chalky marbling!)
    z_band = _math(
        nt, "MULTIPLY",
        _map_range(nt, sep.outputs["Z"], 0.99, 1.06, 0.0, 1.0, "SMOOTHSTEP"),
        _map_range(nt, sep.outputs["Z"], 1.35, 1.43, 1.0, 0.0, "SMOOTHSTEP"),
        clamp=True,
    )
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.18
    sharp_rim = _math(nt, "POWER", lw.outputs["Facing"], v1=7.0, clamp=True)

    # Razor-thin capillary filaments (`|noise - 0.5| < 0.0020` @ Scale=44.0 -> pure cyan bloom, ZERO white marbling!)
    n_warp = nt.nodes.new("ShaderNodeTexNoise")
    n_warp.inputs["Scale"].default_value, n_warp.inputs["Detail"].default_value = 18.0, 5.0
    nt.links.new(obj_raw, n_warp.inputs["Vector"])
    v_add = nt.nodes.new("ShaderNodeVectorMath"); v_add.operation = "ADD"
    v_sc = nt.nodes.new("ShaderNodeVectorMath"); v_sc.operation = "SCALE"; v_sc.inputs["Scale"].default_value = 0.044
    nt.links.new(n_warp.outputs["Color"], v_sc.inputs[0]); nt.links.new(obj_raw, v_add.inputs[0]); nt.links.new(v_sc.outputs["Vector"], v_add.inputs[1])
    v_noise = _noise(nt, v_add.outputs["Vector"], 44.0, detail=6.0, rough=0.58)
    v_dist = _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", v_noise, v1=0.50))
    vein_mask = _map_range(nt, v_dist, 0.0, 0.0022, 1.0, 0.0, "SMOOTHSTEP")

    tet_mask = _math(nt, "ADD", _math(nt, "MULTIPLY", sharp_rim, v1=0.04), vein_mask, clamp=True)
    tg = nt.nodes.new("ShaderNodeValue"); tg.name, tg.label, tg.outputs[0].default_value = "TetanyGlow", "TetanyGlow", 0.0
    nt.links.new(
        _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", z_band, tet_mask, clamp=True), tg.outputs[0]),
        bsdf.inputs["Emission Strength"],
    )
    # Intense pure electric cyan-sapphire `(0.01, 0.45, 1.0)` -> crisp electric cyan core (ZERO chalky white wash)
    em_col = _mix(nt, "RGBA", _map_range(nt, vein_mask, 0.45, 0.96, 0.0, 1.0, "SMOOTHSTEP"), (0.01, 0.45, 1.00, 1.0), (0.04, 0.72, 1.00, 1.0))
    nt.links.new(em_col, bsdf.inputs["Emission Color"])
    _set_bsdf(bsdf, (
        (("Anisotropic",), 0.38),
        (("Specular IOR Level", "Specular"), 0.38),
        (("Subsurface Weight",), 0.08),
        (("Subsurface Scale",), 0.0035),
        (("Subsurface Radius",), (0.80, 0.08, 0.05)),
        (("Coat Weight", "Clearcoat"), 0.75),
        (("Coat Roughness", "Clearcoat Roughness"), 0.08),
    ))
    _chain_bump(nt, fib, bsdf, 0.36, 0.0013)
    _apply_local_ao(nt, bsdf, (0.010, 0.0006, 0.0005, 1.0), 0.038)
    return mat


def build_anatomy_materials(dummy: Any) -> dict[str, bpy.types.Material]:
    """Build deep oxblood muscles, wet myocardium, venous coronaries, mottled plum lungs & aged micro-porous bone."""
    # 1. Deep Wet Dark-Crimson Myocardium `(0.032, 0.0022, 0.0020) -> (0.085, 0.006, 0.005)`, Coat 0.72, SSS 0.06
    m_ht, nt_h, bsdf_h = _new_mat("Mat_Taser_Heart_Tissue")
    n_h = _noise(nt_h, _obj_vec(nt_h, dummy), 115.0, 8.0, 0.64)
    nt_h.links.new(
        _mix(nt_h, "RGBA", _map_range(nt_h, n_h, 0.24, 0.76, 0.0, 1.0, "SMOOTHSTEP"), (0.032, 0.0022, 0.0020, 1.0), (0.085, 0.0060, 0.0050, 1.0)),
        bsdf_h.inputs["Base Color"],
    )
    lw_h = nt_h.nodes.new("ShaderNodeLayerWeight"); lw_h.inputs["Blend"].default_value = 0.24
    hp = nt_h.nodes.new("ShaderNodeValue"); hp.name, hp.label, hp.outputs[0].default_value = "HeartPulse", "HeartPulse", 0.03
    nt_h.links.new(_math(nt_h, "MULTIPLY", _math(nt_h, "POWER", lw_h.outputs["Facing"], v1=3.6, clamp=True), hp.outputs[0]), bsdf_h.inputs["Emission Strength"])
    _set_bsdf(bsdf_h, ((("Roughness",), 0.24), (("Specular IOR Level", "Specular"), 0.40), (("Subsurface Weight",), 0.06), (("Subsurface Scale",), 0.0035), (("Subsurface Radius",), (0.80, 0.07, 0.04)), (("Coat Weight", "Clearcoat"), 0.72), (("Coat Roughness", "Clearcoat Roughness"), 0.08), (("Emission Color", "Emission"), (0.72, 0.04, 0.02, 1.0))))
    _chain_bump(nt_h, n_h, bsdf_h, 0.30, 0.00075)
    _apply_local_ao(nt_h, bsdf_h, (0.010, 0.0007, 0.0006, 1.0), 0.034)

    # 1b. Raised Dark-Crimson / Venous-Blue Coronary Arteries & Veins Seated on Epicardium
    m_cor, nt_cor, bsdf_cor = _new_mat("Mat_Taser_Coronary_Vessel")
    n_cor = _noise(nt_cor, _obj_vec(nt_cor, dummy), 105.0, 6.0, 0.62)
    nt_cor.links.new(_mix(nt_cor, "RGBA", n_cor, (0.014, 0.0020, 0.009, 1.0), (0.040, 0.0035, 0.016, 1.0)), bsdf_cor.inputs["Base Color"])
    _set_bsdf(bsdf_cor, ((("Roughness",), 0.22), (("Specular IOR Level", "Specular"), 0.38), (("Subsurface Weight",), 0.04), (("Coat Weight", "Clearcoat"), 0.72), (("Coat Roughness", "Clearcoat Roughness"), 0.08)))
    _chain_bump(nt_cor, n_cor, bsdf_cor, 0.22, 0.00045)
    _apply_local_ao(nt_cor, bsdf_cor, (0.006, 0.0008, 0.003, 1.0), 0.016)

    # 2. Fiber-Aligned Deep-Oxblood Muscle Shaders
    m_ms = _build_muscle_variant("Mat_Taser_Muscle_Tissue", dummy, "Z", (1.8, 2.0, 4.2), (0.0, 0.0, 0.0))
    m_pec = _build_muscle_variant("Mat_Taser_Muscle_Pec", dummy, "Z", (1.6, 2.0, 4.4), (0.0, 0.14, 0.0))
    m_rec = _build_muscle_variant("Mat_Taser_Muscle_Rectus", dummy, "X", (4.2, 2.0, 1.6), (0.0, 0.0, 0.0))
    m_obl = _build_muscle_variant("Mat_Taser_Muscle_Oblique", dummy, "DIAGONAL", (2.8, 2.0, 2.8), (0.0, 0.42, 0.0))

    # 3. Micro-Porous Aged Anatomical Bone `(0.26, 0.21, 0.15)` with Strong Crevice AO & Costal Cartilage
    m_bn, nt_bn, bsdf_bn = _new_mat("Mat_Taser_RibBone")
    bn_vec = _obj_vec(nt_bn, dummy, (4.0, 2.0, 1.4))
    n_bn = _noise(nt_bn, bn_vec, 78.0, 9.0, 0.68)
    n_pore = _noise(nt_bn, _obj_vec(nt_bn, dummy), 260.0, 8.0, 0.72)
    bn_h = _mix(nt_bn, "FLOAT", 0.38, 0.0, 0.0, a_sock=n_bn, b_sock=n_pore)
    n_bn_r = _noise(nt_bn, _obj_vec(nt_bn, dummy), 26.0, 6.0, 0.60)
    nt_bn.links.new(_mix(nt_bn, "RGBA", bn_h, (0.145, 0.115, 0.080, 1.0), (0.260, 0.210, 0.150, 1.0)), bsdf_bn.inputs["Base Color"])
    nt_bn.links.new(_map_range(nt_bn, n_bn_r, 0.22, 0.78, 0.48, 0.64, "SMOOTHSTEP"), bsdf_bn.inputs["Roughness"])
    _set_bsdf(bsdf_bn, ((("Specular IOR Level", "Specular"), 0.26), (("Subsurface Weight",), 0.08), (("Subsurface Scale",), 0.003)))
    _chain_bump(nt_bn, bn_h, bsdf_bn, 0.42, 0.00095)
    _apply_local_ao(nt_bn, bsdf_bn, (0.032, 0.024, 0.015, 1.0), 0.048)

    m_ct, nt_ct, bsdf_ct = _new_mat("Mat_Taser_Cartilage")
    n_ct = _noise(nt_ct, _obj_vec(nt_ct, dummy, (12.0, 6.0, 12.0)), 48.0, 6.0, 0.58)
    nt_ct.links.new(_mix(nt_ct, "RGBA", n_ct, (0.068, 0.076, 0.084, 1.0), (0.105, 0.116, 0.125, 1.0)), bsdf_ct.inputs["Base Color"])
    _set_bsdf(bsdf_ct, ((("Roughness",), 0.42), (("Specular IOR Level", "Specular"), 0.26), (("Subsurface Weight",), 0.08), (("Coat Weight", "Clearcoat"), 0.26), (("Coat Roughness", "Clearcoat Roughness"), 0.20)))
    _chain_bump(nt_ct, n_ct, bsdf_ct, 0.24, 0.0007)
    _apply_local_ao(nt_ct, bsdf_ct, (0.024, 0.028, 0.032, 1.0), 0.034)

    # 4. Pearlescent Aponeurosis Fascia (`Linea Alba` — lustrous fibrous sheath, NOT flat grey cross!)
    m_td, nt_td, bsdf_td = _new_mat("Mat_Taser_Tendon")
    td_vec = _obj_vec(nt_td, dummy, (18.0, 6.0, 8.0))
    n_td = _noise(nt_td, td_vec, 46.0, 8.0, 0.62)
    wv_td = nt_td.nodes.new("ShaderNodeTexWave"); wv_td.wave_type, wv_td.bands_direction = "BANDS", "X"
    wv_td.inputs["Scale"].default_value, wv_td.inputs["Distortion"].default_value, wv_td.inputs["Detail"].default_value = 24.0, 3.0, 7.0
    nt_td.links.new(td_vec, wv_td.inputs["Vector"])
    td_h = _mix(nt_td, "FLOAT", 0.42, 0.0, 0.0, a_sock=wv_td.outputs["Fac"], b_sock=n_td)
    nt_td.links.new(_mix(nt_td, "RGBA", td_h, (0.105, 0.072, 0.066, 1.0), (0.210, 0.162, 0.148, 1.0)), bsdf_td.inputs["Base Color"])
    _set_bsdf(bsdf_td, ((("Roughness",), 0.34), (("Anisotropic",), 0.42), (("Specular IOR Level", "Specular"), 0.34), (("Subsurface Weight",), 0.10), (("Sheen Weight",), 0.32), (("Sheen Tint",), (0.24, 0.20, 0.19, 1.0)), (("Coat Weight", "Clearcoat"), 0.50), (("Coat Roughness", "Clearcoat Roughness"), 0.14)))
    _chain_bump(nt_td, td_h, bsdf_td, 0.42, 0.00095)
    _apply_local_ao(nt_td, bsdf_td, (0.028, 0.016, 0.014, 1.0), 0.032)

    # 5. Ultra-Matte Dark Anatomical Thoracic Cavity Liner & Deep-Crimson Diaphragm Dome
    m_cv, nt_cv, bsdf_cv = _new_mat("Mat_Taser_Cavity_Liner")
    n_cv = _noise(nt_cv, _obj_vec(nt_cv, dummy), 36.0, 7.0, 0.65)
    nt_cv.links.new(_mix(nt_cv, "RGBA", n_cv, (0.005, 0.0010, 0.0013, 1.0), (0.013, 0.0024, 0.0030, 1.0)), bsdf_cv.inputs["Base Color"])
    _set_bsdf(bsdf_cv, ((("Roughness",), 0.92), (("Specular IOR Level", "Specular"), 0.03), (("Coat Weight", "Clearcoat"), 0.0)))
    _chain_bump(nt_cv, n_cv, bsdf_cv, 0.24, 0.0010)

    m_dp, nt_dp, bsdf_dp = _new_mat("Mat_Taser_Diaphragm")
    n_dp = _noise(nt_dp, _obj_vec(nt_dp, dummy, (12.0, 12.0, 4.0)), 28.0, 7.0, 0.64)
    nt_dp.links.new(_mix(nt_dp, "RGBA", n_dp, (0.030, 0.0028, 0.0030, 1.0), (0.068, 0.0060, 0.0065, 1.0)), bsdf_dp.inputs["Base Color"])
    _set_bsdf(bsdf_dp, ((("Roughness",), 0.32), (("Specular IOR Level", "Specular"), 0.28), (("Coat Weight", "Clearcoat"), 0.48), (("Coat Roughness", "Clearcoat Roughness"), 0.14)))
    _chain_bump(nt_dp, n_dp, bsdf_dp, 0.28, 0.0009)
    _apply_local_ao(nt_dp, bsdf_dp, (0.010, 0.0008, 0.0010, 1.0), 0.036)

    # 6. Mottled Dusky Plum-Rose Lung Parenchyma `(0.042, 0.012, 0.014) -> (0.095, 0.032, 0.036)` + Dark Lobule Septa
    m_lg, nt_lg, bsdf_lg = _new_mat("Mat_Taser_Lung_Tissue")
    lg_vec = _obj_vec(nt_lg, dummy)
    n_lg = _noise(nt_lg, lg_vec, 56.0, 8.0, 0.68)
    vor_lg = nt_lg.nodes.new("ShaderNodeTexVoronoi"); vor_lg.feature, vor_lg.inputs["Scale"].default_value = "SMOOTH_F1", 115.0
    if "Smoothness" in vor_lg.inputs: vor_lg.inputs["Smoothness"].default_value = 0.20
    nt_lg.links.new(lg_vec, vor_lg.inputs["Vector"])
    septa = _map_range(nt_lg, vor_lg.outputs["Distance"], 0.42, 0.68, 0.0, 1.0, "SMOOTHSTEP")
    lg_base = _mix(nt_lg, "RGBA", n_lg, (0.042, 0.012, 0.014, 1.0), (0.095, 0.032, 0.036, 1.0))
    nt_lg.links.new(_mix(nt_lg, "RGBA", septa, (0.0, 0.0, 0.0, 1.0), (0.014, 0.004, 0.006, 1.0), a_sock=lg_base), bsdf_lg.inputs["Base Color"])
    lg_h = _mix(nt_lg, "FLOAT", 0.48, 0.0, 0.0, a_sock=n_lg, b_sock=_math(nt_lg, "SUBTRACT", v0=1.0, s1=septa, clamp=True))
    _set_bsdf(bsdf_lg, ((("Roughness",), 0.44), (("Specular IOR Level", "Specular"), 0.24), (("Subsurface Weight",), 0.06), (("Subsurface Scale",), 0.0035), (("Coat Weight", "Clearcoat"), 0.28), (("Coat Roughness", "Clearcoat Roughness"), 0.18)))
    _chain_bump(nt_lg, lg_h, bsdf_lg, 0.38, 0.0010)
    _apply_local_ao(nt_lg, bsdf_lg, (0.012, 0.003, 0.005, 1.0), 0.036)

    m_ao, nt_ao, bsdf_ao = _new_mat("Mat_Taser_Aorta")
    n_ao = _noise(nt_ao, _obj_vec(nt_ao, dummy), 90.0, 8.0, 0.66)
    nt_ao.links.new(_mix(nt_ao, "RGBA", n_ao, (0.048, 0.0035, 0.0035, 1.0), (0.105, 0.009, 0.008, 1.0)), bsdf_ao.inputs["Base Color"])
    _set_bsdf(bsdf_ao, ((("Roughness",), 0.26), (("Specular IOR Level", "Specular"), 0.36), (("Subsurface Weight",), 0.06), (("Coat Weight", "Clearcoat"), 0.64), (("Coat Roughness", "Clearcoat Roughness"), 0.10)))
    _chain_bump(nt_ao, n_ao, bsdf_ao, 0.24, 0.0007)
    _apply_local_ao(nt_ao, bsdf_ao, (0.012, 0.0010, 0.0010, 1.0), 0.028)

    m_vn, nt_vn, bsdf_vn = _new_mat("Mat_Taser_VenaCava")
    n_vn = _noise(nt_vn, _obj_vec(nt_vn, dummy), 84.0, 8.0, 0.68)
    nt_vn.links.new(_mix(nt_vn, "RGBA", n_vn, (0.010, 0.016, 0.046, 1.0), (0.022, 0.034, 0.080, 1.0)), bsdf_vn.inputs["Base Color"])
    _set_bsdf(bsdf_vn, ((("Roughness",), 0.28), (("Specular IOR Level", "Specular"), 0.32), (("Subsurface Weight",), 0.04), (("Coat Weight", "Clearcoat"), 0.56), (("Coat Roughness", "Clearcoat Roughness"), 0.12)))
    _chain_bump(nt_vn, n_vn, bsdf_vn, 0.22, 0.0006)
    _apply_local_ao(nt_vn, bsdf_vn, (0.004, 0.007, 0.018, 1.0), 0.026)

    return {
        "heart_tissue": m_ht,
        "coronary_vessel": m_cor,
        "muscle_tissue": m_ms,
        "muscle_pec": m_pec,
        "muscle_rectus": m_rec,
        "muscle_oblique": m_obl,
        "bone_rib": m_bn,
        "cartilage": m_ct,
        "tendon": m_td,
        "cavity_liner": m_cv,
        "diaphragm": m_dp,
        "lung_tissue": m_lg,
        "aorta_tissue": m_ao,
        "vena_cava": m_vn,
    }
