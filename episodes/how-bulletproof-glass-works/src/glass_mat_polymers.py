"""glass_mat_polymers.py — TIR-Proof Architectural Optical Glass, Golden PVB & Sapphire Polycarb (<= 230 lines).

All 7 plies use TIR-proof `Transparent BSDF` + Fresnel-weighted `Glossy/Glass BSDF` + backface exit
transparency + `LightPath.Is Shadow Ray -> Transparent BSDF` (ZERO heavy `Volume Absorption`).
"""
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


def _add_l7_photoelastic_rings(nt: Any, poly_root: Any, v_glow: Any) -> Any:
    """Vivid translucent electric-cyan/cobalt/violet concentric birefringence bands across L7 dome (`f=1100..1450`)."""
    vec = MV.obj_vec(nt, poly_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    r_rad = MV.math_n(
        nt, "SQRT",
        MV.math_n(
            nt, "ADD",
            MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]),
            MV.math_n(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"]),
        ),
    )
    r_env = MV.math_n(
        nt, "MULTIPLY",
        MV.map_range(nt, r_rad, 0.010, 0.036, 0.0, 1.0, "SMOOTHSTEP"),
        MV.map_range(nt, r_rad, 0.140, 0.215, 1.0, 0.0, "SMOOTHSTEP"),
        True,
    )
    w_main = nt.nodes.new("ShaderNodeTexWave")
    w_main.wave_type, w_main.rings_direction = "RINGS", "X"
    w_main.inputs["Scale"].default_value = 7.4
    w_main.inputs["Distortion"].default_value = 0.55
    w_main.inputs["Detail"].default_value = 2.0
    nt.links.new(vec, w_main.inputs["Vector"])

    w_spec = nt.nodes.new("ShaderNodeTexWave")
    w_spec.wave_type, w_spec.rings_direction = "RINGS", "X"
    w_spec.inputs["Scale"].default_value = 3.7
    w_spec.inputs["Phase Offset"].default_value = 1.4
    w_spec.inputs["Distortion"].default_value = 0.35
    nt.links.new(vec, w_spec.inputs["Vector"])

    rings = MV.math_n(nt, "POWER", MV.map_range(nt, w_main.outputs["Fac"], 0.30, 0.94, 0.0, 1.0, "SMOOTHSTEP"), 2.3, True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.32
    fres = MV.math_n(nt, "ADD", 0.42, MV.math_n(nt, "MULTIPLY", lw.outputs["Facing"], 0.58, True), True)
    mask = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", rings, r_env, True), fres, True)

    c_cc = MV.mix_n(nt, "RGBA", MV.map_range(nt, w_spec.outputs["Fac"], 0.18, 0.62, 0.0, 1.0), (0.06, 0.90, 1.00, 1.0), (0.14, 0.36, 1.00, 1.0))
    c_bi = MV.mix_n(nt, "RGBA", MV.map_range(nt, w_spec.outputs["Fac"], 0.58, 0.92, 0.0, 1.0), c_cc, (0.62, 0.18, 1.00, 1.0))

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(c_bi, em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", mask, v_glow.outputs[0]), em.inputs["Strength"])
    return em


def _build_tir_proof_optical_mat(
    name: str,
    root: Any,
    trans_rgba: tuple[float, float, float, float],
    edge_rgba: tuple[float, float, float, float],
    back_rgba: tuple[float, float, float, float],
    gloss_rgba: tuple[float, float, float, float],
    ior: float,
    rough: float,
    fres_blend: float,
    mix_lo: float,
    mix_hi: float,
    back_gloss_fac: float = 0.08,
    is_cut_face: bool = False,
    l7_stress_keys: tuple[tuple[int, float], ...] | None = None,
    glow_node: str | None = None,
) -> bpy.types.Material:
    """TIR-proof architectural optical glass/polymer shader (ZERO Volume Absorption, ZERO dark slabs)."""
    mat, nt, out = MV.new_mat(name, principled=False)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    lp = nt.nodes.new("ShaderNodeLightPath")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(fres_blend)
    fres = lw.outputs["Fresnel"]

    # Front-face Fresnel-tinted Transparent BSDF (luminous clear center -> crisp optical edge tint)
    tr_front = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(MV.mix_n(nt, "RGBA", fres, trans_rgba, edge_rgba), tr_front.inputs["Color"])

    # Reflective/optical branch: Glossy BSDF + subtle primary-bounce Glass BSDF (ZERO deep TIR bounce)
    gs = nt.nodes.new("ShaderNodeBsdfGlossy")
    gs.inputs["Roughness"].default_value = float(rough)
    gl = nt.nodes.new("ShaderNodeBsdfGlass")
    gl.inputs["Roughness"].default_value = float(rough)
    gl.inputs["IOR"].default_value = float(ior)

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

    # Primary front-surface rays get 22% subtle physical Glass refraction; deeper rays stay 100% TIR-free Glossy
    prim_ray = MV.math_n(nt, "LESS_THAN", lp.outputs["Transmission Depth"], 2.5)
    mx_opt = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.math_n(nt, "MULTIPLY", prim_ray, 0.22, True), mx_opt.inputs["Fac"])
    nt.links.new(gs.outputs["BSDF"], mx_opt.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mx_opt.inputs[2])

    mx_front = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, fres, 0.0, 1.0, mix_lo, mix_hi, "LINEAR"), mx_front.inputs["Fac"])
    nt.links.new(tr_front.outputs["BSDF"], mx_front.inputs[1])
    nt.links.new(mx_opt.outputs["Shader"], mx_front.inputs[2])

    # Back-face exit path: pure bright Transparent + whisper of Glossy (100% eliminates Total Internal Reflection!)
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

    if l7_stress_keys and glow_node:
        v_glow = nt.nodes.new("ShaderNodeValue")
        v_glow.name = v_glow.label = glow_node
        v_glow.outputs[0].default_value = 0.0
        em = _add_l7_photoelastic_rings(nt, root, v_glow)
        add_sh = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(surf_sock, add_sh.inputs[0])
        nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
        surf_sock = add_sh.outputs["Shader"]
        keyframe_val(mat, glow_node, l7_stress_keys)

    MV.shadow_bypass(nt, surf_sock, out)
    return mat


def build_layer_materials(glass_root: Any, poly_root: Any) -> dict[str, bpy.types.Material]:
    """Build TIR-proof crystal-clear emerald glass (L1/L3/L5), golden-amber PVB (L2/L4/L6) & sapphire L7."""
    # 1. L1, L3, L5 Luminous Optical Emerald-Aqua Glass (~66% Transparent / ~34% Fresnel Glossy/Glass, IOR=1.52)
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
    )

    # 2. L2, L4, L6 Translucent Golden-Amber Optical PVB (~75% Transparent / ~25% Fresnel Glossy/Glass, IOR=1.48)
    pvb_body = _build_tir_proof_optical_mat(
        "Mat_BG_PVB_Plastic", glass_root,
        trans_rgba=(1.00, 0.87, 0.62, 1.0), edge_rgba=(1.00, 0.76, 0.36, 1.0),
        back_rgba=(1.00, 0.91, 0.72, 1.0), gloss_rgba=(1.00, 0.80, 0.44, 1.0),
        ior=1.48, rough=0.035, fres_blend=0.25, mix_lo=0.16, mix_hi=0.40, back_gloss_fac=0.06, is_cut_face=False,
    )
    pvb_cut_edge = _build_tir_proof_optical_mat(
        "Mat_BG_PVB_CutEdge", glass_root,
        trans_rgba=(1.00, 0.85, 0.56, 1.0), edge_rgba=(1.00, 0.74, 0.32, 1.0),
        back_rgba=(1.00, 0.90, 0.68, 1.0), gloss_rgba=(1.00, 0.80, 0.44, 1.0),
        ior=1.48, rough=0.035, fres_blend=0.25, mix_lo=0.18, mix_hi=0.44, back_gloss_fac=0.06, is_cut_face=True,
    )

    # 3. L7 Crystal-Clear Sapphire Polycarbonate (~72% Transparent / ~28% Fresnel Glossy/Glass, IOR=1.58) + Birefringence
    pc_stress_keys = ((1, 0.0), (1040, 0.0), (1100, 0.95), (1169, 1.28), (1228, 1.58), (1278, 1.48), (1380, 1.22), (1450, 1.05), (1560, 0.92))
    pc_cut_keys = ((1, 0.0), (1040, 0.0), (1100, 0.68), (1169, 0.92), (1228, 1.18), (1278, 1.08), (1380, 0.88), (1450, 0.76), (1560, 0.64))
    polycarb_body = _build_tir_proof_optical_mat(
        "Mat_BG_Polycarb_Back", poly_root,
        trans_rgba=(0.82, 0.93, 1.00, 1.0), edge_rgba=(0.50, 0.76, 1.00, 1.0),
        back_rgba=(0.88, 0.95, 1.00, 1.0), gloss_rgba=(0.82, 0.93, 1.00, 1.0),
        ior=1.58, rough=0.020, fres_blend=0.24, mix_lo=0.18, mix_hi=0.44, back_gloss_fac=0.07, is_cut_face=False,
        l7_stress_keys=pc_stress_keys, glow_node="PolyBodyGlow",
    )
    polycarb_cut_edge = _build_tir_proof_optical_mat(
        "Mat_BG_Polycarb_CutEdge", poly_root,
        trans_rgba=(0.78, 0.91, 1.00, 1.0), edge_rgba=(0.46, 0.72, 1.00, 1.0),
        back_rgba=(0.86, 0.94, 1.00, 1.0), gloss_rgba=(0.82, 0.93, 1.00, 1.0),
        ior=1.58, rough=0.020, fres_blend=0.24, mix_lo=0.20, mix_hi=0.46, back_gloss_fac=0.07, is_cut_face=True,
        l7_stress_keys=pc_cut_keys, glow_node="PolyCutGlow",
    )

    return {
        "glass_l1_cut": glass_l1_cut, "glass_l1_body": glass_l1_body,
        "glass_core_cut": glass_core_cut, "glass_core_body": glass_core_body,
        "glass_soda": glass_core_body,
        "pvb_cut_edge": pvb_cut_edge, "pvb_plastic": pvb_body,
        "polycarb_cut_edge": polycarb_cut_edge, "polycarb_back": polycarb_body,
    }
