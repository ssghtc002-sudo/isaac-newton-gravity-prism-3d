"""catapult_mat_beats.py — Beat-Gated Zero-Regression Materials for f=1192 Cut-Face & f=1868 Gunmetal Spear (Ep #16, <= 115 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import catapult_contract as C
import catapult_mat_vfx as MV
import studio_animation as SA


def _keyframe_gate(mat: bpy.types.Material, node_name: str, keys: tuple[tuple[int, float], ...]) -> Any:
    """Create a LINEAR-interpolated `ShaderNodeValue` gate (exact 0.0 / 1.0 with zero Bezier overshoot)."""
    nt = mat.node_tree
    gv = nt.nodes.new("ShaderNodeValue")
    gv.name = node_name
    out_s = gv.outputs[0]
    for fi, val in keys:
        out_s.default_value = float(val)
        out_s.keyframe_insert("default_value", frame=int(fi))
    SA.set_fcurve_interp(nt, "LINEAR")
    return out_s


def _splice_mix_float(nt: Any, inp: Any, gate_s: Any, target_val: float) -> None:
    """Blend an existing BSDF float input from its locked original source to `target_val` using `gate_s`."""
    orig_s = inp.links[0].from_socket if inp.is_linked else None
    orig_v = float(inp.default_value)
    for lk in list(inp.links):
        nt.links.remove(lk)
    nt.links.new(MV.mix_n(nt, "FLOAT", gate_s, orig_v, float(target_val), a_sock=orig_s), inp)


def build_deck_cutface_steel(cutaway_mat: bpy.types.Material) -> bpy.types.Material:
    """Clone `cutaway_section_steel` (bit-exact at f=0960) -> weathered dark machined steel at f>=1175 (`1192`)."""
    mat = cutaway_mat.copy()
    mat.name = "Mat_Cat_DeckCutfaceSteel"
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    gate_s = _keyframe_gate(mat, "CutFace_Dark_Gate", ((1, 0.0), (1120, 0.0), (1175, 1.0), (C.TOTAL_FRAMES, 1.0)))

    bc_inp = bsdf.inputs["Base Color"]
    orig_bc = bc_inp.links[0].from_socket if bc_inp.is_linked else None
    for lk in list(bc_inp.links):
        nt.links.remove(lk)
    dark_bc = MV.mix_n(nt, "RGBA", 1.0, (0.16, 0.18, 0.20, 1.0), (0.28, 0.30, 0.33, 1.0), a_sock=orig_bc)
    dark_bc.node.blend_type = "MULTIPLY"
    # Blend toward weathered machined dark steel (effective linear ~0.07-0.12 -> crisp dark steel under direct Mode C sun)
    steel_bc = MV.mix_n(nt, "RGBA", 0.35, (0.15, 0.17, 0.20, 1.0), (0.16, 0.18, 0.20, 1.0), a_sock=dark_bc)
    nt.links.new(MV.mix_n(nt, "RGBA", gate_s, (0.22, 0.25, 0.29, 1.0), (0.16, 0.18, 0.20, 1.0), a_sock=orig_bc, b_sock=steel_bc), bc_inp)

    _splice_mix_float(nt, bsdf.inputs["Metallic"], gate_s, 0.85)
    _splice_mix_float(nt, bsdf.inputs["Roughness"], gate_s, 0.38)
    c_in = bsdf.inputs.get("Coat Weight") or bsdf.inputs.get("Clearcoat")
    if c_in is not None:
        _splice_mix_float(nt, c_in, gate_s, 0.0)
    return mat


def build_wb_spear_gunmetal(chrome_mat: bpy.types.Material) -> bpy.types.Material:
    """Clone `piston_chrome` (bit-exact at f<=1810 / 0960) -> dark gunmetal + warm amber-gold Fresnel kinetic rim at f>=1811 (`1868`)."""
    mat = chrome_mat.copy()
    mat.name = "Mat_Cat_WbSpearGunmetal"
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    gate_s = _keyframe_gate(mat, "Spear_Brake_Gate", ((1, 0.0), (1810, 0.0), (1811, 1.0), (C.TOTAL_FRAMES, 1.0)))

    bc_inp = bsdf.inputs["Base Color"]
    orig_bc = bc_inp.links[0].from_socket if bc_inp.is_linked else None
    for lk in list(bc_inp.links):
        nt.links.remove(lk)
    gun_bc = MV.mix_n(nt, "RGBA", 1.0, (0.09, 0.10, 0.12, 1.0), (0.11, 0.12, 0.14, 1.0), a_sock=orig_bc)
    gun_bc.node.blend_type = "MULTIPLY"
    nt.links.new(MV.mix_n(nt, "RGBA", gate_s, (0.80, 0.84, 0.88, 1.0), (0.09, 0.10, 0.12, 1.0), a_sock=orig_bc, b_sock=gun_bc), bc_inp)

    _splice_mix_float(nt, bsdf.inputs["Metallic"], gate_s, 0.95)
    _splice_mix_float(nt, bsdf.inputs["Roughness"], gate_s, 0.24)
    c_in = bsdf.inputs.get("Coat Weight") or bsdf.inputs.get("Clearcoat")
    if c_in is not None:
        _splice_mix_float(nt, c_in, gate_s, 0.06)

    # Diegetic warm amber-gold kinetic Fresnel rim & spear-tip highlight along tapered cone (X = 0.80..1.56 in local spear space)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(MV.obj_vec(nt, None), sep.inputs["Vector"])
    cone_mask = MV.map_range(nt, sep.outputs["X"], 0.78, 0.94, 0.0, 1.0, "SMOOTHSTEP")
    tip_glow = MV.map_range(nt, sep.outputs["X"], 1.14, 1.56, 0.0, 0.92, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.40
    rim = MV.map_range(nt, lw.outputs["Facing"], 0.34, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    kinetic = MV.math_n(nt, "MULTIPLY", cone_mask, MV.math_n(nt, "MAXIMUM", rim, tip_glow, clamp=True), clamp=True)
    em_col = MV.mix_n(nt, "RGBA", tip_glow, (1.0, 0.46, 0.015, 1.0), (1.0, 0.76, 0.14, 1.0))
    em_str = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", kinetic, gate_s, clamp=True), v1=5.6)

    ec_inp = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
    if ec_inp is not None:
        nt.links.new(em_col, ec_inp)
    es_inp = bsdf.inputs.get("Emission Strength")
    if es_inp is not None:
        nt.links.new(em_str, es_inp)
    return mat
