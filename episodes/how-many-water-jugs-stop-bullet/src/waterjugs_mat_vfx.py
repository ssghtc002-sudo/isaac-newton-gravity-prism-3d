"""waterjugs_mat_vfx.py — V5 VFX Shaders: Aerated Sunlit Splash, Clamped Grazing Cavitation, Swept UV Ribbons, Refractive Bubbles & Crisp Jets (<= 340 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import waterjugs_contract as C  # noqa: E402


def _key_val(nt: Any, node_name: str, keys: list[tuple[int, float]]) -> None:
    nd = nt.nodes.get(node_name)
    if nd is None: return
    for fr, val in keys:
        nd.outputs[0].default_value = float(val); nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
    if getattr(nt, "animation_data", None) and nt.animation_data.action:
        SA.set_fcurve_interp(nt, interp="BEZIER", handle_type="AUTO_CLAMPED")


def _m(nt: Any, op: str, a: Any, b: Any = None, *, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    if isinstance(a, (int, float)): nd.inputs[0].default_value = float(a)
    else: nt.links.new(a, nd.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)): nd.inputs[1].default_value = float(b)
        else: nt.links.new(b, nd.inputs[1])
    return nd.outputs["Value"]


def _mr(nt: Any, src: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0, smooth: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.clamp = True
    if smooth: nd.interpolation_type = "SMOOTHSTEP"
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = f0, f1
    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = t0, t1
    nt.links.new(src, nd.inputs["Value"]); return nd.outputs["Result"]


def _mix_sh(nt: Any, fac: Any, s1: Any, s2: Any) -> Any:
    mx = nt.nodes.new("ShaderNodeMixShader")
    if isinstance(fac, (int, float)): mx.inputs["Fac"].default_value = float(fac)
    else: nt.links.new(fac, mx.inputs["Fac"])
    nt.links.new(s1, mx.inputs[1]); nt.links.new(s2, mx.inputs[2]); return mx.outputs["Shader"]


def _init_vfx_mat(name: str, local_root: Any) -> tuple[Any, Any, Any, Any, Any, Any]:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, lp, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None: tc.object = local_root
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (0.985, 0.996, 1.0, 1.0)
    return mat, nt, out, lp, tc, tr


def _finish_shadow_bypass(nt: Any, lp: Any, shader_out: Any, tr: Any, out: Any) -> None:
    nt.links.new(_mix_sh(nt, lp.outputs["Is Shadow Ray"], shader_out, tr.outputs["BSDF"]), out.inputs["Surface"])


def _build_mach_bowwave(local_root: Any) -> Any:
    """Soft feathered core-weighted grazing Mach shockwave (alpha <= 0.13, unchanged on locked Beat 1A!)."""
    mat, nt, out, lp, tc, tr = _init_vfx_mat("Mat_VFX_MachBowWave", local_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    fade_tail = _mr(nt, sep.outputs["X"], -0.185, -0.028, 0.0, 1.0, smooth=True)
    fade_nose = _mr(nt, sep.outputs["X"], 0.000, -0.016, 0.0, 1.0, smooth=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.45
    bell = _m(nt, "MULTIPLY", lw.outputs["Facing"], _m(nt, "SUBTRACT", 1.0, lw.outputs["Facing"]))
    mp, ns = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise")
    mp.inputs["Scale"].default_value = (4.0, 26.0, 26.0)
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 1.6, 5.0
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    fac = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", fade_tail, fade_nose), _m(nt, "MULTIPLY", bell, _mr(nt, ns.outputs["Fac"], 0.25, 0.80, 0.40, 1.00))), 0.50, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.88, 0.96, 1.0, 1.0), 2.4
    _finish_shadow_bypass(nt, lp, _mix_sh(nt, fac, tr.outputs["BSDF"], em.outputs["Emission"]), tr, out)
    return mat


def _build_air_streak_mat(local_root: Any) -> Any:
    """Subtle sunlit supersonic slipstream motion streaks behind bullets (unchanged on locked Beat 1A!)."""
    mat, nt, out, lp, tc, tr = _init_vfx_mat("Mat_VFX_AirStreaks", local_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    bell = _m(nt, "MULTIPLY", sep.outputs["X"], _m(nt, "SUBTRACT", 1.0, sep.outputs["X"]))
    fac = _m(nt, "MULTIPLY", bell, 0.48, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.94, 0.97, 1.0, 1.0), 1.8
    _finish_shadow_bypass(nt, lp, _mix_sh(nt, fac, tr.outputs["BSDF"], em.outputs["Emission"]), tr, out)
    return mat


def _build_refractive_cavitation(
    name: str, local_root: Any, rim_max: float = 0.96, base_glow: float = 0.92, v5_glow: float = 1.05,
) -> Any:
    """Bit-identical V4 for f<=350; V5 grazing Fresnel-only rim (0.85..1.15) + Backfacing->Transparent for f>=420!"""
    mat, nt, out, lp, tc, tr = _init_vfx_mat(name, local_root)
    noise, vor = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexVoronoi")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value, noise.inputs["Roughness"].default_value = 48.0, 8.0, 0.72
    vor.inputs["Scale"].default_value = 78.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"]); nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    mix_h = nt.nodes.new("ShaderNodeMix")
    mix_h.data_type, mix_h.inputs[0].default_value = "FLOAT", 0.42
    nt.links.new(noise.outputs["Fac"], mix_h.inputs[2]); nt.links.new(vor.outputs["Distance"], mix_h.inputs[3])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.62, 0.0038
    nt.links.new(mix_h.outputs[0], bump.inputs["Height"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.56
    nt.links.new(bump.outputs["Normal"], lw.inputs["Normal"])
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.98, 0.996, 1.0, 1.0), 0.025
    nt.links.new(bump.outputs["Normal"], gl.inputs["Normal"])

    v_em = nt.nodes.new("ShaderNodeValue")
    v_em.name = v_em.label = "Cav_SilverGlow"
    em_rim = nt.nodes.new("ShaderNodeEmission")
    em_rim.inputs["Color"].default_value = (0.95, 0.988, 1.0, 1.0)
    nt.links.new(v_em.outputs[0], em_rim.inputs["Strength"])

    # Branch A (f<=350): exact V4 cavitation for locked frame_0320
    rim_v4 = _mr(nt, _m(nt, "POWER", lw.outputs["Facing"], 1.55), 0.03, 0.72, 0.10, rim_max)
    sh_v4 = _mix_sh(nt, rim_v4, tr.outputs["BSDF"], _mix_sh(nt, 0.46, gl.outputs["BSDF"], em_rim.outputs["Emission"]))

    # Branch B (f>=420): tight grazing Fresnel rim-only + Backfacing->Transparent so bullets/shards stay crystal clear!
    rim_v5 = _mr(nt, _m(nt, "POWER", lw.outputs["Facing"], 2.8), 0.20, 0.88, 0.02, 0.78)
    skin_v5 = _mix_sh(nt, 0.28, gl.outputs["BSDF"], em_rim.outputs["Emission"])
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sh_v5 = _mix_sh(nt, geom.outputs["Backfacing"], _mix_sh(nt, rim_v5, tr.outputs["BSDF"], skin_v5), tr.outputs["BSDF"])

    v_bl = nt.nodes.new("ShaderNodeValue")
    v_bl.name = v_bl.label = "Cav_V5Blend"
    _finish_shadow_bypass(nt, lp, _mix_sh(nt, v_bl.outputs[0], sh_v4, sh_v5), tr, out)
    _key_val(nt, "Cav_SilverGlow", [(1, base_glow), (350, base_glow), (420, v5_glow), (1158, v5_glow * 0.92), (C.TOTAL_FRAMES, v5_glow * 0.86)])
    _key_val(nt, "Cav_V5Blend", [(1, 0.0), (350, 0.0), (420, 1.0), (C.TOTAL_FRAMES, 1.0)])
    return mat


def _build_micro_bubble_mat(local_root: Any) -> Any:
    """Bit-identical V4 (1.35) at f<=350; V5 glossy refractive grazing-Fresnel-ONLY (0.55..0.75) for f>=420!"""
    mat, nt, out, lp, _tc, tr = _init_vfx_mat("Mat_VFX_MicroBubbles", local_root)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.60
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.99, 0.998, 1.0, 1.0), 0.018
    v_em = nt.nodes.new("ShaderNodeValue")
    v_em.name = v_em.label = "Bub_SilverGlow"
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.97, 0.992, 1.0, 1.0)
    nt.links.new(v_em.outputs[0], em.inputs["Strength"])

    # Branch A (f<=350): exact V4 micro-bubble
    sh_v4 = _mix_sh(nt, _mr(nt, lw.outputs["Fresnel"], 0.0, 1.0, 0.30, 0.98), tr.outputs["BSDF"], _mix_sh(nt, 0.48, gl.outputs["BSDF"], em.outputs["Emission"]))

    # Branch B (f>=420): transparent center (0.06), crisp glossy Rough 0.015 rim (0.85), grazing-Fresnel-only glow!
    lw5 = nt.nodes.new("ShaderNodeLayerWeight")
    lw5.inputs["Blend"].default_value = 0.46
    fp = _m(nt, "POWER", lw5.outputs["Fresnel"], 2.4)
    gl5 = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl5.inputs["Color"].default_value, gl5.inputs["Roughness"].default_value = (0.99, 0.998, 1.0, 1.0), 0.015
    skin_v5 = _mix_sh(nt, _m(nt, "MULTIPLY", fp, 0.42, clamp=True), gl5.outputs["BSDF"], em.outputs["Emission"])
    sh_v5 = _mix_sh(nt, _mr(nt, fp, 0.0, 1.0, 0.06, 0.85), tr.outputs["BSDF"], skin_v5)

    v_bl = nt.nodes.new("ShaderNodeValue")
    v_bl.name = v_bl.label = "Bub_V5Blend"
    _finish_shadow_bypass(nt, lp, _mix_sh(nt, v_bl.outputs[0], sh_v4, sh_v5), tr, out)
    _key_val(nt, "Bub_SilverGlow", [(1, 1.35), (350, 1.35), (420, 0.68), (1158, 0.62), (C.TOTAL_FRAMES, 0.58)])
    _key_val(nt, "Bub_V5Blend", [(1, 0.0), (350, 0.0), (420, 1.0), (C.TOTAL_FRAMES, 1.0)])
    return mat


def _build_drag_flow_contours(name: str, local_root: Any, jugs_root: Any, strength: float = 2.2, max_alpha: float = 0.30) -> Any:
    """Delicate Fresnel-weighted supersonic bow-shock luminescence strictly object-space clamped INSIDE Top Jug #3 water."""
    mat, nt, out, lp, tc, tr = _init_vfx_mat(name, local_root)
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])
    # u=0 nose collar (subtle warm amber) -> u=1 trailing wake (glassy silver-cyan)
    cr = nt.nodes.new("ShaderNodeValToRGB")
    el = cr.color_ramp.elements
    el[0].position, el[0].color = 0.00, (1.00, 0.50, 0.10, 1.0)
    el[1].position, el[1].color = 0.32, (0.55, 0.90, 1.00, 1.0)
    e2 = el.new(0.75)
    e2.color = (0.30, 0.86, 1.00, 1.0)
    nt.links.new(sep_uv.outputs["X"], cr.inputs["Fac"])

    u_fade = _mr(nt, _m(nt, "MULTIPLY", sep_uv.outputs["X"], _m(nt, "SUBTRACT", 1.0, sep_uv.outputs["X"])), 0.0, 0.16, 0.0, 1.0, smooth=True)
    w_bell = _m(nt, "POWER", _mr(nt, _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", sep_uv.outputs["Y"], _m(nt, "SUBTRACT", 1.0, sep_uv.outputs["Y"])), 4.0), 0.0, 1.0, 0.0, 1.0), 1.55)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    fres_w = _mr(nt, _m(nt, "POWER", lw.outputs["Facing"], 1.35), 0.0, 1.0, 0.35, 1.00)

    # Local-space Jug-Rack Top Jug #3 water volume clip mask (alpha==0.0 outside intact Jug #3 water!)
    tc_j, sep_p = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    if jugs_root is not None: tc_j.object = jugs_root
    nt.links.new(tc_j.outputs["Object"], sep_p.inputs["Vector"])
    j3_x0, j3_x1 = C.JUG_XS[2] - 0.5 * C.JUG_W + 0.004, C.JUG_XS[2] + 0.5 * C.JUG_W - 0.004
    j3_z0, j3_z1 = C.Z_TOP_SHELF + 0.008, C.Z_TOP_SHELF + 0.198
    mx_lo = _mr(nt, sep_p.outputs["X"], j3_x0, j3_x0 + 0.006, 0.0, 1.0, smooth=True)
    mx_hi = _mr(nt, sep_p.outputs["X"], j3_x1 - 0.006, j3_x1, 1.0, 0.0, smooth=True)
    my_in = _mr(nt, _m(nt, "ABSOLUTE", sep_p.outputs["Y"]), 0.060, 0.068, 1.0, 0.0, smooth=True)
    mz_lo = _mr(nt, sep_p.outputs["Z"], j3_z0, j3_z0 + 0.008, 0.0, 1.0, smooth=True)
    mz_hi = _mr(nt, sep_p.outputs["Z"], j3_z1 - 0.010, j3_z1, 1.0, 0.0, smooth=True)
    vol_clip = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", mx_lo, mx_hi), my_in), _m(nt, "MULTIPLY", mz_lo, mz_hi), clamp=True)

    feath = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", u_fade, w_bell), fres_w), max_alpha, clamp=True)
    v_int = nt.nodes.new("ShaderNodeValue")
    v_int.name = v_int.label = "Drag_Intensity"
    fac = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", v_int.outputs[0], feath), vol_clip, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(cr.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = strength
    _finish_shadow_bypass(nt, lp, _mix_sh(nt, fac, tr.outputs["BSDF"], em.outputs["Emission"]), tr, out)
    _key_val(nt, "Drag_Intensity", [(1, 0.0), (680, 0.0), (702, 0.85), (760, 0.92), (910, 1.00), (995, 1.05), (1006, 0.0), (C.TOTAL_FRAMES, 0.0)])
    return mat


def _build_aerated_water_splash(local_root: Any) -> Any:
    """Physically translucent sunlit water (~75% clear Glass IOR 1.333 + Transparent, ~25% semi-translucent rim foam <=0.58)."""
    mat, nt, out, lp, tc, tr = _init_vfx_mat("Mat_VFX_AeratedWaterSplash", local_root)
    ns1, ns2 = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    ns1.inputs["Scale"].default_value, ns1.inputs["Detail"].default_value, ns1.inputs["Distortion"].default_value = 42.0, 9.0, 1.65
    ns2.inputs["Scale"].default_value, ns2.inputs["Detail"].default_value, ns2.inputs["Roughness"].default_value = 74.0, 7.0, 0.65
    nt.links.new(tc.outputs["Object"], ns1.inputs["Vector"]); nt.links.new(tc.outputs["Object"], ns2.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.24, 0.0018
    nt.links.new(ns2.outputs["Fac"], bump.inputs["Height"])

    # ~75% Base sheet body: glossy refractive clear water (Glass BSDF IOR=1.333 + Transparent via grazing Fresnel)
    glass = nt.nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value = (0.94, 0.992, 1.0, 1.0)
    glass.inputs["Roughness"].default_value, glass.inputs["IOR"].default_value = 0.050, 1.333
    nt.links.new(bump.outputs["Normal"], glass.inputs["Normal"])
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (1.0, 1.0, 1.0, 1.0), 0.022
    nt.links.new(bump.outputs["Normal"], gl.inputs["Normal"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    nt.links.new(bump.outputs["Normal"], lw.inputs["Normal"])
    liq_spec = _mix_sh(nt, _m(nt, "MULTIPLY", _m(nt, "POWER", lw.outputs["Fresnel"], 2.3), 0.36, clamp=True), glass.outputs["BSDF"], gl.outputs["BSDF"])
    clear_w = _mix_sh(nt, _mr(nt, lw.outputs["Fresnel"], 0.0, 1.0, 0.34, 0.92), tr.outputs["BSDF"], liq_spec)

    # ~25% Aerated foam crests ONLY at turbulent breaking rims/tips (semi-translucent 0.56 max opacity — NEVER opaque 1.0!)
    foam_p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    foam_p.inputs["Base Color"].default_value, foam_p.inputs["Roughness"].default_value = (0.97, 0.995, 1.0, 1.0), 0.28
    foam_p.inputs["Specular IOR Level"].default_value, foam_p.inputs["Emission Strength"].default_value = 0.60, 0.0
    nt.links.new(bump.outputs["Normal"], foam_p.inputs["Normal"])
    trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
    trans.inputs["Color"].default_value = (0.96, 0.992, 1.0, 1.0)
    nt.links.new(bump.outputs["Normal"], trans.inputs["Normal"])
    aer_foam = _mix_sh(nt, 0.56, tr.outputs["BSDF"], _mix_sh(nt, 0.52, foam_p.outputs["BSDF"], trans.outputs["BSDF"]))

    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])
    tip_mask = _mr(nt, sep_uv.outputs["Y"], 0.54, 0.94, 0.0, 1.0, smooth=True)
    rim_u = _mr(nt, _m(nt, "ABSOLUTE", _m(nt, "SUBTRACT", sep_uv.outputs["X"], 0.5)), 0.28, 0.50, 0.0, 0.80, smooth=True)
    uv_crest = _m(nt, "MAXIMUM", tip_mask, rim_u, clamp=True)
    foam_fac = _m(nt, "MULTIPLY", _mr(nt, ns1.outputs["Fac"], 0.52, 0.80, 0.0, 1.0, smooth=True), uv_crest, clamp=True)
    body_sh = _mix_sh(nt, foam_fac, clear_w, aer_foam)

    edge_u = _mr(nt, _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", sep_uv.outputs["X"], _m(nt, "SUBTRACT", 1.0, sep_uv.outputs["X"])), 4.0), 0.0, 0.36, 0.06, 1.0, smooth=True)
    top_tear = _mr(nt, sep_uv.outputs["Y"], 0.45, 0.98, 1.0, 0.14, smooth=True)
    perf_in = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", edge_u, top_tear), _mr(nt, ns2.outputs["Fac"], 0.26, 0.80, 0.08, 1.32))
    alpha_mask = _mr(nt, perf_in, 0.28, 0.60, 0.0, 0.90, smooth=True)
    _finish_shadow_bypass(nt, lp, _mix_sh(nt, alpha_mask, tr.outputs["BSDF"], body_sh), tr, out)
    return mat


def _build_refractive_water_stream(
    name: str, local_root: Any, *, rough: float = 0.025, bump_str: float = 0.14, rim_glint: float = 0.36,
) -> Any:
    """100% pure glossy clear refractive water (Glass BSDF IOR=1.333, Rough 0.02-0.04, ZERO diffuse/translucent/emission!)."""
    mat, nt, out, lp, tc, tr = _init_vfx_mat(name, local_root)
    mp, noise, bump = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 0.45)
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value, noise.inputs["Roughness"].default_value = 46.0, 6.0, 0.56
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = bump_str, 0.0012
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"]); nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])

    glass = nt.nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value = (0.96, 0.995, 1.0, 1.0)
    glass.inputs["Roughness"].default_value, glass.inputs["IOR"].default_value = rough, 1.333
    nt.links.new(bump.outputs["Normal"], glass.inputs["Normal"])

    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (1.0, 1.0, 1.0, 1.0), 0.014
    nt.links.new(bump.outputs["Normal"], gl.inputs["Normal"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    nt.links.new(bump.outputs["Normal"], lw.inputs["Normal"])
    glint_fac = _m(nt, "MULTIPLY", _m(nt, "POWER", lw.outputs["Fresnel"], 2.5), rim_glint, clamp=True)
    liq = _mix_sh(nt, glint_fac, glass.outputs["BSDF"], gl.outputs["BSDF"])
    vis_fac = _mr(nt, lw.outputs["Fresnel"], 0.0, 1.0, 0.42, 0.96)
    _finish_shadow_bypass(nt, lp, _mix_sh(nt, vis_fac, tr.outputs["BSDF"], liq), tr, out)
    return mat


def _build_feathered_core_mist(local_root: Any) -> Any:
    """Airy translucent sunlit spray mist -> STRICT 0.0 inside silhouette, ZERO emission, max opacity <=0.34!"""
    mat, nt, out, lp, tc, tr = _init_vfx_mat("Mat_VFX_AeratedCoreMist", local_root)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = nt.nodes.new("ShaderNodeVectorMath")
    dot_ni.operation = "DOT_PRODUCT"
    nt.links.new(geom.outputs["Normal"], dot_ni.inputs[0]); nt.links.new(geom.outputs["Incoming"], dot_ni.inputs[1])
    core_ni = _m(nt, "POWER", _m(nt, "ABSOLUTE", dot_ni.outputs["Value"]), 2.6)

    sub, r_len = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath")
    sub.operation, sub.inputs[1].default_value, r_len.operation = "SUBTRACT", (0.5, 0.5, 0.42), "LENGTH"
    nt.links.new(tc.outputs["Generated"], sub.inputs[0]); nt.links.new(sub.outputs["Vector"], r_len.inputs[0])
    rad_fade = _mr(nt, r_len.outputs["Value"], 0.12, 0.38, 1.0, 0.0, smooth=True)

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 22.0, 10.0
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = 0.72, 1.50
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    n_wisp = _mr(nt, ns.outputs["Fac"], 0.44, 0.80, 0.0, 0.34, smooth=True)

    fac = _m(nt, "MULTIPLY", _m(nt, "MULTIPLY", core_ni, rad_fade), n_wisp, clamp=True)
    mist_p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    mist_p.inputs["Base Color"].default_value, mist_p.inputs["Roughness"].default_value = (0.97, 0.995, 1.0, 1.0), 0.30
    mist_p.inputs["Emission Strength"].default_value = 0.0
    trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
    trans.inputs["Color"].default_value = (0.96, 0.992, 1.0, 1.0)
    _finish_shadow_bypass(nt, lp, _mix_sh(nt, fac, tr.outputs["BSDF"], _mix_sh(nt, 0.52, mist_p.outputs["BSDF"], trans.outputs["BSDF"])), tr, out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    return {
        "mach_bowwave": _build_mach_bowwave(local_roots["bullet_556"]),
        "air_streak": _build_air_streak_mat(local_roots["vfx"]),
        "cavitation_bubble": _build_refractive_cavitation("Mat_VFX_Cavitation556", local_roots["vfx"], rim_max=0.96, base_glow=0.95, v5_glow=1.08),
        "cavitation_9mm": _build_refractive_cavitation("Mat_VFX_Cavitation9mm", local_roots["vfx"], rim_max=0.92, base_glow=0.80, v5_glow=0.90),
        "micro_bubble": _build_micro_bubble_mat(local_roots["vfx"]),
        "drag_contour": _build_drag_flow_contours("Mat_VFX_HydroDragRibbons", local_roots["bullet_556"], local_roots["jugs"], strength=2.2, max_alpha=0.30),
        "water_spray": _build_aerated_water_splash(local_roots["vfx"]),
        "water_droplet": _build_refractive_water_stream("Mat_VFX_WaterDroplet", local_roots["vfx"], rough=0.024, bump_str=0.05, rim_glint=0.34),
        "water_foam": _build_feathered_core_mist(local_roots["vfx"]),
        "water_jet": _build_refractive_water_stream("Mat_VFX_WaterJet", local_roots["vfx"], rough=0.026, bump_str=0.14, rim_glint=0.36),
    }
