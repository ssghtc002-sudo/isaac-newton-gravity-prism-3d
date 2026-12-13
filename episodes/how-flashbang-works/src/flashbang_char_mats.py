"""flashbang_char_mats.py — Photoreal Eye (Pitch-Black Pupil + Radial Stroma) & Matte Espresso Hair/Brow Shaders."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]


def _set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def build_short_hair_mat(mhclo_dir: Path) -> Any:
    """Deep matte dark espresso hair (Base Color direct, Alpha-only texture, Rough=0.84, Spec=0.05, ZERO sheen/coat)."""
    mat = bpy.data.materials.new("Mat_FB_DummyShortHair"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.005, 0.003, 1.0)
    tex_p = mhclo_dir / "hair_short04" / "short04_diffuse.png"
    if tex_p.is_file():
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(tex_p), check_existing=True)
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    _set_bsdf(bsdf, (("Roughness", 0.84), ("Specular IOR Level", 0.05), ("Sheen Weight", 0.0), ("Coat Weight", 0.0)))
    tc, mp, ns, bp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    mp.inputs["Scale"].default_value = (210.0, 210.0, 28.0)
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 7.0, 8.0, 0.68
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.24, 0.0005
    for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (ns.outputs["Fac"], bp.inputs["Height"]), (bp.outputs["Normal"], bsdf.inputs["Normal"])):
        nt.links.new(a, b)
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    for a, b in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    return mat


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


def build_eye_mats(tag: str, cx: float, cy: float, cz: float, r_ir: float, dual: bool) -> tuple[Any, Any]:
    """Photoreal iris (TRUE pitch-black pupil, 0.0 emission/spec inside pupil, ARCTAN2 radial stroma) + glossy cornea."""
    r_true = 0.0058
    m_ir = bpy.data.materials.new(f"Mat_FBEyeIris_{tag}"); m_ir.use_nodes = True; nt = m_ir.node_tree; nt.nodes.clear()
    out, bsdf, lp, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    dn, _, dx, dz = _iris_coords(nt, cx, cy, cz, r_true, dual)

    pc_v = nt.nodes.new("ShaderNodeValue"); pc_v.name, pc_v.outputs[0].default_value = "PupilConstrict", 1.0
    eg_v = nt.nodes.new("ShaderNodeValue"); eg_v.name, eg_v.outputs[0].default_value = "IrisEmitGain", 0.020
    dn_p = nt.nodes.new("ShaderNodeMath"); dn_p.operation = "MULTIPLY"
    nt.links.new(dn, dn_p.inputs[0]); nt.links.new(pc_v.outputs[0], dn_p.inputs[1])

    # Strict pupil mask: 0.0 strictly inside pitch-black pupil (dn_p <= 0.31), 1.0 on iris stroma (dn_p >= 0.36)
    p_mask = nt.nodes.new("ShaderNodeMapRange"); p_mask.interpolation_type, p_mask.clamp = "SMOOTHSTEP", True
    p_mask.inputs["From Min"].default_value, p_mask.inputs["From Max"].default_value = 0.31, 0.36
    p_mask.inputs["To Min"].default_value, p_mask.inputs["To Max"].default_value = 0.0, 1.0
    nt.links.new(dn_p.outputs[0], p_mask.inputs["Value"])

    # Outer limbal ring darkening (dark espresso ring at dn in [0.80..1.00], fading cleanly past 1.00)
    limb = nt.nodes.new("ShaderNodeMapRange"); limb.interpolation_type, limb.clamp = "SMOOTHSTEP", True
    limb.inputs["From Min"].default_value, limb.inputs["From Max"].default_value = 0.78, 1.00
    limb.inputs["To Min"].default_value, limb.inputs["To Max"].default_value = 1.0, 0.08
    nt.links.new(dn, limb.inputs["Value"])

    # Radial fibrous iris stroma via ARCTAN2(dz, dx) + radial noise crypts & furrows
    ang = nt.nodes.new("ShaderNodeMath"); ang.operation = "ARCTAN2"
    nt.links.new(dz, ang.inputs[0]); nt.links.new(dx, ang.inputs[1])
    am1, am2 = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    am1.operation, am1.inputs[1].default_value = "MULTIPLY", 14.0
    am2.operation, am2.inputs[1].default_value = "MULTIPLY", 3.2
    nt.links.new(ang.outputs[0], am1.inputs[0]); nt.links.new(dn, am2.inputs[0])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(am1.outputs[0], comb.inputs["X"]); nt.links.new(am2.outputs[0], comb.inputs["Y"])
    n_fib = nt.nodes.new("ShaderNodeTexNoise")
    n_fib.inputs["Scale"].default_value, n_fib.inputs["Detail"].default_value = 3.0, 7.0
    n_fib.inputs["Roughness"].default_value, n_fib.inputs["Distortion"].default_value = 0.68, 0.38
    nt.links.new(comb.outputs["Vector"], n_fib.inputs["Vector"])

    # Stroma color: deep espresso/umber crypts -> warm hazel-amber fibers -> dark limbal border -> TRUE (0,0,0) pupil!
    f_fac = nt.nodes.new("ShaderNodeMapRange"); f_fac.interpolation_type, f_fac.clamp = "SMOOTHSTEP", True
    f_fac.inputs["From Min"].default_value, f_fac.inputs["From Max"].default_value = 0.24, 0.78
    nt.links.new(n_fib.outputs["Fac"], f_fac.inputs["Value"])
    c_str = nt.nodes.new("ShaderNodeMix"); c_str.data_type = "RGBA"
    c_str.inputs[6].default_value, c_str.inputs[7].default_value = (0.024, 0.011, 0.004, 1.0), (0.24, 0.118, 0.028, 1.0)
    nt.links.new(f_fac.outputs["Result"], c_str.inputs[0])

    c_lim = nt.nodes.new("ShaderNodeMix"); c_lim.data_type = "RGBA"
    c_lim.inputs[6].default_value = (0.006, 0.003, 0.0015, 1.0)
    nt.links.new(limb.outputs["Result"], c_lim.inputs[0]); nt.links.new(c_str.outputs[2], c_lim.inputs[7])

    c_fin = nt.nodes.new("ShaderNodeMix"); c_fin.data_type = "RGBA"
    c_fin.inputs[6].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(p_mask.outputs["Result"], c_fin.inputs[0]); nt.links.new(c_lim.outputs[2], c_fin.inputs[7])
    nt.links.new(c_fin.outputs[2], bsdf.inputs["Base Color"])

    # Mask Emission & Specular strictly to iris ring (ZERO inside pupil!)
    em_ring, em_s, sp_s = (nt.nodes.new("ShaderNodeMath") for _ in range(3))
    for n in (em_ring, em_s, sp_s):
        n.operation = "MULTIPLY"
    sp_s.inputs[1].default_value = 0.22
    nt.links.new(p_mask.outputs["Result"], em_ring.inputs[0]); nt.links.new(limb.outputs["Result"], em_ring.inputs[1])
    nt.links.new(em_ring.outputs[0], em_s.inputs[0]); nt.links.new(eg_v.outputs[0], em_s.inputs[1])
    nt.links.new(p_mask.outputs["Result"], sp_s.inputs[0])
    nt.links.new(c_lim.outputs[2], bsdf.inputs["Emission Color"])
    nt.links.new(em_s.outputs[0], bsdf.inputs["Emission Strength"])
    nt.links.new(sp_s.outputs[0], bsdf.inputs["Specular IOR Level"])
    _set_bsdf(bsdf, (("Roughness", 0.24), ("Coat Weight", 0.0)))

    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.14, 0.00012
    nt.links.new(n_fib.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    for a, b in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)

    # Glossy wet cornea window over r_true + warm ivory sclera
    m_sc = bpy.data.materials.new(f"Mat_FBEyeSclera_{tag}"); m_sc.use_nodes = True; nt2 = m_sc.node_tree; nt2.nodes.clear()
    out2, bsdf2, tr2, gls2, lp2, lw2, mx_c, mx_sc, mx_sh, mr = (nt2.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMapRange"))
    d2, y2, _, _ = _iris_coords(nt2, cx, cy, cz, r_true, dual)
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 1.02, 1.16, 1.0, 0.0
    lty, mulc, mulf = (nt2.nodes.new("ShaderNodeMath") for _ in range(3))
    lty.operation, lty.inputs[1].default_value = "LESS_THAN", 0.008
    mulc.operation, mulc.use_clamp, mulf.operation, mulf.use_clamp, mulf.inputs[1].default_value = "MULTIPLY", True, "MULTIPLY", True, 0.34
    lw2.inputs["Blend"].default_value, gls2.inputs["Roughness"].default_value = 0.28, 0.006
    _set_bsdf(bsdf2, (("Base Color", (0.94, 0.90, 0.87, 1.0)), ("Roughness", 0.14), ("Coat Weight", 0.65), ("Coat Roughness", 0.02), ("Emission Color", (0.94, 0.90, 0.87, 1.0)), ("Emission Strength", 0.022)))
    for a, b in ((d2, mr.inputs["Value"]), (y2, lty.inputs[0]), (mr.outputs["Result"], mulc.inputs[0]), (lty.outputs[0], mulc.inputs[1]), (lw2.outputs["Fresnel"], mulf.inputs[0]), (mulf.outputs[0], mx_c.inputs["Fac"]), (tr2.outputs["BSDF"], mx_c.inputs[1]), (gls2.outputs["BSDF"], mx_c.inputs[2]), (mulc.outputs[0], mx_sc.inputs["Fac"]), (bsdf2.outputs["BSDF"], mx_sc.inputs[1]), (mx_c.outputs["Shader"], mx_sc.inputs[2]), (lp2.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (mx_sc.outputs["Shader"], mx_sh.inputs[1]), (tr2.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out2.inputs["Surface"])):
        nt2.links.new(a, b)
    return m_ir, m_sc


def grade_dark_hair_mat(obj: Any, color: tuple[float, float, float, float] = (0.009, 0.0055, 0.0035, 1.0), rough: float = 0.84, spec: float = 0.05) -> None:
    """Force eyebrows/eyelashes to natural matte dark espresso while preserving painted Alpha mask."""
    for idx, slot in enumerate(obj.material_slots):
        if not slot.material or not slot.material.use_nodes:
            continue
        mat = slot.material.copy(); obj.data.materials[idx] = mat; nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        bc = bsdf.inputs["Base Color"]
        if bc.is_linked:
            nt.links.remove(bc.links[0])
        bc.default_value = color
        _set_bsdf(bsdf, (("Roughness", rough), ("Specular IOR Level", spec), ("Sheen Weight", 0.0), ("Coat Weight", 0.0)))


def grade_mat_hsv(obj: Any, sat: float, val: float, rough: float, spec: float) -> None:
    """HSV-grade copied mesh material (used for darkened recessed teeth/gums)."""
    for idx, slot in enumerate(obj.material_slots):
        if not slot.material or not slot.material.use_nodes:
            continue
        mat = slot.material.copy(); obj.data.materials[idx] = mat; nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        bc = bsdf.inputs["Base Color"]
        if bc.is_linked:
            src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = float(sat), float(val)
            nt.links.new(src, hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
        else:
            bc.default_value = (0.015, 0.010, 0.007, 1.0)
        _set_bsdf(bsdf, (("Roughness", rough), ("Specular IOR Level", spec), ("Coat Weight", 0.0)))
