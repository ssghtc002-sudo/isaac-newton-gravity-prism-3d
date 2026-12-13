"""flashbang_char_mats.py — Tactile Micro-Pore Skin, Deep Organic Fibrous Iris + Lid-Shadow Sclera, Warm Ivory Teeth (<= 345 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]


def _set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v

def _unlink_inputs(nt: Any, bsdf: Any, names: tuple[str, ...]) -> None:
    for nm in names:
        if nm in bsdf.inputs:
            for lk in list(bsdf.inputs[nm].links): nt.links.remove(lk)


def grade_matte_skin_mat(body_obj: Any) -> None:
    """Tactile multi-scale pore/crease skin (`Rough 0.46-0.58, Spec<=0.17, IOR 1.34`, ZERO under-eye/nostril plastic highlight)."""
    if not (body_obj and body_obj.material_slots and body_obj.material_slots[0].material):
        return
    mat = body_obj.material_slots[0].material = body_obj.material_slots[0].material.copy()
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    _unlink_inputs(nt, bsdf, (
        "Roughness", "Specular IOR Level", "Specular", "Coat Weight", "Clearcoat", "Coat Roughness",
        "Sheen Weight", "Sheen Tint", "Metallic", "Subsurface Weight", "Subsurface Scale", "Subsurface Radius",
        "Emission Color", "Emission Strength", "Transmission Weight", "IOR", "Normal",
    ))

    tc_p = nt.nodes.new("ShaderNodeTexCoord")
    ao_sk = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_sk.samples, ao_sk.only_local, ao_sk.inputs["Distance"].default_value = 16, True, 0.0050
    ao_fac = nt.nodes.new("ShaderNodeMapRange"); ao_fac.interpolation_type, ao_fac.clamp = "SMOOTHSTEP", True
    ao_fac.inputs["From Min"].default_value, ao_fac.inputs["From Max"].default_value = 0.42, 0.96
    nt.links.new(ao_sk.outputs["AO"], ao_fac.inputs["Value"])

    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
        gam, hsv, nm_s, mx_m, mx_ao = (nt.nodes.new(t) for t in ("ShaderNodeGamma", "ShaderNodeHueSaturation", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeMix"))
        gam.inputs["Gamma"].default_value = 1.08
        hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.503, 0.86, 0.87
        nm_s.inputs["Scale"].default_value, nm_s.inputs["Detail"].default_value, nm_s.inputs["Roughness"].default_value = 68.0, 6.0, 0.72
        mx_m.data_type, mx_m.blend_type, mx_m.inputs[0].default_value = "RGBA", "MULTIPLY", 0.14
        mx_ao.data_type, mx_ao.inputs[6].default_value = "RGBA", (0.028, 0.015, 0.009, 1.0)
        for a, b in (
            (src, gam.inputs["Color"]), (gam.outputs["Color"], hsv.inputs["Color"]),
            (tc_p.outputs["Object"], nm_s.inputs["Vector"]), (hsv.outputs["Color"], mx_m.inputs[6]),
            (nm_s.outputs["Fac"], mx_m.inputs[7]), (ao_fac.outputs["Result"], mx_ao.inputs[0]),
            (mx_m.outputs[2], mx_ao.inputs[7]), (mx_ao.outputs[2], bc),
        ):
            nt.links.new(a, b)
    else:
        bc.default_value = (0.24, 0.145, 0.092, 1.0)

    # High-frequency macro pores (Voronoi 1500 + Noise 520 + 220) + crisp lid/lip/knuckle creases (anisotropic 5.8x)
    mp_wr = nt.nodes.new("ShaderNodeMapping"); mp_wr.inputs["Scale"].default_value = (1.0, 1.0, 5.8)
    nt.links.new(tc_p.outputs["Object"], mp_wr.inputs["Vector"])
    vp1, np_hi, np_w, np_g = (nt.nodes.new(t) for t in ("ShaderNodeTexVoronoi", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeTexNoise"))
    vp1.feature, vp1.inputs["Scale"].default_value = "F1", 1500.0
    np_hi.inputs["Scale"].default_value, np_hi.inputs["Detail"].default_value, np_hi.inputs["Roughness"].default_value = 520.0, 9.0, 0.78
    np_w.inputs["Scale"].default_value, np_w.inputs["Detail"].default_value, np_w.inputs["Roughness"].default_value = 128.0, 8.0, 0.72
    np_g.inputs["Scale"].default_value, np_g.inputs["Detail"].default_value, np_g.inputs["Roughness"].default_value = 220.0, 10.0, 0.76
    mx_p1, mx_p2, mx_p3, bp_p, rmr, m_sp, m_sss = (nt.nodes.new(t) for t in (
        "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeBump", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMath",
    ))
    mx_p1.data_type, mx_p1.inputs[0].default_value = "FLOAT", 0.50
    mx_p2.data_type, mx_p2.inputs[0].default_value = "FLOAT", 0.46
    mx_p3.data_type, mx_p3.inputs[0].default_value = "FLOAT", 0.38
    bp_p.inputs["Strength"].default_value, bp_p.inputs["Distance"].default_value = 0.68, 0.00044
    rmr.clamp, rmr.inputs["From Min"].default_value, rmr.inputs["From Max"].default_value = True, 0.16, 0.84
    rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = 0.38, 0.52
    m_sp.operation, m_sp.inputs[1].default_value = "MULTIPLY", 0.20
    m_sss.operation, m_sss.inputs[1].default_value = "MULTIPLY", 0.22
    for a, b in (
        (tc_p.outputs["Object"], vp1.inputs["Vector"]), (tc_p.outputs["Object"], np_hi.inputs["Vector"]),
        (mp_wr.outputs["Vector"], np_w.inputs["Vector"]), (tc_p.outputs["Object"], np_g.inputs["Vector"]),
        (vp1.outputs["Distance"], mx_p1.inputs[2]), (np_hi.outputs["Fac"], mx_p1.inputs[3]),
        (mx_p1.outputs[0], mx_p2.inputs[2]), (np_g.outputs["Fac"], mx_p2.inputs[3]),
        (mx_p2.outputs[0], mx_p3.inputs[2]), (np_w.outputs["Fac"], mx_p3.inputs[3]),
        (mx_p3.outputs[0], bp_p.inputs["Height"]), (bp_p.outputs["Normal"], bsdf.inputs["Normal"]),
        (mx_p3.outputs[0], rmr.inputs["Value"]), (rmr.outputs["Result"], bsdf.inputs["Roughness"]),
        (ao_fac.outputs["Result"], m_sp.inputs[0]), (m_sp.outputs[0], bsdf.inputs["Specular IOR Level"]),
        (ao_fac.outputs["Result"], m_sss.inputs[0]), (m_sss.outputs[0], bsdf.inputs["Subsurface Weight"]),
    ):
        nt.links.new(a, b)
    if hasattr(bsdf, "subsurface_method"):
        bsdf.subsurface_method = "RANDOM_WALK_SKIN"
    _set_bsdf(bsdf, (
        ("IOR", 1.34), ("Specular Tint", (1.0, 0.86, 0.74, 1.0)), ("Coat Weight", 0.0), ("Sheen Weight", 0.0), ("Metallic", 0.0),
        ("Emission Strength", 0.0), ("Transmission Weight", 0.0),
        ("Subsurface Scale", 0.0010), ("Subsurface Radius", (1.0, 0.35, 0.20)),
    ))

    # Ultra-matte dark espresso scalp buzzcut under helmet (z > 1.720 & y > -0.032) so ZERO shiny bald scalp shows
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is not None and out.inputs["Surface"].is_linked:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc_p.outputs["Object"], sep.inputs["Vector"])
        mz = nt.nodes.new("ShaderNodeMapRange"); mz.interpolation_type, mz.clamp = "SMOOTHSTEP", True
        mz.inputs["From Min"].default_value, mz.inputs["From Max"].default_value = 1.720, 1.738
        my = nt.nodes.new("ShaderNodeMapRange"); my.interpolation_type, my.clamp = "SMOOTHSTEP", True
        my.inputs["From Min"].default_value, my.inputs["From Max"].default_value = -0.032, -0.008
        m_sc = nt.nodes.new("ShaderNodeMath"); m_sc.operation, m_sc.use_clamp = "MULTIPLY", True
        nt.links.new(sep.outputs["Z"], mz.inputs["Value"]); nt.links.new(sep.outputs["Y"], my.inputs["Value"])
        nt.links.new(mz.outputs["Result"], m_sc.inputs[0]); nt.links.new(my.outputs["Result"], m_sc.inputs[1])
        buzz = nt.nodes.new("ShaderNodeBsdfPrincipled")
        _set_bsdf(buzz, (("Base Color", (0.006, 0.004, 0.003, 1.0)), ("Roughness", 0.94), ("Specular IOR Level", 0.04), ("IOR", 1.02), ("Coat Weight", 0.0), ("Sheen Weight", 0.0)))
        orig_s = out.inputs["Surface"].links[0].from_socket; nt.links.remove(out.inputs["Surface"].links[0])
        mx_sh = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(m_sc.outputs["Value"], mx_sh.inputs["Fac"]); nt.links.new(orig_s, mx_sh.inputs[1])
        nt.links.new(buzz.outputs["BSDF"], mx_sh.inputs[2]); nt.links.new(mx_sh.outputs["Shader"], out.inputs["Surface"])


def _iris_coords(nt: Any, cx: float, cy: float, cz: float, r_ir: float, dual: bool) -> tuple[Any, Any, Any, Any]:
    """Return `(dn, dy, dx, dz)` in local object space normalized to true iris radius `r_ir` (~0.0058m)."""
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); xs = sep.outputs["X"]
    if dual:
        ax = nt.nodes.new("ShaderNodeMath"); ax.operation = "ABSOLUTE"; nt.links.new(xs, ax.inputs[0]); xs = ax.outputs["Value"]
    dx, dy, dz = (nt.nodes.new("ShaderNodeMath") for _ in range(3))
    for n, v, s in ((dx, abs(cx) if dual else cx, xs), (dy, cy, sep.outputs["Y"]), (dz, cz, sep.outputs["Z"])):
        n.operation, n.inputs[1].default_value = "SUBTRACT", v; nt.links.new(s, n.inputs[0])
    mx, mz, add, sq, dv = (nt.nodes.new("ShaderNodeMath") for _ in range(5))
    for n, op in ((mx, "MULTIPLY"), (mz, "MULTIPLY"), (add, "ADD"), (sq, "SQRT"), (dv, "DIVIDE")):
        n.operation = op
    dv.inputs[1].default_value = max(1e-4, float(r_ir))
    for a, b in ((dx.outputs[0], mx.inputs[0]), (dx.outputs[0], mx.inputs[1]), (dz.outputs[0], mz.inputs[0]), (dz.outputs[0], mz.inputs[1]), (mx.outputs[0], add.inputs[0]), (mz.outputs[0], add.inputs[1]), (add.outputs[0], sq.inputs[0]), (sq.outputs[0], dv.inputs[0])):
        nt.links.new(a, b)
    return dv.outputs[0], dy.outputs[0], dx.outputs[0], dz.outputs[0]


def _polar_vec(nt: Any, ux: Any, uz: Any, dn: Any, k_ang: float, k_rad: float) -> Any:
    mx, mz, mr = (nt.nodes.new("ShaderNodeMath") for _ in range(3))
    for n, s, k in ((mx, ux, k_ang), (mz, uz, k_ang), (mr, dn, k_rad)):
        n.operation, n.inputs[1].default_value = "MULTIPLY", k; nt.links.new(s, n.inputs[0])
    cb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(mx.outputs[0], cb.inputs["X"]); nt.links.new(mz.outputs[0], cb.inputs["Y"]); nt.links.new(mr.outputs[0], cb.inputs["Z"])
    return cb.outputs["Vector"]


def _upper_lid_shadow_fac(nt: Any, dz: Any, dist_ao: float, top_lo: float, top_hi: float, min_sh: float) -> Any:
    """Combine geometric upper-lid vertical shadow gradient (top 25% of eye) + scene AmbientOcclusion (`only_local=False`)."""
    grad = nt.nodes.new("ShaderNodeMapRange"); grad.interpolation_type, grad.clamp = "SMOOTHSTEP", True
    grad.inputs["From Min"].default_value, grad.inputs["From Max"].default_value = top_lo, top_hi
    grad.inputs["To Min"].default_value, grad.inputs["To Max"].default_value = 1.0, min_sh
    nt.links.new(dz, grad.inputs["Value"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 12, False, dist_ao
    ao_m = nt.nodes.new("ShaderNodeMapRange"); ao_m.interpolation_type, ao_m.clamp = "SMOOTHSTEP", True
    ao_m.inputs["From Min"].default_value, ao_m.inputs["From Max"].default_value = 0.15, 0.92
    ao_m.inputs["To Min"].default_value, ao_m.inputs["To Max"].default_value = 0.42, 1.0
    nt.links.new(ao.outputs["AO"], ao_m.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation, mul.use_clamp = "MULTIPLY", True
    nt.links.new(grad.outputs["Result"], mul.inputs[0]); nt.links.new(ao_m.outputs["Result"], mul.inputs[1])
    return mul.outputs[0]


def build_eye_mats(tag: str, cx: float, cy: float, cz: float, r_ir: float, dual: bool) -> tuple[Any, Any]:
    """Deep organic radial-fibrous iris (dark umber crypts, ZERO bright white-rimmed dots) + lid-shadowed ivory sclera w/ corner capillaries."""
    r_true = 0.0058
    m_ir = bpy.data.materials.new(f"Mat_FBEyeIris_{tag}"); m_ir.use_nodes = True; nt = m_ir.node_tree; nt.nodes.clear()
    out, bsdf, lp, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    dn, _, dx, dz = _iris_coords(nt, cx, cy, cz, r_true, dual)

    pc_v = nt.nodes.new("ShaderNodeValue"); pc_v.name, pc_v.outputs[0].default_value = "PupilConstrict", 1.0
    eg_v = nt.nodes.new("ShaderNodeValue"); eg_v.name, eg_v.outputs[0].default_value = "IrisEmitGain", 0.040
    dn_p = nt.nodes.new("ShaderNodeMath"); dn_p.operation = "MULTIPLY"
    nt.links.new(dn, dn_p.inputs[0]); nt.links.new(pc_v.outputs[0], dn_p.inputs[1])

    p_mask = nt.nodes.new("ShaderNodeMapRange"); p_mask.interpolation_type, p_mask.clamp = "SMOOTHSTEP", True
    p_mask.inputs["From Min"].default_value, p_mask.inputs["From Max"].default_value = 0.28, 0.315
    nt.links.new(dn_p.outputs[0], p_mask.inputs["Value"])
    limb = nt.nodes.new("ShaderNodeMapRange"); limb.interpolation_type, limb.clamp = "SMOOTHSTEP", True
    limb.inputs["From Min"].default_value, limb.inputs["From Max"].default_value, limb.inputs["To Min"].default_value, limb.inputs["To Max"].default_value = 0.78, 0.97, 1.0, 0.0
    nt.links.new(dn, limb.inputs["Value"])

    r_safe, r_raw, ux, uz = (nt.nodes.new("ShaderNodeMath") for _ in range(4))
    r_safe.operation, r_safe.inputs[1].default_value, r_raw.operation, r_raw.inputs[1].default_value = "MAXIMUM", 0.0001, "MULTIPLY", r_true
    ux.operation = uz.operation = "DIVIDE"
    nt.links.new(dn, r_raw.inputs[0]); nt.links.new(r_raw.outputs[0], r_safe.inputs[0])
    nt.links.new(dx, ux.inputs[0]); nt.links.new(r_safe.outputs[0], ux.inputs[1])
    nt.links.new(dz, uz.inputs[0]); nt.links.new(r_safe.outputs[0], uz.inputs[1])

    n_f1, n_f2, n_cw, v_cr = (nt.nodes.new(t) for t in ("ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeTexVoronoi"))
    n_f1.inputs["Scale"].default_value, n_f1.inputs["Detail"].default_value, n_f1.inputs["Roughness"].default_value, n_f1.inputs["Distortion"].default_value = 1.0, 9.0, 0.72, 0.32
    n_f2.inputs["Scale"].default_value, n_f2.inputs["Detail"].default_value, n_f2.inputs["Roughness"].default_value = 1.0, 7.0, 0.70
    n_cw.inputs["Scale"].default_value, n_cw.inputs["Detail"].default_value, n_cw.inputs["Roughness"].default_value = 1.0, 4.0, 0.55
    v_cr.feature, v_cr.inputs["Scale"].default_value = "F1", 1.0
    nt.links.new(_polar_vec(nt, ux.outputs[0], uz.outputs[0], dn, 11.5, 1.4), n_f1.inputs["Vector"])
    nt.links.new(_polar_vec(nt, ux.outputs[0], uz.outputs[0], dn, 22.0, 2.4), n_f2.inputs["Vector"])
    nt.links.new(_polar_vec(nt, ux.outputs[0], uz.outputs[0], dn, 3.2, 0.4), n_cw.inputs["Vector"])
    nt.links.new(_polar_vec(nt, ux.outputs[0], uz.outputs[0], dn, 8.8, 1.5), v_cr.inputs["Vector"])

    f_mix = nt.nodes.new("ShaderNodeMix"); f_mix.data_type, f_mix.inputs[0].default_value = "FLOAT", 0.42
    nt.links.new(n_f1.outputs["Fac"], f_mix.inputs[2]); nt.links.new(n_f2.outputs["Fac"], f_mix.inputs[3])
    cw_off, dn_w, c_sub, c_ab = (nt.nodes.new("ShaderNodeMath") for _ in range(4))
    cw_off.operation, cw_off.inputs[1].default_value = "MULTIPLY", 0.12
    dn_w.operation, c_sub.operation, c_sub.inputs[1].default_value, c_ab.operation = "ADD", "SUBTRACT", 0.50, "ABSOLUTE"
    nt.links.new(n_cw.outputs["Fac"], cw_off.inputs[0]); nt.links.new(dn, dn_w.inputs[0]); nt.links.new(cw_off.outputs[0], dn_w.inputs[1])
    nt.links.new(dn_w.outputs[0], c_sub.inputs[0]); nt.links.new(c_sub.outputs[0], c_ab.inputs[0])
    coll = nt.nodes.new("ShaderNodeMapRange"); coll.interpolation_type, coll.clamp = "SMOOTHSTEP", True
    coll.inputs["From Min"].default_value, coll.inputs["From Max"].default_value, coll.inputs["To Min"].default_value, coll.inputs["To Max"].default_value = 0.0, 0.090, 0.72, 0.0
    nt.links.new(c_ab.outputs[0], coll.inputs["Value"])

    # Soft DARK deep-umber radial Fuchs' crypt pits (Base Color + Roughness ONLY — NEVER sharp crater bump rims!)
    crypt = nt.nodes.new("ShaderNodeMapRange"); crypt.interpolation_type, crypt.clamp = "SMOOTHSTEP", True
    crypt.inputs["From Min"].default_value, crypt.inputs["From Max"].default_value, crypt.inputs["To Min"].default_value, crypt.inputs["To Max"].default_value = 0.08, 0.36, 0.0, 1.0
    nt.links.new(v_cr.outputs["Distance"], crypt.inputs["Value"])
    f_fac = nt.nodes.new("ShaderNodeMapRange"); f_fac.interpolation_type, f_fac.clamp = "SMOOTHSTEP", True
    f_fac.inputs["From Min"].default_value, f_fac.inputs["From Max"].default_value = 0.24, 0.76
    nt.links.new(f_mix.outputs[0], f_fac.inputs["Value"])

    lid_ir = _upper_lid_shadow_fac(nt, dz, 0.0085, 0.0012, 0.0056, 0.34)
    c_str, c_col, c_cr, c_lim, c_sh, c_fin = (nt.nodes.new("ShaderNodeMix") for _ in range(6))
    for n in (c_str, c_col, c_cr, c_lim, c_sh, c_fin): n.data_type = "RGBA"
    c_str.inputs[6].default_value, c_str.inputs[7].default_value = (0.018, 0.008, 0.0025, 1.0), (0.22, 0.105, 0.020, 1.0)
    c_col.inputs[7].default_value = (0.33, 0.160, 0.030, 1.0)
    c_cr.inputs[6].default_value = (0.008, 0.003, 0.001, 1.0)
    c_lim.inputs[6].default_value = (0.004, 0.002, 0.002, 1.0)
    c_sh.inputs[6].default_value = (0.006, 0.003, 0.0015, 1.0)
    c_fin.inputs[6].default_value = (0.0, 0.0, 0.0, 1.0)
    for a, b in (
        (f_fac.outputs["Result"], c_str.inputs[0]), (coll.outputs["Result"], c_col.inputs[0]), (c_str.outputs[2], c_col.inputs[6]),
        (crypt.outputs["Result"], c_cr.inputs[0]), (c_col.outputs[2], c_cr.inputs[7]),
        (limb.outputs["Result"], c_lim.inputs[0]), (c_cr.outputs[2], c_lim.inputs[7]),
        (lid_ir, c_sh.inputs[0]), (c_lim.outputs[2], c_sh.inputs[7]),
        (p_mask.outputs["Result"], c_fin.inputs[0]), (c_sh.outputs[2], c_fin.inputs[7]), (c_fin.outputs[2], bsdf.inputs["Base Color"]),
    ):
        nt.links.new(a, b)

    em_ring, em_s, em_sh, sp_s, h_add = (nt.nodes.new("ShaderNodeMath") for _ in range(5))
    for n, op in ((em_ring, "MULTIPLY"), (em_s, "MULTIPLY"), (em_sh, "MULTIPLY"), (sp_s, "MULTIPLY"), (h_add, "ADD")): n.operation = op
    sp_s.inputs[1].default_value = 0.09
    r_cr = nt.nodes.new("ShaderNodeMapRange"); r_cr.clamp = True
    r_cr.inputs["From Min"].default_value, r_cr.inputs["From Max"].default_value, r_cr.inputs["To Min"].default_value, r_cr.inputs["To Max"].default_value = 0.0, 1.0, 0.42, 0.28
    nt.links.new(crypt.outputs["Result"], r_cr.inputs["Value"]); nt.links.new(r_cr.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(p_mask.outputs["Result"], em_ring.inputs[0]); nt.links.new(limb.outputs["Result"], em_ring.inputs[1])
    nt.links.new(em_ring.outputs[0], em_s.inputs[0]); nt.links.new(eg_v.outputs[0], em_s.inputs[1])
    nt.links.new(em_s.outputs[0], em_sh.inputs[0]); nt.links.new(lid_ir, em_sh.inputs[1])
    nt.links.new(p_mask.outputs["Result"], sp_s.inputs[0])
    nt.links.new(c_sh.outputs[2], bsdf.inputs["Emission Color"]); nt.links.new(em_sh.outputs[0], bsdf.inputs["Emission Strength"])
    nt.links.new(sp_s.outputs[0], bsdf.inputs["Specular IOR Level"])
    _set_bsdf(bsdf, (("Coat Weight", 0.0),))
    # Smooth radial fiber micro-bump ONLY (NO Voronoi crater rim -> ZERO white-rimmed oval dots!)
    nt.links.new(f_mix.outputs[0], h_add.inputs[0]); nt.links.new(coll.outputs["Result"], h_add.inputs[1])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.30, 0.00012
    nt.links.new(h_add.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    for a, b in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)

    # Warm ivory sclera `(0.90,0.85,0.80)` + fine corner capillaries + soft top-25% upper-lid shadow + glassy corneal Fresnel
    m_sc = bpy.data.materials.new(f"Mat_FBEyeSclera_{tag}"); m_sc.use_nodes = True; nt2 = m_sc.node_tree; nt2.nodes.clear()
    out2, bsdf2, tr2, gls2, lp2, lw2, mx_c, mx_sc, mx_sh, mr = (nt2.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMapRange"))
    d2, y2, _, dz2 = _iris_coords(nt2, cx, cy, cz, r_true, dual)
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 0.98, 1.14, 1.0, 0.0
    lty, mulc, mulf, addf = (nt2.nodes.new("ShaderNodeMath") for _ in range(4))
    lty.operation, lty.inputs[1].default_value = "LESS_THAN", 0.006
    mulc.operation, mulc.use_clamp = "MULTIPLY", True
    mulf.operation, mulf.use_clamp, mulf.inputs[1].default_value = "MULTIPLY", True, 0.30
    addf.operation, addf.use_clamp, addf.inputs[1].default_value = "ADD", True, 0.018
    lw2.inputs["Blend"].default_value, gls2.inputs["Roughness"].default_value = 0.32, 0.008

    # Subtle outer corner capillaries + rosy canthus gradient + soft top-20% upper-lid cast shadow
    tc_v, n_v = nt2.nodes.new("ShaderNodeTexCoord"), nt2.nodes.new("ShaderNodeTexNoise")
    n_v.inputs["Scale"].default_value, n_v.inputs["Detail"].default_value, n_v.inputs["Roughness"].default_value, n_v.inputs["Distortion"].default_value = 260.0, 7.0, 0.68, 2.2
    nt2.links.new(tc_v.outputs["Object"], n_v.inputs["Vector"])
    v_sub, v_ab, v_mul = (nt2.nodes.new("ShaderNodeMath") for _ in range(3))
    v_sub.operation, v_sub.inputs[1].default_value, v_ab.operation, v_mul.operation, v_mul.use_clamp = "SUBTRACT", 0.50, "ABSOLUTE", "MULTIPLY", True
    v_mr, v_mask = nt2.nodes.new("ShaderNodeMapRange"), nt2.nodes.new("ShaderNodeMapRange")
    v_mr.interpolation_type, v_mr.clamp, v_mr.inputs["From Min"].default_value, v_mr.inputs["From Max"].default_value, v_mr.inputs["To Min"].default_value, v_mr.inputs["To Max"].default_value = "SMOOTHSTEP", True, 0.0, 0.022, 0.24, 0.0
    v_mask.interpolation_type, v_mask.clamp, v_mask.inputs["From Min"].default_value, v_mask.inputs["From Max"].default_value = "SMOOTHSTEP", True, 1.32, 1.95
    nt2.links.new(n_v.outputs["Fac"], v_sub.inputs[0]); nt2.links.new(v_sub.outputs[0], v_ab.inputs[0])
    nt2.links.new(v_ab.outputs[0], v_mr.inputs["Value"]); nt2.links.new(d2, v_mask.inputs["Value"])
    nt2.links.new(v_mr.outputs["Result"], v_mul.inputs[0]); nt2.links.new(v_mask.outputs["Result"], v_mul.inputs[1])

    mr_pk = nt2.nodes.new("ShaderNodeMapRange"); mr_pk.interpolation_type, mr_pk.clamp = "SMOOTHSTEP", True
    mr_pk.inputs["From Min"].default_value, mr_pk.inputs["From Max"].default_value = 1.75, 2.45
    mx_pk, mx_cap, mx_lsh = (nt2.nodes.new("ShaderNodeMix") for _ in range(3))
    for n in (mx_pk, mx_cap, mx_lsh): n.data_type = "RGBA"
    mx_pk.inputs[6].default_value, mx_pk.inputs[7].default_value = (0.90, 0.85, 0.80, 1.0), (0.78, 0.50, 0.46, 1.0)
    mx_cap.inputs[7].default_value = (0.56, 0.12, 0.10, 1.0)
    mx_lsh.inputs[6].default_value = (0.14, 0.11, 0.095, 1.0)
    lid_sc = _upper_lid_shadow_fac(nt2, dz2, 0.0095, 0.0014, 0.0060, 0.32)
    em_sc = nt2.nodes.new("ShaderNodeMath"); em_sc.operation, em_sc.inputs[1].default_value = "MULTIPLY", 0.015
    nt2.links.new(lid_sc, em_sc.inputs[0])
    for a, b in (
        (d2, mr_pk.inputs["Value"]), (mr_pk.outputs["Result"], mx_pk.inputs[0]),
        (v_mul.outputs[0], mx_cap.inputs[0]), (mx_pk.outputs[2], mx_cap.inputs[6]),
        (lid_sc, mx_lsh.inputs[0]), (mx_cap.outputs[2], mx_lsh.inputs[7]), (mx_lsh.outputs[2], bsdf2.inputs["Base Color"]),
        (em_sc.outputs[0], bsdf2.inputs["Emission Strength"]),
    ):
        nt2.links.new(a, b)
    _set_bsdf(bsdf2, (("Roughness", 0.09), ("Coat Weight", 1.0), ("Coat Roughness", 0.010), ("Emission Color", (0.88, 0.83, 0.78, 1.0))))
    for a, b in ((d2, mr.inputs["Value"]), (y2, lty.inputs[0]), (mr.outputs["Result"], mulc.inputs[0]), (lty.outputs[0], mulc.inputs[1]), (lw2.outputs["Fresnel"], mulf.inputs[0]), (mulf.outputs[0], addf.inputs[0]), (addf.outputs[0], mx_c.inputs["Fac"]), (tr2.outputs["BSDF"], mx_c.inputs[1]), (gls2.outputs["BSDF"], mx_c.inputs[2]), (mulc.outputs[0], mx_sc.inputs["Fac"]), (bsdf2.outputs["BSDF"], mx_sc.inputs[1]), (mx_c.outputs["Shader"], mx_sc.inputs[2]), (lp2.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (mx_sc.outputs["Shader"], mx_sh.inputs[1]), (tr2.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out2.inputs["Surface"])):
        nt2.links.new(a, b)
    return m_ir, m_sc


def rebuild_dark_lash_brow_mat(obj: Any, color: tuple[float, float, float, float] = (0.012, 0.009, 0.007, 1.0), is_brow: bool = False) -> None:
    """Fallback matte espresso keratin shader."""
    _ = is_brow
    for idx, slot in enumerate(obj.material_slots):
        if not slot.material or not slot.material.use_nodes: continue
        mat = slot.material.copy(); obj.data.materials[idx] = mat; nt = mat.node_tree; nt.nodes.clear()
        out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        _set_bsdf(bsdf, (("Base Color", color), ("Roughness", 0.62), ("Specular IOR Level", 0.10), ("Coat Weight", 0.0)))
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def grade_warm_ivory_teeth(obj: Any) -> None:
    """Warm shadowed ivory teeth `(0.22,0.185,0.145)` + strong upper-lip/oral AO (ZERO chalk glare)."""
    for idx, slot in enumerate(obj.material_slots):
        if not slot.material or not slot.material.use_nodes: continue
        mat = slot.material.copy(); obj.data.materials[idx] = mat; nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None: continue
        bc = bsdf.inputs["Base Color"]
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 16, False, 0.022
        ao_r = nt.nodes.new("ShaderNodeMapRange"); ao_r.interpolation_type, ao_r.clamp = "SMOOTHSTEP", True
        ao_r.inputs["From Min"].default_value, ao_r.inputs["From Max"].default_value, ao_r.inputs["To Min"].default_value, ao_r.inputs["To Max"].default_value = 0.14, 0.90, 0.12, 1.0
        nt.links.new(ao.outputs["AO"], ao_r.inputs["Value"])
        mx_ao = nt.nodes.new("ShaderNodeMix"); mx_ao.data_type, mx_ao.inputs[6].default_value = "RGBA", (0.055, 0.042, 0.030, 1.0)
        if bc.is_linked:
            src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
            sep_c = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(src, sep_c.inputs["Color"])
            rg = nt.nodes.new("ShaderNodeMath"); rg.operation = "SUBTRACT"; nt.links.new(sep_c.outputs["Red"], rg.inputs[0]); nt.links.new(sep_c.outputs["Green"], rg.inputs[1])
            gum_m = nt.nodes.new("ShaderNodeMapRange"); gum_m.interpolation_type, gum_m.clamp = "SMOOTHSTEP", True
            gum_m.inputs["From Min"].default_value, gum_m.inputs["From Max"].default_value = 0.08, 0.20; nt.links.new(rg.outputs[0], gum_m.inputs["Value"])
            mx_en = nt.nodes.new("ShaderNodeMix"); mx_en.data_type, mx_en.inputs[6].default_value, mx_en.inputs[7].default_value = "RGBA", (0.22, 0.185, 0.145, 1.0), (0.042, 0.014, 0.012, 1.0)
            nt.links.new(gum_m.outputs["Result"], mx_en.inputs[0]); nt.links.new(mx_en.outputs[2], mx_ao.inputs[7])
        else: mx_ao.inputs[7].default_value = (0.22, 0.185, 0.145, 1.0)
        nt.links.new(ao_r.outputs["Result"], mx_ao.inputs[0]); nt.links.new(mx_ao.outputs[2], bc)
        _set_bsdf(bsdf, (("Roughness", 0.24), ("Specular IOR Level", 0.14), ("Coat Weight", 0.02), ("Coat Roughness", 0.18), ("Subsurface Weight", 0.14), ("Subsurface Scale", 0.0012), ("Emission Strength", 0.0)))


def grade_mat_hsv(obj: Any, sat: float, val: float, rough: float, spec: float) -> None:
    """Route teeth to warm enamel or tongue/palate (`sat < 0`) to recessed dark mucosal oral backing."""
    if sat < 0.0:
        for idx, slot in enumerate(obj.material_slots):
            if not slot.material or not slot.material.use_nodes: continue
            mat = slot.material.copy(); obj.data.materials[idx] = mat; nt = mat.node_tree; nt.nodes.clear()
            out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
            _set_bsdf(bsdf, (("Base Color", (0.048, 0.014, 0.013, 1.0)), ("Roughness", 0.28), ("Specular IOR Level", 0.12), ("Coat Weight", 0.28), ("Coat Roughness", 0.18), ("Emission Strength", 0.0)))
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return
    _ = (val, rough, spec); grade_warm_ivory_teeth(obj)
