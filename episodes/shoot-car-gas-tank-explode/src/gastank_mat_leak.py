"""gastank_mat_leak.py — Refractive Cavitation Cone, Glassy Air-in-Fuel Bubbles, Stream & Irregular Wet Puddle (<= 300 lines)."""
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


def _new_mat(name: str, rgba: tuple[float, float, float, float] | None = None, rough: float = 0.03) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if rgba is not None:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _obj_coord(nt: Any, root_obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> tuple[Any, Any]:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root_obj is not None:
        tc.object = root_obj
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"], mp


def _shadow_bypass(nt: Any, out: Any, surface_sock: Any) -> Any:
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(surface_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mx


def _irregular_puddle_mask(nt: Any, vec_sock: Any, edge_lo: float, edge_hi: float, shift: tuple[float, float, float]) -> tuple[Any, Any]:
    """Multi-octave Noise + Voronoi Smooth-F1 radial distortion -> organic irregular wavy puddle with crisp edge."""
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(vec_sock, ln.inputs[0])

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = shift
    nt.links.new(vec_sock, mp.inputs["Vector"])

    n_lo = nt.nodes.new("ShaderNodeTexNoise")
    n_lo.inputs["Scale"].default_value, n_lo.inputs["Detail"].default_value, n_lo.inputs["Roughness"].default_value = 2.3, 5.0, 0.58
    nt.links.new(mp.outputs["Vector"], n_lo.inputs["Vector"])

    n_hi = nt.nodes.new("ShaderNodeTexNoise")
    n_hi.inputs["Scale"].default_value, n_hi.inputs["Detail"].default_value, n_hi.inputs["Roughness"].default_value = 6.8, 6.0, 0.62
    nt.links.new(mp.outputs["Vector"], n_hi.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "SMOOTH_F1"
    vor.inputs["Scale"].default_value, vor.inputs["Smoothness"].default_value = 3.2, 0.45
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])

    # Combine centered noise + voronoi into [-0.26 .. +0.26] wavy radial offset
    s1, s2, s3 = (nt.nodes.new("ShaderNodeMapRange") for _ in range(3))
    for nd, lo, hi in ((s1, -0.17, 0.17), (s2, -0.07, 0.07), (s3, -0.14, 0.14)):
        nd.clamp = False
        nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = lo, hi
    nt.links.new(n_lo.outputs["Fac"], s1.inputs["Value"])
    nt.links.new(n_hi.outputs["Fac"], s2.inputs["Value"])
    nt.links.new(vor.outputs["Distance"], s3.inputs["Value"])

    a1, a2, rad_d = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    a1.operation = a2.operation = rad_d.operation = "ADD"
    nt.links.new(s1.outputs["Result"], a1.inputs[0])
    nt.links.new(s2.outputs["Result"], a1.inputs[1])
    nt.links.new(a1.outputs["Value"], a2.inputs[0])
    nt.links.new(s3.outputs["Result"], a2.inputs[1])
    nt.links.new(ln.outputs["Value"], rad_d.inputs[0])
    nt.links.new(a2.outputs["Value"], rad_d.inputs[1])

    msk = nt.nodes.new("ShaderNodeMapRange")
    msk.interpolation_type, msk.clamp = "SMOOTHSTEP", True
    msk.inputs["From Min"].default_value, msk.inputs["From Max"].default_value = edge_lo, edge_hi
    msk.inputs["To Min"].default_value, msk.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(rad_d.outputs["Value"], msk.inputs["Value"])
    return msk.outputs["Result"], ln.outputs["Value"]


def _build_cavitation_mats(wake_root: Any) -> tuple[Any, Any]:
    """Turbulent silvery-white air-in-gasoline TIR cavitation cone + sparkling glassy silvery-champagne micro-bubbles."""
    mw, nt, _, _ = _new_mat("Mat_GT_Cavitation_Wake")
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    raw_v, _ = _obj_coord(nt, wake_root, (1.0, 1.0, 1.0))
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw_v, sep.inputs["Vector"])
    ax_head = nt.nodes.new("ShaderNodeMapRange")
    ax_head.interpolation_type, ax_head.clamp = "SMOOTHSTEP", True
    ax_head.inputs["From Min"].default_value, ax_head.inputs["From Max"].default_value = -C.BULLET_LEN - 0.008, -C.BULLET_LEN + 0.001
    ax_head.inputs["To Min"].default_value, ax_head.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(sep.outputs["X"], ax_head.inputs["Value"])

    ax_tail = nt.nodes.new("ShaderNodeMapRange")
    ax_tail.interpolation_type, ax_tail.clamp = "SMOOTHSTEP", True
    ax_tail.inputs["From Min"].default_value, ax_tail.inputs["From Max"].default_value = -0.300, -0.060
    nt.links.new(sep.outputs["X"], ax_tail.inputs["Value"])

    nv, mp_flow = _obj_coord(nt, wake_root, (18.0, 62.0, 62.0))
    for fk, dx in ((620, 0.0), (760, 6.2)):
        mp_flow.inputs["Location"].default_value = (dx, 0.0, 0.0)
        mp_flow.inputs["Location"].keyframe_insert("default_value", frame=fk)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Distortion"].default_value = 4.2, 7.5, 1.85
    nt.links.new(nv, ns.inputs["Vector"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.72, 0.004
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])

    # Physical air-in-gasoline TIR Fresnel (n_air/n_fuel = 1.0/1.44 = 0.694) -> bright silvery-white grazing mirror!
    fr_tir = nt.nodes.new("ShaderNodeFresnel")
    fr_tir.inputs["IOR"].default_value = 0.694
    nt.links.new(bmp.outputs["Normal"], fr_tir.inputs["Normal"])

    tr_cav = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr_cav.inputs["Color"].default_value = (0.94, 0.96, 0.98, 1.0)
    gl_hi = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl_hi.inputs["Color"].default_value, gl_hi.inputs["Roughness"].default_value = (0.98, 0.99, 1.0, 1.0), 0.015
    nt.links.new(bmp.outputs["Normal"], gl_hi.inputs["Normal"])

    f_spec = nt.nodes.new("ShaderNodeMapRange")
    f_spec.interpolation_type, f_spec.clamp = "SMOOTHSTEP", True
    f_spec.inputs["From Min"].default_value, f_spec.inputs["From Max"].default_value = 0.12, 0.92
    f_spec.inputs["To Min"].default_value, f_spec.inputs["To Max"].default_value = 0.08, 0.90
    nt.links.new(fr_tir.outputs["Fac"], f_spec.inputs["Value"])

    mx1 = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(f_spec.outputs["Result"], mx1.inputs["Fac"])
    nt.links.new(tr_cav.outputs["BSDF"], mx1.inputs[1])
    nt.links.new(gl_hi.outputs["BSDF"], mx1.inputs[2])

    # Crisp glassy silvery-white grazing TIR sheen + turbulent ridge glints (pops cleanly at mobile size!)
    n_crest = nt.nodes.new("ShaderNodeMapRange")
    n_crest.interpolation_type, n_crest.clamp = "SMOOTHSTEP", True
    n_crest.inputs["From Min"].default_value, n_crest.inputs["From Max"].default_value = 0.34, 0.80
    n_crest.inputs["To Min"].default_value, n_crest.inputs["To Max"].default_value = 0.38, 1.35
    nt.links.new(ns.outputs["Fac"], n_crest.inputs["Value"])
    m_tir, m_em = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    m_tir.operation = m_em.operation = "MULTIPLY"
    m_em.inputs[1].default_value = 2.45
    nt.links.new(fr_tir.outputs["Fac"], m_tir.inputs[0])
    nt.links.new(n_crest.outputs["Result"], m_tir.inputs[1])
    nt.links.new(m_tir.outputs["Value"], m_em.inputs[0])
    em_tir = nt.nodes.new("ShaderNodeEmission")
    em_tir.inputs["Color"].default_value = (0.94, 0.97, 1.0, 1.0)
    nt.links.new(m_em.outputs["Value"], em_tir.inputs["Strength"])
    add_tir = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(mx1.outputs["Shader"], add_tir.inputs[0])
    nt.links.new(em_tir.outputs["Emission"], add_tir.inputs[1])

    m_ax = nt.nodes.new("ShaderNodeMath")
    m_ax.operation, m_ax.use_clamp = "MULTIPLY", True
    nt.links.new(ax_head.outputs["Result"], m_ax.inputs[0])
    nt.links.new(ax_tail.outputs["Result"], m_ax.inputs[1])
    tr_out, mx_out = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m_ax.outputs["Value"], mx_out.inputs["Fac"])
    nt.links.new(tr_out.outputs["BSDF"], mx_out.inputs[1])
    nt.links.new(add_tir.outputs["Shader"], mx_out.inputs[2])
    _shadow_bypass(nt, out, mx_out.outputs["Shader"])

    # 2. Sparkling silvery-white / champagne refractive air-in-gasoline micro-bubbles (IOR 0.694 TIR rim)
    mb, ntb, _, _ = _new_mat("Mat_GT_Cavitation_Bubble")
    ntb.nodes.clear()
    bout = ntb.nodes.new("ShaderNodeOutputMaterial")
    frb = ntb.nodes.new("ShaderNodeFresnel")
    frb.inputs["IOR"].default_value = 0.694
    tr_b = ntb.nodes.new("ShaderNodeBsdfTransparent")
    tr_b.inputs["Color"].default_value = (0.92, 0.94, 0.96, 1.0)
    gl_b = ntb.nodes.new("ShaderNodeBsdfGlossy")
    gl_b.inputs["Color"].default_value, gl_b.inputs["Roughness"].default_value = (1.0, 0.98, 0.94, 1.0), 0.012
    mb1 = ntb.nodes.new("ShaderNodeMixShader")
    ntb.links.new(frb.outputs["Fac"], mb1.inputs["Fac"])
    ntb.links.new(tr_b.outputs["BSDF"], mb1.inputs[1])
    ntb.links.new(gl_b.outputs["BSDF"], mb1.inputs[2])

    pwb, mulb = ntb.nodes.new("ShaderNodeMath"), ntb.nodes.new("ShaderNodeMath")
    pwb.operation, pwb.use_clamp, pwb.inputs[1].default_value = "POWER", True, 1.4
    mulb.operation, mulb.inputs[1].default_value = "MULTIPLY", 3.1
    ntb.links.new(frb.outputs["Fac"], pwb.inputs[0])
    ntb.links.new(pwb.outputs["Value"], mulb.inputs[0])
    emb = ntb.nodes.new("ShaderNodeEmission")
    emb.inputs["Color"].default_value = (0.98, 0.97, 0.93, 1.0)
    ntb.links.new(mulb.outputs["Value"], emb.inputs["Strength"])
    addb = ntb.nodes.new("ShaderNodeAddShader")
    ntb.links.new(mb1.outputs["Shader"], addb.inputs[0])
    ntb.links.new(emb.outputs["Emission"], addb.inputs[1])
    _shadow_bypass(ntb, bout, addb.outputs["Shader"])
    return mw, mb


def _build_stream_and_puddle_mats(tank_root: Any) -> tuple[Any, Any, Any]:
    """Turbulent rippled amber stream + darkened charcoal wet-concrete soak + crystal-clear IOR 1.44 gasoline pool."""
    ms, nt, bsdf, out = _new_mat("Mat_GT_Gasoline_Stream", (1.0, 0.94, 0.72, 1.0), 0.018)
    bsdf.inputs["IOR"].default_value = 1.44
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.96
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.75, 0.012
    vs, mp_s = _obj_coord(nt, tank_root, (16.0, 16.0, 26.0))
    for fk, dz in ((824, 0.0), (1050, 9.5)):
        mp_s.inputs["Location"].default_value = (0.0, 0.0, dz)
        mp_s.inputs["Location"].keyframe_insert("default_value", frame=fk)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Distortion"].default_value = 3.5, 6.0, 1.4
    nt.links.new(vs, ns.inputs["Vector"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.24, 0.0025
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value, vol.inputs["Density"].default_value = (0.95, 0.68, 0.16, 1.0), 4.6
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    _shadow_bypass(nt, out, bsdf.outputs["BSDF"])

    # Outer darkened wet-concrete soak margin (~55% darkened charcoal-slate, semi-glossy Rough=0.18, feathered edge — ZERO blue halo!)
    mh, nth, _, _ = _new_mat("Mat_GT_WetConcrete_Halo")
    nth.nodes.clear()
    outh = nth.nodes.new("ShaderNodeOutputMaterial")
    vh, _ = _obj_coord(nth, None, (1.0, 1.0, 1.0))
    msk_h, _ = _irregular_puddle_mask(nth, vh, edge_lo=0.58, edge_hi=0.88, shift=(1.7, -0.9, 0.0))

    n_pore = nth.nodes.new("ShaderNodeTexNoise")
    n_pore.inputs["Scale"].default_value, n_pore.inputs["Detail"].default_value = 32.0, 6.0
    nth.links.new(vh, n_pore.inputs["Vector"])
    bmph = nth.nodes.new("ShaderNodeBump")
    bmph.inputs["Strength"].default_value, bmph.inputs["Distance"].default_value = 0.22, 0.0018
    nth.links.new(n_pore.outputs["Fac"], bmph.inputs["Height"])

    tr_wet = nth.nodes.new("ShaderNodeBsdfTransparent")
    tr_wet.inputs["Color"].default_value = (0.44, 0.43, 0.42, 1.0)
    gl_wet = nth.nodes.new("ShaderNodeBsdfGlossy")
    gl_wet.inputs["Color"].default_value, gl_wet.inputs["Roughness"].default_value = (0.24, 0.25, 0.27, 1.0), 0.18
    nth.links.new(bmph.outputs["Normal"], gl_wet.inputs["Normal"])
    fr_wh = nth.nodes.new("ShaderNodeFresnel")
    fr_wh.inputs["IOR"].default_value = 1.34
    nth.links.new(bmph.outputs["Normal"], fr_wh.inputs["Normal"])
    frh = nth.nodes.new("ShaderNodeMapRange")
    frh.clamp = True
    frh.inputs["To Min"].default_value, frh.inputs["To Max"].default_value = 0.02, 0.13
    nth.links.new(fr_wh.outputs["Fac"], frh.inputs["Value"])

    mx_w = nth.nodes.new("ShaderNodeMixShader")
    nth.links.new(frh.outputs["Result"], mx_w.inputs["Fac"])
    nth.links.new(tr_wet.outputs["BSDF"], mx_w.inputs[1])
    nth.links.new(gl_wet.outputs["BSDF"], mx_w.inputs[2])
    tr_clr, mxh = nth.nodes.new("ShaderNodeBsdfTransparent"), nth.nodes.new("ShaderNodeMixShader")
    nth.links.new(msk_h, mxh.inputs["Fac"])
    nth.links.new(tr_clr.outputs["BSDF"], mxh.inputs[1])
    nth.links.new(mx_w.outputs["Shader"], mxh.inputs[2])
    _shadow_bypass(nth, outh, mxh.outputs["Shader"])

    # Inner crystal-clear thin liquid gasoline pool (Transparent >= 0.90, IOR 1.44, Roughness 0.02, colorless sky reflections!)
    mp, ntp, _, _ = _new_mat("Mat_GT_Gasoline_Puddle")
    ntp.nodes.clear()
    outp = ntp.nodes.new("ShaderNodeOutputMaterial")
    vp, _ = _obj_coord(ntp, None, (1.0, 1.0, 1.0))
    msk_p, lnp = _irregular_puddle_mask(ntp, vp, edge_lo=0.71, edge_hi=0.80, shift=(1.7, -0.9, 0.0))

    tw = ntp.nodes.new("ShaderNodeTexWave")
    tw.wave_type, tw.rings_direction = "RINGS", "Z"
    tw.inputs["Scale"].default_value, tw.inputs["Distortion"].default_value = 8.2, 1.35
    ntp.links.new(vp, tw.inputs["Vector"])
    for fk, ph in ((846, 0.0), (1050, -24.0)):
        tw.inputs["Phase Offset"].default_value = ph
        tw.inputs["Phase Offset"].keyframe_insert("default_value", frame=fk)
    att = ntp.nodes.new("ShaderNodeMapRange")
    att.interpolation_type, att.clamp = "SMOOTHSTEP", True
    att.inputs["From Min"].default_value, att.inputs["From Max"].default_value = 0.0, 0.78
    att.inputs["To Min"].default_value, att.inputs["To Max"].default_value = 0.24, 0.025
    ntp.links.new(lnp, att.inputs["Value"])
    bmpp = ntp.nodes.new("ShaderNodeBump")
    bmpp.inputs["Distance"].default_value = 0.0026
    ntp.links.new(att.outputs["Result"], bmpp.inputs["Strength"])
    ntp.links.new(tw.outputs["Fac"], bmpp.inputs["Height"])

    tr_amb = ntp.nodes.new("ShaderNodeBsdfTransparent")
    tr_amb.inputs["Color"].default_value = (0.94, 0.91, 0.82, 1.0)
    gl_amb = ntp.nodes.new("ShaderNodeBsdfGlossy")
    gl_amb.inputs["Color"].default_value, gl_amb.inputs["Roughness"].default_value = (0.98, 0.99, 1.0, 1.0), 0.020
    ntp.links.new(bmpp.outputs["Normal"], gl_amb.inputs["Normal"])
    fr_p = ntp.nodes.new("ShaderNodeFresnel")
    fr_p.inputs["IOR"].default_value = 1.44
    ntp.links.new(bmpp.outputs["Normal"], fr_p.inputs["Normal"])
    fr_cl = ntp.nodes.new("ShaderNodeMapRange")
    fr_cl.clamp = True
    fr_cl.inputs["To Min"].default_value, fr_cl.inputs["To Max"].default_value = 0.05, 0.50
    ntp.links.new(fr_p.outputs["Fac"], fr_cl.inputs["Value"])

    mx_flm = ntp.nodes.new("ShaderNodeMixShader")
    ntp.links.new(fr_cl.outputs["Result"], mx_flm.inputs["Fac"])
    ntp.links.new(tr_amb.outputs["BSDF"], mx_flm.inputs[1])
    ntp.links.new(gl_amb.outputs["BSDF"], mx_flm.inputs[2])
    tr_out, mx_ed = ntp.nodes.new("ShaderNodeBsdfTransparent"), ntp.nodes.new("ShaderNodeMixShader")
    ntp.links.new(msk_p, mx_ed.inputs["Fac"])
    ntp.links.new(tr_out.outputs["BSDF"], mx_ed.inputs[1])
    ntp.links.new(mx_flm.outputs["Shader"], mx_ed.inputs[2])
    _shadow_bypass(ntp, outp, mx_ed.outputs["Shader"])
    return ms, mh, mp


def build_cavitation_and_leak_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build refractive TIR cavitation wake, sparkling air bubbles, turbulent leak stream & wet charcoal concrete puddle."""
    wake, bub = _build_cavitation_mats(local_roots.get("wake"))
    stream, halo, puddle = _build_stream_and_puddle_mats(local_roots.get("tank"))
    return {
        "cavitation_wake": wake, "cavitation_bubble": bub,
        "gasoline_stream": stream, "puddle_wet_halo": halo, "gasoline_puddle": puddle,
    }
