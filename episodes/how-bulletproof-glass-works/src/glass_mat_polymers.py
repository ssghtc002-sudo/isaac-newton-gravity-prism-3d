"""glass_mat_polymers.py — Clear Glossy-Translucent Optical Glass, Per-Ply Gated PVB & Fresnel-Rimmed Photoelastic L7 Polycarb (<= 330 lines)."""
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


def keyframe_val(mat: bpy.types.Material, node_name: str, keys: tuple[tuple[int, float], ...]) -> None:
    nt = getattr(mat, "node_tree", None)
    nd = nt.nodes.get(node_name) if nt else None
    if nd is None:
        return
    for fi, val in keys:
        nd.outputs[0].default_value = float(val)
        nd.outputs[0].keyframe_insert("default_value", frame=fi)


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


def _add_glass_cyan_edge_pulse(nt: Any, glass_root: Any, v_glow: Any) -> tuple[Any, Any]:
    """Subtle `@zackdfilms` ice-cyan crystalline edge/impact pulse along brittle soda-lime cutaway face (`0072–0444`)."""
    r_rad = _radial_yz(nt, glass_root)
    r_mask = MV.map_range(nt, r_rad, 0.010, 0.145, 1.0, 0.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    edge = MV.math_n(nt, "ADD", 0.25, MV.math_n(nt, "MULTIPLY", lw.outputs["Fresnel"], 0.75, True), True)
    env = MV.math_n(nt, "MULTIPLY", r_mask, edge, True)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.24, 0.90, 1.00, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", env, v_glow.outputs[0], True), 0.75, True), em.inputs["Strength"])
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", env, v_glow.outputs[0], True), 0.18, True)
    return em.outputs["Emission"], alpha


def _add_l7_elastic_dome_stress(nt: Any, poly_root: Any, v_glow: Any) -> tuple[Any, Any]:
    """Crystal-clear L7 bowed belly + razor-thin grazing Facing^6.5 [0.80..0.98] deep amber-gold rim (alpha <= 0.15, ZERO cream wall!)."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    front_only = MV.math_n(nt, "SUBTRACT", 1.0, geom.outputs["Backfacing"], True)
    r_rad = _radial_yz(nt, poly_root)
    # Mask strictly along stretched dome shoulder (keeps dead-center & belly 100% clear transparent polycarbonate!)
    dome_in = MV.map_range(nt, r_rad, 0.036, 0.088, 0.0, 1.0, "SMOOTHSTEP")
    dome_out = MV.map_range(nt, r_rad, 0.155, 0.218, 1.0, 0.0, "SMOOTHSTEP")
    stress_mask = MV.math_n(nt, "MULTIPLY", dome_in, dome_out, True)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.50
    graz_pow = MV.math_n(nt, "POWER", lw.outputs["Facing"], 6.5, True)
    graz_gate = MV.map_range(nt, lw.outputs["Facing"], 0.80, 0.98, 0.0, 1.0, "SMOOTHSTEP")
    graz_rim = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", graz_pow, graz_gate, True), stress_mask, True)

    rim_cue = MV.math_n(nt, "MULTIPLY", graz_rim, front_only, True)
    gs = nt.nodes.new("ShaderNodeBsdfGlossy")
    gs.inputs["Color"].default_value, gs.inputs["Roughness"].default_value = (1.00, 0.46, 0.03, 1.0), 0.035
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.00, 0.46, 0.03, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", v_glow.outputs[0], 1.45, False), em.inputs["Strength"])

    add_st = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(gs.outputs["BSDF"], add_st.inputs[0])
    nt.links.new(em.outputs["Emission"], add_st.inputs[1])
    # Strictly capped <= 0.15 so bowed polycarbonate belly stays crystal clear from 3/4 orbit (1245/1450)!
    alpha = MV.map_range(nt, MV.math_n(nt, "MULTIPLY", rim_cue, v_glow.outputs[0], True), 0.0, 1.0, 0.0, 0.15, "LINEAR")
    return add_st.outputs["Shader"], alpha


def _add_pvb_stretch_sheen(nt: Any, glass_root: Any, v_glow: Any) -> tuple[Any, Any]:
    """Per-ply gated grazing Fresnel amber rim + subtle photoelastic sheen (center stays crystal-clear; ZERO premature yellow pillars!)."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    front_only = MV.math_n(nt, "SUBTRACT", 1.0, geom.outputs["Backfacing"], True)
    r_rad = _radial_yz(nt, glass_root)
    r_mask = MV.map_range(nt, r_rad, 0.008, 0.155, 1.0, 0.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.44
    graz = MV.math_n(nt, "POWER", lw.outputs["Fresnel"], 2.6, True)
    # Soft localized stress contour around stretched dimple + strong grazing Fresnel rim
    ring = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, r_rad, 0.015, 0.045, 0.0, 1.0), MV.map_range(nt, r_rad, 0.075, 0.145, 1.0, 0.0), True)
    cue = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", graz, r_mask, True), MV.math_n(nt, "MULTIPLY", ring, 0.22, True), True), front_only, True), v_glow.outputs[0], True)

    gs = nt.nodes.new("ShaderNodeBsdfGlossy")
    gs.inputs["Color"].default_value, gs.inputs["Roughness"].default_value = (1.00, 0.62, 0.14, 1.0), 0.055
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.00, 0.58, 0.10, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", cue, 0.85, True), em.inputs["Strength"])

    add_s = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(gs.outputs["BSDF"], add_s.inputs[0])
    nt.links.new(em.outputs["Emission"], add_s.inputs[1])
    alpha = MV.math_n(nt, "MULTIPLY", cue, 0.28, True)
    return add_s.outputs["Shader"], alpha


def _build_pvb_puncture_mat(glass_root: Any) -> bpy.types.Material:
    """Thin clear-emerald glass perforation collar w/ time-gated opacity (<=0.09 & zero beige/amber glow at f>=1080!)."""
    mat, nt, out = MV.new_mat("Mat_BG_PVB_Puncture", principled=False)
    v_glow = nt.nodes.new("ShaderNodeValue")
    v_glow.name = v_glow.label = "PVBPunctureGlow"
    v_glow.outputs[0].default_value = 0.0
    v_op = nt.nodes.new("ShaderNodeValue")
    v_op.name = v_op.label = "PVBPunctureOpacity"
    v_op.outputs[0].default_value = 0.32

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    front_only = MV.math_n(nt, "SUBTRACT", 1.0, geom.outputs["Backfacing"], True)
    vec = MV.obj_vec(nt, glass_root)
    craze = MV.domain_warped_noise(nt, vec, 28.0, 0.015, 115.0, detail=6.0, rough=0.68, dist=0.65)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38
    edge = MV.math_n(nt, "POWER", lw.outputs["Fresnel"], 2.4, True)

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.94, 0.99, 0.97, 1.0)
    gl = nt.nodes.new("ShaderNodeBsdfGlass")
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, gl.inputs["IOR"].default_value = (0.76, 0.96, 0.90, 1.0), 0.045, 1.49

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.00, 0.50, 0.05, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", edge, MV.map_range(nt, craze, 0.2, 0.85, 0.45, 1.0), True), v_glow.outputs[0]), em.inputs["Strength"])

    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(gl.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])

    mx = nt.nodes.new("ShaderNodeMixShader")
    fac_col = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV.map_range(nt, edge, 0.08, 0.96, 0.25, 1.0, "SMOOTHSTEP"), v_op.outputs[0], True), front_only, True)
    nt.links.new(fac_col, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(add_sh.outputs["Shader"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    keyframe_val(mat, "PVBPunctureGlow", ((1, 0.0), (440, 0.0), (500, 0.50), (620, 0.55), (900, 0.62), (1080, 0.0), (1245, 0.0), (1560, 0.0)))
    keyframe_val(mat, "PVBPunctureOpacity", ((1, 0.0), (445, 0.0), (500, 0.34), (620, 0.36), (900, 0.34), (1080, 0.09), (1245, 0.08), (1560, 0.08)))
    return mat


def _build_tir_proof_optical_mat(
    name: str, root: Any, trans_rgba: tuple[float, float, float, float], edge_rgba: tuple[float, float, float, float],
    back_rgba: tuple[float, float, float, float], gloss_rgba: tuple[float, float, float, float],
    ior: float, rough: float, fres_blend: float, mix_lo: float, mix_hi: float,
    back_gloss_fac: float = 0.08, glass_mix_cap: float = 0.22, is_cut_face: bool = False,
    l7_stress_keys: tuple[tuple[int, float], ...] | None = None,
    pvb_stretch_keys: tuple[tuple[int, float], ...] | None = None,
    glass_cyan_keys: tuple[tuple[int, float], ...] | None = None,
    glow_node: str | None = None,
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

    if glow_node and (l7_stress_keys or pvb_stretch_keys or glass_cyan_keys):
        v_glow = nt.nodes.new("ShaderNodeValue")
        v_glow.name = v_glow.label = glow_node
        v_glow.outputs[0].default_value = 0.0
        if l7_stress_keys:
            ov_sh, ov_a = _add_l7_elastic_dome_stress(nt, root, v_glow)
            keys = l7_stress_keys
        elif pvb_stretch_keys:
            ov_sh, ov_a = _add_pvb_stretch_sheen(nt, root, v_glow)
            keys = pvb_stretch_keys
        else:
            ov_sh, ov_a = _add_glass_cyan_edge_pulse(nt, root, v_glow)
            keys = glass_cyan_keys or ()
        mx_ov = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(ov_a, mx_ov.inputs["Fac"])
        nt.links.new(surf_sock, mx_ov.inputs[1])
        nt.links.new(ov_sh, mx_ov.inputs[2])
        surf_sock = mx_ov.outputs["Shader"]
        keyframe_val(mat, glow_node, keys)

    MV.shadow_bypass(nt, surf_sock, out)
    return mat


def build_layer_materials(glass_root: Any, poly_root: Any) -> dict[str, bpy.types.Material]:
    """Build emerald glass base (LOCKED), strictly per-ply gated clear PVB plies & crystal-clear Fresnel-rimmed L7 polycarb."""
    l1_cyan = ((1, 0.0), (65, 0.0), (72, 0.72), (218, 0.65), (444, 0.35), (560, 0.0), (1560, 0.0))
    l3_cyan = ((1, 0.0), (455, 0.0), (540, 0.62), (620, 0.68), (740, 0.20), (840, 0.0), (1560, 0.0))

    # Locked 10/10 emerald soda-lime glass transparency preserved verbatim
    glass_l1_body = _build_tir_proof_optical_mat(
        "Mat_BG_Glass_L1_Body", glass_root,
        trans_rgba=(0.76, 0.96, 0.90, 1.0), edge_rgba=(0.48, 0.90, 0.78, 1.0),
        back_rgba=(0.86, 0.98, 0.94, 1.0), gloss_rgba=(0.78, 0.98, 0.91, 1.0),
        ior=1.52, rough=0.015, fres_blend=0.22, mix_lo=0.22, mix_hi=0.50, back_gloss_fac=0.08, is_cut_face=False,
    )
    glass_l1_cut = _build_tir_proof_optical_mat(
        "Mat_BG_Glass_L1_Cut", glass_root,
        trans_rgba=(0.70, 0.95, 0.87, 1.0), edge_rgba=(0.44, 0.88, 0.74, 1.0),
        back_rgba=(0.84, 0.98, 0.93, 1.0), gloss_rgba=(0.78, 0.98, 0.91, 1.0),
        ior=1.52, rough=0.015, fres_blend=0.22, mix_lo=0.24, mix_hi=0.52, back_gloss_fac=0.08, is_cut_face=True,
        glass_cyan_keys=l1_cyan, glow_node="GlassL1CyanPulse",
    )
    glass_core_body = _build_tir_proof_optical_mat(
        "Mat_BG_Glass_Core_Body", glass_root,
        trans_rgba=(0.76, 0.96, 0.90, 1.0), edge_rgba=(0.48, 0.90, 0.78, 1.0),
        back_rgba=(0.86, 0.98, 0.94, 1.0), gloss_rgba=(0.78, 0.98, 0.91, 1.0),
        ior=1.52, rough=0.015, fres_blend=0.22, mix_lo=0.22, mix_hi=0.50, back_gloss_fac=0.08, is_cut_face=False,
    )
    glass_core_cut = _build_tir_proof_optical_mat(
        "Mat_BG_Glass_Core_Cut", glass_root,
        trans_rgba=(0.70, 0.95, 0.87, 1.0), edge_rgba=(0.44, 0.88, 0.74, 1.0),
        back_rgba=(0.84, 0.98, 0.93, 1.0), gloss_rgba=(0.78, 0.98, 0.91, 1.0),
        ior=1.52, rough=0.015, fres_blend=0.22, mix_lo=0.24, mix_hi=0.52, back_gloss_fac=0.08, is_cut_face=True,
        glass_cyan_keys=l3_cyan, glow_node="GlassCoreCyanPulse",
    )

    out_mats: dict[str, bpy.types.Material] = {
        "glass_l1_cut": glass_l1_cut, "glass_l1_body": glass_l1_body,
        "glass_core_cut": glass_core_cut, "glass_core_body": glass_core_body,
        "glass_soda": glass_core_body,
    }
    # Per-ply gated PVB materials: f<=900 locked verbatim; fade L2/L4 to 0.0 & L6 to whisper-subtle by f>=1080 (zero beige craters in 1245/1450!)
    pvb_schedules = (
        ("pvb_l2", ((1, 0.0), (320, 0.0), (444, 0.82), (620, 0.56), (900, 0.35), (1080, 0.0), (1245, 0.0), (1560, 0.0))),
        ("pvb_l4", ((1, 0.0), (540, 0.0), (620, 0.58), (820, 0.95), (900, 1.05), (1080, 0.0), (1245, 0.0), (1560, 0.0))),
        ("pvb_l6", ((1, 0.0), (775, 0.0), (900, 0.85), (1050, 0.14), (1120, 0.05), (1245, 0.04), (1450, 0.03), (1560, 0.02))),
    )
    for tag, keys in pvb_schedules:
        out_mats[f"{tag}_body"] = _build_tir_proof_optical_mat(
            f"Mat_BG_{tag.upper()}_Body", glass_root,
            trans_rgba=(0.88, 0.95, 0.93, 1.0), edge_rgba=(0.68, 0.88, 0.82, 1.0),
            back_rgba=(0.92, 0.97, 0.95, 1.0), gloss_rgba=(0.86, 0.94, 0.90, 1.0),
            ior=1.48, rough=0.028, fres_blend=0.25, mix_lo=0.10, mix_hi=0.34, back_gloss_fac=0.03, glass_mix_cap=0.08,
            is_cut_face=False, pvb_stretch_keys=keys, glow_node=f"{tag}_BodyGlow",
        )
        out_mats[f"{tag}_cut"] = _build_tir_proof_optical_mat(
            f"Mat_BG_{tag.upper()}_Cut", glass_root,
            trans_rgba=(0.86, 0.94, 0.90, 1.0), edge_rgba=(0.64, 0.86, 0.78, 1.0),
            back_rgba=(0.90, 0.96, 0.93, 1.0), gloss_rgba=(0.88, 0.94, 0.88, 1.0),
            ior=1.48, rough=0.028, fres_blend=0.25, mix_lo=0.14, mix_hi=0.38, back_gloss_fac=0.03, glass_mix_cap=0.08,
            is_cut_face=True, pvb_stretch_keys=keys, glow_node=f"{tag}_CutGlow",
        )
    out_mats["pvb_plastic"], out_mats["pvb_cut_edge"] = out_mats["pvb_l4_body"], out_mats["pvb_l4_cut"]

    # Optically clear L7 polycarbonate dome: locked f=900 rim, ~70% reduced razor-thin grazing amber rim at f>=1050 (1245/1450)
    pc_stress_keys = ((1, 0.0), (820, 0.0), (900, 0.58), (1050, 0.32), (1245, 0.28), (1450, 0.22), (1560, 0.18))
    pc_cut_keys = ((1, 0.0), (820, 0.0), (900, 0.44), (1050, 0.24), (1245, 0.20), (1450, 0.16), (1560, 0.14))
    out_mats["polycarb_back"] = _build_tir_proof_optical_mat(
        "Mat_BG_Polycarb_Back", poly_root,
        trans_rgba=(0.86, 0.95, 1.00, 1.0), edge_rgba=(0.56, 0.82, 1.00, 1.0),
        back_rgba=(0.92, 0.97, 1.00, 1.0), gloss_rgba=(0.88, 0.96, 1.00, 1.0),
        ior=1.58, rough=0.018, fres_blend=0.26, mix_lo=0.08, mix_hi=0.36, back_gloss_fac=0.03, glass_mix_cap=0.10,
        is_cut_face=False, l7_stress_keys=pc_stress_keys, glow_node="PolyBodyGlow",
    )
    out_mats["polycarb_cut_edge"] = _build_tir_proof_optical_mat(
        "Mat_BG_Polycarb_CutEdge", poly_root,
        trans_rgba=(0.82, 0.93, 1.00, 1.0), edge_rgba=(0.52, 0.78, 1.00, 1.0),
        back_rgba=(0.90, 0.96, 1.00, 1.0), gloss_rgba=(0.86, 0.95, 1.00, 1.0),
        ior=1.58, rough=0.018, fres_blend=0.26, mix_lo=0.12, mix_hi=0.38, back_gloss_fac=0.03, glass_mix_cap=0.10,
        is_cut_face=True, l7_stress_keys=pc_cut_keys, glow_node="PolyCutGlow",
    )
    out_mats["pvb_puncture"] = _build_pvb_puncture_mat(glass_root)
    return out_mats
