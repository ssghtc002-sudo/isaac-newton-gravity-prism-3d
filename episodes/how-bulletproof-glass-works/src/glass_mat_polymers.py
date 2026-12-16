"""glass_mat_polymers.py — Sapphire-Ice Hard Glass (L1/L3/L5) vs Warm Amber-Gold Polymer/Polycarb (L2/L4/L6/L7) w/ Active Pulses (<= 330 lines)."""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (str(_EP_SRC), str(_EP_SRC.parents[2] / "src"), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import glass_mat_vfx as MV  # noqa: E402
from glass_mat_highlights import LAYER_PULSE_SCHEDULES, keyframe_val  # noqa: E402


def _radial_yz(nt: Any, root: Any) -> Any:
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(MV.obj_vec(nt, root), sep.inputs["Vector"])
    return MV.math_n(
        nt, "SQRT",
        MV.math_n(
            nt, "ADD",
            MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]),
            MV.math_n(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"]),
        ),
    )


def _add_glass_cyan_edge_pulse(nt: Any, glass_root: Any, v_glow: Any, is_cut_face: bool) -> tuple[Any, Any]:
    """Electric ice-cyan active layer highlight on hard soda-lime glass (L1, L3, L5) + subtle idle sapphire Fresnel."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    front_only = MV.math_n(nt, "SUBTRACT", 1.0, geom.outputs["Backfacing"], True)
    r_rad = _radial_yz(nt, glass_root)
    r_mask = MV.map_range(nt, r_rad, 0.014, 0.210, 1.0, 0.24, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    edge = MV.math_n(nt, "ADD", 0.34 if is_cut_face else 0.16, MV.math_n(nt, "MULTIPLY", lw.outputs["Fresnel"], 0.66 if is_cut_face else 0.84, True), True)
    env = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", r_mask, edge, True), front_only, True)

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.30, 0.90, 1.00, 1.0)
    em_peak = 4.8 if is_cut_face else 3.6
    em_idle = 0.28 if is_cut_face else 0.16
    nt.links.new(MV.math_n(nt, "ADD", em_idle, MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", env, v_glow.outputs[0], True), em_peak)), em.inputs["Strength"])

    a_cap = 0.40 if is_cut_face else 0.26
    a_idle = 0.06 if is_cut_face else 0.04
    alpha = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", edge, a_idle, True), MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", env, v_glow.outputs[0], True), a_cap, True), True)
    return em.outputs["Emission"], alpha


def _add_pvb_stretch_sheen(nt: Any, glass_root: Any, v_glow: Any, is_cut_face: bool) -> tuple[Any, Any]:
    """Warm amber-gold elastomer base glow + molten amber-gold active impact/stretch pulse on tough polymer layers (L2/L4/L6)."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    front_only = MV.math_n(nt, "SUBTRACT", 1.0, geom.outputs["Backfacing"], True)
    r_rad = _radial_yz(nt, glass_root)
    r_mask = MV.map_range(nt, r_rad, 0.010, 0.215, 1.0, 0.30, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.46
    graz = MV.math_n(nt, "ADD", 0.38 if is_cut_face else 0.22, MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "POWER", lw.outputs["Fresnel"], 1.8, True), 0.62 if is_cut_face else 0.78, True), True)
    ring = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, r_rad, 0.016, 0.048, 0.0, 1.0), MV.map_range(nt, r_rad, 0.085, 0.165, 1.0, 0.0), True)
    active_env = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", graz, r_mask, True), MV.math_n(nt, "MULTIPLY", ring, 0.35, True), True), front_only, True)
    cue = MV.math_n(nt, "MULTIPLY", active_env, v_glow.outputs[0], True)

    gs = nt.nodes.new("ShaderNodeBsdfGlossy")
    gs.inputs["Color"].default_value, gs.inputs["Roughness"].default_value = (1.00, 0.68, 0.18, 1.0), 0.048
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.00, 0.62, 0.10, 1.0)
    em_peak = 5.2 if is_cut_face else 4.2
    nt.links.new(MV.math_n(nt, "ADD", 0.42 if is_cut_face else 0.26, MV.math_n(nt, "MULTIPLY", cue, em_peak)), em.inputs["Strength"])

    add_s = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(gs.outputs["BSDF"], add_s.inputs[0])
    nt.links.new(em.outputs["Emission"], add_s.inputs[1])
    base_a = 0.14 if is_cut_face else 0.09
    alpha = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", front_only, base_a, True), MV.math_n(nt, "MULTIPLY", cue, 0.42 if is_cut_face else 0.32, True), True)
    return add_s.outputs["Shader"], alpha


def _add_l7_elastic_dome_stress(nt: Any, poly_root: Any, v_glow: Any, is_cut_face: bool) -> tuple[Any, Any]:
    """Warm amber-gold flexible polycarbonate trampoline rim pulse (keeps bowed center crystal clear so trapped slug pops!)."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    front_only = MV.math_n(nt, "SUBTRACT", 1.0, geom.outputs["Backfacing"], True)
    r_rad = _radial_yz(nt, poly_root)
    dome_in = MV.map_range(nt, r_rad, 0.030, 0.078, 0.18 if is_cut_face else 0.0, 1.0, "SMOOTHSTEP")
    dome_out = MV.map_range(nt, r_rad, 0.165, 0.228, 1.0, 0.20, "SMOOTHSTEP")
    stress_mask = MV.math_n(nt, "MULTIPLY", dome_in, dome_out, True)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.48
    graz_pow = MV.math_n(nt, "POWER", lw.outputs["Facing"], 3.8 if not is_cut_face else 1.8, True)
    graz_gate = MV.map_range(nt, lw.outputs["Facing"], 0.45 if is_cut_face else 0.62, 0.96, 0.22 if is_cut_face else 0.0, 1.0, "SMOOTHSTEP")
    rim_cue = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", graz_pow, graz_gate, True), stress_mask, True), front_only, True)

    gs = nt.nodes.new("ShaderNodeBsdfGlossy")
    gs.inputs["Color"].default_value, gs.inputs["Roughness"].default_value = (1.00, 0.58, 0.08, 1.0), 0.032
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.00, 0.54, 0.06, 1.0)
    nt.links.new(MV.math_n(nt, "ADD", 0.36 if is_cut_face else 0.18, MV.math_n(nt, "MULTIPLY", v_glow.outputs[0], 5.4 if is_cut_face else 4.4)), em.inputs["Strength"])

    add_st = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(gs.outputs["BSDF"], add_st.inputs[0])
    nt.links.new(em.outputs["Emission"], add_st.inputs[1])
    base_a = 0.11 if is_cut_face else 0.06
    alpha = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", front_only, base_a, True), MV.map_range(nt, MV.math_n(nt, "MULTIPLY", rim_cue, v_glow.outputs[0], True), 0.0, 1.0, 0.0, 0.34 if is_cut_face else 0.26, "LINEAR"), True)
    return add_st.outputs["Shader"], alpha


def _build_pvb_puncture_mat(glass_root: Any) -> bpy.types.Material:
    """Warm amber-gold torn polycarbonate/PVB exit perforation collar synced with L2/L4 stretch beats."""
    mat, nt, out = MV.new_mat("Mat_BG_PVB_Puncture", principled=False)
    v_glow = nt.nodes.new("ShaderNodeValue")
    v_glow.name = v_glow.label = "PVBPunctureGlow"
    v_glow.outputs[0].default_value = 0.0
    v_op = nt.nodes.new("ShaderNodeValue")
    v_op.name = v_op.label = "PVBPunctureOpacity"
    v_op.outputs[0].default_value = 0.36

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    front_only = MV.math_n(nt, "SUBTRACT", 1.0, geom.outputs["Backfacing"], True)
    vec = MV.obj_vec(nt, glass_root)
    craze = MV.domain_warped_noise(nt, vec, 28.0, 0.015, 115.0, detail=6.0, rough=0.68, dist=0.65)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.40
    edge = MV.math_n(nt, "POWER", lw.outputs["Fresnel"], 2.1, True)

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.00, 0.86, 0.56, 1.0)
    gl = nt.nodes.new("ShaderNodeBsdfGlass")
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, gl.inputs["IOR"].default_value = (1.00, 0.72, 0.24, 1.0), 0.055, 1.49

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.00, 0.62, 0.10, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", edge, MV.map_range(nt, craze, 0.2, 0.85, 0.45, 1.0), True), v_glow.outputs[0]), em.inputs["Strength"])

    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(gl.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])

    mx = nt.nodes.new("ShaderNodeMixShader")
    fac_col = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV.map_range(nt, edge, 0.08, 0.96, 0.28, 1.0, "SMOOTHSTEP"), v_op.outputs[0], True), front_only, True)
    nt.links.new(fac_col, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(add_sh.outputs["Shader"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    keyframe_val(mat, "PVBPunctureGlow", ((1, 0.0), (430, 0.0), (455, 2.40), (620, 1.60), (850, 2.80), (900, 2.50), (1080, 0.25), (1245, 0.15), (1560, 0.12)))
    keyframe_val(mat, "PVBPunctureOpacity", ((1, 0.0), (445, 0.0), (470, 0.42), (620, 0.40), (900, 0.42), (1080, 0.16), (1245, 0.12), (1560, 0.12)))
    return mat


def _build_tir_proof_optical_mat(
    name: str, root: Any, trans_rgba: tuple[float, float, float, float], edge_rgba: tuple[float, float, float, float],
    back_rgba: tuple[float, float, float, float], gloss_rgba: tuple[float, float, float, float],
    ior: float, rough: float, fres_blend: float, mix_lo: float, mix_hi: float,
    back_gloss_fac: float = 0.08, glass_mix_cap: float = 0.22, is_cut_face: bool = False,
    pulse_mode: str = "", pulse_keys: tuple[tuple[int, float], ...] | None = None, glow_node: str | None = None,
) -> bpy.types.Material:
    """TIR-proof architectural optical glass/polymer shader (ZERO Volume Absorption, ZERO dark slabs)."""
    mat, nt, out = MV.new_mat(name, principled=False)
    geom, lp, lw = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(fres_blend)
    fres = lw.outputs["Fresnel"]

    tr_front = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(MV.mix_n(nt, "RGBA", fres, trans_rgba, edge_rgba), tr_front.inputs["Color"])

    gs, gl = nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeBsdfGlass")
    gs.inputs["Roughness"].default_value = float(rough)
    gl.inputs["Roughness"].default_value, gl.inputs["IOR"].default_value = float(rough), float(ior)

    if is_cut_face:
        bevel = MV.map_range(nt, geom.outputs["Pointiness"], 0.506, 0.562, 0.0, 1.0, "SMOOTHSTEP")
        c_cut = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", bevel, 0.45, True), gloss_rgba, (1.0, 1.0, 1.0, 1.0))
        nt.links.new(c_cut, gs.inputs["Color"])
        nt.links.new(c_cut, gl.inputs["Color"])
        stri = MV.noise_n(nt, MV.obj_vec(nt, root, (24.0, 120.0, 120.0)), 4.5, detail=4.0, rough=0.45).outputs["Fac"]
        MV.add_bump(nt, stri, gs, 0.014, 0.00004)
        MV.add_bump(nt, stri, gl, 0.014, 0.00004)
    else:
        gs.inputs["Color"].default_value = gloss_rgba
        gl.inputs["Color"].default_value = gloss_rgba

    prim_ray = MV.math_n(nt, "LESS_THAN", lp.outputs["Transmission Depth"], 2.5)
    mx_opt = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.math_n(nt, "MULTIPLY", prim_ray, float(glass_mix_cap), True), mx_opt.inputs["Fac"])
    nt.links.new(gs.outputs["BSDF"], mx_opt.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mx_opt.inputs[2])

    mx_front = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, fres, 0.0, 1.0, mix_lo, mix_hi, "LINEAR"), mx_front.inputs["Fac"])
    nt.links.new(tr_front.outputs["BSDF"], mx_front.inputs[1])
    nt.links.new(mx_opt.outputs["Shader"], mx_front.inputs[2])

    tr_back = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr_back.inputs["Color"].default_value = back_rgba
    mx_back = nt.nodes.new("ShaderNodeMixShader")
    mx_back.inputs["Fac"].default_value = float(back_gloss_fac)
    nt.links.new(tr_back.outputs["BSDF"], mx_back.inputs[1])
    nt.links.new(gs.outputs["BSDF"], mx_back.inputs[2])

    mx_side = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geom.outputs["Backfacing"], mx_side.inputs["Fac"])
    nt.links.new(mx_front.outputs["Shader"], mx_side.inputs[1])
    nt.links.new(mx_back.outputs["Shader"], mx_side.inputs[2])
    surf_sock = mx_side.outputs["Shader"]

    if glow_node and pulse_keys and pulse_mode:
        v_glow = nt.nodes.new("ShaderNodeValue")
        v_glow.name = v_glow.label = glow_node
        v_glow.outputs[0].default_value = 0.0
        if pulse_mode == "l7":
            ov_sh, ov_a = _add_l7_elastic_dome_stress(nt, root, v_glow, is_cut_face)
        elif pulse_mode == "pvb":
            ov_sh, ov_a = _add_pvb_stretch_sheen(nt, root, v_glow, is_cut_face)
        else:
            ov_sh, ov_a = _add_glass_cyan_edge_pulse(nt, root, v_glow, is_cut_face)
        mx_ov = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(ov_a, mx_ov.inputs["Fac"])
        nt.links.new(surf_sock, mx_ov.inputs[1])
        nt.links.new(ov_sh, mx_ov.inputs[2])
        surf_sock = mx_ov.outputs["Shader"]
        keyframe_val(mat, glow_node, pulse_keys)

    MV.shadow_bypass(nt, surf_sock, out)
    return mat


def build_layer_materials(glass_root: Any, poly_root: Any) -> dict[str, bpy.types.Material]:
    """Build unmistakable Sapphire-Ice Blue Hard Glass (L1/L3/L5) vs Warm Amber-Gold Polymer/Polycarb (L2/L4/L6/L7)."""
    out_mats: dict[str, bpy.types.Material] = {}

    # 1. Three INDEPENDENT Hard Soda-Lime Glass panes (Crystal Sapphire-Ice Blue, Electric Ice-Cyan active pulse)
    for tag, lname in (("glass_l1", "L1_outer_glass"), ("glass_l3", "L3_mid_glass"), ("glass_l5", "L5_inner_glass")):
        keys = LAYER_PULSE_SCHEDULES[lname]
        out_mats[f"{tag}_body"] = _build_tir_proof_optical_mat(
            f"Mat_BG_{tag.upper()}_Body", glass_root,
            trans_rgba=(0.56, 0.85, 1.00, 1.0), edge_rgba=(0.24, 0.72, 1.00, 1.0),
            back_rgba=(0.76, 0.93, 1.00, 1.0), gloss_rgba=(0.64, 0.90, 1.00, 1.0),
            ior=1.52, rough=0.014, fres_blend=0.26, mix_lo=0.22, mix_hi=0.54, back_gloss_fac=0.08,
            is_cut_face=False, pulse_mode="glass", pulse_keys=keys, glow_node=f"{tag}_BodyPulse",
        )
        out_mats[f"{tag}_cut"] = _build_tir_proof_optical_mat(
            f"Mat_BG_{tag.upper()}_Cut", glass_root,
            trans_rgba=(0.50, 0.82, 1.00, 1.0), edge_rgba=(0.20, 0.68, 1.00, 1.0),
            back_rgba=(0.74, 0.92, 1.00, 1.0), gloss_rgba=(0.62, 0.90, 1.00, 1.0),
            ior=1.52, rough=0.014, fres_blend=0.26, mix_lo=0.26, mix_hi=0.58, back_gloss_fac=0.08,
            is_cut_face=True, pulse_mode="glass", pulse_keys=keys, glow_node=f"{tag}_CutPulse",
        )
    out_mats["glass_core_body"], out_mats["glass_core_cut"] = out_mats["glass_l3_body"], out_mats["glass_l3_cut"]
    out_mats["glass_soda"] = out_mats["glass_l3_body"]

    # 2. Three INDEPENDENT Tough Polymer / PVB Interlayers (Warm Amber-Gold elastomer, Molten Gold active pulse)
    for tag, lname in (("pvb_l2", "L2_pvb_1"), ("pvb_l4", "L4_pvb_2"), ("pvb_l6", "L6_pvb_3")):
        keys = LAYER_PULSE_SCHEDULES[lname]
        out_mats[f"{tag}_body"] = _build_tir_proof_optical_mat(
            f"Mat_BG_{tag.upper()}_Body", glass_root,
            trans_rgba=(1.00, 0.72, 0.22, 1.0), edge_rgba=(1.00, 0.56, 0.10, 1.0),
            back_rgba=(1.00, 0.84, 0.44, 1.0), gloss_rgba=(1.00, 0.74, 0.26, 1.0),
            ior=1.48, rough=0.036, fres_blend=0.30, mix_lo=0.24, mix_hi=0.54, back_gloss_fac=0.05, glass_mix_cap=0.10,
            is_cut_face=False, pulse_mode="pvb", pulse_keys=keys, glow_node=f"{tag}_BodyGlow",
        )
        out_mats[f"{tag}_cut"] = _build_tir_proof_optical_mat(
            f"Mat_BG_{tag.upper()}_Cut", glass_root,
            trans_rgba=(1.00, 0.68, 0.18, 1.0), edge_rgba=(1.00, 0.52, 0.08, 1.0),
            back_rgba=(1.00, 0.82, 0.40, 1.0), gloss_rgba=(1.00, 0.74, 0.24, 1.0),
            ior=1.48, rough=0.036, fres_blend=0.30, mix_lo=0.28, mix_hi=0.58, back_gloss_fac=0.05, glass_mix_cap=0.10,
            is_cut_face=True, pulse_mode="pvb", pulse_keys=keys, glow_node=f"{tag}_CutGlow",
        )
    out_mats["pvb_plastic"], out_mats["pvb_cut_edge"] = out_mats["pvb_l4_body"], out_mats["pvb_l4_cut"]

    # 3. Rear Flexible Polycarbonate Trampoline Sheet (Warm Gold-Amber flexible elastomer w/ clear bowed catch belly)
    pc_keys = LAYER_PULSE_SCHEDULES["L7_polycarb"]
    out_mats["polycarb_back"] = _build_tir_proof_optical_mat(
        "Mat_BG_Polycarb_Back", poly_root,
        trans_rgba=(1.00, 0.78, 0.34, 1.0), edge_rgba=(1.00, 0.54, 0.08, 1.0),
        back_rgba=(1.00, 0.88, 0.54, 1.0), gloss_rgba=(1.00, 0.72, 0.22, 1.0),
        ior=1.58, rough=0.022, fres_blend=0.28, mix_lo=0.16, mix_hi=0.46, back_gloss_fac=0.04, glass_mix_cap=0.12,
        is_cut_face=False, pulse_mode="l7", pulse_keys=pc_keys, glow_node="PolyBodyGlow",
    )
    out_mats["polycarb_cut_edge"] = _build_tir_proof_optical_mat(
        "Mat_BG_Polycarb_CutEdge", poly_root,
        trans_rgba=(1.00, 0.72, 0.24, 1.0), edge_rgba=(1.00, 0.50, 0.06, 1.0),
        back_rgba=(1.00, 0.86, 0.48, 1.0), gloss_rgba=(1.00, 0.70, 0.20, 1.0),
        ior=1.58, rough=0.022, fres_blend=0.28, mix_lo=0.22, mix_hi=0.52, back_gloss_fac=0.04, glass_mix_cap=0.12,
        is_cut_face=True, pulse_mode="l7", pulse_keys=pc_keys, glow_node="PolyCutGlow",
    )
    out_mats["pvb_puncture"] = _build_pvb_puncture_mat(glass_root)
    return out_mats
