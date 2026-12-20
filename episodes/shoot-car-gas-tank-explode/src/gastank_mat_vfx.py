"""gastank_mat_vfx.py — TIR-Proof Crystal-Clear Golden-Amber Petrol, Meniscus & Organic Feathered Hydrocarbon Vapor (<= 280 lines)."""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import gastank_contract as C  # noqa: E402
import gastank_mat_leak as ML  # noqa: E402
import studio_animation as SA  # noqa: E402


def _new_empty_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return mat, nt, out


def obj_coord(nt: Any, root_obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> tuple[Any, Any]:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root_obj is not None:
        tc.object = root_obj
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"], mp


def shadow_bypass(nt: Any, out: Any, surface_sock: Any) -> Any:
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(surface_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mx


def kf_val(val_node: Any, mat: Any, samples: list[tuple[int, float]]) -> None:
    sock = val_node.outputs[0]
    for f, v in samples:
        sock.default_value = float(v)
        sock.keyframe_insert("default_value", frame=int(f))
    ad = getattr(mat.node_tree, "animation_data", None)
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def abs_dot_ni_pow(nt: Any, exp_val: float) -> Any:
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0])
    nt.links.new(geo.outputs["Incoming"], dot.inputs[1])
    ab, pw = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    ab.operation, pw.operation, pw.use_clamp = "ABSOLUTE", "POWER", True
    pw.inputs[1].default_value = float(exp_val)
    nt.links.new(dot.outputs["Value"], ab.inputs[0])
    nt.links.new(ab.outputs["Value"], pw.inputs[0])
    return pw.outputs["Value"]


def _build_gasoline_liquid_and_meniscus(tank_root: Any) -> tuple[Any, Any]:
    """TIR-proof crystal-clear golden-amber petrol + true IOR 1.44 glossy translucent Fresnel meniscus (ZERO matte ribbon!)."""
    mat, nt, out = _new_empty_mat("Mat_GT_Gasoline_Liquid")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tr_amb = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr_amb.inputs["Color"].default_value = (1.0, 0.88, 0.48, 1.0)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (1.0, 0.96, 0.82, 1.0), 0.022

    fr_l = nt.nodes.new("ShaderNodeFresnel")
    fr_l.inputs["IOR"].default_value = 1.44
    fr_cl = nt.nodes.new("ShaderNodeMapRange")
    fr_cl.clamp = True
    fr_cl.inputs["To Min"].default_value, fr_cl.inputs["To Max"].default_value = 0.03, 0.24
    nt.links.new(fr_l.outputs["Fac"], fr_cl.inputs["Value"])

    mx_front = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fr_cl.outputs["Result"], mx_front.inputs["Fac"])
    nt.links.new(tr_amb.outputs["BSDF"], mx_front.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mx_front.inputs[2])

    # Beat 2A diegetic golden-amber rim pulse peaking at f=408, calm at 0540 & 0695
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.24
    pw_f, mul_e = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    pw_f.operation, pw_f.use_clamp, pw_f.inputs[1].default_value = "POWER", True, 2.8
    mul_e.operation = "MULTIPLY"
    v_liq_hi = nt.nodes.new("ShaderNodeValue")
    v_liq_hi.name = "LiquidHighlight"
    nt.links.new(lw.outputs["Facing"], pw_f.inputs[0])
    nt.links.new(pw_f.outputs["Value"], mul_e.inputs[0])
    nt.links.new(v_liq_hi.outputs[0], mul_e.inputs[1])
    em_hi = nt.nodes.new("ShaderNodeEmission")
    em_hi.inputs["Color"].default_value = (1.0, 0.76, 0.20, 1.0)
    nt.links.new(mul_e.outputs["Value"], em_hi.inputs["Strength"])
    add_hi = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(mx_front.outputs["Shader"], add_hi.inputs[0])
    nt.links.new(em_hi.outputs["Emission"], add_hi.inputs[1])

    tr_clr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx_bf = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geo.outputs["Backfacing"], mx_bf.inputs["Fac"])
    nt.links.new(add_hi.outputs["Shader"], mx_bf.inputs[1])
    nt.links.new(tr_clr.outputs["BSDF"], mx_bf.inputs[2])

    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value, vol.inputs["Density"].default_value = (1.0, 0.80, 0.28, 1.0), 0.58
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    shadow_bypass(nt, out, mx_bf.outputs["Shader"])
    kf_val(v_liq_hi, mat, [(f, 0.02 + 0.36 * C.liquid_highlight_factor(f)) for f in (1, 340, 366, 408, 452, 490, C.TOTAL_FRAMES)])

    # True glossy low-roughness translucent Fresnel top surface (IOR 1.44, Roughness 0.018, ZERO matte mustard ribbon!)
    mm, ntm, mout = _new_empty_mat("Mat_GT_Gasoline_Meniscus")
    gm = ntm.nodes.new("ShaderNodeNewGeometry")
    vm, mp_m = obj_coord(ntm, tank_root, (22.0, 22.0, 22.0))
    for fk, dx in ((320, 0.0), (540, 1.4), (760, 2.8)):
        mp_m.inputs["Location"].default_value = (dx, dx * 0.4, 0.0)
        mp_m.inputs["Location"].keyframe_insert("default_value", frame=fk)
    nsm = ntm.nodes.new("ShaderNodeTexNoise")
    nsm.inputs["Scale"].default_value, nsm.inputs["Detail"].default_value, nsm.inputs["Roughness"].default_value = 3.8, 6.0, 0.55
    ntm.links.new(vm, nsm.inputs["Vector"])
    bmpm = ntm.nodes.new("ShaderNodeBump")
    bmpm.inputs["Strength"].default_value, bmpm.inputs["Distance"].default_value = 0.14, 0.0018
    ntm.links.new(nsm.outputs["Fac"], bmpm.inputs["Height"])

    tr_m = ntm.nodes.new("ShaderNodeBsdfTransparent")
    tr_m.inputs["Color"].default_value = (1.0, 0.92, 0.62, 1.0)
    gl_m = ntm.nodes.new("ShaderNodeBsdfGlossy")
    gl_m.inputs["Color"].default_value, gl_m.inputs["Roughness"].default_value = (1.0, 0.98, 0.92, 1.0), 0.018
    ntm.links.new(bmpm.outputs["Normal"], gl_m.inputs["Normal"])

    frm_ior = ntm.nodes.new("ShaderNodeFresnel")
    frm_ior.inputs["IOR"].default_value = 1.44
    ntm.links.new(bmpm.outputs["Normal"], frm_ior.inputs["Normal"])
    frm = ntm.nodes.new("ShaderNodeMapRange")
    frm.clamp = True
    frm.inputs["To Min"].default_value, frm.inputs["To Max"].default_value = 0.06, 0.68
    ntm.links.new(frm_ior.outputs["Fac"], frm.inputs["Value"])

    mx_m = ntm.nodes.new("ShaderNodeMixShader")
    ntm.links.new(frm.outputs["Result"], mx_m.inputs["Fac"])
    ntm.links.new(tr_m.outputs["BSDF"], mx_m.inputs[1])
    ntm.links.new(gl_m.outputs["BSDF"], mx_m.inputs[2])

    # Crisp razor-thin specular edge-meniscus reflection ONLY at extreme grazing angle (Facing^5.5)
    lwm = ntm.nodes.new("ShaderNodeLayerWeight")
    lwm.inputs["Blend"].default_value = 0.42
    ntm.links.new(bmpm.outputs["Normal"], lwm.inputs["Normal"])
    pw_m = ntm.nodes.new("ShaderNodeMath")
    pw_m.operation, pw_m.use_clamp, pw_m.inputs[1].default_value = "POWER", True, 5.5
    ntm.links.new(lwm.outputs["Facing"], pw_m.inputs[0])
    v_hi = ntm.nodes.new("ShaderNodeValue")
    v_hi.name = "MeniscusHighlight"
    m_em = ntm.nodes.new("ShaderNodeMath")
    m_em.operation = "MULTIPLY"
    ntm.links.new(pw_m.outputs["Value"], m_em.inputs[0])
    ntm.links.new(v_hi.outputs[0], m_em.inputs[1])
    em_m = ntm.nodes.new("ShaderNodeEmission")
    em_m.inputs["Color"].default_value = (1.0, 0.95, 0.80, 1.0)
    ntm.links.new(m_em.outputs["Value"], em_m.inputs["Strength"])
    add_m = ntm.nodes.new("ShaderNodeAddShader")
    ntm.links.new(mx_m.outputs["Shader"], add_m.inputs[0])
    ntm.links.new(em_m.outputs["Emission"], add_m.inputs[1])

    tr_mc = ntm.nodes.new("ShaderNodeBsdfTransparent")
    mx_mbf = ntm.nodes.new("ShaderNodeMixShader")
    ntm.links.new(gm.outputs["Backfacing"], mx_mbf.inputs["Fac"])
    ntm.links.new(add_m.outputs["Shader"], mx_mbf.inputs[1])
    ntm.links.new(tr_mc.outputs["BSDF"], mx_mbf.inputs[2])
    shadow_bypass(ntm, mout, mx_mbf.outputs["Shader"])
    kf_val(v_hi, mm, [(f, 0.14 + 0.38 * C.liquid_highlight_factor(f)) for f in (1, 340, 366, 408, 452, 490, C.TOTAL_FRAMES)])
    return mat, mm


def _build_vapor_shimmer_mat(tank_root: Any) -> Any:
    """Organic 3D domain-warped noise-feathered vapor (ZERO flat bottom line!) visible across BOTH 0540 AND 0695."""
    mat, nt, out = _new_empty_mat("Mat_GT_Vapor_Shimmer")
    raw_v, _ = obj_coord(nt, tank_root, (1.0, 1.0, 1.0))
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw_v, sep.inputs["Vector"])

    # 3D Domain-Warped Turbulent Noise with rising animated Z-drift across Beat 2 (320..760)
    n_vec, mp_drift = obj_coord(nt, tank_root, (5.8, 4.8, 10.5))
    for f_k, dz in ((320, 0.0), (540, -1.75), (695, -2.95), (760, -3.50)):
        mp_drift.inputs["Location"].default_value = (dz * 0.22, 0.0, dz)
        mp_drift.inputs["Location"].keyframe_insert("default_value", frame=f_k)
    nw = nt.nodes.new("ShaderNodeTexNoise")
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value, nw.inputs["Roughness"].default_value = 2.4, 5.0, 0.64
    nt.links.new(n_vec, nw.inputs["Vector"])

    # Noise-warped Z-gradient^2 bottom boundary -> wispy organic fumes lifting off meniscus (ZERO straight cutoff!)
    z_norm = nt.nodes.new("ShaderNodeMapRange")
    z_norm.clamp = False
    z_norm.inputs["From Min"].default_value, z_norm.inputs["From Max"].default_value = C.FUEL_Z_TOP, C.VAPOR_Z_TOP
    nt.links.new(sep.outputs["Z"], z_norm.inputs["Value"])

    w_ctr = nt.nodes.new("ShaderNodeMapRange")
    w_ctr.clamp = False
    w_ctr.inputs["From Min"].default_value, w_ctr.inputs["From Max"].default_value = 0.0, 1.0
    w_ctr.inputs["To Min"].default_value, w_ctr.inputs["To Max"].default_value = -0.28, 0.28
    nt.links.new(nw.outputs["Fac"], w_ctr.inputs["Value"])

    z_eff = nt.nodes.new("ShaderNodeMath")
    z_eff.operation = "ADD"
    nt.links.new(z_norm.outputs["Result"], z_eff.inputs[0])
    nt.links.new(w_ctr.outputs["Result"], z_eff.inputs[1])

    fz_lin = nt.nodes.new("ShaderNodeMapRange")
    fz_lin.interpolation_type, fz_lin.clamp = "SMOOTHSTEP", True
    fz_lin.inputs["From Min"].default_value, fz_lin.inputs["From Max"].default_value = 0.02, 0.56
    nt.links.new(z_eff.outputs["Value"], fz_lin.inputs["Value"])
    fz_b = nt.nodes.new("ShaderNodeMath")
    fz_b.operation, fz_b.use_clamp, fz_b.inputs[1].default_value = "POWER", True, 2.0
    nt.links.new(fz_lin.outputs["Result"], fz_b.inputs[0])

    # Soft X & top ceiling feathering
    ab_x = nt.nodes.new("ShaderNodeMath")
    ab_x.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["X"], ab_x.inputs[0])
    fx = nt.nodes.new("ShaderNodeMapRange")
    fx.interpolation_type, fx.clamp = "SMOOTHSTEP", True
    fx.inputs["From Min"].default_value, fx.inputs["From Max"].default_value = C.TANK_HALF_X - 0.055, C.TANK_HALF_X - 0.008
    fx.inputs["To Min"].default_value, fx.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(ab_x.outputs["Value"], fx.inputs["Value"])

    fz_t = nt.nodes.new("ShaderNodeMapRange")
    fz_t.interpolation_type, fz_t.clamp = "SMOOTHSTEP", True
    fz_t.inputs["From Min"].default_value, fz_t.inputs["From Max"].default_value = C.VAPOR_Z_TOP - 0.026, C.VAPOR_Z_TOP - 0.002
    fz_t.inputs["To Min"].default_value, fz_t.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(sep.outputs["Z"], fz_t.inputs["Value"])

    fxy1, fxyz = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    fxy1.operation = fxyz.operation = "MULTIPLY"
    nt.links.new(fx.outputs["Result"], fxy1.inputs[0])
    nt.links.new(fz_b.outputs["Value"], fxy1.inputs[1])
    nt.links.new(fxy1.outputs["Value"], fxyz.inputs[0])
    nt.links.new(fz_t.outputs["Result"], fxyz.inputs[1])

    # Domain-warped high-contrast wispy billowing hydrocarbon plumes
    w_sc = nt.nodes.new("ShaderNodeVectorMath")
    w_sc.operation, w_sc.inputs[3].default_value = "SCALE", 0.85
    nt.links.new(nw.outputs["Color"], w_sc.inputs[0])
    w_add = nt.nodes.new("ShaderNodeVectorMath")
    w_add.operation = "ADD"
    nt.links.new(n_vec, w_add.inputs[0])
    nt.links.new(w_sc.outputs["Vector"], w_add.inputs[1])

    nturb = nt.nodes.new("ShaderNodeTexNoise")
    nturb.inputs["Scale"].default_value, nturb.inputs["Detail"].default_value = 2.8, 6.0
    nturb.inputs["Roughness"].default_value, nturb.inputs["Distortion"].default_value = 0.65, 1.55
    nt.links.new(w_add.outputs["Vector"], nturb.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.36, 0.78
    nt.links.new(nturb.outputs["Fac"], mr.inputs["Value"])

    ang_w = abs_dot_ni_pow(nt, 1.8)
    m_a, m_b, m_c = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    m_a.operation = m_b.operation = m_c.operation = "MULTIPLY"
    m_c.use_clamp = True
    v_opa, v_str = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
    v_opa.name, v_str.name = "VaporOpacity", "VaporStrength"
    nt.links.new(ang_w, m_a.inputs[0])
    nt.links.new(fxyz.outputs["Value"], m_a.inputs[1])
    nt.links.new(m_a.outputs["Value"], m_b.inputs[0])
    nt.links.new(mr.outputs["Result"], m_b.inputs[1])
    nt.links.new(m_b.outputs["Value"], m_c.inputs[0])
    nt.links.new(v_opa.outputs[0], m_c.inputs[1])

    # Base neutral misty vapor vs beat-synced f=540 crisp cool ice-cyan & luminous white-amber boundary pulse!
    col_base = nt.nodes.new("ShaderNodeMix")
    col_base.data_type = "RGBA"
    col_base.inputs[6].default_value = (0.94, 0.84, 0.60, 1.0)  # Soft warm-amber mist near meniscus
    col_base.inputs[7].default_value = (0.82, 0.88, 0.94, 1.0)  # Calm translucent silver-grey headspace mist
    nt.links.new(fz_b.outputs["Value"], col_base.inputs[0])

    col_hi = nt.nodes.new("ShaderNodeMix")
    col_hi.data_type = "RGBA"
    col_hi.inputs[6].default_value = (1.00, 0.90, 0.56, 1.0)   # Luminous white-amber vapor-air boundary pulse
    col_hi.inputs[7].default_value = (0.48, 0.90, 1.00, 1.0)   # Crisp cool ice-cyan upper hydrocarbon vapor cloud
    nt.links.new(fz_b.outputs["Value"], col_hi.inputs[0])

    v_hi_col = nt.nodes.new("ShaderNodeValue")
    v_hi_col.name = "VaporHighlightColorMix"
    col_mix = nt.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    nt.links.new(v_hi_col.outputs[0], col_mix.inputs[0])
    nt.links.new(col_base.outputs[2], col_mix.inputs[6])
    nt.links.new(col_hi.outputs[2], col_mix.inputs[7])

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col_mix.outputs[2], em.inputs["Color"])
    nt.links.new(v_str.outputs[0], em.inputs["Strength"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m_c.outputs["Value"], mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, out, mx.outputs["Shader"])

    # Sequential beat-synced diegetic vapor: quiet at 0408, vivid ice-cyan/white-amber at 0540, calm alive mist at 0695
    kf = (1, 320, 408, 465, 486, 515, 540, 612, 650, 695, 760, C.TOTAL_FRAMES)
    kf_val(v_opa, mat, [(f, 0.17 + 0.27 * C.vapor_highlight_factor(f)) for f in kf])
    kf_val(v_str, mat, [(f, 1.05 + 1.85 * C.vapor_highlight_factor(f)) for f in kf])
    kf_val(v_hi_col, mat, [(f, C.vapor_highlight_factor(f)) for f in kf])
    return mat


def build_vfx_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble crystal-clear petrol, meniscus, organic feathered vapor, cavitation wake, stream & wet puddle shaders."""
    liq, men = _build_gasoline_liquid_and_meniscus(local_roots.get("tank"))
    vap = _build_vapor_shimmer_mat(local_roots.get("tank"))
    leak_mats = ML.build_cavitation_and_leak_materials(local_roots)
    return {"gasoline_liquid": liq, "gasoline_meniscus": men, "vapor_shimmer": vap, **leak_mats}
