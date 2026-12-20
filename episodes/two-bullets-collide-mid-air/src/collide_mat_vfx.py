"""collide_mat_vfx.py — Local-Space AgX Mach Cones, Molten Radial Impact Flare, Pressure Ring & Sparks (<= 225 lines)."""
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

import collide_contract as C  # noqa: E402
import collide_mat_cutaway as MC  # noqa: E402
import studio_animation as SA  # noqa: E402


def new_empty(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return mat, nt, out


def obj_coord(nt: Any, root_obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root_obj is not None:
        tc.object = root_obj
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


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


def _build_mach_cone_mat(name: str, root_obj: Any, sign_x: float) -> Any:
    """Ultra-thin feathered Fresnel Mach shock cone attached at bullet tip with air-compression shimmer (alpha <= 0.11)."""
    mat, nt, out = new_empty(name)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0])
    nt.links.new(geo.outputs["Incoming"], dot.inputs[1])
    ab, inv, pw = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    ab.operation, inv.operation, inv.use_clamp = "ABSOLUTE", "SUBTRACT", True
    inv.inputs[0].default_value, pw.operation, pw.use_clamp, pw.inputs[1].default_value = 1.0, "POWER", True, 4.6
    nt.links.new(dot.outputs["Value"], ab.inputs[0])
    nt.links.new(ab.outputs["Value"], inv.inputs[1])
    nt.links.new(inv.outputs["Value"], pw.inputs[0])

    vec = obj_coord(nt, root_obj, (1.0, 1.0, 1.0))
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    ml_s = nt.nodes.new("ShaderNodeMath")
    ml_s.operation = "MULTIPLY"
    ml_s.inputs[1].default_value = -float(sign_x)
    nt.links.new(sep.outputs["X"], ml_s.inputs[0])

    tip_f = nt.nodes.new("ShaderNodeMapRange")
    tip_f.interpolation_type, tip_f.clamp = "SMOOTHSTEP", True
    tip_f.inputs["From Min"].default_value, tip_f.inputs["From Max"].default_value = -0.0012, 0.0075
    tip_f.inputs["To Min"].default_value, tip_f.inputs["To Max"].default_value = 0.0, 1.0
    nt.links.new(ml_s.outputs["Value"], tip_f.inputs["Value"])

    tail_f = nt.nodes.new("ShaderNodeMapRange")
    tail_f.interpolation_type, tail_f.clamp = "SMOOTHSTEP", True
    tail_f.inputs["From Min"].default_value, tail_f.inputs["From Max"].default_value = 0.0075, 0.105
    tail_f.inputs["To Min"].default_value, tail_f.inputs["To Max"].default_value = 0.105, 0.0
    nt.links.new(ml_s.outputs["Value"], tail_f.inputs["Value"])

    # High-frequency Schlieren air-compression shimmer along Mach cone wake
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Distortion"].default_value = 42.0, 5.0, 0.8
    nt.links.new(vec, ns.inputs["Vector"])
    shim = nt.nodes.new("ShaderNodeMapRange")
    shim.clamp = True
    shim.inputs["To Min"].default_value, shim.inputs["To Max"].default_value = 0.64, 1.0
    nt.links.new(ns.outputs["Fac"], shim.inputs["Value"])

    m1, m2, m3 = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    m1.operation = m2.operation = m3.operation = "MULTIPLY"
    m3.use_clamp = True
    nt.links.new(pw.outputs["Value"], m1.inputs[0])
    nt.links.new(tip_f.outputs["Result"], m1.inputs[1])
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(tail_f.outputs["Result"], m2.inputs[1])
    nt.links.new(m2.outputs["Value"], m3.inputs[0])
    nt.links.new(shim.outputs["Result"], m3.inputs[1])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.84, 0.93, 1.0, 1.0), 1.85
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m3.outputs["Value"], mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, out, mx.outputs["Shader"])
    return mat


def _build_impact_flare_and_spark_mats(crush_root: Any) -> dict[str, Any]:
    """Organic molten-amber rim-wisped core flash (solid core, zero islands), hot sparks & razor-thin Schlieren lip."""
    res: dict[str, Any] = {}
    for key, name, c0, c1, stren, exp_v, max_a in (
        ("impact_flare_outer", "Mat_BC_Impact_Flare_Outer", (1.0, 0.22, 0.002, 1.0), (1.0, 0.48, 0.012, 1.0), 9.5, 2.8, 0.58),
        ("impact_flare_core", "Mat_BC_Impact_Flare_Core", (1.0, 0.42, 0.008, 1.0), (1.0, 0.68, 0.036, 1.0), 14.0, 2.0, 0.82),
    ):
        mat, nt, out = new_empty(name)
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        nt.links.new(geo.outputs["Normal"], dot.inputs[0])
        nt.links.new(geo.outputs["Incoming"], dot.inputs[1])
        ab, pw = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
        ab.operation, pw.operation, pw.use_clamp, pw.inputs[1].default_value = "ABSOLUTE", "POWER", True, exp_v
        nt.links.new(dot.outputs["Value"], ab.inputs[0])
        nt.links.new(ab.outputs["Value"], pw.inputs[0])

        # High-contrast rim-only domain-warped flame-wisp falloff (0.0..1.0 on rim, solid 1.0 at core -> crisp fiery plasma!)
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 18.0, 7.0
        ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = 0.62, 2.2
        nt.links.new(obj_coord(nt, crush_root, (22.0, 22.0, 22.0)), ns.inputs["Vector"])
        ns_wisp = nt.nodes.new("ShaderNodeMapRange")
        ns_wisp.interpolation_type, ns_wisp.clamp = "SMOOTHSTEP", True
        ns_wisp.inputs["From Min"].default_value, ns_wisp.inputs["From Max"].default_value = 0.34, 0.68
        ns_wisp.inputs["To Min"].default_value, ns_wisp.inputs["To Max"].default_value = 0.0, 1.0
        nt.links.new(ns.outputs["Fac"], ns_wisp.inputs["Value"])

        core_lock = nt.nodes.new("ShaderNodeMapRange")
        core_lock.interpolation_type, core_lock.clamp = "SMOOTHSTEP", True
        core_lock.inputs["From Min"].default_value, core_lock.inputs["From Max"].default_value = 0.30, 0.72
        nt.links.new(pw.outputs["Value"], core_lock.inputs["Value"])

        wisp_mix = nt.nodes.new("ShaderNodeMix")
        wisp_mix.data_type = "FLOAT"
        wisp_mix.inputs[3].default_value = 1.0
        nt.links.new(core_lock.outputs["Result"], wisp_mix.inputs[0])
        nt.links.new(ns_wisp.outputs["Result"], wisp_mix.inputs[2])

        col = nt.nodes.new("ShaderNodeMix")
        col.data_type = "RGBA"
        col.inputs[6].default_value, col.inputs[7].default_value = c0, c1
        nt.links.new(pw.outputs["Value"], col.inputs[0])

        m_op1, m_op2 = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
        m_op1.operation = m_op2.operation = "MULTIPLY"
        m_op2.use_clamp, m_op2.inputs[1].default_value = True, max_a
        nt.links.new(pw.outputs["Value"], m_op1.inputs[0])
        nt.links.new(wisp_mix.outputs[0], m_op1.inputs[1])
        nt.links.new(m_op1.outputs["Value"], m_op2.inputs[0])

        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = stren
        nt.links.new(col.outputs[2], em.inputs["Color"])
        tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(m_op2.outputs["Value"], mx.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
        nt.links.new(em.outputs["Emission"], mx.inputs[2])
        shadow_bypass(nt, out, mx.outputs["Shader"])
        res[key] = mat

    # Hotter AgX deep molten-orange/gold razor-thin spark streaks (Strength 21.0, ZERO noise-cut tips!)
    m_sp, nt, out = new_empty("Mat_BC_Kinetic_Spark")
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(obj_coord(nt, crush_root, (1.0, 1.0, 1.0)), ln.inputs[0])
    rt = nt.nodes.new("ShaderNodeMapRange")
    rt.interpolation_type, rt.clamp = "SMOOTHSTEP", True
    rt.inputs["From Min"].default_value, rt.inputs["From Max"].default_value = 0.014, 0.125
    nt.links.new(ln.outputs["Value"], rt.inputs["Value"])
    col_s = nt.nodes.new("ShaderNodeMix")
    col_s.data_type = "RGBA"
    col_s.inputs[6].default_value = (1.0, 0.72, 0.060, 1.0)
    col_s.inputs[7].default_value = (1.0, 0.36, 0.005, 1.0)
    nt.links.new(rt.outputs["Result"], col_s.inputs[0])
    em_s = nt.nodes.new("ShaderNodeEmission")
    em_s.inputs["Strength"].default_value = 21.0
    nt.links.new(col_s.outputs[2], em_s.inputs["Color"])
    tr_s, mx_s = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    mx_s.inputs["Fac"].default_value = 0.94
    nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[1])
    nt.links.new(em_s.outputs["Emission"], mx_s.inputs[2])
    shadow_bypass(nt, out, mx_s.outputs["Shader"])
    res["kinetic_spark"] = m_sp

    # Razor-thin (~3-4mm FWHM) Schlieren shockwave lip (alpha <= 0.072, Fresnel rim-weighted, warm inner -> cool Schlieren edge)
    m_pr, ntp, outp = new_empty("Mat_BC_Pressure_Ring")
    tc_r = ntp.nodes.new("ShaderNodeTexCoord")
    tc_r.name = "RingLocalCoord"
    tc_r.object = crush_root
    sep = ntp.nodes.new("ShaderNodeSeparateXYZ")
    ntp.links.new(tc_r.outputs["Object"], sep.inputs["Vector"])
    yz = ntp.nodes.new("ShaderNodeCombineXYZ")
    ntp.links.new(sep.outputs["Y"], yz.inputs["X"])
    ntp.links.new(sep.outputs["Z"], yz.inputs["Y"])
    r_len = ntp.nodes.new("ShaderNodeVectorMath")
    r_len.operation = "LENGTH"
    ntp.links.new(yz.outputs["Vector"], r_len.inputs[0])

    # Tight ~3-4mm effective peak width at r=0.0402..0.0426 (ZERO wide milky frosted-grey donut!)
    rise = ntp.nodes.new("ShaderNodeMapRange")
    rise.interpolation_type, rise.clamp = "SMOOTHSTEP", True
    rise.inputs["From Min"].default_value, rise.inputs["From Max"].default_value = 0.0368, 0.0404
    ntp.links.new(r_len.outputs["Value"], rise.inputs["Value"])
    lead_cut = ntp.nodes.new("ShaderNodeMapRange")
    lead_cut.interpolation_type, lead_cut.clamp = "SMOOTHSTEP", True
    lead_cut.inputs["From Min"].default_value, lead_cut.inputs["From Max"].default_value = 0.0406, 0.0430
    lead_cut.inputs["To Min"].default_value, lead_cut.inputs["To Max"].default_value = 1.0, 0.0
    ntp.links.new(r_len.outputs["Value"], lead_cut.inputs["Value"])

    wave_p = ntp.nodes.new("ShaderNodeMath")
    wave_p.operation = "MULTIPLY"
    ntp.links.new(rise.outputs["Result"], wave_p.inputs[0])
    ntp.links.new(lead_cut.outputs["Result"], wave_p.inputs[1])
    wave_sharp = ntp.nodes.new("ShaderNodeMath")
    wave_sharp.operation, wave_sharp.use_clamp, wave_sharp.inputs[1].default_value = "POWER", True, 2.6
    ntp.links.new(wave_p.outputs["Value"], wave_sharp.inputs[0])

    # Fresnel / grazing rim-weighted Schlieren shimmer
    lw_p = ntp.nodes.new("ShaderNodeLayerWeight")
    lw_p.inputs["Blend"].default_value = 0.42
    fr_m = ntp.nodes.new("ShaderNodeMapRange")
    fr_m.clamp = True
    fr_m.inputs["To Min"].default_value, fr_m.inputs["To Max"].default_value = 0.38, 1.0
    ntp.links.new(lw_p.outputs["Facing"], fr_m.inputs["Value"])

    nsp = ntp.nodes.new("ShaderNodeTexNoise")
    nsp.inputs["Scale"].default_value, nsp.inputs["Detail"].default_value = 54.0, 6.0
    nsp.inputs["Distortion"].default_value = 0.9
    ntp.links.new(tc_r.outputs["Object"], nsp.inputs["Vector"])
    shp = ntp.nodes.new("ShaderNodeMapRange")
    shp.clamp = True
    shp.inputs["To Min"].default_value, shp.inputs["To Max"].default_value = 0.48, 1.0
    ntp.links.new(nsp.outputs["Fac"], shp.inputs["Value"])

    v_pr = ntp.nodes.new("ShaderNodeValue")
    v_pr.name = "RingAlpha"
    mp_1, mp_2, mp_a = ntp.nodes.new("ShaderNodeMath"), ntp.nodes.new("ShaderNodeMath"), ntp.nodes.new("ShaderNodeMath")
    mp_1.operation = mp_2.operation = mp_a.operation = "MULTIPLY"
    mp_a.use_clamp = True
    ntp.links.new(wave_sharp.outputs["Value"], mp_1.inputs[0])
    ntp.links.new(shp.outputs["Result"], mp_1.inputs[1])
    ntp.links.new(mp_1.outputs["Value"], mp_2.inputs[0])
    ntp.links.new(fr_m.outputs["Result"], mp_2.inputs[1])
    ntp.links.new(mp_2.outputs["Value"], mp_a.inputs[0])
    ntp.links.new(v_pr.outputs[0], mp_a.inputs[1])

    # Subtle warm-amber inner blast fading to crystal-clear cool Schlieren leading edge
    col_r_fac = ntp.nodes.new("ShaderNodeMapRange")
    col_r_fac.interpolation_type, col_r_fac.clamp = "SMOOTHSTEP", True
    col_r_fac.inputs["From Min"].default_value, col_r_fac.inputs["From Max"].default_value = 0.0372, 0.0414
    ntp.links.new(r_len.outputs["Value"], col_r_fac.inputs["Value"])
    col_r = ntp.nodes.new("ShaderNodeMix")
    col_r.data_type = "RGBA"
    col_r.inputs[6].default_value = (1.0, 0.54, 0.14, 1.0)
    col_r.inputs[7].default_value = (0.76, 0.90, 1.0, 1.0)
    ntp.links.new(col_r_fac.outputs["Result"], col_r.inputs[0])

    emp = ntp.nodes.new("ShaderNodeEmission")
    emp.inputs["Strength"].default_value = 2.6
    ntp.links.new(col_r.outputs[2], emp.inputs["Color"])
    trp, mxp = ntp.nodes.new("ShaderNodeBsdfTransparent"), ntp.nodes.new("ShaderNodeMixShader")
    ntp.links.new(mp_a.outputs["Value"], mxp.inputs["Fac"])
    ntp.links.new(trp.outputs["BSDF"], mxp.inputs[1])
    ntp.links.new(emp.outputs["Emission"], mxp.inputs[2])
    shadow_bypass(ntp, outp, mxp.outputs["Shader"])
    f_imp = C.EV["impact_slam"]
    kf_val(v_pr, m_pr, [(1, 0.0), (f_imp - 1, 0.0), (f_imp + 2, 0.072), (f_imp + 14, 0.044), (f_imp + 34, 0.0), (C.TOTAL_FRAMES, 0.0)])
    res["pressure_ring"] = m_pr
    return res


def build_vfx_materials(
    roots: dict[str, Any], copper_fmj: Any, lead_core: Any, lead_base: Any, crush_root: Any,
) -> dict[str, Any]:
    mats = {
        "mach_cone_l": _build_mach_cone_mat("Mat_BC_Mach_Cone_L", roots["bullet_l"], +1.0),
        "mach_cone_r": _build_mach_cone_mat("Mat_BC_Mach_Cone_R", roots["bullet_r"], -1.0),
    }
    mats.update(_build_impact_flare_and_spark_mats(crush_root))
    mats.update(MC.build_cutaway_materials(copper_fmj, lead_core, lead_base, crush_root))
    return mats
