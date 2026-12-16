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


def _pulse_colored_emission(
    mat: bpy.types.Material,
    color_rgba: tuple[float, float, float, float],
    windows: tuple[tuple[int, int, float], ...],
    *,
    fresnel_rim: bool = True,
) -> None:
    """Wire beat-gated Fresnel-boosted diegetic emission pulse on a Principled BSDF material."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None or "Emission Strength" not in bsdf.inputs:
        return
    ec = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
    if ec is not None:
        ec.default_value = color_rgba
    keys: list[tuple[int, float]] = [(1, 0.0)]
    for f0, f1, peak in windows:
        f_in = min(f1 - 1, f0 + max(8, (f1 - f0) // 5))
        f_out = max(f_in + 1, f1 - max(8, (f1 - f0) // 5))
        keys.extend(((max(2, f0 - 1), 0.0), (f_in, peak), (f_out, peak), (min(C.TOTAL_FRAMES, f1 + 1), 0.0)))
    keys.append((C.TOTAL_FRAMES, 0.0))
    dedup = tuple(sorted({k: v for k, v in keys}.items()))
    gate = _keyframe_gate(mat, f"{mat.name}_PulseGate", dedup)
    if fresnel_rim:
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.42
        rim = MV.map_range(nt, lw.outputs["Facing"], 0.15, 0.85, 0.35, 1.25, "SMOOTHSTEP")
        nt.links.new(MV.math_n(nt, "MULTIPLY", gate, rim), bsdf.inputs["Emission Strength"])
    else:
        nt.links.new(gate, bsdf.inputs["Emission Strength"])


def apply_mechanism_highlights(mats: dict[str, bpy.types.Material]) -> None:
    """Sequential @zackdfilms mechanism highlights: shuttle (cyan) -> holdback (gold/orange) -> steam seal (gold) -> piston sprint (cyan)."""
    _pulse_colored_emission(
        mats["shuttle_forged_steel"], (0.10, 0.84, 1.0, 1.0),
        ((90, 236, 2.4), (1177, 1388, 2.8)), fresnel_rim=True,
    )
    _pulse_colored_emission(
        mats["holdback_band_yellow"], (1.0, 0.44, 0.02, 1.0),
        ((246, 368, 4.2), (1055, 1176, 6.8)), fresnel_rim=False,
    )
    _pulse_colored_emission(
        mats["holdback_steel"], (1.0, 0.52, 0.06, 1.0),
        ((254, 362, 1.4), (1070, 1176, 2.8)), fresnel_rim=True,
    )
    _pulse_colored_emission(
        mats["brass_valve"], (1.0, 0.66, 0.08, 1.0),
        ((872, 1168, 2.6),), fresnel_rim=True,
    )
    _pulse_colored_emission(
        mats["piston_chrome"], (0.32, 0.88, 1.0, 1.0),
        ((1177, 1388, 1.45),), fresnel_rim=True,
    )


def _build_wingtip_vortex_mat() -> bpy.types.Material:
    """Feathered helical aerodynamic wingtip & LEX condensation vortex ribbons (0->165 mph launch & skyward climb)."""
    mat, nt, out = MV.new_mat("Mat_Cat_WingtipVortex")
    vec = MV.obj_vec(nt, None, (0.30, 2.80, 2.80))
    streak = MV.domain_warp_noise(nt, vec, 1.3, 0.34, 4.2, detail=5.0, rough=0.52)
    fine = MV.noise(nt, MV.obj_vec(nt, None, (0.18, 4.5, 4.5)), 3.6, detail=4.5, rough=0.50).outputs["Fac"]
    cloud = MV.math_n(
        nt, "MULTIPLY",
        MV.map_range(nt, streak, 0.24, 0.78, 0.28, 1.0, "SMOOTHSTEP"),
        MV.map_range(nt, fine, 0.20, 0.82, 0.45, 1.0, "SMOOTHSTEP"),
        clamp=True,
    )
    feath = MV._cyl_feather(nt, power=1.95, lo=0.10, hi=0.88)
    env = MV.math_n(nt, "MULTIPLY", feath, MV._axial_uv_fade(nt, 0.06, 0.78), clamp=True)
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", cloud, env), v1=0.56, clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tint = (0.95, 0.98, 1.0, 1.0)
    MV.set_bsdf(bsdf, (
        (("Base Color",), tint), (("Roughness",), 0.90), (("Metallic",), 0.0),
        (("Specular IOR Level", "Specular"), 0.05), (("Subsurface Weight", "Subsurface"), 0.50),
        (("Emission Color", "Emission"), tint), (("Emission Strength",), 0.42),
    ))
    MV.mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out, shadow_clear=True)
    return mat


def _build_deck_speed_light_mat() -> bpy.types.Material:
    """High-contrast recessed amber-gold carrier flight-deck launch guide lights (streak crisply at shutter=0.62!)."""
    mat, nt, out = MV.new_mat("Mat_Cat_DeckSpeedLight")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.72, 0.20, 1.0)
    em.inputs["Strength"].default_value = 14.0
    MV.shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def build_speed_and_mech_mats() -> dict[str, bpy.types.Material]:
    """Build aerodynamic wingtip vortex, deck speed-streak guide light & distinct cyan/amber mechanism highlight shaders."""
    return {
        "wingtip_vortex": _build_wingtip_vortex_mat(),
        "deck_speed_light": _build_deck_speed_light_mat(),
        "diegetic_cyan_glow": MV._build_diegetic_glow(
            "Mat_Cat_DiegeticCyanGlow", (0.06, 0.78, 1.0, 1.0), (0.68, 0.97, 1.0, 1.0), 0.9, 7.2, power=1.55,
        ),
        "diegetic_tension_glow": MV._build_diegetic_glow(
            "Mat_Cat_DiegeticTensionGlow", (1.0, 0.28, 0.02, 1.0), (1.0, 0.76, 0.14, 1.0), 1.0, 8.8, power=1.50,
        ),
    }

