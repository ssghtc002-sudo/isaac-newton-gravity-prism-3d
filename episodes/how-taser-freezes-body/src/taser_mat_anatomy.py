"""taser_mat_anatomy.py — V2.2 Authentic Biological PBR Organs (SSS 0.35-0.65, Wet Coat), Dry Trabecular Bone & Golden SA-Node."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def _new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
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
    if not sock.is_linked: return None
    src = sock.links[0].from_socket; nt.links.remove(sock.links[0]); return src


def _obj_vec(nt: Any, root: Any = None, scale: VEC3 | None = None, rot: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None: tc.object = root
    if scale is None and rot is None: return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping")
    if scale is not None: mp.inputs["Scale"].default_value = scale
    if rot is not None: mp.inputs["Rotation"].default_value = rot
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.60, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns.outputs["Fac"]


def _math(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None: nt.links.new(s, m.inputs[idx])
        elif v is not None: m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]


def _map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None: nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]


def _chain_bump(nt: Any, h_sock: Any, bsdf: Any, strength: float, dist: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(h_sock, bp.inputs["Height"])
    if (prev := _unlink_src(nt, bsdf.inputs["Normal"])) is not None: nt.links.new(prev, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _apply_local_ao(nt: Any, bsdf: Any, dark_rgba: RGBA, dist: float = 0.028) -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, float(dist)
    src, base_v = _unlink_src(nt, bsdf.inputs["Base Color"]), tuple(bsdf.inputs["Base Color"].default_value)
    nt.links.new(_mix(nt, "RGBA", _map_range(nt, ao.outputs["AO"], 0.14, 0.92, 0.0, 1.0, "SMOOTHSTEP"), dark_rgba, base_v, b_sock=src), bsdf.inputs["Base Color"])


def _build_muscle_variant(name: str, dummy: Any, bands_dir: str, wave_scale: VEC3, rot_rad: VEC3) -> bpy.types.Material:
    """Fine anatomical myofibril striations + wet tissue sheen (`Coat 0.72, Coat Rough 0.08, SSS 0.35`, ZERO white crack overlay!)."""
    mat, nt, bsdf = _new_mat(name)
    obj_raw = _obj_vec(nt, dummy)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_raw, sep.inputs["Vector"])

    # Fine high-frequency myofibril bundles + delicate perimysium grain (NO coarse zebra stripes or white contour cracks!)
    fvec = _obj_vec(nt, dummy, scale=wave_scale, rot=rot_rad)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction = "BANDS", bands_dir
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 54.0, 1.9, 8.0
    nt.links.new(fvec, wv.inputs["Vector"])
    wv_fine = nt.nodes.new("ShaderNodeTexWave"); wv_fine.wave_type, wv_fine.bands_direction = "BANDS", bands_dir
    wv_fine.inputs["Scale"].default_value, wv_fine.inputs["Distortion"].default_value, wv_fine.inputs["Detail"].default_value = 135.0, 1.2, 6.0
    nt.links.new(fvec, wv_fine.inputs["Vector"])
    grain = _noise(nt, fvec, 64.0, detail=8.0, rough=0.64)
    micro = _noise(nt, obj_raw, 280.0, detail=7.0, rough=0.62)
    stri = _mix(nt, "FLOAT", 0.36, 0.0, 0.0, a_sock=_map_range(nt, wv.outputs["Fac"], 0.18, 0.82, 0.0, 1.0, "SMOOTHSTEP"), b_sock=wv_fine.outputs["Fac"])
    fib = _mix(nt, "FLOAT", 0.34, 0.0, 0.0, a_sock=stri, b_sock=grain)

    # Rich arterial crimson-oxblood muscle belly with delicate translucent perimysium highlight
    nt.links.new(_mix(nt, "RGBA", fib, (0.044, 0.0040, 0.0036, 1.0), (0.148, 0.017, 0.014, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, fib, 0.0, 1.0, 0.24, 0.34, "SMOOTHSTEP"), bsdf.inputs["Roughness"])

    # Clean smooth cyan skeletal-tetany subsurface rim pulse strictly between probes (ZERO flat white contour-crack lines!)
    z_band = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["Z"], 0.96, 1.04, 0.0, 1.0, "SMOOTHSTEP"), _map_range(nt, sep.outputs["Z"], 1.34, 1.43, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.26
    tet_rim = _math(nt, "MULTIPLY", _math(nt, "POWER", lw.outputs["Facing"], v1=3.8, clamp=True), _map_range(nt, fib, 0.15, 0.85, 0.55, 1.0, "SMOOTHSTEP"), clamp=True)
    tg = nt.nodes.new("ShaderNodeValue"); tg.name, tg.label, tg.outputs[0].default_value = "TetanyGlow", "TetanyGlow", 0.0
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", z_band, tet_rim, clamp=True), _math(nt, "MULTIPLY", tg.outputs[0], v1=0.22)), bsdf.inputs["Emission Strength"])
    bsdf.inputs["Emission Color"].default_value = (0.06, 0.28, 1.00, 1.0)

    if hasattr(bsdf, "subsurface_method"): bsdf.subsurface_method = "RANDOM_WALK_SKIN"
    _set_bsdf(bsdf, (
        (("Anisotropic",), 0.42), (("Specular IOR Level", "Specular"), 0.36),
        (("Subsurface Weight",), 0.35), (("Subsurface Scale",), 0.007), (("Subsurface Radius",), (1.0, 0.22, 0.14)),
        (("Coat Weight", "Clearcoat"), 0.72), (("Coat Roughness", "Clearcoat Roughness"), 0.08),
    ))
    _chain_bump(nt, _mix(nt, "FLOAT", 0.24, 0.0, 0.0, a_sock=fib, b_sock=micro), bsdf, 0.38, 0.0011)
    _apply_local_ao(nt, bsdf, (0.011, 0.0010, 0.0008, 1.0), 0.036)
    return mat


def _build_sa_node_gold(dummy: Any) -> bpy.types.Material:
    """Rich AgX warm amber-gold 72-BPM SA-node & His-Purkinje cardiac glow (`(1.0, 0.48, 0.04)`, `Em 4.6..6.6`, ZERO white blowout!)."""
    mat = bpy.data.materials.get("Mat_Taser_SA_Node_Gold") or bpy.data.materials.new("Mat_Taser_SA_Node_Gold")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.34
    core = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.35, clamp=True)
    turb = _noise(nt, _obj_vec(nt, dummy), 95.0, 6.0, 0.58)
    hp = nt.nodes.new("ShaderNodeValue"); hp.name, hp.label, hp.outputs[0].default_value = "HeartPulse", "HeartPulse", 1.0
    col = _mix(nt, "RGBA", _map_range(nt, core, 0.14, 0.88, 0.0, 1.0, "SMOOTHSTEP"), (1.00, 0.42, 0.020, 1.0), (1.00, 0.54, 0.055, 1.0))
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(col, em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _mix(nt, "FLOAT", core, 4.6, 6.6), _math(nt, "MULTIPLY", hp.outputs[0], _map_range(nt, turb, 0.2, 0.8, 0.90, 1.08))), em.inputs["Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_map_range(nt, core, 0.05, 0.65, 0.34, 0.98, "SMOOTHSTEP"), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    lp = nt.nodes.new("ShaderNodeLightPath"); mxs = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"]); nt.links.new(mx.outputs["Shader"], mxs.inputs[1]); nt.links.new(tr.outputs["BSDF"], mxs.inputs[2])
    nt.links.new(mxs.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_anatomy_materials(dummy: Any) -> dict[str, bpy.types.Material]:
    """Build authentic biological PBR shaders: wet SSS myocardium & mottled lungs (ZERO polka dots!), dry trabecular bone, cavity liner & SA-node."""
    # 1. Wet Myocardium (`SSS 0.44`, `Coat 0.78`, `Coat Rough 0.13`, multi-scale fine vascular bump + warm SA-node pulse)
    m_ht, nt_h, bsdf_h = _new_mat("Mat_Taser_Heart_Tissue")
    hvec = _obj_vec(nt_h, dummy)
    n_h = _noise(nt_h, hvec, 52.0, 8.0, 0.65, dist=0.55)
    n_hf = _noise(nt_h, hvec, 210.0, 8.0, 0.68)
    cap_d = _math(nt_h, "ABSOLUTE", _math(nt_h, "SUBTRACT", _noise(nt_h, hvec, 84.0, 6.0, 0.62, dist=0.85), v1=0.50))
    cap_m = _map_range(nt_h, cap_d, 0.0, 0.018, 1.0, 0.0, "SMOOTHSTEP")
    ht_c = _mix(nt_h, "RGBA", _map_range(nt_h, n_h, 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.048, 0.0055, 0.0048, 1.0), (0.145, 0.018, 0.013, 1.0))
    nt_h.links.new(_mix(nt_h, "RGBA", _math(nt_h, "MULTIPLY", cap_m, v1=0.55), (0.0, 0.0, 0.0, 1.0), (0.022, 0.0022, 0.0045, 1.0), a_sock=ht_c), bsdf_h.inputs["Base Color"])
    lw_h = nt_h.nodes.new("ShaderNodeLayerWeight"); lw_h.inputs["Blend"].default_value = 0.28
    hp = nt_h.nodes.new("ShaderNodeValue"); hp.name, hp.label, hp.outputs[0].default_value = "HeartPulse", "HeartPulse", 0.06
    nt_h.links.new(_math(nt_h, "MULTIPLY", _math(nt_h, "POWER", lw_h.outputs["Facing"], v1=3.2, clamp=True), hp.outputs[0]), bsdf_h.inputs["Emission Strength"])
    if hasattr(bsdf_h, "subsurface_method"): bsdf_h.subsurface_method = "RANDOM_WALK_SKIN"
    _set_bsdf(bsdf_h, ((("Roughness",), 0.28), (("Specular IOR Level", "Specular"), 0.36), (("Subsurface Weight",), 0.44), (("Subsurface Scale",), 0.008), (("Subsurface Radius",), (1.0, 0.22, 0.14)), (("Coat Weight", "Clearcoat"), 0.78), (("Coat Roughness", "Clearcoat Roughness"), 0.13), (("Emission Color", "Emission"), (0.95, 0.42, 0.08, 1.0))))
    _chain_bump(nt_h, _mix(nt_h, "FLOAT", 0.36, 0.0, 0.0, a_sock=n_h, b_sock=_mix(nt_h, "FLOAT", 0.45, 0.0, 0.0, a_sock=n_hf, b_sock=cap_m)), bsdf_h, 0.38, 0.00095)
    _apply_local_ao(nt_h, bsdf_h, (0.012, 0.0012, 0.0010, 1.0), 0.032)

    # 1b. Coronary Arteries & Cardiac Veins (deep arterial-venous crimson/plum, wet epicardial sheen)
    m_cor, nt_cor, bsdf_cor = _new_mat("Mat_Taser_Coronary_Vessel")
    n_cor = _noise(nt_cor, _obj_vec(nt_cor, dummy), 120.0, 6.0, 0.62)
    nt_cor.links.new(_mix(nt_cor, "RGBA", n_cor, (0.018, 0.0028, 0.012, 1.0), (0.055, 0.0055, 0.022, 1.0)), bsdf_cor.inputs["Base Color"])
    if hasattr(bsdf_cor, "subsurface_method"): bsdf_cor.subsurface_method = "RANDOM_WALK_SKIN"
    _set_bsdf(bsdf_cor, ((("Roughness",), 0.24), (("Specular IOR Level", "Specular"), 0.36), (("Subsurface Weight",), 0.28), (("Subsurface Scale",), 0.004), (("Coat Weight", "Clearcoat"), 0.76), (("Coat Roughness", "Clearcoat Roughness"), 0.12)))
    _chain_bump(nt_cor, n_cor, bsdf_cor, 0.24, 0.0005)
    _apply_local_ao(nt_cor, bsdf_cor, (0.006, 0.0008, 0.003, 1.0), 0.018)

    # 2. Fiber-Aligned Wet Striated Muscle Shaders
    m_ms = _build_muscle_variant("Mat_Taser_Muscle_Tissue", dummy, "Z", (1.8, 2.0, 4.2), (0.0, 0.0, 0.0))
    m_pec = _build_muscle_variant("Mat_Taser_Muscle_Pec", dummy, "Z", (1.6, 2.0, 4.4), (0.0, 0.14, 0.0))
    m_rec = _build_muscle_variant("Mat_Taser_Muscle_Rectus", dummy, "X", (4.2, 2.0, 1.6), (0.0, 0.0, 0.0))
    m_obl = _build_muscle_variant("Mat_Taser_Muscle_Oblique", dummy, "DIAGONAL", (2.8, 2.0, 2.8), (0.0, 0.42, 0.0))

    # 3. Porous Cortical & Trabecular Anatomical Bone (`Rough 0.46-0.72`, `SSS 0.12`, micro-porous Voronoi + Haversian bump + crevice AO)
    m_bn, nt_bn, bsdf_bn = _new_mat("Mat_Taser_RibBone")
    bn_vec = _obj_vec(nt_bn, dummy, (4.8, 2.2, 1.8))
    n_bn = _noise(nt_bn, bn_vec, 76.0, 9.0, 0.70)
    n_pore = _noise(nt_bn, _obj_vec(nt_bn, dummy), 340.0, 8.0, 0.76)
    vor_bn = nt_bn.nodes.new("ShaderNodeTexVoronoi"); vor_bn.feature, vor_bn.inputs["Scale"].default_value = "F1", 520.0
    nt_bn.links.new(_obj_vec(nt_bn, dummy), vor_bn.inputs["Vector"])
    pore_pit = _map_range(nt_bn, vor_bn.outputs["Distance"], 0.08, 0.42, 0.0, 1.0, "SMOOTHSTEP")
    bn_h = _mix(nt_bn, "FLOAT", 0.36, 0.0, 0.0, a_sock=_mix(nt_bn, "FLOAT", 0.45, 0.0, 0.0, a_sock=n_bn, b_sock=n_pore), b_sock=pore_pit)
    nt_bn.links.new(_mix(nt_bn, "RGBA", bn_h, (0.19, 0.15, 0.105, 1.0), (0.43, 0.365, 0.275, 1.0)), bsdf_bn.inputs["Base Color"])
    nt_bn.links.new(_map_range(nt_bn, _mix(nt_bn, "FLOAT", 0.40, 0.0, 0.0, a_sock=_noise(nt_bn, _obj_vec(nt_bn, dummy), 32.0, 6.0, 0.64), b_sock=pore_pit), 0.18, 0.82, 0.46, 0.72, "SMOOTHSTEP"), bsdf_bn.inputs["Roughness"])
    _set_bsdf(bsdf_bn, ((("Specular IOR Level", "Specular"), 0.26), (("Subsurface Weight",), 0.12), (("Subsurface Scale",), 0.004), (("Coat Weight", "Clearcoat"), 0.0)))
    _chain_bump(nt_bn, bn_h, bsdf_bn, 0.62, 0.0014)
    _apply_local_ao(nt_bn, bsdf_bn, (0.042, 0.031, 0.020, 1.0), 0.048)

    # Costal Cartilage & Intervertebral Discs (glossy wet translucent hyaline cartilage + smooth costochondral bone transition)
    m_ct, nt_ct, bsdf_ct = _new_mat("Mat_Taser_Cartilage")
    ct_raw = _obj_vec(nt_ct, dummy)
    ct_vec = _obj_vec(nt_ct, dummy, (6.0, 8.0, 18.0))
    n_ct = _noise(nt_ct, ct_vec, 56.0, 7.0, 0.62)
    wv_ct = nt_ct.nodes.new("ShaderNodeTexWave"); wv_ct.wave_type, wv_ct.bands_direction = "BANDS", "Z"
    wv_ct.inputs["Scale"].default_value, wv_ct.inputs["Distortion"].default_value, wv_ct.inputs["Detail"].default_value = 34.0, 2.6, 6.0
    nt_ct.links.new(ct_vec, wv_ct.inputs["Vector"])
    ct_h = _mix(nt_ct, "FLOAT", 0.42, 0.0, 0.0, a_sock=n_ct, b_sock=wv_ct.outputs["Fac"])
    ct_sep = nt_ct.nodes.new("ShaderNodeSeparateXYZ"); nt_ct.links.new(ct_raw, ct_sep.inputs["Vector"])
    ct_junc = _map_range(nt_ct, _math(nt_ct, "ADD", _math(nt_ct, "ABSOLUTE", ct_sep.outputs["X"]), _map_range(nt_ct, _noise(nt_ct, ct_raw, 42.0, 5.0, 0.60), 0.0, 1.0, -0.012, 0.012)), 0.062, 0.105, 0.0, 0.72, "SMOOTHSTEP")
    hyal_c = _mix(nt_ct, "RGBA", ct_h, (0.145, 0.185, 0.215, 1.0), (0.285, 0.330, 0.365, 1.0))
    nt_ct.links.new(_mix(nt_ct, "RGBA", ct_junc, (0.0, 0.0, 0.0, 1.0), (0.31, 0.255, 0.185, 1.0), a_sock=hyal_c), bsdf_ct.inputs["Base Color"])
    nt_ct.links.new(_map_range(nt_ct, ct_h, 0.15, 0.85, 0.16, 0.28, "SMOOTHSTEP"), bsdf_ct.inputs["Roughness"])
    if hasattr(bsdf_ct, "subsurface_method"): bsdf_ct.subsurface_method = "RANDOM_WALK_SKIN"
    _set_bsdf(bsdf_ct, ((("Specular IOR Level", "Specular"), 0.44), (("Subsurface Weight",), 0.40), (("Subsurface Scale",), 0.010), (("Subsurface Radius",), (0.76, 0.88, 1.00)), (("Coat Weight", "Clearcoat"), 0.80), (("Coat Roughness", "Clearcoat Roughness"), 0.07)))
    _chain_bump(nt_ct, ct_h, bsdf_ct, 0.30, 0.00080)
    _apply_local_ao(nt_ct, bsdf_ct, (0.030, 0.038, 0.048, 1.0), 0.032)

    # 4. Fibrous Aponeurosis Fascia (`Linea Alba`)
    m_td, nt_td, bsdf_td = _new_mat("Mat_Taser_Tendon")
    td_vec = _obj_vec(nt_td, dummy, (18.0, 6.0, 8.0))
    n_td = _noise(nt_td, td_vec, 46.0, 8.0, 0.62)
    wv_td = nt_td.nodes.new("ShaderNodeTexWave"); wv_td.wave_type, wv_td.bands_direction = "BANDS", "X"
    wv_td.inputs["Scale"].default_value, wv_td.inputs["Distortion"].default_value, wv_td.inputs["Detail"].default_value = 24.0, 3.0, 7.0
    nt_td.links.new(td_vec, wv_td.inputs["Vector"])
    td_h = _mix(nt_td, "FLOAT", 0.42, 0.0, 0.0, a_sock=wv_td.outputs["Fac"], b_sock=n_td)
    nt_td.links.new(_mix(nt_td, "RGBA", td_h, (0.14, 0.11, 0.10, 1.0), (0.28, 0.23, 0.21, 1.0)), bsdf_td.inputs["Base Color"])
    _set_bsdf(bsdf_td, ((("Roughness",), 0.38), (("Anisotropic",), 0.38), (("Specular IOR Level", "Specular"), 0.30), (("Subsurface Weight",), 0.18), (("Sheen Weight",), 0.34), (("Coat Weight", "Clearcoat"), 0.38), (("Coat Roughness", "Clearcoat Roughness"), 0.18)))
    _chain_bump(nt_td, td_h, bsdf_td, 0.38, 0.0009)
    _apply_local_ao(nt_td, bsdf_td, (0.036, 0.024, 0.020, 1.0), 0.030)

    # 5. Organic Anatomical Parietal-Pleura & Supraclavicular Fascia Liner (fine fibrous bump, ZERO flat facets behind clavicles!)
    m_cv, nt_cv, bsdf_cv = _new_mat("Mat_Taser_Cavity_Liner")
    cv_vec = _obj_vec(nt_cv, dummy, (3.2, 3.2, 4.8))
    n_cv = _noise(nt_cv, cv_vec, 28.0, 9.0, 0.70, dist=0.65)
    n_cv2 = _noise(nt_cv, _obj_vec(nt_cv, dummy), 145.0, 7.0, 0.66)
    cv_h = _mix(nt_cv, "FLOAT", 0.42, 0.0, 0.0, a_sock=n_cv, b_sock=n_cv2)
    nt_cv.links.new(_mix(nt_cv, "RGBA", cv_h, (0.022, 0.0075, 0.0075, 1.0), (0.064, 0.025, 0.023, 1.0)), bsdf_cv.inputs["Base Color"])
    if hasattr(bsdf_cv, "subsurface_method"): bsdf_cv.subsurface_method = "RANDOM_WALK_SKIN"
    _set_bsdf(bsdf_cv, ((("Roughness",), 0.76), (("Specular IOR Level", "Specular"), 0.12), (("Subsurface Weight",), 0.18), (("Subsurface Scale",), 0.005), (("Coat Weight", "Clearcoat"), 0.0)))
    _chain_bump(nt_cv, cv_h, bsdf_cv, 0.46, 0.0022)

    m_dp, nt_dp, bsdf_dp = _new_mat("Mat_Taser_Diaphragm")
    n_dp = _noise(nt_dp, _obj_vec(nt_dp, dummy, (12.0, 12.0, 4.0)), 32.0, 7.0, 0.64)
    nt_dp.links.new(_mix(nt_dp, "RGBA", n_dp, (0.042, 0.0042, 0.0046, 1.0), (0.098, 0.011, 0.012, 1.0)), bsdf_dp.inputs["Base Color"])
    if hasattr(bsdf_dp, "subsurface_method"): bsdf_dp.subsurface_method = "RANDOM_WALK_SKIN"
    _set_bsdf(bsdf_dp, ((("Roughness",), 0.34), (("Specular IOR Level", "Specular"), 0.28), (("Subsurface Weight",), 0.36), (("Subsurface Scale",), 0.007), (("Coat Weight", "Clearcoat"), 0.56), (("Coat Roughness", "Clearcoat Roughness"), 0.16)))
    _chain_bump(nt_dp, n_dp, bsdf_dp, 0.32, 0.0010)
    _apply_local_ao(nt_dp, bsdf_dp, (0.012, 0.0012, 0.0014, 1.0), 0.036)

    # 6. Authentic Organic Mottled Rose-Plum Lung Parenchyma (ZERO Voronoi polka dots! SSS 0.48, Wet Pleura Coat 0.68)
    m_lg, nt_lg, bsdf_lg = _new_mat("Mat_Taser_Lung_Tissue")
    lg_vec = _obj_vec(nt_lg, dummy)
    n_lg1 = _noise(nt_lg, lg_vec, 28.0, 8.0, 0.66, dist=0.65)
    n_lg2 = _noise(nt_lg, lg_vec, 115.0, 8.0, 0.70, dist=0.35)
    # Delicate microscopic secondary-lobule anthracotic veining (fine dark lines, NEVER polka dots!)
    vein_d = _math(nt_lg, "ABSOLUTE", _math(nt_lg, "SUBTRACT", _noise(nt_lg, lg_vec, 92.0, 7.0, 0.64, dist=0.95), v1=0.50))
    vein_l = _map_range(nt_lg, vein_d, 0.0, 0.016, 1.0, 0.0, "SMOOTHSTEP")
    lg_mottle = _mix(nt_lg, "FLOAT", 0.42, 0.0, 0.0, a_sock=n_lg1, b_sock=n_lg2)
    lg_base = _mix(nt_lg, "RGBA", _map_range(nt_lg, lg_mottle, 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.068, 0.022, 0.028, 1.0), (0.165, 0.062, 0.068, 1.0))
    nt_lg.links.new(_mix(nt_lg, "RGBA", _math(nt_lg, "MULTIPLY", vein_l, v1=0.45), (0.0, 0.0, 0.0, 1.0), (0.024, 0.010, 0.016, 1.0), a_sock=lg_base), bsdf_lg.inputs["Base Color"])
    if hasattr(bsdf_lg, "subsurface_method"): bsdf_lg.subsurface_method = "RANDOM_WALK_SKIN"
    _set_bsdf(bsdf_lg, ((("Roughness",), 0.36), (("Specular IOR Level", "Specular"), 0.28), (("Subsurface Weight",), 0.48), (("Subsurface Scale",), 0.009), (("Subsurface Radius",), (1.0, 0.30, 0.22)), (("Coat Weight", "Clearcoat"), 0.68), (("Coat Roughness", "Clearcoat Roughness"), 0.14)))
    _chain_bump(nt_lg, _mix(nt_lg, "FLOAT", 0.35, 0.0, 0.0, a_sock=lg_mottle, b_sock=vein_l), bsdf_lg, 0.34, 0.00095)
    _apply_local_ao(nt_lg, bsdf_lg, (0.018, 0.006, 0.009, 1.0), 0.036)

    # 7. Great Vessels (Aorta arterial crimson + Vena Cava/Pulmonary deep venous blue-plum)
    m_ao, nt_ao, bsdf_ao = _new_mat("Mat_Taser_Aorta")
    n_ao = _noise(nt_ao, _obj_vec(nt_ao, dummy), 86.0, 8.0, 0.66)
    nt_ao.links.new(_mix(nt_ao, "RGBA", n_ao, (0.068, 0.0065, 0.0060, 1.0), (0.165, 0.018, 0.015, 1.0)), bsdf_ao.inputs["Base Color"])
    if hasattr(bsdf_ao, "subsurface_method"): bsdf_ao.subsurface_method = "RANDOM_WALK_SKIN"
    _set_bsdf(bsdf_ao, ((("Roughness",), 0.28), (("Specular IOR Level", "Specular"), 0.34), (("Subsurface Weight",), 0.38), (("Subsurface Scale",), 0.006), (("Coat Weight", "Clearcoat"), 0.70), (("Coat Roughness", "Clearcoat Roughness"), 0.14)))
    _chain_bump(nt_ao, n_ao, bsdf_ao, 0.28, 0.0007)
    _apply_local_ao(nt_ao, bsdf_ao, (0.016, 0.0018, 0.0016, 1.0), 0.028)

    m_vn, nt_vn, bsdf_vn = _new_mat("Mat_Taser_VenaCava")
    n_vn = _noise(nt_vn, _obj_vec(nt_vn, dummy), 84.0, 8.0, 0.68)
    nt_vn.links.new(_mix(nt_vn, "RGBA", n_vn, (0.014, 0.022, 0.065, 1.0), (0.036, 0.052, 0.125, 1.0)), bsdf_vn.inputs["Base Color"])
    if hasattr(bsdf_vn, "subsurface_method"): bsdf_vn.subsurface_method = "RANDOM_WALK_SKIN"
    _set_bsdf(bsdf_vn, ((("Roughness",), 0.30), (("Specular IOR Level", "Specular"), 0.30), (("Subsurface Weight",), 0.32), (("Subsurface Scale",), 0.006), (("Coat Weight", "Clearcoat"), 0.64), (("Coat Roughness", "Clearcoat Roughness"), 0.15)))
    _chain_bump(nt_vn, n_vn, bsdf_vn, 0.26, 0.00065)
    _apply_local_ao(nt_vn, bsdf_vn, (0.005, 0.009, 0.024, 1.0), 0.026)

    return {
        "heart_tissue": m_ht, "coronary_vessel": m_cor, "sa_node_gold": _build_sa_node_gold(dummy),
        "muscle_tissue": m_ms, "muscle_pec": m_pec, "muscle_rectus": m_rec, "muscle_oblique": m_obl,
        "muscle_oblique_1265": _build_oblique_1265(dummy), "nerve_1265_royal": _build_nerve_1265_royal(dummy),
        "bone_rib": m_bn, "cartilage": m_ct, "tendon": m_td, "cavity_liner": m_cv,
        "diaphragm": m_dp, "lung_tissue": m_lg, "aorta_tissue": m_ao, "vena_cava": m_vn,
    }


def _build_oblique_1265(dummy: Any) -> bpy.types.Material:
    """V8 1265-only macro-crisp myofibril striations & wet specular breakup (leaves 0836/1076 `muscle_oblique` untouched)."""
    mat, nt, bsdf = _new_mat("Mat_Taser_Muscle_Oblique_1265")
    obj_raw, fvec = _obj_vec(nt, dummy), _obj_vec(nt, dummy, scale=(2.8, 2.0, 2.8), rot=(0.0, 0.42, 0.0))
    wv1, wv2 = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    for w, sc, ds, dt in ((wv1, 76.0, 2.3, 10.0), (wv2, 185.0, 1.5, 8.0)):
        w.wave_type, w.bands_direction = "BANDS", "DIAGONAL"
        w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value, w.inputs["Detail"].default_value = sc, ds, dt
        nt.links.new(fvec, w.inputs["Vector"])
    grain, micro = _noise(nt, fvec, 84.0, detail=9.0, rough=0.68), _noise(nt, obj_raw, 360.0, detail=8.0, rough=0.66)
    stri = _mix(nt, "FLOAT", 0.44, 0.0, 0.0, a_sock=_map_range(nt, wv1.outputs["Fac"], 0.14, 0.86, 0.0, 1.0, "SMOOTHSTEP"), b_sock=_map_range(nt, wv2.outputs["Fac"], 0.16, 0.84, 0.0, 1.0, "SMOOTHSTEP"))
    fib = _mix(nt, "FLOAT", 0.28, 0.0, 0.0, a_sock=stri, b_sock=grain)
    wet_m = _mix(nt, "FLOAT", 0.48, 0.0, 0.0, a_sock=fib, b_sock=micro)
    nt.links.new(_mix(nt, "RGBA", fib, (0.036, 0.0032, 0.0028, 1.0), (0.156, 0.0175, 0.014, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, wet_m, 0.12, 0.88, 0.19, 0.33, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
    if hasattr(bsdf, "subsurface_method"): bsdf.subsurface_method = "RANDOM_WALK_SKIN"
    _set_bsdf(bsdf, ((("Anisotropic",), 0.48), (("Specular IOR Level", "Specular"), 0.42), (("Subsurface Weight",), 0.34), (("Subsurface Scale",), 0.007), (("Subsurface Radius",), (1.0, 0.22, 0.14)), (("Coat Weight", "Clearcoat"), 0.80)))
    if "Coat Roughness" in bsdf.inputs: nt.links.new(_map_range(nt, micro, 0.18, 0.82, 0.055, 0.115, "SMOOTHSTEP"), bsdf.inputs["Coat Roughness"])
    _chain_bump(nt, _mix(nt, "FLOAT", 0.26, 0.0, 0.0, a_sock=fib, b_sock=micro), bsdf, 0.54, 0.00125); _apply_local_ao(nt, bsdf, (0.010, 0.0009, 0.0007, 1.0), 0.032)
    return mat


def _build_nerve_1265_royal(dummy: Any) -> bpy.types.Material:
    """V8 1265-only AgX rich royal-blue / electric-cyan nerve shader (`(0.06, 0.38, 1.0)`, `Em 3.8..5.1`, ZERO white clip!)."""
    mat = bpy.data.materials.get("Mat_Taser_Nerve_1265_RoyalBlue") or bpy.data.materials.new("Mat_Taser_Nerve_1265_RoyalBlue")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, sep = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(_obj_vec(nt, dummy), sep.inputs["Vector"])
    ph = nt.nodes.new("ShaderNodeValue"); ph.name, ph.label, ph.outputs[0].default_value = "PulsePhase", "PulsePhase", 0.0
    gn = nt.nodes.new("ShaderNodeValue"); gn.name, gn.label, gn.outputs[0].default_value = "PulseGain1265", "PulseGain1265", 1.0
    turb = _noise(nt, _obj_vec(nt, dummy, (28.0, 28.0, 28.0)), 4.2, detail=5.0, rough=0.56)
    z_w = _math(nt, "ADD", _math(nt, "ADD", _math(nt, "MULTIPLY", sep.outputs["Z"], v1=6.5), ph.outputs[0]), _map_range(nt, turb, 0.0, 1.0, -0.14, 0.14))
    d_n = _math(nt, "DIVIDE", _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", _math(nt, "FRACT", z_w), v1=0.5)), v1=0.26)
    bell = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=_math(nt, "MULTIPLY", d_n, d_n), clamp=True), v1=2.0, clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    core = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.55, clamp=True)
    c_rim = _mix(nt, "RGBA", _map_range(nt, core, 0.08, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (0.024, 0.18, 1.00, 1.0), (0.060, 0.38, 1.00, 1.0))
    c_out = _mix(nt, "RGBA", _math(nt, "MULTIPLY", core, bell, clamp=True), (0.0, 0.0, 0.0, 1.0), (0.11, 0.54, 1.00, 1.0), a_sock=c_rim)
    em_str = _math(nt, "MULTIPLY", _mix(nt, "FLOAT", bell, 0.0, 5.05, a_sock=_mix(nt, "FLOAT", core, 3.6, 4.4)), gn.outputs[0])
    em, tr = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(c_out, em.inputs["Color"]); nt.links.new(em_str, em.inputs["Strength"])
    mx, lp, mxs = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_map_range(nt, core, 0.04, 0.64, 0.36, 0.96, "SMOOTHSTEP"), mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"]); nt.links.new(mx.outputs["Shader"], mxs.inputs[1]); nt.links.new(tr.outputs["BSDF"], mxs.inputs[2]); nt.links.new(mxs.outputs["Shader"], out.inputs["Surface"])
    return mat
