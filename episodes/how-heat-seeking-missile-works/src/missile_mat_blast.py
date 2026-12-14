"""missile_mat_blast.py — Episode #06 True Cycles Principled Volume Blast & Soot, Sparks & Reticles (<= 200 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import missile_contract as C  # noqa: E402
from missile_mat_nodes import (  # noqa: E402
    RGBA,
    domain_warped_noise,
    fresnel_feather,
    map_range,
    math_n,
    mix_n,
    mix_transp,
    new_mat,
    noise,
    obj_vec,
    shadow_bypass,
    vmath,
)


def _set_vol_step_rate(mat: Any, rate: float = 0.6) -> None:
    if hasattr(mat, "cycles") and hasattr(mat.cycles, "volume_step_rate"):
        mat.cycles.volume_step_rate = float(rate)


def _radial_warp(nt: Any, r_sock: Any, turb: Any, fine: Any, w_turb: float, w_fine: float) -> Any:
    """Direct 3D radial domain-warping: r + (turb - 0.5) * w_turb + (fine - 0.5) * w_fine."""
    dt = math_n(nt, "MULTIPLY", math_n(nt, "SUBTRACT", turb, v1=0.5), v1=w_turb)
    df = math_n(nt, "MULTIPLY", math_n(nt, "SUBTRACT", fine, v1=0.5), v1=w_fine)
    return math_n(nt, "ADD", r_sock, math_n(nt, "ADD", dt, df))


def _smoke_color(nt: Any, r_sock: Any, fine: Any) -> Any:
    """Sunlit volcanic charcoal-grey (0.15..0.24): outer billows catch sunlit grey, inner cavities self-shadow dark."""
    fac = math_n(nt, "ADD", map_range(nt, r_sock, 0.24, 0.86, 0.0, 0.58, "SMOOTHSTEP"),
                 math_n(nt, "MULTIPLY", fine, v1=0.52), clamp=True)
    return mix_n(nt, "RGBA", fac, (0.15, 0.155, 0.165, 1.0), (0.24, 0.25, 0.27, 1.0))


def _warped_smoke_mask(
    nt: Any, r_raw: Any, r_eval: Any, turb: Any, fine: Any,
    r_lo: float = 0.36, r_hi: float = 0.86, p_lo: float = 0.34, p_hi: float = 0.68,
    w_turb: float = -0.75, w_fine: float = -0.32,
) -> tuple[Any, Any]:
    """Domain-warped cauliflower smoke mask + hard boundary safety (hits 0.0 strictly inside r < 0.98)."""
    r_warped = _radial_warp(nt, r_eval, turb, fine, w_turb, w_fine)
    base_m = math_n(nt, "POWER", map_range(nt, r_warped, r_lo, r_hi, 1.0, 0.0, "SMOOTHSTEP"), v1=1.8, clamp=True)
    pockets = map_range(nt, turb, p_lo, p_hi, 0.0, 1.0, "SMOOTHSTEP")
    bound_safe = map_range(nt, r_raw, 0.86, 0.98, 1.0, 0.0, "SMOOTHSTEP")
    mask = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", base_m, pockets, clamp=True), bound_safe, clamp=True)
    return mask, bound_safe


def build_charred_smoke() -> Any:
    """Wispy sinuous trailing sunlit charcoal smoke wake (Density 2.2-4.5, strong eddy breakup, ZERO black sausage)."""
    mat, nt, out = new_mat("Mat_Missile_CharredSmoke")
    _set_vol_step_rate(mat, 0.6)
    obj_p = obj_vec(nt, None)
    r_raw = vmath(nt, "LENGTH", obj_p)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_p, sep.inputs["Vector"])
    # Sinuous eddy centerline displacement along elongated wake axis (-X)
    swirl_y = math_n(nt, "MULTIPLY", math_n(nt, "SINE", math_n(nt, "MULTIPLY", sep.outputs["X"], v1=5.4)), v1=0.20)
    swirl_z = math_n(nt, "MULTIPLY", math_n(nt, "COSINE", math_n(nt, "MULTIPLY", sep.outputs["X"], v1=4.6)), v1=0.16)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    comb.inputs["X"].default_value = 0.0
    nt.links.new(swirl_y, comb.inputs["Y"])
    nt.links.new(swirl_z, comb.inputs["Z"])
    r_eddy = vmath(nt, "LENGTH", vmath(nt, "ADD", obj_p, s1=comb.outputs["Vector"]))

    turb = domain_warped_noise(nt, obj_vec(nt, None, (2.6, 1.15, 1.15)), 1.5, 0.42, 3.0, detail=8.0, rough=0.66, dist=0.72)
    fine = noise(nt, obj_vec(nt, None, (5.0, 2.4, 2.4)), 2.8, detail=8.0, rough=0.66).outputs["Fac"]
    smoke_m, _ = _warped_smoke_mask(nt, r_raw, r_eddy, turb, fine, 0.30, 0.82, 0.38, 0.72, -0.80, -0.36)
    head_bias = map_range(nt, sep.outputs["X"], -0.92, 0.68, 0.38, 1.0, "SMOOTHSTEP")
    dens = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", smoke_m, head_bias, clamp=True),
                  map_range(nt, fine, 0.24, 0.78, 2.2, 4.5, "SMOOTHSTEP"))

    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    nt.links.new(_smoke_color(nt, r_raw, fine), vol.inputs["Color"])
    vol.inputs["Anisotropy"].default_value = 0.45
    vol.inputs["Emission Strength"].default_value = 0.0
    if "Blackbody Intensity" in vol.inputs:
        vol.inputs["Blackbody Intensity"].default_value = 0.0
    nt.links.new(dens, vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _lobe_vec(nt: Any, scale: tuple[float, float, float]) -> Any:
    """100% local-space per-lobe unique noise offset via ObjectInfo.Random (zero clones, zero world swimming)."""
    rnd = nt.nodes.new("ShaderNodeObjectInfo").outputs["Random"]
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(math_n(nt, "MULTIPLY", rnd, v1=11.3), comb.inputs["X"])
    nt.links.new(math_n(nt, "MULTIPLY", rnd, v1=23.7), comb.inputs["Y"])
    nt.links.new(math_n(nt, "MULTIPLY", rnd, v1=37.1), comb.inputs["Z"])
    return vmath(nt, "ADD", obj_vec(nt, None, scale), s1=comb.outputs["Vector"])


def _blast_soot_color(nt: Any, obj_p: Any, r_sock: Any, fine: Any) -> Any:
    """Charcoal-grey blast soot: shadowed underside (0.055..0.08) to sunlit tops (0.18..0.26) — NEVER Vantablack."""
    sky_up = map_range(nt, vmath(nt, "DOT_PRODUCT", obj_p, vec1=(0.21, 0.77, 0.60)), -0.65, 0.65, 0.0, 0.64, "SMOOTHSTEP")
    rim_l = map_range(nt, r_sock, 0.25, 0.88, 0.0, 0.22, "SMOOTHSTEP")
    fac = math_n(nt, "ADD", math_n(nt, "ADD", sky_up, rim_l), math_n(nt, "MULTIPLY", fine, v1=0.28), clamp=True)
    return mix_n(nt, "RGBA", fac, (0.055, 0.057, 0.064, 1.0), (0.225, 0.235, 0.255, 1.0))


def build_tail_blast_shells() -> tuple[Any, Any, Any]:
    """Saturated molten AgX fireball (1.8-6.8 vol emission) + curling charcoal soot ribs (ZERO cream disc)."""
    # 1. Molten AgX Fireball bursting through curling charcoal-grey soot ribs (`Mat_Missile_TailBlast`)
    mat_f, nt, out = new_mat("Mat_Missile_TailBlast")
    _set_vol_step_rate(mat_f, 0.5)
    obj_p = obj_vec(nt, None)
    r_raw = vmath(nt, "LENGTH", obj_p)
    turb = domain_warped_noise(nt, _lobe_vec(nt, (1.85, 1.85, 1.85)), 1.55, 0.54, 3.1, detail=9.0, rough=0.68, dist=0.88)
    fine = noise(nt, _lobe_vec(nt, (3.8, 3.8, 3.8)), 2.9, detail=8.0, rough=0.68, dist=0.35).outputs["Fac"]

    # High-contrast soot_cut (~0.48): curling soot ribs block fire while jagged molten tongues erupt through fissures
    bound_safe = map_range(nt, r_raw, 0.80, 0.97, 1.0, 0.0, "SMOOTHSTEP")
    soot_rib = map_range(nt, turb, 0.46, 0.62, 0.0, 1.0, "SMOOTHSTEP")
    fissure_open = map_range(nt, turb, 0.34, 0.51, 1.0, 0.0, "SMOOTHSTEP")
    r_billow = _radial_warp(nt, r_raw, turb, fine, -0.78, -0.36)
    billow_m = math_n(nt, "POWER", map_range(nt, r_billow, 0.32, 0.88, 1.0, 0.0, "SMOOTHSTEP"), v1=1.6, clamp=True)
    r_fire_w = _radial_warp(nt, r_raw, turb, fine, 0.76, 0.36)
    rad_fire = map_range(nt, r_fire_w, 0.16, 0.70, 1.0, 0.0, "SMOOTHSTEP")
    fire_m = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", rad_fire, fissure_open, clamp=True), bound_safe, clamp=True)
    hot_lin = math_n(nt, "MULTIPLY", fire_m, map_range(nt, fine, 0.24, 0.86, 0.44, 1.06, "SMOOTHSTEP"), clamp=True)
    hot_m = math_n(nt, "POWER", hot_lin, v1=1.35, clamp=True)

    heat = nt.nodes.new("ShaderNodeValue")
    heat.name, heat.label, heat.outputs[0].default_value = "BlastHeat", "BlastHeat", 1.0
    for f in (1, C.EV["tail_blast"] - 1, C.EV["tail_blast"], C.EV["tail_blast"] + 12,
              C.EV["tail_blast"] + 24, C.EV["tail_blast"] + 56, C.TOTAL_FRAMES):
        g = C.laser_and_blast_state(float(f))["blast_glow"]
        heat.outputs[0].default_value = 0.78 + 0.38 * g if f >= C.EV["tail_blast"] else 1.0
        heat.outputs[0].keyframe_insert("default_value", frame=f)

    # Saturated molten crimson-orange -> AgX amber-orange -> incandescent gold (tiny bright-gold strictly <15%, hot_m>0.84)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.10, (0.95, 0.14, 0.004, 1.0)
    cr.elements.new(0.48).color = (1.0, 0.36, 0.008, 1.0)
    cr.elements.new(0.85).color = (1.0, 0.65, 0.030, 1.0)
    cr.elements[-1].position, cr.elements[-1].color = 0.96, (1.0, 0.86, 0.22, 1.0)
    nt.links.new(hot_m, ramp.inputs["Fac"])

    soot_d = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", billow_m, soot_rib, clamp=True),
                    map_range(nt, fine, 0.22, 0.80, 5.8, 9.8, "SMOOTHSTEP"))
    dens_f = math_n(nt, "MULTIPLY", math_n(nt, "ADD", soot_d, math_n(nt, "MULTIPLY", fire_m, v1=2.6)), bound_safe)

    vol_f = nt.nodes.new("ShaderNodeVolumePrincipled")
    nt.links.new(_blast_soot_color(nt, obj_p, r_raw, fine), vol_f.inputs["Color"])
    vol_f.inputs["Anisotropy"].default_value = 0.18
    if "Blackbody Intensity" in vol_f.inputs:
        vol_f.inputs["Blackbody Intensity"].default_value = 0.0
    nt.links.new(dens_f, vol_f.inputs["Density"])
    nt.links.new(ramp.outputs["Color"], vol_f.inputs["Emission Color"])
    em_lvl = map_range(nt, hot_m, 0.0, 1.0, 1.8, 6.8, "SMOOTHSTEP")
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", fire_m, heat.outputs[0]), em_lvl), vol_f.inputs["Emission Strength"])
    nt.links.new(vol_f.outputs["Volume"], out.inputs["Volume"])

    # 2. Unused legacy corona slot kept for API compatibility
    mat_c, ntc, outc = new_mat("Mat_Missile_TailBlastCorona")
    trc = ntc.nodes.new("ShaderNodeBsdfTransparent")
    ntc.links.new(trc.outputs["BSDF"], outc.inputs["Surface"])

    # 3. Foreground & crown curling charcoal-grey soot plumes (`Mat_Missile_BlastSmoke`, sharp soot_cut ~0.46..0.66)
    mat_s, nts, outs = new_mat("Mat_Missile_BlastSmoke")
    _set_vol_step_rate(mat_s, 0.5)
    obj_s = obj_vec(nts, None)
    r_s = vmath(nts, "LENGTH", obj_s)
    ts = domain_warped_noise(nts, _lobe_vec(nts, (1.85, 1.85, 1.85)), 1.55, 0.56, 3.2, detail=9.0, rough=0.68, dist=0.90)
    fs = noise(nts, _lobe_vec(nts, (3.8, 3.8, 3.8)), 3.0, detail=8.0, rough=0.68, dist=0.35).outputs["Fac"]
    smoke_s, _ = _warped_smoke_mask(nts, r_s, r_s, ts, fs, 0.32, 0.86, 0.46, 0.66, -0.80, -0.36)
    dens_s = math_n(nts, "MULTIPLY", smoke_s, map_range(nts, fs, 0.22, 0.80, 6.2, 10.8, "SMOOTHSTEP"))

    vol_s = nts.nodes.new("ShaderNodeVolumePrincipled")
    nts.links.new(_blast_soot_color(nts, obj_s, r_s, fs), vol_s.inputs["Color"])
    vol_s.inputs["Anisotropy"].default_value = 0.16
    vol_s.inputs["Emission Strength"].default_value = 0.0
    if "Blackbody Intensity" in vol_s.inputs:
        vol_s.inputs["Blackbody Intensity"].default_value = 0.0
    nts.links.new(dens_s, vol_s.inputs["Density"])
    nts.links.new(vol_s.outputs["Volume"], outs.inputs["Volume"])
    return mat_f, mat_c, mat_s


def build_sparks_shock_mist_reticles(m_root: Any, d_root: Any) -> dict[str, Any]:
    """Axial alpha-tapered amber sparks, shockwave disc, cryo mist & pulsing military HUD reticles."""
    ms, nt, out = new_mat("Mat_Missile_BlastSparks")
    sep_s = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeUVMap").outputs["UV"], sep_s.inputs["Vector"])
    u_sp = sep_s.outputs["X"]
    n = noise(nt, obj_vec(nt, None, (8.0, 8.0, 8.0)), 3.6, detail=4.0, rough=0.52).outputs["Fac"]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, u_sp, 0.30, 0.96, 0.0, 1.0, "SMOOTHSTEP"),
                       (1.0, 0.24, 0.004, 1.0), (1.0, 0.42, 0.015, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, u_sp, 0.0, 1.0, 10.0, 18.0, "SMOOTHSTEP"),
                        map_range(nt, n, 0.20, 0.80, 0.80, 1.15)), em.inputs["Strength"])
    sp_op = math_n(nt, "POWER", map_range(nt, u_sp, 0.0, 0.92, 0.0, 1.0, "SMOOTHSTEP"), v1=1.6, clamp=True)
    shadow_bypass(nt, mix_transp(nt, sp_op, em.outputs["Emission"]), out)

    mr, ntr, outr = new_mat("Mat_Missile_ShockRing")
    sep = ntr.nodes.new("ShaderNodeSeparateXYZ")
    ntr.links.new(ntr.nodes.new("ShaderNodeUVMap").outputs["UV"], sep.inputs["Vector"])
    bell = math_n(ntr, "MULTIPLY", map_range(ntr, sep.outputs["Y"], 0.0, 0.35, 0.0, 1.0, "SMOOTHSTEP"),
                  map_range(ntr, sep.outputs["Y"], 0.55, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    turb = domain_warped_noise(ntr, obj_vec(ntr, d_root, (2.6, 2.6, 2.6)), 3.2, 0.22, 8.5, detail=6.0, rough=0.60)
    emr = ntr.nodes.new("ShaderNodeEmission")
    emr.inputs["Color"].default_value = (0.82, 0.92, 1.0, 1.0)
    ntr.links.new(math_n(ntr, "MULTIPLY", bell, v1=0.24), emr.inputs["Strength"])
    shadow_bypass(ntr, mix_transp(ntr, math_n(ntr, "MULTIPLY", bell, map_range(ntr, turb, 0.25, 0.85, 0.02, 0.14, "SMOOTHSTEP"), clamp=True), emr.outputs["Emission"]), outr)

    mm, ntm, outm = new_mat("Mat_Missile_CryoMist")
    tm = domain_warped_noise(ntm, obj_vec(ntm, m_root, (18.0, 18.0, 18.0)), 2.6, 0.32, 7.0, detail=6.0, rough=0.64)
    bsm = ntm.nodes.new("ShaderNodeBsdfPrincipled")
    bsm.inputs["Base Color"].default_value, bsm.inputs["Roughness"].default_value = (0.86, 0.95, 1.0, 1.0), 0.95
    bsm.inputs["Emission Color"].default_value = (0.68, 0.90, 1.0, 1.0)
    ntm.links.new(map_range(ntm, tm, 0.25, 0.85, 0.10, 0.28), bsm.inputs["Emission Strength"])
    opm = math_n(ntm, "MULTIPLY", fresnel_feather(ntm, 2.15), map_range(ntm, tm, 0.28, 0.82, 0.0, 0.18, "SMOOTHSTEP"), clamp=True)
    shadow_bypass(ntm, mix_transp(ntm, opm, bsm.outputs["BSDF"]), outm)

    def _ret(nm: str, col: RGBA, base_s: float, pulse_f: int, opac: float) -> Any:
        m, n_t, o_t = new_mat(nm)
        e = n_t.nodes.new("ShaderNodeEmission")
        e.inputs["Color"].default_value = col
        pv = n_t.nodes.new("ShaderNodeValue")
        pv.outputs[0].default_value = base_s
        for f, v in ((1, base_s), (pulse_f - 4, base_s), (pulse_f, base_s * 1.85), (pulse_f + 12, base_s * 1.15), (C.TOTAL_FRAMES, base_s)):
            pv.outputs[0].default_value = float(v)
            pv.outputs[0].keyframe_insert("default_value", frame=f)
        n_t.links.new(pv.outputs[0], e.inputs["Strength"])
        shadow_bypass(n_t, mix_transp(n_t, opac, e.outputs["Emission"]), o_t)
        return m

    return {
        "blast_sparks": ms, "shock_ring": mr, "cryo_mist": mm,
        "ir_lock_reticle": _ret("Mat_Missile_IRLockReticle", (0.10, 0.95, 0.78, 1.0), 4.0, C.EV["wing_shape_lock"], 0.92),
        "decoy_reject_reticle": _ret("Mat_Missile_DecoyRejectReticle", (1.0, 0.07, 0.02, 1.0), 4.2, C.EV["fake_dots_tagged"], 0.95),
    }
